"""Cliente HTTP de SNOMED (módulo 2): implementación real de la API de términos médicos.

Consulta el servicio externo de SNOMED para obtener Síntomas estandarizados.
No sugiere Patologías (D-09, S22).
"""
from __future__ import annotations

from integraciones.base import ClienteHttpBase

from .protocolo import BusquedaSintomas, SintomaCandidato, LARGO_MINIMO_CONSULTA, LIMITE_MAXIMO, LIMITE_MINIMO


class ClienteHttpSnomed(ClienteHttpBase):
    """Cliente HTTP de SNOMED: llama al servicio externo de términos médicos."""

    servicio = "SNOMED"
    reintentos_lectura = 1
    espera_reintento = 0.5

    def encabezados(self) -> dict[str, str]:
        return {
            "X-API-Key": self.configuracion.clave,
            "x-region": self.configuracion.extras.get("REGION", "us-east-1"),
        }

    def buscar_sintomas(self, consulta: str, limite: int) -> BusquedaSintomas:
        self.configuracion.requerir("url", "clave")
        if not consulta or len(consulta) < LARGO_MINIMO_CONSULTA:
            return BusquedaSintomas(publicacion=None, resultados=[], simulado=False)
        if not LIMITE_MINIMO <= limite <= LIMITE_MAXIMO:
            return BusquedaSintomas(publicacion=None, resultados=[], simulado=False)

        respuesta = self.solicitar(
            "GET",
            f"{self.configuracion.url}/sintomas",
            params={"q": consulta, "limite": limite},
            lectura=True,  # Operación de lectura idempotente: habilita reintento en 503/504
            estados_validos=(200,),
        )
        cuerpo = self.json(respuesta)

        if not isinstance(cuerpo, dict):
            cuerpo = {}

        return BusquedaSintomas(
            publicacion=cuerpo.get("publicacion"),
            resultados=[
                SintomaCandidato(
                    sctid=str(c.get("sctid", "")),
                    termino_preferido=c.get("termino_preferido", ""),
                    termino_coincidente=c.get("termino_coincidente"),
                    estrategia=c.get("estrategia"),
                    similitud=c.get("similitud"),
                    origen=c.get("origen"),
                )
                for c in (cuerpo.get("resultados") or [])
                if isinstance(c, dict) and c.get("sctid")
            ],
            simulado=cuerpo.get("simulado", False),
        )