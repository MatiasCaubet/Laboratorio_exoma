"""Cliente HTTP de Apigen (PostgREST, GenLab §8). Header `apikey`, nunca Authorization: Bearer (§8.2)."""
from __future__ import annotations

import re

from config.errores import IntegracionRechazada
from integraciones.base import ClienteHttpBase

from .protocolo import (
    CatalogoHallazgosSecundarios, GenHallazgoSecundario, GenesDePatologia, PaginaVariantes,
    ResultadoBusquedaGenes, VarianteGenetica,
)

# Símbolo de gen: letras, dígitos y guiones (HGNC). Evita inyectar operadores PostgREST (GenLab §8.4).
_SIMBOLO_GEN = re.compile(r"^[A-Za-z0-9-]{1,30}$")


def _gen_valido(gen: str) -> str:
    if not _SIMBOLO_GEN.match(gen or ""):
        raise IntegracionRechazada("Símbolo de gen inválido.", servicio="Apigen")
    return gen.upper()


def _total_content_range(valor: str | None) -> int | None:
    """Lee el total de `Content-Range: 0-49/3662` (GenLab §8.7)."""
    if not valor or "/" not in valor:
        return None
    total = valor.rsplit("/", 1)[1]
    return int(total) if total.isdigit() else None


class ClienteHttpApigen(ClienteHttpBase):
    servicio = "Apigen"

    def encabezados(self) -> dict[str, str]:
        return {"apikey": self.configuracion.clave, "Content-Type": "application/json"}

    def _grupo(self) -> dict[str, str]:
        grupo = self.configuracion.extras.get("GRUPO_ID")
        return {"p_grupo_id": grupo} if grupo else {}

    def genes_por_patologia(self, codigo_patologia: str) -> GenesDePatologia:
        self.configuracion.requerir("url", "clave")
        respuesta = self.solicitar(
            "POST", f"{self.configuracion.url}/rpc/genes_por_patologia",
            json={"p_patologia": codigo_patologia, **self._grupo()}, estados_validos=(200,),
        )
        cuerpo = self.json(respuesta)
        genes = [str(g) for g in cuerpo] if isinstance(cuerpo, list) else []
        return GenesDePatologia(patologia=codigo_patologia, genes=genes)

    def genes_hallazgos_secundarios(self) -> CatalogoHallazgosSecundarios:
        self.configuracion.requerir("url", "clave")
        respuesta = self.solicitar(
            "GET", f"{self.configuracion.url}/genes_hallazgos_secundarios", lectura=True,
            params={"select": "gen,condicion,herencia"}, estados_validos=(200,),
        )
        cuerpo = self.json(respuesta)
        genes = [GenHallazgoSecundario(gen=str(i["gen"]), condicion=i.get("condicion"), herencia=i.get("herencia"))
                 for i in (cuerpo if isinstance(cuerpo, list) else []) if isinstance(i, dict) and i.get("gen")]
        return CatalogoHallazgosSecundarios(fuente="ACMG SF v3.3 (Apigen)", genes=genes)

    def buscar_genes(self, prefijo: str, limite: int = 20) -> ResultadoBusquedaGenes:
        self.configuracion.requerir("url", "clave")
        respuesta = self.solicitar(
            "GET", f"{self.configuracion.url}/gen", lectura=True,
            params={"simbolo": f"ilike.{_gen_valido(prefijo)}*", "select": "simbolo", "limit": limite},
            estados_validos=(200,),
        )
        cuerpo = self.json(respuesta)
        genes = [str(i["simbolo"]) for i in (cuerpo if isinstance(cuerpo, list) else [])
                 if isinstance(i, dict) and i.get("simbolo")]
        return ResultadoBusquedaGenes(genes=genes)

    def variantes_por_gen(self, gen: str, *, limite: int = 50, desplazamiento: int = 0,
                          clasificacion: str | None = None, identificador: str | None = None) -> PaginaVariantes:
        self.configuracion.requerir("url", "clave")
        params = {"gen": f"eq.{_gen_valido(gen)}", "select": "id,hgvs_c,proteina,clasificacion",
                  "limit": limite, "offset": desplazamiento}
        if clasificacion:
            params["clasificacion"] = f"eq.{clasificacion}"
        if identificador:
            # Fase 11: verificar una variante puntual (id completo GEN:c.…, GenLab §8.8). httpx codifica el valor.
            params["id"] = f"eq.{identificador}"
        respuesta = self.solicitar(
            "GET", f"{self.configuracion.url}/variantes", lectura=True, params=params,
            headers={"Prefer": "count=exact"}, estados_validos=(200, 206),
        )
        cuerpo = self.json(respuesta)
        variantes = [VarianteGenetica(identificador=str(i["id"]), hgvs_c=i.get("hgvs_c"),
                                      proteina=i.get("proteina"), clasificacion=i.get("clasificacion"))
                     for i in (cuerpo if isinstance(cuerpo, list) else []) if isinstance(i, dict) and i.get("id")]
        return PaginaVariantes(gen=gen.upper(), variantes=variantes,
                               total=_total_content_range(respuesta.headers.get("Content-Range")),
                               limite=limite, desplazamiento=desplazamiento)
