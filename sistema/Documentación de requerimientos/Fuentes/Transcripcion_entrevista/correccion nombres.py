import re
from pathlib import Path

archivos = [
    Path("Entrevista_Product Owner.txt"),
    Path("Entrevista_Product Owner.vtt"),
]

for archivo in archivos:
    texto = archivo.read_text(encoding="utf-8")

    # Product Owner
    texto = texto.replace("[SPEAKER_01]", "[PRODUCT OWNER]")

    # Todos los demás speakers
    texto = re.sub(r"\[SPEAKER_\d+\]", "[ENTREVISTADOR]", texto)

    salida = archivo.with_name(
        archivo.stem + "_roles" + archivo.suffix
    )

    salida.write_text(texto, encoding="utf-8")

    print(f"Generado: {salida}")