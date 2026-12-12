import logging
import re
import secrets
import unicodedata
from collections import namedtuple
from types import SimpleNamespace
from typing import NamedTuple

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q, Value
from django.db.models.functions import Concat
from django.utils import timezone

from config.errores import ConflictoDeDominio, DatosInvalidos, ErrorDeDominio, RecursoNoEncontrado
from usuarios.models import Persona, Rol, Usuario
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE
from usuarios.services import normalizar_email, requiere_rol, validar_formato_email

from . import tutor
from .models import Paciente

logger = logging.getLogger("pacientes")

# O21, V01 p.7: el tipo de sospecha es clínica o familiar y es obligatorio. CT (decisión del usuario, 2026-11-28):
# sigue siendo CharField en la base y se valida acá y no con TextChoices (sin migración).
TIPO_SOSPECHA_CLINICA = "Clínica"
TIPO_SOSPECHA_FAMILIAR = "Familiar"
TIPOS_SOSPECHA = (TIPO_SOSPECHA_CLINICA, TIPO_SOSPECHA_FAMILIAR)

# CT: el mensaje de conflicto no distingue qué dato choca ni muestra datos del existente (privacidad; zona 25 y
# P-43 abiertas).
MENSAJE_PACIENTE_EXISTENTE = "Ya existe un Paciente o una cuenta con esos datos de identificación."

# Resultado del alta: `creado` es False cuando el Paciente ya existía y se lo seleccionó; en ese caso no hay
# contraseña inicial (no se crea ni se toca ninguna cuenta).
# `familiograma` (features 7 y 8): resultado de la generación inicial (familia.ResultadoGeneracion) o None si no se
# cargó Información familiar o el Paciente ya existía.
ResultadoAlta = namedtuple("ResultadoAlta", "paciente contrasena_inicial creado familiograma", defaults=(None,))

# CT (feature 2): tope de Síntomas por alta, para acotar las consultas a SNOMED. No surge de ningún documento.
MAX_SINTOMAS_ALTA = 50
# Largo mínimo de consulta del contrato SNOMED (integraciones.md §4).
_LARGO_MINIMO_TERMINO = 3

# Límites de las columnas (usuarios.models.Persona): PostgreSQL los exige. El tope de tecleo de 8 dígitos del
# DNI es del frontend (instrucción del usuario del 2026-12-12); el servicio conserva solo dígitos y este máximo.
_CAMPOS_TEXTO = (
    ("dni", "El DNI", 20),
    ("nombre", "El nombre", 150),
    ("apellido", "El apellido", 150),
    ("telefono", "El teléfono", 30),
    ("resumen_historia_clinica", "El resumen de historia clínica", None),
)


# ---------------------------------------------------------------------------------------------------------------
# Feature 3 (CDSS y P-19): Patología sospechada del alta. D-10, D-23, CA-01, S22, O20, V01 p.4–6.
# ---------------------------------------------------------------------------------------------------------------
# Estados de la sugerencia. P-19 sigue abierto; D-31 (2026-12-04): una o varias coincidencias permiten el alta y
# se autoincluyen todas; ninguna o «no compatible» conserva el bloqueo provisorio.
ESTADO_UNA = "una"
ESTADO_VARIAS = "varias"
ESTADO_SIN_COINCIDENCIAS = "sin_coincidencias"
ESTADO_NO_COMPATIBLE = "no_compatible"

# CT: mensajes propios del core. No se reenvía el `mensaje` del CDSS (texto de un tercero, GenLab P17).
MENSAJES_CDSS = {
    ESTADO_UNA: "El sistema sugiere una patología a partir de los síntomas ingresados. Es presuntiva: no es un "
                "diagnóstico definitivo.",
    ESTADO_VARIAS: "El sistema incluirá automáticamente todas las patologías que coinciden con el catálogo clínico y "
                   "el CDSS. Son presuntivas: no son un diagnóstico definitivo.",
    ESTADO_SIN_COINCIDENCIAS: "El sistema no encontró una patología del catálogo para los síntomas ingresados. No se "
                              "puede dar el alta.",
    ESTADO_NO_COMPATIBLE: "Los síntomas ingresados no son compatibles con patologías lisosomales. No se puede dar el "
                          "alta.",
}

# CT: `Patologia` no tiene columna de código del CDSS (el modelo físico v1.3 no la prevé). El CDSS informa un código
# (p. ej. FABRY) y, a veces, un nombre; se los relaciona con `Patologia.nombre` sin tildes ni mayúsculas. Alias
# para el código que no aparece dentro del nombre de la Patología (D-01: «Mucopolisacaridosis I»).
_ALIAS_CODIGO_CDSS = {"mps1": "mucopolisacaridosis i"}


