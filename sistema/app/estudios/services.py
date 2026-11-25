"""Primitivas internas de integridad; no son endpoints ni flujos completos."""
from django.db import transaction
from config.errores import ErrorDeDominio, TransicionInvalida, RecursoNoEncontrado
from usuarios.roles import BIOINFORMATICO, MEDICO_TRATANTE, GERENTE_MEDICO
from usuarios.services import requiere_rol
from .estados import EstadoEstudio, TipoSintoma
from .models import (
    Estudio, CambioDeEstado, Patologia, SeCaracteriza, SeAsocia,
    Gen, Incluye, Investiga, Variante, SeRegistran,
)
from pacientes.models import Paciente


def obtener_estudio(estudio_id: int):
    return Estudio.objects.filter(pk=estudio_id).first()


def listar_estudios(actor, estado: str = None, pagina: int = 1, por_pagina: int = 20):
    """
    Lista estudios con filtro opcional por estado.
    Solo ADMINISTRATIVO puede listar todos los estudios.
    """
    from usuarios.services import requiere_rol
    from usuarios.roles import ADMINISTRATIVO
    requiere_rol(actor, ADMINISTRATIVO)

    queryset = Estudio.objects.select_related(
        'id_paciente__id_usuario__id_persona'
    ).order_by('-fecha_creacion')

    if estado:
        queryset = queryset.filter(estado=estado)

    total = queryset.count()
    inicio = (pagina - 1) * por_pagina
    fin = inicio + por_pagina
    estudios = list(queryset[inicio:fin])

    items = []
    for e in estudios:
        persona = e.id_paciente.id_usuario.id_persona
        # Obtener patologías asociadas a través de Investiga (Estudio <-> Patologia)
        from .models import Investiga, Patologia, Incluye
        patologias_ids = Investiga.objects.filter(id_estudio=e).values_list('id_patologia_id', flat=True)
        patologias_qs = Patologia.objects.filter(id_patologia__in=patologias_ids)
        patologias = ", ".join([p.nombre for p in patologias_qs])

        # Genes obligatorios son aquellos Incluye con agregado_por_medico=False
        # (creados por sincronización con SeAsocia)
        genes_obligatorios = Incluye.objects.filter(id_estudio=e, agregado_por_medico=False).count()
        hallazgos = "Sí" if e.solicita_hallazgos_secundarios else "No"

        items.append({
            "id": e.id_estudio,
            "paciente": f"{persona.nombre} {persona.apellido}",
            "patologias": patologias,
            "genes": genes_obligatorios,
            "hallazgos": hallazgos,
            "estado": e.estado,
        })

    return {
        "items": items,
        "count": total,
        "page": pagina,
        "page_size": por_pagina,
    }


def _obtener(queryset, **filtros):
    try:
        return queryset.get(**filtros)
    except queryset.model.DoesNotExist as exc:
        raise RecursoNoEncontrado("Recurso inexistente.") from exc


# O01, E01-E03, V09, V15-V16. No inferir P-13/P-14/P-03.
# Transiciones de fase 07 (estudios).
# Las transiciones PROCESANDO→DATOS_RECIBIDOS→EN_ANALISIS pertenecen a fase 11 (resultados)
# pero se definen aquí porque _transicionar_estudio es infraestructura compartida.
_TRANSICIONES = {
    EstadoEstudio.CREADO: {EstadoEstudio.POR_PAGAR, EstadoEstudio.PENDIENTE_AUTORIZACION},
    # D-28: la reserva del turno con habilitación vigente pasa directo a Turno sacado (sin estado P-13).
    EstadoEstudio.POR_PAGAR: {EstadoEstudio.TURNO_SACADO},
    EstadoEstudio.PENDIENTE_AUTORIZACION: {EstadoEstudio.TURNO_SACADO},
    EstadoEstudio.TURNO_SACADO: {EstadoEstudio.LISTO_PARA_RETIRAR,
                                 EstadoEstudio.POR_PAGAR},            # D-16: más de 5 inasistencias
    EstadoEstudio.LISTO_PARA_RETIRAR: {EstadoEstudio.EN_VIAJE,       # D-24: retiro informado por FedEx
                                       EstadoEstudio.TURNO_SACADO},  # ESC-43: remuestreo sin nuevo cobro
    # Fase 11 (resultados) - definidas aquí por infraestructura compartida _transicionar_estudio
    EstadoEstudio.PROCESANDO: {EstadoEstudio.DATOS_RECIBIDOS},
    EstadoEstudio.DATOS_RECIBIDOS: {EstadoEstudio.EN_ANALISIS},
    EstadoEstudio.EN_ANALISIS: {EstadoEstudio.INFORMADO},
}


