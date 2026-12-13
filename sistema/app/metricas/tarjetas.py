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
from config.errores import RecursoNoEncontrado

from .jerarquias import JERARQUIAS, Eje, seleccion
from .pestanas import mascara, por_miembro
from .privacidad import MINIMO

VISUALES = ("numero", "linea")
PERIODOS_FIJOS = (7, 30, 90, 180, 365)
NIVELES_CLINICOS = ("mes", "trimestre", "semestre", "anio")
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
    ejes: tuple = ()              # jerarquías por las que se desglosa la tarjeta (roll-up y drill-down)


MEDIDAS: dict[str, Medida] = {
    "estudios_solicitados": Medida("Estudios solicitados", dw.HechoEstudio, "fecha_alta", Count("pk", distinct=True),
                                   filtros={"patologia": "patologias__patologia__nombre", "centro": "centro__nombre",
                                            "provincia": "centro__provincia"},
                                   ejes=(Eje("patologia", "patologias__patologia"), Eje("geografia", "centro"),
                                         Eje("edad", "edad"), Eje("medico", "medico"), Eje("tiempo", "fecha_alta", "anio"))),
    "estudios_informados": Medida("Estudios informados", dw.HechoEstudio, "fecha_informe", Count("pk", distinct=True),
                                  filtros={"patologia": "patologias__patologia__nombre", "centro": "centro__nombre",
                                           "provincia": "centro__provincia"},
                                  ejes=(Eje("patologia", "patologias__patologia"), Eje("geografia", "centro"),
                                        Eje("edad", "edad"), Eje("medico", "medico"),
                                        Eje("tiempo", "fecha_informe", "anio"))),
    "recaudacion": Medida("Dinero recaudado (USD)", dw.HechoPago, "fecha", Sum("importe_neto"), formato="dinero",
                          filtros={"medio": "medio"},
                          ejes=(Eje("medio"), Eje("cuotas"), Eje("medico", "medico"), Eje("tiempo", "fecha", "anio"))),
    "pagos": Medida("Pagos registrados", dw.HechoPago, "fecha", Count("pk"), filtros={"medio": "medio"},
                    ejes=(Eje("medio"), Eje("cuotas"), Eje("medico", "medico"), Eje("tiempo", "fecha", "anio"))),
    "muestras": Medida("Muestras tomadas", dw.HechoMuestra, "fecha_toma", Count("pk"),
                       filtros={"centro": "centro__nombre", "provincia": "centro__provincia"},
                       ejes=(Eje("geografia", "centro"), Eje("transportista", "transportista"),
                             Eje("tiempo", "fecha_toma", "anio"))),
    "muestras_insuficientes": Medida("Muestras con menos de 2 ml", dw.HechoMuestra, "fecha_toma", Count("pk"),
                                     filtros={"centro": "centro__nombre", "provincia": "centro__provincia"},
                                     base=Q(insuficiente=True),
                                     ejes=(Eje("geografia", "centro"), Eje("tiempo", "fecha_toma", "anio"))),
    "turnos": Medida("Turnos tomados", dw.HechoTurno, "fecha", Count("pk"),
                     filtros={"centro": "centro__nombre", "provincia": "centro__provincia"}, base=Q(cancelado=False),
                     ejes=(Eje("geografia", "centro"), Eje("hora", "", "franja"), Eje("tiempo", "fecha", "anio"))),
    "inasistencias": Medida("Inasistencias", dw.HechoTurno, "fecha", Count("pk"),
                            filtros={"centro": "centro__nombre", "provincia": "centro__provincia"},
                            base=Q(inasistencia=True),
                            ejes=(Eje("geografia", "centro"), Eje("hora", "", "franja"),
                                  Eje("tiempo", "fecha", "anio"))),
    "pacientes_nuevos": Medida("Pacientes nuevos", dw.HechoPaciente, "fecha_alta", Count("pk"), filtros={},
                               ejes=(Eje("edad", "edad"), Eje("geografia", "centro"),
                                     Eje("medico", "medico_alta"), Eje("sospecha"),
                                     Eje("tiempo", "fecha_alta", "anio"))),
    "lotes_enviados": Medida("Lotes enviados a la Facility", dw.HechoLote, "fecha_listo", Count("pk"), filtros={},
                             ejes=(Eje("completitud"), Eje("lote"), Eje("tiempo", "fecha_listo", "anio"))),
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
        return sorted(set(dw.HechoPago.objects.values_list("medio", flat=True))) or ["Mercado Pago"]
    return []


def opciones() -> dict:
    return {
        "medidas": [{"valor": k, "etiqueta": m.titulo, "filtros": list(m.filtros or {}),
                     "jerarquias": [e.jerarquia for e in m.ejes]} for k, m in MEDIDAS.items()],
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


def _seleccion_clinica(medida):
    """El nivel «patología» de la jerarquía clínica sobre el hecho de la medida."""
    return seleccion((Eje("patologia", medida.filtros["patologia"].removesuffix("__nombre")),), None, None)


def _desglose_clinico(tarjeta, rango) -> int | None:
    """Valor protegido de la patología elegida: la misma protección de la jerarquía completa que usa la pestaña
    Clínica (`pestanas.mascara`), así la tarjeta no permite despejar lo que la pestaña oculta."""
    medida, base = _base(tarjeta)
    consulta = base.filter(rango.filtro(medida.fecha))
    oculto = mascara(_seleccion_clinica(medida), consulta, medida.agregado)
    if oculto(tarjeta.filtro_valor):
        return None
    return consulta.filter(**{medida.filtros["patologia"]: tarjeta.filtro_valor}).aggregate(n=medida.agregado)["n"]


def _columna_clinica(tarjeta, rango, nivel, cubetas) -> list[int | None]:
    """Serie protegida de la patología elegida, como «¿Cómo cambia en el tiempo lo que se estudia?»."""
    medida, base = _base(tarjeta)
    oculto = mascara(_seleccion_clinica(medida), base, medida.agregado, rango=rango, fecha_fk=medida.fecha,
                     nivel_tiempo=nivel)
    datos = c.serie(base.filter(**{medida.filtros["patologia"]: tarjeta.filtro_valor}), medida.fecha, rango, nivel,
                    {"n": medida.agregado})
    return [None if oculto(tarjeta.filtro_valor, j) else datos.get(cub, {}).get("n") or 0
            for j, cub in enumerate(cubetas)]


def _total(consulta, medida, rango) -> float:
    valor = consulta.filter(rango.filtro(medida.fecha)).aggregate(v=medida.agregado)["v"]
    return float(valor or 0)


def ejes_de(tarjeta) -> tuple:
    """Jerarquías por las que se desglosa una tarjeta. D-41: la patología no se cruza con otro atributo, así que una
    tarjeta filtrada por patología no se desglosa y una filtrada por centro o provincia no se abre por patología."""
    if tarjeta.filtro_dimension in CLINICAS:
        return ()
    ejes = MEDIDAS[tarjeta.medida].ejes
    if tarjeta.filtro_dimension in ("centro", "provincia"):
        ejes = tuple(e for e in ejes if e.jerarquia != "patologia")
    return ejes


def desglosar(tarjeta, rango_tablero: c.Rango, hoy, jerarquia=None, nivel=None, filtros=None) -> dict:
    """Roll-up y drill-down de una tarjeta propia: su valor repartido por el nivel elegido de una jerarquía. Respeta el
    filtro propio de la tarjeta y la supresión de la jerarquía (las sensibles)."""
    from .desglose import finalizar, proteccion
    medida, consulta = _consulta(tarjeta)
    if not ejes_de(tarjeta):
        raise RecursoNoEncontrado("Ese indicador no se puede desglosar.")
    rango = (c.Rango(hoy - timedelta(days=tarjeta.periodo_dias - 1), hoy) if tarjeta.periodo_dias
             else rango_tablero)
    ejes = tuple(Eje(e.jerarquia, e.prefijo, e.defecto or JERARQUIAS[e.jerarquia].niveles[1].clave)
                 for e in ejes_de(tarjeta))
    sel = seleccion(ejes, jerarquia, nivel, filtros, estricto=True)
    consulta = consulta.filter(rango.filtro(medida.fecha))
    datos = por_miembro(sel, consulta, {"v": medida.agregado, "n": Count("pk", distinct=True)})
    valores = {k: round(float(d["v"] or 0), 2) for k, d in datos.items()}
    casos = {k: d["n"] or 0 for k, d in datos.items()}
    return finalizar(sel, valores, casos, cuenta=medida.formato == "entero", siempre=False, formato=medida.formato,
                     oculto=proteccion(sel, False, [(consulta, Count("pk", distinct=True))]),
                     titulo=tarjeta.titulo, clave=f"tarjeta.{tarjeta.id_tarjeta}",
                     pregunta=f"{medida.titulo}, según la jerarquía elegida.")


def calcular(tarjeta, rango_tablero: c.Rango, hoy, tiempo: str | None = None) -> dict:
    """Arma la tarjeta como indicador (número) o como gráfico (línea de tiempo), con la supresión que corresponde.
    `tiempo`: nivel pedido para la línea (roll-up o drill-down de tiempo); si no vale, el automático."""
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
            "jerarquias": [{"valor": e.jerarquia, "etiqueta": e.def_jerarquia.etiqueta} for e in ejes_de(tarjeta)],
        }
        return base
    permitidos = [n for n in c.niveles_validos(rango) if not clinica or n in NIVELES_CLINICOS]
    nivel = c.nivel_automatico(rango)
    if tiempo in permitidos:
        nivel = tiempo
    elif nivel not in permitidos:
        nivel = "mes" if "mes" in permitidos else permitidos[0]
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
        "niveles": {"tiempo": True, "tiempo_actual": nivel, "validos": permitidos, "tiempo_propio": False,
                    "jerarquias": [], "categoria": None, "drill": None, "circular": None},
    }
    return base