class SugerenciaPaciente(NamedTuple):
    """Resultado de consultar al CDSS por los Síntomas de un alta. `patologias` son `Patologia` locales."""

    estado: str
    patologias: list
    simulado: bool = False

    @property
    def puede_continuar(self) -> bool:
        return self.estado in (ESTADO_UNA, ESTADO_VARIAS)


def _normalizar(texto) -> str:
    """Minúsculas, sin tildes y solo letras y dígitos separados por un espacio."""
    sin_tildes = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    return " ".join(re.findall(r"[a-z0-9]+", sin_tildes.casefold()))


def _patologia_local(sugerida, catalogo):
    """Devuelve la única Patologia local que corresponde a la sugerida por el CDSS, o None.

    `catalogo` es una lista de pares (Patologia, nombre normalizado). Si hay más de una candidata no se elige
    ninguna: no se adivina entre Patologías.
    """
    codigo = _normalizar(getattr(sugerida, "codigo", None))
    nombres = {n for n in (_normalizar(getattr(sugerida, "nombre", None)), _ALIAS_CODIGO_CDSS.get(codigo)) if n}
    exactas = [p for p, n in catalogo if n in nombres]
    if exactas:
        return exactas[0] if len(exactas) == 1 else None
    if len(codigo) >= 3:
        palabra = f" {codigo} "
        por_codigo = [p for p, n in catalogo if palabra in f" {n} "]
        if len(por_codigo) == 1:
            return por_codigo[0]
    return None


def _patologias_que_cumplen_v01(sctids, patologias) -> list:
    """D-23/D-31: una Patología cumple con su Cardinal o dos Secundarios propios seleccionados.

    Los Secundarios no se suman entre Patologías. No se exige exactamente un Cardinal al catálogo: una Patología
    configurada solo con Secundarios también puede cumplir V01.
    """
    from estudios.estados import TipoSintoma
    from estudios.models import SeCaracteriza

    seleccionados = {str(s) for s in sctids}
    relaciones = SeCaracteriza.objects.filter(id_patologia__in=patologias).values_list(
        "id_patologia_id", "id_sintoma_id", "tipo",
    )
    cardinales = {}
    secundarios = {}
    for id_patologia, sctid, tipo in relaciones:
        if sctid not in seleccionados:
            continue
        if tipo == TipoSintoma.CARDINAL:
            cardinales.setdefault(id_patologia, set()).add(sctid)
        elif tipo == TipoSintoma.SECUNDARIO:
            secundarios.setdefault(id_patologia, set()).add(sctid)
    return [
        patologia for patologia in patologias
        if cardinales.get(patologia.pk) or len(secundarios.get(patologia.pk, ())) >= 2
    ]


def _sugerencia_cdss(sctids, cliente=None) -> SugerenciaPaciente:
    """D-31: devuelve la intersección V01 local ∩ CDSS ∩ las cinco Patologías de D-01.

    El CDSS sigue siendo el origen externo de la sospecha (D-10), pero una sugerencia no basta: también debe cumplir
    V01 con `se_caracteriza`. Los errores 503/502 se propagan; una intersección vacía conserva el bloqueo provisorio
    de P-19. No se ignora un «no compatible» del CDSS aunque V01 se cumpla con dos Secundarios.
    """
    from estudios.models import Patologia
    from estudios.services import _CODIGOS_APIGEN, _normalizar_patologia
    from integraciones import obtener_cliente

    respuesta = (cliente or obtener_cliente("cdss")).sugerir_patologias([str(s) for s in sctids])
    simulado = bool(getattr(respuesta, "simulado", False))
    if not respuesta.compatible:
        return SugerenciaPaciente(ESTADO_NO_COMPATIBLE, [], simulado)

    # D-01 es una whitelist del core, no una suposición basada en que la semilla solo tenga cinco filas.
    catalogo = [
        (p, _normalizar(p.nombre)) for p in Patologia.objects.all().order_by("nombre")
        if _normalizar_patologia(p.nombre) in _CODIGOS_APIGEN
    ]
    sugeridas = []
    for sugerida in respuesta.patologias or []:
        local = _patologia_local(sugerida, catalogo)
        if local is not None and local not in sugeridas:
            sugeridas.append(local)
    locales = _patologias_que_cumplen_v01(sctids, sugeridas)
    if not locales:
        return SugerenciaPaciente(ESTADO_SIN_COINCIDENCIAS, [], simulado)
    return SugerenciaPaciente(ESTADO_UNA if len(locales) == 1 else ESTADO_VARIAS, locales, simulado)


