"""Clasificaciones de referencia que arman los niveles superiores de las jerarquías del almacén (D-41; CT del
2026-12-10, decisión del usuario: roll-up y drill-down con sentido de negocio en todos los gráficos).

Son **criterio técnico derivado** con fuente externa: ninguna es decisión del PO ni cambia una regla de dominio.
- Región: regiones estadísticas del INDEC a nivel de provincia (la Ciudad de Buenos Aires forma la región
  «Gran Buenos Aires»; el conurbano no se separa porque el core guarda la provincia, no el partido).
- Grupo bioquímico de las cinco Patologías de D-01: todas son enfermedades de depósito lisosomal.
- Fase del laboratorio: preanalítica, analítica y postanalítica (vocabulario de la norma ISO 15189).
- Grupo de la clasificación de variantes: categorías ACMG/AMP agrupadas en patogénicas, inciertas y benignas.
- Rango etario: el corte de 4 meses es el de Pompe urgente (D-08) y el de 18 años el del Tutor (P-29 provisorio).
Cada función devuelve «Sin clasificar» (o similar) ante un valor que no conoce: la carga nunca falla por esto.
"""
from __future__ import annotations

import unicodedata
from datetime import date

from estudios.estados import EstadoEstudio as E

SIN_CLASIFICAR = "Sin clasificar"


def normalizar(texto: str | None) -> str:
    sin_tildes = unicodedata.normalize("NFD", texto or "").encode("ascii", "ignore").decode()
    return " ".join(sin_tildes.lower().replace(",", " ").split())


# ------------------------------------------------------------------ geografía (INDEC)
REGIONES = {
    "Gran Buenos Aires": ("ciudad autonoma de buenos aires", "caba", "capital federal"),
    "Pampeana": ("buenos aires", "cordoba", "entre rios", "la pampa", "santa fe"),
    "Noroeste": ("catamarca", "jujuy", "la rioja", "salta", "santiago del estero", "tucuman"),
    "Noreste": ("chaco", "corrientes", "formosa", "misiones"),
    "Cuyo": ("mendoza", "san juan", "san luis"),
    "Patagonia": ("chubut", "neuquen", "rio negro", "santa cruz", "tierra del fuego"),
}
_REGION_DE = {p: r for r, provincias in REGIONES.items() for p in provincias}


def region_de(provincia: str | None) -> str:
    clave = normalizar(provincia)
    if clave.startswith("tierra del fuego"):
        clave = "tierra del fuego"
    return _REGION_DE.get(clave, SIN_CLASIFICAR)


# ------------------------------------------------------------------ patologías
FAMILIA_LISOSOMAL = "Enfermedades de depósito lisosomal"
GRUPOS_PATOLOGIA = (
    # (palabra que identifica la Patología en su nombre normalizado, grupo bioquímico)
    ("fabry", "Esfingolipidosis"), ("gaucher", "Esfingolipidosis"), ("asmd", "Esfingolipidosis"),
    ("esfingomielinasa", "Esfingolipidosis"), ("niemann", "Esfingolipidosis"),
    ("pompe", "Glucogenosis"),
    ("mucopolisacaridosis", "Mucopolisacaridosis"), ("mps", "Mucopolisacaridosis"),
)


def grupo_y_familia(patologia: str | None) -> tuple[str, str]:
    palabras = normalizar(patologia).split()
    for clave, grupo in GRUPOS_PATOLOGIA:
        if any(p == clave or p.startswith(clave) for p in palabras):
            return grupo, FAMILIA_LISOSOMAL
    return SIN_CLASIFICAR, SIN_CLASIFICAR


# ------------------------------------------------------------------ circuito del Estudio
PREANALITICA, ANALITICA, POSTANALITICA = "Preanalítica", "Analítica", "Postanalítica"
# estado → (etapa de la vista agrupada, fase, orden). Las etapas son las que ya usaba el tablero.
ETAPA_Y_FASE = {
    E.CREADO: ("Administración y pago", PREANALITICA, 1),
    E.POR_PAGAR: ("Administración y pago", PREANALITICA, 2),
    E.PENDIENTE_AUTORIZACION: ("Administración y pago", PREANALITICA, 3),
    E.TURNO_SACADO: ("Extracción", PREANALITICA, 4),
    E.LISTO_PARA_RETIRAR: ("Logística", PREANALITICA, 5),
    E.EN_VIAJE: ("Facility", PREANALITICA, 6),
    E.PROCESANDO: ("Facility", ANALITICA, 7),
    E.DATOS_RECIBIDOS: ("Análisis bioinformático", ANALITICA, 8),
    E.EN_ANALISIS: ("Análisis bioinformático", ANALITICA, 9),
    E.INFORMADO: ("Informado", POSTANALITICA, 10),
}

# Tramos medidos del circuito (orden → fase). El último tramo termina con el informe publicado: postanalítica.
FASE_TRAMO = {1: PREANALITICA, 2: PREANALITICA, 3: PREANALITICA, 4: PREANALITICA, 5: PREANALITICA,
              6: PREANALITICA, 7: PREANALITICA, 8: ANALITICA, 9: ANALITICA, 10: POSTANALITICA}

# Etapa de un Sample set → fase operativa del envío.
FASE_LOTE = {
    "Abierto (llenándose)": "Armado del lote",
    "Sin autorización del Ministerio": "Autorización",
    "Autorizado sin sellar": "Autorización",
    "Sellado sin retiro": "Despacho",
    "Retiro programado": "Despacho",
    "En viaje a la Facility": "Despacho",
}

