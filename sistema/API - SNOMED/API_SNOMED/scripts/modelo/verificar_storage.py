"""
Compara los archivos del modelo con sus huellas SHA-256 versionadas (scripts/modelo/huellas.json).

El modelo no se versiona: desde API-22 vive en un repositorio privado de Hugging Face Hub (antes,
en el bucket público `modelos` de Supabase Storage). Este archivo de huellas es lo que ata el
repositorio con lo publicado: si coinciden, la Edge Function usa exactamente lo que genera
recortar_vocabulario.py, y los vectores de `texto_indexado` (indexar_vectores) se calcularon con el
mismo modelo que codifica la consulta.

La URL sale de --url o de SNOMED_MODELOS_URL (https://huggingface.co/<repo>/resolve/<commit>/). Si el
repositorio es privado, el token de lectura va en HF_TOKEN (no por argumento: así no queda en el
historial de la terminal).

Solo usa la biblioteca estándar:
    python scripts/modelo/verificar_storage.py                     # lo publicado (SNOMED_MODELOS_URL)
    python scripts/modelo/verificar_storage.py --local             # data/modelo_storage/ (lo generado)
    python scripts/modelo/verificar_storage.py --actualizar        # reescribe las huellas desde data/modelo_storage/

Sale con código 1 si algún archivo falta o no coincide.
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HUELLAS = Path(__file__).with_name("huellas.json")
STORAGE_LOCAL = Path(__file__).resolve().parents[2] / "data" / "modelo_storage"
# Sin valor fijo: el bucket `modelos` de Supabase ya no es la fuente (API-22), y descargarlo de ahí
# consume Cached Egress.
URL_POR_DEFECTO = os.environ.get("SNOMED_MODELOS_URL")


class _SinTokenAOtroHost(urllib.request.HTTPRedirectHandler):
    """Hugging Face redirige a su CDN con una URL firmada: el token no se manda a otro host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        nuevo = super().redirect_request(req, fp, code, msg, headers, newurl)
        if nuevo is not None and urllib.parse.urlsplit(newurl).netloc != urllib.parse.urlsplit(req.full_url).netloc:
            nuevo.remove_header("Authorization")
        return nuevo


_ABRIR = urllib.request.build_opener(_SinTokenAOtroHost).open


def huella_remota(url: str) -> str | None:
    host = urllib.parse.urlsplit(url).hostname or ""
    # El token de Hugging Face solo se manda a Hugging Face.
    es_hf = host == "huggingface.co" or host.endswith(".huggingface.co")
    token = os.environ.get("HF_TOKEN") if es_hf else None
    pedido = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"} if token else {})
    try:
        with _ABRIR(pedido, timeout=120) as respuesta:
            suma = hashlib.sha256()
            while bloque := respuesta.read(1 << 20):
                suma.update(bloque)
            return suma.hexdigest()
    except urllib.error.HTTPError:
        return None


def huella_local(ruta: Path) -> str | None:
    return hashlib.sha256(ruta.read_bytes()).hexdigest() if ruta.exists() else None


def actualizar(carpeta: Path):
    huellas = {
        archivo.relative_to(carpeta).as_posix(): huella_local(archivo)
        for archivo in sorted(carpeta.rglob("*")) if archivo.is_file()
    }
    HUELLAS.write_text(json.dumps(huellas, indent=2) + "\n", encoding="utf-8")
    print(f"{len(huellas)} huellas escritas en {HUELLAS}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default=URL_POR_DEFECTO, help="URL base de los modelos (por defecto SNOMED_MODELOS_URL)")
    parser.add_argument("--local", nargs="?", const=STORAGE_LOCAL, type=Path,
                        help="Comparar una carpeta local en vez de Storage (por defecto data/modelo_storage)")
    parser.add_argument("--actualizar", action="store_true",
                        help="Reescribir huellas.json desde data/modelo_storage (después de publicar un modelo nuevo)")
    args = parser.parse_args()
    if args.actualizar:
        return actualizar(STORAGE_LOCAL)

    if not args.local and not args.url:
        sys.exit("Falta la URL de los modelos: --url o SNOMED_MODELOS_URL (https://huggingface.co/<repo>/resolve/<commit>/)")
    huellas = json.loads(HUELLAS.read_text(encoding="utf-8"))
    base = "" if args.local else (args.url if args.url.endswith("/") else args.url + "/")
    fallas = 0
    for ruta, esperada in huellas.items():
        obtenida = huella_local(args.local / ruta) if args.local else huella_remota(base + ruta)
        estado = "OK " if obtenida == esperada else ("FALTA" if obtenida is None else "DISTINTO")
        fallas += obtenida != esperada
        print(f"  {estado} {ruta}")
    print(f"\n{'Todo coincide' if not fallas else f'{fallas} archivos no coinciden'}")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