def sugerir_patologias_paciente(*, actor, datos, cliente_cdss=None) -> SugerenciaPaciente:
    """Vista previa de la Patología sospechada para los Síntomas elegidos en el alta (feature 3).

    No escribe nada. Solo Médico tratante (403). Sin Síntomas: 422 (la sospecha familiar asintomática no consulta al
    CDSS, P-01 provisorio). La respuesta nunca es el origen definitivo: el alta vuelve a consultar al CDSS.
    """
    requiere_rol(actor, MEDICO_TRATANTE)
    sintomas = _sintomas_validados(datos)
    if not sintomas:
        mensaje = "Ingresá al menos un síntoma para consultar la patología sospechada."
        raise DatosInvalidos(mensaje, campos={"sintomas": mensaje})
    return _sugerencia_cdss([s.sctid for s in sintomas], cliente=cliente_cdss)


def sugerir_patologias_y_genes_paciente(*, actor, datos, cliente_cdss=None, cliente_apigen=None):
    """Vista previa de Patologías, sin escribir ni consultar Apigen.

    El nombre se conserva por compatibilidad interna: los Genes se obtienen después, en Alta Estudio.
    """
    sugerencia = sugerir_patologias_paciente(actor=actor, datos=datos, cliente_cdss=cliente_cdss)
    from estudios.services import GenesPorPatologiaResultado
    return sugerencia, GenesPorPatologiaResultado(genes={})


def preconfiguracion_estudio(*, actor, paciente_id: int, cliente_apigen=None) -> list[dict]:
    """Precarga Patologías del Paciente y obtiene sus Genes con Apigen en Alta Estudio."""
    from estudios.models import DiagnosticoPresuntivo
    from estudios.services import genes_obligatorios_desde_apigen

    requiere_rol(actor, MEDICO_TRATANTE)
    # CT D-30/P-43: el médico que dio el alta o que ya solicitó un Estudio del Paciente. No abre el padrón general.
    paciente = Paciente.objects.filter(pk=paciente_id).filter(
        Q(id_medico_alta=actor) | Q(estudio__id_usuario=actor)
    ).distinct().first()
    if paciente is None:
        raise RecursoNoEncontrado("Paciente no encontrado.")
    diagnosticos = list(
        DiagnosticoPresuntivo.objects.filter(id_paciente=paciente)
        .select_related("id_patologia").order_by("id_patologia_id")
    )
    if not diagnosticos:
        return []
    genes = genes_obligatorios_desde_apigen(
        actor=actor, patologias=[d.id_patologia for d in diagnosticos], cliente=cliente_apigen,
    )
    return [
        {
            "id_patologia": d.id_patologia_id,
            "nombre": d.id_patologia.nombre,
            "genes_obligatorios": sorted(genes.genes[d.id_patologia_id]),
        }
        for d in diagnosticos
    ]


def _patologias_elegidas(datos, sugerencia: SugerenciaPaciente) -> list:
    """Autoincluye las coincidencias CDSS y suma Patologías manuales de D-01, sin duplicados."""
    from estudios.models import Patologia
    from estudios.services import _CODIGOS_APIGEN, _normalizar_patologia

    sugeridas = {p.pk: p for p in sugerencia.patologias}
    pedidas = list(dict.fromkeys(getattr(datos, "patologias", None) or []))
    if not pedidas:
        return list(sugerencia.patologias)
    manuales = {p.pk: p for p in Patologia.objects.filter(pk__in=pedidas)}
    if len(manuales) != len(pedidas):
        raise ErrorDeDominio("Una o más patologías no existen.")
    if any(_normalizar_patologia(p.nombre) not in _CODIGOS_APIGEN for p in manuales.values()):
        raise ErrorDeDominio("Una o más patologías no pertenecen al catálogo habilitado.")
    return [*sugerencia.patologias, *[manuales[i] for i in pedidas if i not in sugeridas]]


