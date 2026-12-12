"""Consultas de agregación sobre el almacén (esquema estrella). El tablero solo lee por acá.

Niveles de agregación de tiempo: jerarquía de `DimFecha` (día → semana → mes → trimestre → semestre → año → todo el
período). «Todo el período» es la cima del roll-up: una sola cubeta con el total del rango. Una serie se arma
agrupando un hecho o un agregado diario por los atributos de la fecha del nivel pedido; todas las cubetas del rango
aparecen, aunque sea con cero. Los niveles de categoría son jerarquías de otras dimensiones (centro → provincia,
estado → etapa, médico → especialidad) y se eligen en cada gráfico.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from django.db.models import Q


NIVELES_TIEMPO = ("dia", "semana", "mes", "trimestre", "semestre", "anio", "periodo")
ETIQUETA_NIVEL = {"dia": "Día", "semana": "Semana", "mes": "Mes", "trimestre": "Trimestre", "semestre": "Semestre",
                  "anio": "Año", "periodo": "Todo el período"}
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
# Atributos de DimFecha que identifican cada cubeta de un nivel
CAMPOS_NIVEL = {
    "dia": ("fecha",), "semana": ("semana_inicio",), "mes": ("anio", "mes"),
    "trimestre": ("anio", "trimestre"), "semestre": ("anio", "semestre"), "anio": ("anio",), "periodo": (),
}
MAXIMO_CUBETAS = 400


@dataclass(frozen=True)
class Rango:
    desde: date
    hasta: date

    @property
    def dias(self) -> int:
        return (self.hasta - self.desde).days + 1

    def anterior(self) -> "Rango":
        hasta = self.desde - timedelta(days=1)
        return Rango(hasta - timedelta(days=self.dias - 1), hasta)

    def filtro(self, fecha_fk: str) -> Q:
        """Filtro de un hecho por la fecha de una de sus claves de fecha."""
        return Q(**{f"{fecha_fk}__fecha__gte": self.desde, f"{fecha_fk}__fecha__lte": self.hasta})


def nivel_automatico(rango: Rango) -> str:
    if rango.dias <= 31:
        return "dia"
    if rango.dias <= 184:
        return "semana"
    if rango.dias <= 731:
        return "mes"
    return "trimestre"


def niveles_validos(rango: Rango) -> list[str]:
    """Niveles que no generan más de MAXIMO_CUBETAS períodos para el rango (siempre queda al menos «año»)."""
    return [n for n in NIVELES_TIEMPO if len(cubetas(rango, n)) <= MAXIMO_CUBETAS] or ["anio"]


def etiqueta_cubeta(clave: tuple, nivel: str) -> str:
    if nivel == "dia":
        return f"{clave[0]:%d/%m/%Y}"
    if nivel == "semana":
        return f"sem. {clave[0]:%d/%m/%y}"
    if nivel == "mes":
        return f"{MESES[clave[1] - 1]} {clave[0]}"
    if nivel == "trimestre":
        return f"T{clave[1]} {clave[0]}"
    if nivel == "semestre":
        return f"S{clave[1]} {clave[0]}"
    if nivel == "periodo":
        return "Todo el período"
    return str(clave[0])


def clave_cubeta(dia: date, nivel: str) -> tuple:
    """Clave de la cubeta de un día, con los mismos atributos que DimFecha (ver CAMPOS_NIVEL)."""
    if nivel == "dia":
        return (dia,)
    if nivel == "semana":
        return (dia - timedelta(days=dia.weekday()),)
    if nivel == "mes":
        return (dia.year, dia.month)
    if nivel == "trimestre":
        return (dia.year, (dia.month - 1) // 3 + 1)
    if nivel == "semestre":
        return (dia.year, 1 if dia.month <= 6 else 2)
    if nivel == "periodo":
        return ("periodo",)
    return (dia.year,)


def cubetas(rango: Rango, nivel: str) -> list[tuple]:
    """Claves ordenadas de todas las cubetas del rango (se calculan, así un período sin datos igual aparece)."""
    claves, dia = [], rango.desde
    while dia <= rango.hasta:
        clave = clave_cubeta(dia, nivel)
        if not claves or claves[-1] != clave:
            claves.append(clave)
        dia += timedelta(days=1)
    return claves


def limites_cubeta(clave: tuple, nivel: str, rango: Rango) -> tuple[date, date]:
    """Primer y último día de una cubeta, recortados al rango (para bajar de nivel dentro de un período)."""
    dias = [d for d in (rango.desde + timedelta(days=i) for i in range(rango.dias)) if clave_cubeta(d, nivel) == clave]
    return (dias[0], dias[-1]) if dias else (rango.desde, rango.hasta)


def serie(consulta, fecha_fk: str, rango: Rango, nivel: str, medidas: dict, por: str | None = None) -> dict:
    """Agrupa `consulta` por cubeta de tiempo (y opcionalmente por una categoría `por`).

    Devuelve {clave_cubeta: {medida: valor}} o, con `por`, {(clave_cubeta, categoria): {medida: valor}}.
    """
    campos = [f"{fecha_fk}__{c}" for c in CAMPOS_NIVEL[nivel]]
    agrupar = campos + ([por] if por else [])
    resultado = {}
    filtrada = consulta.filter(rango.filtro(fecha_fk)).order_by()
    if not agrupar:                          # «todo el período» sin categoría: un único total
        fila = filtrada.aggregate(**medidas)
        return {("periodo",): {k: fila[k] for k in medidas}} if any(v is not None for v in fila.values()) else {}
    for fila in filtrada.values(*agrupar).annotate(**medidas):
        clave = tuple(fila[c] for c in campos) if campos else ("periodo",)
        clave_total = (clave, fila[por]) if por else clave
        resultado[clave_total] = {k: fila[k] for k in medidas}
    return resultado
