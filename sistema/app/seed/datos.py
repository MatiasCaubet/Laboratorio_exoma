"""Datos base del seed del laboratorio (`cargar_seed`). **Solo base local de desarrollo.**

Las personas son ficticias (nombres argentinos inventados y DNIs de un rango propio, 9902xxxx). Todo lo demás sale de
las fuentes reales: los Centros de extracción tienen las coordenadas de `docs/cordenadasCentros.txt` y su ubicación es
la dirección que corresponde a cada punto; Genes, variantes y obras sociales se leen de las APIs (`seed/externos.py`);
las Obras sociales de cobertura total y parcial son las del catálogo del módulo (IOMA al 100 %).

Los correos de todas las cuentas son alias de la casilla de prueba del grupo (`CASILLA_SEED`): ningún aviso sale a una
persona real. La contraseña de todas las cuentas es un valor de prueba del proyecto y no se imprime al cargar.
"""
from __future__ import annotations

from decimal import Decimal

MARCA_DNI = "9902"                 # DNI de todas las Personas del seed (rango sin personas reales)
CONTRASENA_SEED = "Exoma-Seed-2026"
CASILLA_SEED = "notificacionesgrupo04@gmail.com"      # casilla de prueba del grupo (alias con «+» por persona)

PROVINCIAS = (
    "Buenos Aires", "Ciudad Autónoma de Buenos Aires", "Catamarca", "Chaco", "Chubut", "Córdoba", "Corrientes",
    "Entre Ríos", "Formosa", "Jujuy", "La Pampa", "La Rioja", "Mendoza", "Misiones", "Neuquén", "Río Negro",
    "Salta", "San Juan", "San Luis", "Santa Cruz", "Santa Fe", "Santiago del Estero", "Tierra del Fuego", "Tucumán",
)
ESPECIALIDADES = ("Genética médica", "Pediatría", "Neurología", "Clínica médica", "Cardiología", "Nefrología")

# Laboratorio central (La Plata, Plaza Dardo Rocha): origen y destino de las Órdenes del día. Es el valor por defecto
# de `settings.LABORATORIO_CENTRAL`.
LABORATORIO_CENTRAL = (-34.921704, -57.941012)

# (clave, nombre, ubicación, provincia, lat, lon): coordenadas de `docs/cordenadasCentros.txt`; la ubicación es la
# calle y la localidad de cada punto, sin número (no se inventan alturas).
CENTROS = (
    ("munro", "Centro de Extracción Munro", "Cazadores de Coquimbo, Munro, Vicente López", "Buenos Aires",
     -34.520034, -58.518733),
    ("mar_del_plata", "Centro de Extracción Mar del Plata", "Salta, Plaza Peralta Ramos, Mar del Plata",
     "Buenos Aires", -38.006093, -57.562005),
    ("berisso", "Centro de Extracción Berisso", "Calle 163, Villa San Carlos, Berisso", "Buenos Aires",
     -34.875098, -57.881115),
    ("laferrere", "Centro de Extracción Gregorio de Laferrere", "Raulíes, Villa Adriana, Gregorio de Laferrere, La Matanza",
     "Buenos Aires", -34.754677, -58.597656),
    ("cordoba", "Centro de Extracción Córdoba Centro", "Avenida General Paz, Centro, Córdoba", "Córdoba",
     -31.413169, -64.186328),
    ("villa_maria", "Centro de Extracción Villa María", "Peatonal San Martín, Centro, Villa María", "Córdoba",
     -32.412135, -63.242752),
)

# Personal: (login, nombre, apellido). Un usuario por rol, más un segundo Médico para mostrar el alcance propio.
MEDICOS = (
    ("medico-01", "Laura", "Benítez", {"matricula": "MP 41210", "especialidades": ("Genética médica",)}),
    ("medico-02", "Martín", "Quiroga", {"matricula": "MP 38877", "especialidades": ("Pediatría", "Genética médica")}),
)
ADMINISTRATIVO = ("admin-01", "Carolina", "Romero")
GERENTE = ("gerente-01", "Ricardo", "Alonso")
# El Módulo de cupones (Grupo 4) admite un solo gerente por grupo (P-70) y lo identifica por nuestro id_usuario: el
# primer lote del grupo lo generó el usuario 5. El seed crea al gerente con ese id para que el módulo lo acepte.
GERENTE_ID_CUPONES = 5
DIRECTOR = ("director-01", "Mónica", "Vidal")
BIOINFORMATICO = ("bioinf-01", "Ignacio", "Paredes")
TRANSPORTISTAS = (
    ("transp-cba", "Gabriela", "Luna", "Córdoba"),
    ("transp-bsas", "Hernán", "Suárez", "Buenos Aires"),
)

CLASIFICACIONES = ("patogenica", "probablemente_patogenica", "vus", "benigna")

# Obras sociales del catálogo del módulo: la de cobertura total y la de cobertura del 75 %.
COBERTURA_TOTAL = 100
COBERTURA_PARCIAL = 75

IMPORTE_BASE = Decimal("500")      # USD 500 hasta 5 Genes; USD 30 por Gen adicional (`emitir_presupuesto`)
GENES_INCLUIDOS = 5
IMPORTE_POR_GEN_ADICIONAL = Decimal("30")


def importe_presupuesto(cantidad_genes: int) -> Decimal:
    """Mismo cálculo que `gestion_economica.services.emitir_presupuesto`."""
    return IMPORTE_BASE + IMPORTE_POR_GEN_ADICIONAL * max(0, cantidad_genes - GENES_INCLUIDOS)


def correo(etiqueta: str) -> str:
    usuario, dominio = CASILLA_SEED.split("@")
    return f"{usuario}+{etiqueta}@{dominio}".lower()


# Nombres de los Pacientes de relleno (los que completan lotes): no coinciden con los de los casos.
NOMBRES_RELLENO = ("Lucía", "Mateo", "Sofía", "Benjamín", "Martina", "Thiago", "Catalina", "Dante", "Julia", "Ian",
                   "Abril", "Bautista", "Delfina", "Nicolás", "Renata", "Felipe", "Olivia", "Alan", "Pilar", "Ezequiel",
                   "Candela", "Maximiliano", "Josefina", "Leandro")
APELLIDOS_RELLENO = ("Navarro", "Peralta", "Méndez", "Rojas", "Suárez", "Campos", "Domínguez", "Ibarra", "Luna",
                     "Maldonado", "Núñez", "Paz", "Quiroga", "Rivas", "Salazar", "Toledo", "Ugarte", "Vargas",
                     "Yáñez", "Zapata", "Bravo", "Cardozo", "Escobar", "Figueroa", "Godoy")
