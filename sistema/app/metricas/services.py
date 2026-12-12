"""Servicios del tablero de la Dirección (D-41). Solo el rol Director/a del laboratorio. Las métricas se leen del
almacén de datos (`almacen/`), nunca de la base operativa. Las únicas escrituras son la configuración propia del
Director/a y la recarga del almacén, que no toca entidades del dominio (interpretación del equipo, ver D-41)."""
from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from almacen import consultas as c
from almacen.etl import cargar, ultima_carga
from config.errores import DatosInvalidos, ErrorDeDominio, ErrorDeIntegracion, RecursoNoEncontrado
from usuarios.roles import DIRECTOR
from usuarios.services import requiere_rol

from .catalogo import (
    INICIO_POR_DEFECTO, LIMITE_INICIO, METRICAS, PERIODO_MAXIMO_DIAS, PERIODO_POR_DEFECTO_DIAS,
    UMBRAL_ESTANCADO_DIAS, UMBRAL_INASISTENCIA_PCT, UMBRAL_LOTE_INCOMPLETO_DIAS, pestana_de,
)
from . import tarjetas
from .models import PreferenciaTablero, TarjetaPersonalizada
from .desglose import DESGLOSES, desglosar
from .jerarquias import JERARQUIAS, parsear_filtros, seleccion
from .pestanas import GRAFICOS, INDICADORES, Contexto, armar_grafico, armar_pestana, niveles_de_pestana

UMBRALES = ("umbral_estancado_dias", "umbral_lote_dias", "umbral_inasistencia_pct")


class AlmacenNoDisponible(ErrorDeIntegracion):
    """El almacén no se pudo cargar: el tablero no muestra datos parciales."""
    status_code = 503
    mensaje_publico = "Los datos del tablero no están disponibles en este momento. Probá de nuevo en unos minutos."


def _decimal(valor: float) -> str:
    return f"{valor:g}".replace(".", ",")


def _preferencia(actor) -> PreferenciaTablero | None:
    return PreferenciaTablero.objects.filter(id_usuario=actor).first()


def _umbrales(pref) -> dict:
    return {
        "umbral_estancado_dias": pref.umbral_estancado_dias if pref else UMBRAL_ESTANCADO_DIAS,
        "umbral_lote_dias": pref.umbral_lote_dias if pref else UMBRAL_LOTE_INCOMPLETO_DIAS,
        "umbral_inasistencia_pct": pref.umbral_inasistencia_pct if pref else int(UMBRAL_INASISTENCIA_PCT),
    }


def _carga_vigente():
    """La última carga exitosa; si el almacén nunca se cargó, lo carga ahora (primer uso)."""
    carga = ultima_carga()
    if carga is None:
        try:
            # Varias consultas del primer uso llegan juntas: la carga está serializada y las demás reutilizan la
            # primera en lugar de repetirla.
            carga = cargar(solo_si_vacio=True)
        except Exception as exc:
            carga = ultima_carga()
            if carga is None:
                raise AlmacenNoDisponible("No se pudo cargar el almacén.", servicio="almacen") from exc
    return carga


def _salida_carga(carga) -> dict:
    limite = timedelta(minutes=settings.ALMACEN_VIGENCIA_MINUTOS)
    return {"fecha_hora": carga.inicio, "desactualizada": timezone.now() - carga.inicio > limite}


def resolver_rango(pref, desde, hasta) -> c.Rango:
    """Sin fechas: los últimos `periodo_dias` de la preferencia (90 por defecto) hasta hoy."""
    hasta = hasta or timezone.localdate()
    if desde is None:
        desde = hasta - timedelta(days=(pref.periodo_dias if pref else PERIODO_POR_DEFECTO_DIAS) - 1)
    if desde > hasta:
        raise DatosInvalidos("La fecha «desde» no puede ser posterior a «hasta».")
    if (hasta - desde).days + 1 > PERIODO_MAXIMO_DIAS:
        raise DatosInvalidos(f"El período no puede superar {PERIODO_MAXIMO_DIAS} días.")
    return c.Rango(desde, hasta)


