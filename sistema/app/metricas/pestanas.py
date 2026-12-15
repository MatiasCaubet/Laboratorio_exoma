"""Armado de cada pestaña del tablero de la Dirección (D-41) leyendo **solo el almacén de datos** (esquema estrella,
`almacen/`). Solo agregados, con supresión de valores chicos.

Cada gráfico se declara en `GRAFICOS` con su pestaña, su función y los niveles de agregación que admite (roll-up y
drill-down, CT del 2026-12-10):
- `tiempo`: la serie se puede ver por día, semana, mes, trimestre, semestre, año o todo el período (jerarquía de
  DimFecha). La pestaña fija un nivel para todos sus gráficos de tiempo y cada gráfico puede tener el suyo.
- `ejes`: jerarquías de categorías (`metricas/jerarquias.py`), p. ej. centro → provincia → región → total. El
  Director/a sube o baja de nivel con botones y baja dentro de una categoría con un clic.
Todo gráfico admite al menos una de las dos. Un nivel superior se recalcula desde el hecho (nunca se suman valores
ya publicados), así medianas, porcentajes y supresión son correctos en cada nivel.
Las métricas de estado («foto actual») son las de la última carga del almacén."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from statistics import median

from django.db.models import Count, Max, Q, Sum

from almacen import consultas as c
from almacen import jerarquias as ref
from almacen import models as dw
from almacen.extraccion import percentil
from config.errores import DatosInvalidos

from .armado import grafico, indicador, no_medible
from .catalogo import UMBRAL_ESTANCADO_DIAS
from .jerarquias import CAMPOS_TIEMPO, Eje, Seleccion, clave_tiempo, seleccion, texto_tiempo
from .privacidad import (
    MINIMO, hubo_supresion, porcentaje_protegido, proteger_jerarquia, suprimir, tasa_clinica_protegida,
)
from .proyecciones import tendencia_lineal

BLOQUES_POR_DIA = 36          # Firme: de 9 a 18, bloques de 15 minutos (O30, V07)
HORAS_AGENDA = range(9, 18)
DIAS_SEMANA = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
ESTADOS_ACTIVOS = ~Q(estado_id="Informado")
DATOS_CRUDOS = "Datos crudos recibidos desde la Facility de secuenciación"
EN_ANALISIS = "En análisis de un bioinformático"
MAXIMO_SERIES = 5             # en series por categoría: las 5 principales y «Otros»
TOTAL = "Total"
# Jerarquías clínicas, demográficas o por médico: sus conteos de personas se protegen en todo nivel (D-41, CT).
SENSIBLES = {"patologia", "presuntivo", "edad", "medico", "sospecha", "sintoma", "variante", "resultado"}


@dataclass
class Contexto:
    rango: c.Rango
    nivel: str                                         # nivel de tiempo de la pestaña
    ahora_carga: date                                  # día de la última carga (foto actual)
    umbrales: dict = field(default_factory=dict)
    propios: dict = field(default_factory=dict)        # {clave: {"tiempo", "jerarquia", "nivel_cat", "circular"}}
    ocultos: list = field(default_factory=list)        # ocultas en su pestaña y no fijadas en Inicio (no se calculan)
    validos: list = field(default_factory=list)        # niveles de tiempo válidos para el rango (se calcula una vez)
    pedido: dict = field(default_factory=dict)         # {clave: {...}} pedido puntual (drill-down), no se guarda

    def _eleccion(self, clave: str) -> dict:
        return {**(self.propios.get(clave) or {}), **(self.pedido.get(clave) or {})}

    def validos_de(self, clave: str) -> list[str]:
        """Niveles de tiempo que admite un gráfico: los propios de su definición (p. ej. proyecciones: semana o mes)
        o los válidos para el rango elegido."""
        propios = GRAFICOS[clave].niveles
        return list(propios) if propios else (self.validos or c.niveles_validos(self.rango))

    def tiempo_propio(self, clave: str) -> str | None:
        """El nivel guardado (o pedido) del gráfico, solo si es válido para él en el rango actual."""
        propio = self._eleccion(clave).get("tiempo")
        return propio if propio in self.validos_de(clave) else None

    def tiempo(self, clave: str) -> str:
        validos = self.validos_de(clave)
        return self.tiempo_propio(clave) or (self.nivel if self.nivel in validos else
                                             ("mes" if "mes" in validos else validos[0]))

    def cat(self, clave: str) -> Seleccion | None:
        eleccion = self._eleccion(clave)
        return seleccion(GRAFICOS[clave].ejes, eleccion.get("jerarquia"), eleccion.get("nivel_cat"),
                         eleccion.get("filtros"))


@dataclass(frozen=True)
class DefGrafico:
    pestana: str
    funcion: object
    tiempo: bool = False
    ejes: tuple = ()                    # jerarquías de categorías que admite (la primera es la inicial)
    niveles: tuple | None = None        # niveles de tiempo fijos del gráfico (None: los válidos para el rango)
    distribucion: bool = False    # partes excluyentes de un total (cada caso en una sola categoría)
    temporal: bool = False        # eje temporal no calendario (día de la semana, hora del día)
    personas: bool = False        # cuenta Pacientes: se protege en cualquier nivel con categorías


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


def _conteo(consulta, campo) -> dict:
    return dict(consulta.order_by().values(campo).annotate(n=Count("pk")).values_list(campo, "n"))


# =================================================================== Ayudas de jerarquías
def texto_miembro(sel: Seleccion | None, valor) -> str:
    """Etiqueta visible de un miembro (es también el valor que vuelve en un clic de drill-down)."""
    if sel is None or sel.nivel.campo is None:
        return TOTAL
    campo = sel.nivel.campo
    if campo in CAMPOS_TIEMPO:
        return texto_tiempo(campo, valor)
    if campo == "hora":
        return f"{valor}:00"
    if campo == "completo":
        return "Completos (10)" if valor else "Incompletos (Pompe urgente)"
    if campo == "habilitado":
        return "Pagados o autorizados" if valor else "Sin pagar ni autorizar"
    if campo == "especialidad" and not valor:
        return "Sin especialidad declarada"
    if valor in (None, ""):
        return "Sin dato"
    return str(valor)


# Dimensión de donde salen todos los miembros posibles (incluidos los que no tienen casos): así una categoría en cero
# también se ve y la supresión no revela cuál faltaba.
_UNIVERSOS = {
    "geografia": (dw.DimCentro, "nombre"), "patologia": (dw.DimPatologia, "id_patologia"),
    "presuntivo": (dw.DimPatologia, "id_patologia"), "circuito": (dw.DimEstado, "orden"),
    "edad": (dw.DimEdad, "orden"), "rol": (dw.DimRol, "rol"),
}
_ORDENES_FIJOS = {
    ("sospecha", "tipo"): ["Clínica", "Familiar"],
    ("hora", "hora"): [f"{h}:00" for h in HORAS_AGENDA],
    ("hora", "franja"): [ref.franja_horaria(9), ref.franja_horaria(13)],
    ("lote", "fase"): ["Armado del lote", "Autorización", "Despacho"],
    ("lote", "etapa"): list(ref.FASE_LOTE),
    ("muestra", "ubicacion"): [u for u, _ in dict.fromkeys(ref.UBICACION_MUESTRA.values())],
    ("muestra", "estado"): list(ref.UBICACION_MUESTRA),
    ("completitud", "tipo"): ["Completos (10)", "Incompletos (Pompe urgente)"],
    ("cupon", "situacion"): ["Vigente sin usar", "Vencido sin usar", "Usado"],
    ("cupon", "estado"): list(ref.ESTADOS_CUPON.values()),
}


def universo(sel: Seleccion) -> list[str] | None:
    """Miembros posibles del nivel elegido, en su orden natural y respetando los filtros del drill-down."""
    if sel.es_total:
        return [TOTAL]
    fijo = _ORDENES_FIJOS.get((sel.jerarquia.clave, sel.nivel.clave))
    if fijo is not None:
        return fijo
    origen = _UNIVERSOS.get(sel.jerarquia.clave)
    if origen is None:
        return None
    modelo, orden = origen
    filas = modelo.objects.filter(Seleccion(Eje(sel.eje.jerarquia), sel.indice, sel.filtros).q()).order_by(orden)
    return [texto_miembro(sel, v) for v in dict.fromkeys(filas.values_list(sel.nivel.campo, flat=True))]


def proteger(definicion: DefGrafico, sel: Seleccion | None) -> bool:
    if sel is None or sel.es_total:
        return False
    return sel.jerarquia.clave in SENSIBLES or definicion.personas


def por_miembro(sel: Seleccion | None, consulta, medidas: dict, prefijo: str | None = None) -> dict[str, dict]:
    """{miembro: {medida: valor}} agrupando el hecho por la columna del nivel elegido (con los filtros del clic)."""
    campo = sel.campo_con(prefijo) if (sel and prefijo is not None) else (sel.campo if sel else None)
    filtro = (sel.q_con(prefijo) if prefijo is not None else sel.q()) if sel else Q()
    qs = consulta.filter(filtro).order_by()
    if campo is None:
        return {TOTAL: qs.aggregate(**medidas)}
    salida = {}
    for fila in qs.values(campo).annotate(**medidas):
        miembro = texto_miembro(sel, fila[campo])
        actual = salida.setdefault(miembro, {k: 0 for k in medidas})
        for k in medidas:
            actual[k] = (actual[k] or 0) + (fila[k] or 0)
    return salida


def mascara(sel: Seleccion, consulta, medida, *, prefijo: str | None = None, rango: c.Rango | None = None,
            fecha_fk: str | None = None, nivel_tiempo: str | None = None):
    """`oculto(miembro, período=0)` para el nivel elegido, calculado sobre **toda** la jerarquía (sin los filtros del
    clic), así los niveles son consistentes entre sí (`privacidad.proteger_jerarquia`). `medida` cuenta los casos.
    Con `nivel_tiempo`, la protección es la de la tabla períodos × miembros."""
    profundidad = len(sel.jerarquia.niveles)
    cubetas, campos_tiempo = [("periodo",)], []
    if nivel_tiempo:
        cubetas = c.cubetas(rango, nivel_tiempo)
        campos_tiempo = [f"{fecha_fk}__{campo}" for campo in c.CAMPOS_NIVEL[nivel_tiempo]]
        consulta = consulta.filter(rango.filtro(fecha_fk))
    posicion = {cub: j for j, cub in enumerate(cubetas)}
    nodos, camino_niveles = {}, []
    for i in range(1, profundidad):
        nivel = Seleccion(sel.eje, i, [])
        campo = nivel.campo_con(prefijo) if prefijo is not None else nivel.campo
        camino_niveles.append((nivel, campo))
        columnas = campos_tiempo + [campo_nivel for _, campo_nivel in camino_niveles]
        for fila in consulta.order_by().values(*columnas).annotate(casos=medida):
            camino = tuple(texto_miembro(n, fila[campo_nivel]) for n, campo_nivel in camino_niveles)
            j = posicion.get(tuple(fila[campo_t] for campo_t in campos_tiempo) or ("periodo",))
            if j is not None:
                nodos.setdefault(camino, [0] * len(cubetas))[j] += fila["casos"] or 0
    ocultas, retener = proteger_jerarquia(nodos)
    del_nivel: dict[str, list[bool]] = {}
    for camino, fila in ocultas.items():
        if len(camino) == sel.indice:
            anterior = del_nivel.get(camino[-1], [False] * len(fila))
            del_nivel[camino[-1]] = [a or b for a, b in zip(anterior, fila)]

    def oculto(miembro: str, j: int = 0) -> bool:
        return retener or (miembro in del_nivel and del_nivel[miembro][j])

    return oculto


def ordenar(sel: Seleccion | None, valores: dict[str, float], *, completar=True) -> list[str]:
    """Orden de los miembros: el natural de la dimensión si lo hay (con ceros), si no de mayor a menor."""
    if sel is None:
        return list(valores)
    base = universo(sel) if completar else None
    if sel.jerarquia.clave == "tiempo" and not sel.es_total:   # cronológico, no por valor
        return sorted(valores, key=lambda k: str(clave_tiempo(sel.nivel.campo, k)))
    if base:
        return base + sorted(k for k in valores if k not in base)
    return sorted(valores, key=lambda k: (-(valores[k] or 0), k))


def filas_categoria(ctx, clave, consulta, medidas: dict, nombres: dict, *, prefijo=None, top=None) -> tuple:
    """Gráfico de categorías: una fila por miembro del nivel elegido, con supresión si corresponde."""
    sel = ctx.cat(clave)
    datos = por_miembro(sel, consulta, medidas, prefijo)
    primera = next(iter(medidas))
    orden = ordenar(sel, {k: v[primera] for k, v in datos.items()})
    if top:
        orden = sorted(orden, key=lambda k: -(datos.get(k, {}).get(primera) or 0))[:top]
    columnas = {m: {k: _redondear(datos.get(k, {}).get(m)) for k in orden} for m in medidas}
    suprimidos = False
    if proteger(GRAFICOS[clave], sel):
        for m, medida in medidas.items():
            oculto = mascara(sel, consulta, medida, prefijo=prefijo)
            columnas[m] = {k: None if oculto(k) else int(v) for k, v in columnas[m].items()}
        suprimidos = hubo_supresion(*columnas.values())
    filas = [{"categoria": k, **{nombres[m]: columnas[m][k] for m in medidas}} for k in orden]
    return filas, suprimidos


def periodo_fila(cub, nivel, rango) -> dict:
    """Etiqueta y límites de un período (los límites permiten bajar de nivel dentro de él con un clic)."""
    desde, hasta = c.limites_cubeta(cub, nivel, rango)
    return {"periodo": c.etiqueta_cubeta(cub, nivel), "_desde": desde.isoformat(), "_hasta": hasta.isoformat()}


def _serie_filas(ctx, clave, consulta, fecha_fk, medidas, nombres):
    """Filas de una serie de tiempo al nivel elegido para el gráfico, con todas las cubetas del período."""
    nivel = ctx.tiempo(clave)
    datos = c.serie(consulta, fecha_fk, ctx.rango, nivel, medidas)
    return [{**periodo_fila(cub, nivel, ctx.rango),
             **{n: _redondear(datos.get(cub, {}).get(m)) for m, n in nombres.items()}}
            for cub in c.cubetas(ctx.rango, nivel)]


def serie_por_categoria(ctx, clave, consulta, fecha_fk, medida, *, prefijo=None, etiqueta_total="Total",
                        total=None, casos=None) -> tuple[list, list, bool]:
    """Serie de tiempo partida por los miembros del nivel elegido (las 5 principales y «Otros»). En «Total» es una
    sola serie; `total` permite tomarla de un agregado diario. Con una jerarquía sensible, la tabla períodos ×
    miembros se protege en filas y columnas (como «Estudios por patología en el tiempo»). `casos`: cómo contar los
    casos cuando `medida` no es un conteo (importes): la supresión se decide con ellos y el importe no se altera."""
    sel = ctx.cat(clave)
    nivel = ctx.tiempo(clave)
    cubetas = c.cubetas(ctx.rango, nivel)
    if sel is None or sel.es_total:
        consulta_total, fecha_total, medida_total = total or (consulta, fecha_fk, medida)
        datos = c.serie(consulta_total, fecha_total, ctx.rango, nivel, {"n": medida_total})
        filas = [{**periodo_fila(cub, nivel, ctx.rango), "total": _redondear(datos.get(cub, {}).get("n"))}
                 for cub in cubetas]
        return filas, [("total", etiqueta_total)], False
    campo = sel.campo_con(prefijo) if prefijo is not None else sel.campo
    filtro = sel.q_con(prefijo) if prefijo is not None else sel.q()
    crudos = c.serie(consulta.filter(filtro), fecha_fk, ctx.rango, nivel, {"n": medida}, por=campo)
    datos = defaultdict(float)
    totales = Counter()
    for (cub, valor), v in crudos.items():
        miembro = texto_miembro(sel, valor)
        datos[(cub, miembro)] += float(v["n"] or 0)
        totales[miembro] += float(v["n"] or 0)
    principales = [k for k, _ in totales.most_common(MAXIMO_SERIES)]
    claves = {k: f"s{i}" for i, k in enumerate(principales)}
    hay_otros = len(totales) > len(principales)
    resto = [o for o in totales if o not in claves]
    tabla = [[datos.get((cub, k), 0) for k in principales] + ([sum(datos.get((cub, o), 0) for o in resto)]
                                                             if hay_otros else []) for cub in cubetas]
    suprimidos = False
    if proteger(GRAFICOS[clave], sel):
        oculto = mascara(sel, consulta, casos or medida, prefijo=prefijo, rango=ctx.rango, fecha_fk=fecha_fk,
                         nivel_tiempo=nivel)
        for j, (cub, fila) in enumerate(zip(cubetas, tabla)):
            # «Otros» se oculta si incluye algún miembro oculto en ese período.
            tapadas = [oculto(k, j) for k in principales] + (
                [any(oculto(o, j) and datos.get((cub, o), 0) for o in resto)] if hay_otros else [])
            suprimidos |= any(t and v for t, v in zip(tapadas, fila))
            tabla[j] = [None if t else v for t, v in zip(tapadas, fila)]
    series_claves = [claves[k] for k in principales] + (["otros"] if hay_otros else [])
    filas = [{**periodo_fila(cub, nivel, ctx.rango),
              **{sk: (_redondear(v) if v is not None else None) for sk, v in zip(series_claves, fila)}}
             for cub, fila in zip(cubetas, tabla)]
    series = [(claves[k], k, k) for k in principales] + ([("otros", "Otros")] if hay_otros else [])
    return filas, series, suprimidos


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
    sel = ctx.cat(clave)
    if sel is None or sel.es_total:
        filas = _serie_filas(ctx, clave, dw.AgregadoEstudiosDia.objects, "fecha",
                             {"a": Sum("solicitados"), "i": Sum("informados")}, {"a": "solicitados", "i": "informados"})
        return grafico(clave, "¿Cuántos estudios se solicitan e informan, y cuándo hay más actividad?", "linea",
                       "periodo", [("solicitados", "Solicitados"), ("informados", "Informados")], filas)
    filas, series, suprimidos = serie_por_categoria(ctx, clave, dw.HechoEstudio.objects, "fecha_alta",
                                                    Count("pk", distinct=True))
    return grafico(clave, "¿Cuántos estudios se solicitan en cada categoría y cuándo?", "barras_apiladas", "periodo",
                   series, filas, hay_suprimidos=suprimidos,
                   nota="Estudios solicitados por período. Un estudio con varias patologías cuenta en cada una.")


def g_estudios_por_estado(ctx, clave):
    filas, suprimidos = filas_categoria(ctx, clave, dw.HechoEstudio.objects, {"n": Count("pk", distinct=True)},
                                        {"n": "cantidad"})
    return grafico(clave, "¿Dónde está hoy cada estudio?", "barras", "categoria", [("cantidad", "Estudios")], filas,
                   hay_suprimidos=suprimidos,
                   nota="A la fecha de la última carga. Estado → etapa → fase: Facility agrupa En viaje y Siendo "
                        "procesado; la fase sigue el vocabulario de calidad de laboratorio (pre, analítica y post).")


def g_estudios_por_etapa(ctx, clave):
    filas, suprimidos = filas_categoria(ctx, clave, dw.HechoEstudio.objects, {"n": Count("pk", distinct=True)},
                                        {"n": "cantidad"})
    return grafico(clave, "¿En qué etapa del circuito se concentran los estudios?", "dona", "categoria",
                   [("cantidad", "Estudios")], filas, hay_suprimidos=suprimidos, nota="A la fecha de la última carga.")


def g_proxima_accion(ctx, clave):
    filas, _ = filas_categoria(ctx, clave, dw.HechoEstudio.objects.filter(ESTADOS_ACTIVOS), {"n": Count("pk")},
                               {"n": "cantidad"})
    return grafico(clave, "¿Qué hace falta para que avance cada estudio y quién lo hace?", "barras_horizontales",
                   "categoria", [("cantidad", "Estudios")], filas,
                   nota="Estudios no informados, a la fecha de la última carga. Acción → responsable: criterio derivado "
                        "del estado, el pago, la autorización, el turno, la muestra y el lote.")


def g_pendiente_mas_antiguo(ctx, clave):
    sel = ctx.cat(clave)
    datos = por_miembro(sel, dw.HechoEstudio.objects.filter(ESTADOS_ACTIVOS),
                        {"cantidad": Count("pk"), "dias_max": Max("dias_en_estado")})
    orden = sorted(datos, key=lambda k: -(datos[k]["dias_max"] or 0))
    responsable = {}
    if sel and sel.nivel.clave == "accion":
        responsable = dict(dw.HechoEstudio.objects.filter(ESTADOS_ACTIVOS).values_list("accion", "responsable"))
    filas = [{"categoria": k, **({"responsable": responsable.get(k, "")} if responsable else {}),
              "cantidad": datos[k]["cantidad"], "dias_max": round(datos[k]["dias_max"] or 0)} for k in orden]
    series = ([("responsable", "Responsable")] if responsable else []) + [
        ("cantidad", "Estudios"), ("dias_max", "Días del más antiguo")]
    return grafico(clave, "¿Qué actividad tiene el pendiente más viejo?", "tabla", "categoria", series, filas,
                   nota="Días desde que el estudio entró en su estado actual, a la fecha de la última carga.")


def g_tramos(ctx, clave):
    sel = ctx.cat(clave)
    consulta = dw.HechoTramo.objects.filter(ctx.rango.filtro("fecha_fin")).filter(sel.q())
    por, orden = defaultdict(list), {}
    for tramo, fase, n, dias in consulta.values_list("tramo", "fase", "orden", "dias"):
        miembro = {"tramo": tramo, "fase": fase}.get(sel.nivel.clave, TOTAL)
        por[miembro].append(dias)
        orden[miembro] = min(orden.get(miembro, 99), n)
    if sel.nivel.clave == "tramo":                # todos los tramos, aunque no tengan casos en el período
        for tramo, n in dw.HechoTramo.objects.filter(sel.q()).values_list("tramo", "orden").distinct():
            orden.setdefault(tramo, n)
    filas, suprimidos = [], False
    for miembro in sorted(orden, key=lambda k: orden[k]):
        r = _duraciones(por.get(miembro, []))
        suprimidos |= r["suprimido"]
        filas.append({"categoria": miembro, "mediana": r["mediana"], "p90": r["p90"], "casos": r["n"]})
    return grafico(clave, "¿Qué tramo del circuito demora más?", "barras", "categoria",
                   [("mediana", "Mediana"), ("p90", "p90")], filas, formato="dias", hay_suprimidos=suprimidos,
                   nota="Tramos terminados en el período; al subir de nivel la mediana se recalcula con todos los casos "
                        "(no se promedian medianas). No se miden los pasos administrativos ni En viaje → Siendo "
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
    sel = ctx.cat(clave)
    if sel is not None and sel.jerarquia.clave == "medio":
        # Medio y vía están en el agregado diario: el roll-up sale de ahí, sin volver al hecho.
        filas, series, _ = serie_por_categoria(ctx, clave, dw.AgregadoIngresosDia.objects, "fecha", Sum("monto"),
                                               etiqueta_total="USD")
    else:
        filas, series, _ = serie_por_categoria(
            ctx, clave, dw.HechoPago.objects, "fecha", Sum("importe_neto"), etiqueta_total="USD",
            total=(dw.AgregadoIngresosDia.objects, "fecha", Sum("monto")), casos=Count("pk"))
    apiladas = len(series) > 1
    return grafico(clave, "¿Cómo evoluciona lo recaudado?", "barras_apiladas" if apiladas else "barras", "periodo",
                   series, filas, formato="dinero",
                   nota="USD netos de cupones. Las obras sociales no se cobran en el laboratorio.")


def g_medios_pago(ctx, clave):
    sel = ctx.cat(clave)
    pagos = por_miembro(sel, dw.HechoPago.objects.filter(ctx.rango.filtro("fecha")), {"n": Count("pk")})
    filas = {k: v["n"] or 0 for k, v in pagos.items()}
    nota = "Pagos particulares y autorizaciones favorables de obra social del período."
    if sel.jerarquia.clave == "medio":
        autorizadas = dw.HechoAutorizacion.objects.filter(ctx.rango.filtro("fecha"), es_ultima=True,
                                                          resultado="Autorizada").count()
        via_elegida = sel.filtro_de("via")
        if via_elegida in (None, ref.VIA_OBRA_SOCIAL):
            miembro = {"total": TOTAL, "via": ref.VIA_OBRA_SOCIAL, "medio": "Obra social autorizada"}[sel.nivel.clave]
            if via_elegida == ref.VIA_OBRA_SOCIAL:
                filas = {}
            filas[miembro] = filas.get(miembro, 0) + autorizadas
    else:
        nota = "Solo pagos particulares: una obra social no paga en cuotas."
    orden = sorted(filas, key=lambda k: -filas[k])
    return grafico(clave, "¿Por qué vía se habilitan económicamente los estudios?", "dona", "categoria",
                   [("cantidad", "Pagos y autorizaciones")], [{"categoria": k, "cantidad": filas[k]} for k in orden],
                   nota=nota)


def g_decisiones_os(ctx, clave):
    sel = ctx.cat(clave)
    ultimas = dw.HechoAutorizacion.objects.filter(ctx.rango.filtro("fecha"), es_ultima=True)
    sin_decision = dw.HechoEstudio.objects.filter(accion="Registrar la decisión de la obra social").count()
    if sel.es_total:
        filas = [{"categoria": "Decisiones y pendientes", "cantidad": ultimas.count() + sin_decision}]
    else:
        filas = [{"categoria": "Autorizadas", "cantidad": ultimas.filter(resultado="Autorizada").count()},
                 {"categoria": "Rechazadas", "cantidad": ultimas.filter(resultado="Rechazada").count()},
                 {"categoria": "En Pendiente de autorización sin decisión", "cantidad": sin_decision}]
    return grafico(clave, "¿Cómo se resuelven las autorizaciones de obra social?", "barras", "categoria",
                   [("cantidad", "Estudios")], filas,
                   nota="Las decisiones son del período; los estudios sin decisión, de la última carga.")


def g_conversion(ctx, clave):
    filas, _ = filas_categoria(ctx, clave, dw.HechoPresupuesto.objects.filter(ctx.rango.filtro("fecha")),
                               {"n": Count("pk")}, {"n": "cantidad"})
    for fila in filas:
        if fila["categoria"] == TOTAL:
            fila["categoria"] = "Presupuestos emitidos"
    return grafico(clave, "¿Cuántos presupuestos emitidos terminan pagados o autorizados?", "barras", "categoria",
                   [("cantidad", "Presupuestos")], filas,
                   nota="Presupuestos emitidos en el período y su situación a la fecha de la última carga. El total "
                        "(emitidos) es la suma de las dos situaciones.")


def g_cuotas(ctx, clave):
    filas, _ = filas_categoria(ctx, clave, dw.HechoPago.objects.filter(ctx.rango.filtro("fecha")), {"n": Count("pk")},
                               {"n": "cantidad"})
    orden_cuotas = {"1 pago": 1, "3 cuotas": 3, "6 cuotas": 6, "12 cuotas": 12}
    filas.sort(key=lambda f: orden_cuotas.get(f["categoria"], 0) or -f["cantidad"])
    return grafico(clave, "¿En cuántas cuotas se paga?", "barras", "categoria", [("cantidad", "Pagos")], filas,
                   nota="Cuotas → plazo (contado, financiado corto o largo) → modalidad (contado o financiado).")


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


def g_por_patologia(ctx, clave):
    sel = ctx.cat(clave)
    presuntivos = por_miembro(sel, dw.HechoPresuntivo.objects.filter(ctx.rango.filtro("fecha_alta")),
                              {"n": Count("pk")}, prefijo="patologia")
    puente = dw.PuenteEstudioPatologia.objects.filter(ctx.rango.filtro("estudio__fecha_alta"))
    investigados = por_miembro(sel, puente, {"n": Count("estudio", distinct=True)}, prefijo="patologia")
    positivos = por_miembro(sel, puente.filter(estudio__resultado="Positivo"), {"n": Count("estudio", distinct=True)},
                            prefijo="patologia")
    nombres = universo(sel) or sorted(set(presuntivos) | set(investigados))
    medidas = {
        "pre": (presuntivos, dw.HechoPresuntivo.objects.filter(ctx.rango.filtro("fecha_alta")), Count("pk")),
        "inv": (investigados, puente, Count("estudio", distinct=True)),
        "pos": (positivos, puente.filter(estudio__resultado="Positivo"), Count("estudio", distinct=True)),
    }
    valores = {}
    for nombre_medida, (datos, consulta, medida) in medidas.items():
        columna = {n: datos.get(n, {}).get("n") or 0 for n in nombres}
        if sel.es_total:
            valores[nombre_medida] = {n: suprimir(v) for n, v in columna.items()}
        else:
            oculto = mascara(sel, consulta, medida, prefijo="patologia")
            valores[nombre_medida] = {n: None if oculto(n) else v for n, v in columna.items()}
    pre, inv, pos = valores["pre"], valores["inv"], valores["pos"]
    return grafico(clave, "¿Qué patologías se sospechan, se investigan y dan resultado positivo?", "barras",
                   "categoria", [("presuntivos", "Presuntivos"), ("investigados", "Investigados"),
                                 ("positivos", "Con resultado positivo")],
                   [{"categoria": n, "presuntivos": pre[n], "investigados": inv[n], "positivos": pos[n]}
                    for n in nombres],
                   hay_suprimidos=hubo_supresion(pre, inv, pos),
                   nota="Un estudio con varias patologías cuenta en cada una, y una sola vez en su grupo o familia; "
                        "«con resultado positivo» no es un diagnóstico confirmado de esa patología.")


def g_evolucion_patologias(ctx, clave):
    """Estudios investigados (o diagnósticos presuntivos) por patología en cada período. Cruce clínico × tiempo:
    supresión de valores chicos en la tabla completa períodos × miembros (con complementaria)."""
    sel = ctx.cat(clave)
    if sel.jerarquia.clave == "presuntivo":
        consulta, fecha_fk, medida = dw.HechoPresuntivo.objects, "fecha_alta", Count("pk")
    else:
        consulta, fecha_fk, medida = dw.PuenteEstudioPatologia.objects, "estudio__fecha_alta", Count("estudio",
                                                                                                    distinct=True)
    filas, series, suprimidos = serie_por_categoria(ctx, clave, consulta, fecha_fk, medida, prefijo="patologia",
                                                    etiqueta_total="Estudios")
    sin_publicar = suprimidos and all(v is None for f in filas for k, v in f.items() if not k.startswith(("_", "per")))
    return grafico(clave, "¿Cómo cambia en el tiempo lo que se estudia?", "barras_apiladas", "periodo", series, filas,
                   hay_suprimidos=suprimidos,
                   nota=("Pocos casos en el período: no se pueden mostrar sin permitir deducir valores, así que se "
                         "ocultan todos. Probá un período más largo o un nivel mayor." if sin_publicar
                         else "Un estudio con varias patologías cuenta en cada una." + (
                             " Algunas celdas de 5 o más también se ocultan para proteger a las de menos de 5."
                             if suprimidos else "")))


def g_positivos_por_patologia(ctx, clave):
    sel = ctx.cat(clave)
    if sel.jerarquia.clave == "edad":
        consulta, prefijo, contar = dw.HechoEstudio.objects.filter(ctx.rango.filtro("fecha_alta")), "edad", "pk"
        positivos_q = Q(resultado="Positivo")
        consulta = consulta.exclude(resultado="")
    else:
        consulta = dw.PuenteEstudioPatologia.objects.filter(ctx.rango.filtro("estudio__fecha_alta")).exclude(
            estudio__resultado="")
        prefijo, contar, positivos_q = "patologia", "estudio", Q(estudio__resultado="Positivo")
    total = por_miembro(sel, consulta, {"n": Count(contar, distinct=True)}, prefijo=prefijo)
    positivos = por_miembro(sel, consulta.filter(positivos_q), {"n": Count(contar, distinct=True)}, prefijo=prefijo)
    nombres = universo(sel) or sorted(total)
    ocultos = []
    if proteger(GRAFICOS[clave], sel):
        ocultos = [mascara(sel, parte, Count(contar, distinct=True), prefijo=prefijo)
                   for parte in (consulta, consulta.filter(positivos_q), consulta.exclude(positivos_q))]
    tasas = [{"categoria": n,
              "porcentaje": None if any(o(n) for o in ocultos) else tasa_clinica_protegida(
                  positivos.get(n, {}).get("n") or 0, total.get(n, {}).get("n") or 0)}
             for n in nombres]
    return grafico(clave, "¿Qué porcentaje de los estudios dio positivo en cada categoría?", "barras", "categoria",
                   [("porcentaje", "% positivo")], tasas, formato="porcentaje",
                   hay_suprimidos=any(f["porcentaje"] is None and (total.get(f["categoria"], {}).get("n") or 0)
                                      for f in tasas),
                   nota="La tasa de cada nivel se recalcula con sus estudios (no se promedian porcentajes).")


def g_clasificacion_variantes(ctx, clave):
    filas, suprimidos = filas_categoria(ctx, clave, dw.HechoVariante.objects.filter(ctx.rango.filtro("fecha")),
                                        {"n": Count("pk")}, {"n": "cantidad"})
    return grafico(clave, "¿Cómo se clasifican las variantes registradas?", "barras", "categoria",
                   [("cantidad", "Variantes")], filas, hay_suprimidos=suprimidos,
                   nota="Variantes de los informes publicados en el período, agrupadas según ACMG (patogénicas, de "
                        "significado incierto y benignas). Puede faltar la clasificación cuando la API no la informa.")


def g_tipo_sospecha(ctx, clave):
    filas, suprimidos = filas_categoria(ctx, clave, dw.HechoPaciente.objects.filter(ctx.rango.filtro("fecha_alta")),
                                        {"n": Count("pk")}, {"n": "cantidad"})
    return grafico(clave, "¿Cómo son los pacientes que se dan de alta?", "dona", "categoria",
                   [("cantidad", "Pacientes")], filas, hay_suprimidos=suprimidos,
                   nota="Por tipo de sospecha (clínica o familiar) o por edad al alta, en rangos. No se guarda la fecha "
                        "de nacimiento.")


def g_sintomas(ctx, clave):
    filas, suprimidos = filas_categoria(ctx, clave, dw.HechoSintoma.objects.filter(ctx.rango.filtro("fecha_alta")),
                                        {"n": Count("pk")}, {"n": "cantidad"}, top=10)
    return grafico(clave, "¿Qué síntomas se registran más al dar de alta pacientes?", "barras_horizontales",
                   "categoria", [("cantidad", "Pacientes")], filas, hay_suprimidos=suprimidos,
                   nota="Diez principales. Al subir de nivel se agrupan según su rol en el catálogo clínico: cardinal "
                        "de alguna patología, solo secundario o fuera del catálogo.")


# =================================================================== Extracciones
def _capacidad_por_centro(rango: c.Rango) -> int:
    dias = dw.DimFecha.objects.filter(fecha__gte=rango.desde, fecha__lte=rango.hasta, es_habil=True).count()
    return dias * BLOQUES_POR_DIA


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
    filas, series, _ = serie_por_categoria(ctx, clave, dw.AgregadoMuestrasDia.objects, "fecha", Sum("muestras"),
                                           etiqueta_total="Muestras")
    return grafico(clave, "¿Cuántas muestras se toman en cada lugar y cuándo?", "barras_apiladas", "periodo",
                   series, filas, nota="Centro → provincia → región (INDEC) → total.")


def g_turnos_proximos(ctx, clave):
    hoy = ctx.ahora_carga
    filas, _ = filas_categoria(ctx, clave, dw.HechoTurno.objects.filter(
        cancelado=False, fecha__fecha__gte=hoy, fecha__fecha__lt=hoy + timedelta(days=7)), {"n": Count("pk")},
        {"n": "cantidad"})
    return grafico(clave, "¿Cuántos turnos hay reservados en los próximos 7 días?", "barras", "categoria",
                   [("cantidad", "Turnos")], filas, nota="Desde el día de la última carga y por 7 días.")


def g_menos_2ml_por_centro(ctx, clave):
    sel = ctx.cat(clave)
    datos = por_miembro(sel, dw.AgregadoMuestrasDia.objects.filter(ctx.rango.filtro("fecha")),
                        {"v": Sum("con_volumen"), "i": Sum("insuficientes")})
    filas = [{"categoria": k, "porcentaje": round(100 * (d["i"] or 0) / d["v"], 1)}
             for k in ordenar(sel, {k: d["v"] for k, d in datos.items()}, completar=False)
             if (d := datos[k])["v"]]
    return grafico(clave, "¿Dónde hay más muestras insuficientes?", "barras", "categoria",
                   [("porcentaje", "% con menos de 2 ml")], filas, formato="porcentaje",
                   nota="El porcentaje de cada nivel se recalcula con sus muestras (no se promedian porcentajes).")


def g_ocupacion_por_centro(ctx, clave):
    sel = ctx.cat(clave)
    capacidad = _capacidad_por_centro(ctx.rango)
    centros = Counter(texto_miembro(sel, v) for v in dw.DimCentro.objects.filter(
        Seleccion(Eje("geografia"), sel.indice, sel.filtros).q()).values_list(sel.nivel.campo or "pk", flat=True))
    if sel.es_total:
        centros = Counter({TOTAL: sum(centros.values())})
    tomados = por_miembro(sel, dw.AgregadoTurnosDia.objects.filter(ctx.rango.filtro("fecha")), {"t": Sum("turnos")})
    return grafico(clave, "¿Qué lugares tienen la agenda más ocupada?", "barras", "categoria",
                   [("porcentaje", "% de ocupación")],
                   [{"categoria": k, "porcentaje": round(100 * (tomados.get(k, {}).get("t") or 0) / (capacidad * n), 1)
                     if capacidad and n else None} for k, n in sorted(centros.items())], formato="porcentaje",
                   nota="Turnos no cancelados sobre los bloques posibles de los centros de cada lugar.")


def g_ausentismo_por_centro(ctx, clave):
    sel = ctx.cat(clave)
    datos = por_miembro(sel, dw.HechoTurno.objects.filter(ctx.rango.filtro("fecha")),
                        {"t": Count("pk", filter=Q(cancelado=False)), "ca": Count("pk", filter=Q(cancelado=True)),
                         "ina": Count("pk", filter=Q(inasistencia=True))})
    filas = []
    for k in ordenar(sel, {k: d["t"] for k, d in datos.items()}, completar=False):
        d = datos[k]
        total = (d["t"] or 0) + (d["ca"] or 0)
        filas.append({"categoria": k, "inasistencia": round(100 * (d["ina"] or 0) / total, 1) if total else 0,
                      "cancelacion": round(100 * (d["ca"] or 0) / total, 1) if total else 0})
    return grafico(clave, "¿Dónde y cuándo se pierden más turnos?", "barras", "categoria",
                   [("inasistencia", "% inasistencia"), ("cancelacion", "% cancelación")], filas, formato="porcentaje")


def g_demanda_dia(ctx, clave):
    """Eje fijo (día hábil de la semana); la jerarquía elegida parte la demanda en series (total → región → …)."""
    sel = ctx.cat(clave)
    consulta = dw.HechoTurno.objects.filter(ctx.rango.filtro("fecha"), cancelado=False).filter(sel.q())
    if sel.es_total:
        conteo = _conteo(consulta, "fecha__dia_semana")
        return grafico(clave, "¿Qué días de la semana se piden más turnos?", "radar", "dia", [("cantidad", "Turnos")],
                       [{"dia": DIAS_SEMANA[d], "cantidad": conteo.get(d, 0)} for d in range(5)])
    datos = defaultdict(int)
    totales = Counter()
    for dia, valor, n in consulta.order_by().values_list("fecha__dia_semana", sel.campo).annotate(n=Count("pk")):
        miembro = texto_miembro(sel, valor)
        datos[(dia, miembro)] += n
        totales[miembro] += n
    principales = [k for k, _ in totales.most_common(MAXIMO_SERIES)]
    claves = {k: f"s{i}" for i, k in enumerate(principales)}
    filas = [{"dia": DIAS_SEMANA[d], **{claves[k]: datos.get((d, k), 0) for k in principales}} for d in range(5)]
    return grafico(clave, "¿Qué días de la semana se piden más turnos, y dónde?", "barras", "dia",
                   [(claves[k], k, k) for k in principales], filas,
                   nota="Las cinco categorías con más turnos.")


def g_demanda_hora(ctx, clave):
    filas, _ = filas_categoria(ctx, clave, dw.HechoTurno.objects.filter(ctx.rango.filtro("fecha"), cancelado=False),
                               {"n": Count("pk")}, {"n": "cantidad"})
    return grafico(clave, "¿Qué franjas horarias tienen más demanda?", "barras", "categoria", [("cantidad", "Turnos")],
                   filas, nota="Hora → franja (mañana o tarde) → total.")


# =================================================================== Logística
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
    filas, _ = filas_categoria(ctx, clave, dw.HechoMuestra.objects, {"n": Count("pk")}, {"n": "cantidad"})
    return grafico(clave, "¿Dónde están hoy las muestras?", "barras", "categoria", [("cantidad", "Muestras")], filas,
                   nota="A la fecha de la última carga. Estado logístico → ubicación física.")


def g_lotes_por_etapa(ctx, clave):
    filas, _ = filas_categoria(ctx, clave, dw.HechoLote.objects, {"n": Count("pk")}, {"n": "cantidad"})
    return grafico(clave, "¿En qué paso se acumulan los lotes?", "barras", "categoria", [("cantidad", "Lotes")], filas,
                   nota="A la fecha de la última carga. Etapa → fase del envío (armado, autorización, despacho).")


def g_completos(ctx, clave):
    filas, _ = filas_categoria(ctx, clave, dw.HechoLote.objects.filter(ctx.rango.filtro("fecha_listo")),
                               {"n": Count("pk")}, {"n": "cantidad"})
    for fila in filas:
        if fila["categoria"] == TOTAL:
            fila["categoria"] = "Lotes listos para envío"
    return grafico(clave, "¿Cuántos lotes salen completos?", "dona", "categoria", [("cantidad", "Lotes")], filas,
                   nota="Lotes que quedaron listos para envío en el período. Un lote sale incompleto solo por Pompe "
                        "urgente (se deduce de la cantidad: no queda registrado el motivo).")


def g_lotes_en_el_tiempo(ctx, clave):
    filas, series, _ = serie_por_categoria(ctx, clave, dw.HechoLote.objects, "fecha_listo", Count("pk"),
                                           etiqueta_total="Lotes")
    return grafico(clave, "¿Cuántos lotes salen hacia la Facility en cada período?", "barras_apiladas", "periodo",
                   series, filas, nota="Lotes que quedaron listos para envío en cada período.")


def g_avance_ordenes(ctx, clave):
    sel = ctx.cat(clave)
    del_dia = Q(fecha__fecha__lte=ctx.ahora_carga) & (Q(fecha_cierre__isnull=True)
                                                      | Q(fecha_cierre__fecha__gte=ctx.ahora_carga))
    datos = por_miembro(sel, dw.HechoOrden.objects.filter(del_dia),
                        {"centros": Sum("centros"), "recogidas": Sum("recogidas"), "entregadas": Sum("entregadas")})
    filas = [{"categoria": k, **{m: d[m] or 0 for m in ("centros", "recogidas", "entregadas")}}
             for k, d in sorted(datos.items()) if any(d.values())]
    return grafico(clave, "¿Cómo avanzan los recorridos del día?", "tabla", "categoria",
                   [("centros", "Centros"), ("recogidas", "Muestras recogidas"), ("entregadas", "Entregadas al central")],
                   filas, nota="Recorridos en curso o cerrados el día de la última carga. Transportista → provincia que cubre → región. No se "
                               "registra la visita a cada parada.")


def g_traslado(ctx, clave):
    sel = ctx.cat(clave)
    por = defaultdict(list)
    consulta = dw.HechoMuestra.objects.filter(ctx.rango.filtro("fecha_llegada")).filter(sel.q())
    for valor, dias in consulta.values_list(sel.campo or "pk", "dias_traslado"):
        por[texto_miembro(sel, valor) if sel.campo else TOTAL].append(dias)
    filas, suprimidos = [], False
    for categoria, dias in sorted(por.items()):
        r = _duraciones(dias)
        suprimidos |= r["suprimido"]
        filas.append({"categoria": categoria, "mediana": r["mediana"], "p90": r["p90"]})
    return grafico(clave, "¿Cuánto tarda una muestra en llegar al central?", "barras", "categoria",
                   [("mediana", "Mediana"), ("p90", "p90")], filas, formato="dias", hay_suprimidos=suprimidos,
                   nota="La mediana de cada nivel se recalcula con todas sus muestras.")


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


RANGOS_ANTIGUEDAD = (("0 a 7 días", 0, 7), ("8 a 14 días", 8, 14), ("15 a 30 días", 15, 30),
                     ("Más de 30 días", 31, 10**6))


def g_antiguedad_backlog(ctx, clave):
    sel = ctx.cat(clave)
    umbral = ctx.umbrales.get("umbral_estancado_dias", UMBRAL_ESTANCADO_DIAS)
    edades = [e or 0 for e in dw.HechoEstudio.objects.filter(estado_id=DATOS_CRUDOS).values_list("dias_en_estado",
                                                                                                flat=True)]
    dentro, fuera = f"Hasta {umbral} días", f"Más de {umbral} días (estancados)"
    elegido = sel.filtro_de("umbral")
    if elegido and elegido not in (dentro, fuera):
        raise DatosInvalidos("Ese valor no existe en la antigüedad.")
    if elegido:
        edades = [e for e in edades if (e <= umbral) == (elegido == dentro)]
    if sel.nivel.clave == "total":
        filas = [{"categoria": "Estudios sin tomar", "cantidad": len(edades)}]
    elif sel.nivel.clave == "umbral":
        filas = [{"categoria": dentro, "cantidad": sum(1 for e in edades if e <= umbral)},
                 {"categoria": fuera, "cantidad": sum(1 for e in edades if e > umbral)}]
    else:
        filas = [{"categoria": n, "cantidad": sum(1 for e in edades if a <= e <= b)} for n, a, b in RANGOS_ANTIGUEDAD]
    return grafico(clave, "¿Hace cuánto esperan los estudios sin tomar?", "barras", "categoria",
                   [("cantidad", "Estudios")], filas,
                   nota="Rangos de días → respecto del umbral de estancado (configurable) → total.")


def g_carga_bio(ctx, clave):
    filas, _ = filas_categoria(ctx, clave, dw.HechoEstudio.objects.filter(estado_id=EN_ANALISIS,
                                                                          bioinformatico__isnull=False),
                               {"n": Count("pk")}, {"n": "cantidad"})
    return grafico(clave, "¿Cuántos estudios tiene en análisis cada bioinformático?", "barras_horizontales",
                   "categoria", [("cantidad", "Estudios")], filas)


def g_flujo_bio(ctx, clave):
    filas = _serie_filas(ctx, clave, dw.AgregadoEstudiosDia.objects, "fecha",
                         {"r": Sum("datos_crudos"), "i": Sum("informados")}, {"r": "recibidos", "i": "informados"})
    return grafico(clave, "¿Entra más trabajo del que sale?", "linea", "periodo",
                   [("recibidos", "Datos crudos recibidos"), ("informados", "Informes publicados")], filas,
                   nota="Hoy los datos crudos solo llegan por simulación (la señal de la Facility está pendiente).")


# =================================================================== Médicos y catálogo
def indicadores_medicos(ctx: Contexto):
    r, ant = ctx.rango, ctx.rango.anterior()
    cupones = _conteo(dw.HechoCupon.objects, "estado")
    usados = cupones.get(ref.ESTADOS_CUPON["usado"], 0)
    entregados = cupones.get(ref.ESTADOS_CUPON["paciente"], 0) + usados
    return [
        indicador("medicos.activos", "¿Cuántos médicos solicitaron estudios en el período?",
                  dw.HechoEstudio.objects.filter(r.filtro("fecha_alta"), medico__isnull=False)
                  .values("medico").distinct().count(),
                  anterior=dw.HechoEstudio.objects.filter(ant.filtro("fecha_alta"), medico__isnull=False)
                  .values("medico").distinct().count()),
        indicador("medicos.nuevos", "¿Cuántos médicos se registraron en el período?",
                  dw.DimPersonal.objects.filter(r.filtro("fecha_alta"), rol="Médico tratante").count()),
        indicador("medicos.pct_cupones_usados", "De los cupones entregados a pacientes, ¿cuántos se usaron?",
                  round(100 * usados / entregados, 1) if entregados else None, formato="porcentaje",
                  nota="A la fecha de la última carga."),
    ]


def g_pacientes_nuevos(ctx, clave):
    sel = ctx.cat(clave)
    filas, series, suprimidos = serie_por_categoria(ctx, clave, dw.HechoPaciente.objects, "fecha_alta", Count("pk"),
                                                    etiqueta_total="Pacientes")
    nota = None
    if sel and sel.jerarquia.clave == "geografia":
        nota = "El core no guarda el domicilio: el lugar es el del centro de extracción del primer turno del paciente."
    return grafico(clave, "¿Cuántos pacientes nuevos se dan de alta, y cómo son?", "area" if len(series) == 1
                   else "barras_apiladas", "periodo", series, filas, hay_suprimidos=suprimidos, nota=nota)


def g_ranking(ctx, clave):
    filas, suprimidos = filas_categoria(ctx, clave, dw.HechoEstudio.objects.filter(ctx.rango.filtro("fecha_alta"),
                                                                                   medico__isnull=False),
                                        {"n": Count("pk")}, {"n": "cantidad"}, top=10)
    return grafico(clave, "¿Qué médicos o especialidades solicitan más estudios?", "barras_horizontales", "categoria",
                   [("cantidad", "Estudios")], filas, hay_suprimidos=suprimidos,
                   nota="Diez principales del período. Médico → especialidad (la primera por orden alfabético de las suyas) → total.")


def g_catalogo(ctx, clave):
    sel = ctx.cat(clave)
    filas_hecho = list(dw.HechoCatalogo.objects.filter(sel.q()).values(
        "cardinales", "secundarios", "genes", *([sel.campo] if sel.campo else [])))
    grupos = defaultdict(lambda: {"patologias": 0, "completas": 0, "secundarios": 0, "genes": 0})
    for f in filas_hecho:
        miembro = texto_miembro(sel, f[sel.campo]) if sel.campo else TOTAL
        g = grupos[miembro]
        g["patologias"] += 1
        g["completas"] += f["cardinales"] == 1 and f["secundarios"] >= 2 and f["genes"] > 0
        g["secundarios"] += f["secundarios"]
        g["genes"] += f["genes"]
    filas = [{"categoria": k, "completas": f"{g['completas']} de {g['patologias']}", "secundarios": g["secundarios"],
              "genes": g["genes"]} for k, g in sorted(grupos.items())]
    return grafico(clave, "¿Está completo el catálogo de cada patología?", "tabla", "categoria",
                   [("completas", "Patologías completas"), ("secundarios", "Síntomas secundarios"),
                    ("genes", "Genes")], filas,
                   nota="Completa: un síntoma cardinal, al menos dos secundarios y genes asociados.")


def g_cupones(ctx, clave):
    filas, _ = filas_categoria(ctx, clave, dw.HechoCupon.objects, {"n": Count("pk")}, {"n": "cantidad"})
    return grafico(clave, "¿En qué situación están los cupones?", "barras", "categoria", [("cantidad", "Cupones")],
                   filas, nota="A la fecha de la última carga. Estado → situación (vigente, vencido o usado); también "
                               "por banda de descuento o por médico → especialidad.")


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
    filas, _ = filas_categoria(
        ctx, clave, dw.HechoUsuario.objects,
        {"total": Count("pk"), "a30": Count("pk", filter=Q(dias_desde_ultimo_acceso__lte=30)),
         "a7": Count("pk", filter=Q(dias_desde_ultimo_acceso__lte=7))},
        {"total": "total", "a30": "activos_30", "a7": "activos_7"})
    filas = [f for f in filas if f["categoria"] != "Sin rol"]
    return grafico(clave, "¿Cuántos usuarios hay y cuántos usan el sistema?", "barras", "categoria",
                   [("total", "Total"), ("activos_30", "Activos 30 días"), ("activos_7", "Activos 7 días")], filas,
                   nota="A la fecha de la última carga. Rol → tipo de usuario (pacientes, médicos tratantes, personal).")


def g_bandeja(ctx, clave):
    filas, _ = filas_categoria(ctx, clave, dw.HechoBandeja.objects, {"n": Sum("cantidad")}, {"n": "cantidad"})
    return grafico(clave, "¿Qué tiene pendiente el Administrativo?", "barras_horizontales", "categoria",
                   [("cantidad", "Elementos")], filas,
                   nota="Grupos de la bandeja a la fecha de la última carga, agrupables por área de trabajo.")


def g_avisos(ctx, clave):
    filas, series, _ = serie_por_categoria(ctx, clave, dw.HechoAviso.objects, "fecha", Count("pk"),
                                           etiqueta_total="Avisos")
    return grafico(clave, "¿Qué avisos envía el sistema y cuándo?", "barras_apiladas", "periodo", series, filas,
                   nota="Solo los avisos aceptados por el módulo de avisos. Evento → proceso; o por rol → tipo de "
                        "destinatario; o por canal.")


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


def _grafico_proyeccion(clave, pregunta, cubetas, valores, formato="entero", nivel="mes", nota_extra=""):
    """Real del historial y, con datos suficientes, los períodos estimados con su rango probable. El período en curso
    está incompleto: no entra en el ajuste."""
    periodos = HORIZONTE[nivel][1]
    unidad = "meses" if nivel == "mes" else "semanas"
    proy = tendencia_lineal(valores[:-1], periodos + 1)
    datos = [{"periodo": c.etiqueta_cubeta(k, nivel), "real": v, "estimado": None, "rango": None}
             for k, v in zip(cubetas, valores)]
    if proy is None:
        return grafico(clave, pregunta, "proyeccion", "periodo", [("real", "Real")], datos, formato=formato,
                       estimacion=True, nota=(f"Sin datos suficientes para estimar (hacen falta al menos 4 {unidad} "
                                              "con actividad). " + nota_extra).strip())
    datos[-1].update(estimado=proy.valores[0], rango=[proy.minimos[0], proy.maximos[0]])
    siguiente = cubetas[-1]
    for i in range(1, periodos + 1):
        siguiente = _siguiente(siguiente, nivel)
        datos.append({"periodo": c.etiqueta_cubeta(siguiente, nivel), "real": None, "estimado": proy.valores[i],
                      "rango": [proy.minimos[i], proy.maximos[i]]})
    return grafico(clave, pregunta, "proyeccion", "periodo",
                   [("real", "Real"), ("estimado", "Estimado"), ("rango", "Rango probable")], datos, formato=formato,
                   estimacion=True,
                   nota=(f"Tendencia lineal sobre {proy.puntos_usados} {unidad} completos; rango de ±1 desvío. "
                         + nota_extra).strip())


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
                               formato="dinero", nivel=nivel,
                               nota_extra="Se estima sobre el total: partirla por categoría dejaría pocos puntos por serie.")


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
    nivel = ctx.tiempo(clave)
    cubetas, valores = _historia(ctx, dw.AgregadoTurnosDia.objects, Sum("turnos"), nivel)
    hoy = ctx.ahora_carga
    if nivel == "semana":
        proximo = hoy - timedelta(days=hoy.weekday()) + timedelta(days=7)
        rango_cap, unidad = c.Rango(proximo, proximo + timedelta(days=4)), "semana"
    else:
        inicio = (hoy.replace(day=1) + timedelta(days=32)).replace(day=1)
        rango_cap, unidad = c.Rango(inicio, (inicio + timedelta(days=32)).replace(day=1) - timedelta(days=1)), "mes"
    tope = _capacidad_por_centro(rango_cap) * dw.DimCentro.objects.count()
    resultado = _grafico_proyeccion(clave, "¿Alcanza la agenda para la demanda que viene?", cubetas, valores,
                                    nivel=nivel)
    proy = [f["rango"][1] for f in resultado["datos"] if f.get("rango")]
    maximo = max(proy or valores or [0])
    uso = _numero(100 * maximo / tope) if tope else "0"
    resultado["series"] = [{**s, "etiqueta": "Turnos tomados" if s["clave"] == "real" else s["etiqueta"]}
                           for s in resultado["series"]]
    resultado["nota"] = (f"Capacidad del próximo {unidad} en todos los centros: {tope} turnos (bloques de 15 minutos "
                         f"de lunes a viernes de 9 a 18, sin feriados). El máximo usa el {uso} % de esa capacidad. "
                         + (resultado["nota"] or ""))
    return resultado


def g_proy_lotes(ctx, clave):
    sel = ctx.cat(clave)
    hoy = ctx.ahora_carga
    llegadas = dw.HechoMuestra.objects.filter(c.Rango(hoy - timedelta(days=27), hoy).filtro("fecha_llegada")).count() / 28
    filas, acumulado = [], 0
    for orden, n in enumerate(dw.HechoLote.objects.filter(abierto=True).order_by("fecha_creacion_id", "pk")
                              .values_list("cantidad", flat=True), start=1):
        faltan = max(0, 10 - n)
        acumulado += faltan                               # P-24 provisorio: se llena primero el más antiguo
        filas.append({"categoria": f"Lote abierto {orden}{' (más antiguo)' if orden == 1 else ''}", "muestras": n,
                      "faltan": faltan, "dias": round(acumulado / llegadas, 1) if llegadas else None})
    if sel.es_total and filas:
        filas = [{"categoria": f"{len(filas)} lotes abiertos", "muestras": sum(f["muestras"] for f in filas),
                  "faltan": sum(f["faltan"] for f in filas), "dias": filas[-1]["dias"]}]
    return grafico(clave, "¿Cuándo se completarían los lotes abiertos?", "tabla", "categoria",
                   [("muestras", "Muestras"), ("faltan", "Faltan"), ("dias", "Días estimados")], filas, estimacion=True,
                   nota=f"Ritmo de llegadas de las últimas 4 semanas: {_numero(llegadas)} muestras por día. Se llena "
                        "primero el lote más antiguo; en el total, los días son los del último lote.")


# =================================================================== Registro
INDICADORES = {
    "estudios": indicadores_estudios, "ingresos": indicadores_ingresos, "clinica": indicadores_clinica,
    "extracciones": indicadores_extracciones, "logistica": indicadores_logistica,
    "bioinformatica": indicadores_bioinformatica, "medicos": indicadores_medicos, "sistema": indicadores_sistema,
    "proyecciones": indicadores_proyecciones,
}

GEO = Eje("geografia", "centro")
GEO_PROVINCIA = Eje("geografia", "centro", "provincia")
PAT_ESTUDIO = Eje("patologia", "patologias__patologia")
EDAD = Eje("edad", "edad")
MEDICO = Eje("medico", "medico")
TOTAL_GEO = Eje("geografia", "centro", "total")

GRAFICOS: dict[str, DefGrafico] = {
    "estudios.serie": DefGrafico("estudios", g_estudios_serie, tiempo=True,
                                 ejes=(Eje("patologia", "patologias__patologia", "total"), Eje("geografia", "centro"),
                                       Eje("edad", "edad"), Eje("medico", "medico"))),
    "estudios.por_estado": DefGrafico("estudios", g_estudios_por_estado,
                                      ejes=(Eje("circuito", "estado", "estado"), GEO_PROVINCIA, PAT_ESTUDIO, EDAD),
                                      distribucion=True),
    "estudios.por_etapa": DefGrafico("estudios", g_estudios_por_etapa, ejes=(Eje("circuito", "estado", "etapa"),),
                                     distribucion=True),
    "estudios.proxima_accion": DefGrafico("estudios", g_proxima_accion, ejes=(Eje("accion"),), distribucion=True),
    "estudios.pendiente_mas_antiguo": DefGrafico("estudios", g_pendiente_mas_antiguo, ejes=(Eje("accion"),)),
    "estudios.tramos": DefGrafico("estudios", g_tramos, ejes=(Eje("tramo"),)),
    "estudios.flujo": DefGrafico("estudios", g_flujo),
    "ingresos.serie": DefGrafico("ingresos", g_ingresos_serie, tiempo=True,
                                 ejes=(Eje("medio", "", "total"), Eje("cuotas"), Eje("medico", "medico"))),
    "ingresos.medios_pago": DefGrafico("ingresos", g_medios_pago, ejes=(Eje("medio"), Eje("cuotas")),
                                       distribucion=True),
    "ingresos.decisiones_os": DefGrafico("ingresos", g_decisiones_os, ejes=(Eje("decision"),)),
    "ingresos.conversion": DefGrafico("ingresos", g_conversion, ejes=(Eje("presupuesto"),)),
    "ingresos.cuotas": DefGrafico("ingresos", g_cuotas, ejes=(Eje("cuotas"), Eje("medio")), distribucion=True),
    "ingresos.tasa_por_os": DefGrafico("ingresos", g_tasa_por_os),
    "clinica.por_patologia": DefGrafico("clinica", g_por_patologia, ejes=(Eje("patologia", "patologia"),)),
    "clinica.evolucion": DefGrafico("clinica", g_evolucion_patologias, tiempo=True, niveles=("mes", "trimestre",
                                                                                             "semestre", "anio"),
                                    ejes=(Eje("patologia", "patologia"), Eje("presuntivo", "patologia"))),
    "clinica.positivos_por_patologia": DefGrafico("clinica", g_positivos_por_patologia,
                                                  ejes=(Eje("patologia", "patologia"), Eje("edad", "edad"))),
    "clinica.clasificacion_variantes": DefGrafico("clinica", g_clasificacion_variantes, ejes=(Eje("variante"),),
                                                  distribucion=True),
    "clinica.tipo_sospecha": DefGrafico("clinica", g_tipo_sospecha, ejes=(Eje("sospecha"), Eje("edad", "edad")),
                                        distribucion=True, personas=True),
    "clinica.sintomas": DefGrafico("clinica", g_sintomas, ejes=(Eje("sintoma"),)),
    "extracciones.muestras_por_centro": DefGrafico("extracciones", g_muestras_por_centro, tiempo=True, ejes=(GEO,)),
    "extracciones.turnos_proximos": DefGrafico("extracciones", g_turnos_proximos,
                                               ejes=(GEO, Eje("hora", "", "franja")), distribucion=True),
    "extracciones.menos_2ml_por_centro": DefGrafico("extracciones", g_menos_2ml_por_centro, ejes=(GEO,)),
    "extracciones.ocupacion_por_centro": DefGrafico("extracciones", g_ocupacion_por_centro, ejes=(GEO,)),
    "extracciones.ausentismo_por_centro": DefGrafico("extracciones", g_ausentismo_por_centro,
                                                     ejes=(GEO, Eje("hora", "", "franja"))),
    "extracciones.demanda_dia": DefGrafico("extracciones", g_demanda_dia, ejes=(TOTAL_GEO,), temporal=True),
    "extracciones.demanda_hora": DefGrafico("extracciones", g_demanda_hora, ejes=(Eje("hora"), GEO), temporal=True),
    "logistica.muestras_por_estado": DefGrafico("logistica", g_muestras_por_estado,
                                                ejes=(Eje("muestra"), GEO_PROVINCIA,
                                                      Eje("transportista", "transportista")),
                                                distribucion=True),
    "logistica.lotes_por_etapa": DefGrafico("logistica", g_lotes_por_etapa, ejes=(Eje("lote"),), distribucion=True),
    "logistica.completos": DefGrafico("logistica", g_completos, ejes=(Eje("completitud"),), distribucion=True),
    "logistica.lotes_en_el_tiempo": DefGrafico("logistica", g_lotes_en_el_tiempo, tiempo=True,
                                               ejes=(Eje("completitud", "", "tipo"),)),
    "logistica.avance_ordenes": DefGrafico("logistica", g_avance_ordenes, ejes=(Eje("transportista", "transportista"),)),
    "logistica.traslado": DefGrafico("logistica", g_traslado,
                                     ejes=(GEO_PROVINCIA, Eje("transportista", "transportista"))),
    "bioinformatica.antiguedad_backlog": DefGrafico("bioinformatica", g_antiguedad_backlog, ejes=(Eje("antiguedad"),),
                                                    distribucion=True),
    "bioinformatica.carga": DefGrafico("bioinformatica", g_carga_bio, ejes=(Eje("bioinformatico", "bioinformatico"),),
                                       distribucion=True),
    "bioinformatica.flujo_semanal": DefGrafico("bioinformatica", g_flujo_bio, tiempo=True),
    "medicos.pacientes_nuevos": DefGrafico("medicos", g_pacientes_nuevos, tiempo=True, personas=True,
                                           ejes=(Eje("edad", "edad", "total"), Eje("geografia", "centro"),
                                                 Eje("medico", "medico_alta"), Eje("sospecha"))),
    "medicos.ranking": DefGrafico("medicos", g_ranking, ejes=(MEDICO,)),
    "medicos.catalogo": DefGrafico("medicos", g_catalogo, ejes=(Eje("patologia", "patologia"),)),
    "medicos.cupones": DefGrafico("medicos", g_cupones, ejes=(Eje("cupon"), Eje("descuento"), MEDICO),
                                  distribucion=True),
    "sistema.usuarios_por_rol": DefGrafico("sistema", g_usuarios_por_rol, ejes=(Eje("rol", "rol"),)),
    "sistema.bandeja": DefGrafico("sistema", g_bandeja, ejes=(Eje("bandeja"),), distribucion=True),
    "sistema.avisos": DefGrafico("sistema", g_avisos, tiempo=True,
                                 ejes=(Eje("aviso", "", "proceso"), Eje("rol", "rol"), Eje("canal"))),
    "sistema.fallos_integracion": DefGrafico("sistema", g_fallos),
    "proyecciones.ingresos": DefGrafico("proyecciones", g_proy_ingresos, tiempo=True, niveles=("semana", "mes")),
    "proyecciones.informados": DefGrafico("proyecciones", g_proy_informados, tiempo=True, niveles=("semana", "mes")),
    "proyecciones.altas": DefGrafico("proyecciones", g_proy_altas, tiempo=True, niveles=("semana", "mes")),
    "proyecciones.turnos": DefGrafico("proyecciones", g_proy_turnos, tiempo=True, niveles=("semana", "mes")),
    "proyecciones.lotes": DefGrafico("proyecciones", g_proy_lotes, ejes=(Eje("lote_abierto"),)),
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
    sel = ctx.cat(clave) if definicion.ejes else None
    temporal = definicion.temporal and (sel is None or sel.jerarquia.clave != "hora" or sel.nivel.clave == "hora")
    if temporal or (resultado["eje"] == "periodo" and resultado["tipo"] in TIPOS_TEMPORALES):
        resultado["tipo"] = "linea"
        return None
    if definicion.distribucion and resultado["series"]:
        serie = resultado["series"][0]["clave"]
        categorias = [f for f in resultado["datos"] if f.get(serie) is None or f.get(serie)]
        if len(categorias) > MAXIMO_CIRCULAR:
            resultado["tipo"] = "treemap"
            return None
        sel = ctx.cat(clave) if definicion.ejes else None
        if sel is not None and sel.es_total:        # un solo total: una barra, no una dona de una porción
            resultado["tipo"] = "barras"
            return None
        circular = (ctx.propios.get(clave) or {}).get("circular")
        resultado["tipo"] = "torta" if circular == "torta" else "dona"
        return resultado["tipo"]
    return None


def armar_grafico(ctx: Contexto, clave: str) -> dict:
    """Un gráfico con los niveles que admite y los elegidos, para que la interfaz ofrezca subir, bajar y el clic."""
    definicion = GRAFICOS[clave]
    resultado = definicion.funcion(ctx, clave)
    circular = _forma_visual(ctx, clave, definicion, resultado)
    sel = ctx.cat(clave) if definicion.ejes else None
    if sel is not None and resultado["eje"] == "categoria":
        resultado["eje_etiqueta"] = sel.nivel.etiqueta
    tiempo_actual = ctx.tiempo(clave) if definicion.tiempo else None
    validos = ctx.validos_de(clave) if definicion.tiempo else []
    # Qué hace un clic: bajar dentro de una categoría (barra, porción o serie) o dentro de un período.
    puede_bajar = sel is not None and sel.indice < len(sel.jerarquia.niveles) - 1
    tiempo_baja = (definicion.tiempo and tiempo_actual in validos and validos.index(tiempo_actual) > 0
                   and resultado["eje"] == "periodo" and resultado["tipo"] != "proyeccion")
    if resultado["eje"] in ("periodo", "dia"):
        if puede_bajar and not sel.es_total:
            drill = "serie"
        elif tiempo_baja:
            drill = "periodo"
        else:
            drill = "serie" if puede_bajar else None
    else:
        drill = "categoria" if puede_bajar else None
    resultado["niveles"] = {
        "tiempo": definicion.tiempo,
        "tiempo_actual": tiempo_actual,
        "validos": validos,
        "tiempo_propio": bool(definicion.tiempo and ctx.tiempo_propio(clave)),
        "jerarquias": [{"valor": e.jerarquia, "etiqueta": e.def_jerarquia.etiqueta} for e in definicion.ejes],
        "categoria": sel.salida() if sel else None,
        "drill": drill,
        "circular": circular,
    }
    return resultado


def armar_pestana(ctx: Contexto, pestana: str) -> tuple[list, list]:
    """Indicadores y gráficos visibles de la pestaña. Lo que el Director/a ocultó no se calcula."""
    from .desglose import DESGLOSES
    graficos = [armar_grafico(ctx, k) for k, d in GRAFICOS.items() if d.pestana == pestana and k not in ctx.ocultos]
    indicadores = [i for i in INDICADORES[pestana](ctx) if i["clave"] not in ctx.ocultos]
    for i in indicadores:
        definicion = DESGLOSES.get(i["clave"])
        i["jerarquias"] = ([{"valor": e.jerarquia, "etiqueta": e.def_jerarquia.etiqueta} for e in definicion.ejes]
                           if definicion else [])
    return indicadores, graficos


def niveles_de_pestana(pestana: str, validos_rango: list[str]) -> list[str]:
    """Niveles de tiempo que ofrece una pestaña: la unión de los que admiten sus gráficos de tiempo, en orden."""
    from almacen.consultas import NIVELES_TIEMPO
    admitidos = set()
    for d in GRAFICOS.values():
        if d.pestana == pestana and d.tiempo:
            admitidos |= set(d.niveles or validos_rango)
    return [n for n in NIVELES_TIEMPO if n in admitidos]