def pacientes_visibles(actor):
    """Pacientes que el actor puede consultar (criterio técnico provisorio, 2026-11-25).

    - Administrativo: todos, porque tramita presupuestos, autorizaciones y turnos de cualquier Paciente (CT).
    - Médico tratante: Pacientes con al menos un Estudio que él solicitó o cuyo `id_medico_alta` sea el actor (D-32).
      Incluye Pacientes propios recién creados sin Estudio para buscarlos por nombre/apellido en Alta Estudio.
      No abre Pacientes ajenos ni resuelve el alcance amplio de D-15/P-43.
    - Resto de los roles: sin acceso al padrón (403).
    """
    requiere_rol(actor, ADMINISTRATIVO, MEDICO_TRATANTE)
    queryset = Paciente.objects.select_related("id_usuario__id_persona")
    if actor.id_rol.nombre == MEDICO_TRATANTE:
        queryset = queryset.filter(Q(id_medico_alta=actor) | Q(estudio__id_usuario=actor)).distinct()
    return queryset


def obtener_paciente(actor, paciente_id: int):
    """Detalle de un Paciente visible para el actor; 404 si no existe o no le corresponde."""
    paciente = pacientes_visibles(actor).filter(id_paciente=paciente_id).first()
    if paciente is None:
        raise RecursoNoEncontrado("Paciente no encontrado.")
    return paciente


def obtener_pacientes(actor, buscar: str = None):
    queryset = pacientes_visibles(actor).order_by("id_usuario__id_persona__apellido", "id_usuario__id_persona__nombre")
    termino = " ".join((buscar or "").split())
    if termino:
        # D-32: admite DNI, nombre, apellido o ambos en el orden «nombre apellido», siempre dentro del alcance propio.
        queryset = queryset.annotate(
            nombre_completo=Concat(
                "id_usuario__id_persona__nombre", Value(" "), "id_usuario__id_persona__apellido",
            )
        ).filter(
            Q(id_usuario__id_persona__dni__icontains=termino)
            | Q(id_usuario__id_persona__nombre__icontains=termino)
            | Q(id_usuario__id_persona__apellido__icontains=termino)
            | Q(nombre_completo__icontains=termino)
        )
    return queryset


def _valores_obligatorios(datos) -> dict:
    """ESC-36 / V01 p.8: sin los datos obligatorios no se registra al Paciente.

    Junta el error de cada campo inválido en `campos` (clave: campo del payload) y lo levanta de una sola vez:
    el `detail` en texto los nombra a todos y la SPA muestra cada mensaje junto a su campo.
    """
    valores = {}
    errores: dict[str, str] = {}
    for campo, etiqueta, maximo in _CAMPOS_TEXTO:
        valor = (getattr(datos, campo, None) or "").strip()
        if not valor:
            errores[campo] = f"{etiqueta} es obligatorio."
        elif maximo and len(valor) > maximo:
            errores[campo] = f"{etiqueta} admite hasta {maximo} caracteres."
        else:
            valores[campo] = valor
    # CT: formato del DNI no documentado; solo dígitos (queda como login, ver dar_alta_paciente).
    dni = valores.get("dni")
    if dni is not None and "dni" not in errores and not dni.isdigit():
        errores["dni"] = "El DNI debe contener solo números, sin puntos."

    # CT: Persona.correo admite nulo, pero para el Paciente es el canal de credenciales (ESC-03 ep. 13, P-30).
    email = normalizar_email(getattr(datos, "email", None))
    if not email:
        errores["email"] = "El email es obligatorio."
    elif len(email) > 254:
        errores["email"] = "El email admite hasta 254 caracteres."
    else:
        try:
            validar_formato_email(email)
        except ValidationError:
            errores["email"] = "Formato de email inválido."
        else:
            valores["email"] = email

    nacimiento = getattr(datos, "fecha_nacimiento", None)
    if nacimiento is None:
        errores["fecha_nacimiento"] = "La fecha de nacimiento es obligatoria."
    elif nacimiento > timezone.localdate():
        errores["fecha_nacimiento"] = "La fecha de nacimiento no puede ser futura."
    else:
        valores["fecha_nacimiento"] = nacimiento

    tipo = (getattr(datos, "tipo_sospecha", None) or "").strip()
    if not tipo:
        errores["tipo_sospecha"] = "El tipo de sospecha es obligatorio."
    elif tipo not in TIPOS_SOSPECHA:
        errores["tipo_sospecha"] = "El tipo de sospecha debe ser Clínica o Familiar."
    else:
        valores["tipo_sospecha"] = tipo

    if errores:
        raise DatosInvalidos("; ".join(errores.values()), campos=errores)
    return valores


