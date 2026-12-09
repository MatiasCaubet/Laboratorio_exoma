"""Datos base del seed funcional de la demo (`cargar_demo`). **Solo base local de desarrollo.**

Todo es ficticio: nombres argentinos inventados, DNIs de un rango propio (9902xxxx), correos en un dominio que no
existe y Centros con nombres genéricos (no son instituciones reales). Las obras sociales salen del catálogo del
módulo (stub de la cátedra) y los Genes, del stub de Apigen.

La contraseña de todas las cuentas de la demo es un valor de prueba del proyecto. No se imprime: se consulta acá.
"""
from __future__ import annotations

from decimal import Decimal

MARCA_DNI = "9902"                 # Personas de los escenarios y del personal
MARCA_DNI_HISTORIA = "9903"        # Pacientes de la historia del tablero (sin contraseña utilizable)
DOMINIO = "demo.genomit.local"
CONTRASENA_DEMO = "demo1234"

PROVINCIAS = (
    "Buenos Aires", "Ciudad Autónoma de Buenos Aires", "Catamarca", "Chaco", "Chubut", "Córdoba", "Corrientes",
    "Entre Ríos", "Formosa", "Jujuy", "La Pampa", "La Rioja", "Mendoza", "Misiones", "Neuquén", "Río Negro",
    "Salta", "San Juan", "San Luis", "Santa Cruz", "Santa Fe", "Santiago del Estero", "Tierra del Fuego", "Tucumán",
)
ESPECIALIDADES = ("Genética médica", "Pediatría", "Neurología", "Clínica médica", "Cardiología", "Nefrología")

# (nombre, dirección, provincia, lat, lon). Nombres genéricos y direcciones inventadas.
CENTROS = (
    ("Centro de Extracción La Plata Centro", "Calle 7 nº 1240, La Plata", "Buenos Aires", -34.9205, -57.9536),
    ("Centro de Extracción City Bell", "Cantilo 455, City Bell", "Buenos Aires", -34.8720, -58.0475),
    ("Centro de Extracción Quilmes", "Rivadavia 980, Quilmes", "Buenos Aires", -34.7230, -58.2540),
    ("Centro de Extracción Mar del Plata", "Av. Colón 2650, Mar del Plata", "Buenos Aires", -38.0055, -57.5426),
    ("Centro de Extracción Córdoba Nueva Córdoba", "Av. Hipólito Yrigoyen 380, Córdoba", "Córdoba", -31.4245, -64.1860),
    ("Centro de Extracción Villa Carlos Paz", "Av. San Martín 1120, Villa Carlos Paz", "Córdoba", -31.4241, -64.4978),
    ("Centro de Extracción Río Cuarto", "Constitución 760, Río Cuarto", "Córdoba", -33.1235, -64.3493),
    ("Centro de Extracción Rosario Centro", "Córdoba 1550, Rosario", "Santa Fe", -32.9470, -60.6390),
    ("Centro de Extracción Santa Fe Capital", "San Martín 2840, Santa Fe", "Santa Fe", -31.6390, -60.7020),
)

# Personal: (login, nombre, apellido, rol, extra). Los logins son fáciles de dictar en la demo.
MEDICOS = (
    ("dra.benitez", "Laura", "Benítez", {"matricula": "MP 41210", "especialidades": ("Genética médica",)}),
    ("dr.quiroga", "Martín", "Quiroga", {"matricula": "MP 38877", "especialidades": ("Pediatría", "Genética médica")}),
    ("dra.ledesma", "Sofía", "Ledesma", {"matricula": "MN 120554", "especialidades": ("Neurología",)}),
)
ADMINISTRATIVOS = (("admin.romero", "Carolina", "Romero"), ("admin.paz", "Federico", "Paz"))
BIOINFORMATICOS = (("bio.paredes", "Ignacio", "Paredes"), ("bio.castillo", "Natalia", "Castillo"))
GERENTE = ("gerente.alonso", "Ricardo", "Alonso")
# El Módulo de cupones (Grupo 4) admite un solo gerente por grupo (P-70) y lo identifica por nuestro id_usuario: el
# primer lote del grupo lo generó el usuario 5. La demo crea al gerente con ese id para que el módulo lo acepte.
# Si el módulo registra otro gerente, cambiar este valor (o pasar --gerente-id-cupones).
GERENTE_ID_CUPONES = 5
DIRECTOR = ("direccion.vidal", "Mónica", "Vidal")
# Un Transportista por Provincia con Centros (D-33, S07).
TRANSPORTISTAS = (
    ("transporte.ba", "Hernán", "Suárez", "Buenos Aires"),
    ("transporte.cba", "Gabriela", "Luna", "Córdoba"),
    ("transporte.sf", "Leandro", "Ferreyra", "Santa Fe"),
)

# Genes por Patología (stub de Apigen) y de hallazgos secundarios.
GENES_POR_PATOLOGIA = {
    "Fabry": ("GLA",), "Pompe": ("GAA",), "Gaucher": ("GBA1",), "Mucopolisacaridosis I": ("IDUA",), "ASMD": ("SMPD1",),
}
GENES_HALLAZGOS = ("BRCA1", "BRCA2")
# Variantes con el mismo formato y clasificaciones que el stub de Apigen (ficticias, marcadas «SIM»).
CLASIFICACIONES = ("patogenica", "probablemente_patogenica", "vus", "benigna")


def variantes_de(gen: str) -> list[tuple[str, str]]:
    return [(f"{gen}:c.{100 + i}SIM>T", CLASIFICACIONES[i % len(CLASIFICACIONES)]) for i in range(8)]


# Obras sociales del catálogo del módulo (stub): (id externo, porcentaje de cobertura).
OBRAS_SOCIALES = (("sim-os-001", Decimal("80")), ("sim-os-003", Decimal("70")),
                  ("sim-os-006", Decimal("50")), ("sim-os-010", Decimal("40")))

IMPORTE_BASE = Decimal("500")      # Análisis §2: USD 500 hasta 5 Genes; USD 30 por Gen adicional
