"""Feature 10 de la fase 06: Tutor del Paciente menor (S04, Análisis v1.1 §2.2, P-29 provisorio).

Plan: plans/features/pacientes/plan-tutor.md.
Criterios provisorios del usuario (06-pacientes §3.4, 2026-11-28): solo el correo del Tutor, sin cuenta; umbral de
18 años. CT de la feature: las credenciales iniciales y su reenvío van en copia al Tutor mientras el Paciente sea menor.

Las fechas de nacimiento se calculan desde la fecha local de hoy, así que los tests no dependen del día en que corren.
Avisos, CDSS, Apigen y SNOMED se simulan como en `tests_credenciales.py`. Ningún test llama a la red.
"""
import json
from datetime import date, timedelta
from unittest.mock import patch

from django.test import Client, SimpleTestCase
from django.utils import timezone

from config.errores import DatosInvalidos, IntegracionNoDisponible
from integraciones.avisos.stub import _avisos, reiniciar
from notificaciones.models import Aviso
from notificaciones.services import EVENTO_CREDENCIALES, avisar
from usuarios.models import Persona
from usuarios.services import normalizar_email

from . import credenciales, services, tutor
from .models import Paciente
from .tests_credenciales import CredencialesBase

CORREO_PACIENTE = "anycorreo@gmail.com"
CORREO_TUTOR = "tutor.familia@gmail.com"


def _hace_anios(anios: int, *, dias: int = 0) -> date:
    """Fecha de hace `anios` años, corrida `dias` días. Un 29 de febrero inexistente pasa al 28."""
    hoy = timezone.localdate()
    try:
        base = hoy.replace(year=hoy.year - anios)
    except ValueError:
        base = hoy.replace(year=hoy.year - anios, day=28)
    return base + timedelta(days=dias)


class EdadTests(SimpleTestCase):
    """`tutor.edad` y `tutor.es_menor`: años cumplidos y umbral de 18 (P-29 provisorio)."""

    def test_el_dia_del_cumpleanos_18_ya_es_mayor(self):
        self.assertFalse(tutor.es_menor(date(2008, 12, 8), hoy=date(2026, 12, 8)))
        self.assertTrue(tutor.es_menor(date(2008, 12, 9), hoy=date(2026, 12, 8)))

    def test_nacido_un_29_de_febrero_cumple_el_1_de_marzo_en_anios_no_bisiestos(self):
        self.assertEqual(tutor.edad(date(2008, 2, 29), hoy=date(2026, 2, 28)), 17)
        self.assertEqual(tutor.edad(date(2008, 2, 29), hoy=date(2026, 3, 1)), 18)

    def test_el_umbral_es_18(self):
        self.assertEqual(tutor.EDAD_MAYORIA, 18)


