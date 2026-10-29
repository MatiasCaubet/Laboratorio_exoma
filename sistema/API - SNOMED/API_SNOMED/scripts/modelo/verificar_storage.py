"""
Compara los archivos del modelo con sus huellas SHA-256 versionadas (scripts/modelo/huellas.json).

El modelo no se versiona: vive en el bucket público `modelos` de Supabase Storage. Este archivo de
huellas es lo que ata el repositorio con Supabase: si coinciden, la Edge Function usa exactamente
lo que genera recortar_vocabulario.py, y los vectores de `texto_indexado` (indexar_vectores) se
calcularon con el mismo modelo que codifica la consulta.

Solo usa la biblioteca estándar:
    python scripts/modelo/verificar_storage.py                     # lo publicado en Storage
    python scripts/modelo/verificar_storage.py --local             # data/modelo_storage/ (lo generado)
    python scripts/modelo/verificar_storage.py --actualizar        # reescribe las huellas desde data/modelo_storage/

Sale con código 1 si algún archivo falta o no coincide.
"""
import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HUELLAS = Path(__file__).with_name("huellas.json")
STORAGE_LOCAL = Path(__file__).resolve().parents[2] / "data" / "modelo_storage"
URL_POR_DEFECTO = "https://svxmwjvsnaqjhowilzgw.supabase.co/storage/v1/object/public/modelos/"


def huella_remota(url: str) -> str | None:
    try:
        with urllib.request.urlopen(url, timeout=120) as respuesta:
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
    parser.add_argument("--url", default=URL_POR_DEFECTO, help="URL base del bucket (SNOMED_MODELOS_URL)")
    parser.add_argument("--local", nargs="?", const=STORAGE_LOCAL, type=Path,
                        help="Comparar una carpeta local en vez de Storage (por defecto data/modelo_storage)")
    parser.add_argument("--actualizar", action="store_true",
                        help="Reescribir huellas.json desde data/modelo_storage (después de publicar un modelo nuevo)")
    args = parser.parse_args()
    if args.actualizar:
        return actualizar(STORAGE_LOCAL)

    huellas = json.loads(HUELLAS.read_text(encoding="utf-8"))
    base = args.url if args.url.endswith("/") else args.url + "/"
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
