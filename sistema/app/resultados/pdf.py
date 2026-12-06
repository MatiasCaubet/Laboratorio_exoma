"""Plantilla del Informe individual (O39). Contenido firme: resultado y variantes consignadas (O39 I7/I8).
Identificación, patologías, genes, clasificación y la leyenda final son CT de plantilla (plan fase 11)."""
from django.utils import timezone

from config.pdf import generar_pdf


def generar_informe_pdf(*, estudio, genes, variantes, resultado: str) -> bytes:
    paciente = estudio.id_paciente
    persona = paciente.id_usuario.id_persona
    medico = estudio.id_usuario.id_persona
    patologias = ", ".join(i.id_patologia.nombre for i in estudio.investiga_set.all()) or "-"
    lineas = [
        "GENOMIT - LABORATORIO CENTRAL DE EXOMA CLINICO",
        "Informe individual del estudio de exoma clinico",
        "",
        f"Estudio: EST-{estudio.id_estudio:04d}",
        f"Paciente: {persona.apellido}, {persona.nombre} - DNI {persona.dni or '-'}",
        f"Medico tratante: {medico.nombre} {medico.apellido}",
        f"Patologias sospechadas estudiadas: {patologias}",
        f"Genes analizados: {', '.join(genes) or '-'}",
        "",
        "Variantes consignadas:",
    ]
    if variantes:
        lineas += [f"  - {identificador} (clasificacion informada: {clasificacion})"
                   for identificador, clasificacion in variantes]
    else:
        lineas.append("  Sin variantes consignadas.")
    lineas += [
        "",
        f"Resultado consignado por el bioinformatico: {resultado}",
        "",
        f"Fecha de emision: {timezone.localtime():%d/%m/%Y %H:%M}",
        "El sistema no infiere diagnostico: el resultado lo consigna el bioinformatico.",
    ]
    return generar_pdf(lineas)
