"""Tarjetas personalizadas de Inicio (D-41, anotación del 2026-12-06): el Director/a elige una medida del almacén, un
filtro opcional, el período y la forma de verla. Se guarda solo la configuración; cada lectura recalcula con supresión.

Criterio técnico (consulta a analista-requerimientos del 2026-12-06):
- un solo filtro por tarjeta; la patología es un filtro clínico y no se combina con otro;
- con filtro clínico: período del tablero (no rangos fijos propios) y línea de tiempo solo por mes, trimestre o año,
  con la misma supresión que la pestaña Clínica;
- el número y la variación se ocultan si el período actual o el anterior tiene de 1 a 4 casos (filtro clínico);
- el umbral de supresión es fijo (5) y no se configura;
- solo se ofrecen combinaciones calculables con el almacén (p. ej. no hay patología en muestras ni en pagos).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from django.db.models import Count, Q, Sum

from almacen import consultas as c
from almacen import models as dw

from .privacidad import MINIMO, suprimir_desglose, suprimir_tabla

VISUALES = ("numero", "linea")
PERIODOS_FIJOS = (7, 30, 90, 180, 365)
NIVELES_CLINICOS = ("mes", "trimestre", "anio")
LIMITE_TARJETAS = 8
DIMENSIONES = {"patologia": "Patología", "centro": "Centro", "provincia": "Provincia", "medio": "Medio de pago"}
CLINICAS = {"patologia"}


@dataclass(frozen=True)
class Medida:
    titulo: str
    modelo: object
    fecha: str
    agregado: object
    formato: str = "entero"
    filtros: dict = None          # dimensión → campo del hecho
    base: Q = Q()


MEDIDAS: dict[str, Medida] = {
    "estudios_solicitados": Medida("Estudios solicitados", dw.HechoEstudio, "fecha_alta", Count("pk", distinct=True),
                                   filtros={"patologia": "patologias__patologia__nombre", "centro": "centro__nombre",
                                            "provincia": "centro__provincia"}),
    "estudios_informados": Medida("Estudios informados", dw.HechoEstudio, "fecha_informe", Count("pk", distinct=True),
                                  filtros={"patologia": "patologias__patologia__nombre", "centro": "centro__nombre",
                                           "provincia": "centro__provincia"}),
    "recaudacion": Medida("Dinero recaudado (USD)", dw.HechoPago, "fecha", Sum("importe_neto"), formato="dinero",
                          filtros={"medio": "medio"}),
    "pagos": Medida("Pagos registrados", dw.HechoPago, "fecha", Count("pk"), filtros={"medio": "medio"}),
    "muestras": Medida("Muestras tomadas", dw.HechoMuestra, "fecha_toma", Count("pk"),
                       filtros={"centro": "centro__nombre", "provincia": "centro__provincia"}),
    "muestras_insuficientes": Medida("Muestras con menos de 2 ml", dw.HechoMuestra, "fecha_toma", Count("pk"),
                                     filtros={"centro": "centro__nombre", "provincia": "centro__provincia"},
                                     base=Q(insuficiente=True)),
    "turnos": Medida("Turnos tomados", dw.HechoTurno, "fecha", Count("pk"),
                     filtros={"centro": "centro__nombre", "provincia": "centro__provincia"}, base=Q(cancelado=False)),
    "inasistencias": Medida("Inasistencias", dw.HechoTurno, "fecha", Count("pk"),
                            filtros={"centro": "centro__nombre", "provincia": "centro__provincia"},
                            base=Q(inasistencia=True)),
    "pacientes_nuevos": Medida("Pacientes nuevos", dw.HechoPaciente, "fecha_alta", Count("pk"), filtros={}),
    "lotes_enviados": Medida("Lotes enviados a la Facility", dw.HechoLote, "fecha_listo", Count("pk"), filtros={}),
}


def valores_de(dimension: str) -> list[str]:
    """Valores posibles de un filtro, tomados de las dimensiones del almacén."""
    if dimension == "patologia":
        return list(dw.DimPatologia.objects.order_by("id_patologia").values_list("nombre", flat=True))
    if dimension == "centro":
        return list(dw.DimCentro.objects.order_by("nombre").values_list("nombre", flat=True))
    if dimension == "provincia":
        return sorted(set(dw.DimCentro.objects.values_list("provincia", flat=True)))
    if dimension == "medio":
        return ["Mercado Pago", "Otros pagos particulares"]
    return []


def opciones() -> dict:
    return {
        "medidas": [{"valor": k, "etiqueta": m.titulo, "filtros": list(m.filtros or {})} for k, m in MEDIDAS.items()],
        "dimensiones": [{"valor": k, "etiqueta": e, "clinica": k in CLINICAS, "valores": valores_de(k)}
                        for k, e in DIMENSIONES.items()],
        "periodos": list(PERIODOS_FIJOS),
        "limite": LIMITE_TARJETAS,
    }


def validar(datos: dict) -> list[str]:
    """Errores de configuración (vacío si es válida). El servicio los devuelve como 422."""
    errores = []
    medida = MEDIDAS.get(datos["medida"])
    if medida is None:
        return ["Esa medida no existe."]
    dimension, valor = datos.get("filtro_dimension") or "", datos.get("filtro_valor") or ""
    if bool(dimension) != bool(valor):
        errores.append("Elegí la dimensión y el valor del filtro, o ninguno de los dos.")
    elif dimension:
        if dimension not in (medida.filtros or {}):
            errores.append("Esa medida no se puede filtrar por esa dimensión.")
        elif valor not in valores_de(dimension):
            errores.append("Ese valor no existe para el filtro elegido.")
    if dimension in CLINICAS and datos.get("periodo_dias"):
        errores.append("Con filtro por patología la tarjeta usa el período del tablero.")
    if datos.get("periodo_dias") and datos["periodo_dias"] not in PERIODOS_FIJOS:
        errores.append("Ese período no está disponible.")
    if datos.get("visual") not in VISUALES:
        errores.append("Esa forma de ver la tarjeta no existe.")
    return errores


def _consulta(tarjeta):
    medida = MEDIDAS[tarjeta.medida]
    consulta = medida.modelo.objects.filter(medida.base)
    if tarjeta.filtro_dimension:
        consulta = consulta.filter(**{medida.filtros[tarjeta.filtro_dimension]: tarjeta.filtro_valor})
    return medida, consulta


def _base(tarjeta):
    medida = MEDIDAS[tarjeta.medida]
    return medida, medida.modelo.objects.filter(medida.base)


def _desglose_clinico(tarjeta, rango) -> int | None:
    """Valor protegido de la patología elegida, tomado del desglose de TODAS las patologías (como «Estudios por
    patología»): así la complementaria entre patologías es la misma que publica la pestaña Clínica."""
    medida, base = _base(tarjeta)
    campo = medida.filtros["patologia"]
    conteos = dict(base.filter(rango.filtro(medida.fecha)).order_by().values_list(campo)
                   .annotate(n=Count("pk", distinct=True)))
    nombres = valores_de("patologia")
    return suprimir_desglose({n: conteos.get(n, 0) for n in nombres})[tarjeta.filtro_valor]


def _columna_clinica(tarjeta, rango, nivel, cubetas) -> list[int | None]:
    """Serie protegida de la patología elegida: columna de la tabla períodos × patologías suprimida en filas y
    columnas (`suprimir_tabla`), igual que «¿Cómo cambia en el tiempo lo que se estudia?»."""
    medida, base = _base(tarjeta)
    datos = c.serie(base, medida.fecha, rango, nivel, {"n": Count("pk", distinct=True)},
                    por=medida.filtros["patologia"])
    nombres = valores_de("patologia")
    tabla = suprimir_tabla([[datos.get((cub, n), {}).get("n", 0) for n in nombres] for cub in cubetas])
    i = nombres.index(tarjeta.filtro_valor)
    return [fila[i] for fila in tabla]


def _total(consulta, medida, rango) -> float:
    valor = consulta.filter(rango.filtro(medida.fecha)).aggregate(v=medida.agregado)["v"]
    return float(valor or 0)


def calcular(tarjeta, rango_tablero: c.Rango, hoy) -> dict:
    """Arma la tarjeta como indicador (número) o como gráfico (línea de tiempo), con la supresión que corresponde."""
    medida, consulta = _consulta(tarjeta)
    clinica = tarjeta.filtro_dimension in CLINICAS
    rango = (c.Rango(hoy - timedelta(days=tarjeta.periodo_dias - 1), hoy) if tarjeta.periodo_dias
             else rango_tablero)
    filtro_texto = (f"{DIMENSIONES[tarjeta.filtro_dimension]}: {tarjeta.filtro_valor}" if tarjeta.filtro_dimension
                    else "Sin filtro")
    periodo_texto = (f"Últimos {tarjeta.periodo_dias} días" if tarjeta.periodo_dias else "Período del tablero")
    base = {"id_tarjeta": tarjeta.id_tarjeta, "titulo": tarjeta.titulo, "medida": tarjeta.medida,
            "medida_titulo": medida.titulo, "filtro_dimension": tarjeta.filtro_dimension or None,
            "filtro_valor": tarjeta.filtro_valor or None, "periodo_dias": tarjeta.periodo_dias,
            "visual": tarjeta.visual, "orden": tarjeta.orden, "descripcion": f"{filtro_texto} · {periodo_texto}",
            "indicador": None, "grafico": None}
    clave = f"tarjeta.{tarjeta.id_tarjeta}"
    if tarjeta.visual == "numero":
        if clinica:
            # Mismo valor protegido que publica la pestaña (desglose de todas las patologías con complementaria).
            protegido, protegido_ant = _desglose_clinico(tarjeta, rango), _desglose_clinico(tarjeta, rango.anterior())
            actual, anterior = float(protegido or 0), float(protegido_ant or 0)
            oculto = protegido is None
            sin_variacion = oculto or protegido_ant is None or not anterior
        else:
            actual = _total(consulta, medida, rango)
            anterior = _total(consulta, medida, rango.anterior())
            oculto, sin_variacion = False, not anterior
        base["indicador"] = {
            "clave": clave, "titulo": tarjeta.titulo, "pregunta": medida.titulo,
            "valor": None if oculto else round(actual, 2), "formato": medida.formato,
            "variacion": None if sin_variacion else round(100 * (actual - anterior) / anterior, 1),
            "suprimido": bool(oculto), "no_medible": False,
            "nota": (f"Los valores con menos de {MINIMO} casos se ocultan para proteger la privacidad."
                     if oculto else None),
        }
        return base
    nivel = c.nivel_automatico(rango)
    if clinica and nivel not in NIVELES_CLINICOS:
        nivel = "mes"
    elif nivel not in c.niveles_validos(rango):
        nivel = c.niveles_validos(rango)[0]
    cubetas = c.cubetas(rango, nivel)
    suprimidos = False
    if clinica:
        # Misma tabla protegida que la pestaña Clínica (filas y columnas), no la columna suelta.
        columna = _columna_clinica(tarjeta, rango, nivel, cubetas)
        crudos = c.serie(consulta, medida.fecha, rango, nivel, {"v": medida.agregado})
        suprimidos = any(v is None and (crudos.get(cub, {}).get("v") or 0) > 0 for cub, v in zip(cubetas, columna))
        valores = dict(zip(cubetas, columna))
    else:
        datos = c.serie(consulta, medida.fecha, rango, nivel, {"v": medida.agregado})
        valores = {cub: float(datos.get(cub, {}).get("v") or 0) for cub in cubetas}
    base["grafico"] = {
        "clave": clave, "titulo": tarjeta.titulo, "pregunta": medida.titulo, "tipo": "linea", "eje": "periodo",
        "eje_etiqueta": "Período", "series": [{"clave": "valor", "etiqueta": medida.titulo}],
        "datos": [{"periodo": c.etiqueta_cubeta(cub, nivel), "valor": valores[cub]} for cub in cubetas],
        "formato": medida.formato, "hay_suprimidos": suprimidos, "no_medible": False, "estimacion": False,
        "nota": (f"Los valores con menos de {MINIMO} casos se ocultan para proteger la privacidad."
                 if suprimidos else None),
        "niveles": {"tiempo": False, "tiempo_actual": nivel, "validos": [], "tiempo_propio": False,
                    "dimensiones": [], "dimension_actual": None, "circular": None},
    }
    return base
