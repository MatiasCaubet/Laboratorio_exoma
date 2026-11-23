"""Primitivas internas de integridad; no son endpoints ni flujos completos."""
from django.db import transaction
from config.errores import ErrorDeDominio, TransicionInvalida, RecursoNoEncontrado
from usuarios.roles import BIOINFORMATICO
from usuarios.services import requiere_rol
from .estados import EstadoEstudio, TipoSintoma
from .models import (
    Estudio, CambioDeEstado, Patologia, SeCaracteriza, SeAsocia,
    Incluye, Investiga, Variante, SeRegistran,
)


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
_TRANSICIONES = {
    EstadoEstudio.CREADO: {EstadoEstudio.POR_PAGAR, EstadoEstudio.PENDIENTE_AUTORIZACION},
    # D-28: la reserva del turno con habilitación vigente pasa directo a Turno sacado (sin estado P-13).
    EstadoEstudio.POR_PAGAR: {EstadoEstudio.TURNO_SACADO},
    EstadoEstudio.PENDIENTE_AUTORIZACION: {EstadoEstudio.TURNO_SACADO},
    EstadoEstudio.TURNO_SACADO: {EstadoEstudio.LISTO_PARA_RETIRAR,
                                 EstadoEstudio.POR_PAGAR},            # D-16: más de 5 inasistencias
    EstadoEstudio.LISTO_PARA_RETIRAR: {EstadoEstudio.EN_VIAJE,       # D-24: retiro informado por FedEx
                                       EstadoEstudio.TURNO_SACADO},  # ESC-43: remuestreo sin nuevo cobro
    EstadoEstudio.PROCESANDO: {EstadoEstudio.DATOS_RECIBIDOS},
    EstadoEstudio.DATOS_RECIBIDOS: {EstadoEstudio.EN_ANALISIS},
    EstadoEstudio.EN_ANALISIS: {EstadoEstudio.INFORMADO},
}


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


@transaction.atomic
def configurar_sintomas_patologia(*, actor, id_patologia, cardinal, secundarios):
    """O11/O18, S08: exactamente un cardinal en una actualización atómica."""
    from usuarios.roles import GERENTE_MEDICO
    requiere_rol(actor, GERENTE_MEDICO)
    patologia = _obtener(Patologia.objects.select_for_update(), pk=id_patologia)
    secundarios = list(secundarios)
    if cardinal is None or cardinal in secundarios or len(set(secundarios)) != len(secundarios):
        raise ErrorDeDominio("Debe indicar un cardinal y secundarios distintos.")
    from .models import Sintoma
    ids = [cardinal, *secundarios]
    if Sintoma.objects.filter(pk__in=ids).count() != len(ids):
        raise ErrorDeDominio("Síntomas inexistentes.")
    SeCaracteriza.objects.filter(id_patologia=patologia).delete()
    SeCaracteriza.objects.bulk_create([
        SeCaracteriza(id_patologia=patologia, id_sintoma_id=valor,
                      tipo=TipoSintoma.CARDINAL if valor == cardinal else TipoSintoma.SECUNDARIO)
        for valor in ids
    ])


def validar_catalogo_clinico(id_patologia):
    """Sembrar nombres no habilita un catálogo sin cardinal/genes."""
    if (SeCaracteriza.objects.filter(id_patologia_id=id_patologia, tipo=TipoSintoma.CARDINAL).count() != 1
            or not SeAsocia.objects.filter(id_patologia_id=id_patologia).exists()):
        raise ErrorDeDominio("Catálogo clínico incompleto: faltan cardinal o genes.")


@transaction.atomic
def _sincronizar_genes_obligatorios(id_estudio):
    """CT-02/D-12. Primitiva a invocar dentro de la edición de patologías.
    No elimina genes: la política de retiro de patologías sigue P-21.
    """
    estudio = _obtener(Estudio.objects.select_for_update(), pk=id_estudio)
    patologias = list(Investiga.objects.filter(id_estudio=estudio).values_list('id_patologia_id', flat=True))
    for patologia in Patologia.objects.select_for_update().filter(pk__in=patologias).order_by('pk'):
        validar_catalogo_clinico(patologia.pk)
    genes = SeAsocia.objects.filter(id_patologia_id__in=patologias).values_list('id_gen_id', flat=True).distinct()
    for gen in genes:
        Incluye.objects.get_or_create(id_estudio=estudio, id_gen_id=gen, defaults={'agregado_por_medico': False})


@transaction.atomic
def _quitar_gen_adicional(*, id_estudio, id_gen):
    """CT-02: no quitar un gen todavía requerido; no resuelve P-21."""
    estudio = _obtener(Estudio.objects.select_for_update(), pk=id_estudio)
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
    Otros roles (p. ej. Gerente médico en ESC-08) no están documentados como consumidores.
    """
    from integraciones import obtener_cliente
    from integraciones.snomed.protocolo import LARGO_MINIMO_CONSULTA, LIMITE_MAXIMO, LIMITE_MINIMO
    from usuarios.roles import MEDICO_TRATANTE

    requiere_rol(actor, MEDICO_TRATANTE)
    consulta = (consulta or "").strip()
    if len(consulta) < LARGO_MINIMO_CONSULTA or not LIMITE_MINIMO <= limite <= LIMITE_MAXIMO:
        from config.errores import DatosInvalidos
        raise DatosInvalidos("La consulta requiere al menos 3 caracteres y un límite entre 1 y 50.")
    return (cliente or obtener_cliente("snomed")).buscar_sintomas(consulta, limite)
