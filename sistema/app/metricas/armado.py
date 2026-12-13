"""Constructores de las piezas del tablero (indicadores y gráficos) con los títulos del catálogo, y formato de las
etiquetas de tiempo en español (es-AR) para el eje de los charts."""
from __future__ import annotations

from datetime import date

from .catalogo import METRICAS
from .privacidad import MINIMO

MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
# Nombre visible de la columna de categorías en tablas y CSV (la clave técnica no se muestra).
ETIQUETAS_EJE = {
    "accion": "Actividad", "antiguedad": "Antigüedad", "bioinformatico": "Bioinformático", "centro": "Centro",
    "clasificacion": "Clasificación", "cuotas": "Cuotas", "decision": "Decisión", "dia": "Día", "especialidad":
    "Especialidad", "estado": "Estado", "etapa": "Etapa", "evento": "Evento", "grupo": "Grupo", "hora": "Hora",
    "lote": "Lote", "medico": "Médico", "medio": "Medio", "patologia": "Patología", "periodo": "Período",
    "provincia": "Provincia", "rol": "Rol", "sintoma": "Síntoma", "tipo": "Tipo", "tramo": "Tramo",
    "transportista": "Transportista", "categoria": "Categoría",
}
NOTA_SUPRESION = f"Los valores con menos de {MINIMO} casos se ocultan para proteger la privacidad."
NOTA_ESTIMACION = "Estimación por tendencia del histórico: no es un compromiso ni una regla del laboratorio."


def etiqueta(dia: date, gran: str) -> str:
    if gran == "mes":
        return f"{MESES[dia.month - 1]} {dia.year}"
    if gran == "semana":
        return f"sem. {dia:%d/%m}"
    return f"{dia:%d/%m}"


def variacion(actual: float | None, anterior: float | None) -> float | None:
    if actual is None or anterior is None or anterior == 0:
        return None
    return round(100 * (actual - anterior) / anterior, 1)


def indicador(clave, pregunta, valor, *, formato="entero", anterior=None, suprimido=False, no_medible=False,
              nota=None) -> dict:
    return {
        "clave": clave, "titulo": METRICAS[clave], "pregunta": pregunta,
        "valor": None if suprimido or no_medible else valor, "formato": formato,
        "variacion": None if suprimido or no_medible else variacion(valor, anterior),
        "suprimido": suprimido, "no_medible": no_medible,
        "nota": NOTA_SUPRESION if suprimido and nota is None else nota,
    }


def grafico(clave, pregunta, tipo, eje, series, datos, *, formato="entero", hay_suprimidos=False, no_medible=False,
            estimacion=False, nota=None) -> dict:
    notas = [n for n in (nota, NOTA_SUPRESION if hay_suprimidos else None,
                         NOTA_ESTIMACION if estimacion else None) if n]
    return {
        "clave": clave, "titulo": METRICAS[clave], "pregunta": pregunta, "tipo": tipo, "eje": eje,
        "eje_etiqueta": ETIQUETAS_EJE.get(eje, eje.capitalize()),
        # Una serie puede traer el miembro de la jerarquía que representa (clic de drill-down sobre la serie).
        "series": [{"clave": s[0], "etiqueta": s[1], **({"valor": s[2]} if len(s) > 2 else {})} for s in series],
        "datos": datos, "formato": formato,
        "hay_suprimidos": hay_suprimidos, "no_medible": no_medible, "estimacion": estimacion,
        "nota": " ".join(notas) or None,
    }


def no_medible(clave, pregunta, tipo, motivo) -> dict:
    return grafico(clave, pregunta, tipo, "categoria", [], [], no_medible=True, nota=motivo)