class TutorAltaTests(CredencialesBase):
    """Alta de un Paciente menor: el correo del Tutor es obligatorio, se guarda y recibe copia de las credenciales."""

    def _menor(self, **cambios):
        return self._datos(fecha_nacimiento=_hace_anios(10), **cambios)

    def _destinatarios(self, paciente):
        return _avisos[f"credenciales-paciente-{paciente.id_usuario_id}"]["destinatarios"]

    def _sin_alta(self):
        self.assertEqual(Paciente.objects.count(), 0)
        self.assertEqual(_avisos, {})
        self.assertEqual(Aviso.objects.count(), 0)

    # ---- 422
    def test_menor_sin_correo_del_tutor_da_422_y_no_registra_nada(self):
        with self.assertRaisesMessage(DatosInvalidos, tutor.MENSAJE_FALTA):
            self._alta(self._menor())
        self._sin_alta()

    def test_menor_con_correo_del_tutor_en_blanco_da_422(self):
        with self.assertRaisesMessage(DatosInvalidos, tutor.MENSAJE_FALTA):
            self._alta(self._menor(correo_tutor="   "))
        self._sin_alta()

    def test_menor_con_correo_del_tutor_invalido_da_422(self):
        with self.assertRaisesMessage(DatosInvalidos, tutor.MENSAJE_FORMATO):
            self._alta(self._menor(correo_tutor="tutor-sin-arroba"))
        self._sin_alta()

    def test_correo_del_tutor_de_mas_de_254_caracteres_da_422(self):
        largo = f"{'a' * 250}@b.com"
        with self.assertRaisesMessage(DatosInvalidos, tutor.MENSAJE_LARGO):
            self._alta(self._menor(correo_tutor=largo))
        self._sin_alta()

    def test_mayor_con_correo_del_tutor_da_422(self):
        with self.assertRaisesMessage(DatosInvalidos, tutor.MENSAJE_ADULTO):
            self._alta(self._datos(correo_tutor=CORREO_TUTOR))
        self._sin_alta()

    # ---- umbral
    def test_quien_cumple_18_hoy_es_mayor_y_no_necesita_tutor(self):
        resultado = self._alta(self._datos(fecha_nacimiento=_hace_anios(18)))
        self.assertTrue(resultado.creado)
        self.assertIsNone(resultado.paciente.correo_tutor)

    def test_a_quien_le_falta_un_dia_para_cumplir_18_se_le_exige_tutor(self):
        with self.assertRaisesMessage(DatosInvalidos, tutor.MENSAJE_FALTA):
            self._alta(self._datos(fecha_nacimiento=_hace_anios(18, dias=1)))
        self._sin_alta()

    # ---- caso feliz
    def test_menor_con_correo_del_tutor_lo_guarda_normalizado(self):
        entrada = "  Tutor.Familia@Gmail.com "
        resultado = self._alta(self._menor(correo_tutor=entrada))
        self.assertTrue(resultado.creado)
        paciente = Paciente.objects.get(pk=resultado.paciente.pk)
        self.assertEqual(paciente.correo_tutor, normalizar_email(entrada))
        # El Tutor no tiene cuenta ni Persona (06-pacientes §3.4, D-22).
        self.assertFalse(Persona.objects.filter(correo__iexact=CORREO_TUTOR).exists())

    def test_las_credenciales_van_al_paciente_y_en_copia_al_tutor(self):
        resultado = self._alta(self._menor(correo_tutor=CORREO_TUTOR))
        self.assertEqual(self._destinatarios(resultado.paciente), [CORREO_PACIENTE, CORREO_TUTOR])
        contenido = _avisos[f"credenciales-paciente-{resultado.paciente.id_usuario_id}"]["contenido"]
        self.assertIn(services.MENSAJE_COPIA_TUTOR, contenido)
        self.assertIn(resultado.contrasena_inicial, contenido)
        # Un solo Aviso, del Paciente: el Tutor no es Usuario.
        registro = Aviso.objects.get()
        self.assertEqual(registro.id_usuario_id, resultado.paciente.id_usuario_id)
        self.assertEqual(registro.evento, EVENTO_CREDENCIALES)

    def test_el_mayor_recibe_las_credenciales_solo_en_su_correo(self):
        resultado = self._alta()
        self.assertIsNone(resultado.paciente.correo_tutor)
        self.assertEqual(self._destinatarios(resultado.paciente), [CORREO_PACIENTE])
        contenido = _avisos[f"credenciales-paciente-{resultado.paciente.id_usuario_id}"]["contenido"]
        self.assertNotIn(services.MENSAJE_COPIA_TUTOR, contenido)

    def test_si_el_correo_del_tutor_es_el_del_paciente_se_envia_una_sola_vez(self):
        resultado = self._alta(self._menor(correo_tutor=CORREO_PACIENTE.upper()))
        self.assertEqual(self._destinatarios(resultado.paciente), [CORREO_PACIENTE])

    def test_dos_hermanos_pueden_compartir_el_tutor(self):
        primero = self._alta(self._menor(correo_tutor=CORREO_TUTOR))
        segundo = self._alta(self._menor(dni="30111223", email="hermano@gmail.com", correo_tutor=CORREO_TUTOR))
        self.assertTrue(primero.creado and segundo.creado)
        self.assertEqual(Paciente.objects.filter(correo_tutor=CORREO_TUTOR).count(), 2)

    def test_el_correo_del_tutor_puede_ser_de_una_persona_registrada(self):
        # Sin 409: el correo del Tutor no es el correo de una Persona nueva.
        Persona.objects.create(nombre="Rosa", apellido="Gómez", correo=CORREO_TUTOR)
        resultado = self._alta(self._menor(correo_tutor=CORREO_TUTOR))
        self.assertTrue(resultado.creado)

    # ---- Paciente existente
    def test_el_paciente_existente_ignora_el_correo_del_tutor(self):
        primero = self._alta(self._menor(correo_tutor=CORREO_TUTOR))
        cantidad = len(_avisos)
        segundo = self._alta(self._menor(correo_tutor="otro.tutor@gmail.com"))
        self.assertFalse(segundo.creado)
        self.assertEqual(Paciente.objects.get(pk=primero.paciente.pk).correo_tutor, CORREO_TUTOR)
        self.assertEqual(len(_avisos), cantidad)

    def test_el_paciente_existente_no_exige_el_correo_del_tutor(self):
        self._alta(self._menor(correo_tutor=CORREO_TUTOR))
        segundo = self._alta(self._menor())               # sin correo del Tutor: se selecciona igual
        self.assertFalse(segundo.creado)

    # ---- privacidad del log
    def test_una_falla_del_envio_no_registra_el_correo_del_tutor_en_el_log(self):
        with self._avisos_caido(IntegracionNoDisponible("caído", servicio="Avisos")):
            with self.assertLogs(level="DEBUG") as registro:
                resultado = self._alta(self._menor(correo_tutor=CORREO_TUTOR))
        self.assertTrue(resultado.creado)
        self.assertEqual(Paciente.objects.get(pk=resultado.paciente.pk).correo_tutor, CORREO_TUTOR)
        self.assertNotIn(CORREO_TUTOR, "\n".join(registro.output))