# Estado logístico de la Muestra → dónde está físicamente.
UBICACION_MUESTRA = {
    "Listo para retirar": ("En el centro de extracción", 1),
    "En transporte al laboratorio central": ("En traslado al laboratorio central", 2),
    "Recibida en laboratorio central": ("En el laboratorio central", 3),
    "En viaje a la Facility de secuenciación": ("En la Facility de secuenciación", 4),
    "Siendo procesado en la Facility de secuenciación": ("En la Facility de secuenciación", 5),
}


def ubicacion_muestra(estado: str) -> tuple[str, int]:
    return UBICACION_MUESTRA.get(estado, (SIN_CLASIFICAR, 9))


# ------------------------------------------------------------------ economía
def medio_de_pago(origen: str | None) -> str:
    """`Pago.origen` (P-38) → medio visible."""
    return {"mercadopago": "Mercado Pago", "particular_tarjeta": "Tarjeta"}.get(origen or "", "Pago directo")


VIA_PARTICULAR, VIA_OBRA_SOCIAL = "Pago particular", "Obra social"


def plazo_y_modalidad(cuotas: int) -> tuple[str, str, str]:
    """Cuotas (P-40: 1, 3, 6 o 12) → (etiqueta, plazo, modalidad)."""
    etiqueta = f"{cuotas} cuota{'s' if cuotas != 1 else ''}"
    if cuotas <= 1:
        return "1 pago", "Contado", "Contado"
    if cuotas <= 3:
        return etiqueta, "Financiado corto (hasta 3 cuotas)", "Financiado"
    return etiqueta, "Financiado largo (6 cuotas o más)", "Financiado"


ESTADOS_CUPON = {"disponible": "Disponible", "medico": "Asignado al médico", "paciente": "Asignado al paciente",
                 "usado": "Usado"}


def situacion_cupon(estado: str, vencido: bool) -> str:
    if estado == "usado":
        return "Usado"
    return "Vencido sin usar" if vencido else "Vigente sin usar"


def banda_descuento(porcentaje) -> str:
    if porcentaje is None:
        return SIN_CLASIFICAR
    p = float(porcentaje)
    if p <= 10:
        return "Hasta 10 %"
    if p <= 25:
        return "11 a 25 %"
    if p <= 50:
        return "26 a 50 %"
    return "Más de 50 %"


# ------------------------------------------------------------------ clínica
ACMG = {
    "patogenica": ("Patogénica", "Patogénicas"),
    "probablemente_patogenica": ("Probablemente patogénica", "Patogénicas"),
    "vus": ("Significado incierto (VUS)", "Significado incierto"),
    "significado_incierto": ("Significado incierto (VUS)", "Significado incierto"),
    "probablemente_benigna": ("Probablemente benigna", "Benignas"),
    "benigna": ("Benigna", "Benignas"),
}


def clasificacion_acmg(valor: str | None) -> tuple[str, str]:
    """Clasificación guardada por el core → (etiqueta, grupo). Sin clasificación: P-35."""
    clave = normalizar(valor).replace(" ", "_")
    if not clave:
        return "Sin clasificación", "Sin clasificación"
    return ACMG.get(clave, ((valor or "").strip(), SIN_CLASIFICAR))


# rango, grupo, orden. Edad al alta del Estudio (o del Paciente); nunca se guarda la fecha de nacimiento.
RANGOS_EDAD = (
    ("Menor de 4 meses", "Pediátrico", 1), ("4 meses a 1 año", "Pediátrico", 2), ("2 a 11 años", "Pediátrico", 3),
    ("12 a 17 años", "Pediátrico", 4), ("18 a 39 años", "Adulto", 5), ("40 a 64 años", "Adulto", 6),
    ("65 años o más", "Adulto", 7),
)
SIN_EDAD = ("Sin dato", "Sin dato", 9)


def rango_etario(nacimiento: date | None, referencia: date) -> str:
    if nacimiento is None or referencia < nacimiento:
        return SIN_EDAD[0]
    meses = (referencia.year - nacimiento.year) * 12 + referencia.month - nacimiento.month
    if referencia.day < nacimiento.day:
        meses -= 1
    anios = meses // 12
    if meses < 4:
        return RANGOS_EDAD[0][0]
    if anios < 2:
        return RANGOS_EDAD[1][0]
    if anios < 12:
        return RANGOS_EDAD[2][0]
    if anios < 18:
        return RANGOS_EDAD[3][0]
    if anios < 40:
        return RANGOS_EDAD[4][0]
    if anios < 65:
        return RANGOS_EDAD[5][0]
    return RANGOS_EDAD[6][0]


# ------------------------------------------------------------------ sistema
TIPO_ROL = {
    "Paciente": "Pacientes",
    "Médico tratante": "Médicos tratantes",
}
PERSONAL_DEL_LABORATORIO = "Personal del laboratorio"


def tipo_de_rol(rol: str | None) -> str:
    return TIPO_ROL.get(rol or "", PERSONAL_DEL_LABORATORIO if rol else SIN_CLASIFICAR)


PROCESO_AVISO = {
    "Credenciales iniciales": "Cuentas y acceso",
    "Autorización de obra social": "Gestión económica",
    "Plazo de pago vencido": "Gestión económica",
    "Remuestreo": "Extracción y muestras",
    "Datos crudos recibidos": "Resultados",
    "Informe disponible": "Resultados",
}

AREA_BANDEJA = {
    "Generación de presupuesto": "Gestión económica",
    "Registro de decisión de obra social": "Gestión económica",
    "Sample sets autorizados por sellar": "Envíos a la Facility",
    "Retiro de FedEx por programar": "Envíos a la Facility",
    "Esperando Autorización del Ministerio": "Envíos a la Facility",
}


def franja_horaria(hora: int) -> str:
    return "Mañana (9 a 13 h)" if hora < 13 else "Tarde (13 a 18 h)"
