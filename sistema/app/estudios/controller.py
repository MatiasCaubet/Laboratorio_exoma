from typing import Optional

from ninja import Query, Router
from ninja.pagination import paginate, PageNumberPagination
from ninja.security import django_auth
from . import schemas, services, queries

router = Router(tags=["estudios"], auth=django_auth)
TAMANIO_PAGINA = 25  # CT: tamaño de página

# Fase 03: proxy de SNOMED montado en /api/sintomas/ (la clave nunca llega al frontend).
sintomas_router = Router(tags=["sintomas"], auth=django_auth)


@router.get("/administrativo", response=schemas.EstudioPageOut)
def listar_estudios_administrativo(request,
                    estado: Optional[str] = Query(None, description="Filtrar por estado (ej. Creado, Por_pagar)"),
                    con_presupuesto: Optional[bool] = Query(None, description="Filtrar por existencia de presupuesto vinculado"),
                    pagina: int = Query(1, ge=1),
                    por_pagina: int = Query(TAMANIO_PAGINA, ge=1, le=TAMANIO_PAGINA)):
    """
    Lista estudios con filtro opcional por estado y por existencia de presupuesto.
    Solo ADMINISTRATIVO.
    """
    return services.listar_estudios(actor=request.auth, estado=estado,
                                    con_presupuesto=con_presupuesto,
                                    pagina=pagina, por_pagina=por_pagina)


@sintomas_router.get("/", response={200: schemas.BusquedaSintomasOut})
def buscar_sintomas(request, q: str = Query(..., min_length=3, max_length=200),
                    limite: int = Query(10, ge=1, le=50)):
    # ESC-03 ep. 3; S13 I1; D-09
    return services.buscar_sintomas(actor=request.auth, consulta=q, limite=limite)


# ---------------------------------------------------------------- Fase 07: endpoints de Estudio
def _estudio_a_out(estudio) -> schemas.EstudioOut:
    patologias = [
        inv.id_patologia.nombre for inv in estudio.investiga_set.all()
    ]
    requeridos = services._ids_genes_requeridos_por_patologias(estudio)
    genes_adicionales = [
        inc.id_gen_id for inc in estudio.incluye_set.filter(agregado_por_medico=True)
        if inc.id_gen_id not in requeridos
    ]
    return schemas.EstudioOut(
        id_estudio=estudio.id_estudio,
        estado=estudio.estado,
        solicita_hallazgos_secundarios=estudio.solicita_hallazgos_secundarios,
        modalidad_economica=estudio.modalidad_economica,
        fecha_creacion=estudio.fecha_creacion.isoformat(),
        fecha_actualizacion=estudio.fecha_actualizacion.isoformat(),
        id_paciente=estudio.id_paciente_id,
        id_usuario=estudio.id_usuario_id,
        patologias=patologias,
        genes_adicionales=genes_adicionales,
        cantidad_genes=estudio.incluye_set.count(),
    )


def _estudio_list_out(estudio) -> schemas.EstudioListOut:
    persona = estudio.id_paciente.id_usuario.id_persona
    patologias = ", ".join([
        inv.id_patologia.nombre for inv in estudio.investiga_set.all()
    ])
    genes_obligatorios = len(services._ids_genes_requeridos_por_patologias(estudio))
    hallazgos = "Sí" if estudio.solicita_hallazgos_secundarios else "No"
    return schemas.EstudioListOut(
        id=estudio.id_estudio,
        paciente=f"{persona.nombre} {persona.apellido}",
        patologias=patologias,
        genes=genes_obligatorios,
        hallazgos=hallazgos,
        estado=estudio.estado,
    )


@router.post("/", response={201: schemas.EstudioOut})
def dar_alta_estudio(request, payload: schemas.AltaEstudioIn):
    """V02 / ESC-06: alta de Estudio de exoma clínico por el Médico tratante."""
    estudio = services.dar_alta_estudio(
        actor=request.auth,
        id_paciente=payload.id_paciente,
        patologias=payload.patologias,
        genes_adicionales=payload.genes_adicionales,
        solicita_hallazgos_secundarios=payload.solicita_hallazgos_secundarios,
    )
    return 201, _estudio_a_out(estudio)


@router.get("/", response=list[schemas.EstudioListOut])
@paginate(PageNumberPagination, page_size=TAMANIO_PAGINA)  # CT: tamaño de página
def listar_estudios(request, estado: str | None = Query(None),
                    patologia: str | None = Query(None)):
    """Listado de estudios con filtros opcionales. D-15: Estudios de mis pacientes."""
    consulta = queries.estudios_visibles_para_medico(actor=request.auth)
    if estado:
        consulta = consulta.filter(estado=estado)
    if patologia:
        consulta = consulta.filter(investiga__id_patologia__nombre__icontains=patologia)
    return [_estudio_list_out(e) for e in consulta.distinct()]


@router.get("/genes/", response=schemas.BusquedaGenesOut)
def buscar_genes(request, q: str = Query(..., min_length=1, max_length=30),
                 limite: int = Query(20, ge=1, le=50)):
    """D-30: buscar Genes adicionales por símbolo en Apigen."""
    return services.buscar_genes_adicionales(actor=request.auth, consulta=q, limite=limite)


