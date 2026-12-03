"""Carga inicial del catálogo clínico (fase 06, feature 4; plans/features/pacientes/plan-catalogo-clinico.md).

Carga, desde un archivo JSON que aporta el equipo médico, los Síntomas (SCTID de SNOMED, P-33) y su tipo, Cardinal o
Secundario, para cada Patología sembrada (`SeCaracteriza`). Es el insumo que V01 necesita (D-23, O17–O19, ESC-37):
sembrar solo los nombres de las Patologías (`cargar_datos_iniciales`, D-01) no habilita un catálogo clínico.

Reglas (CT = criterio técnico derivado; ninguna es decisión del PO):
- **No se inventan datos clínicos.** Todo Síntoma, SCTID y clasificación sale del archivo. El código no trae ninguno.
- **A lo sumo un Cardinal por Patología.** Decisión del usuario del 2026-12-02: el ajuste 19 (O11, O18, S08 I3) prevalece
  sobre la estrategia de varios cardinales del CDSS (P-28, que sigue abierto). Es la misma regla que la restricción de
  base `se_caracteriza_un_solo_cardinal_por_patologia`. Un archivo con dos o más Cardinales se rechaza entero. Con cero
  Cardinales se carga, pero con una advertencia: `validar_catalogo_clinico` exige exactamente uno.
- **Idempotente.** Una Patología sin catálogo se carga; una que ya tiene exactamente el mismo catálogo no cambia; una
  que ya tiene uno distinto (p. ej. configurado por el Gerente médico) es un conflicto (409) y no se toca, salvo con
  `reemplazar=True`. Un Síntoma que ya está en el catálogo local nunca se modifica.
- **Confirmación con SNOMED (P-33).** Por defecto, cada SCTID que falta localmente se vuelve a buscar en SNOMED por su
  término y solo se registra si SNOMED devuelve ese mismo SCTID; se guardan el término preferido y la publicación que
  informa SNOMED, no los del archivo. Es la misma regla que usa el catálogo del Gerente (`_registrar_sintomas_snomed`).
  Con `confirmar_snomed=False` (desarrollo sin red) se registran tal como vienen en el archivo, sin publicación.
- **Todo o nada.** El archivo se valida entero y se planifica contra la base antes de escribir o llamar a SNOMED. Las
  consultas HTTP van fuera de la transacción; si SNOMED falla (503) no se carga ninguna relación.
- **No resuelve los Genes.** Los Genes obligatorios vienen de Apigen y se registran en el alta del Paciente (D-30).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

from django.db import IntegrityError, transaction

from config.errores import ConflictoDeDominio, DatosInvalidos, ErrorDeDominio

from .estados import TipoSintoma
from .models import Patologia, SeCaracteriza, Sintoma

# Mismos límites que `pacientes.services._sintomas_validados` y el contrato SNOMED (integraciones.md §4).
_MAX_SCTID = 50
_MAX_TERMINO = 255
_LARGO_MINIMO_TERMINO = 3

# Valores válidos de `tipo`, tomados de `TipoSintoma` (no se repiten acá). Se compara sin distinguir mayúsculas.
_TIPOS = {valor.casefold(): valor for valor in TipoSintoma.values}

ACCION_CREAR = "crear"
ACCION_SIN_CAMBIOS = "sin_cambios"
ACCION_REEMPLAZAR = "reemplazar"


@dataclass(frozen=True)
class SintomaArchivo:
    sctid: str
    termino_preferido: str
    tipo: str


@dataclass(frozen=True)
class PatologiaArchivo:
    nombre: str
    sintomas: tuple[SintomaArchivo, ...]


@dataclass
class AccionPatologia:
    """Qué se hizo (o se haría, en `dry_run`) con una Patología."""

    nombre: str
    accion: str
    sintomas: int
    sintomas_nuevos: int = 0
    advertencias: list[str] = field(default_factory=list)
    patologia: Patologia | None = None
    deseado: dict[str, str] = field(default_factory=dict)


@dataclass
class ResultadoCarga:
    acciones: list[AccionPatologia]
    simulacion: bool = False
    confirmado_en_snomed: bool = True

    @property
    def advertencias(self) -> list[str]:
        return [f"{a.nombre}: {texto}" for a in self.acciones for texto in a.advertencias]


# ---------------------------------------------------------------------------------------------------------------
# 1. Lectura y validación del archivo (no toca la base)
# ---------------------------------------------------------------------------------------------------------------
def leer_archivo(ruta) -> dict:
    """Lee el JSON del equipo médico. El motivo técnico no se muestra: solo que no se pudo leer."""
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise DatosInvalidos("No se pudo leer el archivo JSON del catálogo clínico.") from exc


def _exigir_claves(item, claves: set[str], donde: str) -> None:
    if not isinstance(item, dict) or set(item) != claves:
        raise DatosInvalidos(f"{donde} debe contener únicamente: {', '.join(sorted(claves))}.")


def _texto(valor, etiqueta: str, maximo: int, minimo: int = 1) -> str:
    if not isinstance(valor, str) or not (minimo <= len(valor.strip()) <= maximo):
        raise DatosInvalidos(f"{etiqueta} debe ser un texto de {minimo} a {maximo} caracteres.")
    return valor.strip()


def validar_archivo(datos) -> list[PatologiaArchivo]:
    """Valida la estructura y las reglas que no dependen de la base. Devuelve las Patologías normalizadas."""
    _exigir_claves(datos, {"patologias"}, "El archivo")
    lista = datos["patologias"]
    if not isinstance(lista, list) or not lista:
        raise DatosInvalidos("`patologias` debe ser una lista con al menos una Patología.")

    patologias: list[PatologiaArchivo] = []
    nombres: set[str] = set()
    terminos: dict[str, str] = {}  # un mismo SCTID debe tener el mismo término en todo el archivo
    for item in lista:
        _exigir_claves(item, {"nombre", "sintomas"}, "Cada Patología")
        nombre = _texto(item["nombre"], "El nombre de la Patología", _MAX_TERMINO)
        if nombre.casefold() in nombres:
            raise DatosInvalidos(f"La Patología {nombre} está repetida en el archivo.")
        nombres.add(nombre.casefold())

        sintomas = item["sintomas"]
        if not isinstance(sintomas, list) or not sintomas:
            raise DatosInvalidos(f"{nombre}: `sintomas` debe ser una lista con al menos un Síntoma.")
        vistos: set[str] = set()
        cardinales = 0
        normalizados: list[SintomaArchivo] = []
        for s in sintomas:
            _exigir_claves(s, {"sctid", "termino_preferido", "tipo"}, f"Cada Síntoma de {nombre}")
            sctid = s["sctid"]
            # El SCTID es texto numérico (integraciones.md §4): un número JSON podría perder ceros o precisión.
            if not isinstance(sctid, str) or not (sctid.isascii() and sctid.isdigit()) or len(sctid) > _MAX_SCTID:
                raise DatosInvalidos(f"{nombre}: el SCTID {sctid!r} debe ser un texto con solo dígitos.")
            termino = _texto(s["termino_preferido"], f"{nombre}: el término del SCTID {sctid}",
                             _MAX_TERMINO, _LARGO_MINIMO_TERMINO)
            tipo = _TIPOS.get(str(s["tipo"]).strip().casefold()) if isinstance(s["tipo"], str) else None
            if tipo is None:
                raise DatosInvalidos(f"{nombre}: el tipo del SCTID {sctid} debe ser uno de: "
                                     f"{', '.join(TipoSintoma.values)}.")
            if sctid in vistos:
                raise DatosInvalidos(f"{nombre}: el SCTID {sctid} está repetido.")
            vistos.add(sctid)
            if terminos.setdefault(sctid, termino) != termino:
                raise DatosInvalidos(f"El SCTID {sctid} figura con términos distintos en el archivo.")
            cardinales += tipo == TipoSintoma.CARDINAL
            normalizados.append(SintomaArchivo(sctid, termino, tipo))
        if cardinales > 1:
            raise DatosInvalidos(f"{nombre}: a lo sumo un Síntoma Cardinal por Patología (ajuste 19, O11, S08 I3).")
        patologias.append(PatologiaArchivo(nombre, tuple(normalizados)))
    return patologias


# ---------------------------------------------------------------------------------------------------------------
# 2. Planificación contra la base (solo lee)
# ---------------------------------------------------------------------------------------------------------------
def _planificar(archivo: list[PatologiaArchivo], reemplazar: bool) -> list[AccionPatologia]:
    catalogo = list(Patologia.objects.all())
    sctids = {s.sctid for p in archivo for s in p.sintomas}
    locales = dict(Sintoma.objects.filter(pk__in=sctids).values_list("pk", "termino_preferido"))

    plan: list[AccionPatologia] = []
    conflictos: list[str] = []
    for p in archivo:
        candidatas = [x for x in catalogo if x.nombre.strip().casefold() == p.nombre.casefold()]
        if not candidatas:
            raise ErrorDeDominio(f"La Patología {p.nombre} no está en el catálogo: sembrarla antes "
                                 "(cargar_datos_iniciales, D-01).")
        if len(candidatas) > 1:
            raise ErrorDeDominio("Catálogo existente ambiguo; revisar duplicados antes de cargar.")
        patologia = candidatas[0]

        deseado = {s.sctid: s.tipo for s in p.sintomas}
        existente = dict(SeCaracteriza.objects.filter(id_patologia=patologia)
                         .values_list("id_sintoma_id", "tipo"))
        if not existente:
            accion = ACCION_CREAR
        elif existente == deseado:
            accion = ACCION_SIN_CAMBIOS
        elif reemplazar:
            accion = ACCION_REEMPLAZAR
        else:
            conflictos.append(p.nombre)
            continue

        paso = AccionPatologia(nombre=patologia.nombre, accion=accion, sintomas=len(p.sintomas),
                               patologia=patologia, deseado=deseado)
        if accion != ACCION_SIN_CAMBIOS:
            paso.sintomas_nuevos = sum(1 for s in p.sintomas if s.sctid not in locales)
            if accion == ACCION_REEMPLAZAR:
                paso.advertencias.append(f"se reemplaza el catálogo vigente ({len(existente)} síntomas).")
            if TipoSintoma.CARDINAL not in deseado.values():
                paso.advertencias.append("sin Síntoma Cardinal: no cumple validar_catalogo_clinico (exige uno).")
            for s in p.sintomas:
                if s.sctid in locales and locales[s.sctid] != s.termino_preferido:
                    paso.advertencias.append(f"el SCTID {s.sctid} ya existe con otro término ({locales[s.sctid]!r}); "
                                             "no se modifica.")
        plan.append(paso)
    if conflictos:
        raise ConflictoDeDominio(
            "Ya tienen un catálogo clínico distinto: " + ", ".join(conflictos) + ". No se modificó nada; "
            "usar reemplazar solo si se quiere sustituir lo configurado.")
    return plan


# ---------------------------------------------------------------------------------------------------------------
# 3. Carga
# ---------------------------------------------------------------------------------------------------------------
def cargar_catalogo_clinico(datos, *, confirmar_snomed: bool = True, reemplazar: bool = False,
                            dry_run: bool = False, cliente_snomed=None) -> ResultadoCarga:
    """Valida, planifica y carga el catálogo clínico. Ver el docstring del módulo para las reglas.

    Errores: `DatosInvalidos` (422, archivo mal formado), `ErrorDeDominio` (400, Patología no sembrada o SNOMED no
    confirma un Síntoma), `ConflictoDeDominio` (409, catálogo distinto ya cargado) y los `ErrorDeIntegracion` de SNOMED
    (503/502). En todos los casos la carga de relaciones es atómica: no queda un catálogo a medias.
    """
    archivo = validar_archivo(datos)
    plan = _planificar(archivo, reemplazar)
    if dry_run:
        return ResultadoCarga(plan, simulacion=True, confirmado_en_snomed=confirmar_snomed)

    # `_planificar` conserva el orden del archivo y, si hubo conflictos, ya cortó: plan y archivo tienen igual largo.
    nuevos = {s.sctid: s for p, paso in zip(archivo, plan) if paso.accion != ACCION_SIN_CAMBIOS
              for s in p.sintomas}
    faltantes = sorted(set(nuevos) - set(Sintoma.objects.filter(pk__in=nuevos).values_list("pk", flat=True)))
    if faltantes and confirmar_snomed:
        # Fuera de la transacción: ninguna llamada HTTP sostiene una transacción abierta. Si SNOMED no confirma un
        # SCTID (400) o no responde (503) se corta antes de escribir cualquier relación.
        from .services import _registrar_sintomas_snomed

        _registrar_sintomas_snomed(
            [SimpleNamespace(sctid=s.sctid, termino_preferido=s.termino_preferido) for s in nuevos.values()],
            faltantes, cliente=cliente_snomed,
        )

    try:
        with transaction.atomic():
            if faltantes and not confirmar_snomed:
                for sctid in faltantes:
                    Sintoma.objects.get_or_create(
                        sctid=sctid, defaults={"termino_preferido": nuevos[sctid].termino_preferido})
            for paso in plan:
                if paso.accion == ACCION_SIN_CAMBIOS:
                    continue
                Patologia.objects.select_for_update().get(pk=paso.patologia.pk)
                if paso.accion == ACCION_REEMPLAZAR:
                    SeCaracteriza.objects.filter(id_patologia=paso.patologia).delete()
                SeCaracteriza.objects.bulk_create([
                    SeCaracteriza(id_patologia=paso.patologia, id_sintoma_id=sctid, tipo=tipo)
                    for sctid, tipo in paso.deseado.items()
                ])
    except IntegrityError as exc:
        # Carrera con otra configuración simultánea (p. ej. el Gerente): el rollback ya dejó la base intacta.
        raise ConflictoDeDominio("El catálogo clínico cambió durante la carga; no se modificó nada. "
                                 "Volver a ejecutar.") from exc
    return ResultadoCarga(plan, simulacion=False, confirmado_en_snomed=confirmar_snomed)
