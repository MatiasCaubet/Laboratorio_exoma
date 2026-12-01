import secrets
from collections import namedtuple
from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from config.errores import ConflictoDeDominio, DatosInvalidos, ErrorDeDominio, RecursoNoEncontrado
from usuarios.models import Persona, Rol, Usuario
from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE
from usuarios.services import normalizar_email, requiere_rol, validar_formato_email

from .models import Paciente

# O21, V01 p.7: el tipo de sospecha es clínica o familiar y es obligatorio. CT (decisión del usuario, 2026-11-28):
# sigue siendo CharField en la base y se valida acá y no con TextChoices (sin migración).
TIPOS_SOSPECHA = ("Clínica", "Familiar")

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

# Límites de las columnas (usuarios.models.Persona): PostgreSQL los exige.
_CAMPOS_TEXTO = (
    ("dni", "El DNI", 20),
    ("nombre", "El nombre", 150),
    ("apellido", "El apellido", 150),
    ("telefono", "El teléfono", 30),
    ("resumen_historia_clinica", "El resumen de historia clínica", None),
)


def pacientes_visibles(actor):
    """Pacientes que el actor puede consultar (criterio técnico provisorio, 2026-11-25).

    - Administrativo: todos, porque tramita presupuestos, autorizaciones y turnos de cualquier Paciente (CT).
    - Médico tratante: solo los Pacientes con al menos un Estudio que él solicitó. Toma como antecedente D-26;
      no resuelve el alcance amplio de D-15 («Estudios de mis pacientes»), que sigue abierto. Tampoco cubre al
      Paciente sin Estudio, porque el modelo no registra quién lo dio de alta (Modelo conceptual v1.1 C11).
    - Resto de los roles: sin acceso al padrón (403).
    """
    requiere_rol(actor, ADMINISTRATIVO, MEDICO_TRATANTE)
    queryset = Paciente.objects.select_related("id_usuario__id_persona")
    if actor.id_rol.nombre == MEDICO_TRATANTE:
        queryset = queryset.filter(estudio__id_usuario=actor).distinct()
    return queryset


def obtener_paciente(actor, paciente_id: int):
    """Detalle de un Paciente visible para el actor; 404 si no existe o no le corresponde."""
    paciente = pacientes_visibles(actor).filter(id_paciente=paciente_id).first()
    if paciente is None:
        raise RecursoNoEncontrado("Paciente no encontrado.")
    return paciente


def obtener_pacientes(actor, buscar: str = None):
    queryset = pacientes_visibles(actor).order_by("id_usuario__id_persona__apellido", "id_usuario__id_persona__nombre")
    if buscar:
        queryset = queryset.filter(
            Q(id_usuario__id_persona__dni__icontains=buscar)
            | Q(id_usuario__id_persona__nombre__icontains=buscar)
            | Q(id_usuario__id_persona__apellido__icontains=buscar)
        )
    return queryset


def _valores_obligatorios(datos) -> dict:
    """ESC-36 / V01 p.8: sin los datos obligatorios no se registra al Paciente. Cada falta se nombra en el `detail`."""
    valores = {}
    for campo, etiqueta, maximo in _CAMPOS_TEXTO:
        valor = (getattr(datos, campo, None) or "").strip()
        if not valor:
            raise DatosInvalidos(f"{etiqueta} es obligatorio.")
        if maximo and len(valor) > maximo:
            raise DatosInvalidos(f"{etiqueta} admite hasta {maximo} caracteres.")
        valores[campo] = valor
    # CT: formato del DNI no documentado; solo dígitos (queda como login, ver dar_alta_paciente).
    if not valores["dni"].isdigit():
        raise DatosInvalidos("El DNI debe contener solo números, sin puntos.")

    # CT: Persona.correo admite nulo, pero para el Paciente es el canal de credenciales (ESC-03 ep. 13, P-30).
    email = normalizar_email(getattr(datos, "email", None))
    if not email:
        raise DatosInvalidos("El email es obligatorio.")
    try:
        validar_formato_email(email)
    except ValidationError:
        raise DatosInvalidos("Formato de email inválido.")
    if len(email) > 254:
        raise DatosInvalidos("El email admite hasta 254 caracteres.")
    valores["email"] = email

    nacimiento = getattr(datos, "fecha_nacimiento", None)
    if nacimiento is None:
        raise DatosInvalidos("La fecha de nacimiento es obligatoria.")
    if nacimiento > timezone.localdate():
        raise DatosInvalidos("La fecha de nacimiento no puede ser futura.")
    valores["fecha_nacimiento"] = nacimiento

    tipo = (getattr(datos, "tipo_sospecha", None) or "").strip()
    if not tipo:
        raise DatosInvalidos("El tipo de sospecha es obligatorio.")
    if tipo not in TIPOS_SOSPECHA:
        raise DatosInvalidos("El tipo de sospecha debe ser Clínica o Familiar.")
    valores["tipo_sospecha"] = tipo
    return valores


