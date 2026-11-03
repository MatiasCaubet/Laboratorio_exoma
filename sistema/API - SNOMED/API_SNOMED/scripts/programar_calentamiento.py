"""
Mantiene caliente la Edge Function `terminologia` (API-18): un ping periódico desde la propia base
de Supabase, con pg_cron + pg_net, para que casi ningún usuario pague el arranque en frío (cargar
el modelo q8 de 38,4 MB y los vectores tarda varios segundos).

Detalles que importan:
- El ping usa el endpoint único (API-15) con una búsqueda que llega a la capa semántica, así el
  worker queda con el modelo y los vectores cargados. No se agrega ninguna ruta.
- El ping calienta la región que usan los clientes. Desde API-23 (2026-11-02) es us-east-1 (antes
  us-west-2, API-19), aunque la base está en sa-east-1: ahí Supabase apaga cada worker apenas termina
  (EarlyDrop) y casi toda búsqueda semántica recarga el modelo.
- La API key del ping vive en Supabase Vault, no en el texto del job.
- Cada worker vive como máximo 150 s (plan Free). Con un ping cada 30 s se suponía un hueco frío de
  30 s como máximo, pero en el proyecto de API-23 los workers se apagaron a los pocos segundos
  (EarlyDrop): no está probado que el ping los mantenga (Pendientes de API-22). Son ≈ 86 400
  invocaciones al mes (el plan Free incluye 500 000).
- Cada worker nuevo descarga el modelo (38,4 MB). Con el modelo en Supabase Storage, este ping agotó
  el Cached Egress del plan Free y Supabase restringió el proyecto (API-22, 2026-11-02). Programarlo
  solo si `SNOMED_MODELOS_URL` apunta a Hugging Face Hub y se verificó que ≈ 22 GB de
  descarga por día entran en sus límites (API-22, punto 6).
- Supabase solo: pg_cron, pg_net y Vault no existen en el PostgreSQL local de los tests.

Uso (con DATABASE_URL de Supabase en el entorno, p. ej. `set -a; . ./.env.supabase; set +a`):
    python scripts/programar_calentamiento.py --url https://<ref>.supabase.co --claves data/claves_api.env
    python scripts/programar_calentamiento.py --quitar
"""
import argparse
import os
import re
import sys

import psycopg

TRABAJO = "calentar-terminologia"
LIMPIEZA = "limpiar-historial-calentamiento"
SECRETO = "terminologia_clave_calentador"
CONSULTA = "q=me%20falta%20el%20aire&limite=1"  # llega a la capa semántica (léxica < 0,80)


def quitar(cur):
    for nombre in (TRABAJO, LIMPIEZA):
        cur.execute("SELECT cron.unschedule(jobid) FROM cron.job WHERE jobname = %s", [nombre])


def programar(cur, url, clave, region, intervalo):
    cur.execute("CREATE EXTENSION IF NOT EXISTS pg_cron")
    cur.execute("CREATE EXTENSION IF NOT EXISTS pg_net")

    cur.execute("SELECT id FROM vault.secrets WHERE name = %s", [SECRETO])
    fila = cur.fetchone()
    if fila:
        cur.execute("SELECT vault.update_secret(%s, %s)", [fila[0], clave])
    else:
        cur.execute("SELECT vault.create_secret(%s, %s, %s)",
                    [clave, SECRETO, "API key del ping de calentamiento de la Edge Function terminologia"])

    quitar(cur)
    destino = f"{url.rstrip('/')}/functions/v1/terminologia/sintomas?{CONSULTA}"
    # timeout de 30 s: un arranque en frío tarda varios segundos.
    comando = f"""
        SELECT net.http_get(
            url := '{destino}',
            headers := jsonb_build_object(
                'X-API-Key', (SELECT decrypted_secret FROM vault.decrypted_secrets WHERE name = '{SECRETO}'),
                'x-region', '{region}'
            ),
            timeout_milliseconds := 30000
        )
    """
    cur.execute("SELECT cron.schedule(%s, %s, %s)", [TRABAJO, intervalo, comando])
    # El historial de pg_cron crece con cada ejecución (2880 filas por día): se borra lo de más de un día.
    cur.execute(
        "SELECT cron.schedule(%s, %s, %s)",
        [LIMPIEZA, "17 3 * * *",
         "DELETE FROM cron.job_run_details WHERE end_time < now() - interval '1 day'"],
    )


def clave_del_archivo(ruta, consumidor="calentador"):
    """
    Lee la clave sin mostrarla: así no queda en el historial de la terminal. Acepta una variable por
    consumidor (SNOMED_API_KEY_CALENTADOR=...) y la lista anterior (SNOMED_API_KEYS=nombre:clave,...).
    """
    for linea in open(ruta, encoding="utf-8"):
        variable, _, valor = linea.strip().partition("=")
        if variable == f"SNOMED_API_KEY_{consumidor.upper()}" and valor.strip():
            return valor.strip()
        if variable == "SNOMED_API_KEYS":
            for par in linea.split("=", 1)[1].strip().split(","):
                nombre, _, clave = par.partition(":")
                if nombre.strip() == consumidor:
                    return clave.strip()
    sys.exit(f"No hay clave para '{consumidor}' en {ruta}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", help="URL del proyecto, https://<ref>.supabase.co")
    parser.add_argument("--clave", help="API key del calentador (debe estar en los secretos de la función)")
    parser.add_argument("--claves", help="Archivo de claves; se usa SNOMED_API_KEY_CALENTADOR")
    parser.add_argument("--region", default="us-east-1", help="Región que se calienta (la que mandan los clientes, API-19)")
    parser.add_argument("--intervalo", default="30 seconds", help="Intervalo de pg_cron")
    parser.add_argument("--quitar", action="store_true", help="Elimina los trabajos programados")
    args = parser.parse_args()

    url_base = os.environ.get("DATABASE_URL", "")
    if "supabase" not in url_base:
        sys.exit("DATABASE_URL tiene que apuntar a Supabase (pg_cron, pg_net y Vault solo existen ahí)")
    if args.claves and not args.clave:
        args.clave = clave_del_archivo(args.claves)
    if not args.quitar and not (args.url and args.clave):
        sys.exit("Faltan --url y --clave (o --claves)")
    # Se interpolan en el texto del job: se validan para no inyectar SQL.
    if args.url and not re.fullmatch(r"https://[a-z0-9-]+\.supabase\.co/?", args.url):
        sys.exit("--url tiene que ser https://<ref>.supabase.co")
    if not re.fullmatch(r"[a-z]{2}-[a-z]+-\d", args.region):
        sys.exit("--region tiene que tener la forma sa-east-1")
    if not re.fullmatch(r"\d+ seconds|[0-9*/, -]+( [0-9*/, -]+){4}", args.intervalo):
        sys.exit("--intervalo tiene que ser «N seconds» o una expresión cron")

    with psycopg.connect(url_base, autocommit=True) as conexion, conexion.cursor() as cur:
        if args.quitar:
            quitar(cur)
            print("Calentamiento quitado")
            return
        programar(cur, args.url, args.clave, args.region, args.intervalo)
        cur.execute("SELECT jobname, schedule FROM cron.job WHERE jobname IN (%s, %s) ORDER BY jobname",
                    [TRABAJO, LIMPIEZA])
        for nombre, horario in cur.fetchall():
            print(f"programado: {nombre} ({horario})")


if __name__ == "__main__":
    main()
