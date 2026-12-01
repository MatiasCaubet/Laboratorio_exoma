"""Información familiar (O46) y Familiograma (O22) del Paciente. Fase 06, features 7 y 8.

Plan: plans/features/pacientes/plan-familiograma.md. Contrato del módulo: docs/integraciones/familiograma/CONTRATO_API.md.

Reglas que se aplican:
- D-11 / CA-02: todo cambio en la Información familiar desactualiza el Familiograma; no se presenta como actual uno
  que no la refleje. CT-01 (versiones): `Paciente.version_informacion_familiar` y `Familiograma.version_origen`.
- P-20 (a, provisoria): se regenera al guardar. La llamada HTTP va fuera de la transacción.
- Si el módulo falla, se informa el motivo y lo cargado se conserva. En el alta lo respalda la restricción de ESC-36
  (el Familiograma no impide el alta); en la edición (PUT) es CT: ningún escenario cubre el módulo caído.
- P-34 (a, provisoria): se guarda el SVG del módulo.
- P-43 (provisorio): solo el Médico tratante, con el alcance de `services.pacientes_visibles`.
- La edición no es una operación separada del LEL: «agregar un pariente» (ESC-65) y «modificar» (S02 I18) se
  implementan como reemplazo de la lista completa.
"""
from __future__ import annotations

import base64
import binascii
import logging
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from types import SimpleNamespace

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from config.errores import DatosInvalidos, ErrorDeDominio, ErrorDeIntegracion, RecursoNoEncontrado
from integraciones import obtener_cliente
from integraciones.familiograma.protocolo import (
    PARENTESCO_MAXIMO, PARENTESCOS, SEXOS, CodigoNombre, InformacionFamiliarNoRepresentable, PersonaFamiliograma,
)
from usuarios.models import Persona
from usuarios.roles import MEDICO_TRATANTE
from usuarios.services import requiere_rol

from . import queries, services
from .models import Familiar, Familiograma, Paciente

logger = logging.getLogger(__name__)

# CT: topes para acotar el pedido al módulo (límite de 1 MiB, CONTRATO_API.md §9) y las consultas a SNOMED.
MAX_FAMILIARES = 30
MAX_SINTOMAS_FAMILIAR = 20
MAX_DIAGNOSTICOS_FAMILIAR = 5
EDAD_MAXIMA = Decimal("130")
_DOS_DECIMALES = Decimal("0.01")

GENERADO = "generado"
NO_GENERADO = "no_generado"
SIN_INFORMACION = "sin_informacion"

MENSAJE_NO_DISPONIBLE = ("El Módulo de familiograma no está disponible. La Información familiar quedó guardada; "
                         "podés volver a generar el familiograma más tarde.")
MENSAJE_CARRERA = ("La Información familiar cambió mientras se generaba el familiograma. "
                   "Volvé a generarlo para obtener uno actual.")
MENSAJE_RESPUESTA_INVALIDA = "El Módulo de familiograma devolvió una imagen inválida."


@dataclass
class ResultadoGeneracion:
    estado: str
    mensaje: str | None = None
    advertencias: list[str] = field(default_factory=list)
    tipo_contenido: str | None = None
    imagen_base64: str | None = None
    simulado: bool = False


# ---------------------------------------------------------------------------------------------------------------
# Validación de la entrada
# ---------------------------------------------------------------------------------------------------------------

def _texto(valor, etiqueta: str, maximo: int, n: int) -> str:
    texto = (valor or "").strip()
    if not texto:
        raise DatosInvalidos(f"Familiar {n}: {etiqueta} es obligatorio.")
    if len(texto) > maximo:
        raise DatosInvalidos(f"Familiar {n}: {etiqueta} admite hasta {maximo} caracteres.")
    return texto


