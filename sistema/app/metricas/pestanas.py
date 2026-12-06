"""Armado de cada pestaña del tablero de la Dirección (D-41) leyendo **solo el almacén de datos** (esquema estrella,
`almacen/`). Solo agregados, con supresión de valores chicos.

Cada gráfico se declara en `GRAFICOS` con su pestaña, su función y los niveles de agregación que admite:
- `tiempo`: la serie se puede ver por día, semana, mes, trimestre o año (jerarquía de DimFecha). La pestaña fija un
  nivel para todos sus gráficos de tiempo y cada gráfico puede tener el suyo.
- `dimensiones`: categorías alternativas sobre la misma medida (centro → provincia, estado → etapa, médico →
  especialidad, total → medio de pago).
Las métricas de estado («foto actual») son las de la última carga del almacén."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from statistics import median

from django.db.models import Count, Max, Q, Sum

from almacen import consultas as c
from almacen import models as dw

from .armado import grafico, indicador, no_medible
from .catalogo import UMBRAL_ESTANCADO_DIAS
from .privacidad import (
    MINIMO, hubo_supresion, porcentaje_protegido, suprimir, suprimir_desglose, suprimir_tabla, tasa_clinica_protegida,
)
from .proyecciones import tendencia_lineal
from almacen.extraccion import percentil

BLOQUES_POR_DIA = 36          # Firme: de 9 a 18, bloques de 15 minutos (O30, V07)
HORAS_AGENDA = range(9, 18)
DIAS_SEMANA = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
ESTADOS_ACTIVOS = ~Q(estado_id="Informado")
DATOS_CRUDOS = "Datos crudos recibidos desde la Facility de secuenciación"
EN_ANALISIS = "En análisis de un bioinformático"


@dataclass
class Contexto:
    rango: c.Rango
    nivel: str                                         # nivel de tiempo de la pestaña
    ahora_carga: date                                  # día de la última carga (foto actual)
    umbrales: dict = field(default_factory=dict)
    propios: dict = field(default_factory=dict)        # {clave: {"tiempo", "dimension", "circular"}} del Director/a
    ocultos: list = field(default_factory=list)        # ocultas en su pestaña y no fijadas en Inicio (no se calculan)
    validos: list = field(default_factory=list)        # niveles de tiempo válidos para el rango (se calcula una vez)

    def validos_de(self, clave: str) -> list[str]:
        """Niveles de tiempo que admite un gráfico: los propios de su definición (p. ej. proyecciones: semana o mes)
        o los válidos para el rango elegido."""
        propios = GRAFICOS[clave].niveles
        return list(propios) if propios else (self.validos or c.niveles_validos(self.rango))

    def tiempo_propio(self, clave: str) -> str | None:
        """El nivel guardado del gráfico, solo si es válido para él en el rango actual."""
        propio = (self.propios.get(clave) or {}).get("tiempo")
        return propio if propio in self.validos_de(clave) else None

    def tiempo(self, clave: str) -> str:
        validos = self.validos_de(clave)
        return self.tiempo_propio(clave) or (self.nivel if self.nivel in validos else
                                             ("mes" if "mes" in validos else validos[0]))

    def dimension(self, clave: str) -> str:
        opciones = [v for v, _ in GRAFICOS[clave].dimensiones]
        propia = (self.propios.get(clave) or {}).get("dimension")
        return propia if propia in opciones else opciones[0]


@dataclass(frozen=True)
class DefGrafico:
    pestana: str
    funcion: object
    tiempo: bool = False
    dimensiones: tuple = ()
    niveles: tuple | None = None        # niveles de tiempo fijos del gráfico (None: los válidos para el rango)
    distribucion: bool = False    # partes excluyentes de un total (cada caso en una sola categoría)
    temporal: bool = False        # eje temporal no calendario (día de la semana, hora del día)


def _numero(valor: float, decimales: int = 1) -> str:
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _duraciones(valores) -> dict:
    """Mediana y p90; con menos de MINIMO casos no se informan (serían de uno o pocos Estudios identificables)."""
    limpios = [v for v in valores if v is not None]
    ocultar = len(limpios) < MINIMO
    return {"n": len(limpios), "mediana": None if ocultar else round(median(limpios), 1),
            "p90": None if ocultar else percentil(limpios, 90), "suprimido": 0 < len(limpios) < MINIMO}


def _redondear(valor):
    return 0 if valor is None else round(float(valor), 2)


def _serie_filas(ctx, clave, consulta, fecha_fk, medidas, nombres):
    """Filas de una serie de tiempo al nivel elegido para el gráfico, con todas las cubetas del período."""
    nivel = ctx.tiempo(clave)
    datos = c.serie(consulta, fecha_fk, ctx.rango, nivel, medidas)
    return [{"periodo": c.etiqueta_cubeta(cub, nivel),
             **{n: _redondear(datos.get(cub, {}).get(m)) for m, n in nombres.items()}}
            for cub in c.cubetas(ctx.rango, nivel)]


def _conteo(consulta, campo) -> dict:
    return dict(consulta.order_by().values(campo).annotate(n=Count("pk")).values_list(campo, "n"))


# =================================================================== Estudios y circuito
def indicadores_estudios(ctx: Contexto):
    r, ant = ctx.rango, ctx.rango.anterior()
    hechos = dw.HechoEstudio.objects
    altas = hechos.filter(r.filtro("fecha_alta")).count()
    ya_informados = hechos.filter(r.filtro("fecha_alta"), fecha_informe__isnull=False).count()
    duraciones = _duraciones(hechos.filter(r.filtro("fecha_informe")).values_list("dias_alta_informe", flat=True))
    umbral = ctx.umbrales.get("umbral_estancado_dias", UMBRAL_ESTANCADO_DIAS)
    return [
        indicador("estudios.altas", "¿Cuántos estudios se solicitaron en el período?", altas,
                  anterior=hechos.filter(ant.filtro("fecha_alta")).count()),
        indicador("estudios.informados", "¿Cuántos estudios se informaron en el período?",
                  hechos.filter(r.filtro("fecha_informe")).count(),
                  anterior=hechos.filter(ant.filtro("fecha_informe")).count()),
        indicador("estudios.pct_informados", "De los estudios solicitados en el período, ¿cuántos ya tienen informe?",
                  round(100 * ya_informados / altas, 1) if altas else None, formato="porcentaje"),
        indicador("estudios.alta_a_informe", "¿Cuánto espera un paciente su resultado (mediana)?",
                  duraciones["mediana"], formato="dias", suprimido=duraciones["suprimido"],
                  nota=(f"p90: {_numero(duraciones['p90'])} días · {duraciones['n']} estudios informados en el período."
                        if duraciones["p90"] is not None else None if duraciones["suprimido"]
                        else "Sin estudios informados en el período.")),
        indicador("estudios.estancados", f"¿Cuántos estudios llevan más de {umbral} días en la misma situación?",
                  hechos.filter(ESTADOS_ACTIVOS, dias_en_estado__gt=umbral).count(),
                  nota="Umbral configurable en «Configurar tablero»; no es un plazo del laboratorio."),
    ]


def g_estudios_serie(ctx, clave):
    filas = _serie_filas(ctx, clave, dw.AgregadoEstudiosDia.objects, "fecha",
                         {"a": Sum("solicitados"), "i": Sum("informados")}, {"a": "solicitados", "i": "informados"})
    return grafico(clave, "¿Cuántos estudios se solicitan e informan, y cuándo hay más actividad?", "linea", "periodo",
                   [("solicitados", "Solicitados"), ("informados", "Informados")], filas)


def _orden_etapas() -> list[str]:
    return list(dict.fromkeys(dw.DimEstado.objects.order_by("orden").values_list("etapa", flat=True)))


def g_estudios_por_estado(ctx, clave):
    if ctx.dimension(clave) == "etapa":
        conteo = _conteo(dw.HechoEstudio.objects, "estado__etapa")
        datos = [{"estado": e, "cantidad": conteo.get(e, 0)} for e in _orden_etapas()]
    else:
        conteo = _conteo(dw.HechoEstudio.objects, "estado")
        datos = [{"estado": e, "cantidad": conteo.get(e, 0)}
                 for e in dw.DimEstado.objects.order_by("orden").values_list("estado", flat=True)]
    return grafico(clave, "¿Dónde está hoy cada estudio?", "barras", "estado", [("cantidad", "Estudios")], datos,
                   nota="A la fecha de la última carga. En «Etapa», Facility agrupa En viaje y Siendo procesado; por "
                        "«Estado» se ven por separado.")


def g_estudios_por_etapa(ctx, clave):
    conteo = _conteo(dw.HechoEstudio.objects, "estado__etapa")
    return grafico(clave, "¿En qué etapa del circuito se concentran los estudios?", "dona", "etapa",
                   [("cantidad", "Estudios")], [{"etapa": e, "cantidad": conteo.get(e, 0)} for e in _orden_etapas()],
                   nota="A la fecha de la última carga.")


def g_proxima_accion(ctx, clave):
    filas = list(dw.HechoEstudio.objects.filter(ESTADOS_ACTIVOS).order_by().values("accion", "responsable")
                 .annotate(cantidad=Count("pk")).order_by("-cantidad"))
    return grafico(clave, "¿Qué hace falta para que avance cada estudio y quién lo hace?", "barras_horizontales",
                   "accion", [("cantidad", "Estudios")], filas,
                   nota="Estudios no informados, a la fecha de la última carga. Criterio derivado del estado, el pago, "
                        "la autorización, el turno, la muestra y el lote.")


def g_pendiente_mas_antiguo(ctx, clave):
    filas = [{**f, "dias_max": round(f["dias_max"] or 0)} for f in
             dw.HechoEstudio.objects.filter(ESTADOS_ACTIVOS).order_by().values("accion", "responsable")
             .annotate(cantidad=Count("pk"), dias_max=Max("dias_en_estado")).order_by("-dias_max")]
    return grafico(clave, "¿Qué actividad tiene el pendiente más viejo?", "tabla", "accion",
                   [("responsable", "Responsable"), ("cantidad", "Estudios"), ("dias_max", "Días del más antiguo")],
                   filas, nota="Días desde que el estudio entró en su estado actual, a la fecha de la última carga.")


def g_tramos(ctx, clave):
    por_orden, nombres = defaultdict(list), {}
    for tramo, orden in dw.HechoTramo.objects.order_by("orden").values_list("tramo", "orden").distinct():
        nombres[orden] = tramo
    for orden, dias in dw.HechoTramo.objects.filter(ctx.rango.filtro("fecha_fin")).values_list("orden", "dias"):
        por_orden[orden].append(dias)
    filas, suprimidos = [], False
    for orden, nombre in sorted(nombres.items()):
        r = _duraciones(por_orden.get(orden, []))
        suprimidos |= r["suprimido"]
        filas.append({"tramo": nombre, "mediana": r["mediana"], "p90": r["p90"], "casos": r["n"]})
    return grafico(clave, "¿Qué tramo del circuito demora más?", "barras", "tramo", [("mediana", "Mediana"), ("p90", "p90")],
                   filas, formato="dias", hay_suprimidos=suprimidos,
                   nota="Tramos terminados en el período. No se miden los pasos administrativos ni En viaje → Siendo "
                        "procesado (no quedan registrados).")


def g_flujo(ctx, clave):
    return no_medible(clave, "¿Cómo se mueven los estudios entre estados, con sus retornos?", "barras",
                      "No medible por ahora: el historial no registra todos los cambios de estado (por ejemplo, el paso "
                      "a Pendiente de autorización).")


# =================================================================== Ingresos
def indicadores_ingresos(ctx: Contexto):
    r, ant = ctx.rango, ctx.rango.anterior()
    actual = dw.HechoPago.objects.filter(r.filtro("fecha")).aggregate(m=Sum("importe_neto"), n=Count("pk"))
    previo = dw.HechoPago.objects.filter(ant.filtro("fecha")).aggregate(m=Sum("importe_neto"))
    total = float(actual["m"] or 0)
    ultimas = dw.HechoAutorizacion.objects.filter(r.filtro("fecha"), es_ultima=True)
    decisiones = ultimas.count()
    return [
        indicador("ingresos.recaudado", "¿Cuánto se cobró en el período (USD, neto de cupones)?", round(total, 2),
                  formato="dinero", anterior=float(previo["m"] or 0),
                  nota="Suma de los pagos registrados. No incluye lo que cubren las obras sociales (no está modelado)."),
        indicador("ingresos.ticket_promedio", "¿Cuánto se cobra en promedio por pago?",
                  round(total / actual["n"], 2) if actual["n"] else None, formato="dinero"),
        indicador("ingresos.tasa_autorizacion", "¿Qué porcentaje de las decisiones de obra social fueron favorables?",
                  porcentaje_protegido(ultimas.filter(resultado="Autorizada").count(), decisiones),
                  formato="porcentaje", suprimido=0 < decisiones < 5, nota="Última decisión de cada estudio en el período."),
    ]


def g_ingresos_serie(ctx, clave):
    if ctx.dimension(clave) == "medio":
        nivel = ctx.tiempo(clave)
        datos = c.serie(dw.AgregadoIngresosDia.objects, "fecha", ctx.rango, nivel, {"m": Sum("monto")}, por="medio")
        medios = sorted({medio for _, medio in datos})
        claves = {medio: f"m{i}" for i, medio in enumerate(medios)}
        filas = [{"periodo": c.etiqueta_cubeta(cub, nivel),
                  **{claves[medio]: _redondear(datos.get((cub, medio), {}).get("m")) for medio in medios}}
                 for cub in c.cubetas(ctx.rango, nivel)]
        return grafico(clave, "¿Cómo evoluciona lo recaudado?", "barras_apiladas", "periodo",
                       [(claves[medio], medio) for medio in medios], filas, formato="dinero")
    filas = _serie_filas(ctx, clave, dw.AgregadoIngresosDia.objects, "fecha", {"m": Sum("monto")}, {"m": "monto"})
    return grafico(clave, "¿Cómo evoluciona lo recaudado?", "barras", "periodo", [("monto", "USD")], filas,
                   formato="dinero")


def g_medios_pago(ctx, clave):
    medios = _conteo(dw.HechoPago.objects.filter(ctx.rango.filtro("fecha")), "medio")
    autorizadas = dw.HechoAutorizacion.objects.filter(ctx.rango.filtro("fecha"), es_ultima=True,
                                                      resultado="Autorizada").count()
    return grafico(clave, "¿Por qué vía se habilitan económicamente los estudios?", "dona", "medio",
                   [("cantidad", "Pagos y autorizaciones")],
                   [{"medio": "Mercado Pago", "cantidad": medios.get("Mercado Pago", 0)},
                    {"medio": "Otros pagos particulares", "cantidad": medios.get("Otros pagos particulares", 0)},
                    {"medio": "Obras sociales autorizadas", "cantidad": autorizadas}])


def g_decisiones_os(ctx, clave):
    ultimas = dw.HechoAutorizacion.objects.filter(ctx.rango.filtro("fecha"), es_ultima=True)
    sin_decision = dw.HechoEstudio.objects.filter(accion="Registrar la decisión de la obra social").count()
    return grafico(clave, "¿Cómo se resuelven las autorizaciones de obra social?", "barras", "decision",
                   [("cantidad", "Estudios")],
                   [{"decision": "Autorizadas", "cantidad": ultimas.filter(resultado="Autorizada").count()},
                    {"decision": "Rechazadas", "cantidad": ultimas.filter(resultado="Rechazada").count()},
                    {"decision": "En Pendiente de autorización sin decisión", "cantidad": sin_decision}],
                   nota="Las decisiones son del período; los estudios sin decisión, de la última carga.")


def g_conversion(ctx, clave):
    emitidos = dw.HechoPresupuesto.objects.filter(ctx.rango.filtro("fecha"))
    return grafico(clave, "¿Cuántos presupuestos emitidos terminan pagados o autorizados?", "barras", "etapa",
                   [("cantidad", "Presupuestos")],
                   [{"etapa": "Presupuestos emitidos", "cantidad": emitidos.count()},
                    {"etapa": "Pagados o autorizados", "cantidad": emitidos.filter(habilitado=True).count()}],
                   nota="Presupuestos emitidos en el período y su situación a la fecha de la última carga.")


def g_cuotas(ctx, clave):
    cuotas = _conteo(dw.HechoPago.objects.filter(ctx.rango.filtro("fecha")), "cuotas")
    return grafico(clave, "¿En cuántas cuotas se paga?", "barras", "cuotas", [("cantidad", "Pagos")],
                   [{"cuotas": f"{k} cuota{'s' if k != 1 else ''}", "cantidad": v} for k, v in sorted(cuotas.items())])


def g_tasa_por_os(ctx, clave):
    return no_medible(clave, "¿Qué obras sociales autorizan más?", "barras",
                      "No medible por ahora: una decisión Rechazada no guarda la obra social, así que no hay denominador "
                      "por obra social.")


# =================================================================== Clínica y genómica
def indicadores_clinica(ctx: Contexto):
    estudios = dw.HechoEstudio.objects.filter(ctx.rango.filtro("fecha_alta"))
    con_res = estudios.exclude(resultado="")
    total, positivos = con_res.count(), con_res.filter(resultado="Positivo").count()
    pompe = estudios.filter(pompe_urgente_alta=True).count()
    tasa = tasa_clinica_protegida(positivos, total)
    return [
        indicador("clinica.tasa_positivos", "¿Qué proporción de los estudios con resultado dio positivo?", tasa,
                  formato="porcentaje", suprimido=total > 0 and tasa is None,
                  nota="El resultado es del estudio completo; el sistema no infiere un diagnóstico definitivo."),
        indicador("clinica.pompe_urgente", "¿Cuántos estudios de Pompe urgente (menores de 4 meses) hubo?",
                  suprimir(pompe), suprimido=suprimir(pompe) is None and pompe > 0,
                  nota="Edad evaluada a la fecha de alta del estudio."),
    ]


def _nombres_patologias() -> list[str]:
    return list(dw.DimPatologia.objects.order_by("id_patologia").values_list("nombre", flat=True))


def g_por_patologia(ctx, clave):
    nombres = _nombres_patologias()
    puente = dw.PuenteEstudioPatologia.objects.filter(ctx.rango.filtro("estudio__fecha_alta"))
    presuntivos = _conteo(dw.HechoPresuntivo.objects.filter(ctx.rango.filtro("fecha_alta")), "patologia__nombre")
    investigados = _conteo(puente, "patologia__nombre")
    positivos = _conteo(puente.filter(estudio__resultado="Positivo"), "patologia__nombre")
    pre = suprimir_desglose({n: presuntivos.get(n, 0) for n in nombres})
    inv = suprimir_desglose({n: investigados.get(n, 0) for n in nombres})
    pos = suprimir_desglose({n: positivos.get(n, 0) for n in nombres})
    return grafico(clave, "¿Qué patologías se sospechan, se investigan y dan resultado positivo?", "barras", "patologia",
                   [("presuntivos", "Presuntivos"), ("investigados", "Investigados"),
                    ("positivos", "Con resultado positivo")],
                   [{"patologia": n, "presuntivos": pre[n], "investigados": inv[n], "positivos": pos[n]} for n in nombres],
                   hay_suprimidos=hubo_supresion(pre, inv, pos),
                   nota="Un estudio con varias patologías cuenta en cada una; «con resultado positivo» no es un "
                        "diagnóstico confirmado de esa patología.")


def g_evolucion_patologias(ctx, clave):
    """Estudios investigados (o diagnósticos presuntivos) por patología en cada período. Cruce clínico × tiempo:
    supresión de valores chicos dentro de cada período (con complementaria)."""
    nivel = ctx.tiempo(clave)
    if ctx.dimension(clave) == "presuntivos":
        consulta, fecha_fk, campo = dw.HechoPresuntivo.objects, "fecha_alta", "patologia__nombre"
    else:
        consulta, fecha_fk, campo = dw.PuenteEstudioPatologia.objects, "estudio__fecha_alta", "patologia__nombre"
    datos = c.serie(consulta, fecha_fk, ctx.rango, nivel, {"n": Count("pk")}, por=campo)
    nombres = _nombres_patologias()
    claves = {n: f"p{i}" for i, n in enumerate(nombres)}
    cubetas = c.cubetas(ctx.rango, nivel)
    # Supresión sobre la tabla completa (períodos × Patologías): el total por Patología se ve en «Estudios por
    # patología», así que la complementaria tiene que cubrir también las columnas.
    tabla = suprimir_tabla([[datos.get((cub, n), {}).get("n", 0) for n in nombres] for cub in cubetas])
    suprimidos = any(v is None and datos.get((cub, n), {}).get("n", 0) > 0
                     for cub, fila in zip(cubetas, tabla) for n, v in zip(nombres, fila))
    sin_publicar = suprimidos and all(v is None for fila in tabla for v in fila)
    filas = [{"periodo": c.etiqueta_cubeta(cub, nivel), **{claves[n]: v for n, v in zip(nombres, fila)}}
             for cub, fila in zip(cubetas, tabla)]
    return grafico(clave, "¿Cómo cambia en el tiempo lo que se estudia?", "barras_apiladas", "periodo",
                   [(claves[n], n) for n in nombres], filas, hay_suprimidos=suprimidos,
                   nota=("Pocos casos en el período: no se pueden mostrar sin permitir deducir valores, así que se "
                         "ocultan todos. Probá un período más largo o un nivel mayor." if sin_publicar
                         else "Un estudio con varias patologías cuenta en cada una." + (
                             " Algunas celdas de 5 o más también se ocultan para proteger a las de menos de 5."
                             if suprimidos else "")))


def g_positivos_por_patologia(ctx, clave):
    puente = dw.PuenteEstudioPatologia.objects.filter(ctx.rango.filtro("estudio__fecha_alta")).exclude(
        estudio__resultado="")
    total = _conteo(puente, "patologia__nombre")
    positivos = _conteo(puente.filter(estudio__resultado="Positivo"), "patologia__nombre")
    tasas = [{"patologia": n, "porcentaje": tasa_clinica_protegida(positivos.get(n, 0), total.get(n, 0))}
             for n in _nombres_patologias()]
    return grafico(clave, "¿Qué porcentaje de los estudios de cada patología dio positivo?", "barras", "patologia",
                   [("porcentaje", "% positivo")], tasas, formato="porcentaje",
                   hay_suprimidos=any(f["porcentaje"] is None and total.get(f["patologia"], 0) for f in tasas))


def g_clasificacion_variantes(ctx, clave):
    conteo = suprimir_desglose(_conteo(dw.HechoVariante.objects.filter(ctx.rango.filtro("fecha")), "clasificacion"))
    return grafico(clave, "¿Cómo se clasifican las variantes registradas?", "barras", "clasificacion",
                   [("cantidad", "Variantes")], [{"clasificacion": k, "cantidad": v} for k, v in sorted(conteo.items())],
                   hay_suprimidos=hubo_supresion(conteo),
                   nota="Variantes de los informes publicados en el período. Puede faltar la clasificación cuando la API "
                        "no la informa.")


def g_tipo_sospecha(ctx, clave):
    # Las dos categorías válidas (Clínica y Familiar, fase 06) siempre presentes, con 0 si faltan: así una retención
    # por pocos casos no revela cuál de las dos tenía todos los Pacientes.
    crudo = {"Clínica": 0, "Familiar": 0}
    for k, v in _conteo(dw.HechoPaciente.objects.filter(ctx.rango.filtro("fecha_alta")), "tipo_sospecha").items():
        crudo[k or "Sin dato"] = crudo.get(k or "Sin dato", 0) + v
    conteo = suprimir_desglose(crudo)
    return grafico(clave, "¿La sospecha es clínica o familiar?", "dona", "tipo", [("cantidad", "Pacientes")],
                   [{"tipo": k, "cantidad": v} for k, v in conteo.items()], hay_suprimidos=hubo_supresion(conteo))


def g_sintomas(ctx, clave):
    top = list(dw.HechoSintoma.objects.filter(ctx.rango.filtro("fecha_alta")).order_by().values("sintoma")
               .annotate(n=Count("pk")).order_by("-n")[:10])
    datos = {f["sintoma"]: suprimir(f["n"]) for f in top}
    return grafico(clave, "¿Qué síntomas se registran más al dar de alta pacientes?", "barras_horizontales", "sintoma",
                   [("cantidad", "Pacientes")], [{"sintoma": k, "cantidad": v} for k, v in datos.items()],
                   hay_suprimidos=hubo_supresion(datos))


# =================================================================== Extracciones
CENTRO_O_PROVINCIA = (("centro", "Centro"), ("provincia", "Provincia"))


def _capacidad_por_centro(rango: c.Rango) -> int:
    dias = dw.DimFecha.objects.filter(fecha__gte=rango.desde, fecha__lte=rango.hasta, es_habil=True).count()
    return dias * BLOQUES_POR_DIA


def _campo_centro(ctx, clave, prefijo="centro"):
    return f"{prefijo}__provincia" if ctx.dimension(clave) == "provincia" else f"{prefijo}__nombre"


def indicadores_extracciones(ctx: Contexto):
    muestras = dw.AgregadoMuestrasDia.objects.filter(ctx.rango.filtro("fecha")).aggregate(
        v=Sum("con_volumen"), i=Sum("insuficientes"))
    turnos = dw.AgregadoTurnosDia.objects.filter(ctx.rango.filtro("fecha")).aggregate(
        t=Sum("turnos"), ca=Sum("cancelados"), ina=Sum("inasistencias"))
    con_volumen, insuficientes = muestras["v"] or 0, muestras["i"] or 0
    tomados = turnos["t"] or 0
    total = tomados + (turnos["ca"] or 0)
    capacidad = _capacidad_por_centro(ctx.rango) * dw.DimCentro.objects.count()
    return [
        indicador("extracciones.menos_2ml", "¿Qué porcentaje de las muestras no alcanzó los 2 ml?",
                  round(100 * insuficientes / con_volumen, 1) if con_volumen else None, formato="porcentaje",
                  nota=f"{insuficientes} de {con_volumen} muestras con volumen cargado; requieren remuestreo sin costo. "
                       "Las muestras sin volumen no se cuentan."),
        indicador("extracciones.ocupacion", "¿Qué parte de la agenda de turnos se usó?",
                  round(100 * tomados / capacidad, 1) if capacidad else None, formato="porcentaje",
                  nota="Turnos no cancelados sobre los bloques posibles (lunes a viernes de 9 a 18, cada 15 minutos, "
                       "sin feriados) de todos los centros."),
        indicador("extracciones.inasistencia", "¿Qué porcentaje de los turnos terminó en inasistencia?",
                  round(100 * (turnos["ina"] or 0) / total, 1) if total else None, formato="porcentaje"),
    ]


def g_muestras_por_centro(ctx, clave):
    nivel = ctx.tiempo(clave)
    campo = _campo_centro(ctx, clave)
    datos = c.serie(dw.AgregadoMuestrasDia.objects, "fecha", ctx.rango, nivel, {"n": Sum("muestras")}, por=campo)
    totales = Counter()
    for (_, categoria), valores in datos.items():
        totales[categoria] += valores["n"]
    principales = [k for k, _ in totales.most_common(5)]
    claves = {k: f"c{i}" for i, k in enumerate(principales)}
    hay_otros = len(totales) > len(principales)
    filas = []
    for cub in c.cubetas(ctx.rango, nivel):
        fila = {"periodo": c.etiqueta_cubeta(cub, nivel), **{claves[k]: 0 for k in principales}}
        if hay_otros:
            fila["otros"] = 0
        for categoria in totales:
            n = datos.get((cub, categoria), {}).get("n", 0)
            fila[claves.get(categoria, "otros")] += n
        filas.append(fila)
    series = [(claves[k], k) for k in principales] + ([("otros", "Otros")] if hay_otros else [])
    return grafico(clave, "¿Cuántas muestras se toman en cada centro o provincia?", "barras_apiladas", "periodo",
                   series, filas)


def g_turnos_proximos(ctx, clave):
    hoy = ctx.ahora_carga
    conteo = _conteo(dw.HechoTurno.objects.filter(cancelado=False, fecha__fecha__gte=hoy,
                                                  fecha__fecha__lt=hoy + timedelta(days=7)), "centro__nombre")
    return grafico(clave, "¿Cuántos turnos hay reservados en los próximos 7 días?", "barras", "centro",
                   [("cantidad", "Turnos")],
                   [{"centro": n, "cantidad": conteo.get(n, 0)}
                    for n in dw.DimCentro.objects.order_by("nombre").values_list("nombre", flat=True)],
                   nota="Desde el día de la última carga y por 7 días.")


def g_menos_2ml_por_centro(ctx, clave):
    campo = _campo_centro(ctx, clave)
    filas = (dw.AgregadoMuestrasDia.objects.filter(ctx.rango.filtro("fecha")).order_by().values(campo)
             .annotate(v=Sum("con_volumen"), i=Sum("insuficientes")).order_by(campo))
    return grafico(clave, "¿Dónde hay más muestras insuficientes?", "barras", "centro",
                   [("porcentaje", "% con menos de 2 ml")],
                   [{"centro": f[campo], "porcentaje": round(100 * f["i"] / f["v"], 1)} for f in filas if f["v"]],
                   formato="porcentaje")


def g_ocupacion_por_centro(ctx, clave):
    campo = _campo_centro(ctx, clave)
    capacidad = _capacidad_por_centro(ctx.rango)
    centros = Counter(dw.DimCentro.objects.values_list(campo.split("__")[1], flat=True))
    tomados = dict(dw.AgregadoTurnosDia.objects.filter(ctx.rango.filtro("fecha")).order_by().values(campo)
                   .annotate(t=Sum("turnos")).values_list(campo, "t"))
    return grafico(clave, "¿Qué centros o provincias tienen la agenda más ocupada?", "barras", "centro",
                   [("porcentaje", "% de ocupación")],
                   [{"centro": k, "porcentaje": round(100 * (tomados.get(k) or 0) / (capacidad * n), 1)
                     if capacidad else None} for k, n in sorted(centros.items())], formato="porcentaje")


def g_ausentismo_por_centro(ctx, clave):
    campo = _campo_centro(ctx, clave)
    datos = []
    for f in (dw.AgregadoTurnosDia.objects.filter(ctx.rango.filtro("fecha")).order_by().values(campo)
              .annotate(t=Sum("turnos"), ca=Sum("cancelados"), ina=Sum("inasistencias")).order_by(campo)):
        total = (f["t"] or 0) + (f["ca"] or 0)
        datos.append({"centro": f[campo], "inasistencia": round(100 * (f["ina"] or 0) / total, 1) if total else 0,
                      "cancelacion": round(100 * (f["ca"] or 0) / total, 1) if total else 0})
    return grafico(clave, "¿Dónde se pierden más turnos?", "barras", "centro",
                   [("inasistencia", "% inasistencia"), ("cancelacion", "% cancelación")], datos, formato="porcentaje")


def g_demanda_dia(ctx, clave):
    conteo = _conteo(dw.HechoTurno.objects.filter(ctx.rango.filtro("fecha"), cancelado=False), "fecha__dia_semana")
    return grafico(clave, "¿Qué días de la semana se piden más turnos?", "radar", "dia", [("cantidad", "Turnos")],
                   [{"dia": DIAS_SEMANA[d], "cantidad": conteo.get(d, 0)} for d in range(5)])


def g_demanda_hora(ctx, clave):
    conteo = _conteo(dw.HechoTurno.objects.filter(ctx.rango.filtro("fecha"), cancelado=False), "hora")
    return grafico(clave, "¿Qué franjas horarias tienen más demanda?", "barras", "hora", [("cantidad", "Turnos")],
                   [{"hora": f"{h}:00", "cantidad": conteo.get(h, 0)} for h in HORAS_AGENDA])


# =================================================================== Logística
ESTADOS_LOGISTICOS = ("Listo para retirar", "En transporte al laboratorio central", "Recibida en laboratorio central",
                      "En viaje a la Facility de secuenciación", "Siendo procesado en la Facility de secuenciación")
ETAPAS_LOTE = ("Sin autorización del Ministerio", "Autorizado sin sellar", "Sellado sin retiro", "Retiro programado",
               "En viaje a la Facility")


def indicadores_logistica(ctx: Contexto):
    abiertos = dw.HechoLote.objects.filter(abierto=True)
    mas_viejo = max(abiertos.values_list("dias_abierto", flat=True), default=None)
    return [
        indicador("logistica.lotes_abiertos", "¿Cuántos lotes esperan completarse?", abiertos.count(),
                  nota="A la fecha de la última carga."),
        indicador("logistica.lote_mas_antiguo", "¿Cuántos días lleva abierto el lote más viejo?",
                  round(mas_viejo, 1) if mas_viejo is not None else None, formato="dias",
                  nota="Los lotes incompletos esperan nuevas llegadas, salvo Pompe urgente."),
    ]


def g_muestras_por_estado(ctx, clave):
    conteo = _conteo(dw.HechoMuestra.objects, "estado_logistico")
    return grafico(clave, "¿Dónde están hoy las muestras?", "barras", "estado", [("cantidad", "Muestras")],
                   [{"estado": e, "cantidad": conteo.get(e, 0)} for e in ESTADOS_LOGISTICOS],
                   nota="A la fecha de la última carga.")


def g_lotes_por_etapa(ctx, clave):
    conteo = _conteo(dw.HechoLote.objects, "etapa")
    return grafico(clave, "¿En qué paso se acumulan los lotes?", "barras", "etapa", [("cantidad", "Lotes")],
                   [{"etapa": e, "cantidad": conteo.get(e, 0)} for e in ETAPAS_LOTE],
                   nota=f"A la fecha de la última carga. Además hay {conteo.get('Abierto (llenándose)', 0)} lotes "
                        "abiertos que todavía se están llenando.")


def g_completos(ctx, clave):
    listos = dw.HechoLote.objects.filter(ctx.rango.filtro("fecha_listo"))
    return grafico(clave, "¿Cuántos lotes salen completos?", "dona", "tipo", [("cantidad", "Lotes")],
                   [{"tipo": "Completos (10)", "cantidad": listos.filter(completo=True).count()},
                    {"tipo": "Incompletos (Pompe urgente)", "cantidad": listos.filter(completo=False).count()}],
                   nota="Lotes que quedaron listos para envío en el período. Un lote sale incompleto solo por Pompe "
                        "urgente (se deduce de la cantidad: no queda registrado el motivo).")


def g_lotes_en_el_tiempo(ctx, clave):
    nivel = ctx.tiempo(clave)
    datos = c.serie(dw.HechoLote.objects, "fecha_listo", ctx.rango, nivel, {"n": Count("pk")}, por="completo")
    filas = [{"periodo": c.etiqueta_cubeta(cub, nivel), "completos": datos.get((cub, True), {}).get("n", 0),
              "incompletos": datos.get((cub, False), {}).get("n", 0)} for cub in c.cubetas(ctx.rango, nivel)]
    return grafico(clave, "¿Cuántos lotes salen hacia la Facility en cada período?", "barras_apiladas", "periodo",
                   [("completos", "Completos (10)"), ("incompletos", "Incompletos (Pompe urgente)")], filas,
                   nota="Lotes que quedaron listos para envío en cada período.")


def g_avance_ordenes(ctx, clave):
    filas = [{"transportista": f["transportista__nombre"] or "Sin asignar", "centros": f["centros"],
              "recogidas": f["recogidas"], "entregadas": f["entregadas"]}
             for f in dw.HechoOrden.objects.filter(fecha__fecha=ctx.ahora_carga).order_by("transportista__nombre")
             .values("transportista__nombre", "centros", "recogidas", "entregadas")]
    return grafico(clave, "¿Cómo avanzan los recorridos del día?", "tabla", "transportista",
                   [("centros", "Centros"), ("recogidas", "Muestras recogidas"), ("entregadas", "Entregadas al central")],
                   filas, nota="Órdenes del día de la última carga. No se registra la visita a cada parada.")


def g_traslado(ctx, clave):
    campo = _campo_centro(ctx, clave)
    por = defaultdict(list)
    for categoria, dias in dw.HechoMuestra.objects.filter(ctx.rango.filtro("fecha_llegada")).values_list(
            campo, "dias_traslado"):
        por[categoria].append(dias)
    filas, suprimidos = [], False
    for categoria, dias in sorted(por.items()):
        r = _duraciones(dias)
        suprimidos |= r["suprimido"]
        filas.append({"provincia": categoria, "mediana": r["mediana"], "p90": r["p90"]})
    return grafico(clave, "¿Cuánto tarda una muestra en llegar al central?", "barras", "provincia",
                   [("mediana", "Mediana"), ("p90", "p90")], filas, formato="dias", hay_suprimidos=suprimidos)


# =================================================================== Bioinformática
def indicadores_bioinformatica(ctx: Contexto):
    pompe = dw.HechoEstudio.objects.filter(pompe_urgente_hoy=True, estado_id__in=(DATOS_CRUDOS, EN_ANALISIS)).count()
    toma = _duraciones(dw.HechoEstudio.objects.filter(ctx.rango.filtro("fecha_informe"))
                       .values_list("dias_toma_informe", flat=True))
    return [
        indicador("bioinformatica.backlog", "¿Cuántos estudios con datos crudos esperan que alguien los tome?",
                  dw.HechoEstudio.objects.filter(estado_id=DATOS_CRUDOS).count(), nota="A la fecha de la última carga."),
        indicador("bioinformatica.pompe_pendiente", "¿Cuántos estudios de Pompe urgente esperan análisis?",
                  suprimir(pompe), suprimido=suprimir(pompe) is None and pompe > 0,
                  nota="Tienen prioridad en la bandeja. Edad evaluada a la fecha de la última carga."),
        indicador("bioinformatica.toma_a_informe", "¿Cuánto tarda un análisis desde que se toma (mediana)?",
                  toma["mediana"], formato="dias", suprimido=toma["suprimido"],
                  nota=f"p90: {_numero(toma['p90'])} días · {toma['n']} informes." if toma["p90"] is not None else None),
    ]


def g_antiguedad_backlog(ctx, clave):
    edades = list(dw.HechoEstudio.objects.filter(estado_id=DATOS_CRUDOS).values_list("dias_en_estado", flat=True))
    rangos = (("0 a 7 días", 0, 7), ("8 a 14 días", 8, 14), ("15 a 30 días", 15, 30), ("Más de 30 días", 31, 10**6))
    return grafico(clave, "¿Hace cuánto esperan los estudios sin tomar?", "barras", "antiguedad",
                   [("cantidad", "Estudios")],
                   [{"antiguedad": n, "cantidad": sum(1 for e in edades if a <= (e or 0) <= b)} for n, a, b in rangos])


def g_carga_bio(ctx, clave):
    filas = (dw.HechoEstudio.objects.filter(estado_id=EN_ANALISIS, bioinformatico__isnull=False).order_by()
             .values("bioinformatico__nombre").annotate(n=Count("pk")).order_by("-n"))
    return grafico(clave, "¿Cuántos estudios tiene en análisis cada bioinformático?", "barras_horizontales",
                   "bioinformatico", [("cantidad", "Estudios")],
                   [{"bioinformatico": f["bioinformatico__nombre"], "cantidad": f["n"]} for f in filas])


def g_flujo_bio(ctx, clave):
    filas = _serie_filas(ctx, clave, dw.AgregadoEstudiosDia.objects, "fecha",
                         {"r": Sum("datos_crudos"), "i": Sum("informados")}, {"r": "recibidos", "i": "informados"})
    return grafico(clave, "¿Entra más trabajo del que sale?", "linea", "periodo",
                   [("recibidos", "Datos crudos recibidos"), ("informados", "Informes publicados")], filas,
                   nota="Hoy los datos crudos solo llegan por simulación (la señal de la Facility está pendiente).")


# =================================================================== Médicos y catálogo
MEDICO_O_ESPECIALIDAD = (("medico", "Médico"), ("especialidad", "Especialidad"))


def indicadores_medicos(ctx: Contexto):
    r, ant = ctx.rango, ctx.rango.anterior()
    cupones = _conteo(dw.HechoCupon.objects, "estado")
    entregados = cupones.get("paciente", 0) + cupones.get("usado", 0)
    return [
        indicador("medicos.activos", "¿Cuántos médicos solicitaron estudios en el período?",
                  dw.HechoEstudio.objects.filter(r.filtro("fecha_alta"), medico__isnull=False)
                  .values("medico").distinct().count(),
                  anterior=dw.HechoEstudio.objects.filter(ant.filtro("fecha_alta"), medico__isnull=False)
                  .values("medico").distinct().count()),
        indicador("medicos.nuevos", "¿Cuántos médicos se registraron en el período?",
                  dw.DimPersonal.objects.filter(r.filtro("fecha_alta"), rol="Médico tratante").count()),
        indicador("medicos.pct_cupones_usados", "De los cupones entregados a pacientes, ¿cuántos se usaron?",
                  round(100 * cupones.get("usado", 0) / entregados, 1) if entregados else None, formato="porcentaje",
                  nota="A la fecha de la última carga."),
    ]


def g_pacientes_nuevos(ctx, clave):
    filas = _serie_filas(ctx, clave, dw.HechoPaciente.objects, "fecha_alta", {"n": Count("pk")}, {"n": "cantidad"})
    return grafico(clave, "¿Cuántos pacientes nuevos se dan de alta?", "area", "periodo", [("cantidad", "Pacientes")],
                   filas)


def g_ranking(ctx, clave):
    estudios = dw.HechoEstudio.objects.filter(ctx.rango.filtro("fecha_alta"), medico__isnull=False)
    if ctx.dimension(clave) == "especialidad":
        especialidades = defaultdict(list)
        for pk, esp in dw.PuenteMedicoEspecialidad.objects.values_list("personal_id", "especialidad"):
            especialidades[pk].append(esp)
        conteo = Counter()
        for medico in estudios.values_list("medico_id", flat=True):
            for esp in especialidades.get(medico) or ["Sin especialidad declarada"]:
                conteo[esp] += 1
        oculto = suprimir_desglose(dict(conteo))
        return grafico(clave, "¿Desde qué especialidades llegan los estudios?", "barras_horizontales", "especialidad",
                       [("cantidad", "Estudios")],
                       [{"especialidad": k, "cantidad": oculto[k]} for k, _ in conteo.most_common(10)],
                       hay_suprimidos=hubo_supresion(oculto),
                       nota="Un médico con varias especialidades cuenta en cada una.")
    conteo = _conteo(estudios, "medico")
    nombres = dict(dw.DimPersonal.objects.filter(pk__in=list(conteo)).values_list("pk", "nombre"))
    oculto = suprimir_desglose(conteo)
    top = sorted(conteo, key=lambda k: -conteo[k])[:10]
    return grafico(clave, "¿Qué médicos solicitan más estudios?", "barras_horizontales", "medico",
                   [("cantidad", "Estudios")], [{"medico": nombres.get(k, "Médico"), "cantidad": oculto[k]} for k in top],
                   hay_suprimidos=hubo_supresion(oculto), nota="Diez principales del período.")


def g_catalogo(ctx, clave):
    filas = []
    for f in dw.HechoCatalogo.objects.order_by("patologia_id").values("patologia__nombre", "cardinales", "secundarios",
                                                                        "genes"):
        completa = f["cardinales"] == 1 and f["secundarios"] >= 2 and f["genes"] > 0
        filas.append({"patologia": f["patologia__nombre"], "cardinal": "Sí" if f["cardinales"] else "No",
                      "secundarios": f["secundarios"], "genes": f["genes"],
                      "estado": "Completa" if completa else "Incompleta"})
    return grafico(clave, "¿Está completo el catálogo de cada patología?", "tabla", "patologia",
                   [("cardinal", "Síntoma cardinal"), ("secundarios", "Secundarios"), ("genes", "Genes"),
                    ("estado", "Estado")], filas,
                   nota="Completa: un síntoma cardinal, al menos dos secundarios y genes asociados.")


def g_cupones(ctx, clave):
    conteo = _conteo(dw.HechoCupon.objects, "estado")
    etiquetas = (("disponible", "Disponible"), ("medico", "Médico"), ("paciente", "Paciente"), ("usado", "Usado"))
    return grafico(clave, "¿En qué situación están los cupones?", "barras", "estado", [("cantidad", "Cupones")],
                   [{"estado": e, "cantidad": conteo.get(v, 0)} for v, e in etiquetas],
                   nota="A la fecha de la última carga.")


# =================================================================== Sistema e integraciones
def indicadores_sistema(ctx: Contexto):
    return [
        indicador("sistema.conciliacion_fedex", "¿Hay solicitudes de retiro de FedEx sin confirmar?",
                  dw.HechoLote.objects.filter(conciliar_fedex=True).count(),
                  nota="Solicitud iniciada sin identificador de retiro: revisar antes de reintentar."),
        indicador("sistema.conciliacion_ministerio", "¿Hay envíos al Ministerio con resultado incierto?",
                  dw.HechoLote.objects.filter(conciliar_ministerio=True).count(),
                  nota="CSV enviado sin autorización registrada. No incluye los lotes que todavía no se enviaron."),
        indicador("sistema.sin_primer_acceso", "¿Cuántas cuentas no completaron el primer acceso?",
                  dw.HechoUsuario.objects.filter(sin_primer_acceso=True).count()),
    ]


def g_usuarios_por_rol(ctx, clave):
    from usuarios.roles import ROLES
    por_rol = {f["rol"]: f for f in dw.HechoUsuario.objects.order_by().values("rol").annotate(
        total=Count("pk"), activos_30=Count("pk", filter=Q(dias_desde_ultimo_acceso__lte=30)),
        activos_7=Count("pk", filter=Q(dias_desde_ultimo_acceso__lte=7)))}
    filas = [{"rol": rol, "total": por_rol.get(rol, {}).get("total", 0),
              "activos_30": por_rol.get(rol, {}).get("activos_30", 0),
              "activos_7": por_rol.get(rol, {}).get("activos_7", 0)} for rol in ROLES]
    return grafico(clave, "¿Cuántos usuarios hay y cuántos usan el sistema?", "barras", "rol",
                   [("total", "Total"), ("activos_30", "Activos 30 días"), ("activos_7", "Activos 7 días")], filas,
                   nota="A la fecha de la última carga.")


def g_bandeja(ctx, clave):
    return grafico(clave, "¿Qué tiene pendiente el Administrativo?", "barras_horizontales", "grupo",
                   [("cantidad", "Elementos")],
                   [{"grupo": g, "cantidad": n} for g, n in dw.HechoBandeja.objects.values_list("grupo", "cantidad")],
                   nota="Grupos de la bandeja a la fecha de la última carga.")


def g_avisos(ctx, clave):
    nivel = ctx.tiempo(clave)
    campo = {"evento": "evento", "canal": "canal", "rol": "rol_destinatario"}[ctx.dimension(clave)]
    datos = c.serie(dw.HechoAviso.objects, "fecha", ctx.rango, nivel, {"n": Count("pk")}, por=campo)
    totales = Counter()
    for (_, categoria), valores in datos.items():
        totales[categoria] += valores["n"]
    principales = [k for k, _ in totales.most_common(5)]
    claves = {k: f"a{i}" for i, k in enumerate(principales)}
    hay_otros = len(totales) > len(principales)
    filas = []
    for cub in c.cubetas(ctx.rango, nivel):
        fila = {"periodo": c.etiqueta_cubeta(cub, nivel), **{claves[k]: 0 for k in principales}}
        if hay_otros:
            fila["otros"] = 0
        for categoria in totales:
            fila[claves.get(categoria, "otros")] += datos.get((cub, categoria), {}).get("n", 0)
        filas.append(fila)
    return grafico(clave, "¿Qué avisos envía el sistema y cuándo?", "barras_apiladas", "periodo",
                   [(claves[k], k) for k in principales] + ([("otros", "Otros")] if hay_otros else []), filas)


def g_fallos(ctx, clave):
    return no_medible(clave, "¿Qué proveedores externos fallan más?", "barras",
                      "No medible por ahora: los fallos de SNOMED, CDSS, Apigen, Ministerio, FedEx y demás quedan solo en "
                      "el registro técnico, no en la base.")


# =================================================================== Proyecciones (estimaciones)
MESES_HISTORIA, MESES_PROYECCION = 12, 3
SEMANAS_HISTORIA, SEMANAS_PROYECCION = 12, 4


HORIZONTE = {"mes": (MESES_HISTORIA, MESES_PROYECCION), "semana": (SEMANAS_HISTORIA, SEMANAS_PROYECCION)}


def _historia(ctx, consulta, medida, nivel="mes") -> tuple[list[tuple], list[float]]:
    """Últimos 12 meses o 12 semanas (incluido el período en curso) de un agregado diario."""
    hoy = ctx.ahora_carga
    if nivel == "semana":
        inicio = hoy - timedelta(days=hoy.weekday()) - timedelta(weeks=SEMANAS_HISTORIA - 1)
    else:
        inicio = (hoy.replace(day=1) - timedelta(days=335)).replace(day=1)
    rango = c.Rango(inicio, hoy)
    datos = c.serie(consulta, "fecha", rango, nivel, {"v": medida})
    cubetas = c.cubetas(rango, nivel)[-HORIZONTE[nivel][0]:]
    return cubetas, [round(float(datos.get(k, {}).get("v") or 0), 2) for k in cubetas]


def _siguiente(clave, nivel):
    if nivel == "semana":
        return (clave[0] + timedelta(days=7),)
    anio, mes = clave
    return (anio + 1, 1) if mes == 12 else (anio, mes + 1)


def _grafico_proyeccion(clave, pregunta, cubetas, valores, formato="entero", nivel="mes"):
    """Real del historial y, con datos suficientes, los períodos estimados con su rango probable. El período en curso
    está incompleto: no entra en el ajuste."""
    periodos = HORIZONTE[nivel][1]
    unidad = "meses" if nivel == "mes" else "semanas"
    proy = tendencia_lineal(valores[:-1], periodos + 1)
    datos = [{"periodo": c.etiqueta_cubeta(k, nivel), "real": v, "estimado": None, "rango": None}
             for k, v in zip(cubetas, valores)]
    if proy is None:
        return grafico(clave, pregunta, "proyeccion", "periodo", [("real", "Real")], datos, formato=formato,
                       estimacion=True, nota=f"Sin datos suficientes para estimar (hacen falta al menos 4 {unidad} "
                                             "con actividad).")
    datos[-1].update(estimado=proy.valores[0], rango=[proy.minimos[0], proy.maximos[0]])
    siguiente = cubetas[-1]
    for i in range(1, periodos + 1):
        siguiente = _siguiente(siguiente, nivel)
        datos.append({"periodo": c.etiqueta_cubeta(siguiente, nivel), "real": None, "estimado": proy.valores[i],
                      "rango": [proy.minimos[i], proy.maximos[i]]})
    return grafico(clave, pregunta, "proyeccion", "periodo",
                   [("real", "Real"), ("estimado", "Estimado"), ("rango", "Rango probable")], datos, formato=formato,
                   estimacion=True,
                   nota=f"Tendencia lineal sobre {proy.puntos_usados} {unidad} completos; rango de ±1 desvío.")


def indicadores_proyecciones(ctx: Contexto):
    _, ingresos = _historia(ctx, dw.AgregadoIngresosDia.objects, Sum("monto"))
    proy = tendencia_lineal(ingresos[:-1], 2)
    potencial = dw.HechoPresupuesto.objects.filter(en_pipeline=True).aggregate(s=Sum("importe"))["s"] or 0
    hoy = ctx.ahora_carga
    ocho = c.Rango(hoy - timedelta(days=55), hoy)
    flujo = dw.AgregadoEstudiosDia.objects.filter(ocho.filtro("fecha")).aggregate(e=Sum("datos_crudos"),
                                                                                    s=Sum("informados"))
    entrada, salida = (flujo["e"] or 0) / 8, (flujo["s"] or 0) / 8
    pendientes = dw.HechoEstudio.objects.filter(estado_id__in=(DATOS_CRUDOS, EN_ANALISIS)).count()
    return [
        indicador("proyecciones.ingresos_proximo", "¿Cuánto se estima recaudar el mes que viene?",
                  proy.valores[1] if proy else None, formato="dinero",
                  nota=("Estimación por tendencia: no es un compromiso. " +
                        (f"Rango probable: US$ {_numero(proy.minimos[1], 0)} a US$ {_numero(proy.maximos[1], 0)}."
                         if proy else "Sin datos suficientes."))),
        indicador("proyecciones.pipeline", "¿Cuánto podría ingresar por presupuestos emitidos sin pagar?",
                  round(float(potencial), 2), formato="dinero",
                  nota="Potencial, no comprometido: no hay plazo ni obligación de pago. No incluye estudios por obra "
                       "social."),
        indicador("proyecciones.dias_backlog", "Al ritmo actual, ¿en cuántos días se vacía el trabajo de bioinformática?",
                  round(7 * pendientes / salida, 1) if salida else None, formato="dias",
                  nota=(f"{pendientes} estudios pendientes; entran {_numero(entrada)} y salen {_numero(salida)} por "
                        "semana (últimas 8 semanas). La entrada hoy es simulada." if salida else
                        "Sin informes en las últimas 8 semanas: no se puede estimar.")),
    ]


def g_proy_ingresos(ctx, clave):
    nivel = ctx.tiempo(clave)
    cubetas, valores = _historia(ctx, dw.AgregadoIngresosDia.objects, Sum("monto"), nivel)
    return _grafico_proyeccion(clave, "¿Cómo seguiría la recaudación si se mantiene la tendencia?", cubetas, valores,
                               formato="dinero", nivel=nivel)


def g_proy_informados(ctx, clave):
    nivel = ctx.tiempo(clave)
    cubetas, valores = _historia(ctx, dw.AgregadoEstudiosDia.objects, Sum("informados"), nivel)
    return _grafico_proyeccion(clave, "¿Cuántos estudios se informarían en los próximos períodos?", cubetas, valores,
                               nivel=nivel)


def g_proy_altas(ctx, clave):
    nivel = ctx.tiempo(clave)
    cubetas, valores = _historia(ctx, dw.AgregadoEstudiosDia.objects, Sum("solicitados"), nivel)
    return _grafico_proyeccion(clave, "¿Cuántos estudios se solicitarían en los próximos períodos?", cubetas, valores,
                               nivel=nivel)


def g_proy_turnos(ctx, clave):
    hoy = ctx.ahora_carga
    rango = c.Rango(hoy - timedelta(days=hoy.weekday()) - timedelta(weeks=SEMANAS_HISTORIA - 1), hoy)
    datos = c.serie(dw.AgregadoTurnosDia.objects, "fecha", rango, "semana", {"t": Sum("turnos")})
    semanas = [s[0] for s in c.cubetas(rango, "semana")]
    valores = [float(datos.get((s,), {}).get("t") or 0) for s in semanas]
    filas = [{"periodo": c.etiqueta_cubeta((s,), "semana"), "real": v, "estimado": None, "rango": None}
             for s, v in zip(semanas, valores)]
    proy = tendencia_lineal(valores[:-1], SEMANAS_PROYECCION + 1)
    series = [("real", "Turnos tomados")]
    if proy:
        filas[-1].update(estimado=proy.valores[0], rango=[proy.minimos[0], proy.maximos[0]])
        semana = semanas[-1]
        for i in range(1, SEMANAS_PROYECCION + 1):
            semana += timedelta(days=7)
            filas.append({"periodo": c.etiqueta_cubeta((semana,), "semana"), "real": None, "estimado": proy.valores[i],
                          "rango": [proy.minimos[i], proy.maximos[i]]})
        series += [("estimado", "Estimado"), ("rango", "Rango probable")]
    proxima = (semanas[-1] if semanas else hoy) + timedelta(days=7)
    tope = _capacidad_por_centro(c.Rango(proxima, proxima + timedelta(days=4))) * dw.DimCentro.objects.count()
    maximo = max(proy.maximos if proy else valores, default=0)
    uso = _numero(100 * maximo / tope) if tope else "0"
    detalle = (f"El máximo estimado usa el {uso} % de esa capacidad." if proy
               else f"La semana con más turnos usó el {uso} % de esa capacidad. Sin datos suficientes para estimar.")
    return grafico(clave, "¿Alcanza la agenda para la demanda que viene?", "proyeccion", "periodo", series, filas,
                   estimacion=True,
                   nota=f"Capacidad de la próxima semana: {tope} turnos (bloques de 15 minutos de lunes a viernes de 9 a "
                        f"18, sin feriados, en todos los centros). {detalle}")


def g_proy_lotes(ctx, clave):
    hoy = ctx.ahora_carga
    llegadas = dw.HechoMuestra.objects.filter(c.Rango(hoy - timedelta(days=27), hoy).filtro("fecha_llegada")).count() / 28
    filas, acumulado = [], 0
    for orden, n in enumerate(dw.HechoLote.objects.filter(abierto=True).order_by("fecha_creacion_id", "pk")
                              .values_list("cantidad", flat=True), start=1):
        faltan = max(0, 10 - n)
        acumulado += faltan                               # P-24 provisorio: se llena primero el más antiguo
        filas.append({"lote": f"Lote abierto {orden}{' (más antiguo)' if orden == 1 else ''}", "muestras": n,
                      "faltan": faltan, "dias": round(acumulado / llegadas, 1) if llegadas else None})
    return grafico(clave, "¿Cuándo se completarían los lotes abiertos?", "tabla", "lote",
                   [("muestras", "Muestras"), ("faltan", "Faltan"), ("dias", "Días estimados")], filas, estimacion=True,
                   nota=f"Ritmo de llegadas de las últimas 4 semanas: {_numero(llegadas)} muestras por día. Se llena "
                        "primero el lote más antiguo.")


# =================================================================== Registro
INDICADORES = {
    "estudios": indicadores_estudios, "ingresos": indicadores_ingresos, "clinica": indicadores_clinica,
    "extracciones": indicadores_extracciones, "logistica": indicadores_logistica,
    "bioinformatica": indicadores_bioinformatica, "medicos": indicadores_medicos, "sistema": indicadores_sistema,
    "proyecciones": indicadores_proyecciones,
}

GRAFICOS: dict[str, DefGrafico] = {
    "estudios.serie": DefGrafico("estudios", g_estudios_serie, tiempo=True),
    "estudios.por_estado": DefGrafico("estudios", g_estudios_por_estado,
                                      dimensiones=(("estado", "Estado"), ("etapa", "Etapa")), distribucion=True),
    "estudios.por_etapa": DefGrafico("estudios", g_estudios_por_etapa, distribucion=True),
    "estudios.proxima_accion": DefGrafico("estudios", g_proxima_accion, distribucion=True),
    "estudios.pendiente_mas_antiguo": DefGrafico("estudios", g_pendiente_mas_antiguo),
    "estudios.tramos": DefGrafico("estudios", g_tramos),
    "estudios.flujo": DefGrafico("estudios", g_flujo),
    "ingresos.serie": DefGrafico("ingresos", g_ingresos_serie, tiempo=True,
                                 dimensiones=(("total", "Total"), ("medio", "Medio de pago"))),
    "ingresos.medios_pago": DefGrafico("ingresos", g_medios_pago, distribucion=True),
    "ingresos.decisiones_os": DefGrafico("ingresos", g_decisiones_os),
    "ingresos.conversion": DefGrafico("ingresos", g_conversion),
    "ingresos.cuotas": DefGrafico("ingresos", g_cuotas, distribucion=True),
    "ingresos.tasa_por_os": DefGrafico("ingresos", g_tasa_por_os),
    "clinica.por_patologia": DefGrafico("clinica", g_por_patologia),
    # Cruce clínico × tiempo: solo mes, trimestre y año (cubetas más grandes reducen la diferenciación entre niveles).
    "clinica.evolucion": DefGrafico("clinica", g_evolucion_patologias, tiempo=True, niveles=("mes", "trimestre", "anio"),
                                    dimensiones=(("investigados", "Estudios investigados"),
                                                 ("presuntivos", "Diagnósticos presuntivos"))),
    "clinica.positivos_por_patologia": DefGrafico("clinica", g_positivos_por_patologia),
    "clinica.clasificacion_variantes": DefGrafico("clinica", g_clasificacion_variantes, distribucion=True),
    "clinica.tipo_sospecha": DefGrafico("clinica", g_tipo_sospecha, distribucion=True),
    "clinica.sintomas": DefGrafico("clinica", g_sintomas),
    "extracciones.muestras_por_centro": DefGrafico("extracciones", g_muestras_por_centro, tiempo=True,
                                                   dimensiones=CENTRO_O_PROVINCIA),
    "extracciones.turnos_proximos": DefGrafico("extracciones", g_turnos_proximos, distribucion=True),
    "extracciones.menos_2ml_por_centro": DefGrafico("extracciones", g_menos_2ml_por_centro,
                                                    dimensiones=CENTRO_O_PROVINCIA),
    "extracciones.ocupacion_por_centro": DefGrafico("extracciones", g_ocupacion_por_centro,
                                                    dimensiones=CENTRO_O_PROVINCIA),
    "extracciones.ausentismo_por_centro": DefGrafico("extracciones", g_ausentismo_por_centro,
                                                     dimensiones=CENTRO_O_PROVINCIA),
    "extracciones.demanda_dia": DefGrafico("extracciones", g_demanda_dia, temporal=True),
    "extracciones.demanda_hora": DefGrafico("extracciones", g_demanda_hora, temporal=True),
    "logistica.muestras_por_estado": DefGrafico("logistica", g_muestras_por_estado, distribucion=True),
    "logistica.lotes_por_etapa": DefGrafico("logistica", g_lotes_por_etapa, distribucion=True),
    "logistica.completos": DefGrafico("logistica", g_completos, distribucion=True),
    "logistica.lotes_en_el_tiempo": DefGrafico("logistica", g_lotes_en_el_tiempo, tiempo=True),
    "logistica.avance_ordenes": DefGrafico("logistica", g_avance_ordenes),
    "logistica.traslado": DefGrafico("logistica", g_traslado,
                                     dimensiones=(("provincia", "Provincia"), ("centro", "Centro"))),
    "bioinformatica.antiguedad_backlog": DefGrafico("bioinformatica", g_antiguedad_backlog, distribucion=True),
    "bioinformatica.carga": DefGrafico("bioinformatica", g_carga_bio, distribucion=True),
    "bioinformatica.flujo_semanal": DefGrafico("bioinformatica", g_flujo_bio, tiempo=True),
    "medicos.pacientes_nuevos": DefGrafico("medicos", g_pacientes_nuevos, tiempo=True),
    "medicos.ranking": DefGrafico("medicos", g_ranking, dimensiones=MEDICO_O_ESPECIALIDAD),
    "medicos.catalogo": DefGrafico("medicos", g_catalogo),
    "medicos.cupones": DefGrafico("medicos", g_cupones, distribucion=True),
    "sistema.usuarios_por_rol": DefGrafico("sistema", g_usuarios_por_rol),
    "sistema.bandeja": DefGrafico("sistema", g_bandeja, distribucion=True),
    "sistema.avisos": DefGrafico("sistema", g_avisos, tiempo=True,
                                 dimensiones=(("evento", "Evento"), ("canal", "Canal"), ("rol", "Rol destinatario"))),
    "sistema.fallos_integracion": DefGrafico("sistema", g_fallos),
    "proyecciones.ingresos": DefGrafico("proyecciones", g_proy_ingresos, tiempo=True, niveles=("semana", "mes")),
    "proyecciones.informados": DefGrafico("proyecciones", g_proy_informados, tiempo=True, niveles=("semana", "mes")),
    "proyecciones.altas": DefGrafico("proyecciones", g_proy_altas, tiempo=True, niveles=("semana", "mes")),
    "proyecciones.turnos": DefGrafico("proyecciones", g_proy_turnos),
    "proyecciones.lotes": DefGrafico("proyecciones", g_proy_lotes),
}


MAXIMO_CIRCULAR = 5
TIPOS_TEMPORALES = ("barras", "barras_apiladas", "area", "linea")


def _forma_visual(ctx: Contexto, clave: str, definicion: DefGrafico, resultado: dict) -> str | None:
    """Regla de visualización (instrucción del usuario del 2026-12-06):
    - lo temporal (eje de períodos) va en línea de tiempo;
    - una distribución de hasta 5 categorías, en dona o torta (la elige el Director/a); de más de 5, en treemap.
    Devuelve la forma circular elegida (o None si el gráfico no es circular)."""
    if resultado["no_medible"] or resultado["tipo"] in ("tabla", "proyeccion"):
        return None
    # Lo temporal va en línea: series por período y también el día de la semana o la hora del día (ordenados).
    if definicion.temporal or (resultado["eje"] == "periodo" and resultado["tipo"] in TIPOS_TEMPORALES):
        resultado["tipo"] = "linea"
        return None
    if definicion.distribucion:
        serie = resultado["series"][0]["clave"]
        categorias = [f for f in resultado["datos"] if f.get(serie) is None or f.get(serie)]
        if len(categorias) > MAXIMO_CIRCULAR:
            resultado["tipo"] = "treemap"
            return None
        circular = (ctx.propios.get(clave) or {}).get("circular")
        resultado["tipo"] = "torta" if circular == "torta" else "dona"
        return resultado["tipo"]
    return None


def armar_grafico(ctx: Contexto, clave: str) -> dict:
    """Un gráfico con los niveles que admite y los elegidos, para que la interfaz ofrezca los selectores."""
    definicion = GRAFICOS[clave]
    resultado = definicion.funcion(ctx, clave)
    circular = _forma_visual(ctx, clave, definicion, resultado)
    resultado["niveles"] = {
        "tiempo": definicion.tiempo,
        "tiempo_actual": ctx.tiempo(clave) if definicion.tiempo else None,
        "validos": ctx.validos_de(clave) if definicion.tiempo else [],
        "tiempo_propio": bool(definicion.tiempo and ctx.tiempo_propio(clave)),
        "dimensiones": [{"valor": v, "etiqueta": e} for v, e in definicion.dimensiones],
        "dimension_actual": ctx.dimension(clave) if definicion.dimensiones else None,
        "circular": circular,
    }
    return resultado


def armar_pestana(ctx: Contexto, pestana: str) -> tuple[list, list]:
    """Indicadores y gráficos visibles de la pestaña. Lo que el Director/a ocultó no se calcula."""
    graficos = [armar_grafico(ctx, k) for k, d in GRAFICOS.items() if d.pestana == pestana and k not in ctx.ocultos]
    indicadores = [i for i in INDICADORES[pestana](ctx) if i["clave"] not in ctx.ocultos]
    return indicadores, graficos


def niveles_de_pestana(pestana: str, validos_rango: list[str]) -> list[str]:
    """Niveles de tiempo que ofrece una pestaña: la unión de los que admiten sus gráficos de tiempo, en orden."""
    from almacen.consultas import NIVELES_TIEMPO
    admitidos = set()
    for d in GRAFICOS.values():
        if d.pestana == pestana and d.tiempo:
            admitidos |= set(d.niveles or validos_rango)
    return [n for n in NIVELES_TIEMPO if n in admitidos]
