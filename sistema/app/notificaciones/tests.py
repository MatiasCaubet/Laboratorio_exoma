"""Tests de la bandeja del Administrativo y de los Avisos internos (fase 12, t-3-12-1 y t-3-12-3)."""
from decimal import Decimal

from django.test import Client, TestCase, override_settings
from django.utils import timezone
from io import StringIO
from contextlib import redirect_stdout
from unittest.mock import patch, MagicMock

from config.factories import estudio, usuario
from estudios.estados import EstadoEstudio
from gestion_economica.models import Autorizacion, Presupuesto
from logistica.models import SampleSet
from usuarios.roles import ADMINISTRATIVO, BIOINFORMATICO, MEDICO_TRATANTE, PACIENTE

from .models import Aviso


class BaseNotificaciones(TestCase):
    def setUp(self):
        self.admin = usuario("admin-bandeja", ADMINISTRATIVO)
        self.medico = usuario("medico-bandeja", MEDICO_TRATANTE)
        self._n = 0

    def nuevo_estudio(self, estado):
        self._n += 1
        return estudio(estado, medico=self.medico, paciente_usuario=usuario(f"pac-{self._n}", PACIENTE))

    def cliente(self, actor=None):
        c = Client()
        if actor:
            c.force_login(actor)
        return c


class BandejaTests(BaseNotificaciones):
    def setUp(self):
        super().setUp()
        ahora = timezone.now()
        # presupuesto: Creado sin Presupuesto (cuenta 1); el que ya tiene Presupuesto no cuenta.
        self.sin_presupuesto = self.nuevo_estudio(EstadoEstudio.CREADO)
        Presupuesto.objects.create(id_estudio=self.nuevo_estudio(EstadoEstudio.CREADO), importe=Decimal("500"))
        # autorizacion_os: Pendiente sin decisión y Pendiente rechazado cuentan; el autorizado no.
        self.nuevo_estudio(EstadoEstudio.PENDIENTE_AUTORIZACION)
        rechazado = self.nuevo_estudio(EstadoEstudio.PENDIENTE_AUTORIZACION)
        Autorizacion.objects.create(id_estudio=rechazado, resultado=Autorizacion.Resultado.RECHAZADA)
        autorizado = self.nuevo_estudio(EstadoEstudio.PENDIENTE_AUTORIZACION)
        Autorizacion.objects.create(id_estudio=autorizado, resultado=Autorizacion.Resultado.AUTORIZADA)
        # lotes: uno por etapa, más uno abierto que no está en ningún grupo.
        SampleSet.objects.create()
        self.esperando = SampleSet.objects.create(fecha_listo_envio=ahora)
        SampleSet.objects.create(fecha_listo_envio=ahora, fecha_autorizacion_ministerio=ahora)
        SampleSet.objects.create(fecha_listo_envio=ahora, fecha_autorizacion_ministerio=ahora, sellado=True)
        SampleSet.objects.create(fecha_listo_envio=ahora, fecha_autorizacion_ministerio=ahora, sellado=True,
                                 id_retiro_fedex="R-1")

    def test_conteos_por_grupo_y_ministerio_solo_lectura(self):
        r = self.cliente(self.admin).get("/api/notificaciones/bandeja")
        self.assertEqual(r.status_code, 200)
        grupos = {g["clave"]: g for g in r.json()}
        self.assertEqual({k: g["cantidad"] for k, g in grupos.items()},
                         {"presupuesto": 1, "autorizacion_os": 2, "sellado": 1, "retiro": 1, "ministerio": 1})
        self.assertTrue(grupos["ministerio"]["solo_lectura"])
        self.assertFalse(any(g["solo_lectura"] for k, g in grupos.items() if k != "ministerio"))

    def test_elementos_de_un_grupo(self):
        r = self.cliente(self.admin).get("/api/notificaciones/bandeja/presupuesto")
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertEqual(cuerpo["count"], 1)
        item = cuerpo["items"][0]
        self.assertEqual((item["tipo"], item["id"], item["codigo"]),
                         ("estudio", self.sin_presupuesto.pk, f"EST-{self.sin_presupuesto.pk:04d}"))
        lote = self.cliente(self.admin).get("/api/notificaciones/bandeja/ministerio").json()["items"][0]
        self.assertEqual((lote["tipo"], lote["id"]), ("sample_set", self.esperando.pk))

    def test_no_transiciona_estados(self):
        self.cliente(self.admin).get("/api/notificaciones/bandeja")
        self.sin_presupuesto.refresh_from_db()
        self.assertEqual(self.sin_presupuesto.estado, EstadoEstudio.CREADO)

    def test_grupo_inexistente_404(self):
        self.assertEqual(self.cliente(self.admin).get("/api/notificaciones/bandeja/otro").status_code, 404)

    def test_paginacion(self):
        for _ in range(21):
            self.nuevo_estudio(EstadoEstudio.CREADO)
        c = self.cliente(self.admin)
        primera = c.get("/api/notificaciones/bandeja/presupuesto").json()
        segunda = c.get("/api/notificaciones/bandeja/presupuesto?page=2").json()
        self.assertEqual(primera["count"], 22)
        self.assertEqual((len(primera["items"]), len(segunda["items"])), (20, 2))

    def test_permisos(self):
        for ruta in ("/api/notificaciones/bandeja", "/api/notificaciones/bandeja/presupuesto"):
            self.assertEqual(self.cliente().get(ruta).status_code, 401)
            for rol in (MEDICO_TRATANTE, PACIENTE, BIOINFORMATICO):
                actor = usuario(f"otro-{rol}-{ruta.count('/')}", rol)
                self.assertEqual(self.cliente(actor).get(ruta).status_code, 403, (ruta, rol))


