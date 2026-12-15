"""Roll-up y drill-down de los **indicadores** (tarjetas) del tablero (CT del 2026-12-10, decisión del usuario).

Un indicador es un número. Con «▼ Ver más detalle» se desglosa por una jerarquía de negocio (geografía, patología,
edad, médico, forma de pago, tiempo…) y con «▲ Agrupar más» vuelve al total. El valor de cada nivel se **recalcula
desde el hecho** (medianas, porcentajes y promedios no se obtienen sumando ni promediando los de abajo). La
supresión de valores chicos se aplica después de agregar, como en los gráficos.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from statistics import median

from django.db.models import Avg, Count, Max, Q, Sum

from almacen import consultas as c
from almacen import models as dw
from config.errores import RecursoNoEncontrado

from .catalogo import METRICAS, UMBRAL_ESTANCADO_DIAS
from .jerarquias import JERARQUIAS, Eje, Seleccion, seleccion
from .pestanas import (
    DATOS_CRUDOS, EN_ANALISIS, ESTADOS_ACTIVOS, SENSIBLES, TOTAL, _capacidad_por_centro, _duraciones, _historia,
    mascara, ordenar, por_miembro, texto_miembro,
)
from .privacidad import MINIMO, porcentaje_protegido, suprimir, tasa_clinica_protegida
from .proyecciones import tendencia_lineal

GEO = Eje("geografia", "centro")
PAT = Eje("patologia", "patologias__patologia")
EDAD = Eje("edad", "edad")
MEDICO = Eje("medico", "medico")


def tiempo(fecha_fk: str) -> Eje:
    return Eje("tiempo", fecha_fk, "anio")


@dataclass(frozen=True)
class DefDesglose:
    ejes: tuple
    calcular: object              # (ctx, sel) -> {miembro: (valor, casos)}
    formato: str = "entero"
    cuenta: bool = True           # el valor es un conteo (supresión complementaria sobre el desglose)
    siempre: bool = False         # conteo clínico: se protege en cualquier nivel, incluso el total
    nota: str | None = None


def _consulta(modelo, ctx, fecha=None, base=None):
    """`base` puede depender del contexto (p. ej. el umbral configurado)."""
    filtro = base(ctx) if callable(base) else base
    qs = modelo.objects.filter(filtro if filtro is not None else Q())
    return qs.filter(ctx.rango.filtro(fecha)) if fecha else qs


def con_casos(funcion, casos):
    """`casos(ctx)`: las consultas y conteos que deciden la supresión del desglose (`pestanas.mascara`)."""
    funcion.casos = casos
    return funcion


def conteo(modelo, fecha=None, base=None, distinct=True):
    def f(ctx, sel):
        datos = por_miembro(sel, _consulta(modelo, ctx, fecha, base), {"v": Count("pk", distinct=distinct)})
        return {k: (d["v"] or 0, d["v"] or 0) for k, d in datos.items()}
    return con_casos(f, lambda ctx: [(_consulta(modelo, ctx, fecha, base), Count("pk", distinct=distinct))])


def _pks(modelo, fecha, base):
    return lambda ctx: [(_consulta(modelo, ctx, fecha, base), Count("pk", distinct=True))]


def suma(modelo, campo, fecha=None, base=None):
    def f(ctx, sel):
        datos = por_miembro(sel, _consulta(modelo, ctx, fecha, base), {"v": Sum(campo), "n": Count("pk")})
        return {k: (round(float(d["v"] or 0), 2), d["n"] or 0) for k, d in datos.items()}
    return con_casos(f, _pks(modelo, fecha, base))


def promedio(modelo, campo, fecha=None, base=None):
    def f(ctx, sel):
        datos = por_miembro(sel, _consulta(modelo, ctx, fecha, base), {"v": Avg(campo), "n": Count("pk")})
        return {k: (round(float(d["v"]), 2) if d["n"] else None, d["n"] or 0) for k, d in datos.items()}
    return con_casos(f, _pks(modelo, fecha, base))


def maximo(modelo, campo, fecha=None, base=None):
    def f(ctx, sel):
        datos = por_miembro(sel, _consulta(modelo, ctx, fecha, base), {"v": Max(campo), "n": Count("pk")})
        return {k: (round(float(d["v"]), 1) if d["v"] is not None else None, d["n"] or 0) for k, d in datos.items()}
    return con_casos(f, _pks(modelo, fecha, base))


def razon(modelo, condicion, fecha=None, base=None, clinica=False):
    """Porcentaje de los casos que cumplen `condicion`, recalculado en cada nivel (no se promedian porcentajes).
    Con una jerarquía sensible se protegen el total, el numerador y su complemento: el porcentaje junto con el total
    permitiría despejar el conteo."""
    def f(ctx, sel):
        datos = por_miembro(sel, _consulta(modelo, ctx, fecha, base),
                            {"num": Count("pk", filter=condicion, distinct=True), "den": Count("pk", distinct=True)})
        salida = {}
        for k, d in datos.items():
            num, den = d["num"] or 0, d["den"] or 0
            if not den:
                salida[k] = (None, 0)
            elif clinica or (not sel.es_total and sel.jerarquia.clave in SENSIBLES):
                salida[k] = (tasa_clinica_protegida(num, den), den)
            else:
                salida[k] = (porcentaje_protegido(num, den), den)
        return salida

    def casos(ctx):
        consulta = _consulta(modelo, ctx, fecha, base)
        contar = Count("pk", distinct=True)
        return [(consulta, contar), (consulta.filter(condicion), contar), (consulta.exclude(condicion), contar)]

    return con_casos(f, casos)


def duracion(modelo, campo_dias, fecha=None, base=None):
    """Mediana de días recalculada con todos los casos del nivel."""
    def f(ctx, sel):
        por = defaultdict(list)
        consulta = _consulta(modelo, ctx, fecha, base).filter(sel.q())
        for valor, dias in consulta.values_list(sel.campo or "pk", campo_dias):
            por[texto_miembro(sel, valor) if sel.campo else TOTAL].append(dias)
        return {k: (_duraciones(v)["mediana"], len([x for x in v if x is not None])) for k, v in por.items()}
    return con_casos(f, lambda ctx: [(_consulta(modelo, ctx, fecha, base).filter(**{f"{campo_dias}__isnull": False}),
                                      Count("pk", distinct=True))])


def ocupacion(ctx, sel):
    """Turnos tomados sobre los bloques posibles de los centros de cada miembro."""
    capacidad = _capacidad_por_centro(ctx.rango)
    tomados = por_miembro(sel, dw.AgregadoTurnosDia.objects.filter(ctx.rango.filtro("fecha")), {"t": Sum("turnos")})
    centros = defaultdict(int)
    for valor in dw.DimCentro.objects.filter(
            Seleccion(Eje("geografia"), sel.indice, sel.filtros).q()).values_list(sel.nivel.campo or "pk", flat=True):
        centros[texto_miembro(sel, valor) if sel.nivel.campo else TOTAL] += 1
    if sel.es_total:
        centros = {TOTAL: sum(centros.values())}
    return {k: (round(100 * (tomados.get(k, {}).get("t") or 0) / (capacidad * n), 1) if capacidad and n else None,
                tomados.get(k, {}).get("t") or 0) for k, n in centros.items()}


def proyeccion_ingresos(ctx, sel):
    """Recaudación estimada del mes que viene por forma de pago: tendencia propia de cada miembro."""
    campo = sel.campo
    valores_posibles = ([TOTAL] if campo is None else
                        sorted(set(dw.AgregadoIngresosDia.objects.filter(sel.q()).values_list(campo, flat=True))))
    salida = {}
    for valor in valores_posibles:
        filtro = Q() if campo is None else Q(**{campo: valor})
        _, serie = _historia(ctx, dw.AgregadoIngresosDia.objects.filter(sel.q()).filter(filtro), Sum("monto"))
        proy = tendencia_lineal(serie[:-1], 2)
        salida[TOTAL if campo is None else str(valor)] = (proy.valores[1] if proy else None, len(serie))
    return salida


def dias_backlog(ctx, sel):
    """Días para vaciar el trabajo de bioinformática de cada miembro, al ritmo de sus informes de 8 semanas."""
    hoy = ctx.ahora_carga
    ocho = c.Rango(hoy - timedelta(days=55), hoy)
    pendientes = por_miembro(sel, dw.HechoEstudio.objects.filter(estado_id__in=(DATOS_CRUDOS, EN_ANALISIS)),
                             {"n": Count("pk", distinct=True)})
    informados = por_miembro(sel, dw.HechoEstudio.objects.filter(ocho.filtro("fecha_informe")),
                             {"n": Count("pk", distinct=True)})
    salida = {}
    for k, d in pendientes.items():
        por_semana = (informados.get(k, {}).get("n") or 0) / 8
        salida[k] = (round(7 * (d["n"] or 0) / por_semana, 1) if por_semana else None, d["n"] or 0)
    return salida


dias_backlog.casos = lambda ctx: [(dw.HechoEstudio.objects.filter(estado_id__in=(DATOS_CRUDOS, EN_ANALISIS)),
                                   Count("pk", distinct=True))]


def medicos_activos(ctx, sel):
    datos = por_miembro(sel, _consulta(dw.HechoEstudio, ctx, "fecha_alta", Q(medico__isnull=False)),
                        {"n": Count("medico", distinct=True)})
    return {k: (d["n"] or 0, d["n"] or 0) for k, d in datos.items()}


medicos_activos.casos = lambda ctx: [(_consulta(dw.HechoEstudio, ctx, "fecha_alta", Q(medico__isnull=False)),
                                      Count("medico", distinct=True))]


def pipeline(ctx, sel):
    datos = por_miembro(sel, dw.HechoPresupuesto.objects.filter(en_pipeline=True), {"v": Sum("importe"),
                                                                                    "n": Count("pk")})
    return {k: (round(float(d["v"] or 0), 2), d["n"] or 0) for k, d in datos.items()}


T = tiempo
DESGLOSES: dict[str, DefDesglose] = {
    "estudios.altas": DefDesglose((GEO, PAT, EDAD, MEDICO, T("fecha_alta")),
                                  conteo(dw.HechoEstudio, "fecha_alta")),
    "estudios.informados": DefDesglose((GEO, PAT, EDAD, MEDICO, T("fecha_informe")),
                                       conteo(dw.HechoEstudio, "fecha_informe")),
    "estudios.pct_informados": DefDesglose(
        (GEO, PAT, EDAD, MEDICO, T("fecha_alta")),
        razon(dw.HechoEstudio, Q(fecha_informe__isnull=False), "fecha_alta"), formato="porcentaje", cuenta=False),
    "estudios.alta_a_informe": DefDesglose((GEO, PAT, EDAD, MEDICO, T("fecha_informe")),
                                           duracion(dw.HechoEstudio, "dias_alta_informe", "fecha_informe"),
                                           formato="dias", cuenta=False,
                                           nota="Mediana recalculada con todos los estudios de cada nivel."),
    "estudios.estancados": DefDesglose((Eje("circuito", "estado"), GEO, PAT, Eje("accion")),
                                       conteo(dw.HechoEstudio, None,
                                              lambda ctx: ESTADOS_ACTIVOS & Q(dias_en_estado__gt=ctx.umbrales.get(
                                                  "umbral_estancado_dias", UMBRAL_ESTANCADO_DIAS)))),
    "ingresos.recaudado": DefDesglose((Eje("medio"), Eje("cuotas"), MEDICO, T("fecha")),
                                      suma(dw.HechoPago, "importe_neto", "fecha"), formato="dinero", cuenta=False),
    "ingresos.ticket_promedio": DefDesglose((Eje("medio"), Eje("cuotas"), MEDICO, T("fecha")),
                                            promedio(dw.HechoPago, "importe_neto", "fecha"), formato="dinero",
                                            cuenta=False),
    "ingresos.tasa_autorizacion": DefDesglose(
        (T("fecha"),), razon(dw.HechoAutorizacion, Q(resultado="Autorizada"), "fecha", Q(es_ultima=True)),
        formato="porcentaje", cuenta=False),
    "clinica.tasa_positivos": DefDesglose(
        (PAT, EDAD, GEO, T("fecha_alta")),
        razon(dw.HechoEstudio, Q(resultado="Positivo"), "fecha_alta", ~Q(resultado=""), clinica=True),
        formato="porcentaje", cuenta=False),
    "clinica.pompe_urgente": DefDesglose((GEO, MEDICO, T("fecha_alta")),
                                         conteo(dw.HechoEstudio, "fecha_alta", Q(pompe_urgente_alta=True)),
                                         siempre=True),
    "extracciones.menos_2ml": DefDesglose(
        (GEO, T("fecha_toma")),
        razon(dw.HechoMuestra, Q(insuficiente=True), "fecha_toma", Q(insuficiente__isnull=False)),
        formato="porcentaje", cuenta=False, nota="Sobre las muestras con volumen cargado."),
    "extracciones.ocupacion": DefDesglose((GEO,), ocupacion, formato="porcentaje", cuenta=False),
    "extracciones.inasistencia": DefDesglose((GEO, Eje("hora", "", "franja"), T("fecha")),
                                             razon(dw.HechoTurno, Q(inasistencia=True), "fecha"),
                                             formato="porcentaje", cuenta=False),
    "logistica.lotes_abiertos": DefDesglose((Eje("completitud"), T("fecha_creacion")),
                                            conteo(dw.HechoLote, None, Q(abierto=True))),
    "logistica.lote_mas_antiguo": DefDesglose((T("fecha_creacion"),), maximo(dw.HechoLote, "dias_abierto", None,
                                                                              Q(abierto=True)),
                                              formato="dias", cuenta=False),
    "bioinformatica.backlog": DefDesglose((GEO, PAT, MEDICO, T("fecha_datos_crudos")),
                                          conteo(dw.HechoEstudio, None, Q(estado_id=DATOS_CRUDOS))),
    "bioinformatica.pompe_pendiente": DefDesglose(
        (GEO, MEDICO, T("fecha_datos_crudos")),
        conteo(dw.HechoEstudio, None, Q(pompe_urgente_hoy=True, estado_id__in=(DATOS_CRUDOS, EN_ANALISIS))),
        siempre=True),
    "bioinformatica.toma_a_informe": DefDesglose(
        (Eje("bioinformatico", "bioinformatico"), PAT, T("fecha_informe")),
        duracion(dw.HechoEstudio, "dias_toma_informe", "fecha_informe"), formato="dias", cuenta=False),
    "medicos.activos": DefDesglose((MEDICO, GEO, T("fecha_alta")),
                                   medicos_activos),
    "medicos.nuevos": DefDesglose((Eje("medico"), T("fecha_alta")),
                                  conteo(dw.DimPersonal, "fecha_alta", Q(rol="Médico tratante"))),
    "medicos.pct_cupones_usados": DefDesglose(
        (Eje("descuento"), MEDICO, T("fecha_creacion")),
        razon(dw.HechoCupon, Q(estado="Usado"), None, Q(estado__in=("Asignado al paciente", "Usado"))),
        formato="porcentaje", cuenta=False),
    "sistema.conciliacion_fedex": DefDesglose((Eje("lote"), T("fecha_creacion")),
                                              conteo(dw.HechoLote, None, Q(conciliar_fedex=True))),
    "sistema.conciliacion_ministerio": DefDesglose((Eje("lote"), T("fecha_creacion")),
                                                   conteo(dw.HechoLote, None, Q(conciliar_ministerio=True))),
    "sistema.sin_primer_acceso": DefDesglose((Eje("rol", "rol"), T("fecha_alta")),
                                             conteo(dw.HechoUsuario, None, Q(sin_primer_acceso=True))),
    "proyecciones.ingresos_proximo": DefDesglose((Eje("medio"),), proyeccion_ingresos, formato="dinero",
                                                 cuenta=False, nota="Estimación por tendencia de cada forma de pago."),
    "proyecciones.pipeline": DefDesglose((T("fecha"),), pipeline, formato="dinero", cuenta=False),
    "proyecciones.dias_backlog": DefDesglose((GEO, PAT), dias_backlog, formato="dias", cuenta=False),
}


def proteccion(sel, siempre: bool, consultas) -> object | None:
    """`oculto(miembro)` si el desglose se protege; None si no hace falta. En el total basta el propio valor."""
    if sel.es_total or not (siempre or sel.jerarquia.clave in SENSIBLES):
        return None
    mascaras = [mascara(sel, consulta, medida) for consulta, medida in consultas]
    return lambda miembro: any(oculto(miembro) for oculto in mascaras)


def finalizar(sel, valores: dict, casos: dict, *, cuenta: bool, siempre: bool, formato: str, oculto=None, nota=None,
              titulo="", clave="", pregunta="", limite: int = 12) -> dict:
    """Ordena los miembros y aplica la supresión de valores chicos (`oculto`); arma la respuesta de un desglose."""
    orden = ordenar(sel, {k: (v or 0) for k, v in valores.items()})
    if len(orden) > limite and sel.jerarquia.clave != "tiempo":
        orden = sorted(orden, key=lambda k: -(valores.get(k) or 0))[:limite]
        nota = (nota + " " if nota else "") + f"Se muestran los {limite} principales."
    visibles = {k: valores.get(k) for k in orden}
    if oculto is not None:
        visibles = {k: None if oculto(k) else ((v or 0) if cuenta else v) for k, v in visibles.items()}
    elif siempre:                                              # total de un conteo o una tasa clínica
        visibles = {k: (suprimir(int(v or 0)) if cuenta else None if 0 < casos.get(k, 0) < MINIMO else v)
                    for k, v in visibles.items()}
    suprimidos = any(visibles[k] is None and (casos.get(k, 0) or 0) > 0 for k in orden)
    return {
        "clave": clave, "titulo": titulo, "pregunta": pregunta, "formato": formato,
        "categoria": sel.salida(), "eje_etiqueta": sel.nivel.etiqueta,
        "filas": [{"categoria": k, "valor": visibles[k]} for k in orden],
        "suprimido": suprimidos,
        "nota": nota,
    }


def desglosar(ctx, clave: str, jerarquia=None, nivel=None, filtros=None) -> dict:
    definicion = DESGLOSES.get(clave)
    if definicion is None:
        raise RecursoNoEncontrado("Ese indicador no se puede desglosar.")
    # Sin nivel pedido, el primero por debajo del total (el desglose inicial de una tarjeta, no el más fino).
    ejes = tuple(Eje(e.jerarquia, e.prefijo, e.defecto or JERARQUIAS[e.jerarquia].niveles[1].clave)
                 for e in definicion.ejes)
    sel = seleccion(ejes, jerarquia, nivel, filtros, estricto=True)
    datos = definicion.calcular(ctx, sel)
    casos_de = getattr(definicion.calcular, "casos", None)
    valores = {k: v[0] for k, v in datos.items()}
    casos = {k: v[1] for k, v in datos.items()}
    nota = definicion.nota
    if sel.es_total is False and definicion.formato in ("porcentaje", "dias"):
        nota = (nota + " " if nota else "") + "Cada nivel se recalcula con sus propios casos."
    return finalizar(sel, valores, casos, cuenta=definicion.cuenta, siempre=definicion.siempre,
                     formato=definicion.formato, nota=nota, titulo=METRICAS[clave], clave=clave,
                     oculto=proteccion(sel, definicion.siempre, casos_de(ctx)) if casos_de else None,
                     pregunta=f"{METRICAS[clave]}, según la jerarquía elegida.")
