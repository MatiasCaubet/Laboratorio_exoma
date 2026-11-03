"""
Prueba de punta a punta de la API desplegada: las 3 capas y los códigos HTTP del contrato v2.3.

Solo usa la biblioteca estándar, para que cualquier grupo la pueda correr:

    python scripts/prueba_punta_a_punta.py https://<ref>.supabase.co/functions/v1 <API key>
    python scripts/prueba_punta_a_punta.py http://127.0.0.1:9000 <API key>      # edge-runtime local
    python scripts/prueba_punta_a_punta.py <base> data/claves_api.env           # usa la clave de grupo1

Los casos semánticos dependen del modelo y del subconjunto cargado (CUR-05): si cambian, hay que
revisar las expectativas. Sale con código 1 si algún caso falla.
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")


REGION = "us-east-1"  # API-19, API-23: ahí se reutilizan los workers; sin ella, casi cada búsqueda semántica tarda ≈ 8 s


def pedir(base, ruta, clave=None, metodo="GET", parametros=None):
    url = f"{base.rstrip('/')}/terminologia/{ruta}"
    if parametros:
        url += "?" + urllib.parse.urlencode(parametros)
    encabezados = {"x-region": REGION, **({"X-API-Key": clave} if clave else {})}
    solicitud = urllib.request.Request(url, method=metodo, headers=encabezados)
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(solicitud, timeout=120) as respuesta:
            estado, cuerpo = respuesta.status, respuesta.read()
    except urllib.error.HTTPError as error:
        estado, cuerpo = error.code, error.read()
    ms = round((time.perf_counter() - inicio) * 1000)
    try:
        return estado, json.loads(cuerpo or b"null"), ms
    except json.JSONDecodeError:
        return estado, cuerpo.decode("utf-8", "replace")[:80], ms


def clave_del_archivo(ruta, consumidor="grupo1"):
    """Acepta SNOMED_API_KEY_GRUPO1=... (una variable por consumidor) y SNOMED_API_KEYS=nombre:clave,..."""
    for linea in open(ruta, encoding="utf-8"):
        variable, _, valor = linea.strip().partition("=")
        if variable == f"SNOMED_API_KEY_{consumidor.upper()}" and valor.strip():
            return valor.strip()
        if variable == "SNOMED_API_KEYS":
            for par in linea.split("=", 1)[1].strip().split(","):
                nombre, _, valor = par.partition(":")
                if nombre.strip() == consumidor:
                    return valor.strip()
    sys.exit(f"No hay clave para '{consumidor}' en {ruta}")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    base, clave = sys.argv[1], sys.argv[2]
    if clave.endswith(".env"):  # archivo de claves: la clave no queda en el historial de la terminal
        clave = clave_del_archivo(clave)
    fallas = 0

    def caso(nombre, condicion, detalle=""):
        nonlocal fallas
        fallas += not condicion
        print(f"  {'OK ' if condicion else 'MAL'} {nombre}{f' — {detalle}' if detalle else ''}")

    def buscar(q, **extra):
        return pedir(base, "sintomas", clave, parametros={"q": q, **extra})

    def primero(cuerpo):
        return (cuerpo or {}).get("resultados", [{}])[0] if (cuerpo or {}).get("resultados") else {}

    def resumen(cuerpo, n=3):
        return "; ".join(
            f"{r['termino_preferido']} [{r['estrategia']}{'' if r['similitud'] is None else f' {r['similitud']}'}"
            f"{', coloquial: «' + r['termino_coincidente'] + '»' if r['origen'] == 'coloquial' else ''}]"
            for r in (cuerpo or {}).get("resultados", [])[:n]
        )

    print(f"API: {base}")
    print("\nArranque (el primer request de cada worker carga el modelo y los vectores):")
    estado, cuerpo, ms = buscar("me falta el aire")
    caso("primer request semántico", estado == 200, f"{ms} ms")

    print("\nCapa 1 — exacta y prefijo:")
    estado, cuerpo, ms = buscar("fiebre")
    caso("«fiebre» → fiebre exacta", estado == 200 and primero(cuerpo).get("estrategia") == "exacta"
         and primero(cuerpo).get("sctid") == "386661006", f"{resumen(cuerpo)} ({ms} ms)")
    estado, cuerpo, ms = buscar("FIÉBRE")
    caso("«FIÉBRE» → normaliza mayúsculas y tildes", primero(cuerpo).get("estrategia") == "exacta", resumen(cuerpo))
    estado, cuerpo, ms = buscar("cefal")
    caso("«cefal» → prefijo cefalea", primero(cuerpo).get("estrategia") == "prefijo"
         and primero(cuerpo).get("termino_preferido") == "cefalea", f"{resumen(cuerpo)} ({ms} ms)")

    print("\nCapa 2 — léxica (errores de tipeo):")
    estado, cuerpo, ms = buscar("fiebrre")
    caso("«fiebrre» → fiebre léxica", primero(cuerpo).get("estrategia") == "lexica"
         and primero(cuerpo).get("sctid") == "386661006", f"{resumen(cuerpo)} ({ms} ms)")
    estado, cuerpo, ms = buscar("dolr abdominal")
    caso("«dolr abdominal» → dolor abdominal", primero(cuerpo).get("termino_preferido") == "dolor abdominal",
         f"{resumen(cuerpo)} ({ms} ms)")

    print("\nCapa 3 — semántica (significado y glosario coloquial):")
    for consulta, esperado in [
        ("me falta el aire", "disnea"),
        ("tengo chuchos de frío", "escalofríos"),
        ("le duele mucho la panza", "dolor abdominal"),
        ("tiene mucha temperatura", "fiebre"),
        ("dolor de cabeza fuerte", "cefalea"),
    ]:
        estado, cuerpo, ms = buscar(consulta)
        top = [r["termino_preferido"] for r in (cuerpo or {}).get("resultados", [])[:3]]
        semantica = any(r["estrategia"] == "semantica" for r in (cuerpo or {}).get("resultados", []))
        caso(f"«{consulta}» → {esperado} en el top 3", estado == 200 and semantica and esperado in top,
             f"{resumen(cuerpo)} ({ms} ms)")

    print("\nCódigos HTTP:")
    estado, cuerpo, _ = buscar("xqzxqzxqz")
    caso("200 sin resultados devuelve lista", estado == 200 and isinstance((cuerpo or {}).get("resultados"), list),
         f"{len((cuerpo or {}).get('resultados', []))} resultados semánticos de baja similitud")
    for nombre, parametros in [("q corta", {"q": "ab"}), ("limite 0", {"q": "fiebre", "limite": 0}),
                               ("limite 51", {"q": "fiebre", "limite": 51}), ("limite texto", {"q": "fiebre", "limite": "x"})]:
        estado, cuerpo, _ = pedir(base, "sintomas", clave, parametros=parametros)
        caso(f"400 {nombre}", estado == 400, (cuerpo or {}).get("detalle", "") if isinstance(cuerpo, dict) else "")
    estado, _, _ = pedir(base, "sintomas", None, parametros={"q": "fiebre"})
    caso("401 sin X-API-Key", estado == 401)
    estado, _, _ = pedir(base, "sintomas", "clave-incorrecta", parametros={"q": "fiebre"})
    caso("401 con clave inválida", estado == 401)
    estado, _, _ = pedir(base, "sintomas", clave, metodo="POST", parametros={"q": "fiebre"})
    caso("405 con POST", estado == 405)
    estado, _, _ = pedir(base, "sintomas/autocompletar", clave, parametros={"q": "fie"})
    caso("404 en ruta retirada", estado == 404)
    estado, cuerpo, _ = buscar("fiebre", limite=50)
    caso("límite 50 aceptado", estado == 200)

    print("\nDocumentación:")
    estado, cuerpo, _ = pedir(base, "openapi.json")
    caso("openapi.json sin clave", estado == 200 and "/terminologia/sintomas" in (cuerpo or {}).get("paths", {}))
    estado, _, _ = pedir(base, "docs")
    caso("ruta /docs sin clave (en *.supabase.co se ve como texto: usar docs/swagger.html)", estado == 200)

    print(f"\n{'Todo OK' if not fallas else f'{fallas} casos fallaron'}")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