class TutorHttpTests(CredencialesBase):
    """POST /api/pacientes/ con `correo_tutor`: 422 con `detail` en texto y el correo fuera de la respuesta."""

    def _post(self, **cambios):
        cliente = Client()
        cliente.force_login(self.medico)
        payload = {
            "dni": "30111222", "nombre": "Ana", "apellido": "Gómez",
            "fecha_nacimiento": _hace_anios(10).isoformat(), "telefono": "2215551234", "email": CORREO_PACIENTE,
            "resumen_historia_clinica": "Resumen", "tipo_sospecha": "Clínica",
            "sintomas": [{"sctid": "247398009", "termino_preferido": "dolor neuropático"}],
        }
        payload.update(cambios)
        with patch("integraciones.obtener_cliente", side_effect=lambda nombre, **kw: self.cliente_http[nombre]):
            with self.captureOnCommitCallbacks(execute=True):
                return cliente.post("/api/pacientes/", data=json.dumps(payload), content_type="application/json")

    def test_menor_sin_correo_del_tutor_responde_422_con_detail(self):
        respuesta = self._post()
        self.assertEqual(respuesta.status_code, 422, respuesta.content)
        self.assertEqual(respuesta.json()["detail"], tutor.MENSAJE_FALTA)
        # La SPA muestra este mensaje junto al campo del correo del Tutor.
        self.assertEqual(respuesta.json()["errores"], {"correo_tutor": tutor.MENSAJE_FALTA})

    def test_menor_con_correo_del_tutor_responde_201_sin_devolverlo(self):
        respuesta = self._post(correo_tutor=CORREO_TUTOR)
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertNotIn(CORREO_TUTOR, respuesta.content.decode())
        self.assertNotIn("correo_tutor", respuesta.json())

    def test_mayor_con_correo_del_tutor_responde_422(self):
        respuesta = self._post(fecha_nacimiento="1990-05-17", correo_tutor=CORREO_TUTOR)
        self.assertEqual(respuesta.status_code, 422, respuesta.content)
        self.assertEqual(respuesta.json()["detail"], tutor.MENSAJE_ADULTO)