def _sintomas_validados(datos) -> list:
    """Feature 2 (S02 I12, D-09, ESC-03 ep. 3): Síntomas que el Médico eligió en el buscador de SNOMED.

    Son opcionales: este servicio no exige un mínimo. V01 (un cardinal o dos secundarios) se evalúa en
    `_patologias_que_cumplen_v01` (D-31) y solo cuando hay Síntomas; sin ellos solo se admite la sospecha familiar (P-01, feature 6: `_es_sospecha_familiar_asintomatica`). Se descartan los repetidos (gana el primero). Cada `sctid` es texto numérico (integraciones.md §4).
    Devuelve una lista de objetos con `sctid` y `termino_preferido`.
    """
    def _invalido(mensaje):
        return DatosInvalidos(mensaje, campos={"sintomas": mensaje})

    vistos = {}
    for sintoma in getattr(datos, "sintomas", None) or []:
        sctid = (getattr(sintoma, "sctid", None) or "").strip()
        termino = (getattr(sintoma, "termino_preferido", None) or "").strip()
        if not sctid:
            raise _invalido("Cada síntoma debe tener su código SNOMED.")
        if not (sctid.isascii() and sctid.isdigit()) or len(sctid) > 50:
            raise _invalido("El código SNOMED de un síntoma no es válido.")
        if len(termino) > 255:
            raise _invalido("El término de un síntoma admite hasta 255 caracteres.")
        vistos.setdefault(sctid, SimpleNamespace(sctid=sctid, termino_preferido=termino))
    if len(vistos) > MAX_SINTOMAS_ALTA:
        raise _invalido(f"Se admiten hasta {MAX_SINTOMAS_ALTA} síntomas por alta.")
    return list(vistos.values())


def _es_sospecha_familiar_asintomatica(tipo_sospecha, sintomas) -> bool:
    """Feature 6 (P-01, ESC-38): sospecha familiar sin Síntomas. Única excepción provisoria a la exigencia de Síntomas.

    Criterio provisorio del usuario (2026-11-28; del proyecto, no del PO; P-01 y P-19 siguen abiertos). Con esta
    combinación el alta solo conserva los datos del caso (O21, O46): no exige V01, no consulta al CDSS ni a Apigen y
    no crea Diagnóstico presuntivo (D-10: la Patología nunca se escribe a mano). La excepción NO alcanza a:
    - la sospecha Clínica sin Síntomas (ESC-37, D-31: 422);
    - la sospecha Familiar con Síntomas, que sigue la regla general V01 ∩ CDSS ∩ D-01 (D-31);
    - un Paciente existente, que se selecciona sin revalidar nada.
    """
    return tipo_sospecha == TIPO_SOSPECHA_FAMILIAR and not sintomas


def _asegurar_sintomas_en_catalogo(sintomas, cliente=None) -> None:
    """P-33 (decisión del usuario, 2026-11-22 y 2026-11-25): el Síntoma usa el SCTID de SNOMED.

    Los que ya están en el catálogo local no se consultan. Cada SCTID que falta se vuelve a buscar en SNOMED por su
    término y solo se registra si SNOMED devuelve ese mismo SCTID; se guardan el término preferido y la publicación
    que informa SNOMED, no los del cliente. Se reutiliza la regla del catálogo del Gerente (estudios.services).
    Se llama antes de abrir la transacción del alta: si SNOMED no responde (503) no se crea nada.
    """
    if not sintomas:
        return
    from estudios.models import Sintoma
    from estudios.services import _registrar_sintomas_snomed

    existentes = set(Sintoma.objects.filter(pk__in=[s.sctid for s in sintomas]).values_list("pk", flat=True))
    faltantes = [s for s in sintomas if s.sctid not in existentes]
    for sintoma in faltantes:
        if len(sintoma.termino_preferido) < _LARGO_MINIMO_TERMINO:
            raise DatosInvalidos("Cada síntoma nuevo debe incluir su término de SNOMED.")
    if faltantes:
        _registrar_sintomas_snomed(sintomas, [s.sctid for s in faltantes], cliente=cliente)


# ---------------------------------------------------------------- Feature 9: credenciales iniciales por correo
ASUNTO_CREDENCIALES = "Credenciales iniciales de GenomIT"


def _clave_credenciales(usuario) -> str:
    """Clave de idempotencia del aviso (GenLab §13.5): una por cuenta del Paciente. El alta crea la cuenta una sola
    vez, así que un reintento del mismo envío no duplica el correo."""
    return f"credenciales-paciente-{usuario.pk}"


from notificaciones.catalogo import NOTA_TUTOR as MENSAJE_COPIA_TUTOR  # noqa: E402  (un solo texto, D-50)