def _estudio_del_medico_para_editar(*, actor, id_estudio):
    """D-15 («Estudios de mis pacientes»): el Médico tratante solo modifica los Estudios que solicitó.
    Un Estudio ajeno se informa como inexistente (404), igual que en queries.estudio_visible_o_404.
    """
    return _obtener(Estudio.objects.select_for_update(), pk=id_estudio, id_usuario=actor)


@transaction.atomic
def _transicionar_estudio(*, id_estudio, estado_esperado, destino):
    """Infraestructura interna: el servicio de operación valida actor y evento.
    No exponer ni llamar directamente desde controllers. P-xx no soportados.
    """
    estudio = _obtener(Estudio.objects.select_for_update(), pk=id_estudio)
    if (estudio.estado != estado_esperado
            or destino not in _TRANSICIONES.get(estudio.estado, set())):
        raise TransicionInvalida("Transición no respaldada o estado modificado.")
    estudio.estado = destino
    estudio.save(update_fields=['estado', 'fecha_actualizacion'])
    CambioDeEstado.objects.create(id_estudio=estudio, estado=destino)
    return estudio


@transaction.atomic
def tomar_estudio(*, actor, id_estudio):
    """E15/E16: toma exclusiva por un Bioinformático."""
    requiere_rol(actor, BIOINFORMATICO)
    estudio = _obtener(Estudio.objects.select_for_update(), pk=id_estudio)
    if estudio.id_bioinformatico_id is not None:
        raise TransicionInvalida("El estudio ya está asignado.")
    estudio = _transicionar_estudio(
        id_estudio=id_estudio, estado_esperado=EstadoEstudio.DATOS_RECIBIDOS,
        destino=EstadoEstudio.EN_ANALISIS,
    )
    estudio.id_bioinformatico = actor
    estudio.save(update_fields=['id_bioinformatico', 'fecha_actualizacion'])
    return estudio


def _registrar_sintomas_snomed(nuevos, faltantes, cliente=None):
    """P-33 (usuario, 2026-11-22 y 2026-11-25): el catálogo usa Síntomas estandarizados de SNOMED.

    Cada sctid que falta en el catálogo local se vuelve a buscar en SNOMED por su término y solo se registra si
    SNOMED devuelve ese mismo sctid; se guardan el término preferido y la publicación que informa SNOMED, no los
    del cliente (CT). Si SNOMED no responde, la configuración entera falla (sin guardar a medias).
    """
    from integraciones import obtener_cliente
    from integraciones.snomed.protocolo import LIMITE_MAXIMO
    from .models import Sintoma
    por_sctid = {n.sctid: n for n in nuevos}
    snomed = cliente or obtener_cliente("snomed")
    for sctid in faltantes:
        elegido = por_sctid.get(sctid)
        if elegido is None:
            raise ErrorDeDominio(f"El síntoma {sctid} no está en el catálogo: elegilo desde el buscador de SNOMED.")
        resultado = snomed.buscar_sintomas(elegido.termino_preferido, LIMITE_MAXIMO)
        candidato = next((c for c in resultado.resultados if str(c.sctid) == sctid), None)
        if candidato is None:
            raise ErrorDeDominio(f"SNOMED no confirmó el síntoma {sctid} ({elegido.termino_preferido}).")
        Sintoma.objects.update_or_create(sctid=sctid, defaults={
            "termino_preferido": candidato.termino_preferido, "publicacion": resultado.publicacion})


