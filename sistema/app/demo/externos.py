"""Seed de la demo conectado a los módulos reales (instrucción del usuario del 2026-12-14; plan
`plans/features/demo/plan-seed-conectado.md`).

Dos momentos:
- `catalogo_externo()`, **antes** de la transacción de la carga: lee de Apigen los Genes de cada Patología, el
  conjunto de Hallazgos secundarios y variantes reales, y del módulo de Obras sociales su catálogo. Solo lecturas.
- `conectar()`, **después** del commit: crea en los módulos externos lo que los escenarios dejaron pendiente
  (Solicitudes de obra social y su decisión por las URL de simulación de la cátedra, D-25/P-60; el retiro de FedEx del
  lote con retiro a futuro, D-24; los avisos por correo, D-50) y devuelve los avisos de lo que no se pudo.

Lo que no tiene API (Ministerio, Facility, bot de mensajería: P-02, P-03, P-16) sigue con el simulador interno y no se
presenta como respuesta de un sistema externo. Las claves de idempotencia de los avisos llevan una marca de la carga,
porque cada carga reinicia los identificadores locales (P-56, tensión registrada en DECISIONES).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from django.utils import timezone

from config.errores import ErrorDeDominio, ErrorDeIntegracion

logger = logging.getLogger(__name__)

LUGAR_RETIRO = "Laboratorio central, La Plata"
CLASES_VARIANTE = ("patogenica", "probablemente_patogenica", "vus", "benigna")
VARIANTES_POR_CLASE = 2
OBRAS_SOCIALES_DEMO = 4


@dataclass
class CatalogoExterno:
    genes: dict[str, list[str]]                       # nombre de la Patología → símbolos (Apigen)
    hallazgos: list[str]                              # conjunto de Hallazgos secundarios (Apigen)
    variantes: dict[str, list[tuple[str, str]]]       # símbolo → [(identificador, clasificación)] (Apigen)
    obras_sociales: list[tuple[str, str, int]]        # [(id del módulo, nombre, % de cobertura informado)]
    sintomas: dict[str, tuple[str, str | None]]       # SCTID → (término preferido, publicación) según SNOMED


def catalogo_externo(patologias, catalogo_clinico) -> CatalogoExterno:
    """Lecturas de Apigen, Obras sociales y SNOMED, fuera de toda transacción. Un error de integración sube: sin
    catálogo real no se carga la demo."""
    from estudios.services import _simbolos_hallazgos_secundarios_apigen, _simbolos_obligatorios_apigen
    from integraciones import obtener_cliente

    apigen = obtener_cliente("apigen")
    genes = {p.nombre: _simbolos_obligatorios_apigen(p, cliente=apigen)[0] for p in patologias}
    hallazgos = _simbolos_hallazgos_secundarios_apigen(cliente=apigen)      # mismo criterio que el core (D-13)
    variantes = {}
    for simbolo in dict.fromkeys(s for lista in genes.values() for s in lista):
        variantes[simbolo] = [
            (v.identificador, v.clasificacion)
            for clase in CLASES_VARIANTE
            for v in apigen.variantes_por_gen(simbolo, limite=VARIANTES_POR_CLASE, clasificacion=clase).variantes
        ]
    catalogo = obtener_cliente("obras_sociales").listar_obras_sociales(por_pagina=100).obras_sociales
    # Cobertura parcial (entre 1 y 99 %): los escenarios muestran el saldo que paga el Paciente (D-36, D-38).
    parciales = [o for o in catalogo if o.porcentaje_cobertura_informado and 0 < o.porcentaje_cobertura_informado < 100]
    elegidas = (parciales or catalogo)[:OBRAS_SOCIALES_DEMO]
    if not elegidas:
        raise ErrorDeDominio("El módulo de Obras sociales no devolvió ninguna obra social.")
    obras = [(o.id, o.nombre, int(o.porcentaje_cobertura_informado or 0)) for o in elegidas]
    return CatalogoExterno(genes=genes, hallazgos=hallazgos, variantes=variantes, obras_sociales=obras,
                           sintomas=sintomas_snomed(catalogo_clinico))


def sintomas_snomed(catalogo_clinico) -> dict[str, tuple[str, str | None]]:
    """Síntomas confirmados en SNOMED (P-33), con el mismo criterio que `_registrar_sintomas_snomed`: el SCTID tiene
    que volver en la búsqueda por su término; se guarda lo que informa SNOMED."""
    from integraciones import obtener_cliente
    from integraciones.snomed.protocolo import LIMITE_MAXIMO

    snomed = obtener_cliente("snomed")
    sintomas = {}
    for patologia in catalogo_clinico["patologias"]:
        for sintoma in patologia["sintomas"]:
            sctid = str(sintoma["sctid"])
            if sctid in sintomas:
                continue
            resultado = snomed.buscar_sintomas(sintoma["termino_preferido"], LIMITE_MAXIMO)
            candidato = next((c for c in resultado.resultados if str(c.sctid) == sctid), None)
            if candidato is None:
                raise ErrorDeDominio(f"SNOMED no confirmó el síntoma {sctid} del catálogo de la demo.")
            sintomas[sctid] = (candidato.termino_preferido, resultado.publicacion)
    return sintomas


# ------------------------------------------------------------------------------------------- pendientes externos
@dataclass
class Pendientes:
    """Lo que los escenarios dejan para crear en los módulos externos después del commit."""
    solicitudes: list[dict] = field(default_factory=list)   # {id_solicitud, decision, porcentaje, motivo}
    retiros: list[tuple[int, object]] = field(default_factory=list)   # (id_lote, fecha y hora futura)
    avisos: list[tuple[str, int]] = field(default_factory=list)       # (tipo, id_estudio)


def conectar(pendientes: Pendientes, *, administrativo, marca: str) -> list[str]:
    """Crea en los módulos reales lo pendiente. Cada falla queda en el log y vuelve como aviso: no deshace la carga,
    que ya está guardada; la guía indica volver a cargar la demo si un módulo no respondió."""
    avisos = []
    avisos += _solicitudes(pendientes.solicitudes)
    avisos += _retiros(pendientes.retiros, administrativo)
    avisos += _avisos(pendientes.avisos, marca)
    return avisos


def _solicitudes(solicitudes) -> list[str]:
    from gestion_economica.models import Solicitud
    from gestion_economica.services import fecha_para_solicitud_externa
    from integraciones import obtener_cliente

    cliente = obtener_cliente("obras_sociales")
    fallidas = 0
    for item in solicitudes:
        solicitud = Solicitud.objects.select_related("referencia_externa__id_paciente__id_usuario__id_persona",
                                                     "id_obra_social").get(pk=item["id_solicitud"])
        estudio = solicitud.referencia_externa
        persona = estudio.id_paciente.id_usuario.id_persona
        try:
            externa = cliente.crear_solicitud(
                obra_social_id=solicitud.id_obra_social.id_externo,
                paciente_nombre=f"{persona.nombre} {persona.apellido}",
                fecha=fecha_para_solicitud_externa(),            # P-58: el módulo registra la fecha de hoy
                referencia_externa=str(estudio.pk),
            )
            Solicitud.objects.filter(pk=solicitud.pk).update(
                id_solicitud_externa=externa.id, url_autorizar=externa.urls_simulacion["autorizar"] or None,
                url_rechazar=externa.urls_simulacion["rechazar"] or None)
            if item["decision"] == "Autorizada":
                cliente.autorizar_solicitud(url_autorizar=externa.urls_simulacion["autorizar"],
                                            porcentaje=item["porcentaje"])
            elif item["decision"] == "Rechazada":
                cliente.rechazar_solicitud(url_rechazar=externa.urls_simulacion["rechazar"], motivo=item["motivo"])
        except (ErrorDeIntegracion, ErrorDeDominio):
            fallidas += 1
            logger.exception("No se pudo crear en el módulo de Obras sociales la solicitud del estudio %s.",
                             estudio.pk)
    if fallidas:
        return [f"El módulo de Obras sociales no registró {fallidas} solicitud(es): volvé a cargar la demo."]
    return []


def _retiros(retiros, administrativo) -> list[str]:
    from logistica.models import SampleSet
    from logistica.services import programar_retiro

    avisos = []
    for id_lote, cuando in retiros:
        try:
            programar_retiro(actor=administrativo, id_lote=id_lote, fecha_hora=cuando, lugar=LUGAR_RETIRO)
        except (ErrorDeIntegracion, ErrorDeDominio):
            logger.exception("No se pudo programar en FedEx el retiro del lote %s.", id_lote)
            lote = SampleSet.objects.get(pk=id_lote)
            if lote.fecha_hora_retiro_fedex and not lote.id_retiro_fedex:
                # Solicitud iniciada con resultado incierto: queda para conciliar y la pantalla no la reemite.
                avisos.append("FedEx no confirmó el retiro programado de un lote: volvé a cargar la demo.")
            else:
                avisos.append("FedEx no registró el retiro programado de un lote: programalo desde «Ministerio, "
                              "FedEx y Facility».")
    return avisos


def _avisos(avisos, marca) -> list[str]:
    """Los avisos de los escenarios por el módulo de Avisos real, con los mismos textos y destinatarios que el core
    (D-50: Paciente con copia al Tutor del menor y Médico en pedidos separados)."""
    from estudios.models import Estudio
    from gestion_economica.models import Autorizacion
    from gestion_economica.services import _avisar_autorizacion, avisar_plazo_vencido
    from notificaciones import catalogo
    from notificaciones.models import Aviso
    from notificaciones.services import avisar, avisar_paciente_y_medico
    from usuarios.models import Usuario
    from usuarios.roles import BIOINFORMATICO

    rechazados = 0
    for tipo, id_estudio in avisos:
        estudio = Estudio.objects.select_related("id_paciente__id_usuario__id_persona", "id_usuario").get(pk=id_estudio)
        clave = f"demo-{marca}-{tipo}-{id_estudio}"
        if tipo in ("plazo-vencido", "autorizacion"):
            # Emisores del core: encolan con on_commit, que fuera de una transacción envía en el acto. Su resultado
            # se lee del Aviso registrado.
            if tipo == "plazo-vencido":
                avisar_plazo_vencido(estudio)
                evento = catalogo.PLAZO_VENCIDO
            else:                                        # mismo texto y destinatarios que el core (D-36/D-38, D-50)
                autorizacion = Autorizacion.objects.filter(id_estudio=estudio, resultado="Autorizada").latest("pk")
                _avisar_autorizacion(estudio, autorizacion, clave=clave)
                evento = catalogo.AUTORIZACION_OS
            fallido = Aviso.objects.filter(id_estudio=estudio, evento=evento, estado=Aviso.Estado.FALLIDO).exists()
            rechazados += 1 if fallido else 0
            continue
        if tipo == "datos-crudos":
            bios = list(Usuario.objects.select_related("id_persona").filter(id_rol__nombre=BIOINFORMATICO))
            asunto, mensaje = catalogo.datos_crudos(estudio)
            enviado = avisar(evento=catalogo.DATOS_CRUDOS, usuarios=bios, asunto=asunto, mensaje=mensaje,
                             clave=clave, estudio=estudio)
        else:
            evento, texto = {
                "remuestreo": (catalogo.REMUESTREO, catalogo.remuestreo_insuficiente),
                "inutilizable": (catalogo.REMUESTREO, catalogo.remuestreo_inutilizable),
                "informe": (catalogo.INFORME_DISPONIBLE, catalogo.informe_disponible),
            }[tipo]
            asunto, mensaje = texto(estudio)
            enviado = avisar_paciente_y_medico(evento=evento, estudio=estudio, asunto=asunto, mensaje=mensaje,
                                               clave=clave)
        rechazados += 0 if enviado else 1
    if rechazados:
        return [f"El módulo de Avisos no aceptó {rechazados} aviso(s): se pueden reintentar con «Reintentar avisos "
                "fallidos»."]
    return []
