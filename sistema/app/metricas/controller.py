"""Endpoints del tablero de la Dirección (D-41). Todos exigen sesión; el servicio exige el rol Director/a. Las
métricas salen del almacén de datos (esquema estrella), no de la base operativa."""
from datetime import date

from ninja import Query, Router
from ninja.security import django_auth

from . import schemas, services

router = Router(tags=["metricas"], auth=django_auth)


@router.get("/resumen", response=schemas.ResumenOut)
def resumen(request, desde: date | None = Query(None), hasta: date | None = Query(None)):
    return services.resumen(actor=request.auth, desde=desde, hasta=hasta)


@router.get("/inicio", response=schemas.InicioOut)
def inicio(request):
    return services.inicio(actor=request.auth)


@router.put("/inicio", response=schemas.InicioOut)
def guardar_inicio(request, payload: schemas.InicioIn):
    return services.guardar_inicio(
        actor=request.auth, claves=payload.claves, periodo_dias=payload.periodo_dias,
        umbrales={"umbral_estancado_dias": payload.umbral_estancado_dias, "umbral_lote_dias": payload.umbral_lote_dias,
                  "umbral_inasistencia_pct": payload.umbral_inasistencia_pct})


@router.get("/pestanas/{pestana}", response=schemas.PestanaOut)
def pestana(request, pestana: schemas.Pestana, desde: date | None = Query(None), hasta: date | None = Query(None),
            nivel: schemas.NivelTiempo | None = Query(None), umbral_dias: int | None = Query(None, ge=1, le=365)):
    return services.pestana(actor=request.auth, nombre=pestana, desde=desde, hasta=hasta, nivel=nivel,
                            umbral_dias=umbral_dias)


@router.get("/graficos/{clave}", response=schemas.GraficoOut)
def grafico(request, clave: str, desde: date | None = Query(None), hasta: date | None = Query(None),
            nivel: schemas.NivelTiempo | None = Query(None), tiempo: schemas.NivelTiempo | None = Query(None),
            jerarquia: str | None = Query(None, max_length=30), nivel_cat: str | None = Query(None, max_length=30),
            filtro: list[str] = Query([])):
    """Navega un gráfico (subir o bajar de nivel, clic en un miembro, período acotado) sin guardar nada."""
    return services.grafico_navegado(actor=request.auth, clave=clave, desde=desde, hasta=hasta, nivel=nivel,
                                     tiempo=tiempo, jerarquia=jerarquia, nivel_cat=nivel_cat, filtros=filtro)


@router.get("/indicadores/{clave}/desglose", response=schemas.DesgloseOut)
def desglose(request, clave: str, desde: date | None = Query(None), hasta: date | None = Query(None),
             jerarquia: str | None = Query(None, max_length=30), nivel_cat: str | None = Query(None, max_length=30),
             filtro: list[str] = Query([])):
    """Roll-up y drill-down de un indicador: su valor repartido por el nivel elegido de una jerarquía."""
    return services.desglose_indicador(actor=request.auth, clave=clave, desde=desde, hasta=hasta,
                                       jerarquia=jerarquia, nivel_cat=nivel_cat, filtros=filtro)


@router.put("/graficos/{clave}/nivel", response=schemas.GraficoOut)
def nivel_grafico(request, clave: str, payload: schemas.NivelGraficoIn, desde: date | None = Query(None),
                  hasta: date | None = Query(None), nivel: schemas.NivelTiempo | None = Query(None)):
    # Guarda el nivel propio del gráfico y devuelve solo ese gráfico recalculado (no toda la pestaña).
    return services.guardar_nivel_grafico(actor=request.auth, clave=clave, tiempo=payload.tiempo,
                                          jerarquia=payload.jerarquia, nivel_cat=payload.nivel_cat,
                                          circular=payload.circular, desde=desde, hasta=hasta, nivel=nivel)


@router.put("/preferencias/visibilidad", response=schemas.PreferenciasVistaOut)
def visibilidad(request, payload: schemas.VisibilidadIn):
    return services.cambiar_visibilidad(actor=request.auth, clave=payload.clave, visible=payload.visible)


@router.put("/preferencias/nivel-pestana", response=schemas.PreferenciasVistaOut)
def nivel_pestana(request, payload: schemas.NivelPestanaIn):
    return services.guardar_nivel_pestana(actor=request.auth, pestana=payload.pestana, nivel=payload.nivel)


@router.get("/tarjetas/opciones", response=schemas.OpcionesTarjetaOut)
def opciones_tarjetas(request):
    return services.opciones_tarjetas(actor=request.auth)


@router.get("/tarjetas", response=list[schemas.TarjetaOut])
def listar_tarjetas(request, desde: date | None = Query(None), hasta: date | None = Query(None)):
    return services.listar_tarjetas(actor=request.auth, desde=desde, hasta=hasta)


@router.post("/tarjetas", response={201: schemas.TarjetaOut})
def crear_tarjeta(request, payload: schemas.TarjetaIn, desde: date | None = Query(None),
                  hasta: date | None = Query(None)):
    return 201, services.crear_tarjeta(actor=request.auth, datos=payload.dict(), desde=desde, hasta=hasta)


@router.put("/tarjetas/orden", response={204: None})
def ordenar_tarjetas(request, payload: schemas.OrdenTarjetasIn):
    services.ordenar_tarjetas(actor=request.auth, ids=payload.ids)
    return 204, None


@router.put("/tarjetas/{id_tarjeta}", response=schemas.TarjetaOut)
def editar_tarjeta(request, id_tarjeta: int, payload: schemas.TarjetaIn, desde: date | None = Query(None),
                   hasta: date | None = Query(None)):
    return services.editar_tarjeta(actor=request.auth, id_tarjeta=id_tarjeta, datos=payload.dict(), desde=desde,
                                   hasta=hasta)


# Las rutas con {id_tarjeta} van después de /tarjetas/orden y /tarjetas/opciones para no taparlas.
@router.get("/tarjetas/{id_tarjeta}", response=schemas.TarjetaOut)
def tarjeta(request, id_tarjeta: int, desde: date | None = Query(None), hasta: date | None = Query(None),
            tiempo: schemas.NivelTiempo | None = Query(None)):
    """Una tarjeta propia con otro nivel de tiempo (roll-up o drill-down de una línea)."""
    return services.tarjeta_navegada(actor=request.auth, id_tarjeta=id_tarjeta, desde=desde, hasta=hasta,
                                     tiempo=tiempo)


@router.get("/tarjetas/{id_tarjeta}/desglose", response=schemas.DesgloseOut)
def desglose_tarjeta(request, id_tarjeta: int, desde: date | None = Query(None), hasta: date | None = Query(None),
                     jerarquia: str | None = Query(None, max_length=30),
                     nivel_cat: str | None = Query(None, max_length=30), filtro: list[str] = Query([])):
    """Roll-up y drill-down del valor de una tarjeta propia."""
    return services.desglose_tarjeta(actor=request.auth, id_tarjeta=id_tarjeta, desde=desde, hasta=hasta,
                                     jerarquia=jerarquia, nivel_cat=nivel_cat, filtros=filtro)


@router.delete("/tarjetas/{id_tarjeta}", response={204: None})
def eliminar_tarjeta(request, id_tarjeta: int):
    services.eliminar_tarjeta(actor=request.auth, id_tarjeta=id_tarjeta)
    return 204, None


@router.post("/almacen/actualizar", response=schemas.CargaOut)
def actualizar_almacen(request):
    return services.actualizar_almacen(actor=request.auth)
