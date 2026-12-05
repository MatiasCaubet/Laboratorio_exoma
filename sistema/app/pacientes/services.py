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

from . import queries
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
        raise DatosInvalidos("Ingresá al menos un síntoma para consultar la patología sospechada.")
    return _sugerencia_cdss([s.sctid for s in sintomas], cliente=cliente_cdss)


def sugerir_patologias_y_genes_paciente(*, actor, datos, cliente_cdss=None, cliente_apigen=None):
    """D-30: vista previa de Patologías y sus Genes obligatorios, sin escribir en la base."""
    sugerencia = sugerir_patologias_paciente(actor=actor, datos=datos, cliente_cdss=cliente_cdss)
    from estudios.services import GenesPorPatologiaResultado, genes_obligatorios_desde_apigen
    if not sugerencia.puede_continuar:
        return sugerencia, GenesPorPatologiaResultado(genes={})
    resultado = genes_obligatorios_desde_apigen(
        actor=actor, patologias=sugerencia.patologias, cliente=cliente_apigen,
    )
    return sugerencia, resultado


def preconfiguracion_estudio(*, actor, paciente_id: int) -> list[dict]:
    """D-30: lee la instantánea del Paciente sin reconsultar CDSS ni Apigen."""
    from estudios.models import DiagnosticoPresuntivo

    requiere_rol(actor, MEDICO_TRATANTE)
    # CT D-30/P-43: el médico que dio el alta o que ya solicitó un Estudio del Paciente. No abre el padrón general.
    paciente = Paciente.objects.filter(pk=paciente_id).filter(
        Q(id_medico_alta=actor) | Q(estudio__id_usuario=actor)
    ).distinct().first()
    if paciente is None:
        raise RecursoNoEncontrado("Paciente no encontrado.")
    diagnosticos = (
        DiagnosticoPresuntivo.objects.filter(id_paciente=paciente)
        .select_related("id_patologia").prefetch_related("genes__id_gen").order_by("id_patologia_id")
    )
    return [
        {
            "id_patologia": d.id_patologia_id,
            "nombre": d.id_patologia.nombre,
            "genes_obligatorios": sorted({relacion.id_gen.nombre for relacion in d.genes.all()}),
        }
        for d in diagnosticos
    ]


def _patologias_elegidas(datos, sugerencia: SugerenciaPaciente) -> list:
    """D-31: autoincluye todas las coincidencias; el navegador nunca define el conjunto.

    Una Patología explícita ajena a la intersección se rechaza para no aceptar ingreso manual como origen. Si el
    cliente omite alguna coincidencia válida, el servidor igual la incorpora.
    """
    candidatas = {p.pk: p for p in sugerencia.patologias}
    pedidas = list(dict.fromkeys(getattr(datos, "patologias", None) or []))
    if any(i not in candidatas for i in pedidas):
        raise ErrorDeDominio("La patología elegida no es una de las sugeridas por el sistema para esos síntomas.")
    return list(sugerencia.patologias)


# ---------------------------------------------------------------------------------------------------------------
# Feature 5 (V01): validación del Diagnóstico presuntivo con el catálogo propio del core.
# D-23, O17 I4–I7, O18, O19, O20 I2–I5, V01 p.9, ESC-37, ESC-51, ESC-52. Plan: plans/features/pacientes/plan-validacion-v01.md
# ---------------------------------------------------------------------------------------------------------------
# O17 I6, O19 I2: «al menos dos Síntomas secundarios». Valor documentado.
MIN_SECUNDARIOS_V01 = 2

MOTIVO_V01_CARDINAL = "cardinal"
MOTIVO_V01_SECUNDARIOS = "secundarios"
MOTIVO_V01_INSUFICIENTE = "insuficiente"
MOTIVO_V01_SIN_CATALOGO = "sin_catalogo"


class ResultadoV01(NamedTuple):
    """Evaluación de V01 para una Patología. `cumple` es verdadero con el Síntoma Cardinal o con al menos dos
    Secundarios; `motivo` dice por qué (cardinal, secundarios, insuficiente o sin_catalogo)."""

    patologia: object
    cumple: bool
    motivo: str


def _evaluar_v01(patologia, tipos: dict, presentes: set, tipo_cardinal) -> ResultadoV01:
    """Regla de V01 para una Patología, sin consultar la base (se prueba por separado).

    `tipos` es el catálogo propio de la Patología (`{sctid: tipo}`) y `presentes` los SCTID que registró el Médico.
    Solo cuentan los Síntomas que el catálogo asigna a ESTA Patología: el Cardinal de otra no sirve. Secundario es
    todo Síntoma de la Patología que no es su Cardinal (O19). Una Patología sin catálogo no puede validarse.
    """
    if not tipos:
        return ResultadoV01(patologia, False, MOTIVO_V01_SIN_CATALOGO)
    if any(tipo == tipo_cardinal and sctid in presentes for sctid, tipo in tipos.items()):
        return ResultadoV01(patologia, True, MOTIVO_V01_CARDINAL)
    secundarios = sum(1 for sctid, tipo in tipos.items() if tipo != tipo_cardinal and sctid in presentes)
    if secundarios >= MIN_SECUNDARIOS_V01:
        return ResultadoV01(patologia, True, MOTIVO_V01_SECUNDARIOS)
    return ResultadoV01(patologia, False, MOTIVO_V01_INSUFICIENTE)