def _contexto(actor, desde, hasta, nivel, umbral_dias=None, pestana_nombre=None):
    """Contexto de cálculo. Con `pestana_nombre`, el nivel de la pestaña se valida contra los niveles que ofrece esa
    pestaña (la unión de los de sus gráficos de tiempo); devuelve también esa lista."""
    pref = _preferencia(actor)
    rango = resolver_rango(pref, desde, hasta)
    validos_rango = c.niveles_validos(rango)
    ofrecidos = niveles_de_pestana(pestana_nombre, validos_rango) if pestana_nombre else validos_rango
    if nivel is not None and nivel not in ofrecidos:
        raise DatosInvalidos("Ese nivel de agregación no está disponible para este período o esta pestaña.")
    carga = _carga_vigente()
    umbrales = _umbrales(pref)
    if umbral_dias:
        umbrales["umbral_estancado_dias"] = umbral_dias
    automatico = c.nivel_automatico(rango)
    por_defecto = (automatico if automatico in ofrecidos else "mes" if "mes" in ofrecidos
                   else (ofrecidos or validos_rango)[0])
    # Sin nivel explícito, el que el Director/a eligió para la pestaña (si sigue siendo válido para el período).
    guardado = ((pref.niveles_pestana or {}) if pref else {}).get(pestana_nombre) if pestana_nombre else None
    if nivel is None and guardado in ofrecidos:
        nivel = guardado
    ctx = Contexto(rango=rango, nivel=nivel or por_defecto, ahora_carga=timezone.localtime(carga.inicio).date(),
                   umbrales=umbrales, propios=dict((pref.niveles if pref else {}) or {}), validos=validos_rango,
                   # Una métrica oculta en su pestaña pero fijada en Inicio se sigue calculando: Inicio la muestra y
                   # la pestaña la filtra en la interfaz.
                   ocultos=[k for k in ((pref.ocultos if pref else []) or []) if k not in ((pref.claves if pref else []) or [])])
    return ctx, carga, ofrecidos


def pestana(*, actor, nombre: str, desde=None, hasta=None, nivel=None, umbral_dias: int | None = None) -> dict:
    requiere_rol(actor, DIRECTOR)
    ctx, carga, ofrecidos = _contexto(actor, desde, hasta, nivel, umbral_dias, pestana_nombre=nombre)
    indicadores, graficos = armar_pestana(ctx, nombre)
    # Toda pestaña tiene al menos un gráfico de tiempo: el nivel de la pestaña aplica siempre. Las métricas que son
    # foto de la última carga lo dicen en su propia nota.
    return {"pestana": nombre, "desde": ctx.rango.desde, "hasta": ctx.rango.hasta, "foto_actual": False,
            "nivel": ctx.nivel if ofrecidos else None, "niveles_validos": ofrecidos,
            "carga": _salida_carga(carga), "indicadores": indicadores, "graficos": graficos}


def _grafico_definido(clave: str):
    definicion = GRAFICOS.get(clave)
    if definicion is None:
        raise RecursoNoEncontrado("Ese gráfico no existe en el tablero.")
    return definicion


def grafico_navegado(*, actor, clave: str, desde=None, hasta=None, nivel=None, tiempo=None, jerarquia=None,
                     nivel_cat=None, filtros: list[str] | None = None) -> dict:
    """Un gráfico recalculado para navegar (roll-up y drill-down) **sin guardar nada**: la elección de nivel se
    guarda con `guardar_nivel_grafico`; el miembro fijado con un clic (`filtros`) y el período acotado son
    transitorios."""
    requiere_rol(actor, DIRECTOR)
    definicion = _grafico_definido(clave)
    ctx, _, _ = _contexto(actor, desde, hasta, nivel, pestana_nombre=definicion.pestana)
    seleccion(definicion.ejes, jerarquia, nivel_cat, parsear_filtros(filtros), estricto=True)   # 422 si no vale
    if tiempo and tiempo not in ctx.validos_de(clave):
        raise DatosInvalidos("Ese nivel de agregación no está disponible para este gráfico o este período.")
    ctx.pedido = {clave: {"tiempo": tiempo, "jerarquia": jerarquia, "nivel_cat": nivel_cat,
                          "filtros": parsear_filtros(filtros)}}
    return armar_grafico(ctx, clave)


