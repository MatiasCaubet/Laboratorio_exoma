import unicodedata
import re


def normalizar(texto: str) -> str:
    """
    Normaliza texto para búsqueda:
    - pasa a minúsculas
    - quita tildes
    - colapsa espacios
    - quita signos de puntuación
    """
    if not isinstance(texto, str):
        return ""
    # minúsculas
    texto = texto.lower()
    # quitar tildes
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    # quitar signos de puntuación
    texto = re.sub(r"[^\w\s]", " ", texto, flags=re.UNICODE)
    # colapsar espacios
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto
