"""Generador de historia de demostración para el tablero de la Dirección (D-41). **Solo base local de desarrollo.**

Lo usan `cargar_demo_metricas` (con su propio personal) y `cargar_demo` (seed funcional de la demo, con el personal
de la demo). No pasa por los servicios de dominio: escribe directamente y retrocede las fechas de auditoría con
`update()`, algo que el código de producción no debe hacer. Las transiciones respetan el orden del circuito (pago o
autorización antes del turno, lotes de 10 o Pompe urgente, Ministerio, sellado, FedEx, Facility, informe) y los
turnos caen de lunes a viernes, entre las 9 y las 17:45, fuera de los feriados."""
from __future__ import annotations

from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db import connection
from django.utils import timezone

from estudios.estados import EstadoEstudio as E
from estudios.models import (
    CambioDeEstado, DiagnosticoPresuntivo, DiagnosticoPresuntivoGen, Estudio, Incluye, Investiga, Presentar, SeRegistran,
)
from extracciones.calendario import es_feriado
from extracciones.models import CambioEstadoMuestra, Muestra, Turno
from gestion_economica.models import Autorizacion, Cupon, Pago, Presupuesto
from logistica.models import CAPACIDAD_LOTE, CambioEstadoSampleSet, SampleSet
from pacientes.models import Paciente
from resultados.models import Informe
from usuarios.models import Persona, Usuario

L = Muestra.EstadoLogistico
NOMBRES = ("Ana", "Juan", "Lucía", "Mateo", "Camila", "Tomás", "Julieta", "Bruno", "Paula", "Nicolás", "Elena",
           "Joaquín", "Rocío", "Facundo", "Carla", "Gonzalo", "Florencia", "Agustín", "Micaela", "Santiago",
           "Valentina", "Ignacio", "Belén", "Franco", "Milagros", "Lautaro", "Antonella", "Emiliano")
APELLIDOS = ("Gómez", "Fernández", "Rodríguez", "López", "Martínez", "Pérez", "García", "Romero", "Álvarez",
             "Torres", "Ruiz", "Díaz", "Molina", "Castro", "Ortiz", "Silva", "Herrera", "Medina", "Aguirre",
             "Giménez", "Sosa", "Benítez", "Ramírez", "Acosta", "Ponce", "Vega", "Cabrera", "Ríos")
CLASIFICACIONES = ("Patogénica", "Probablemente patogénica", "Significado incierto", "Probablemente benigna", "")


def base_es_local() -> bool:
    """La base es SQLite o un servidor en esta máquina; nunca la PostgreSQL compartida del equipo."""
    if connection.vendor == "sqlite":
        return True
    return (connection.settings_dict.get("HOST") or "") in ("", "localhost", "127.0.0.1", "::1")


def fechar(modelo, pk, fecha, actualizacion=None):
    campos = {"fecha_creacion": fecha}
    if hasattr(modelo, "fecha_actualizacion"):
        campos["fecha_actualizacion"] = actualizacion or fecha
    modelo.objects.filter(pk=pk).update(**campos)


def habil(momento: datetime) -> datetime:
    """El mismo momento o el primer día hábil posterior (lunes a viernes, sin feriados)."""
    while momento.weekday() >= 5 or es_feriado(momento.date(), consultar=False):
        momento += timedelta(days=1)
    return momento


def nombre_al_azar(r, reservados=()):
    """Nombre y apellido al azar que no coincidan con los de `reservados` (pares nombre, apellido)."""
    while True:
        par = (r.choice(NOMBRES), r.choice(APELLIDOS))
        if par not in reservados:
            return par


