"""Primitivas internas de integridad; no son endpoints ni flujos completos."""
import re
import unicodedata
from dataclasses import dataclass

from django.db import transaction, IntegrityError
from django.db.models import Q, Exists, OuterRef
from config.errores import DatosInvalidos, ErrorDeDominio, TransicionInvalida, RecursoNoEncontrado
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


def listar_estudios(actor, estado: str = None, pagina: int = 1, por_pagina: int = 25,
                    con_presupuesto: bool = None):
    """
    Lista estudios con filtro opcional por estado y por existencia de presupuesto.
    Solo ADMINISTRATIVO puede listar todos los estudios.
    """
    from usuarios.services import requiere_rol
    from usuarios.roles import ADMINISTRATIVO
    requiere_rol(actor, ADMINISTRATIVO)

    queryset = Estudio.objects.select_related(
        'id_paciente__id_usuario__id_persona'
    ).order_by('-fecha_creacion', '-id_estudio')

    if estado:
        queryset = queryset.filter(estado=estado)

    if con_presupuesto is not None:
        # Import dentro de la función para evitar import circular estudios <-> gestion_economica.
        from gestion_economica.models import Presupuesto
        tiene_presupuesto = Exists(Presupuesto.objects.filter(id_estudio=OuterRef('pk')))
        queryset = queryset.annotate(_tiene_presupuesto=tiene_presupuesto).filter(
            _tiene_presupuesto=con_presupuesto)

    total = queryset.count()
    inicio = (pagina - 1) * por_pagina
    fin = inicio + por_pagina
    estudios = list(queryset[inicio:fin])

    items = []
    for e in estudios:
        persona = e.id_paciente.id_usuario.id_persona
        # Obtener patologías asociadas a través de Investiga (Estudio <-> Patologia)
        from .models import Investiga, Patologia
        patologias_ids = Investiga.objects.filter(id_estudio=e).values_list('id_patologia_id', flat=True)
        patologias_qs = Patologia.objects.filter(id_patologia__in=patologias_ids)
        patologias = ", ".join([p.nombre for p in patologias_qs])

        detalle_genes = _detalle_genes_precalculo_administrativo(e)
        hallazgos = "Sí" if e.solicita_hallazgos_secundarios else "No"

        items.append({
            "id": e.id_estudio,
            "paciente": f"{persona.nombre} {persona.apellido}",
            "patologias": patologias,
            # Compatibilidad: `genes` conserva la cantidad R del listado anterior.
            "genes": detalle_genes["cantidad_genes_requeridos"],
            "hallazgos": hallazgos,
            "estado": e.estado,
            **detalle_genes,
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
    EstadoEstudio.CREADO: {EstadoEstudio.POR_PAGAR, EstadoEstudio.PENDIENTE_AUTORIZACION, EstadoEstudio.TURNO_SACADO},
    # D-28: la reserva del turno con habilitación vigente pasa directo a Turno sacado (sin estado P-13).
    EstadoEstudio.POR_PAGAR: {EstadoEstudio.TURNO_SACADO},
    EstadoEstudio.PENDIENTE_AUTORIZACION: {EstadoEstudio.TURNO_SACADO},
    EstadoEstudio.TURNO_SACADO: {EstadoEstudio.LISTO_PARA_RETIRAR,
                                 EstadoEstudio.POR_PAGAR},            # D-16: más de 5 inasistencias
    EstadoEstudio.LISTO_PARA_RETIRAR: {EstadoEstudio.EN_VIAJE,       # D-24: retiro informado por FedEx
                                       EstadoEstudio.TURNO_SACADO},  # ESC-43: remuestreo sin nuevo cobro
    # D-44 (P-03 provisorio, instrucción del usuario del 2026-12-08): el Administrativo registra que la Facility
    # empezó a procesar el lote. La señal real de recepción o inicio sigue abierta.
    EstadoEstudio.EN_VIAJE: {EstadoEstudio.PROCESANDO},
    # Fase 11 (resultados) - definidas aquí por infraestructura compartida _transicionar_estudio
    EstadoEstudio.PROCESANDO: {EstadoEstudio.DATOS_RECIBIDOS,
                               EstadoEstudio.TURNO_SACADO},          # ESC-50 / D-46: nuevo turno por Muestra inutilizable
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
        Incluye.objects.update_or_create(
            id_estudio=estudio, id_gen_id=gen,
            defaults={'agregado_por_medico': False, 'es_hallazgo_secundario': False},
        )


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


# ---------------------------------------------------------------- D-30: Apigen para Patologías y Genes
_CODIGOS_APIGEN = {
    "fabry": "FABRY",
    "pompe": "POMPE",
    "mucopolisacaridosis i": "MPS1",
    "gaucher": "GAUCHER",
    "asmd": "ASMD",
}


def _normalizar_patologia(nombre: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", nombre or "").encode("ascii", "ignore").decode("ascii")
    return " ".join(sin_tildes.casefold().split())


@dataclass(frozen=True)
class GenesPorPatologiaResultado:
    genes: dict[int, list[str]]
    simulado: bool = False


@dataclass(frozen=True)
class BusquedaGenesResultado:
    resultados: list[str]
    simulado: bool = False


def _simbolos_obligatorios_apigen(patologia, cliente=None) -> tuple[list[str], bool]:
    """Obtiene símbolos y su marca de simulación sin escribir en la base."""
    from integraciones import obtener_cliente

    codigo = _CODIGOS_APIGEN.get(_normalizar_patologia(patologia.nombre))
    if codigo is None:
        raise ErrorDeDominio("La patología no pertenece al catálogo habilitado.")
    resultado = (cliente or obtener_cliente("apigen")).genes_por_patologia(codigo)
    simbolos = list(dict.fromkeys(str(simbolo).upper() for simbolo in resultado.genes if str(simbolo).strip()))
    if not simbolos:
        raise ErrorDeDominio("Apigen no devolvió los genes obligatorios de una patología.")
    return simbolos, bool(getattr(resultado, "simulado", False))


def genes_obligatorios_desde_apigen(*, actor, patologias, cliente=None) -> GenesPorPatologiaResultado:
    """D-30: Genes obligatorios por Patología y su procedencia, sin persistir la vista previa."""
    requiere_rol(actor, MEDICO_TRATANTE)
    genes = {}
    simulado = False
    for patologia in patologias:
        genes[patologia.pk], es_simulado = _simbolos_obligatorios_apigen(patologia, cliente=cliente)
        simulado = simulado or es_simulado
    return GenesPorPatologiaResultado(genes=genes, simulado=simulado)


def genes_de_patologia(*, actor, id_patologia: int, cliente=None) -> GenesPorPatologiaResultado:
    patologia = _obtener(Patologia.objects, pk=id_patologia)
    return genes_obligatorios_desde_apigen(actor=actor, patologias=[patologia], cliente=cliente)


def _registrar_genes_en_catalogo(patologia, simbolos) -> list[Gen]:
    """Registra la relación R14 informada por Apigen y devuelve los Genes locales.

    Maneja concurrencia: si dos transacciones crean el mismo símbolo simultáneamente,
    reintenta leyendo el Gen creado por la otra transacción.
    """
    genes = []
    for simbolo in simbolos:
        while True:
            try:
                with transaction.atomic():
                    gen, _ = Gen.objects.get_or_create(nombre=simbolo)
                    SeAsocia.objects.get_or_create(id_patologia=patologia, id_gen=gen)
                    genes.append(gen)
                    break
            except IntegrityError:
                # Otro hilo creó el mismo Gen simultáneamente; reintentamos para obtenerlo.
                continue
    return genes


_SIMBOLO_GEN_VALIDO = re.compile(r"^[A-Za-z0-9-]{1,30}$")


def buscar_genes_adicionales(*, actor, consulta: str, limite: int = 20, cliente=None) -> BusquedaGenesResultado:
    """D-30: buscador por símbolo de Genes adicionales existentes en Apigen."""
    from integraciones import obtener_cliente

    requiere_rol(actor, MEDICO_TRATANTE)
    consulta = (consulta or "").strip()
    if not _SIMBOLO_GEN_VALIDO.fullmatch(consulta) or not 1 <= limite <= 50:
        raise DatosInvalidos("Ingresá un símbolo de gen válido y un límite entre 1 y 50.")
    resultado = (cliente or obtener_cliente("apigen")).buscar_genes(consulta, limite)
    return BusquedaGenesResultado(
        resultados=list(dict.fromkeys(resultado.genes)),
        simulado=bool(getattr(resultado, "simulado", False)),
    )


def _validar_genes_adicionales_apigen(simbolos, cliente=None) -> list[str]:
    """Valida formato localmente antes de consultar Apigen; entrada inválida no se traduce en 502."""
    from integraciones import obtener_cliente

    validados = []
    for simbolo in dict.fromkeys((s or "").strip().upper() for s in simbolos):
        if not _SIMBOLO_GEN_VALIDO.fullmatch(simbolo):
            raise DatosInvalidos("Uno o más símbolos de genes adicionales no son válidos.")
        existentes = (cliente or obtener_cliente("apigen")).buscar_genes(simbolo, 50).genes
        if simbolo not in existentes:
            raise ErrorDeDominio("Uno o más genes adicionales no existen en Apigen.")
        validados.append(simbolo)
    return validados


def _simbolos_hallazgos_secundarios_apigen(cliente=None) -> list[str]:
    """D-13/O23: catálogo global completo de Hallazgos secundarios, no genes por Patología."""
    from integraciones import obtener_cliente

    resultado = (cliente or obtener_cliente("apigen")).genes_hallazgos_secundarios()
    simbolos = []
    for item in resultado.genes:
        simbolo = (item.gen or "").strip().upper()
        if not _SIMBOLO_GEN_VALIDO.fullmatch(simbolo):
            raise ErrorDeDominio("Apigen devolvió un símbolo de Hallazgos secundarios inválido.")
        if simbolo not in simbolos:
            simbolos.append(simbolo)
    if not simbolos:
        raise ErrorDeDominio("Apigen no devolvió el conjunto de Hallazgos secundarios.")
    return simbolos


def _incorporar_hallazgos_secundarios(estudio, simbolos) -> None:
    """Sincroniza H sin duplicar y sin cambiar el motivo manual de las filas existentes."""
    for simbolo in simbolos:
        while True:
            try:
                with transaction.atomic():
                    gen, _ = Gen.objects.get_or_create(nombre=simbolo)
                    inclusion, creada = Incluye.objects.get_or_create(
                        id_estudio=estudio, id_gen=gen,
                        defaults={"agregado_por_medico": False, "es_hallazgo_secundario": True},
                    )
                    if not creada and not inclusion.es_hallazgo_secundario:
                        inclusion.es_hallazgo_secundario = True
                        inclusion.save(update_fields=["es_hallazgo_secundario"])
                    break
            except IntegrityError:
                continue


def _ids_genes_requeridos_por_patologias(estudio) -> set[int]:
    """R: Genes requeridos por las Patologías incluidas; R+H cuenta una sola vez."""
    patologias = Investiga.objects.filter(id_estudio=estudio).values_list("id_patologia_id", flat=True)
    return set(SeAsocia.objects.filter(id_patologia_id__in=patologias).values_list("id_gen_id", flat=True))


def _detalle_genes_precalculo_administrativo(estudio) -> dict:
    """ESC-57: sugiere el exceso de R∪M sobre cinco; H exclusivo queda fuera mientras P-04 esté abierto.

    Proyección económica, no certificado de integridad: R debe estar efectivamente incluido en el Estudio para
    evitar que una asociación global ajena a sus filas Incluye influe en el precio. No repara el catálogo.
    """
    inclusiones = list(Incluye.objects.filter(id_estudio=estudio).values(
        "id_gen_id", "agregado_por_medico", "es_hallazgo_secundario",
    ))
    incluidos = {i["id_gen_id"] for i in inclusiones}
    requeridos = _ids_genes_requeridos_por_patologias(estudio) & incluidos
    manuales = {i["id_gen_id"] for i in inclusiones if i["agregado_por_medico"]}
    hallazgos = {i["id_gen_id"] for i in inclusiones if i["es_hallazgo_secundario"]}
    considerados = requeridos | manuales
    adicionales_visibles = manuales - requeridos
    hallazgos_exclusivos = hallazgos - considerados
    ids_todos = considerados | hallazgos_exclusivos
    nombres = dict(Gen.objects.filter(pk__in=ids_todos).values_list("pk", "nombre"))

    def simbolos(ids):
        return sorted(nombres[id_gen] for id_gen in ids)

    return {
        "genes_requeridos": simbolos(requeridos),
        "genes_adicionales": simbolos(adicionales_visibles),
        "genes_hallazgos_exclusivos": simbolos(hallazgos_exclusivos),
        "cantidad_genes_requeridos": len(requeridos),
        "cantidad_genes_manuales": len(adicionales_visibles),
        "cantidad_genes_hallazgos_exclusivos": len(hallazgos_exclusivos),
        "cantidad_genes_considerados": len(considerados),
        "cantidad_genes_adicionales_sugerida": max(0, len(considerados) - 5),
    }


def _retirar_hallazgos_secundarios(estudio) -> None:
    """ESC-67: elimina solo H exclusivo; conserva R y M y limpia H en todas las filas retenidas."""
    requeridos = _ids_genes_requeridos_por_patologias(estudio)
    for inclusion in Incluye.objects.filter(id_estudio=estudio, es_hallazgo_secundario=True):
        if inclusion.agregado_por_medico or inclusion.id_gen_id in requeridos:
            inclusion.es_hallazgo_secundario = False
            inclusion.save(update_fields=["es_hallazgo_secundario"])
        else:
            inclusion.delete()


# ---------------------------------------------------------------- Fase 07: alta de estudio
def dar_alta_estudio(*, actor, id_paciente: int, patologias: list[int],
                     genes_adicionales: list[str] = [],
                     solicita_hallazgos_secundarios: bool = False,
                     cliente_apigen=None) -> Estudio:
    """V02: incorpora todas las Patologías del Paciente y obtiene todos sus Genes con Apigen.

    Corrección 2026-12-12: las Patologías presuntivas se incluyen siempre, sin retiro implícito y sin reconsultar
    CDSS. Apigen valida los obligatorios de presuntivas y nuevas antes de abrir la transacción. La instantánea
    histórica `DiagnosticoPresuntivoGen` no se exige ni se reutiliza como fuente. CT-02 se verifica en `Incluye`.
    """
    from .models import DiagnosticoPresuntivo

    requiere_rol(actor, MEDICO_TRATANTE)
    # CT D-30/P-43: solo el médico del alta o quien ya solicitó un Estudio del Paciente; un ajeno recibe 404.
    paciente = _obtener(
        Paciente.objects.filter(Q(id_medico_alta=actor) | Q(estudio__id_usuario=actor)).distinct(),
        pk=id_paciente,
    )
    presuntivos = list(
        DiagnosticoPresuntivo.objects.filter(id_paciente=paciente)
        .select_related("id_patologia").prefetch_related("genes__id_gen").order_by("id_patologia_id")
    )
    ids_presuntivos = {d.id_patologia_id for d in presuntivos}
    ids_nuevos = [i for i in dict.fromkeys(patologias) if i not in ids_presuntivos]
    if not ids_presuntivos and not ids_nuevos:
        raise ErrorDeDominio("Debe indicar al menos una patología.")

    patologias_nuevas = list(Patologia.objects.filter(pk__in=ids_nuevos).order_by("pk"))
    if len(patologias_nuevas) != len(ids_nuevos):
        raise ErrorDeDominio("Una o más patologías no existen.")
    if any(_normalizar_patologia(p.nombre) not in _CODIGOS_APIGEN for p in patologias_nuevas):
        raise ErrorDeDominio("Una o más patologías no pertenecen al catálogo habilitado.")

    patologias_finales = [d.id_patologia for d in presuntivos] + patologias_nuevas
    genes_finales = genes_obligatorios_desde_apigen(
        actor=actor, patologias=patologias_finales, cliente=cliente_apigen,
    )
    adicionales = _validar_genes_adicionales_apigen(genes_adicionales, cliente=cliente_apigen)
    hallazgos = _simbolos_hallazgos_secundarios_apigen(cliente_apigen) if solicita_hallazgos_secundarios else []

    with transaction.atomic():
        estudio = Estudio.objects.create(
            id_usuario=actor,
            id_paciente=paciente,
            estado=EstadoEstudio.CREADO,
            modalidad_economica=None,
            solicita_hallazgos_secundarios=solicita_hallazgos_secundarios,
        )
        Investiga.objects.bulk_create([
            Investiga(id_estudio=estudio, id_patologia_id=d.id_patologia_id) for d in presuntivos
        ] + [
            Investiga(id_estudio=estudio, id_patologia=p) for p in patologias_nuevas
        ])

        for diagnostico in presuntivos:
            for gen in _registrar_genes_en_catalogo(
                diagnostico.id_patologia, genes_finales.genes[diagnostico.id_patologia_id],
            ):
                Incluye.objects.get_or_create(
                    id_estudio=estudio, id_gen=gen,
                    defaults={"agregado_por_medico": False, "es_hallazgo_secundario": False},
                )
        CambioDeEstado.objects.create(id_estudio=estudio, estado=EstadoEstudio.CREADO)
        for patologia in patologias_nuevas:
            for gen in _registrar_genes_en_catalogo(patologia, genes_finales.genes[patologia.pk]):
                Incluye.objects.update_or_create(
                    id_estudio=estudio, id_gen=gen,
                    defaults={"agregado_por_medico": False, "es_hallazgo_secundario": False},
                )
        for simbolo in adicionales:
            while True:
                try:
                    with transaction.atomic():
                        gen, _ = Gen.objects.get_or_create(nombre=simbolo)
                        if Incluye.objects.filter(id_estudio=estudio, id_gen=gen, agregado_por_medico=False).exists():
                            raise ErrorDeDominio("Un gen adicional ya es obligatorio para una patología del estudio.")
                        Incluye.objects.get_or_create(
                            id_estudio=estudio, id_gen=gen,
                            defaults={"agregado_por_medico": True, "es_hallazgo_secundario": False},
                        )
                        break
                except IntegrityError:
                    continue
        _incorporar_hallazgos_secundarios(estudio, hallazgos)
    return estudio


# ---------------------------------------------------------------- Fase 07: servicios opcionales de gestión de estudio

def asociar_patologias(*, actor, id_estudio: int, patologias: list[int], cliente_apigen=None) -> Estudio:
    """D-30: agrega Patologías sin retirar las ya incluidas; P-21 sigue abierto."""
    requiere_rol(actor, MEDICO_TRATANTE)
    estudio = _obtener(Estudio.objects, pk=id_estudio, id_usuario=actor)
    if estudio.estado != EstadoEstudio.CREADO:
        raise ErrorDeDominio("Solo se pueden asociar patologías a un estudio en estado Creado.")
    if not patologias:
        raise ErrorDeDominio("Debe indicar al menos una patología.")

    actuales = set(Investiga.objects.filter(id_estudio=estudio).values_list("id_patologia_id", flat=True))
    ids_nuevos = [i for i in dict.fromkeys(patologias) if i not in actuales]
    nuevas = list(Patologia.objects.filter(pk__in=ids_nuevos).order_by("pk"))
    if len(nuevas) != len(ids_nuevos):
        raise ErrorDeDominio("Una o más patologías no existen.")
    if any(_normalizar_patologia(p.nombre) not in _CODIGOS_APIGEN for p in nuevas):
        raise ErrorDeDominio("Una o más patologías no pertenecen al catálogo habilitado.")
    genes_nuevos = genes_obligatorios_desde_apigen(actor=actor, patologias=nuevas, cliente=cliente_apigen)

    with transaction.atomic():
        estudio = _estudio_del_medico_para_editar(actor=actor, id_estudio=id_estudio)
        if estudio.estado != EstadoEstudio.CREADO:
            raise ErrorDeDominio("Solo se pueden asociar patologías a un estudio en estado Creado.")
        for patologia in nuevas:
            Investiga.objects.get_or_create(id_estudio=estudio, id_patologia=patologia)
            for gen in _registrar_genes_en_catalogo(patologia, genes_nuevos.genes[patologia.pk]):
                # R se deriva de SeAsocia: no sobrescribir M/H si la fila ya existía (R+M+H).
                Incluye.objects.get_or_create(
                    id_estudio=estudio, id_gen=gen,
                    defaults={"agregado_por_medico": False, "es_hallazgo_secundario": False},
                )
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
        inclusion, _ = Incluye.objects.get_or_create(
            id_estudio=estudio, id_gen_id=id_gen,
            defaults={"agregado_por_medico": True},
        )
        if not inclusion.agregado_por_medico:
            # H ya estaba incluido: se suma M sin duplicar ni limpiar H (M+H).
            inclusion.agregado_por_medico = True
            inclusion.save(update_fields=["agregado_por_medico"])

    return estudio


def set_hallazgos_secundarios(*, actor, id_estudio: int, solicita: bool) -> Estudio:
    """D-13/O23 y ESC-54/55/67: sincroniza la solicitud global de Hallazgos secundarios.

    Al activar consulta Apigen antes de la transacción e incorpora todo el catálogo. La activación repetida reconcilia
    también Estudios históricos incompletos. Al desactivar retira solo H exclusivo y conserva R/M sin integración externa.
    Costo y versión del catálogo siguen pendientes (P-04, P-22); la eliminación de H exclusivo es CT de ESC-67, no P-21.
    """
    requiere_rol(actor, MEDICO_TRATANTE)  # R-01 / S02 I2
    # Pertenencia antes de la integración: un Estudio ajeno o inexistente devuelve 404 sin consultar Apigen.
    _obtener(Estudio.objects, pk=id_estudio, id_usuario=actor)
    simbolos = _simbolos_hallazgos_secundarios_apigen() if solicita else []
    with transaction.atomic():
        estudio = _estudio_del_medico_para_editar(actor=actor, id_estudio=id_estudio)
        if solicita:
            _incorporar_hallazgos_secundarios(estudio, simbolos)
        else:
            _retirar_hallazgos_secundarios(estudio)
        estudio.solicita_hallazgos_secundarios = solicita
        estudio.save(update_fields=['solicita_hallazgos_secundarios', 'fecha_actualizacion'])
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
    """Lista las cinco Patologías de D-01, tengan o no Síntomas configurados.

    Las usan el catálogo del Gerente médico (que justamente les carga los Síntomas: S08, ESC-08), Alta Paciente
    (manuales, D-31), Información familiar y Alta Estudio (D-30).
    """
    requiere_rol(actor, MEDICO_TRATANTE, GERENTE_MEDICO)  # S02, S08
    return [
        patologia for patologia in Patologia.objects.all().order_by("nombre")
        if _normalizar_patologia(patologia.nombre) in _CODIGOS_APIGEN
    ]


@transaction.atomic
def obtener_patologias_desde_cdss(*, actor, sctids: list[str]) -> list[dict]:
    """Consulta complementaria al CDSS; D-30 no lo usa como origen del alta del Estudio.

    El origen vigente es la instantánea de Alta Paciente y las Patologías agregadas manualmente.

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
