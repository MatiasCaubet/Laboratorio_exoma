"""Tareas del sistema que en la demo se disparan con un botón del Administrativo (CT, instrucción del usuario del
2026-12-08). Solo existen con `settings.SIMULACIONES_DEMO`. No agregan reglas: llaman a los mismos servicios que
los comandos de simulación (P-10, D-24, D-17, P-26, D-43/P-68, D-42). No hay cron ni Celery."""
from datetime import date

from django.utils import timezone

from config.simulaciones import requiere_simulaciones
from usuarios.roles import ADMINISTRATIVO
from usuarios.services import requiere_rol


def _habilitar(actor) -> None:
    requiere_simulaciones()
    requiere_rol(actor, ADMINISTRATIVO)


def registrar_inasistencias(*, actor) -> str:
    """P-10 (CT): turnos vencidos sin Muestra; con más de 5 inasistencias el Estudio vuelve a Por pagar (D-16)."""
    from extracciones.services import registrar_inasistencias as registrar
    _habilitar(actor)
    resultado = registrar(ahora=timezone.now())
    vuelven = len(resultado["vuelven_a_por_pagar"])
    return (f"Inasistencias registradas: {resultado['inasistencias']}. "
            f"Estudios que vuelven a Por pagar: {vuelven}.")


def consultar_retiros_fedex(*, actor) -> str:
    from logistica.services import consultar_retiros_fedex as consultar
    _habilitar(actor)
    resultado = consultar()
    texto = f"Lotes retirados por FedEx: {resultado['retirados']}."
    if resultado["errores"]:
        texto += f" No se pudieron consultar {resultado['errores']} lote(s)."
    return texto


def reintentar_autorizaciones_ministerio(*, actor) -> str:
    from logistica.services import reintentar_autorizaciones_ministerio as reintentar
    _habilitar(actor)
    return f"Lotes enviados de nuevo al Ministerio: {reintentar()}."


def generar_orden_del_dia(*, actor, id_provincia: int, fecha: date) -> str:
    from logistica.services import generar_orden_del_dia_de_provincia
    _habilitar(actor)
    resultado = generar_orden_del_dia_de_provincia(id_provincia=id_provincia, fecha=fecha)
    return (f"Orden del día de {resultado['transportista']} para el {fecha:%d/%m/%Y}: "
            f"{resultado['paradas']} centro(s).")


def avisar_plazos_vencidos(*, actor) -> str:
    from gestion_economica.services import avisar_plazos_vencidos as avisar
    _habilitar(actor)
    resultado = avisar()
    texto = (f"Estudios con el plazo de pago vencido: {resultado['vencidos']}. "
             f"Avisos nuevos: {resultado['avisados']}.")
    if resultado["errores"]:
        texto += f" No se pudieron procesar {resultado['errores']} estudio(s)."
    return texto


def actualizar_feriados(*, actor) -> str:
    """D-42: fuerza la descarga del calendario oficial del año actual y el siguiente."""
    from extracciones import calendario
    _habilitar(actor)
    actual = timezone.localdate().year
    partes = []
    for anio in (actual, actual + 1):
        registro = calendario.actualizar_anio(anio, forzar=True)
        if registro is None or registro.actualizado_en is None:
            partes.append(f"{anio}: sin respuesta del sitio")
        elif not registro.publicado:
            partes.append(f"{anio}: todavía no publicado")
        elif registro.ultimo_intento and registro.actualizado_en < registro.ultimo_intento:
            partes.append(f"{anio}: sin respuesta, se conserva la copia anterior")
        else:
            bloquean = sum(f["tipo"] in calendario.TIPOS_QUE_BLOQUEAN for f in registro.feriados)
            partes.append(f"{anio}: {bloquean} feriados que bloquean turnos")
    return "Calendario de feriados. " + "; ".join(partes) + "."
