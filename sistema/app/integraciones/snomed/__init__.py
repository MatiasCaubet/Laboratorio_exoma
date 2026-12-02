"""SNOMED (módulo 2): API de términos médicos estandarizados.

Exponen al core los Síntomas estandarizados sugeridos por la consulta de texto.
No sugieren Patologías (D-09, S22).
"""
from .protocolo import BusquedaSintomas, SintomaCandidato, LARGO_MINIMO_CONSULTA, LIMITE_MAXIMO, LIMITE_MINIMO
from .stub import StubSnomed
from .cliente_http import ClienteHttpSnomed

__all__ = [
    "BusquedaSintomas",
    "SintomaCandidato",
    "LARGO_MINIMO_CONSULTA",
    "LIMITE_MAXIMO",
    "LIMITE_MINIMO",
    "StubSnomed",
    "ClienteHttpSnomed",
]