def desglose_indicador(*, actor, clave: str, desde=None, hasta=None, jerarquia=None, nivel_cat=None,
                       filtros: list[str] | None = None) -> dict:
    """Roll-up y drill-down de un indicador (tarjeta): su valor repartido por el nivel elegido de una jerarquía."""
    requiere_rol(actor, DIRECTOR)
    if clave not in DESGLOSES:
        raise RecursoNoEncontrado("Ese indicador no se puede desglosar.")
    ctx, _, _ = _contexto(actor, desde, hasta, None, pestana_nombre=pestana_de(clave))
    return desglosar(ctx, clave, jerarquia, nivel_cat, parsear_filtros(filtros))


def guardar_nivel_grafico(*, actor, clave: str, tiempo, jerarquia=None, nivel_cat=None, circular=None, desde=None,
                          hasta=None, nivel=None) -> dict:
    """Guarda el nivel propio de un gráfico (tiempo y/o categoría) y devuelve solo ese gráfico recalculado."""
    requiere_rol(actor, DIRECTOR)
    definicion = GRAFICOS.get(clave)
    if definicion is None:
        raise RecursoNoEncontrado("Ese gráfico no existe en el tablero.")
    if tiempo and not definicion.tiempo:
        raise DatosInvalidos("Este gráfico no admite elegir el nivel de tiempo.")
    if jerarquia or nivel_cat:
        if not definicion.ejes:
            raise DatosInvalidos("Este gráfico no admite elegir cómo se agrupan las categorías.")
        seleccion(definicion.ejes, jerarquia, nivel_cat, None, estricto=True)
    # Primero se valida el período y el nivel: un 422 no debe dejar la preferencia guardada.
    ctx, _, _ = _contexto(actor, desde, hasta, nivel, pestana_nombre=definicion.pestana)
    if tiempo and tiempo not in ctx.validos_de(clave):
        raise DatosInvalidos("Ese nivel de agregación no está disponible para este gráfico o este período.")
    with transaction.atomic():
        pref, _ = PreferenciaTablero.objects.select_for_update().get_or_create(
            id_usuario=actor, defaults={"claves": list(INICIO_POR_DEFECTO)})
        niveles = dict(pref.niveles or {})
        # La forma (dona/torta) se conserva si no se envía: un gráfico que hoy es treemap no la borra.
        circular = circular or (pref.niveles or {}).get(clave, {}).get("circular")
        propio = {k: v for k, v in (("tiempo", tiempo), ("jerarquia", jerarquia), ("nivel_cat", nivel_cat),
                                    ("circular", circular)) if v}
        if propio:
            niveles[clave] = propio
        else:
            niveles.pop(clave, None)
        pref.niveles = niveles
        pref.save(update_fields=["niveles", "fecha_actualizacion"])
    ctx.propios = niveles
    return armar_grafico(ctx, clave)


def _pref_para_escribir(actor) -> PreferenciaTablero:
    pref, _ = PreferenciaTablero.objects.select_for_update().get_or_create(
        id_usuario=actor, defaults={"claves": list(INICIO_POR_DEFECTO)})
    return pref


def _salida_vista(pref) -> dict:
    return {"ocultos": list(pref.ocultos or []), "niveles_pestana": dict(pref.niveles_pestana or {})}