def evaluar_validacion_clinica(sctids, patologias) -> list[ResultadoV01]:
    """V01 de cada Patología con el catálogo propio del core, no con el criterio del CDSS (D-23). Solo lee."""
    from estudios.estados import TipoSintoma

    presentes = {str(s) for s in sctids}
    catalogo = queries.catalogo_clinico_de(patologias)
    return [_evaluar_v01(p, catalogo.get(p.pk, {}), presentes, TipoSintoma.CARDINAL) for p in patologias]


def mensaje_v01(resultados) -> str:
    """Mensaje propio del core para las Patologías que no cumplen V01 (ESC-37). No expone el catálogo clínico."""
    sin_catalogo = [r.patologia.nombre for r in resultados if r.motivo == MOTIVO_V01_SIN_CATALOGO]
    insuficientes = [r.patologia.nombre for r in resultados if not r.cumple and r.motivo != MOTIVO_V01_SIN_CATALOGO]
    partes = []
    if insuficientes:
        partes.append(f"Los síntomas ingresados no cumplen la validación clínica de {', '.join(insuficientes)}: se "
                      "requiere su síntoma cardinal o al menos dos de sus síntomas secundarios.")
    if sin_catalogo:
        partes.append(f"{', '.join(sin_catalogo)} no tiene configurado su catálogo de síntomas cardinal y secundarios, "
                      "por lo que no se puede validar el alta.")
    return " ".join(partes)


def validar_diagnostico_presuntivo(sctids, patologias) -> None:
    """V01 p.9 / ESC-37: todas las Patologías elegidas deben cumplir; si no, 400 y no se registra nada.

    CT (criterio del proyecto, P-19 abierto): con varias Patologías elegidas, cada una debe cumplir V01, para que
    ningún Diagnóstico presuntivo guardado quede sin respaldo en los Síntomas. El Médico puede descartar la que no
    cumple.
    """
    incumplen = [r for r in evaluar_validacion_clinica(sctids, patologias) if not r.cumple]
    if incumplen:
        raise ErrorDeDominio(mensaje_v01(incumplen))


def validacion_clinica_de_sugerencia(datos, sugerencia: SugerenciaPaciente) -> dict:
    """Vista previa de V01 por Patología sugerida: `{id_patologia: {cumple_validacion, mensaje_validacion}}`.

    No escribe nada ni exige rol (el llamador ya lo exigió). Sin sugerencia utilizable no hay nada que evaluar. El alta
    vuelve a evaluar V01 en el servidor (`validar_diagnostico_presuntivo`).
    """
    if not sugerencia.puede_continuar:
        return {}
    resultados = evaluar_validacion_clinica([s.sctid for s in _sintomas_validados(datos)], sugerencia.patologias)
    return {
        r.patologia.pk: {"cumple_validacion": r.cumple, "mensaje_validacion": None if r.cumple else mensaje_v01([r])}
        for r in resultados
    }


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

    Son opcionales: este servicio no exige un mínimo. V01 (un cardinal o dos secundarios) se evalúa en
    `validar_diagnostico_presuntivo` (feature 5) y solo cuando hay Síntomas; qué hacer sin ellos es P-01 (feature 6). Se descartan los repetidos (gana el primero). Cada `sctid` es texto numérico (integraciones.md §4).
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


