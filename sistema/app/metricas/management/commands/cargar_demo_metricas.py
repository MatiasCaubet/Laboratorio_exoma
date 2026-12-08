"""Datos de demostración del tablero de la Dirección (D-41). **Solo para la base local de desarrollo.**

Uso: poetry run python manage.py cargar_demo_metricas --base-local

Crea un historial de 12 meses (médicos, pacientes, estudios con su circuito económico, turnos, muestras, lotes,
datos crudos, informes y variantes) para ver el tablero con contenido. No pasa por los servicios de dominio: escribe
directamente y retrocede las fechas de auditoría con `update()`, algo que el código de producción no debe hacer.
Por eso se niega a correr sin DEBUG, sin `--base-local` o si ya cargó la demo (personas con DNI 9901xxxx).
Además comprueba que la base sea SQLite o un PostgreSQL en esta máquina. Los datos son incompletos a propósito: los
Pagos no tienen RegistroFinanciero (O26). Los Informes llevan su PDF, generado con el mismo armado que el informe
emitido; para una demo cargada antes, `--solo-pdfs` genera los que faltan. No ejecutar contra la base PostgreSQL
compartida."""
from __future__ import annotations

import random
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from estudios.estados import EstadoEstudio as E
from estudios.models import (
    CambioDeEstado, DiagnosticoPresuntivo, Estudio, Gen, Investiga, Patologia, Presentar, SeRegistran, Sintoma,
    Variante,
)
from extracciones.calendario import es_feriado
from extracciones.models import CambioEstadoMuestra, CentroDeExtraccion, Muestra, Turno
from gestion_economica.models import Autorizacion, Cupon, Pago, Presupuesto
from logistica.models import CAPACIDAD_LOTE, CambioEstadoSampleSet, SampleSet
from pacientes.models import Paciente
from resultados.models import Informe
from usuarios.models import Declara, Especialidad, Persona, Rol, Usuario
from usuarios.roles import BIOINFORMATICO, GERENTE_MEDICO, MEDICO_TRATANTE, PACIENTE, TRANSPORTISTA

L = Muestra.EstadoLogistico
MARCA_DNI = "9901"
CANTIDAD = 180
MEDICOS = (("Laura", "Benítez"), ("Martín", "Quiroga"), ("Sofía", "Ledesma"), ("Diego", "Arrieta"),
           ("Valeria", "Sosa"), ("Pablo", "Méndez"))
NOMBRES = ("Ana", "Juan", "Lucía", "Mateo", "Camila", "Tomás", "Julieta", "Bruno", "Paula", "Nicolás", "Elena",
           "Joaquín", "Rocío", "Facundo", "Carla", "Gonzalo")
APELLIDOS = ("Gómez", "Fernández", "Rodríguez", "López", "Martínez", "Pérez", "García", "Romero", "Álvarez",
             "Torres", "Ruiz", "Díaz", "Molina", "Castro", "Ortiz", "Silva")
CLASIFICACIONES = ("Patogénica", "Probablemente patogénica", "Significado incierto", "Probablemente benigna", "")


def base_es_local() -> bool:
    """La base es SQLite o un servidor en esta máquina; nunca la PostgreSQL compartida del equipo."""
    if connection.vendor == "sqlite":
        return True
    return (connection.settings_dict.get("HOST") or "") in ("", "localhost", "127.0.0.1", "::1")


def _fechar(modelo, pk, fecha, actualizacion=None):
    campos = {"fecha_creacion": fecha}
    if hasattr(modelo, "fecha_actualizacion"):
        campos["fecha_actualizacion"] = actualizacion or fecha
    modelo.objects.filter(pk=pk).update(**campos)


def _habil(momento: datetime) -> datetime:
    while momento.weekday() >= 5 or es_feriado(momento.date()):
        momento += timedelta(days=1)
    return momento


