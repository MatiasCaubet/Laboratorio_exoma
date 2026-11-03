"""
Los tests solo corren contra una base local (AGENTS.md, «Restricciones de tests»).

La usan `manage.py test` y el `conftest.py` de la raíz, porque `pytest` no pasa por manage.py.
"""
MARCAS_REMOTAS = ("supabase", "pooler")
MENSAJE = (
    "Los tests solo se pueden ejecutar contra una base de datos local. "
    "DATABASE_URL contiene 'supabase' o 'pooler'."
)


def es_base_remota(url: str) -> bool:
    url = (url or "").lower()
    return any(marca in url for marca in MARCAS_REMOTAS)