@transaction.atomic
def configurar_sintomas_patologia(*, actor, id_patologia, cardinal, secundarios, nuevos=(), cliente=None):
    """O11/O18, S08: exactamente un cardinal en una actualización atómica."""
    from usuarios.roles import GERENTE_MEDICO
    requiere_rol(actor, GERENTE_MEDICO)
    patologia = _obtener(Patologia.objects.select_for_update(), pk=id_patologia)
    secundarios = list(secundarios)
    if not cardinal or cardinal in secundarios or len(set(secundarios)) != len(secundarios):
        raise ErrorDeDominio("Debe indicar un cardinal y secundarios distintos.")
    from .models import Sintoma
    ids = [cardinal, *secundarios]
    existentes = set(Sintoma.objects.filter(pk__in=ids).values_list("pk", flat=True))
    faltantes = [i for i in ids if i not in existentes]
    if faltantes:
        _registrar_sintomas_snomed(list(nuevos), faltantes, cliente=cliente)
    SeCaracteriza.objects.filter(id_patologia=patologia).delete()
    creados = SeCaracteriza.objects.bulk_create([
        SeCaracteriza(id_patologia=patologia, id_sintoma_id=valor,
                      tipo=TipoSintoma.CARDINAL if valor == cardinal else TipoSintoma.SECUNDARIO)
        for valor in ids
    ])
    return SeCaracteriza.objects.filter(id_patologia=patologia).select_related("id_sintoma")


def validar_catalogo_clinico(id_patologia):
    """Sembrar nombres no habilita un catálogo sin cardinal/genes."""
    if (SeCaracteriza.objects.filter(id_patologia_id=id_patologia, tipo=TipoSintoma.CARDINAL).count() != 1
            or not SeAsocia.objects.filter(id_patologia_id=id_patologia).exists()):
        raise ErrorDeDominio("Catálogo clínico incompleto: faltan cardinal o genes.")


@transaction.atomic
def _sincronizar_genes_obligatorios(*, actor, id_estudio):
    """CT-02/D-12. Primitiva a invocar dentro de la edición de patologías.
    No elimina genes: la política de retiro de patologías sigue P-21.
    """
    requiere_rol(actor, MEDICO_TRATANTE)
    estudio = _estudio_del_medico_para_editar(actor=actor, id_estudio=id_estudio)
    patologias = list(Investiga.objects.filter(id_estudio=estudio).values_list('id_patologia_id', flat=True))
    for patologia in Patologia.objects.select_for_update().filter(pk__in=patologias).order_by('pk'):
        validar_catalogo_clinico(patologia.pk)
    genes = SeAsocia.objects.filter(id_patologia_id__in=patologias).values_list('id_gen_id', flat=True).distinct()
    for gen in genes:
        Incluye.objects.get_or_create(id_estudio=estudio, id_gen_id=gen, defaults={'agregado_por_medico': False, 'es_hallazgo_secundario': False})


@transaction.atomic
def _quitar_gen_adicional(*, actor, id_estudio, id_gen):
    """CT-02: no quitar un gen todavía requerido; no resuelve P-21."""
    requiere_rol(actor, MEDICO_TRATANTE)
    estudio = _estudio_del_medico_para_editar(actor=actor, id_estudio=id_estudio)
    patologias = Investiga.objects.filter(id_estudio=estudio).values_list('id_patologia_id', flat=True)
    if SeAsocia.objects.filter(id_patologia_id__in=patologias, id_gen_id=id_gen).exists():
        raise ErrorDeDominio("El gen es obligatorio para una patología del estudio.")
    if SeRegistran.objects.filter(id_estudio=estudio, id_variante__id_gen_id=id_gen).exists():
        raise ErrorDeDominio("El gen tiene variantes registradas.")
    Incluye.objects.filter(id_estudio=estudio, id_gen_id=id_gen).delete()


@transaction.atomic
def registrar_variante(*, actor, id_estudio, id_variante, clasificacion):
    """V17/P-08: clasificación libre, gen incluido y bioinformático asignado."""
    requiere_rol(actor, BIOINFORMATICO)
    estudio = _obtener(Estudio.objects.select_for_update(), pk=id_estudio)
    if estudio.estado != EstadoEstudio.EN_ANALISIS or estudio.id_bioinformatico_id != actor.pk:
        raise TransicionInvalida("Estudio no disponible para registrar variantes.")
    variante = _obtener(Variante.objects.all(), pk=id_variante)
    if not Incluye.objects.filter(id_estudio=estudio, id_gen=variante.id_gen).exists():
        raise ErrorDeDominio("El gen de la variante no está incluido.")
    if not isinstance(clasificacion, str) or not clasificacion.strip() or len(clasificacion) > 100:
        raise ErrorDeDominio("Clasificación requerida, hasta 100 caracteres.")
    registro, _ = SeRegistran.objects.update_or_create(
        id_estudio=estudio, id_variante=variante, defaults={'clasificacion': clasificacion},
    )
    return registro


