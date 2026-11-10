"""
Servicios de negocio del módulo logistica.
Reglas de dominio trazadas a D-08, D-18, D-24, N-01, V10-V14, ESC-19..ESC-23, ESC-44, ESC-45, ESC-71, ESC-72.
Pendientes visibles:
- P-03 señal/evento recepción/inicio Facility
- P-11 optimización rutas deseable
- P-18 actor cierre físico y señal sellado lote
- P-23 catálogo actividades, bandeja compartida/asignada, intervención ministerial
- P-24 orden selección muestras entre lotes incompletos
- P-26 quién arma Orden del día y cuándo queda fija
- P-27 quién da de alta/mantiene Centros de extracción y Provincias y dirección
"""

from typing import List

# Orden del día
def obtener_orden_dia(transportista_id: int, fecha: str):
    """
    ESC-19. Transportista consulta Orden del día.
    O34 Orden del día, S07 Transportista.
    P-26 quién arma la Orden y cuándo queda fija.
    """
    raise NotImplementedError("Pendiente models y definición P-26")


def registrar_recogida(muestra_id: int, parada_id: int, hora_recogida: str):
    """
    V10 Recoger Muestra. Estado pasa a En transporte al laboratorio central E08.
    """
    raise NotImplementedError("Pendiente models")


def registrar_llegada(muestra_id: int, hora_llegada: str, volumen_ml: float | None = None):
    """
    V11 Registrar llegada de Muestras. Estado Recibida en laboratorio central E09.
    Dispara armado/completado automático de Sample sets D-18.
    """
    raise NotImplementedError("Pendiente models y lógica de armado automático V12")


def armar_sample_set(muestras_ids: List[int]):
    """
    V12 Armar Sample set. Capacidad normal 10, conserva origen, mezcla Transportistas.
    CT-04 una Muestra no va a dos lotes, CT-05 capacidad concurrente.
    Pompe urgente <4 meses sale con muestras disponibles D-08.
    Pendiente P-24 orden de selección entre lotes incompletos.
    Pendiente P-18 actor cierre físico y señal de sellado.
    """
    raise NotImplementedError("Pendiente models y P-24 / P-18")


def generar_csv_ministerio(sample_set_id: int):
    """
    V13 Obtener Autorización del Ministerio. Genera CSV del lote O45.
    P-23 intervención administrativa.
    """
    raise NotImplementedError("Pendiente models")


def programar_retiro_fedex(sample_set_id: int, fecha: str, hora: str, lugar: str):
    """
    V14 Programar retiro de FedEx. Administrativo registra fecha/hora 9-18.
    D-24 contrato: sistema guarda URL devuelta por FedEx para consultar estado.
    """
    raise NotImplementedError("Pendiente models y contrato D-24")


def actualizar_estado_fedex(sample_set_id: int, url_estado: str):
    """
    Impacto de FedEx desde URL de estado. Actualiza estado a En viaje a la Facility E13.
    P-03 señal de recepción/inicio en Facility.
    """
    raise NotImplementedError("Pendiente models y P-03")