class TutorReenvioTests(CredencialesBase):
    """Reenvío de credenciales (plan-reenvio-credenciales.md) de un Paciente con Tutor."""

    def setUp(self):
        super().setUp()
        self.paciente = self._alta(self._datos(fecha_nacimiento=_hace_anios(10), correo_tutor=CORREO_TUTOR)).paciente
        reiniciar()                       # se descarta el correo del alta para mirar solo el del reenvío

    def _reenviar(self):
        self.assertTrue(credenciales.reenviar_credenciales_iniciales(actor=self.medico, paciente_id=self.paciente.pk))
        prefijo = f"credenciales-paciente-{self.paciente.id_usuario_id}-reenvio-"
        claves = [c for c in _avisos if c.startswith(prefijo)]
        self.assertEqual(len(claves), 1)
        return _avisos[claves[0]]

    def test_el_reenvio_a_un_menor_incluye_al_tutor(self):
        aviso = self._reenviar()
        self.assertEqual(aviso["destinatarios"], [CORREO_PACIENTE, CORREO_TUTOR])
        self.assertIn(services.MENSAJE_COPIA_TUTOR, aviso["contenido"])

    def test_el_reenvio_despues_de_cumplir_18_va_solo_al_paciente(self):
        # Simula el paso del tiempo: el Paciente ya cumplió 18 años.
        Paciente.objects.filter(pk=self.paciente.pk).update(fecha_nacimiento=_hace_anios(18))
        aviso = self._reenviar()
        self.assertEqual(aviso["destinatarios"], [CORREO_PACIENTE])
        self.assertNotIn(services.MENSAJE_COPIA_TUTOR, aviso["contenido"])
        # El correo del Tutor se conserva como dato del alta.
        self.assertEqual(Paciente.objects.get(pk=self.paciente.pk).correo_tutor, CORREO_TUTOR)


class AvisarConCorreosAdicionalesTests(CredencialesBase):
    """`notificaciones.services.avisar(correos_adicionales=...)`: el ajuste que la feature 10 necesita."""

    def setUp(self):
        super().setUp()
        self.paciente = self._alta().paciente
        reiniciar()
        Aviso.objects.all().delete()

    def _avisar(self, usuarios, adicionales):
        return avisar(evento=EVENTO_CREDENCIALES, usuarios=usuarios, asunto="Asunto", mensaje="Mensaje",
                      clave="clave-adicionales", estudio=None, correos_adicionales=adicionales)

    def test_suma_los_adicionales_sin_repetir_y_registra_solo_a_los_usuarios(self):
        adicionales = ["Tutor@Gmail.com", CORREO_PACIENTE.upper(), "tutor@gmail.com", "", None]
        self.assertTrue(self._avisar([self.paciente.id_usuario], adicionales))
        self.assertEqual(_avisos["clave-adicionales"]["destinatarios"], [CORREO_PACIENTE, "Tutor@Gmail.com"])
        self.assertEqual(Aviso.objects.count(), 1)
        self.assertEqual(Aviso.objects.get().id_usuario_id, self.paciente.id_usuario_id)

    def test_sin_usuarios_con_correo_no_envia_a_los_adicionales(self):
        with self.assertLogs("notificaciones", level="WARNING"):
            self.assertFalse(self._avisar([], [CORREO_TUTOR]))
        self.assertEqual(_avisos, {})
        self.assertEqual(Aviso.objects.count(), 0)