# ---------------------------------------------------------------- Fase 03: proxy SNOMED
def buscar_sintomas(*, actor, consulta: str, limite: int, cliente=None):
    """Síntomas estandarizados para el Médico tratante (S13 I1, ESC-03 ep. 3, D-09).

    Solo consulta: no persiste ni sugiere Patologías (D-09, S22) y no interpreta negaciones.
    El Gerente médico también lo usa para elegir los Síntomas del catálogo (ESC-08/09; P-33, decisión del usuario
    del 2026-11-25): el registro local del síntoma elegido lo hace configurar_sintomas_patologia.
    """
    from integraciones import obtener_cliente
    from integraciones.snomed.protocolo import LARGO_MINIMO_CONSULTA, LIMITE_MAXIMO, LIMITE_MINIMO
    from usuarios.roles import MEDICO_TRATANTE

    from usuarios.roles import GERENTE_MEDICO
    requiere_rol(actor, MEDICO_TRATANTE, GERENTE_MEDICO)
    consulta = (consulta or "").strip()
    if len(consulta) < LARGO_MINIMO_CONSULTA or not LIMITE_MINIMO <= limite <= LIMITE_MAXIMO:
        from config.errores import DatosInvalidos
        raise DatosInvalidos("La consulta requiere al menos 3 caracteres y un límite entre 1 y 50.")
    return (cliente or obtener_cliente("snomed")).buscar_sintomas(consulta, limite)


# ---------------------------------------------------------------- Fase 07: alta de estudio
@transaction.atomic
def dar_alta_estudio(*, actor, id_paciente: int, patologias: list[int],
                     genes_adicionales: list[int] = [],
                     solicita_hallazgos_secundarios: bool = False) -> Estudio:
    """V02 / ESC-06: alta de Estudio de exoma clínico por el Médico tratante.

    Reglas:
    - Solo Médico tratante da de alta (R-01, S02 I2).
    - genes obligatorios de patologías incluidas se sincronizan (D-12, CT-02).
    - genes adicionales son opcionales y vienen de Bioinformática API / Apigen (O05).
    - hallazgos secundarios son solicitud global (D-13, O23, P-04, P-22).
    - retiro de patología no elimina genes automáticamente (P-21).
    - V01 (síntoma cardinal o dos secundarios) se valida en alta del paciente,
      no aquí: P-01 (sospecha familiar asintomática) sigue abierto.
    - modalidad_economica queda nula hasta que se elija en la fase de Presupuesto
      (fase 08; decisión §3.8 del plan de fase 07).
    - Las Patologías se obtienen consultando el CDSS (P-19, decisión (b)):
      el Médico tratante consulta el CDSS con los síntomas del paciente y el
      sistema usa las Patologías sugeridas para dar de alta el Estudio.
    """
    requiere_rol(actor, MEDICO_TRATANTE)  # R-01 / S02 I2

    paciente = _obtener(Paciente.objects, pk=id_paciente)

    patologias = list(dict.fromkeys(patologias))  # sin duplicados, conserva orden
    if not patologias:
        raise ErrorDeDominio("Debe indicar al menos una patología.")

    pat_qs = Patologia.objects.filter(pk__in=patologias)
    if pat_qs.count() != len(patologias):
        raise ErrorDeDominio("Una o más patologías no existen.")

    genes_adicionales = list(dict.fromkeys(genes_adicionales))
    genes_qs = Gen.objects.filter(pk__in=genes_adicionales)
    if genes_qs.count() != len(genes_adicionales):
        raise ErrorDeDominio("Uno o más genes adicionales no existen.")

    estudio = Estudio.objects.create(
        id_usuario=actor,
        id_paciente=paciente,
        estado=EstadoEstudio.CREADO,
        modalidad_economica=None,  # nula hasta Presupuesto (fase 08; decisión §3.8)
        solicita_hallazgos_secundarios=solicita_hallazgos_secundarios,
    )

    # Asociar patologías incluidas (Investiga)
    for id_patologia in patologias:
        Investiga.objects.create(id_estudio=estudio, id_patologia_id=id_patologia)

    # Sincronizar genes obligatorios de las patologías (D-12, CT-02)
    _sincronizar_genes_obligatorios(actor=actor, id_estudio=estudio.pk)

    # Agregar genes adicionales solo si no son obligatorios ya (CT-02)
    for id_gen in genes_adicionales:
        patologias_del_estudio = Investiga.objects.filter(
            id_estudio=estudio
        ).values_list("id_patologia_id", flat=True)
        if SeAsocia.objects.filter(
            id_patologia_id__in=patologias_del_estudio, id_gen_id=id_gen
        ).exists():
            raise ErrorDeDominio(
                f"El gen {id_gen} es obligatorio para una patología del estudio."
            )
        Incluye.objects.get_or_create(
            id_estudio=estudio, id_gen_id=id_gen,
            defaults={"agregado_por_medico": True},
        )

    return estudio


