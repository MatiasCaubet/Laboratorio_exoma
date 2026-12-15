"""Pruebas del seed (`cargar_seed`): se cargan una vez con los stubs de `config.test_settings` (sin red) y se verifica que
cada caso del documento quede en el estado que describe, que las cuentas de todos los roles ingresen y que lo cargado sea
alcanzable por las reglas del core."""
from __future__ import annotations

import shutil
import tempfile
from decimal import Decimal
from io import StringIO
from unittest import mock

from django.contrib.auth import authenticate
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from estudios.estados import EstadoEstudio as E
from estudios.models import Estudio
from extracciones.models import CentroDeExtraccion, Muestra, Turno
from gestion_economica.models import Autorizacion, Cupon, Pago, Presupuesto, Solicitud
from integraciones.apigen import stub as apigen_stub
from integraciones.apigen.protocolo import GenHallazgoSecundario
from integraciones.obras_sociales import stub as os_stub
from integraciones.obras_sociales.protocolo import ObraSocialCatalogo
from logistica.models import OrdenDelDia, SampleSet
from resultados.models import Informe
from usuarios.models import Usuario

from . import datos
from .casos import hace_meses

HALLAZGOS = tuple(GenHallazgoSecundario(s, "Hallazgo secundario", "dominante") for s in (
    "BRCA1", "BRCA2", "APC", "MLH1", "MSH2", "MSH6", "PMS2", "TP53", "RET", "VHL"))
OBRAS = (ObraSocialCatalogo("sim-os-100", "DEMO-100", "IOMA", "IOMA", Decimal("100")),
         ObraSocialCatalogo("sim-os-075", "DEMO-075", "Galeno", None, Decimal("75")))


MEDIA_TMP = tempfile.mkdtemp(prefix="exoma-seed-")


def tearDownModule():
    shutil.rmtree(MEDIA_TMP, ignore_errors=True)


