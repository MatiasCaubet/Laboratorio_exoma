"""Primitivas del seed de la demo: personas, Estudios y cada paso del circuito con fechas pasadas coherentes.

Escriben directo (como `metricas.demo_historia`) y retroceden las fechas de auditoría con `update()`: solo para la
base local. Donde el core ya tiene la pieza se reutiliza tal cual: RegistroFinanciero (`_registrar_pago`,
`_registrar_decision_autorizacion_interno`), CSV y Autorización del Ministerio (`solicitar_autorizacion_ministerio`,
simulador: no hay API), datos crudos (simulador de la Facility: no hay API), PDF del informe (`pdf_del_informe`) y
Familiograma. Lo que va a un módulo externo con API (solicitudes de obra social y su decisión, retiro de FedEx futuro,
avisos por correo) se anota en `self.pendientes` y se crea después del commit (`demo/externos.py`).
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.contrib.auth.hashers import make_password
from django.core.files.base import ContentFile
from django.utils import timezone

from config.pdf import generar_pdf
from estudios.estados import EstadoEstudio as E
from estudios.models import (
    CambioDeEstado, DiagnosticoPresuntivo, Estudio, Incluye, Investiga, Presentar,
    SeRegistran,
)
from extracciones.calendario import es_feriado
from extracciones.models import CambioEstadoMuestra, Muestra, Turno
from gestion_economica.integridad import _registrar_pago
from gestion_economica.models import Autorizacion, Pago, Presupuesto, RegistroFinanciero, Solicitud, SolicitudEstado
from logistica.models import CambioEstadoSampleSet, SampleSet
from metricas.demo_historia import fechar
from pacientes.models import Paciente
from resultados.models import Informe
from usuarios.models import Persona, Usuario

from . import datos
from .externos import Pendientes

L = Muestra.EstadoLogistico


def es_habil(dia: date) -> bool:
    return dia.weekday() < 5 and not es_feriado(dia, consultar=False)


def habil_desde(dia: date) -> date:
    while not es_habil(dia):
        dia += timedelta(days=1)
    return dia


def habiles_atras(dia: date, n: int) -> date:
    """El n-ésimo día hábil anterior a `dia`."""
    while n > 0:
        dia -= timedelta(days=1)
        if es_habil(dia):
            n -= 1
    return dia


def momento(dia: date, hora: int, minuto: int = 0) -> datetime:
    return timezone.make_aware(datetime.combine(dia, time(hora, minuto)))


def momento_autorizacion(listo: datetime, ahora: datetime) -> datetime:
    """Autorización del Ministerio un día después de `listo`, pero nunca después de ahora: si el lote quedó listo hace
    poco, cae a mitad de camino entre los dos (siempre posterior a `listo`)."""
    tope = max(ahora - timedelta(minutes=5), listo + (ahora - listo) / 2)
    return min(listo + timedelta(days=1), tope)


def momentos_pompe(ultima_resto: datetime | None, ahora: datetime, *, pompe: datetime, incompleto: datetime):
    """Llegada de la Muestra Pompe urgente, momento en que su lote queda listo y llegada del lote incompleto.
    `pompe` e `incompleto` son los momentos deseados; se respetan siempre que entren en
    ultima_resto < llegada Pompe < listo < llegada del incompleto < ahora (D-18/D-08: el lote Pompe cierra el lote
    abierto con el resto y el incompleto se forma después). Si no entran, los márgenes se achican a fracciones."""
    if ultima_resto is not None:
        pompe = min(max(pompe, ultima_resto + timedelta(minutes=30)), ultima_resto + (ahora - ultima_resto) / 3)
    incompleto = min(max(incompleto, pompe + timedelta(hours=2)), pompe + (ahora - pompe) / 2)
    listo = min(pompe + timedelta(minutes=1), pompe + (incompleto - pompe) / 4)
    return pompe, listo, incompleto


class Constructor:
    def __init__(self, *, ahora, dia, rol_paciente, patologias, genes, genes_hallazgos, variantes, obras_sociales,
                 sintomas):
        self.ahora, self.dia = ahora, dia
        self.rol_paciente = rol_paciente
        self.patologias, self.genes, self.genes_hallazgos = patologias, genes, genes_hallazgos
        self.variantes, self.obras_sociales, self.sintomas = variantes, obras_sociales, sintomas
        self._siguiente_dni = 1000
        self._siguiente_paciente = 0           # usuario de los Pacientes: paciente1, paciente2, …
        self.turnos_tomados = set()
        self.pendientes = Pendientes()

    # ------------------------------------------------------------------ personas
    def persona(self, nombre, apellido, *, correo=None, telefono=None):
        self._siguiente_dni += 1
        dni = f"{datos.MARCA_DNI}{self._siguiente_dni:04d}"
        mail = datos.correo(correo) if correo else None
        return Persona.objects.create(dni=dni, nombre=nombre, apellido=apellido, correo=mail,
                                      telefono=telefono or f"221 4{self._siguiente_dni:06d}"[:12])

    def paciente(self, nombre, apellido, *, nacimiento, medico, patologias, sintomas, alta, tipo="Clínica",
                 resumen=None):
        """Paciente con cuenta, Síntomas y Diagnóstico presuntivo; los Genes se obtienen en Alta Estudio."""
        self._siguiente_paciente += 1
        login = f"paciente{self._siguiente_paciente}"
        persona = self.persona(nombre, apellido, correo=login)
        usuario = Usuario.objects.create(login=login, password=make_password(datos.CONTRASENA_DEMO),
                                         id_rol=self.rol_paciente, id_persona=persona, debe_cambiar_contrasena=False)
        from pacientes.tutor import es_menor
        # Tutor del menor (P-29 provisorio): como en el alta, con su correo, que recibe copia de los avisos (D-50).
        tutor = datos.correo(f"tutor-{login}") if es_menor(nacimiento) else None
        paciente = Paciente.objects.create(
            fecha_nacimiento=nacimiento, tipo_sospecha=tipo, id_usuario=usuario, id_medico_alta=medico,
            correo_tutor=tutor,
            resumen_historia_clinica=resumen or f"Consulta por sospecha de {', '.join(patologias)}.")
        for sctid in sintomas:
            Presentar.objects.create(id_paciente=paciente, id_sintoma=self.sintomas[sctid])
        for nombre_p in patologias:
            DiagnosticoPresuntivo.objects.create(id_paciente=paciente, id_patologia=self.patologias[nombre_p])
        for modelo, pk in ((Persona, persona.pk), (Usuario, usuario.pk), (Paciente, paciente.pk)):
            fechar(modelo, pk, alta)
        paciente.patologias_demo = list(patologias)
        return paciente

    # ------------------------------------------------------------------ Estudio
    def estudio(self, paciente, medico, fecha, *, hallazgos=False):
        estudio = Estudio.objects.create(estado=E.CREADO, id_usuario=medico, id_paciente=paciente,
                                         solicita_hallazgos_secundarios=hallazgos)
        incluidos = set()
        for nombre_p in paciente.patologias_demo:
            Investiga.objects.create(id_estudio=estudio, id_patologia=self.patologias[nombre_p])
            for gen in self.genes[nombre_p]:
                if gen.pk not in incluidos:
                    incluidos.add(gen.pk)
                    Incluye.objects.create(id_estudio=estudio, id_gen=gen)
        if hallazgos:
            # El catálogo de Apigen repite genes obligatorios: como el core (D-13), se marca la fila, sin duplicar.
            for gen in self.genes_hallazgos:
                Incluye.objects.update_or_create(id_estudio=estudio, id_gen=gen,
                                                 defaults={"es_hallazgo_secundario": True})
        estudio.ultimo = fecha
        estudio.fecha_alta = fecha
        self.cambio(estudio, E.CREADO, fecha)
        return estudio

    def cambio(self, estudio, estado, fecha):
        cambio = CambioDeEstado.objects.create(id_estudio=estudio, estado=estado)
        CambioDeEstado.objects.filter(pk=cambio.pk).update(fecha_creacion=fecha)
        estudio.estado, estudio.ultimo = estado, fecha

    def guardar(self, estudio, **extra):
        Estudio.objects.filter(pk=estudio.pk).update(estado=estudio.estado, fecha_creacion=estudio.fecha_alta,
                                                     fecha_actualizacion=estudio.ultimo, **extra)
        estudio.refresh_from_db()
        return estudio

    # ------------------------------------------------------------------ circuito económico
    def presupuesto(self, estudio, fecha, **extra):
        presupuesto = Presupuesto.objects.create(importe=datos.IMPORTE_BASE, id_estudio=estudio, **extra)
        fechar(Presupuesto, presupuesto.pk, fecha)
        Estudio.objects.filter(pk=estudio.pk).update(modalidad_economica="particular")
        estudio.ultimo = max(estudio.ultimo, fecha)
        return presupuesto

    def pago(self, estudio, fecha, *, importe=None, origen="particular_tarjeta", cuotas=1):
        importe = importe if importe is not None else Presupuesto.objects.get(id_estudio=estudio).importe
        pago = Pago.objects.create(importe=importe, origen=origen, id_estudio=estudio, cuotas_totales=cuotas)
        fechar(Pago, pago.pk, fecha)
        registro = _registrar_pago(pago.pk)
        RegistroFinanciero.objects.filter(pk=registro.pk).update(fecha_creacion=fecha)
        estudio.ultimo = max(estudio.ultimo, fecha)
        if estudio.estado == E.CREADO:          # como el core: pagar saca el Estudio de Creado
            self.cambio(estudio, E.POR_PAGAR, fecha)
        return pago

    def obra_social(self, estudio, fecha, indice, *, decision=None, motivo=None, reclamo=False, decidida=None,
                    avisar=False):
        """Solicitud de obra social (flujo vigente). `decision`: None (pendiente), "Autorizada" o "Rechazada".
        La decisión no se avisa en el acto (sería un correo con un próximo paso ya vencido en los Estudios que
        avanzaron); con `avisar=True` (autorización vigente) se manda por `externos` después del commit."""
        from gestion_economica.services import _registrar_decision_autorizacion_interno
        obra, porcentaje = self.obras_sociales[indice]
        # La Solicitud se crea en el módulo real después del commit (`externos.conectar`), que completa su id y las
        # URL de simulación (D-25/P-60). Hasta entonces lleva un id provisorio.
        solicitud = Solicitud.objects.create(
            referencia_externa=estudio, id_obra_social=obra, numero_afiliado=f"{60000000 + estudio.pk * 7}",
            id_solicitud_externa=f"pendiente-{estudio.pk}")
        fechar(Solicitud, solicitud.pk, fecha)
        self.pendientes.solicitudes.append({"id_solicitud": solicitud.pk, "decision": decision,
                                            "porcentaje": int(porcentaje), "motivo": motivo})
        estudio.ultimo = max(estudio.ultimo, fecha)
        if estudio.estado == E.CREADO:          # como el core: pedir cobertura saca el Estudio de Creado
            self.cambio(estudio, E.PENDIENTE_AUTORIZACION, fecha)
            Estudio.objects.filter(pk=estudio.pk).update(estado=estudio.estado)
        if decision is None:
            return solicitud
        decision_f = decidida or fecha + timedelta(days=2, hours=3)
        autorizacion = _registrar_decision_autorizacion_interno(
            estudio.pk, obra.pk, decision, motivo=motivo, porcentaje_cobertura=porcentaje, solicitud=solicitud,
            avisar=False)
        if avisar and decision == "Autorizada":
            self.avisar("autorizacion", estudio)
        fechar(Autorizacion, autorizacion.pk, decision_f)
        RegistroFinanciero.objects.filter(autorizacion=autorizacion).update(fecha_creacion=decision_f)
        # El plazo de pago (D-40) corre desde el cierre de la Solicitud (su fecha de actualización): se fecha en la
        # decisión. `update()` no toca `auto_now`, así que va explícita.
        if decision == "Autorizada":
            Solicitud.objects.filter(pk=solicitud.pk).update(estado=SolicitudEstado.AUTORIZADA,
                                                             porcentaje_cobertura=porcentaje,
                                                             fecha_actualizacion=decision_f)
        else:
            campos = {"estado": SolicitudEstado.EN_RECLAMO if reclamo else SolicitudEstado.RECHAZADA,
                      "motivo_rechazo": motivo, "fecha_actualizacion": decision_f}
            Solicitud.objects.filter(pk=solicitud.pk).update(**campos)
            if reclamo:
                pdf = generar_pdf(["RECLAMO ANTE LA OBRA SOCIAL (DEMOSTRACION)",
                                   f"Estudio EST-{estudio.pk:04d}", "Documento ficticio de la demo."])
                solicitud.refresh_from_db()
                solicitud.archivo_demanda.save(f"reclamo-demo-{estudio.pk}.pdf", ContentFile(pdf), save=False)
                Solicitud.objects.filter(pk=solicitud.pk).update(archivo_demanda=solicitud.archivo_demanda.name)
        estudio.ultimo = max(estudio.ultimo, decision_f)
        return solicitud

    # ------------------------------------------------------------------ extracción y logística
    def turno(self, estudio, centro, cuando, *, reservado, cancelado=False, inasistencia=False):
        # Un turno activo por Centro y horario (restricción de la base): esquiva los de la historia y los propios.
        while (centro.pk, cuando) in self.turnos_tomados or (not cancelado and Turno.objects.filter(
                id_centro_de_extraccion=centro, fecha_hora=cuando, cancelado=False).exists()):
            cuando += timedelta(minutes=15)
        self.turnos_tomados.add((centro.pk, cuando))
        turno = Turno.objects.create(fecha_hora=cuando, id_estudio=estudio, id_centro_de_extraccion=centro,
                                     cancelado=cancelado, inasistencia=inasistencia)
        fechar(Turno, turno.pk, reservado)
        if estudio.estado != E.TURNO_SACADO and not cancelado:
            self.cambio(estudio, E.TURNO_SACADO, reservado)
        estudio.ultimo = max(estudio.ultimo, reservado)
        return turno

    def muestra(self, estudio, turno, *, volumen, transportista, recogida=None, llegada=None):
        creada = turno.fecha_hora + timedelta(minutes=40)
        muestra = Muestra.objects.create(id_turno=turno, volumen_ml=Decimal(volumen),
                                         estado_logistico=L.LISTO_PARA_RETIRAR, id_transportista=transportista)
        historial = [(L.LISTO_PARA_RETIRAR, creada)]
        self.cambio(estudio, E.LISTO_PARA_RETIRAR, creada)
        campos = {"fecha_creacion": creada, "fecha_actualizacion": creada}
        if recogida:
            campos.update(fecha_recogida=recogida, estado_logistico=L.EN_TRANSPORTE, fecha_actualizacion=recogida)
            historial.append((L.EN_TRANSPORTE, recogida))
        if llegada:
            campos.update(fecha_llegada_central=llegada, estado_logistico=L.RECIBIDA, fecha_actualizacion=llegada)
            historial.append((L.RECIBIDA, llegada))
        Muestra.objects.filter(pk=muestra.pk).update(**campos)
        for estado, fecha in historial:
            cambio = CambioEstadoMuestra.objects.create(muestra=muestra, estado=estado)
            CambioEstadoMuestra.objects.filter(pk=cambio.pk).update(fecha_creacion=fecha)
        estudio.ultimo = max(estudio.ultimo, *(f for _, f in historial))
        muestra.refresh_from_db()
        return muestra

    def mover_muestras(self, muestras, estado, fecha):
        for muestra in muestras:
            Muestra.objects.filter(pk=muestra.pk).update(estado_logistico=estado, fecha_actualizacion=fecha)
            cambio = CambioEstadoMuestra.objects.create(muestra=muestra, estado=estado)
            CambioEstadoMuestra.objects.filter(pk=cambio.pk).update(fecha_creacion=fecha)

    def lote(self, muestras, *, creado, listo=None):
        """Sample set con las Muestras dadas. Con `listo`, pide la Autorización al Ministerio (simulador: CSV y PDF
        reales) y fecha la autorización entre `listo` y ahora (`momento_autorizacion`)."""
        from logistica.services import solicitar_autorizacion_ministerio
        lote = SampleSet.objects.create(fecha_listo_envio=listo)
        Muestra.objects.filter(pk__in=[m.pk for m in muestras]).update(id_sample_set=lote)
        fechar(SampleSet, lote.pk, creado)
        self.snapshot(lote, creado)
        if listo is not None:
            solicitar_autorizacion_ministerio(id_lote=lote.pk)
            autorizado = momento_autorizacion(listo, self.ahora)
            SampleSet.objects.filter(pk=lote.pk).update(fecha_autorizacion_ministerio=autorizado,
                                                        fecha_actualizacion=autorizado)
        lote.refresh_from_db()
        return lote

    def snapshot(self, lote, fecha):
        lote.refresh_from_db()
        cambio = CambioEstadoSampleSet.objects.create(sample_set=lote, cantidad=lote.muestras.count(),
                                                      sellado=lote.sellado, localizacion=lote.localizacion)
        CambioEstadoSampleSet.objects.filter(pk=cambio.pk).update(fecha_creacion=fecha)

    def sellar(self, lote, fecha):
        SampleSet.objects.filter(pk=lote.pk).update(sellado=True, fecha_actualizacion=fecha)
        self.snapshot(lote, fecha)

    def programar_retiro(self, lote, cuando):
        """Retiro a futuro: se programa en FedEx después del commit (D-24). Retiro pasado (lote ya en viaje o en la
        Facility): FedEx no programa fechas pasadas, así que queda un identificador local marcado como simulado; esos
        lotes ya salieron del laboratorio y `lotes_con_retiro_pendiente` no los consulta."""
        if cuando > self.ahora:
            self.pendientes.retiros.append((lote.pk, cuando))
            return
        SampleSet.objects.filter(pk=lote.pk).update(
            fecha_hora_retiro_fedex=cuando, id_retiro_fedex=f"FDX-DEMO-{lote.pk:05d}", retiro_fedex_simulado=True,
            url_retiro_fedex=None)            # sin enlace: no es un envío real de FedEx

    def localizar(self, lote, estudios, muestras, localizacion, estado_estudio, fecha):
        SampleSet.objects.filter(pk=lote.pk).update(localizacion=localizacion, fecha_actualizacion=fecha)
        self.snapshot(lote, fecha)
        self.mover_muestras(muestras, localizacion, fecha)
        for estudio in estudios:
            self.cambio(estudio, estado_estudio, fecha)

    # ------------------------------------------------------------------ Facility, bioinformática e informe
    def datos_crudos(self, estudio, fecha):
        from integraciones import obtener_cliente
        crudos = obtener_cliente("facility").entregar_datos_crudos(referencia_estudio=f"EST-{estudio.pk}")
        estudio.archivo_datos_crudos.save(f"estudio-{estudio.pk}.actg",
                                          ContentFile(crudos.contenido_actg.encode("ascii")), save=False)
        Estudio.objects.filter(pk=estudio.pk).update(archivo_datos_crudos=estudio.archivo_datos_crudos.name,
                                                     fecha_recepcion_datos_crudos=fecha)
        self.cambio(estudio, E.DATOS_RECIBIDOS, fecha)

    def tomar(self, estudio, bio, fecha):
        Estudio.objects.filter(pk=estudio.pk).update(id_bioinformatico=bio)
        self.cambio(estudio, E.EN_ANALISIS, fecha)

    def registrar_variantes(self, estudio, cantidad):
        genes = list(Incluye.objects.filter(id_estudio=estudio).values_list("id_gen__nombre", flat=True))
        registradas = 0
        for gen in genes:
            for variante, clasificacion in self.variantes.get(gen, [])[:cantidad - registradas]:
                SeRegistran.objects.create(id_estudio=estudio, id_variante=variante, clasificacion=clasificacion)
                registradas += 1
            if registradas >= cantidad:
                break

    def informar(self, estudio, fecha, resultado):
        from resultados import queries as resultados_queries
        from resultados.services import pdf_del_informe
        Estudio.objects.filter(pk=estudio.pk).update(resultado=resultado)
        pdf = pdf_del_informe(resultados_queries.estudio_completo(estudio.pk))
        informe = Informe(id_estudio=estudio, fecha_publicacion=fecha)
        informe.archivo_pdf.save(f"informe-estudio-{estudio.pk}.pdf", ContentFile(pdf), save=False)
        informe.save()
        fechar(Informe, informe.pk, fecha)
        self.cambio(estudio, E.INFORMADO, fecha)
        self.avisar("informe", estudio)

    def avisar(self, tipo, estudio):
        """Aviso real por el módulo de Avisos, después del commit (`externos._avisos`): plazo-vencido, remuestreo,
        inutilizable, datos-crudos, informe o autorizacion. Se envía con la fecha de la carga, no la del escenario."""
        self.pendientes.avisos.append((tipo, estudio.pk))

    # ------------------------------------------------------------------ Información familiar
    def informacion_familiar(self, paciente, familiares):
        """Información familiar validada como en el alta (O46); el Familiograma lo genera el módulo después del
        commit."""
        from pacientes import familia
        validados = familia.validar_familiares([SimpleNamespace(sintomas=[], **f) for f in familiares])
        familia.registrar_en_alta(paciente, validados)
        return paciente