# ---------------------------------------------------------------- Fase 07: servicios opcionales de gestión de estudio

@transaction.atomic
def asociar_patologias(*, actor, id_estudio: int, patologias: list[int]) -> Estudio:
    """V02 / ESC-06: asocia patologías a un estudio existente en estado Creado.

    Reglas:
    - Solo Médico tratante (R-01, S02 I2).
    - El estudio debe estar en estado Creado (D-12, CT-02).
    - Re-sincroniza genes obligatorios de las patologías asociadas.
    """
    requiere_rol(actor, MEDICO_TRATANTE)  # R-01 / S02 I2

    estudio = _estudio_del_medico_para_editar(actor=actor, id_estudio=id_estudio)
    if estudio.estado != EstadoEstudio.CREADO:
        raise ErrorDeDominio("Solo se pueden asociar patologías a un estudio en estado Creado.")

    patologias = list(dict.fromkeys(patologias))  # sin duplicados, conserva orden
    if not patologias:
        raise ErrorDeDominio("Debe indicar al menos una patología.")

    pat_qs = Patologia.objects.filter(pk__in=patologias)
    if pat_qs.count() != len(patologias):
        raise ErrorDeDominio("Una o más patologías no existen.")

    # Reemplazar patologías asociadas (Investiga)
    Investiga.objects.filter(id_estudio=estudio).delete()
    for id_patologia in patologias:
        Investiga.objects.create(id_estudio=estudio, id_patologia_id=id_patologia)

    # Re-sincronizar genes obligatorios (D-12, CT-02)
    _sincronizar_genes_obligatorios(actor=actor, id_estudio=estudio.pk)

    return estudio


@transaction.atomic
def agregar_genes_adicionales(*, actor, id_estudio: int, genes: list[int]) -> Estudio:
    """V02 / ESC-06: agrega genes adicionales opcionales a un estudio existente.

    Reglas:
    - Solo Médico tratante (R-01, S02 I2).
    - Los genes adicionales no pueden ser obligatorios para una patología del estudio (CT-02, D-12).
    """
    requiere_rol(actor, MEDICO_TRATANTE)  # R-01 / S02 I2

    estudio = _estudio_del_medico_para_editar(actor=actor, id_estudio=id_estudio)
    if estudio.estado != EstadoEstudio.CREADO:
        raise ErrorDeDominio("Solo se pueden agregar genes adicionales a un estudio en estado Creado.")

    genes = list(dict.fromkeys(genes))  # sin duplicados, conserva orden
    if not genes:
        raise ErrorDeDominio("Debe indicar al menos un gen.")

    genes_qs = Gen.objects.filter(pk__in=genes)
    if genes_qs.count() != len(genes):
        raise ErrorDeDominio("Uno o más genes no existen.")

    patologias_del_estudio = Investiga.objects.filter(
        id_estudio=estudio
    ).values_list("id_patologia_id", flat=True)

    for id_gen in genes:
        # Rechazar si el gen es obligatorio para una patología del estudio (CT-02)
        if SeAsocia.objects.filter(
            id_patologia_id__in=patologias_del_estudio, id_gen_id=id_gen
        ).exists():
            raise ErrorDeDominio(
                f"El gen {id_gen} es obligatorio para una patología del estudio."
            )
        Incluye.objects.get_or_create(
            id_estudio=estudio, id_gen_id=id_gen,
            defaults={"agregado_por_medico": True},
        )

    return estudio


