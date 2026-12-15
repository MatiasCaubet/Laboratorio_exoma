"""Segunda fase del seed: lo que pasa por los servicios del core y por los módulos externos reales, después del commit.

Cada paso usa el mismo servicio que la pantalla correspondiente, con el usuario que lo ejecutaría (Paciente,
Administrativo, Gerente médico, Médico, Transportista), así que el estado local y el del módulo externo quedan
consistentes por construcción:

- Obras sociales (E05–E12, E16): Solicitud del Paciente, decisión del Administrativo, reclamo con PDF del Paciente y
  presentación del reclamo por el Administrativo. El módulo de Obras sociales guarda su propio estado.
- Cupones (E15–E18): el Gerente médico crea el lote y lo asigna a un Médico, el Médico lo asigna a cada Paciente y el
  Paciente de E17 canjea el suyo en el Pago de su Estudio ya informado (E46). El Módulo de cupones guarda su estado.
- Órdenes del día (E26–E31): se arman con la API de Recorridos (D-51), una por Provincia con Muestras para retirar.
  transp-bsas retira la Muestra de E30 y queda con el recorrido en curso.

Cada paso informa su falla y sigue con el siguiente: la fase 1 ya está guardada. El comando termina con error si
alguno falló, para que la carga incompleta no pase por buena.
"""
from __future__ import annotations

import logging
from contextlib import contextmanager
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.core.files.base import ContentFile
from django.utils import timezone

from config.pdf import generar_pdf
from estudios.models import Estudio
from extracciones.models import Muestra, Turno
from gestion_economica import services as economica
from gestion_economica.models import Pago, Solicitud, SolicitudEstado
from logistica import services as logistica
from logistica.models import OrdenDelDia

from . import datos
from .constructor import fechar

logger = logging.getLogger(__name__)

MOTIVO_RECHAZO = "La prestación «secuenciación de exoma» no está incluida en el plan del afiliado."