def _mensaje_credenciales(usuario, password: str, con_tutor: bool = False) -> str:
    """Texto del correo (ESC-03 ep. 13, ESC-05 ep. 1–4): login, contraseña inicial y cambio obligatorio.

    Feature 10: con `con_tutor`, una línea final aclara que el Tutor recibe la misma copia (S04, P-29 provisorio).
    """
    mensaje = (
        f"Hola {usuario.id_persona.nombre}:\n\n"
        f"Tu usuario para ingresar a GenomIT es tu DNI: {usuario.login}.\n"
        f"Tu contraseña inicial es: {password}.\n\n"
        "Ingresá a la plataforma y cambiá la contraseña en tu primer acceso. Después de cambiarla, "
        "vas a poder acceder a tu perfil. Por seguridad, no compartas este correo."
    )
    return f"{mensaje}\n\n{MENSAJE_COPIA_TUTOR}" if con_tutor else mensaje


def _enviar_credenciales_iniciales(usuario, password: str, correos_en_copia=()) -> bool:
    """Envía las credenciales iniciales del Paciente por correo (V01 p.11, ESC-03 ep. 13; solo correo, P-30).

    Se invoca con `transaction.on_commit` desde `dar_alta_paciente`. Devuelve True si el módulo de avisos aceptó el
    pedido («aceptado» no es «entregado», GenLab §13). Criterios técnicos (plan-credenciales-iniciales.md):
    - Sin Estudio: `avisar(estudio=None)`; el `Aviso` local queda con `id_estudio` nulo (ajuste 13).
    - La contraseña solo viaja en el cuerpo del correo: no se guarda en `Aviso` ni se escribe en el log.
    - Una falla del envío, esperada (`avisar` devuelve False) o inesperada (cualquier excepción), no revierte el
      alta ya confirmada ni convierte la respuesta en un error: se registra en el log con el id de la cuenta y la
      clase del error. Reenvío: plan-reenvio-credenciales.md.
    - Feature 10 (plan-tutor.md): `correos_en_copia` lleva el correo del Tutor del Paciente menor. Va en el mismo
      pedido, con la misma clave, y no crea otro `Aviso`. El log no registra ese correo.
    """
    from notificaciones.services import EVENTO_CREDENCIALES, avisar
    try:
        aceptado = avisar(
            evento=EVENTO_CREDENCIALES,
            usuarios=[usuario],
            asunto=ASUNTO_CREDENCIALES,
            mensaje=_mensaje_credenciales(usuario, password, con_tutor=bool(correos_en_copia)),
            clave=_clave_credenciales(usuario),
            estudio=None,
            correos_adicionales=correos_en_copia,
            guardar_contenido=False,            # lleva la contraseña inicial: no se guarda ni se reintenta
        )
    except Exception as exc:  # noqa: BLE001 — el alta ya se confirmó; ningún error del envío debe revertirla.
        logger.error("Falló el envío de las credenciales iniciales de la cuenta %s (error=%s).",
                     usuario.pk, exc.__class__.__name__)
        return False
    if not aceptado:
        logger.warning("Las credenciales iniciales de la cuenta %s no se enviaron: el Paciente no puede ingresar "
                       "hasta recibirlas.", usuario.pk)
    return aceptado