@transaction.atomic
def set_hallazgos_secundarios(*, actor, id_estudio: int, solicita: bool) -> Estudio:
    """V02 / ESC-06: activa o desactiva la solicitud global de hallazgos secundarios.

    Reglas:
    - Solo Médico tratante (R-01, S02 I2).
    - Es una solicitud global del conjunto completo (D-13, O23), no selección individual.
    - Costo y versión del catálogo siguen pendientes (P-04, P-22).
    - Al activar: marca genes de hallazgos secundarios con es_hallazgo_secundario=True (CT, divergencia 2 fase 07).
    - Al desactivar: conserva genes obligatorios por patologías (ESC-67).
    """
    requiere_rol(actor, MEDICO_TRATANTE)  # R-01 / S02 I2

    estudio = _estudio_del_medico_para_editar(actor=actor, id_estudio=id_estudio)
    estudio.solicita_hallazgos_secundarios = solicita
    estudio.save(update_fields=['solicita_hallazgos_secundarios', 'fecha_actualizacion'])

    if solicita:
        # Marcar genes de hallazgos secundarios: ni obligatorios por patología (D-12)
        # ni Genes adicionales elegidos por el Médico tratante (agregado_por_medico),
        # para que ESC-67 no los confunda con el conjunto de hallazgos secundarios.
        patologias_del_estudio = Investiga.objects.filter(
            id_estudio=estudio
        ).values_list("id_patologia_id", flat=True)
        genes_obligatorios = SeAsocia.objects.filter(
            id_patologia_id__in=patologias_del_estudio
        ).values_list('id_gen_id', flat=True).distinct()
        Incluye.objects.filter(id_estudio=estudio, agregado_por_medico=False).exclude(
            id_gen_id__in=genes_obligatorios
        ).update(es_hallazgo_secundario=True)
    else:
        # ESC-67: al desactivar, ningún gen queda marcado como hallazgo secundario.
        # No se eliminan genes: la política de retiro sigue pendiente (P-21).
        Incluye.objects.filter(id_estudio=estudio, es_hallazgo_secundario=True).update(
            es_hallazgo_secundario=False
        )

    return estudio


def configurar_sintomas_patologia_leer(*, actor, id_patologia: int):
    """Leer síntomas (cardinal + secundarios) de una Patología. Gerente médico. ESC-08/09."""
    requiere_rol(actor, GERENTE_MEDICO)  # S08
    patologia = _obtener(Patologia.objects, pk=id_patologia)
    return (
        SeCaracteriza.objects.filter(id_patologia=patologia)
        .select_related("id_sintoma")
        .order_by("tipo", "id_sintoma__termino_preferido")
    )


def listar_patologias(*, actor) -> list:
    """Listar todas las Patologías del catálogo. Médico tratante y Gerente médico. ESC-08/09."""
    requiere_rol(actor, MEDICO_TRATANTE, GERENTE_MEDICO)  # S02, S08
    return Patologia.objects.all().order_by("nombre")


@transaction.atomic
def obtener_patologias_desde_cdss(*, actor, sctids: list[str]) -> list[dict]:
    """P-19, decisión (b): consultar el CDSS para obtener Patologías sugeridas.

    El Médico tratante consulta el CDSS con los sctids de los síntomas del paciente
    y el sistema usa las Patologías sugeridas para dar de alta el Estudio.

    Reglas:
    - Solo Médico tratante (R-01, S02 I2).
    - Usa el adaptador de CDSS (módulo 4 de la cátedra) vía integraciones.
    - Cero, una o varias coincidencias se devuelven tal cual, sin elegir (P-19).
    - Respuesta «no compatible con patologías lisosomales» se devuelve tal cual (P-19).
    - Estrategia CDSS pendiente (P-28).
    """
    requiere_rol(actor, MEDICO_TRATANTE)  # R-01 / S02 I2

    from integraciones import obtener_cliente
    from integraciones.cdss.protocolo import ClienteCdss

    cliente: ClienteCdss = obtener_cliente("cdss")
    sugerencia = cliente.sugerir_patologias(sctids)

    patologias_sugeridas = []
    for p in sugerencia.patologias:
        patologias_sugeridas.append({
            "codigo": p.codigo,
            "nombre": p.nombre,
        })

    return {
        "compatible": sugerencia.compatible,
        "estrategia": sugerencia.estrategia,
        "patologias": patologias_sugeridas,
        "mensaje": sugerencia.mensaje,
    }