def _edad(valor, n: int) -> Decimal | None:
    if valor is None:
        return None
    try:
        edad = Decimal(str(valor)).quantize(_DOS_DECIMALES, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        raise DatosInvalidos(f"Familiar {n}: la edad no es válida.")
    if not edad.is_finite() or edad < 0 or edad > EDAD_MAXIMA:
        raise DatosInvalidos(f"Familiar {n}: la edad debe estar entre 0 y {EDAD_MAXIMA} años.")
    return edad


def validar_familiares(familiares) -> list[SimpleNamespace]:
    """Normaliza y valida la Información familiar enviada (422 con `detail` en texto, como ESC-36).

    Por familiar (O46 + contrato): parentesco del catálogo sin el paciente, nombre, apellido; opcionales sexo, edad,
    fallecido, Síntomas (SCTID de SNOMED, P-33) y diagnóstico conocido (Patologías del catálogo del core).
    """
    from estudios.models import Patologia

    familiares = list(familiares or [])
    if len(familiares) > MAX_FAMILIARES:
        raise DatosInvalidos(f"Se admiten hasta {MAX_FAMILIARES} familiares.")
    resultado = []
    ids_patologias = set()
    for n, f in enumerate(familiares, start=1):
        codigo = getattr(f, "codigo_parentesco", None)
        if codigo is None:
            raise DatosInvalidos(f"Familiar {n}: el parentesco es obligatorio.")
        if codigo == 0:
            raise DatosInvalidos(f"Familiar {n}: el paciente no se carga como familiar.")
        if not 1 <= codigo <= PARENTESCO_MAXIMO:
            raise DatosInvalidos(f"Familiar {n}: el parentesco no existe en el catálogo.")
        sexo = (getattr(f, "sexo", None) or "").strip() or None
        if sexo is not None and sexo not in SEXOS:
            raise DatosInvalidos(f"Familiar {n}: el sexo debe ser hombre, mujer o no_identificado.")
        try:
            sintomas = services._sintomas_validados(f)
        except DatosInvalidos as exc:
            raise DatosInvalidos(f"Familiar {n}: {exc}") from exc
        if len(sintomas) > MAX_SINTOMAS_FAMILIAR:
            raise DatosInvalidos(f"Familiar {n}: se admiten hasta {MAX_SINTOMAS_FAMILIAR} síntomas.")
        diagnosticos = list(dict.fromkeys(getattr(f, "diagnosticos", None) or []))
        if len(diagnosticos) > MAX_DIAGNOSTICOS_FAMILIAR:
            raise DatosInvalidos(
                f"Familiar {n}: se admiten hasta {MAX_DIAGNOSTICOS_FAMILIAR} diagnósticos conocidos.")
        ids_patologias.update(diagnosticos)
        resultado.append(SimpleNamespace(
            codigo_parentesco=codigo,
            parentesco=PARENTESCOS[codigo],
            nombre=_texto(getattr(f, "nombre", None), "el nombre", 150, n),
            apellido=_texto(getattr(f, "apellido", None), "el apellido", 150, n),
            sexo=sexo,
            edad=_edad(getattr(f, "edad", None), n),
            fallecido=bool(getattr(f, "fallecido", False)),
            sintomas=sintomas,
            diagnosticos=diagnosticos,
        ))
    if ids_patologias:
        existentes = set(Patologia.objects.filter(pk__in=ids_patologias).values_list("pk", flat=True))
        if ids_patologias - existentes:
            raise DatosInvalidos("Un diagnóstico conocido no corresponde a una Patología del catálogo.")
    return resultado


def asegurar_sintomas_familiares(familiares, cliente_snomed=None, adicionales=()) -> None:
    """P-33: confirma en SNOMED los Síntomas que faltan en el catálogo local. Va fuera de cualquier transacción."""
    vistos = {}
    for sintoma in [*adicionales, *(s for f in familiares for s in f.sintomas)]:
        vistos.setdefault(sintoma.sctid, sintoma)
    services._asegurar_sintomas_en_catalogo(list(vistos.values()), cliente=cliente_snomed)


# ---------------------------------------------------------------------------------------------------------------
# Persistencia
# ---------------------------------------------------------------------------------------------------------------

def crear_familiares(paciente: Paciente, familiares: list[SimpleNamespace]) -> None:
    """Crea Persona + Familiar + Manifiesta + TieneUnDiagnosticoConocidoDe. Debe llamarse dentro de una transacción."""
    from estudios.models import Manifiesta, TieneUnDiagnosticoConocidoDe

    for f in familiares:
        # modelo_datos ajuste 15: el familiar es una Persona sin DNI ni correo (zona 25: no se piden más datos).
        persona = Persona.objects.create(nombre=f.nombre, apellido=f.apellido)
        familiar = Familiar.objects.create(
            id_paciente=paciente, id_persona=persona, parentesco=f.parentesco,
            codigo_parentesco=f.codigo_parentesco, sexo=f.sexo, edad=f.edad, fallecido=f.fallecido,
        )
        Manifiesta.objects.bulk_create([Manifiesta(id_familiar=familiar, id_sintoma_id=s.sctid) for s in f.sintomas])
        TieneUnDiagnosticoConocidoDe.objects.bulk_create([
            TieneUnDiagnosticoConocidoDe(id_familiar=familiar, id_patologia_id=p) for p in f.diagnosticos
        ])


def _desactualizar_familiogramas(paciente: Paciente) -> None:
    """D-11: el Familiograma conservado deja de presentarse como actual."""
    Familiograma.objects.filter(id_paciente=paciente, desactualizado=False).update(
        desactualizado=True, fecha_actualizacion=timezone.now())


def registrar_en_alta(paciente: Paciente, familiares: list[SimpleNamespace]) -> None:
    """ESC-03 ep. 9: Información familiar capturada en el alta. Dentro de la transacción del alta."""
    if not familiares:
        return
    crear_familiares(paciente, familiares)
    paciente.version_informacion_familiar += 1
    paciente.save(update_fields=["version_informacion_familiar", "fecha_actualizacion"])


@transaction.atomic
def _reemplazar_informacion_familiar(paciente_id: int, familiares: list[SimpleNamespace]) -> Paciente:
    """ESC-65 / S02 I18: reemplaza la lista, incrementa la versión (CT-01) y desactualiza el Familiograma (D-11)."""
    paciente = Paciente.objects.select_for_update().get(pk=paciente_id)
    # Borrar la Persona del familiar borra en cascada el Familiar, sus Síntomas y sus diagnósticos conocidos.
    Persona.objects.filter(familiar__id_paciente=paciente).delete()
    crear_familiares(paciente, familiares)
    paciente.version_informacion_familiar += 1
    paciente.save(update_fields=["version_informacion_familiar", "fecha_actualizacion"])
    _desactualizar_familiogramas(paciente)
    return paciente


# ---------------------------------------------------------------------------------------------------------------
# Generación del Familiograma
# ---------------------------------------------------------------------------------------------------------------

def _edad_paciente(paciente: Paciente) -> float | None:
    if paciente.fecha_nacimiento is None:
        return None
    dias = (timezone.localdate() - paciente.fecha_nacimiento).days
    return round(max(dias, 0) / 365.25, 2)


def _instantanea(paciente_id: int) -> tuple[Paciente, int, list[PersonaFamiliograma]]:
    """Versión y personas leídas juntas, con el Paciente bloqueado, para saber de qué versión sale el gráfico."""
    with transaction.atomic():
        paciente = (Paciente.objects.select_for_update(of=("self",)).select_related("id_usuario__id_persona")
                    .get(pk=paciente_id))
        persona = paciente.id_usuario.id_persona
        # CT: el Paciente va como persona 0, sin sexo (no está en V01) y sin sus Síntomas (no son Información familiar).
        personas = [PersonaFamiliograma(parentesco=0, nombre=persona.nombre, apellido=persona.apellido,
                                        edad=_edad_paciente(paciente))]
        for f in queries.familiares_del_paciente(paciente):
            personas.append(PersonaFamiliograma(
                parentesco=f.codigo_parentesco if f.codigo_parentesco is not None else _codigo(f.parentesco),
                nombre=f.id_persona.nombre, apellido=f.id_persona.apellido, sexo=f.sexo,
                edad=float(f.edad) if f.edad is not None else None, fallecido=f.fallecido,
                sintomas=[CodigoNombre(m.id_sintoma.sctid, m.id_sintoma.termino_preferido)
                          for m in f.manifiesta_set.all()],
                # CT: código propio del core; no se fabrica equivalencia con el catálogo provisorio del módulo (P-33).
                diagnosticos=[CodigoNombre(f"PAT-{d.id_patologia.pk}", d.id_patologia.nombre)
                              for d in f.tieneundiagnosticoconocidode_set.all()],
            ))
        return paciente, paciente.version_informacion_familiar, personas


def _codigo(etiqueta: str) -> int:
    """Familiares anteriores a la migración 0002 solo tienen la etiqueta."""
    try:
        return PARENTESCOS.index(etiqueta)
    except ValueError:
        raise DatosInvalidos("Un familiar tiene un parentesco fuera del catálogo; corregí la Información familiar.")


def generar_familiograma(paciente_id: int, cliente=None) -> ResultadoGeneracion:
    """ESC-04 / ESC-66: envía la Información familiar vigente, recibe el Familiograma y lo asocia al Paciente.

    Nunca lanza por fallas del módulo: devuelve NO_GENERADO con el motivo (alta: restricción de ESC-36; edición: CT).
    """
    try:
        paciente, version, personas = _instantanea(paciente_id)
    except ErrorDeDominio as exc:          # p. ej. un parentesco fuera del catálogo: se informa, no se lanza
        return ResultadoGeneracion(NO_GENERADO, str(exc))
    if len(personas) == 1:
        return ResultadoGeneracion(SIN_INFORMACION, "El Paciente no tiene Información familiar registrada.")
    try:
        generado = (cliente or obtener_cliente("familiograma")).generar_familiograma(personas)
    except InformacionFamiliarNoRepresentable as exc:
        return ResultadoGeneracion(NO_GENERADO, str(exc))
    except ErrorDeDominio as exc:          # validación local del adaptador (validar_personas)
        return ResultadoGeneracion(NO_GENERADO, str(exc))
    except ErrorDeIntegracion as exc:
        # Sin datos personales en el log: solo el servicio y el estado HTTP.
        logger.warning("Familiograma no generado: servicio=%s http=%s", exc.servicio, exc.http_status)
        return ResultadoGeneracion(NO_GENERADO, MENSAJE_NO_DISPONIBLE)

    tipo = (generado.tipo_mime or "").split(";")[0].strip().lower()
    try:
        svg = base64.b64decode(generado.contenido_base64, validate=True)
    except (binascii.Error, ValueError):
        svg = b""
    if tipo != "image/svg+xml" or not svg.lstrip().startswith((b"<svg", b"<?xml")):
        logger.warning("Familiograma con respuesta inválida: tipo=%s", tipo)
        return ResultadoGeneracion(NO_GENERADO, MENSAJE_RESPUESTA_INVALIDA)

    with transaction.atomic():
        paciente = Paciente.objects.select_for_update().get(pk=paciente.pk)
        actual = paciente.version_informacion_familiar == version
        familiograma = Familiograma(
            id_paciente=paciente, fecha_generacion=timezone.now(), desactualizado=not actual,
            version_origen=version, tipo_contenido=tipo, advertencias=list(generado.advertencias),
            simulado=generado.simulado,
        )
        familiograma.archivo_pdf.save(f"familiograma-paciente-{paciente.pk}-v{version}.svg", ContentFile(svg),
                                      save=False)
        familiograma.save()
    if not actual:
        return ResultadoGeneracion(NO_GENERADO, MENSAJE_CARRERA, list(generado.advertencias))
    return ResultadoGeneracion(GENERADO, None, list(generado.advertencias), tipo,
                               base64.b64encode(svg).decode("ascii"), generado.simulado)


# ---------------------------------------------------------------------------------------------------------------
# Operaciones expuestas (Médico tratante)
# ---------------------------------------------------------------------------------------------------------------

def _paciente_del_medico(actor, paciente_id: int) -> Paciente:
    requiere_rol(actor, MEDICO_TRATANTE)
    return services.obtener_paciente(actor, paciente_id)


def es_actual(familiograma: Familiograma | None, paciente: Paciente) -> bool:
    """D-11: actual solo si no está desactualizado y salió de la versión vigente de la Información familiar."""
    return (familiograma is not None and not familiograma.desactualizado
            and familiograma.version_origen == paciente.version_informacion_familiar)


def listar_parentescos(actor, cliente=None):
    """Catálogo del módulo para el selector, sin el 0 (paciente) (CONTRATO_API.md §4)."""
    requiere_rol(actor, MEDICO_TRATANTE)
    catalogo = (cliente or obtener_cliente("familiograma")).obtener_parentescos()
    return [p for p in catalogo.parentescos if p.id != 0], catalogo.simulado


def obtener_informacion_familiar(actor, paciente_id: int) -> dict:
    paciente = _paciente_del_medico(actor, paciente_id)
    return _informacion(paciente)


def guardar_informacion_familiar(actor, paciente_id: int, familiares, *, cliente_snomed=None,
                                 cliente_familiograma=None) -> dict:
    """ESC-65 + ESC-66 con P-20 (a): guarda, desactualiza y regenera al guardar."""
    paciente = _paciente_del_medico(actor, paciente_id)
    validados = validar_familiares(familiares)
    asegurar_sintomas_familiares(validados, cliente_snomed)        # fuera de la transacción (HTTP)
    paciente = _reemplazar_informacion_familiar(paciente.pk, validados)
    generacion = generar_familiograma(paciente.pk, cliente=cliente_familiograma)
    paciente.refresh_from_db()
    return {**_informacion(paciente), "generacion": generacion}


def regenerar_familiograma(actor, paciente_id: int, cliente=None) -> dict:
    """Reintento: genera a partir de la Información familiar vigente."""
    paciente = _paciente_del_medico(actor, paciente_id)
    generacion = generar_familiograma(paciente.pk, cliente=cliente)
    paciente.refresh_from_db()
    return {**_informacion(paciente), "generacion": generacion}


def descargar_familiograma(actor, paciente_id: int) -> tuple[bytes, str, bool]:
    """Último Familiograma generado, con su condición de actual (D-11). 404 si nunca se generó."""
    paciente = _paciente_del_medico(actor, paciente_id)
    familiograma = queries.ultimo_familiograma(paciente)
    if familiograma is None or not familiograma.archivo_pdf:
        raise RecursoNoEncontrado("El Paciente no tiene un familiograma generado.")
    try:
        with familiograma.archivo_pdf.open("rb") as archivo:
            contenido = archivo.read()
    except (FileNotFoundError, OSError):
        raise RecursoNoEncontrado("El archivo del familiograma no está disponible.")
    return contenido, familiograma.tipo_contenido or "image/svg+xml", es_actual(familiograma, paciente)


def _informacion(paciente: Paciente) -> dict:
    familiares = [{
        "id_familiar": f.id_familiar,
        "codigo_parentesco": f.codigo_parentesco,
        "parentesco": f.parentesco,
        "nombre": f.id_persona.nombre,
        "apellido": f.id_persona.apellido,
        "sexo": f.sexo,
        "edad": float(f.edad) if f.edad is not None else None,
        "fallecido": f.fallecido,
        "sintomas": [{"sctid": m.id_sintoma.sctid, "termino_preferido": m.id_sintoma.termino_preferido}
                     for m in f.manifiesta_set.all()],
        "diagnosticos": [{"id_patologia": d.id_patologia.pk, "nombre": d.id_patologia.nombre}
                         for d in f.tieneundiagnosticoconocidode_set.all()],
    } for f in queries.familiares_del_paciente(paciente)]
    ultimo = queries.ultimo_familiograma(paciente)
    return {
        "id_paciente": paciente.pk,
        "version": paciente.version_informacion_familiar,
        "familiares": familiares,
        "familiograma": None if ultimo is None else {
            "id_familiograma": ultimo.pk,
            "fecha_generacion": ultimo.fecha_generacion,
            "actual": es_actual(ultimo, paciente),
            "advertencias": list(ultimo.advertencias or []),
            "simulado": ultimo.simulado,
        },
    }