def dar_alta_paciente(*, actor, datos, cliente_snomed=None, cliente_cdss=None, cliente_apigen=None,
                      cliente_familiograma=None):
    """Alta de Paciente por el Médico tratante (V01 p.1–2 y 9, S02 I1, ESC-03, ESC-35, ESC-36, ESC-37). Fase 06, features 1 a 3 y 5.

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

    - D-31 (D-10, D-23, CA-01, P-19 provisorio): si hay Síntomas, el servicio recalcula V01 local ∩ CDSS ∩ D-01
      **también en el alta**, sin confiar en la vista previa. Una o varias coincidencias permiten el alta y el servidor
      las autoincluye todas; ninguna o «no compatible» la bloquean (400). Todas quedan como `DiagnosticoPresuntivo`
      en la misma transacción. CDSS caído: 503, sin alta. Sin Síntomas no se consulta al CDSS (P-01 provisorio) y no
      se admite indicar Patologías (422). Con el Paciente existente no se consulta nada.

    - Features 7 y 8 (plans/features/pacientes/plan-familiograma.md): la Información familiar (opcional, O46) se
      valida antes y se guarda en la misma transacción. Después del commit se genera el Familiograma inicial
      (ESC-04, P-20 a); si el módulo falla, el alta no falla (ESC-36) y `familiograma` informa el motivo.

    D-31/V01: con sospecha Clínica se exigen Síntomas; se autoincluye la intersección V01 local ∩ CDSS ∩ D-01.
    La sospecha familiar asintomática conserva la exención provisoria de P-01. P-19/P-21/P-28/P-33 siguen abiertos.

    D-30: las Patologías incluidas también tienen sus Genes obligatorios obtenidos con Apigen y persistidos como
    instantánea del Diagnóstico presuntivo para precargar futuros Estudios.

    Devuelve ResultadoAlta(paciente, contrasena_inicial, creado, familiograma).
    """
    requiere_rol(actor, MEDICO_TRATANTE)
    valores = _valores_obligatorios(datos)
    sintomas = _sintomas_validados(datos)
    if not sintomas and getattr(datos, "patologias", None):
        # D-10: la Patología sospechada la obtiene el sistema a partir de los Síntomas; no se escribe a mano.
        raise DatosInvalidos("No se puede indicar una patología sospechada sin síntomas.")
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
    if not sintomas and valores["tipo_sospecha"] == "Clínica":
        # V01/ESC-37 se aplica al alta nueva, nunca a la selección de un Paciente existente.
        raise DatosInvalidos("Ingresá síntomas para evaluar la sospecha clínica.")
    familiares = familia.validar_familiares(getattr(datos, "familiares", None))

    rol = Rol.objects.filter(nombre=PACIENTE).first()
    if rol is None:
        raise ErrorDeDominio("El rol Paciente no está configurado.")

    # Fuera de la transacción: las consultas HTTP (CDSS y SNOMED) no deben sostener una transacción abierta. El CDSS
    # va primero porque solo lee: si bloquea el alta (P-19) no se registra ningún Síntoma nuevo en el catálogo.
    # Feature 5: CDSS y V01 van antes de cualquier confirmación de Síntomas en SNOMED (familiares incluidos), para que
    # un alta que V01 o el CDSS rechazan no llame a SNOMED ni deje Síntomas nuevos en el catálogo.
    patologias = []
    if sintomas:
        sugerencia = _sugerencia_cdss([s.sctid for s in sintomas], cliente=cliente_cdss)
        if not sugerencia.puede_continuar:
            raise ErrorDeDominio(MENSAJES_CDSS[sugerencia.estado])
        patologias = _patologias_elegidas(datos, sugerencia)
        validar_diagnostico_presuntivo([s.sctid for s in sintomas], patologias)
    familia.asegurar_sintomas_familiares(familiares, cliente_snomed, adicionales=sintomas)
    genes_obligatorios = {}
    if patologias:
        # D-30: la llamada externa se hace antes de abrir la transacción; si Apigen falla no se crea nada.
        from estudios.services import genes_obligatorios_desde_apigen
        resultado_apigen = genes_obligatorios_desde_apigen(
            actor=actor, patologias=patologias, cliente=cliente_apigen,
        )
        genes_obligatorios = resultado_apigen.genes
    _asegurar_sintomas_en_catalogo(sintomas, cliente=cliente_snomed)

    from estudios.models import DiagnosticoPresuntivo, DiagnosticoPresuntivoGen, Presentar
    from estudios.services import _registrar_genes_en_catalogo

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
            )
            Presentar.objects.bulk_create([
                Presentar(id_paciente=paciente, id_sintoma_id=s.sctid) for s in sintomas
            ])
            familia.registrar_en_alta(paciente, familiares)
            DiagnosticoPresuntivo.objects.bulk_create([
                DiagnosticoPresuntivo(id_paciente=paciente, id_patologia=p) for p in patologias
            ])
            for patologia in patologias:
                diagnostico = DiagnosticoPresuntivo.objects.get(id_paciente=paciente, id_patologia=patologia)
                genes = _registrar_genes_en_catalogo(patologia, genes_obligatorios[patologia.pk])
                DiagnosticoPresuntivoGen.objects.bulk_create([
                    DiagnosticoPresuntivoGen(id_diagnostico=diagnostico, id_gen=gen) for gen in genes
                ])
    except IntegrityError:
        # Carrera entre dos altas con el mismo DNI o correo: el rollback ya dejó la base intacta.
        raise ConflictoDeDominio(MENSAJE_PACIENTE_EXISTENTE)
    generacion = familia.generar_familiograma(paciente.pk, cliente=cliente_familiograma) if familiares else None
    return ResultadoAlta(paciente, password, True, generacion)