@transaction.atomic
def cambiar_visibilidad(*, actor, clave: str, visible: bool) -> dict:
    """Muestra u oculta una métrica en su pestaña (persiste entre sesiones). Ocultar no la quita de Inicio: si está
    fijada, se sigue calculando y la pestaña la filtra en la interfaz."""
    requiere_rol(actor, DIRECTOR)
    if clave not in METRICAS:
        raise RecursoNoEncontrado("Esa métrica no existe en el tablero.")
    pref = _pref_para_escribir(actor)
    ocultos = [k for k in (pref.ocultos or []) if k != clave]
    if not visible:
        ocultos.append(clave)
    pref.ocultos = ocultos
    pref.save(update_fields=["ocultos", "fecha_actualizacion"])
    return _salida_vista(pref)


@transaction.atomic
def guardar_nivel_pestana(*, actor, pestana: str, nivel) -> dict:
    """Nivel de tiempo elegido para una pestaña. Si más adelante no vale para el período, se usa el automático."""
    requiere_rol(actor, DIRECTOR)
    pref = _pref_para_escribir(actor)
    niveles = dict(pref.niveles_pestana or {})
    if nivel:
        niveles[pestana] = nivel
    else:
        niveles.pop(pestana, None)
    pref.niveles_pestana = niveles
    pref.save(update_fields=["niveles_pestana", "fecha_actualizacion"])
    return _salida_vista(pref)


# ------------------------------------------------------------------ tarjetas personalizadas
def opciones_tarjetas(*, actor) -> dict:
    requiere_rol(actor, DIRECTOR)
    _carga_vigente()
    return tarjetas.opciones()


def listar_tarjetas(*, actor, desde=None, hasta=None) -> list[dict]:
    requiere_rol(actor, DIRECTOR)
    ctx, _, _ = _contexto(actor, desde, hasta, None)
    return [tarjetas.calcular(t, ctx.rango, ctx.ahora_carga)
            for t in TarjetaPersonalizada.objects.filter(id_usuario=actor)]


def tarjeta_navegada(*, actor, id_tarjeta: int, desde=None, hasta=None, tiempo=None) -> dict:
    """Una tarjeta propia recalculada con otro nivel de tiempo (si es una línea). No guarda nada."""
    requiere_rol(actor, DIRECTOR)
    ctx, _, _ = _contexto(actor, desde, hasta, None)
    return tarjetas.calcular(_tarjeta_propia(actor, id_tarjeta), ctx.rango, ctx.ahora_carga, tiempo=tiempo)


def desglose_tarjeta(*, actor, id_tarjeta: int, desde=None, hasta=None, jerarquia=None, nivel_cat=None,
                     filtros: list[str] | None = None) -> dict:
    requiere_rol(actor, DIRECTOR)
    ctx, _, _ = _contexto(actor, desde, hasta, None)
    return tarjetas.desglosar(_tarjeta_propia(actor, id_tarjeta), ctx.rango, ctx.ahora_carga, jerarquia, nivel_cat,
                              parsear_filtros(filtros))


def _tarjeta_propia(actor, id_tarjeta) -> TarjetaPersonalizada:
    tarjeta = TarjetaPersonalizada.objects.filter(id_usuario=actor, pk=id_tarjeta).first()
    if tarjeta is None:
        raise RecursoNoEncontrado("Esa tarjeta no existe.")
    return tarjeta


def _validar_tarjeta(datos: dict) -> dict:
    datos = {**datos, "titulo": (datos.get("titulo") or "").strip()}
    errores = tarjetas.validar(datos)
    if not datos["titulo"]:
        errores.insert(0, "Escribí un título para la tarjeta.")
    if errores:
        raise DatosInvalidos(" ".join(errores))
    datos["filtro_dimension"] = datos.get("filtro_dimension") or ""
    datos["filtro_valor"] = datos.get("filtro_valor") or ""
    return datos


