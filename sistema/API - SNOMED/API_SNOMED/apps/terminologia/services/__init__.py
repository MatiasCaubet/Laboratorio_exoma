from .orquestador import buscar_sintomas, autocompletar, obtener_sintoma

def buscar_capa1(consulta: str, refset: str, modo: str = "autocompletar", limite: int = 10, pagina: int = 1):
    if modo == "autocompletar":
        return autocompletar(consulta, refset, limite, pagina)
    return buscar_sintomas(consulta, refset, limite, pagina)

__all__ = ["buscar_sintomas", "autocompletar", "obtener_sintoma", "buscar_capa1"]