@router.get("/patologias/{id_patologia}/genes", response=schemas.GenesPatologiaOut)
def genes_de_patologia(request, id_patologia: int):
    """D-30: Genes obligatorios de una Patología según Apigen."""
    resultado = services.genes_de_patologia(actor=request.auth, id_patologia=id_patologia)
    return {"genes": resultado.genes[id_patologia], "simulado": resultado.simulado}


@router.get("/{id_estudio}", response=schemas.EstudioOut)
def detalle_estudio(request, id_estudio: int):
    """Detalle de un estudio. 404 si no existe o es ajeno al médico."""
    estudio = queries.estudio_visible_o_404(actor=request.auth, id_estudio=id_estudio)
    return _estudio_a_out(estudio)


# ---------------------------------------------------------------- Fase 07: servicios opcionales de gestión de estudio
@router.post("/{id_estudio}/patologias", response=schemas.EstudioOut)
def asociar_patologias(request, id_estudio: int, payload: schemas.AsociarPatologiasIn):
    """Asociar patologías a un estudio existente en estado Creado."""
    estudio = services.asociar_patologias(
        actor=request.auth,
        id_estudio=id_estudio,
        patologias=payload.patologias,
    )
    return _estudio_a_out(estudio)


@router.post("/{id_estudio}/genes-adicionales", response=schemas.EstudioOut)
def agregar_genes_adicionales(request, id_estudio: int, payload: schemas.AgregarGenesAdicionalesIn):
    """Agregar genes adicionales opcionales a un estudio en estado Creado."""
    estudio = services.agregar_genes_adicionales(
        actor=request.auth,
        id_estudio=id_estudio,
        genes=payload.genes,
    )
    return _estudio_a_out(estudio)


@router.patch("/{id_estudio}/hallazgos-secundarios", response=schemas.EstudioOut)
def set_hallazgos_secundarios(request, id_estudio: int, payload: schemas.SetHallazgosSecundariosIn):
    """Activar o desactivar la solicitud global de hallazgos secundarios."""
    estudio = services.set_hallazgos_secundarios(
        actor=request.auth,
        id_estudio=id_estudio,
        solicita=payload.solicita_hallazgos_secundarios,
    )
    return _estudio_a_out(estudio)


# ---------------------------------------------------------------- Fase 07: catálogo del Gerente médico
@router.get("/patologias/{id_patologia}/sintomas", response=list[schemas.SintomaPatologiaOut])
def listar_sintomas_patologia(request, id_patologia: int):
    """Listar síntomas (cardinal + secundarios) de una Patología. ESC-08/09, S08 I1-I4."""
    desde_servicio = services.configurar_sintomas_patologia_leer(
        actor=request.auth,
        id_patologia=id_patologia,
    )
    return [
        schemas.SintomaPatologiaOut(
            sctid=s.id_sintoma_id,
            termino_preferido=s.id_sintoma.termino_preferido,
            tipo=s.tipo,
        )
        for s in desde_servicio
    ]


@router.post("/patologias/{id_patologia}/sintomas", response=list[schemas.SintomaPatologiaOut])
def configurar_sintomas_patologia_endpoint(request, id_patologia: int,
                                           payload: schemas.ConfigurarSintomasPatologiaIn):
    """Configurar síntoma cardinal y secundarios de una Patología. Gerente médico. ESC-08/09."""
    desde_servicio = services.configurar_sintomas_patologia(
        actor=request.auth,
        id_patologia=id_patologia,
        cardinal=payload.cardinal,
        secundarios=payload.secundarios,
        nuevos=payload.nuevos,
    )
    return [
        schemas.SintomaPatologiaOut(
            sctid=s.id_sintoma_id,
            termino_preferido=s.id_sintoma.termino_preferido,
            tipo=s.tipo,
        )
        for s in desde_servicio
    ]


# ---------------------------------------------------------------- Fase 07: consulta CDSS (P-19, decisión (b))
@router.post("/cdss/sintomas", response=schemas.CDSSConsultaOut)
def consultar_cdss(request, payload: schemas.CDSSConsultaIn):
    """Consulta complementaria al CDSS; D-30 no lo usa como origen del alta del Estudio.

    Cero, una o varias coincidencias se devuelven tal cual, sin elegir (P-19).
    """
    resultado = services.obtener_patologias_desde_cdss(
        actor=request.auth,
        sctids=payload.sctids,
    )
    return schemas.CDSSConsultaOut(
        compatible=resultado["compatible"],
        estrategia=resultado["estrategia"],
        patologias=resultado["patologias"],
        mensaje=resultado["mensaje"],
    )


@router.get("/patologias/", response=list[schemas.PatologiaOut])
def listar_patologias(request):
    """Listar todas las Patologías del catálogo. Gerente médico. ESC-08/09."""
    patologias = services.listar_patologias(actor=request.auth)
    return [
        schemas.PatologiaOut(
            id_patologia=p.id_patologia,
            nombre=p.nombre,
        )
        for p in patologias
    ]