@transaction.atomic
def crear_tarjeta(*, actor, datos: dict, desde=None, hasta=None) -> dict:
    requiere_rol(actor, DIRECTOR)
    _carga_vigente()
    datos = _validar_tarjeta(datos)
    # Se bloquea una fila única del actor (su preferencia) para que dos altas simultáneas no pasen el límite, aun
    # sin tarjetas previas. El conteo va sin FOR UPDATE (PostgreSQL no lo admite con agregados).
    _pref_para_escribir(actor)
    cantidad = TarjetaPersonalizada.objects.filter(id_usuario=actor).count()
    if cantidad >= tarjetas.LIMITE_TARJETAS:
        raise ErrorDeDominio(f"Podés tener hasta {tarjetas.LIMITE_TARJETAS} tarjetas propias.")
    tarjeta = TarjetaPersonalizada.objects.create(id_usuario=actor, orden=cantidad, **datos)
    ctx, _, _ = _contexto(actor, desde, hasta, None)
    return tarjetas.calcular(tarjeta, ctx.rango, ctx.ahora_carga)


@transaction.atomic
def editar_tarjeta(*, actor, id_tarjeta: int, datos: dict, desde=None, hasta=None) -> dict:
    requiere_rol(actor, DIRECTOR)
    _carga_vigente()
    tarjeta = _tarjeta_propia(actor, id_tarjeta)
    for campo, valor in _validar_tarjeta(datos).items():
        setattr(tarjeta, campo, valor)
    tarjeta.save()
    ctx, _, _ = _contexto(actor, desde, hasta, None)
    return tarjetas.calcular(tarjeta, ctx.rango, ctx.ahora_carga)


def eliminar_tarjeta(*, actor, id_tarjeta: int) -> None:
    requiere_rol(actor, DIRECTOR)
    _tarjeta_propia(actor, id_tarjeta).delete()


@transaction.atomic
def ordenar_tarjetas(*, actor, ids: list[int]) -> None:
    requiere_rol(actor, DIRECTOR)
    propias = {t.pk: t for t in TarjetaPersonalizada.objects.select_for_update().filter(id_usuario=actor)}
    if sorted(ids) != sorted(propias):
        raise ErrorDeDominio("El orden tiene que incluir todas tus tarjetas, una vez cada una.")
    for posicion, pk in enumerate(ids):
        propias[pk].orden = posicion
        propias[pk].save(update_fields=["orden", "fecha_actualizacion"])


def resumen(*, actor, desde=None, hasta=None) -> dict:
    """Resumen del período en pocas frases y alertas por umbral (bloques fijos de Inicio). Las frases se arman con
    reglas sobre los indicadores del almacén, sin IA externa; respetan la supresión."""
    requiere_rol(actor, DIRECTOR)
    ctx, carga, _ = _contexto(actor, desde, hasta, None)
    umbrales = ctx.umbrales
    por_clave = {i["clave"]: i for p in ("estudios", "ingresos", "logistica", "sistema") for i in INDICADORES[p](ctx)}
    tramos = armar_grafico(ctx, "estudios.tramos")["datos"]
    ausentismo = armar_grafico(ctx, "extracciones.ausentismo_por_centro")["datos"]

    informados = por_clave["estudios.informados"]
    frase = f"En el período se informaron {int(informados['valor'] or 0)} estudios"
    if informados["variacion"] is not None:
        frase += f" ({informados['variacion']:+.0f} % respecto del período anterior)"
    frases = [frase + f" y se solicitaron {int(por_clave['estudios.altas']['valor'] or 0)}."]
    recaudado = por_clave["ingresos.recaudado"]
    monto = f"{recaudado['valor'] or 0:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    frases.append(f"Se recaudaron USD {monto}" + (f" ({recaudado['variacion']:+.0f} %)."
                                                    if recaudado["variacion"] is not None else "."))
    con_mediana = [t for t in tramos if t["mediana"] is not None]
    if con_mediana:
        lento = max(con_mediana, key=lambda t: t["mediana"])
        frases.append(f"El tramo más lento fue «{lento['categoria']}»: mediana de {_decimal(lento['mediana'])} días.")

    alertas = []
    estancados = int(por_clave["estudios.estancados"]["valor"] or 0)
    if estancados:
        alertas.append({"nivel": "warn", "pestana": "estudios", "titulo": f"{estancados} estudios estancados",
                        "detalle": f"Llevan más de {umbrales['umbral_estancado_dias']} días en la misma situación."})
    lote = por_clave["logistica.lote_mas_antiguo"]["valor"]
    if lote is not None and lote > umbrales["umbral_lote_dias"]:
        alertas.append({"nivel": "warn", "pestana": "logistica", "titulo": "Lote incompleto demorado",
                        "detalle": f"El lote abierto más viejo lleva {_decimal(lote)} días esperando muestras."})
    for fila in ausentismo:
        if fila["inasistencia"] > umbrales["umbral_inasistencia_pct"]:
            alertas.append({"nivel": "warn", "pestana": "extracciones",
                            "titulo": f"Inasistencia alta en {fila['categoria']}",
                            "detalle": f"{_decimal(fila['inasistencia'])} % de los turnos del período."})
    conciliar = int(por_clave["sistema.conciliacion_fedex"]["valor"] or 0) + int(
        por_clave["sistema.conciliacion_ministerio"]["valor"] or 0)
    if conciliar:
        alertas.append({"nivel": "danger", "pestana": "sistema", "titulo": f"{conciliar} envíos por conciliar",
                        "detalle": "Solicitudes a FedEx o al Ministerio con resultado incierto."})
    return {"desde": ctx.rango.desde, "hasta": ctx.rango.hasta, "carga": _salida_carga(carga), "frases": frases,
            "alertas": alertas}