class Flujos:
    def __init__(self, c, casos, *, administrativo, gerente, medico, provincias, obras, marca):
        self.marca = marca
        self.c, self.casos = c, casos
        self.administrativo, self.gerente, self.medico = administrativo, gerente, medico
        self.provincias = provincias            # nombre → Provincia con Transportista (Córdoba y Buenos Aires)
        self.obras = obras                                                # 100 / 75 → (id del módulo, nombre, %)
        self.fallos: list[str] = []             # pasos que fallaron: la carga queda incompleta
        self.avisos: list[str] = []             # cosas que no se hicieron por la fecha, no por una falla
        self.cupones: dict[str, str] = {}                                 # rol del cupón → código

    # ------------------------------------------------------------------ utilidades
    def paso(self, descripcion, funcion, *args, **kwargs):
        """Ejecuta un paso; una falla se registra y no corta los demás."""
        try:
            return funcion(*args, **kwargs)
        except Exception as exc:              # noqa: BLE001 - el seed informa cualquier falla de un módulo
            logger.exception("Falló el paso del seed: %s", descripcion)
            self.fallos.append(f"{descripcion}: {exc}")
            return None

    def usuario(self, clave):
        return self.casos.pacientes[clave].id_usuario

    def estudio(self, clave):
        return Estudio.objects.get(pk=self.casos.mapa[clave].pk)

    @contextmanager
    def _claves_propias_de_autorizacion(self):
        """El aviso de autorización del core usa la clave `autorizacion-<id local>`, y el módulo de Avisos rechaza una
        clave que ya recibió: como cada carga reinicia los ids (P-56), las de cargas anteriores chocarían. Con la
        marca de esta carga, la clave es única; el texto y los destinatarios son los del core."""
        original = economica._avisar_autorizacion

        def con_clave(estudio, autorizacion, clave=None):
            return original(estudio, autorizacion, clave=clave or f"seed-{self.marca}-autorizacion-{autorizacion.pk}")

        economica._avisar_autorizacion = con_clave
        try:
            yield
        finally:
            economica._avisar_autorizacion = original

    # ------------------------------------------------------------------ obras sociales
    def _solicitar(self, clave, cobertura):
        estudio = self.estudio(clave)
        return economica.crear_solicitud(self.usuario(clave), estudio.pk, self.obras[cobertura][0],
                                         f"{60000000 + estudio.pk * 7}")

    def _reclamo(self, solicitud, clave, motivo=MOTIVO_RECHAZO):
        estudio = self.estudio(clave)
        pdf = generar_pdf([f"RECLAMO ANTE LA OBRA SOCIAL — Estudio EST-{estudio.pk:04d}",
                           f"Solicitud rechazada por: {motivo}",
                           "El afiliado solicita la revisión de la decisión y la cobertura de la prestación."])
        economica.cargar_reclamo(self.usuario(clave), solicitud.pk, ContentFile(pdf, name=f"reclamo-{estudio.pk}.pdf"))

    def _rechazada(self, clave, cobertura):
        solicitud = self._solicitar(clave, cobertura)
        return economica.rechazar_solicitud(self.administrativo, solicitud.pk, MOTIVO_RECHAZO)

    def _con_reclamo_presentado(self, clave, cobertura):
        solicitud = self._rechazada(clave, cobertura)
        self._reclamo(solicitud, clave)
        return economica.presentar_reclamo(self.administrativo, solicitud.pk)

    def obras_sociales(self):
        total, parcial = datos.COBERTURA_TOTAL, datos.COBERTURA_PARCIAL
        admin = self.administrativo
        self.paso("E05 solicitud pendiente", self._solicitar, "E05", parcial)
        self.paso("E06 cobertura 100 %",
                  lambda: economica.autorizar_solicitud(admin, self._solicitar("E06", total).pk))
        self.paso("E07 cobertura 75 %",
                  lambda: economica.autorizar_solicitud(admin, self._solicitar("E07", parcial).pk))
        self.paso("E08 solicitud rechazada", self._rechazada, "E08", parcial)
        self.paso("E09 reclamo enviado con PDF", lambda: self._reclamo(self._rechazada("E09", parcial), "E09"))

        def reclamo_rechazado():                   # E10: segunda negativa; el Paciente vuelve a ver «Reclamar»
            solicitud = self._con_reclamo_presentado("E10", parcial)
            return economica.rechazar_solicitud(admin, solicitud.pk, MOTIVO_RECHAZO)
        self.paso("E10 reclamo rechazado", reclamo_rechazado)
        self.paso("E11 reclamo aceptado, 100 %", lambda: economica.autorizar_solicitud(
            admin, self._con_reclamo_presentado("E11", total).pk))
        self.paso("E12 reclamo aceptado, 75 %", lambda: economica.autorizar_solicitud(
            admin, self._con_reclamo_presentado("E12", parcial).pk))
        # E16: cobertura del 75 % y, después, el cupón: el Paciente paga el saldo con el 10 % de descuento.
        self.paso("E16 cobertura 75 %",
                  lambda: economica.autorizar_solicitud(admin, self._solicitar("E16", parcial).pk))

    # ------------------------------------------------------------------ cupones
    def _asignar(self, rol, codigo, clave):
        paciente = self.casos.pacientes[clave]
        economica.asignar_cupon_a_paciente(self.medico, codigo, SimpleNamespace(
            medico_id=str(self.medico.pk), paciente_id=str(paciente.pk)))
        self.cupones[rol] = codigo

    def cupones_de_los_casos(self):
        """Cuatro cupones del 10 %: libre para E15, libre para E16, consumido por el Paciente de E17 (en su Pago de
        E46) y asignado a otro Paciente (el de E19) para E18."""
        lote = self.paso("Cupones: lote del Gerente", economica.crear_cupones_gerencia, self.gerente, SimpleNamespace(
            gerente_id=str(self.gerente.pk), cantidad=4, porcentaje_descuento=Decimal("10"),
            medico_id=str(self.medico.pk)))
        if not lote:
            return
        libre_e15, libre_e16, usado, ajeno = (cupon.codigo for cupon in lote)
        for rol, codigo, clave in (("libre_E15", libre_e15, "E15"), ("libre_E16", libre_e16, "E16"),
                                   ("usado_E17", usado, "E17"), ("ajeno_E18", ajeno, "E19")):
            self.paso(f"Cupón {rol}: asignación al Paciente", self._asignar, rol, codigo, clave)

        def consumir():
            pago = Pago.objects.get(id_estudio=self.casos.mapa["E46"])
            economica.aplicar_cupon_a_pago(self.usuario("E17"), pago.pk, usado)
        if "usado_E17" in self.cupones:
            self.paso("Cupón usado_E17: canje en el Pago de E46", consumir)

    # ------------------------------------------------------------------ órdenes del día y recorridos
    def ordenes_del_dia(self):
        """Una Orden por Provincia con Muestras para retirar, armada «ayer a las 15:00» (con la API de Recorridos),
        y la Muestra de E28, que se extrajo después y queda fuera de las Órdenes de hoy."""
        dia = self.c.dia
        for nombre, provincia in self.provincias.items():
            orden = self.paso(f"Orden del día de {nombre}", logistica.generar_orden_del_dia_de_provincia,
                              id_provincia=provincia.pk, fecha=dia)
            if orden:
                fechar(OrdenDelDia, orden["orden"].pk, self.casos.t(1, 15))
        self.paso("E28: Muestra extraída después de armar las Órdenes", self._muestra_e28)
        self.paso("E30: recogida de transp-bsas", self._recogida_e30)

    def _muestra_e28(self):
        estudio = Estudio.objects.get(pk=self.casos.mapa["E28"].pk)
        estudio.fecha_alta, estudio.ultimo = estudio.fecha_creacion, estudio.fecha_actualizacion
        turno = Turno.objects.get(id_estudio=estudio)
        self.c.muestra(estudio, turno, volumen="3.10", transportista=None)
        self.c.guardar(estudio)

    def _recogida_e30(self):
        if self.c.dia != timezone.localdate():
            self.avisos.append("E30: hoy no es día hábil; la recogida de transp-bsas queda sin hacer.")
            return
        muestra = Muestra.objects.get(id_turno__id_estudio=self.casos.mapa["E30"])
        transportista = self.provincias["Buenos Aires"].id_usuario
        logistica.registrar_recogida(actor=transportista, id_centro=muestra.id_turno.id_centro_de_extraccion_id,
                                     ids_muestras=[muestra.pk])

    # ------------------------------------------------------------------ todo
    def ejecutar(self):
        with self._claves_propias_de_autorizacion():
            self.obras_sociales()
        self.cupones_de_los_casos()
        self.ordenes_del_dia()
        return self.fallos