class MisAvisosTests(BaseNotificaciones):
    def test_solo_avisos_propios_ordenados(self):
        e = self.nuevo_estudio(EstadoEstudio.INFORMADO)
        otro = usuario("otro-avisos", PACIENTE)
        ahora = timezone.now()
        viejo = Aviso.objects.create(evento="Informe disponible", canal="correo", fecha_envio=ahora - timezone.timedelta(days=1),
                                     id_usuario=self.medico, id_estudio=e)
        nuevo = Aviso.objects.create(evento="Remuestreo", canal="correo", fecha_envio=ahora, id_usuario=self.medico)
        Aviso.objects.create(evento="Informe disponible", canal="correo", fecha_envio=ahora, id_usuario=otro, id_estudio=e)
        r = self.cliente(self.medico).get("/api/notificaciones/mis-avisos")
        self.assertEqual(r.status_code, 200)
        items = r.json()["items"]
        self.assertEqual([i["id"] for i in items], [nuevo.pk, viejo.pk])
        self.assertIsNone(items[0]["codigo_estudio"])
        self.assertEqual(items[1]["codigo_estudio"], f"EST-{e.pk:04d}")

    def test_sin_sesion_401(self):
        self.assertEqual(self.cliente().get("/api/notificaciones/mis-avisos").status_code, 401)


class ChatbotPacientesTests(TestCase):
    """POST /api/chatbot/ (ESC-34): solo el Paciente; el cliente usa el stub en los tests."""

    def _cliente(self, rol, login):
        from django.test import Client
        from config.factories import usuario
        c = Client()
        c.force_login(usuario(login, rol))
        return c

    def test_paciente_consulta_y_recibe_respuesta(self):
        from usuarios.roles import PACIENTE
        r = self._cliente(PACIENTE, 'pac-chat').post('/api/chatbot/', {'mensaje': '¿Qué es un exoma?'},
                                                     content_type='application/json')
        self.assertEqual(r.status_code, 200)
        datos = r.json()
        self.assertTrue(datos['conversacion_id'])
        self.assertTrue(datos['simulado'])
        self.assertIn(datos['tipo'], ('respuesta', 'fuera_de_alcance', 'derivar_medico', 'sin_informacion'))

    def test_otros_roles_403(self):
        from usuarios.roles import ADMINISTRATIVO, GERENTE_MEDICO, MEDICO_TRATANTE
        for i, rol in enumerate((MEDICO_TRATANTE, ADMINISTRATIVO, GERENTE_MEDICO)):
            r = self._cliente(rol, f'rol-chat-{i}').post('/api/chatbot/', {'mensaje': 'hola'},
                                                         content_type='application/json')
            self.assertEqual(r.status_code, 403, rol)

    def test_sin_sesion_401(self):
        from django.test import Client
        r = Client().post('/api/chatbot/', {'mensaje': 'hola'}, content_type='application/json')
        self.assertEqual(r.status_code, 401)

    def test_mensaje_invalido(self):
        from usuarios.roles import PACIENTE
        c = self._cliente(PACIENTE, 'pac-chat-2')
        self.assertEqual(c.post('/api/chatbot/', {'mensaje': ''}, content_type='application/json').status_code, 422)
        self.assertEqual(c.post('/api/chatbot/', {'mensaje': 'x' * 1001}, content_type='application/json').status_code, 422)
        self.assertEqual(c.post('/api/chatbot/', {'mensaje': '   '}, content_type='application/json').status_code, 400)

    def test_chatbot_apagado_devuelve_503_con_detail(self):
        from unittest.mock import patch
        from integraciones.chatbot.protocolo import ChatbotApagado
        from usuarios.roles import PACIENTE
        with patch('notificaciones.services.obtener_cliente') as fabrica:
            fabrica.return_value.consultar.side_effect = ChatbotApagado('Apagado por mantenimiento.')
            r = self._cliente(PACIENTE, 'pac-chat-3').post('/api/chatbot/', {'mensaje': 'hola'},
                                                           content_type='application/json')
        self.assertEqual((r.status_code, r.json()['detail']), (503, 'Apagado por mantenimiento.'))


