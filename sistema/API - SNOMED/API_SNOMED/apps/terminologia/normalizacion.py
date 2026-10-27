"""
Normalización del texto de búsqueda.

Debe producir exactamente lo mismo que la columna generada `descripcion.termino_normalizado`
(ver `models.EXPRESION_TERMINO_NORMALIZADO`): minúsculas y sin tildes, conservando la ñ.
No quita puntuación ni colapsa espacios; cambiar eso exige cambiar la BD y este módulo juntos.
"""

TILDES = "áàâäéèêëíìîïóòôöúùûü"
SIN_TILDES = "aaaaeeeeiiiioooouuuu"

_TABLA = str.maketrans(TILDES, SIN_TILDES)


def normalizar(texto: str) -> str:
    if not isinstance(texto, str):
        return ""
    return texto.lower().translate(_TABLA)