@override_settings(DEBUG=True, MEDIA_ROOT=MEDIA_TMP)
class CargarSeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # En los tests (config.test_settings) cada integración es su stub y no hay red. El stub de Obras sociales y el de
        # Hallazgos secundarios se amplían para que existan una obra social de cobertura total, una del 75 % y Genes de
        # sobra para los Estudios con Genes adicionales; el de SNOMED no conoce los SCTID del catálogo clínico (en la
        # carga real se confirman en SNOMED).
        sin_snomed = lambda catalogo: {str(s["sctid"]): (s["termino_preferido"], None)   # noqa: E731
                                       for p in catalogo["patologias"] for s in p["sintomas"]}
        with mock.patch.object(os_stub, "_CATALOGO", OBRAS), mock.patch.object(apigen_stub, "_HALLAZGOS", HALLAZGOS), \
                mock.patch("seed.externos.sintomas_snomed", side_effect=sin_snomed), \
                mock.patch("extracciones.calendario.preparar"), \
                mock.patch("httpx.Client.send", side_effect=AssertionError("llamada HTTP real")), \
                cls.captureOnCommitCallbacks(execute=True):
            cls.salida = StringIO()
            call_command("cargar_seed", base_local=True, stdout=cls.salida)
        cls.estudio = {}
        for linea in cls.salida.getvalue().splitlines():
            linea = linea.strip()
            if linea[:1] == "E" and linea[3:5] == ": " and "EST-" in linea:
                cls.estudio[linea[:3]] = Estudio.objects.get(pk=int(linea.split("EST-")[1][:4]))

    def estado(self, clave):
        return Estudio.objects.get(pk=self.estudio[clave].pk).estado

    # ------------------------------------------------------------------ general
    def test_estan_los_casos_y_cada_uno_tiene_su_paciente(self):
        # E33 (el lote se completa a 10) no tiene Estudio propio: lo provoca la llegada de E30.
        self.assertEqual(set(self.estudio), {f"E{n:02d}" for n in range(1, 47)} - {"E33"})
        logins = {clave: e.id_paciente.id_usuario.login for clave, e in self.estudio.items()}
        for n in range(1, 46):
            if n not in (17, 33):
                self.assertEqual(logins[f"E{n:02d}"], f"paciente-{n:02d}")
        self.assertEqual(logins["E17"], logins["E46"])           # E46 es el Paciente de E17

    def test_las_cuentas_de_todos_los_roles_ingresan_y_no_piden_cambiar_la_contrasena(self):
        logins = [d[0] for d in datos.MEDICOS] + [datos.ADMINISTRATIVO[0], datos.GERENTE[0], datos.DIRECTOR[0],
                                                   datos.BIOINFORMATICO[0]] + [t[0] for t in datos.TRANSPORTISTAS]
        logins += [f"paciente-{n:02d}" for n in (1, 17, 46 - 1)]
        for login in logins:
            usuario = Usuario.objects.get(login=login)
            self.assertFalse(usuario.debe_cambiar_contrasena, login)
            self.assertTrue(usuario.check_password(datos.CONTRASENA_SEED), login)
            self.assertTrue(usuario.id_persona.correo.startswith("notificacionesgrupo04+"), login)

    def test_el_gerente_tiene_el_id_que_conoce_el_modulo_de_cupones(self):
        self.assertEqual(Usuario.objects.get(login="gerente-01").pk, datos.GERENTE_ID_CUPONES)

    def test_los_centros_usan_las_coordenadas_del_documento(self):
        esperadas = {(-34.520034, -58.518733), (-38.006093, -57.562005), (-34.875098, -57.881115),
                     (-34.754677, -58.597656), (-31.413169, -64.186328), (-32.412135, -63.242752)}
        self.assertEqual({(c.lat, c.lon) for c in CentroDeExtraccion.objects.all()}, esperadas)
        self.assertEqual(CentroDeExtraccion.objects.filter(id_provincia__nombre="Córdoba").count(), 2)
        self.assertEqual(CentroDeExtraccion.objects.filter(id_provincia__nombre="Buenos Aires").count(), 4)

    def test_se_niega_sin_bandera_con_la_base_cargada_o_sin_debug(self):
        with self.assertRaises(CommandError):
            call_command("cargar_seed")
        with self.assertRaises(CommandError):
            call_command("cargar_seed", base_local=True)         # ya hay Pacientes
        with self.settings(DEBUG=False), self.assertRaises(CommandError):
            call_command("cargar_seed", base_local=True)

    # ------------------------------------------------------------------ A. presupuesto y genes
    def test_presupuestos_por_cantidad_de_genes(self):
        self.assertFalse(Presupuesto.objects.filter(id_estudio=self.estudio["E01"]).exists())
        self.assertEqual(self.estado("E01"), E.CREADO)
        for clave, genes, importe in (("E02", 5, "500"), ("E03", 6, "530"), ("E04", 8, "590")):
            estudio = self.estudio[clave]
            self.assertEqual(estudio.incluye_set.count(), genes, clave)
            self.assertEqual(Presupuesto.objects.get(id_estudio=estudio).importe, Decimal(importe), clave)

    # ------------------------------------------------------------------ B. obra social
    def test_solicitudes_de_obra_social(self):
        estados = {c: Solicitud.objects.get(referencia_externa=self.estudio[c]).estado
                   for c in ("E05", "E06", "E07", "E08", "E09", "E10", "E11", "E12", "E16")}
        self.assertEqual(estados, {"E05": "pendiente", "E06": "autorizada", "E07": "autorizada", "E08": "rechazada",
                                   "E09": "en_reclamo", "E10": "rechazada", "E11": "autorizada",
                                   "E12": "autorizada", "E16": "autorizada"})
        e09 = Solicitud.objects.get(referencia_externa=self.estudio["E09"])
        self.assertTrue(e09.archivo_demanda and e09.demanda_presentada_en is None)      # reclamo con PDF sin presentar
        e10 = Solicitud.objects.get(referencia_externa=self.estudio["E10"])
        self.assertEqual(Autorizacion.objects.filter(id_solicitud=e10, resultado="Rechazada").count(), 2)  # rechazada dos veces
        self.assertEqual(Solicitud.objects.get(referencia_externa=self.estudio["E12"]).porcentaje_cobertura, 75)
        self.assertEqual(Solicitud.objects.get(referencia_externa=self.estudio["E11"]).porcentaje_cobertura, 100)

    # ------------------------------------------------------------------ C. cupones
    def test_cupones_asignados_usado_y_ajeno(self):
        cupones = {c.id_paciente_id: c for c in Cupon.objects.all()}
        pacientes = {c: self.estudio[c].id_paciente_id for c in ("E15", "E16", "E17", "E19")}
        self.assertEqual({c.estado for c in cupones.values()}, {"paciente", "usado"})
        self.assertEqual(cupones[pacientes["E17"]].estado, "usado")
        for clave in ("E15", "E16", "E19"):
            self.assertEqual(cupones[pacientes[clave]].estado, "paciente", clave)
        self.assertTrue(all(c.porcentaje_descuento == 10 for c in cupones.values()))
        self.assertEqual(Pago.objects.get(id_estudio=self.estudio["E46"]).id_cupon.estado, "usado")      # el canje quedó en su Pago

    # ------------------------------------------------------------------ D. plazo de pago
    def test_plazo_de_pago(self):
        from gestion_economica.services import calcular_plazo_pago
        plazo = {c: calcular_plazo_pago(self.estudio[c]) for c in ("E19", "E20", "E21", "E22")}
        self.assertFalse(plazo["E19"].vencido)
        self.assertTrue(plazo["E20"].vencido and plazo["E20"].puede_renovar)
        self.assertFalse(plazo["E21"].vencido)
        self.assertTrue(plazo["E21"].renovado)
        self.assertTrue(plazo["E22"].vencido and not plazo["E22"].puede_renovar)

    # ------------------------------------------------------------------ E. turnos
    def test_pagado_sin_turno_y_turnos_por_provincia(self):
        self.assertEqual(self.estado("E23"), E.POR_PAGAR)
        self.assertFalse(Turno.objects.filter(id_estudio=self.estudio["E23"]).exists())
        for clave, provincia in (("E24", "Córdoba"), ("E25", "Buenos Aires")):
            turno = Turno.objects.get(id_estudio=self.estudio[clave])
            self.assertEqual(self.estado(clave), E.TURNO_SACADO)
            self.assertEqual(turno.id_centro_de_extraccion.id_provincia.nombre, provincia)
            self.assertGreater(turno.fecha_hora, timezone.now())

    # ------------------------------------------------------------------ F. orden del día y recorrido
    def test_ordenes_del_dia_por_provincia(self):
        ordenes = {o.id_usuario.login: o for o in OrdenDelDia.objects.all()}
        self.assertEqual(set(ordenes), {"transp-cba", "transp-bsas"})
        paradas = {login: {r.id_centro_de_extraccion.nombre for r in o.recorre_set.all()}
                   for login, o in ordenes.items()}
        self.assertEqual(paradas["transp-cba"], {"Centro de Extracción Córdoba Centro",
                                                 "Centro de Extracción Villa María"})
        self.assertEqual(paradas["transp-bsas"], {"Centro de Extracción Berisso", "Centro de Extracción Munro"})
        self.assertTrue(all(o.cerrado_en is None for o in ordenes.values()))
        # E26 y E29 (Córdoba) y E27 (Buenos Aires) esperan; E28 quedó fuera de las Órdenes de hoy.
        for clave in ("E26", "E27", "E28", "E29", "E31"):
            self.assertEqual(Muestra.objects.get(id_turno__id_estudio=self.estudio[clave]).estado_logistico,
                             Muestra.EstadoLogistico.LISTO_PARA_RETIRAR, clave)
        centro_e28 = Muestra.objects.get(id_turno__id_estudio=self.estudio["E28"]).id_turno.id_centro_de_extraccion
        self.assertNotIn(centro_e28.nombre, paradas["transp-bsas"] | paradas["transp-cba"])
        e30 = Muestra.objects.get(id_turno__id_estudio=self.estudio["E30"])
        if timezone.localdate().weekday() < 5:                # el recorrido de transp-bsas ya empezó
            self.assertEqual(e30.estado_logistico, Muestra.EstadoLogistico.EN_TRANSPORTE)
            self.assertEqual(e30.id_transportista.login, "transp-bsas")

    # ------------------------------------------------------------------ G y H. sample sets y remuestreo
    def test_unico_lote_abierto_con_nueve_y_los_casos_de_pompe(self):
        abiertos = SampleSet.objects.filter(fecha_listo_envio__isnull=True)
        self.assertEqual(abiertos.count(), 1)
        lote = abiertos.get()
        self.assertEqual(lote.muestras.count(), 9)
        origen = {m.id_transportista.login for m in lote.muestras.all()}
        self.assertEqual(origen, {"transp-cba", "transp-bsas"})                          # mezcla de provincias
        miembros = {m.id_turno.id_estudio_id for m in lote.muestras.all()}
        for clave in ("E32", "E35", "E36", "E37", "E38", "E40"):
            self.assertIn(self.estudio[clave].pk, miembros, clave)
        # Ninguno de los que no son urgentes lo es: 5 meses, 3 meses sin Pompe, adulto y 4 meses exactos.
        hoy = timezone.localdate()
        for clave in ("E35", "E36", "E37", "E38"):
            self.assertFalse(Muestra.objects.get(id_turno__id_estudio=self.estudio[clave])
                             .es_pompe_urgente(fecha_referencia=hoy), clave)

    def test_pompe_urgente_sale_con_tres_muestras(self):
        lote = SampleSet.objects.get(muestras__id_turno__id_estudio=self.estudio["E34"])
        self.assertEqual(lote.muestras.count(), 3)
        self.assertIsNotNone(lote.fecha_listo_envio)
        baby = self.estudio["E34"]
        llegada = Muestra.objects.get(id_turno__id_estudio=baby).fecha_llegada_central.date()
        self.assertGreater(baby.id_paciente.fecha_nacimiento, hace_meses(llegada, 4))   # tenía menos de 4 meses
        self.assertLess(baby.id_paciente.fecha_nacimiento, llegada)
        self.assertTrue(baby.id_paciente.correo_tutor)                                    # es menor: lleva Tutor

    def test_remuestreo_menos_de_2_ml_y_borde_de_2_ml(self):
        e39 = Muestra.objects.get(id_turno__id_estudio=self.estudio["E39"])
        self.assertTrue(e39.es_insuficiente)
        self.assertIsNone(e39.id_sample_set_id)
        e40 = Muestra.objects.get(id_turno__id_estudio=self.estudio["E40"])
        self.assertEqual(e40.volumen_ml, Decimal("2.00"))
        self.assertFalse(e40.es_insuficiente)
        self.assertIsNotNone(e40.id_sample_set_id)

    # ------------------------------------------------------------------ I y J. FedEx, bioinformática e informe
    def test_fedex_programado_retirado_y_llegada_a_la_facility(self):
        lote = SampleSet.objects.get(muestras__id_turno__id_estudio=self.estudio["E41"])
        self.assertTrue(lote.sellado)
        self.assertGreater(lote.fecha_hora_retiro_fedex, timezone.now())                  # programado
        self.assertFalse(lote.localizacion)
        lote = SampleSet.objects.get(muestras__id_turno__id_estudio=self.estudio["E42"])
        self.assertLess(lote.fecha_hora_retiro_fedex, timezone.now())                     # retirado
        self.assertEqual(self.estado("E42"), E.EN_VIAJE)
        self.assertEqual(lote.muestras.count(), 10)
        self.assertEqual(self.estado("E43"), E.PROCESANDO)

    def test_bioinformatica_y_resultado(self):
        self.assertEqual(self.estado("E44"), E.DATOS_RECIBIDOS)
        self.assertEqual(self.estado("E45"), E.EN_ANALISIS)
        self.assertEqual(self.estado("E46"), E.INFORMADO)
        e46 = Estudio.objects.get(pk=self.estudio["E46"].pk)
        self.assertEqual(e46.resultado, "Positivo")
        self.assertTrue(Informe.objects.get(id_estudio=e46).archivo_pdf)
        self.assertEqual(e46.id_bioinformatico.login, "bioinf-01")

    def test_ningun_estudio_queda_en_un_estado_inalcanzable(self):
        """Un lote cerrado nunca tiene menos de 10 Muestras salvo Pompe urgente, y toda Muestra Recibida con volumen
        suficiente tiene lote."""
        for lote in SampleSet.objects.filter(fecha_listo_envio__isnull=False):
            if lote.muestras.count() < 10:
                self.assertIn(self.estudio["E34"].pk, [m.id_turno.id_estudio_id for m in lote.muestras.all()])
        sin_lote = Muestra.objects.filter(estado_logistico=Muestra.EstadoLogistico.RECIBIDA, id_sample_set__isnull=True)
        self.assertTrue(all(m.es_insuficiente for m in sin_lote))
