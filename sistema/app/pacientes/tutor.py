"""Tutor del Paciente menor de edad (fase 06, feature 10).

Plan: plans/features/pacientes/plan-tutor.md.

Trazas:
- S04: el Tutor opera por el Paciente menor.
- Análisis v1.1 §2.2: menores de 18 años, con el correo del Tutor asociado.
- modelo_datos.md fila 12: el modelo no debe impedir asociar ese correo.
- D-22: el Tutor no es un Rol.
- P-29: sigue abierto.

Criterios provisorios del usuario (06-pacientes §3.4, 2026-11-28; del proyecto, no del PO):
- Se captura solo el correo del Tutor. El Tutor no tiene cuenta ni `Persona`.
- El umbral es 18 años (`EDAD_MAYORIA`), tomado del Análisis §2.2 y del prototipo. P-29 discute si el umbral está
  documentado; si el PO fija otro, se cambia solo esta constante y su espejo `EDAD_MAYORIA` del frontend
  (`src/lib/validaciones.ts`).

Criterio técnico de la feature 10 (CT; pendiente de confirmación del usuario):
- Como el Tutor no tiene cuenta, opera con la del Paciente (S04).
- Por eso las credenciales iniciales y su reenvío van al correo del Paciente y, en copia, al del Tutor, mientras el
  Paciente sea menor.
- La copia no crea un `Aviso` propio: `Aviso` exige un `Usuario`, y el Tutor no lo es.
"""
from __future__ import annotations

from datetime import date

from django.core.exceptions import ValidationError
from django.utils import timezone

from config.errores import DatosInvalidos
from usuarios.services import normalizar_email, validar_formato_email

EDAD_MAYORIA = 18
LARGO_MAXIMO_CORREO = 254   # RFC 5321; igual que el correo del Paciente.

MENSAJE_FALTA = f"El email del padre, madre o tutor es obligatorio para un paciente menor de {EDAD_MAYORIA} años."
MENSAJE_FORMATO = "Formato de email del padre, madre o tutor inválido."
MENSAJE_LARGO = f"El email del padre, madre o tutor admite hasta {LARGO_MAXIMO_CORREO} caracteres."
MENSAJE_ADULTO = f"El email del padre, madre o tutor solo se registra para pacientes menores de {EDAD_MAYORIA} años."


def edad(nacimiento: date, hoy: date | None = None) -> int:
    """Años cumplidos a la fecha `hoy`, que por defecto es la fecha local del servidor.

    Quien nació un 29 de febrero cumple años el 1 de marzo de los años no bisiestos.
    """
    hoy = hoy or timezone.localdate()
    return hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))


def es_menor(nacimiento: date, hoy: date | None = None) -> bool:
    """True si todavía no cumplió `EDAD_MAYORIA` años. El día del cumpleaños número 18 ya es mayor."""
    return edad(nacimiento, hoy) < EDAD_MAYORIA


def correo_tutor_validado(datos, fecha_nacimiento: date) -> str | None:
    """Valida el `correo_tutor` del alta y lo devuelve normalizado, o None si el Paciente es mayor.

    Errores (422, `DatosInvalidos`, con `detail` en texto como ESC-36):
    - menor sin correo del Tutor;
    - formato inválido o más de 254 caracteres;
    - Paciente mayor con correo del Tutor. Se rechaza en lugar de descartarlo, para no perder en silencio un dato
      que el Médico cargó.

    No se exige que el correo sea único ni distinto del correo del Paciente:
    - dos hermanos pueden compartir el mismo Tutor;
    - el correo del Paciente puede ser el de su familia (P-45, zona 24, sigue abierto);
    - el Tutor puede tener su propia cuenta en el sistema con ese correo.
    """
    correo = normalizar_email(getattr(datos, "correo_tutor", None))

    def _invalido(mensaje):
        return DatosInvalidos(mensaje, campos={"correo_tutor": mensaje})

    if not es_menor(fecha_nacimiento):
        if correo:
            raise _invalido(MENSAJE_ADULTO)
        return None
    if not correo:
        raise _invalido(MENSAJE_FALTA)
    if len(correo) > LARGO_MAXIMO_CORREO:
        raise _invalido(MENSAJE_LARGO)
    try:
        validar_formato_email(correo)
    except ValidationError:
        raise _invalido(MENSAJE_FORMATO)
    return correo


def correos_en_copia(paciente, hoy: date | None = None) -> list[str]:
    """Correos que reciben en copia los avisos de credenciales del Paciente.

    Devuelve el del Tutor, si está registrado y el Paciente sigue siendo menor a la fecha `hoy`. Al cumplir 18 años,
    las credenciales van solo al Paciente. El correo del Tutor se conserva como dato del alta.
    """
    if paciente.correo_tutor and es_menor(paciente.fecha_nacimiento, hoy):
        return [paciente.correo_tutor]
    return []