class Command(BaseCommand):
    help = "Carga 12 meses de datos de demostración para el tablero de la Dirección (solo base local)."

    def add_arguments(self, parser):
        parser.add_argument("--base-local", action="store_true",
                            help="Confirma que la base es local de desarrollo y no la compartida.")
        parser.add_argument("--semilla", type=int, default=2026)
        parser.add_argument("--solo-pdfs", action="store_true",
                            help="No carga datos: genera los PDF que faltan de los informes de la demo ya cargada.")

    def handle(self, *args, **opciones):
        if not settings.DEBUG or not opciones["base_local"] or not base_es_local():
            raise CommandError("Solo para la base local de desarrollo: requiere DEBUG, --base-local y una base en "
                               "esta máquina (SQLite o PostgreSQL en localhost).")
        if opciones["solo_pdfs"]:
            self.stdout.write(self.style.SUCCESS(f"PDF de informes generados: {self._generar_pdfs_demo()}."))
            return
        if Persona.objects.filter(dni__startswith=MARCA_DNI).exists():
            raise CommandError("La demo ya está cargada en esta base.")
        self.r = random.Random(opciones["semilla"])
        self.ahora = timezone.now()
        with transaction.atomic():
            self._preparar()
            for n in range(CANTIDAD):
                self._estudio(n)
            self._armar_lotes()
        pdfs = self._generar_pdfs_demo()
        self.stdout.write(self.style.SUCCESS(f"Demo cargada: {CANTIDAD} estudios en 12 meses y {pdfs} informes en PDF."))

    @staticmethod
    def _generar_pdfs_demo() -> int:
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

    # ------------------------------------------------------------------ catálogo y personal
    def _persona(self, dni, nombre, apellido):
        return Persona.objects.create(dni=dni, nombre=nombre, apellido=apellido, correo=f"{dni}@demo.local")

    def _preparar(self):
        rol = {n: Rol.objects.get(nombre=n) for n in (MEDICO_TRATANTE, PACIENTE, BIOINFORMATICO, TRANSPORTISTA,
                                                     GERENTE_MEDICO)}
        self.rol_paciente = rol[PACIENTE]
        especialidades = list(Especialidad.objects.all()) or [Especialidad.objects.create(nombre="Genética clínica")]
        self.medicos = []
        for i, (nombre, apellido) in enumerate(MEDICOS):
            alta = self.ahora - timedelta(days=self.r.randint(200, 400))
            usuario = Usuario.objects.create(login=f"demo_medico_{i}", password=make_password(None),
                                             id_rol=rol[MEDICO_TRATANTE], matricula=f"MP {41000 + i}",
                                             id_persona=self._persona(f"{MARCA_DNI}9{i:03d}", nombre, apellido))
            _fechar(Usuario, usuario.pk, alta)
            Declara.objects.create(id_usuario=usuario, id_especialidad=especialidades[i % len(especialidades)])
            self.medicos.append(usuario)
        self.pesos_medicos = [6, 5, 4, 3, 2, 1]
        bios = list(Usuario.objects.filter(id_rol=rol[BIOINFORMATICO]))
        bios.append(Usuario.objects.create(login="demo_bio_0", password=make_password(None), id_rol=rol[BIOINFORMATICO],
                                           id_persona=self._persona(f"{MARCA_DNI}8000", "Ignacio", "Paredes")))
        self.bios = bios
        transportistas = list(Usuario.objects.filter(id_rol=rol[TRANSPORTISTA]).order_by("pk"))
        self.centros = list(CentroDeExtraccion.objects.select_related("id_provincia").order_by("pk"))
        if not self.centros or not transportistas:
            raise CommandError("Faltan centros de extracción o transportistas en la base local.")
        provincias = sorted({c.id_provincia_id for c in self.centros if c.id_provincia_id})
        self.transportista_de = {p: transportistas[i % len(transportistas)] for i, p in enumerate(provincias)}
        self.patologias = {p.nombre: p for p in Patologia.objects.all()}
        if not self.patologias:
            raise CommandError("Faltan las patologías: correr cargar_datos_iniciales.")
        self.sintomas = list(Sintoma.objects.all())
        genes = list(Gen.objects.all()) or [Gen.objects.create(nombre=f"GEN-DEMO-{i}") for i in range(3)]
        self.variantes = [Variante.objects.create(nombre=f"demo-var-{i}", id_gen=genes[i % len(genes)])
                          for i in range(12)]
        self.gerente = Usuario.objects.filter(id_rol=rol[GERENTE_MEDICO]).first()
        self.turnos_tomados = set(Turno.objects.filter(cancelado=False).values_list("id_centro_de_extraccion",
                                                                                    "fecha_hora"))
        self.muestras_ok = []         # (llegada, muestra, estudio, pompe)

    # ------------------------------------------------------------------ un estudio y su circuito
    def _cambio(self, estudio, estado, fecha):
        if fecha > self.ahora:
            return False
        cambio = CambioDeEstado.objects.create(id_estudio=estudio, estado=estado)
        CambioDeEstado.objects.filter(pk=cambio.pk).update(fecha_creacion=fecha)
        estudio.estado, estudio.ultimo = estado, fecha
        return True

    def _turno(self, estudio, centro, reserva):
        dia = _habil(reserva + timedelta(days=self.r.randint(3, 14)))
        for _ in range(200):
            hora = time(self.r.randint(9, 17), self.r.choice((0, 15, 30, 45)))
            momento = timezone.make_aware(datetime.combine(dia.date(), hora))
            if (centro.pk, momento) not in self.turnos_tomados:
                self.turnos_tomados.add((centro.pk, momento))
                break
            dia = _habil(dia + timedelta(days=1))
        turno = Turno.objects.create(fecha_hora=momento, id_estudio=estudio, id_centro_de_extraccion=centro)
        _fechar(Turno, turno.pk, reserva)
        return turno

    def _estudio(self, n):
        r = self.r
        t0 = self.ahora - timedelta(days=365 * r.random() ** 1.4, hours=r.randint(0, 9))
        infante = r.random() < 0.08
        nacimiento = (t0 - timedelta(days=r.randint(20, 100) if infante else r.randint(365, 365 * 60))).date()
        persona = self._persona(f"{MARCA_DNI}{n:04d}", r.choice(NOMBRES), r.choice(APELLIDOS))
        usuario = Usuario.objects.create(login=persona.dni, password=make_password(None), id_rol=self.rol_paciente,
                                         id_persona=persona)
        medico = r.choices(self.medicos, weights=self.pesos_medicos)[0]
        paciente = Paciente.objects.create(fecha_nacimiento=nacimiento, resumen_historia_clinica="Historia de demostración.",
                                           tipo_sospecha="Familiar" if r.random() < 0.2 else "Clínica",
                                           id_usuario=usuario, id_medico_alta=medico)
        for modelo, pk in ((Persona, persona.pk), (Usuario, usuario.pk), (Paciente, paciente.pk)):
            _fechar(modelo, pk, t0)
        nombres = list(self.patologias)
        elegidas = ["Pompe"] if infante and "Pompe" in self.patologias else r.sample(
            nombres, 2 if r.random() < 0.15 else 1)
        for sintoma in r.sample(self.sintomas, min(len(self.sintomas), r.randint(1, 3))):
            Presentar.objects.create(id_paciente=paciente, id_sintoma=sintoma)

        estudio = Estudio.objects.create(estado=E.CREADO, id_usuario=medico, id_paciente=paciente,
                                         solicita_hallazgos_secundarios=r.random() < 0.3)
        estudio.ultimo = t0
        for nombre in elegidas:
            DiagnosticoPresuntivo.objects.create(id_paciente=paciente, id_patologia=self.patologias[nombre])
            Investiga.objects.create(id_estudio=estudio, id_patologia=self.patologias[nombre])
        self._cambio(estudio, E.CREADO, t0)
        try:
            self._circuito(estudio, t0, infante)
        finally:
            Estudio.objects.filter(pk=estudio.pk).update(
                estado=estudio.estado, modalidad_economica=getattr(estudio, "modalidad", None),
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
        _fechar(Presupuesto, presupuesto.pk, presupuesto_f)
        estudio.ultimo = presupuesto_f
        if r.random() < 0.25:                                           # vía obra social
            estudio.estado = E.PENDIENTE_AUTORIZACION                     # el core no registra este cambio (§5)
            decision_f = presupuesto_f + timedelta(days=r.uniform(3, 12))
            if decision_f > self.ahora:
                return
            resultado = "Autorizada" if r.random() < 0.8 else "Rechazada"
            if resultado == "Rechazada" and r.random() < 0.5:
                rech = Autorizacion.objects.create(resultado="Rechazada", id_estudio=estudio)
                _fechar(Autorizacion, rech.pk, decision_f)
                decision_f += timedelta(days=r.uniform(7, 20))
                resultado = "Autorizada"
            if decision_f > self.ahora:
                return
            aut = Autorizacion.objects.create(resultado=resultado, id_estudio=estudio)
            _fechar(Autorizacion, aut.pk, decision_f)
            if resultado == "Rechazada":
                return
            estudio.modalidad, habilitado = "obra_social", decision_f
        else:
            self._cambio(estudio, E.POR_PAGAR, presupuesto_f)
            pago_f = presupuesto_f + timedelta(days=r.uniform(1, 15))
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
            _fechar(Pago, pago.pk, pago_f)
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
            return None
        transportista = self.transportista_de.get(turno.id_centro_de_extraccion.id_provincia_id)
        muestra = Muestra.objects.create(id_turno=turno, volumen_ml=volumen, estado_logistico=L.LISTO_PARA_RETIRAR,
                                         id_transportista=transportista)
        historial = [(L.LISTO_PARA_RETIRAR, creada)]
        self._cambio(estudio, E.LISTO_PARA_RETIRAR, creada)
        recogida = _habil(creada + timedelta(days=1)).replace(hour=13)
        llegada = recogida + timedelta(days=r.uniform(1, 3))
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

    def _pompe(self, estudio, momento):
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
            elif ultimo:
                self._cerrar_lote(lote, None)

    def _cerrar_lote(self, items, listo):
        r = self.r
        creado = items[0][0]
        sample = SampleSet.objects.create()
        Muestra.objects.filter(pk__in=[m for _, m, _, _ in items]).update(id_sample_set=sample)
        campos = {"fecha_creacion": creado, "fecha_listo_envio": listo}
        historial = [(creado, len(items) if listo is None else 1, False, "")]
        if listo is not None:
            historial.append((listo, len(items), False, ""))
            aut = listo + timedelta(days=r.uniform(1, 4))
            sellado = aut + timedelta(days=r.uniform(0.5, 2))
            retiro = _habil(sellado + timedelta(days=r.uniform(1, 2))).replace(hour=11)
            if aut <= self.ahora:
                campos["fecha_autorizacion_ministerio"] = aut
                if sellado <= self.ahora:
                    campos["sellado"] = True
                    historial.append((sellado, len(items), True, ""))
                    campos.update(fecha_hora_retiro_fedex=retiro, id_retiro_fedex=f"DEMO-{sample.pk}",
                                  retiro_fedex_simulado=True)
                    if retiro <= self.ahora:
                        campos["localizacion"] = L.EN_VIAJE_FACILITY
                        historial.append((retiro, len(items), True, L.EN_VIAJE_FACILITY))
                        self._facility(items, retiro)
        SampleSet.objects.filter(pk=sample.pk).update(**campos)
        for fecha, cantidad, sell, loc in historial:
            cambio = CambioEstadoSampleSet.objects.create(sample_set=sample, cantidad=cantidad, sellado=sell,
                                                          localizacion=loc)
            CambioEstadoSampleSet.objects.filter(pk=cambio.pk).update(fecha_creacion=fecha)

    def _facility(self, items, retiro):
        r = self.r
        for _, id_muestra, estudio, _ in items:
            Muestra.objects.filter(pk=id_muestra).update(estado_logistico=L.EN_VIAJE_FACILITY)
            self._cambio(estudio, E.EN_VIAJE, retiro)
            recepcion = retiro + timedelta(days=r.uniform(12, 25))
            if recepcion > self.ahora:
                continue
            Muestra.objects.filter(pk=id_muestra).update(estado_logistico=L.PROCESANDO_FACILITY)
            estudio.estado = E.PROCESANDO           # E13 → E14 no se registra (P-03)
            self._cambio(estudio, E.DATOS_RECIBIDOS, recepcion)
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
            for variante in r.sample(self.variantes, r.randint(0 if estudio.res == "Negativo" else 1, 3)):
                SeRegistran.objects.create(id_estudio=estudio, id_variante=variante,
                                           clasificacion=r.choice(CLASIFICACIONES))
            informe = Informe.objects.create(archivo_pdf=f"informes/demo-{estudio.pk}.pdf", fecha_publicacion=informe_f,
                                             id_estudio=estudio)
            _fechar(Informe, informe.pk, informe_f)
            self._cambio(estudio, E.INFORMADO, informe_f)
            # Los estudios que cierran en _facility actualizan su fila al final.
            Estudio.objects.filter(pk=estudio.pk).update(
                estado=estudio.estado, fecha_recepcion_datos_crudos=estudio.recepcion, id_bioinformatico=estudio.bio,
                resultado=estudio.res, fecha_actualizacion=estudio.ultimo)
        for _, _, estudio, _ in items:
            Estudio.objects.filter(pk=estudio.pk).update(
                estado=estudio.estado, fecha_recepcion_datos_crudos=getattr(estudio, "recepcion", None),
                id_bioinformatico=getattr(estudio, "bio", None), resultado=getattr(estudio, "res", None),
                fecha_actualizacion=estudio.ultimo)