def actualizar_almacen(*, actor) -> dict:
    """Recarga el almacén a pedido del Director/a. Solo reemplaza tablas dw_*: no actúa sobre el dominio."""
    requiere_rol(actor, DIRECTOR)
    try:
        carga = cargar()
    except Exception as exc:
        raise AlmacenNoDisponible("La recarga del almacén falló.", servicio="almacen") from exc
    return _salida_carga(carga)


def _salida_inicio(claves, periodo_dias, umbrales, pref=None) -> dict:
    return {"claves": claves, "periodo_dias": periodo_dias, "limite": LIMITE_INICIO, **umbrales,
            "ocultos": list((pref.ocultos if pref else []) or []),
            "niveles_pestana": dict((pref.niveles_pestana if pref else {}) or {}),
            "por_defecto": list(INICIO_POR_DEFECTO),
            "disponibles": [{"clave": k, "titulo": t, "pestana": pestana_de(k)} for k, t in METRICAS.items()]}


def inicio(*, actor) -> dict:
    requiere_rol(actor, DIRECTOR)
    pref = _preferencia(actor)
    if pref is None:
        return _salida_inicio(list(INICIO_POR_DEFECTO), PERIODO_POR_DEFECTO_DIAS, _umbrales(None))
    # Una clave que dejó de existir en el catálogo se descarta al leer (no rompe Inicio).
    return _salida_inicio([k for k in pref.claves if k in METRICAS], pref.periodo_dias, _umbrales(pref), pref)


@transaction.atomic
def guardar_inicio(*, actor, claves: list[str], periodo_dias: int | None, umbrales: dict) -> dict:
    """Guarda las métricas fijadas; el período y los umbrales que no se envían conservan su valor guardado."""
    requiere_rol(actor, DIRECTOR)
    if len(claves) > LIMITE_INICIO:
        raise DatosInvalidos(f"Inicio admite hasta {LIMITE_INICIO} métricas.")
    pref, _ = PreferenciaTablero.objects.select_for_update().get_or_create(id_usuario=actor)
    pref.claves = claves
    if periodo_dias is not None:
        pref.periodo_dias = periodo_dias
    for campo in UMBRALES:
        if umbrales.get(campo) is not None:
            setattr(pref, campo, umbrales[campo])
    pref.save()
    return _salida_inicio(claves, pref.periodo_dias, _umbrales(pref), pref)