class GeneradorHistoria:
    """Genera `cantidad` Estudios repartidos en los últimos 12 meses, con su circuito hasta donde la fecha lo permite.

    - `genes_por_patologia` (nombre → [Gen]): si se pasa, cada Estudio incluye los Genes de sus Patologías y, si pidió
      hallazgos secundarios, los de `genes_hallazgos`.
    - `obras_sociales` ([(ObraSocial, porcentaje)]): si se pasa, los Estudios por obra social la registran y, con
      cobertura parcial, el Paciente paga el saldo antes del turno (D-38).
    """

    def __init__(self, r, ahora, *, rol_paciente, medicos, pesos_medicos, bios, centros, transportista_de, patologias,
                 sintomas, variantes, gerente, marca_dni, cantidad, email_dominio="demo.local",
                 clasificaciones=CLASIFICACIONES, genes_por_patologia=None, genes_hallazgos=(), obras_sociales=None,
                 dejar_pendientes=True, dia_demo=None, nombres_reservados=()):
        """`dejar_pendientes=False` (seed de la demo): ninguna Muestra queda en camino y las últimas recibidas que no
        completan un lote no se agrupan; quedan en `self.resto` para que el escenario del lote incompleto las use."""
        self.r, self.ahora = r, ahora
        self.dejar_pendientes, self.resto = dejar_pendientes, []
        self.nombres_reservados = set(nombres_reservados)   # nombres del guion de la demo: no se repiten
        self.dia_demo = dia_demo              # el día de la demo solo tiene los turnos de los escenarios
        self.ventanas = []                    # (primera, última llegada) de cada lote cerrado, en orden
        self.rol_paciente, self.medicos, self.pesos_medicos, self.bios = rol_paciente, medicos, pesos_medicos, bios
        self.centros, self.transportista_de = centros, transportista_de
        self.patologias, self.sintomas, self.variantes, self.gerente = patologias, sintomas, variantes, gerente
        self.marca_dni, self.cantidad, self.email_dominio = marca_dni, cantidad, email_dominio
        self.clasificaciones = clasificaciones
        self.genes_por_patologia, self.genes_hallazgos = genes_por_patologia or {}, list(genes_hallazgos)
        self.obras_sociales = obras_sociales or []
        self.turnos_tomados = set(Turno.objects.filter(cancelado=False).values_list("id_centro_de_extraccion",
                                                                                    "fecha_hora"))
        self.muestras_ok = []         # (llegada, muestra, estudio, pompe)

    def generar(self):
        for n in range(self.cantidad):
            self._estudio(n)
        self._armar_lotes()

    # ------------------------------------------------------------------ un estudio y su circuito
    def _cambio(self, estudio, estado, fecha):
        if fecha > self.ahora:
            return False
        cambio = CambioDeEstado.objects.create(id_estudio=estudio, estado=estado)
        CambioDeEstado.objects.filter(pk=cambio.pk).update(fecha_creacion=fecha)
        estudio.estado, estudio.ultimo = estado, fecha
        return True

    def _turno(self, estudio, centro, reserva):
        dia = habil(reserva + timedelta(days=self.r.randint(3, 14)))
        if (self.dia_demo is not None and not self.dejar_pendientes
                and self.ahora.date() <= dia.date() <= self.dia_demo):
            # Ningún turno de la historia entre ahora y el fin del día de la demo: quedaría «sin aviso».
            dia = habil(dia.replace(year=self.dia_demo.year, month=self.dia_demo.month,
                                    day=self.dia_demo.day) + timedelta(days=1))
        for _ in range(200):
            hora = time(self.r.randint(9, 17), self.r.choice((0, 15, 30, 45)))
            momento = timezone.make_aware(datetime.combine(dia.date(), hora))
            if (centro.pk, momento) not in self.turnos_tomados:
                self.turnos_tomados.add((centro.pk, momento))
                break
            dia = habil(dia + timedelta(days=1))
        turno = Turno.objects.create(fecha_hora=momento, id_estudio=estudio, id_centro_de_extraccion=centro)
        fechar(Turno, turno.pk, reserva)
        return turno

    def _estudio(self, n):
        r = self.r
        t0 = self.ahora - timedelta(days=365 * r.random() ** 1.4, hours=r.randint(0, 9))
        infante = r.random() < 0.08
        nacimiento = (t0 - timedelta(days=r.randint(20, 100) if infante else r.randint(365, 365 * 60))).date()
        dni = f"{self.marca_dni}{n:04d}"
        nombre, apellido = nombre_al_azar(r, self.nombres_reservados)
        persona = Persona.objects.create(dni=dni, nombre=nombre, apellido=apellido,
                                         correo=f"{dni}@{self.email_dominio}")
        from django.contrib.auth.hashers import make_password
        usuario = Usuario.objects.create(login=persona.dni, password=make_password(None), id_rol=self.rol_paciente,
                                         id_persona=persona)
        medico = r.choices(self.medicos, weights=self.pesos_medicos)[0]
        paciente = Paciente.objects.create(fecha_nacimiento=nacimiento, resumen_historia_clinica="Historia de demostración.",
                                           tipo_sospecha="Familiar" if r.random() < 0.2 else "Clínica",
                                           id_usuario=usuario, id_medico_alta=medico)
        for modelo, pk in ((Persona, persona.pk), (Usuario, usuario.pk), (Paciente, paciente.pk)):
            fechar(modelo, pk, t0)
        nombres = list(self.patologias)
        elegidas = ["Pompe"] if infante and "Pompe" in self.patologias else r.sample(
            nombres, 2 if r.random() < 0.15 else 1)
        for sintoma in r.sample(self.sintomas, min(len(self.sintomas), r.randint(1, 3))):
            Presentar.objects.create(id_paciente=paciente, id_sintoma=sintoma)

        hallazgos = r.random() < 0.3
        estudio = Estudio.objects.create(estado=E.CREADO, id_usuario=medico, id_paciente=paciente,
                                         solicita_hallazgos_secundarios=hallazgos)
        estudio.ultimo = t0
        for nombre in elegidas:
            diagnostico = DiagnosticoPresuntivo.objects.create(id_paciente=paciente, id_patologia=self.patologias[nombre])
            # D-30: instantánea de los Genes obligatorios, que Alta Estudio precarga y exige.
            for gen in self.genes_por_patologia.get(nombre, ()):
                DiagnosticoPresuntivoGen.objects.create(id_diagnostico=diagnostico, id_gen=gen)
            Investiga.objects.create(id_estudio=estudio, id_patologia=self.patologias[nombre])
        incluidos = set()
        for nombre in elegidas:
            for gen in self.genes_por_patologia.get(nombre, ()):
                if gen.pk not in incluidos:
                    incluidos.add(gen.pk)
                    Incluye.objects.create(id_estudio=estudio, id_gen=gen)
        if hallazgos:
            for gen in self.genes_hallazgos:
                if gen.pk not in incluidos:
                    Incluye.objects.create(id_estudio=estudio, id_gen=gen, es_hallazgo_secundario=True)
        self._cambio(estudio, E.CREADO, t0)
        try:
            self._circuito(estudio, t0, infante)
        finally:
            Estudio.objects.filter(pk=estudio.pk).update(
                estado=estudio.estado, modalidad_economica=getattr(estudio, "modalidad", None),
                id_obra_social=getattr(estudio, "obra_social", None),
                fecha_recepcion_datos_crudos=getattr(estudio, "recepcion", None),
                id_bioinformatico=getattr(estudio, "bio", None), resultado=getattr(estudio, "res", None),
                fecha_creacion=t0, fecha_actualizacion=estudio.ultimo)

    def _circuito(self, estudio, t0, infante):
        r = self.r
        presupuesto_f = t0 + timedelta(days=r.uniform(0.5, 3))
        if presupuesto_f > self.ahora:
            return
        presupuesto = Presupuesto.objects.create(importe=Decimal(500 + 30 * r.choice((0, 0, 0, 1, 2, 3))),
                                                 id_estudio=estudio)
        fechar(Presupuesto, presupuesto.pk, presupuesto_f)
        estudio.ultimo = presupuesto_f
        if r.random() < 0.3:                                           # vía obra social
            # Como el core: el Estudio sigue Creado mientras la Solicitud espera; pasa a Pendiente de autorización
            # solo si la obra social rechaza (gestion_economica.services._registrar_decision_autorizacion_interno).
            obra, porcentaje = r.choice(self.obras_sociales) if self.obras_sociales else (None, None)
            estudio.obra_social = obra
            decision_f = presupuesto_f + timedelta(days=r.uniform(3, 12))
            if decision_f > self.ahora:
                return
            resultado = "Autorizada" if r.random() < 0.8 else "Rechazada"
            if resultado == "Rechazada" and r.random() < 0.5:
                rech = Autorizacion.objects.create(resultado="Rechazada", id_estudio=estudio,
                                                   motivo_rechazo="Prestación no cubierta por el plan.")
                fechar(Autorizacion, rech.pk, decision_f)
                self._cambio(estudio, E.PENDIENTE_AUTORIZACION, decision_f)
                decision_f += timedelta(days=r.uniform(7, 20))
                resultado = "Autorizada"
            if decision_f > self.ahora:
                return
            aut = Autorizacion.objects.create(
                resultado=resultado, id_estudio=estudio,
                porcentaje_cobertura=porcentaje if resultado == "Autorizada" else None,
                motivo_rechazo="Prestación no cubierta por el plan." if resultado == "Rechazada" else None)
            fechar(Autorizacion, aut.pk, decision_f)
            if resultado == "Rechazada":
                self._cambio(estudio, E.PENDIENTE_AUTORIZACION, decision_f)
                return
            estudio.modalidad, habilitado = "obra_social", decision_f
            if porcentaje is not None and porcentaje < 100:           # D-38: el Paciente paga el saldo
                saldo_f = decision_f + timedelta(days=r.uniform(0.1, 1.8))      # dentro del plazo de D-40
                if saldo_f > self.ahora:
                    return
                saldo = (presupuesto.importe * (Decimal(100) - porcentaje) / Decimal(100)).quantize(Decimal("0.01"))
                pago = Pago.objects.create(importe=saldo, origen="particular_tarjeta", id_estudio=estudio)
                fechar(Pago, pago.pk, saldo_f)
                habilitado = saldo_f
        else:
            # Como el core: el Presupuesto no cambia el estado (Por pagar solo aparece tras más de 5 inasistencias).
            pago_f = presupuesto_f + timedelta(days=r.uniform(0.1, 1.8))         # dentro del plazo de D-40
            if pago_f > self.ahora or r.random() < 0.06:
                return
            cupon = None
            if self.gerente and r.random() < 0.12:
                cupon = Cupon.objects.create(codigo=f"DEMO{estudio.pk:05d}", porcentaje_descuento=Decimal(15),
                                             estado="usado", id_usuario=self.gerente, id_medico=estudio.id_usuario,
                                             id_paciente=estudio.id_paciente)
            mp = r.random() < 0.45
            importe = Presupuesto.objects.get(id_estudio=estudio).importe
            if mp and cupon:
                importe = (importe * Decimal("0.85")).quantize(Decimal("0.01"))
            pago = Pago.objects.create(importe=importe, origen="mercadopago" if mp else "particular_tarjeta",
                                       id_estudio=estudio, cuotas_totales=r.choice((1, 1, 1, 3, 6, 12)),
                                       id_cupon=cupon)
            fechar(Pago, pago.pk, pago_f)
            estudio.modalidad, habilitado = "particular", pago_f
        self._extraccion(estudio, habilitado, infante)

    def _extraccion(self, estudio, habilitado, infante):
        r = self.r
        centro = r.choice(self.centros)
        reserva = habilitado + timedelta(days=r.uniform(0, 2))
        while True:
            if reserva > self.ahora:
                return
            turno = self._turno(estudio, centro, reserva)
            if estudio.estado != E.TURNO_SACADO:
                self._cambio(estudio, E.TURNO_SACADO, reserva)
            if turno.fecha_hora > self.ahora:
                return
            azar = r.random()
            if azar < 0.12:                                             # 6 % cancela, 6 % no asiste
                campo = "cancelado" if azar < 0.06 else "inasistencia"
                Turno.objects.filter(pk=turno.pk).update(**{campo: True})
                if campo == "cancelado":
                    self.turnos_tomados.discard((centro.pk, turno.fecha_hora))
                reserva = turno.fecha_hora + timedelta(days=r.uniform(1, 5))
                continue
            volumen = Decimal(str(round(r.uniform(1.1, 1.9), 2))) if r.random() < 0.07 else Decimal(
                str(round(r.uniform(2.2, 5.0), 2)))
            muestra = self._muestra(estudio, turno, volumen)
            if muestra is None or volumen >= 2:
                return
            reserva = muestra.fecha_creacion + timedelta(days=r.uniform(2, 6))     # remuestreo sin costo

    def _muestra(self, estudio, turno, volumen):
        r = self.r
        creada = turno.fecha_hora + timedelta(hours=1)
        if creada > self.ahora:
            if self.dejar_pendientes:
                return None
            # Seed de la demo: un turno de la historia de hace minutos no queda sin aviso del Centro.
            creada = turno.fecha_hora + (self.ahora - turno.fecha_hora) / 2
        transportista = self.transportista_de.get(turno.id_centro_de_extraccion.id_provincia_id)
        muestra = Muestra.objects.create(id_turno=turno, volumen_ml=volumen, estado_logistico=L.LISTO_PARA_RETIRAR,
                                         id_transportista=transportista)
        historial = [(L.LISTO_PARA_RETIRAR, creada)]
        self._cambio(estudio, E.LISTO_PARA_RETIRAR, creada)
        recogida = habil(creada + timedelta(days=1)).replace(hour=13)
        llegada = recogida + timedelta(days=r.uniform(1, 3))
        if not self.dejar_pendientes and llegada > self.ahora:
            # Seed de la demo: la logística en curso la arman los escenarios; la historia no deja Muestras en camino.
            # Siempre creada < recogida < llegada ≤ ahora, aunque el turno sea de hace minutos.
            ventana = min(timedelta(hours=5), self.ahora - creada)
            recogida, llegada = creada + ventana * 0.4, creada + ventana * 0.8
        campos = {"fecha_creacion": creada, "fecha_actualizacion": creada}
        if recogida <= self.ahora:
            campos.update(fecha_recogida=recogida, estado_logistico=L.EN_TRANSPORTE)
            historial.append((L.EN_TRANSPORTE, recogida))
            if llegada <= self.ahora:
                campos.update(fecha_llegada_central=llegada, estado_logistico=L.RECIBIDA)
                historial.append((L.RECIBIDA, llegada))
                if volumen >= 2:
                    self.muestras_ok.append((llegada, muestra.pk, estudio, self._pompe(estudio, llegada)))
        Muestra.objects.filter(pk=muestra.pk).update(**campos)
        for estado, fecha in historial:
            cambio = CambioEstadoMuestra.objects.create(muestra=muestra, estado=estado)
            CambioEstadoMuestra.objects.filter(pk=cambio.pk).update(fecha_creacion=fecha)
        muestra.fecha_creacion = creada
        return muestra

    @staticmethod
    def _pompe(estudio, momento):
        nacimiento = estudio.id_paciente.fecha_nacimiento
        return (momento.date() - nacimiento).days < 120 and Investiga.objects.filter(
            id_estudio=estudio, id_patologia__nombre="Pompe").exists()

    # ------------------------------------------------------------------ lotes, Facility e informes
    def _armar_lotes(self):
        pendientes = sorted(self.muestras_ok, key=lambda m: m[0])
        lote = []
        for i, item in enumerate(pendientes):
            lote.append(item)
            ultimo = i == len(pendientes) - 1
            if len(lote) == CAPACIDAD_LOTE or item[3]:
                self._cerrar_lote(lote, item[0])
                lote = []
            elif ultimo and self.dejar_pendientes:
                self._cerrar_lote(lote, None)
            elif ultimo:
                self.resto = lote          # las usa el escenario del lote incompleto (`cargar_demo`)

    def _cerrar_lote(self, items, listo):
        r = self.r
        creado = items[0][0]
        self.ventanas.append((items[0][0], items[-1][0]))
        sample = SampleSet.objects.create()
        Muestra.objects.filter(pk__in=[m for _, m, _, _ in items]).update(id_sample_set=sample)
        campos = {"fecha_creacion": creado, "fecha_listo_envio": listo}
        historial = [(creado, len(items) if listo is None else 1, False, "")]
        if listo is not None:
            historial.append((listo, len(items), False, ""))
            aut = listo + timedelta(days=r.uniform(1, 4))
            sellado = aut + timedelta(days=r.uniform(0.5, 2))
            retiro = habil(sellado + timedelta(days=r.uniform(1, 2))).replace(hour=11)
            if aut <= self.ahora:
                campos["fecha_autorizacion_ministerio"] = aut
                if sellado <= self.ahora:
                    campos["sellado"] = True
                    historial.append((sellado, len(items), True, ""))
                    campos.update(fecha_hora_retiro_fedex=retiro, id_retiro_fedex=f"DEMO-{sample.pk}",
                                  url_retiro_fedex=f"https://www.fedex.com/fedextrack/?trknbr=DEMO{sample.pk:06d}",
                                  retiro_fedex_simulado=True)
                    if retiro <= self.ahora:
                        campos["localizacion"] = L.EN_VIAJE_FACILITY
                        historial.append((retiro, len(items), True, L.EN_VIAJE_FACILITY))
                        procesado = self._facility(items, retiro)
                        if procesado is not None:
                            campos["localizacion"] = L.PROCESANDO_FACILITY
                            historial.append((procesado, len(items), True, L.PROCESANDO_FACILITY))
        SampleSet.objects.filter(pk=sample.pk).update(**campos)
        for fecha, cantidad, sell, loc in historial:
            cambio = CambioEstadoSampleSet.objects.create(sample_set=sample, cantidad=cantidad, sellado=sell,
                                                          localizacion=loc)
            CambioEstadoSampleSet.objects.filter(pk=cambio.pk).update(fecha_creacion=fecha)
        return sample

    def _facility(self, items, retiro):
        """Devuelve cuándo la Facility empezó a procesar el lote, o None si todavía está en viaje."""
        r = self.r
        inicio = retiro + timedelta(days=r.uniform(2, 5))
        for _, id_muestra, estudio, _ in items:
            Muestra.objects.filter(pk=id_muestra).update(estado_logistico=L.EN_VIAJE_FACILITY)
            self._cambio(estudio, E.EN_VIAJE, retiro)
            if not self._cambio(estudio, E.PROCESANDO, inicio):
                continue
            Muestra.objects.filter(pk=id_muestra).update(estado_logistico=L.PROCESANDO_FACILITY)
            recepcion = inicio + timedelta(days=r.uniform(10, 20))
            if not self._cambio(estudio, E.DATOS_RECIBIDOS, recepcion):
                continue
            estudio.recepcion = recepcion
            toma = recepcion + timedelta(days=r.uniform(0.5, 8))
            if toma > self.ahora:
                continue
            estudio.bio = r.choice(self.bios)
            self._cambio(estudio, E.EN_ANALISIS, toma)
            informe_f = toma + timedelta(days=r.uniform(3, 15))
            if informe_f > self.ahora:
                continue
            estudio.res = "Positivo" if r.random() < 0.35 else "Negativo"
            for variante in r.sample(self.variantes, min(len(self.variantes),
                                                         r.randint(0 if estudio.res == "Negativo" else 1, 3))):
                SeRegistran.objects.create(id_estudio=estudio, id_variante=variante,
                                           clasificacion=r.choice(self.clasificaciones))
            informe = Informe.objects.create(archivo_pdf=f"informes/demo-{estudio.pk}.pdf", fecha_publicacion=informe_f,
                                             id_estudio=estudio)
            fechar(Informe, informe.pk, informe_f)
            self._cambio(estudio, E.INFORMADO, informe_f)
        for _, _, estudio, _ in items:
            Estudio.objects.filter(pk=estudio.pk).update(
                estado=estudio.estado, fecha_recepcion_datos_crudos=getattr(estudio, "recepcion", None),
                id_bioinformatico=getattr(estudio, "bio", None), resultado=getattr(estudio, "res", None),
                fecha_actualizacion=estudio.ultimo)
        return inicio if inicio <= self.ahora else None


def generar_pdfs_demo() -> int:
    """Genera el PDF de cada informe de la demo que no tiene archivo, con el mismo armado que el informe emitido
    por el Bioinformático (`resultados.services.pdf_del_informe`). Solo toca informes de la demo
    (`informes/demo-*`): un informe real sin archivo no se regenera. No cambia las fechas de auditoría."""
    from django.core.files.base import ContentFile
    from resultados import queries as resultados_queries
    from resultados.services import pdf_del_informe

    generados = 0
    for informe in Informe.objects.filter(archivo_pdf__startswith="informes/demo-").order_by("pk"):
        if informe.archivo_pdf.storage.exists(informe.archivo_pdf.name):
            continue
        estudio = resultados_queries.estudio_completo(informe.id_estudio_id)
        nombre = informe.archivo_pdf.name.rsplit("/", 1)[-1]
        informe.archivo_pdf.save(nombre, ContentFile(pdf_del_informe(estudio)), save=False)
        Informe.objects.filter(pk=informe.pk).update(archivo_pdf=informe.archivo_pdf.name)
        generados += 1
    return generados