# ==============================================================================
# Tests de enviar_codigo_2fa (t-3-12-5)
# ==============================================================================

class EnviarCodigo2FATests(TestCase):
    """Tests para la función enviar_codigo_2fa (t-3-12-5)."""

    def setUp(self):
        from integraciones.avisos.stub import reiniciar
        reiniciar()

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=True,
        SEGUNDO_FACTOR_CODIGO_EXPIRACION_MIN=15,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_envio_ok_devuelve_true_y_no_crea_aviso(self):
        """Envío exitoso en modo stub con DEBUG=True: devuelve True, no crea Aviso."""
        from notificaciones.services import enviar_codigo_2fa
        from notificaciones.models import Aviso
        from integraciones.avisos.stub import reiniciar
        
        reiniciar()
        self.assertEqual(Aviso.objects.count(), 0)
        
        ok = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="123456",
            intento_id=1,
            n_envio=1,
        )
        
        self.assertTrue(ok)
        self.assertEqual(Aviso.objects.count(), 0, "No debe crear Aviso")

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=True,
        SEGUNDO_FACTOR_CODIGO_EXPIRACION_MIN=15,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_stub_debug_true_imprime_codigo(self):
        """En modo stub con DEBUG=True: imprime código en consola con prefijo [2FA-DEV]."""
        from notificaciones.services import enviar_codigo_2fa
        from io import StringIO
        from contextlib import redirect_stdout
        
        out = StringIO()
        with redirect_stdout(out):
            ok = enviar_codigo_2fa(
                destinatario_email="test@test.com",
                codigo="123456",
                intento_id=42,
                n_envio=1,
            )
        
        self.assertTrue(ok)
        output = out.getvalue()
        self.assertIn("[2FA-DEV]", output)
        self.assertIn("123456", output)

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=False,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_stub_debug_false_no_envia_devuelve_false(self):
        """En modo stub con DEBUG=False y 2FA on: no envía, loggea error, devuelve False."""
        from notificaciones.services import enviar_codigo_2fa
        
        ok = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="123456",
            intento_id=99,
            n_envio=1,
        )
        
        self.assertFalse(ok)

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=True,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_idempotencia_misma_clave(self):
        """Misma clave_idempotencia y contenido: segundo envío devuelve True (creado=False)."""
        from notificaciones.services import enviar_codigo_2fa
        from integraciones.avisos.stub import reiniciar
        
        reiniciar()
        
        # Primer envío
        ok1 = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="123456",
            intento_id=100,
            n_envio=1,
        )
        
        # Segundo envío con misma clave y contenido (simula reintento)
        ok2 = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="123456",
            intento_id=100,
            n_envio=1,  # misma n_envio = misma clave
        )
        
        self.assertTrue(ok1)
        self.assertTrue(ok2)  # segundo también OK (idempotente)

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=True,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_idempotencia_contenido_diferente_falla_409(self):
        """Misma clave pero contenido diferente: IntegracionRechazada -> False."""
        from notificaciones.services import enviar_codigo_2fa
        from integraciones.avisos.stub import reiniciar
        
        reiniciar()
        
        # Primer envío con código A
        ok1 = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="111111",
            intento_id=200,
            n_envio=1,
        )
        self.assertTrue(ok1)
        
        # Segundo envío con MISMA clave (intento_id=200, n_envio=1) pero código B
        ok2 = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="222222",
            intento_id=200,
            n_envio=1,  # misma clave 2fa-200-1
        )
        
        self.assertFalse(ok2)

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=True,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_claves_y_referencia_siguen_formato_plan(self):
        """Verifica formato: Idempotency-Key '2fa-{intento_id}-{n_envio}', referencia '2FA-{intento_id}'."""
        from notificaciones.services import enviar_codigo_2fa
        from integraciones.avisos.stub import reiniciar, _avisos
        
        reiniciar()
        
        ok = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="123456",
            intento_id=123,
            n_envio=2,
        )
        
        self.assertTrue(ok)
        
        # Verificar que la clave idempotencia y referencia están en _avisos con formato correcto
        # La clave en _avisos es la idempotency-key: "2fa-123-2"
        self.assertIn("2fa-123-2", _avisos)
        aviso = _avisos["2fa-123-2"]
        # Referencia guardada en el contenido: ["asunto", "mensaje", "referencia", "destinatarios"]
        import json
        contenido = json.loads(aviso["contenido"])
        self.assertEqual(contenido[2], "2FA-123")  # referencia

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=False,
        INTEGRACION_AVISOS_MODO="http",
    )
    def test_envio_ok_http_devuelve_true_no_crea_aviso(self):
        """En modo HTTP con envío exitoso: True, no crea Aviso."""
        from notificaciones.services import enviar_codigo_2fa
        from unittest.mock import patch, MagicMock
        from notificaciones.models import Aviso
        
        self.assertEqual(Aviso.objects.count(), 0)
        
        with patch('notificaciones.services.obtener_cliente') as mock_obtener:
            mock_cliente = MagicMock()
            mock_obtener.return_value = mock_cliente
            
            ok = enviar_codigo_2fa(
                destinatario_email="test@test.com",
                codigo="123456",
                intento_id=1,
                n_envio=1,
            )
            
            self.assertTrue(ok)
            self.assertEqual(Aviso.objects.count(), 0)
            mock_cliente.enviar_aviso.assert_called_once()
            call_kwargs = mock_cliente.enviar_aviso.call_args.kwargs
            self.assertEqual(call_kwargs["asunto"], "Código de verificación GenomIT")
            self.assertEqual(call_kwargs["clave_idempotencia"], "2fa-1-1")
            self.assertEqual(call_kwargs["referencia"], "2FA-1")

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=False,
        INTEGRACION_AVISOS_MODO="http",
    )
    def test_integracion_no_disponible_una_vez_luego_ok(self):
        """IntegracionNoDisponible una vez y luego OK -> True (2 llamadas, misma clave)."""
        from notificaciones.services import enviar_codigo_2fa
        from unittest.mock import patch, MagicMock
        from config.errores import IntegracionNoDisponible
        
        call_count = 0
        
        def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                from config.errores import IntegracionNoDisponible
                raise IntegracionNoDisponible("Servicio no disponible")
            return Ma