def dar_alta_paciente(*, actor, datos, cliente_snomed=None, cliente_cdss=None, cliente_apigen=None,
                      cliente_familiograma=None):
    """Alta de Paciente por el Médico tratante (V01 p.1–2, S02 I1, ESC-03, ESC-35, ESC-36).

    Fase 06, features 1 a 10; V01 según D-31.

    Crea Persona + Usuario (rol Paciente) + Paciente + Síntomas presentados en una sola transacción.
    - Solo Médico tratante (403 para el resto).
    - Datos obligatorios faltantes o inválidos: 422 (DatosInvalidos), sin registrar nada (ESC-36).
    - Si el DNI ya corresponde a un Paciente, se lo selecciona sin duplicarlo (06-pacientes §1, maqueta, decisión
      del usuario del 2026-11-28): no se crea nada y no se modifican sus datos ni su cuenta ni sus síntomas. Los
      datos enviados (resumen, tipo de sospecha, síntomas, etc.) se ignoran. El llamador devuelve solo su
      identificación. P-43 y la privacidad (zona 25) siguen abiertas: el Paciente puede ser de otro Médico.
    - Un DNI de una persona que no es Paciente, o un correo o login que ya usa otra persona o cuenta: 409
      (ConflictoDeDominio) con un mensaje único, sin datos del existente.
    - CT (decisión del usuario, 2026-11-28): el `login` del Paciente es su DNI.
    - La contraseña inicial es aleatoria y `debe_cambiar_contrasena=True` (ESC-05). Solo se guarda hasheada.
    - Feature 9 (plans/features/pacientes/plan-credenciales-iniciales.md; V01 p.11–12, ESC-03 ep. 13, P-30): después
      del commit, `_enviar_credenciales_iniciales` manda el login (DNI) y la contraseña inicial al correo del Paciente,
      sin Estudio (`avisar(estudio=None)`). Si el envío falla, el alta no se revierte (CT): queda en el log, sin la
      contraseña, y como `Aviso` fallido sin contenido (CT 2026-12-09); un reenvío exitoso lo marca reemplazado. El Paciente existente no recibe credenciales nuevas. `contrasena_inicial`
      se devuelve en `ResultadoAlta` solo para los tests del servicio: el controller no la expone.
    - Feature 2: los Síntomas (opcionales) se guardan como `Presentar`; los que faltan en el catálogo local se
      confirman en SNOMED antes de la transacción (`_asegurar_sintomas_en_catalogo`). SNOMED caído: 503, sin alta.

    - D-31 (D-10, D-23, CA-01, P-19 provisorio): si hay Síntomas, el servicio recalcula V01 local ∩ CDSS ∩ D-01
      **también en el alta**, sin confiar en la vista previa. Una o varias coincidencias permiten el alta y el servidor
      las autoincluye todas; ninguna o «no compatible» la bloquean (400). Todas quedan como `DiagnosticoPresuntivo`
      en la misma transacción. CDSS caído: 503, sin alta. Sin Síntomas no se consulta al CDSS (P-01 provisorio) y no
      se admite indicar Patologías (422). Con el Paciente existente no se consulta nada.

    - Features 7 y 8 (plans/features/pacientes/plan-familiograma.md): la Información familiar (opcional, O46) se
      valida antes y se guarda en la misma transacción. Después del commit se genera el Familiograma inicial
      (ESC-04, P-20 a); si el módulo falla, el alta no falla (ESC-36) y `familiograma` informa el motivo.

    D-31/V01: con sospecha Clínica se exigen Síntomas; se autoincluye la intersección V01 local ∩ CDSS ∩ D-01.
    Feature 6 (P-01 provisorio, ESC-38): la sospecha familiar asintomática (`_es_sospecha_familiar_asintomatica`) es
    la única que se registra sin Síntomas: se guardan los datos personales, el resumen, el tipo de sospecha y la
    Información familiar, sin consultar al CDSS ni a Apigen y sin Diagnóstico presuntivo. P-01/P-19/P-21/P-28/P-33
    siguen abiertos.

    Feature 10 (plans/features/pacientes/plan-tutor.md; S04, Análisis §2.2, P-29 provisorio): si el Paciente es menor
    de 18 años en la fecha del alta, `correo_tutor` es obligatorio y se guarda en el Paciente; si es mayor, enviarlo da
    422 (`pacientes/tutor.py`). Se valida solo en el alta nueva: con el Paciente existente se ignora, como los demás
    datos. Las credenciales iniciales van al Paciente y, en copia, al Tutor (CT provisorio).

    Corrección 2026-12-12: guarda la unión de Patologías sugeridas y manuales sin consultar Apigen. Los Genes se
    obtienen al preparar el Estudio. `DiagnosticoPresuntivoGen` queda solo como dato histórico.

    Devuelve ResultadoAlta(paciente, contrasena_inicial, creado, familiograma).
    """
    requiere_rol(actor, MEDICO_TRATANTE)
    valores = _valores_obligatorios(datos)
    sintomas = _sintomas_validados(datos)
    if not sintomas and getattr(datos, "patologias", None):
        # D-10: la Patología sospechada la obtiene el sistema a partir de los Síntomas; no se escribe a mano.
        mensaje = "No se puede indicar una patología sospechada sin síntomas."
        raise DatosInvalidos(mensaje, campos={"patologias": mensaje})
    dni = valores["dni"]

    from . import familia
    persona_con_dni = Persona.objects.filter(dni=dni).first()
    if persona_con_dni is not None:
        existente = (Paciente.objects.select_related("id_usuario__id_persona")
                     .filter(id_usuario__id_persona=persona_con_dni).first())
        if existente is not None:
            return ResultadoAlta(existente, None, False)
        raise ConflictoDeDominio(MENSAJE_PACIENTE_EXISTENTE)   # el DNI es de una persona que no es Paciente
    if (Persona.objects.filter(correo__iexact=valores["email"]).exists()
            or Usuario.objects.filter(login=dni).exists()):
        raise ConflictoDeDominio(MENSAJE_PACIENTE_EXISTENTE)
    # Feature 10: dato personal del alta nueva; va antes de las reglas clínicas y de las consultas externas.
    correo_tutor = tutor.correo_tutor_validado(datos, valores["fecha_nacimiento"])
    if not sintomas and not _es_sospecha_familiar_asintomatica(valores["tipo_sospecha"], sintomas):
        # V01/ESC-37 se aplica al alta nueva, nunca a la selección de un Paciente existente. La única alta sin
        # Síntomas es la sospecha familiar asintomática (feature 6, P-01 provisorio, ESC-38).
        mensaje = ("Ingresá síntomas para evaluar la sospecha clínica. Sin síntomas solo se admite la "
                   "sospecha familiar.")
        raise DatosInvalidos(mensaje, campos={"sintomas": mensaje})
    try:
        familiares = familia.validar_familiares(getattr(datos, "familiares", None))
    except DatosInvalidos as exc:
        # El motivo nombra al familiar y a su dato; la SPA lo muestra junto a la sección de Información familiar.
        raise DatosInvalidos(str(exc), campos={"familiares": str(exc)}) from exc

    rol = Rol.objects.filter(nombre=PACIENTE).first()
    if rol is None:
        raise ErrorDeDominio("El rol Paciente no está configurado.")

    # Fuera de la transacción: las consultas HTTP (CDSS y SNOMED) no deben sostener una transacción abierta. El CDSS
    # va primero porque solo lee: si bloquea el alta (P-19) no se registra ningún Síntoma nuevo en el catálogo.
    patologias = []
    if sintomas:
        sugerencia = _sugerencia_cdss([s.sctid for s in sintomas], cliente=cliente_cdss)
        if not sugerencia.puede_continuar:
            raise ErrorDeDominio(MENSAJES_CDSS[sugerencia.estado])
        patologias = _patologias_elegidas(datos, sugerencia)
    familia.asegurar_sintomas_familiares(familiares, cliente_snomed, adicionales=sintomas)
    _asegurar_sintomas_en_catalogo(sintomas, cliente=cliente_snomed)

    from estudios.models import DiagnosticoPresuntivo, Presentar

    password = secrets.token_urlsafe(12)
    try:
        with transaction.atomic():
            persona = Persona.objects.create(
                nombre=valores["nombre"], apellido=valores["apellido"], dni=dni,
                correo=valores["email"], telefono=valores["telefono"],
            )
            usuario = Usuario.objects.create_user(
                login=dni, password=password, id_rol=rol, id_persona=persona, debe_cambiar_contrasena=True,
            )
            paciente = Paciente.objects.create(
                id_usuario=usuario, id_medico_alta=actor, fecha_nacimiento=valores["fecha_nacimiento"],
                resumen_historia_clinica=valores["resumen_historia_clinica"], tipo_sospecha=valores["tipo_sospecha"],
                correo_tutor=correo_tutor,
            )
            Presentar.objects.bulk_create([
                Presentar(id_paciente=paciente, id_sintoma_id=s.sctid) for s in sintomas
            ])
            familia.registrar_en_alta(paciente, familiares)
            DiagnosticoPresuntivo.objects.bulk_create([
                DiagnosticoPresuntivo(id_paciente=paciente, id_patologia=p) for p in patologias
            ])
    except IntegrityError:
        # Carrera entre dos altas con el mismo DNI o correo: el rollback ya dejó la base intacta.
        raise ConflictoDeDominio(MENSAJE_PACIENTE_EXISTENTE)

    # Feature 9 (ESC-03 ep. 13, ESC-05): el aviso sale solo después del commit. Si la transacción se revierte, el
    # callback no llega a registrarse y no se envía nada.
    # Feature 10: el Tutor del Paciente menor recibe la misma copia (pacientes/tutor.py).
    copia = [correo_tutor] if correo_tutor else []
    transaction.on_commit(lambda: _enviar_credenciales_iniciales(usuario, password, copia))

    generacion = familia.generar_familiograma(paciente.pk, cliente=cliente_familiograma) if familiares else None
    return ResultadoAlta(paciente, password, True, generacion)
