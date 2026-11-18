"""Stub del catálogo de obras sociales con los ejemplos DEMO de GenLab §10.3 (datos de demostración
del proveedor, no del padrón SSSalud)."""
from __future__ import annotations

import math
from decimal import Decimal

from .protocolo import POR_PAGINA_MAXIMO, ObraSocialCatalogo, PaginaObrasSociales

_CATALOGO = (
    ObraSocialCatalogo("sim-os-001", "DEMO-001", "OSDE", "OSDE", Decimal("80")),
    ObraSocialCatalogo("sim-os-003", "DEMO-003", "Galeno", None, Decimal("70")),
    ObraSocialCatalogo("sim-os-006", "DEMO-006", "Accord Salud", None, Decimal("50")),
    ObraSocialCatalogo("sim-os-010", "DEMO-010", "Federada Salud", None, Decimal("40")),
)


class StubObrasSociales:
    def listar_obras_sociales(self, *, buscar: str | None = None, pagina: int = 1,
                              por_pagina: int = 20) -> PaginaObrasSociales:
        por_pagina = max(1, min(por_pagina, POR_PAGINA_MAXIMO))
        pagina = max(1, pagina)
        termino = (buscar or "").casefold()
        coincidencias = [o for o in _CATALOGO if not termino or termino in o.nombre.casefold()
                         or termino in (o.sigla or "").casefold() or termino in (o.rnos_codigo or "").casefold()]
        inicio = (pagina - 1) * por_pagina
        return PaginaObrasSociales(
            obras_sociales=coincidencias[inicio:inicio + por_pagina], pagina=pagina, por_pagina=por_pagina,
            total=len(coincidencias), total_paginas=max(1, math.ceil(len(coincidencias) / por_pagina)),
            simulado=True,
        )