# ==============================================================================
# Tests de enviar_codigo_2fa (t-3-12-5)
# ==============================================================================

class EnviarCodigo2FATests(TestCase):
    """Tests para la función enviar_codigo_2fa (t-3-12-5)."""

    def setUp(self):
        from integraciones.avisos.stub import reiniciar
        reiniciar()

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=True,
        SEGUNDO_FACTOR_CODIGO_EXPIRACION_MIN=15,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_envio_ok_devuelve_true_y_no_crea_aviso(self):
        """Envío exitoso en modo stub con DEBUG=True: devuelve True, no crea Aviso."""
        from notificaciones.services import enviar_codigo_2fa
        from notificaciones.models import Aviso
        from integraciones.avisos.stub import reiniciar
        
        reiniciar()
        self.assertEqual(Aviso.objects.count(), 0)
        
        ok = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="123456",
            intento_id=1,
            n_envio=1,
        )
        
        self.assertTrue(ok)
        self.assertEqual(Aviso.objects.count(), 0, "No debe crear Aviso")

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=True,
        SEGUNDO_FACTOR_CODIGO_EXPIRACION_MIN=15,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_stub_debug_true_imprime_codigo(self):
        """En modo stub con DEBUG=True: imprime código en consola con prefijo [2FA-DEV]."""
        from notificaciones.services import enviar_codigo_2fa
        from io import StringIO
        from contextlib import redirect_stdout
        
        out = StringIO()
        with redirect_stdout(out):
            ok = enviar_codigo_2fa(
                destinatario_email="test@test.com",
                codigo="123456",
                intento_id=42,
                n_envio=1,
            )
        
        self.assertTrue(ok)
        output = out.getvalue()
        self.assertIn("[2FA-DEV]", output)
        self.assertIn("123456", output)

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=False,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_stub_debug_false_no_envia_devuelve_false(self):
        """En modo stub con DEBUG=False y 2FA on: no envía, loggea error, devuelve False."""
        from notificaciones.services import enviar_codigo_2fa
        
        ok = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="123456",
            intento_id=99,
            n_envio=1,
        )
        
        self.assertFalse(ok)

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=True,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_idempotencia_misma_clave(self):
        """Misma clave_idempotencia y contenido: segundo envío devuelve True (creado=False)."""
        from notificaciones.services import enviar_codigo_2fa
        from integraciones.avisos.stub import reiniciar
        
        reiniciar()
        
        # Primer envío
        ok1 = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="123456",
            intento_id=100,
            n_envio=1,
        )
        
        # Segundo envío con misma clave y contenido (simula reintento)
        ok2 = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="123456",
            intento_id=100,
            n_envio=1,  # misma n_envio = misma clave
        )
        
        self.assertTrue(ok1)
        self.assertTrue(ok2)  # segundo también OK (idempotente)

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=True,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_idempotencia_contenido_diferente_falla_409(self):
        """Misma clave pero contenido diferente: IntegracionRechazada -> False."""
        from notificaciones.services import enviar_codigo_2fa
        from integraciones.avisos.stub import reiniciar
        
        reiniciar()
        
        # Primer envío con código A
        ok1 = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="111111",
            intento_id=200,
            n_envio=1,
        )
        self.assertTrue(ok1)
        
        # Segundo envío con MISMA clave (intento_id=200, n_envio=1) pero código B
        ok2 = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="222222",
            intento_id=200,
            n_envio=1,  # misma clave 2fa-200-1
        )
        
        self.assertFalse(ok2)

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=True,
        INTEGRACION_AVISOS_MODO="stub",
    )
    def test_claves_y_referencia_siguen_formato_plan(self):
        """Verifica formato: Idempotency-Key '2fa-{intento_id}-{n_envio}', referencia '2FA-{intento_id}'."""
        from notificaciones.services import enviar_codigo_2fa
        from integraciones.avisos.stub import reiniciar, _avisos
        
        reiniciar()
        
        ok = enviar_codigo_2fa(
            destinatario_email="test@test.com",
            codigo="123456",
            intento_id=123,
            n_envio=2,
        )
        
        self.assertTrue(ok)
        
        # Verificar que la clave idempotencia y referencia están en _avisos con formato correcto
        # La clave en _avisos es la idempotency-key: "2fa-123-2"
        self.assertIn("2fa-123-2", _avisos)
        aviso = _avisos["2fa-123-2"]
        # Referencia guardada en el contenido: ["asunto", "mensaje", "referencia", "destinatarios"]
        import json
        contenido = json.loads(aviso["contenido"])
        self.assertEqual(contenido[2], "2FA-123")  # referencia

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=False,
    )
    def test_envio_ok_http_devuelve_true_no_crea_aviso(self):
        """En modo HTTP con envío exitoso: True, no crea Aviso."""
        from notificaciones.services import enviar_codigo_2fa
        from unittest.mock import patch, MagicMock
        from notificaciones.models import Aviso
        
        self.assertEqual(Aviso.objects.count(), 0)
        
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "http"}, clear=False):
            with patch('notificaciones.services.obtener_cliente') as mock_obtener:
                mock_cliente = MagicMock()
                mock_obtener.return_value = mock_cliente
                
                ok = enviar_codigo_2fa(
                    destinatario_email="test@test.com",
                    codigo="123456",
                    intento_id=1,
                    n_envio=1,
                )
                
                self.assertTrue(ok)
                self.assertEqual(Aviso.objects.count(), 0)
                mock_cliente.enviar_aviso.assert_called_once()
                call_kwargs = mock_cliente.enviar_aviso.call_args.kwargs
                self.assertEqual(call_kwargs["asunto"], "Código de verificación GenomIT")
                self.assertEqual(call_kwargs["clave_idempotencia"], "2fa-1-1")
                self.assertEqual(call_kwargs["referencia"], "2FA-1")

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=False,
    )
    def test_integracion_no_disponible_una_vez_luego_ok(self):
        """IntegracionNoDisponible una vez y luego OK -> True (2 llamadas, misma clave)."""
        from notificaciones.services import enviar_codigo_2fa
        from unittest.mock import patch, MagicMock
        from config.errores import IntegracionNoDisponible
        
        call_count = 0
        
        def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                from config.errores import IntegracionNoDisponible
                raise IntegracionNoDisponible("Servicio no disponible")
            return MagicMock()
        
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "http"}, clear=False):
            with patch('notificaciones.services.obtener_cliente') as mock_obtener:
                mock_cliente = MagicMock()
                mock_cliente.enviar_aviso.side_effect = side_effect
                mock_obtener.return_value = mock_cliente
                
                ok = enviar_codigo_2fa(
                    destinatario_email="test@test.com",
                    codigo="123456",
                    intento_id=1,
                    n_envio=1,
                )
                
                self.assertTrue(ok)
                self.assertEqual(call_count, 2)  # 1 fallo + 1 reintento exitoso
                self.assertEqual(mock_cliente.enviar_aviso.call_count, 2)

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=False,
    )
    def test_integracion_no_disponible_dos_veces_falla(self):
        """IntegracionNoDisponible dos veces -> False."""
        from notificaciones.services import enviar_codigo_2fa
        from unittest.mock import patch, MagicMock
        from config.errores import IntegracionNoDisponible
        
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "http"}, clear=False):
            with patch('notificaciones.services.obtener_cliente') as mock_obtener:
                mock_cliente = MagicMock()
                from config.errores import IntegracionNoDisponible
                mock_cliente.enviar_aviso.side_effect = IntegracionNoDisponible("Servicio caído")
                mock_obtener.return_value = mock_cliente
                
                ok = enviar_codigo_2fa(
                    destinatario_email="test@test.com",
                    codigo="123456",
                    intento_id=1,
                    n_envio=1,
                )
                
                self.assertFalse(ok)

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=False,
    )
    def test_integracion_rechazada_devuelve_false(self):
        """IntegracionRechazada (409/4xx) -> False, 1 sola llamada."""
        from notificaciones.services import enviar_codigo_2fa
        from unittest.mock import patch, MagicMock
        from config.errores import IntegracionRechazada
        
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "http"}, clear=False):
            with patch('notificaciones.services.obtener_cliente') as mock_obtener:
                mock_cliente = MagicMock()
                from config.errores import IntegracionRechazada
                mock_cliente.enviar_aviso.side_effect = IntegracionRechazada("Idempotency-Key duplicada", http_status=409)
                mock_obtener.return_value = mock_cliente
                
                ok = enviar_codigo_2fa(
                    destinatario_email="test@test.com",
                    codigo="123456",
                    intento_id=1,
                    n_envio=1,
                )
                
                self.assertFalse(ok)
                # Solo 1 llamada, sin reintentos
                mock_obtener.return_value.enviar_aviso.assert_called_once()

    @override_settings(
        SEGUNDO_FACTOR_HABILITADO=True,
        DEBUG=False,
        INTEGRACION_AVISOS_MODO="http",
    )
    def test_codigo_no_aparece_en_logs_cliente_real(self):
        """El código no aparece en los logs del cliente real (mock + assertLogs)."""
        from notificaciones.services import enviar_codigo_2fa
        from unittest.mock import patch, MagicMock
        from config.errores import IntegracionNoDisponible
        import logging
        
        with patch.dict('os.environ', {"INTEGRACION_AVISOS_MODO": "http"}, clear=False):
            with patch('notificaciones.services.obtener_cliente') as mock_obtener:
                mock_cliente = MagicMock()
                from config.errores import IntegracionNoDisponible
                mock_cliente.enviar_aviso.side_effect = IntegracionNoDisponible("Servicio no disponible")
                mock_obtener.return_value = mock_cliente
                
                with self.assertLogs('notificaciones', level='WARNING') as cm:
                    ok = enviar_codigo_2fa(
                        destinatario_email="test@test.com",
                        codigo="123456",
                        intento_id=999,
                        n_envio=1,
                    )
                
                # Verificar que el código NO aparece en los logs
                log_output = " ".join(cm.output)
                self.assertNotIn("123456", log_output)
                self.assertNotIn("test@test.com", log_output)
                # Solo intento_id y clase de excepción en logs de error
                self.assertIn("999", " ".join(cm.output))
                self.assertIn("IntegracionNoDisponible", " ".join(cm.output))