def _sintomas_validados(datos) -> list:
    """Feature 2 (S02 I12, D-09, ESC-03 ep. 3): Síntomas que el Médico eligió en el buscador de SNOMED.

    Son opcionales: este servicio no exige un mínimo, porque V01 (un cardinal o dos secundarios) y P-01 son de la
    feature 5. Se descartan los repetidos (gana el primero). Cada `sctid` es texto numérico (integraciones.md §4).
    Devuelve una lista de objetos con `sctid` y `termino_preferido`.
    """
    vistos = {}
    for sintoma in getattr(datos, "sintomas", None) or []:
        sctid = (getattr(sintoma, "sctid", None) or "").strip()
        termino = (getattr(sintoma, "termino_preferido", None) or "").strip()
        if not sctid:
            raise DatosInvalidos("Cada síntoma debe tener su código SNOMED.")
        if not (sctid.isascii() and sctid.isdigit()) or len(sctid) > 50:
            raise DatosInvalidos("El código SNOMED de un síntoma no es válido.")
        if len(termino) > 255:
            raise DatosInvalidos("El término de un síntoma admite hasta 255 caracteres.")
        vistos.setdefault(sctid, SimpleNamespace(sctid=sctid, termino_preferido=termino))
    if len(vistos) > MAX_SINTOMAS_ALTA:
        raise DatosInvalidos(f"Se admiten hasta {MAX_SINTOMAS_ALTA} síntomas por alta.")
    return list(vistos.values())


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


def dar_alta_paciente(*, actor, datos, cliente_snomed=None, cliente_familiograma=None):
    """Alta de Paciente por el Médico tratante (V01 p.1–2, S02 I1, ESC-03, ESC-35, ESC-36). Fase 06, features 1 y 2.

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
    - La contraseña inicial es aleatoria y `debe_cambiar_contrasena=True` (ESC-05). Se devuelve solo al llamador
      para que la feature 9 la envíe por correo; no se guarda en claro, no se registra en el log y el controller no
      la expone. Hasta la feature 9 el Paciente no puede ingresar.
    - Feature 2: los Síntomas (opcionales) se guardan como `Presentar`; los que faltan en el catálogo local se
      confirman en SNOMED antes de la transacción (`_asegurar_sintomas_en_catalogo`). SNOMED caído: 503, sin alta.

    - Features 7 y 8 (plans/features/pacientes/plan-familiograma.md): la Información familiar (opcional, O46) se
      valida antes y se guarda en la misma transacción. Después del commit se genera el Familiograma inicial
      (ESC-04, P-20 a); si el módulo falla, el alta no falla (ESC-36) y `familiograma` informa el motivo.

    Pendientes visibles, sin resolver acá: V01 (feature 5), CDSS y P-19 (feature 3), P-01 (feature 6), Tutor y P-29
    (feature 10).

    Devuelve ResultadoAlta(paciente, contrasena_inicial, creado, familiograma).
    """
    from . import familia

    requiere_rol(actor, MEDICO_TRATANTE)
    valores = _valores_obligatorios(datos)
    sintomas = _sintomas_validados(datos)
    dni = valores["dni"]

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
    familiares = familia.validar_familiares(getattr(datos, "familiares", None))

    rol = Rol.objects.filter(nombre=PACIENTE).first()
    if rol is None:
        raise ErrorDeDominio("El rol Paciente no está configurado.")

    # Fuera de la transacción: la consulta HTTP a SNOMED no debe sostener una transacción abierta.
    familia.asegurar_sintomas_familiares(familiares, cliente_snomed, adicionales=sintomas)

    from estudios.models import Presentar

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
                id_usuario=usuario, fecha_nacimiento=valores["fecha_nacimiento"],
                resumen_historia_clinica=valores["resumen_historia_clinica"], tipo_sospecha=valores["tipo_sospecha"],
            )
            Presentar.objects.bulk_create([
                Presentar(id_paciente=paciente, id_sintoma_id=s.sctid) for s in sintomas
            ])
            familia.registrar_en_alta(paciente, familiares)
    except IntegrityError:
        # Carrera entre dos altas con el mismo DNI o correo: el rollback ya dejó la base intacta.
        raise ConflictoDeDominio(MENSAJE_PACIENTE_EXISTENTE)
    generacion = familia.generar_familiograma(paciente.pk, cliente=cliente_familiograma) if familiares else None
    return ResultadoAlta(paciente, password, True, generacion)