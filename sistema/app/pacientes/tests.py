import json
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.test import Client, TestCase
from django.utils import timezone

from config.errores import ConflictoDeDominio, DatosInvalidos, PermisoDenegado
from config.factories import estudio, usuario
from usuarios.models import Persona, Rol, Usuario
from usuarios.roles import (
    ADMINISTRATIVO, BIOINFORMATICO, GERENTE_MEDICO, MEDICO_TRATANTE, PACIENTE, TRANSPORTISTA,
)

from .models import Paciente
from . import services


class AlcancePacientesTests(TestCase):
    """GET /api/pacientes: Administrativo (todos); Médico (sus altas o con Estudios propios, D-32)."""

    def setUp(self):
        self.medico = usuario('medico-a', MEDICO_TRATANTE)
        self.otro_medico = usuario('medico-b', MEDICO_TRATANTE)
        self.propio = estudio(medico=self.medico, paciente_usuario=usuario('pac-propio', PACIENTE)).id_paciente
        self.ajeno = estudio(medico=self.otro_medico, paciente_usuario=usuario('pac-ajeno', PACIENTE)).id_paciente
        # Un segundo Estudio del mismo Paciente no lo duplica en el listado.
        estudio_extra = estudio(medico=self.medico, paciente_usuario=usuario('pac-extra', PACIENTE))
        estudio_extra.id_paciente = self.propio
        estudio_extra.save()
        self.propio_sin_estudio = self._paciente_sin_estudio(
            'pac-propio-sin-estudio', self.medico, 'Mara', 'Misma', '40111111',
        )
        self.ajeno_sin_estudio = self._paciente_sin_estudio(
            'pac-ajeno-sin-estudio', self.otro_medico, 'Mara', 'Misma', '40222222',
        )

    def _paciente_sin_estudio(self, login, medico, nombre, apellido, dni):
        usuario_paciente = usuario(login, PACIENTE)
        persona = usuario_paciente.id_persona
        persona.nombre = nombre
        persona.apellido = apellido
        persona.dni = dni
        persona.save(update_fields=['nombre', 'apellido', 'dni'])
        return Paciente.objects.create(
            id_usuario=usuario_paciente,
            id_medico_alta=medico,
            fecha_nacimiento=date(2000, 1, 1),
            resumen_historia_clinica='',
            tipo_sospecha='Familiar',
        )

    def _cliente(self, user):
        c = Client()
        c.force_login(user)
        return c

    def _ids(self, respuesta):
        return sorted(p['id_paciente'] for p in respuesta.json())

    def test_d32_medico_ve_estudios_y_altas_propias_sin_duplicados(self):
        r = self._cliente(self.medico).get('/api/pacientes/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._ids(r), sorted([self.propio.pk, self.propio_sin_estudio.pk]))

    def test_d32_busca_por_nombre_y_apellido_sin_exponer_pacientes_ajenos(self):
        for consulta in ('Mara', 'Misma', 'Mara Misma', '  Mara   Misma  ', '40111111'):
            with self.subTest(consulta=consulta):
                r = self._cliente(self.medico).get('/api/pacientes/', {'buscar': consulta})
                self.assertEqual(r.status_code, 200)
                self.assertEqual(self._ids(r), [self.propio_sin_estudio.pk])
                self.assertNotIn(self.ajeno_sin_estudio.pk, self._ids(r))

    def test_d32_detalle_propio_sin_estudio_es_visible_y_ajeno_no(self):
        cliente = self._cliente(self.medico)
        self.assertEqual(cliente.get(f'/api/pacientes/{self.propio_sin_estudio.pk}').status_code, 200)
        self.assertEqual(cliente.get(f'/api/pacientes/{self.ajeno_sin_estudio.pk}').status_code, 404)

    def test_medico_no_ve_el_detalle_de_un_paciente_ajeno(self):
        c = self._cliente(self.medico)
        self.assertEqual(c.get(f'/api/pacientes/{self.propio.pk}').status_code, 200)
        self.assertEqual(c.get(f'/api/pacientes/{self.ajeno.pk}').status_code, 404)

    def test_administrativo_ve_todos(self):
        r = self._cliente(usuario('admin', ADMINISTRATIVO)).get('/api/pacientes/')
        self.assertEqual(r.status_code, 200)
        self.assertIn(self.ajeno.pk, self._ids(r))
        self.assertIn(self.propio.pk, self._ids(r))

    def test_otros_roles_403(self):
        for i, rol in enumerate((PACIENTE, GERENTE_MEDICO, TRANSPORTISTA, BIOINFORMATICO)):
            c = self._cliente(usuario(f'rol-{i}', rol))
            self.assertEqual(c.get('/api/pacientes/').status_code, 403, rol)
            self.assertEqual(c.get(f'/api/pacientes/{self.propio.pk}').status_code, 403, rol)

    def test_sin_sesion_401(self):
        self.assertEqual(Client().get('/api/pacientes/').status_code, 401)

    def test_medico_no_asigna_cupon_a_un_paciente_ajeno(self):
        from unittest.mock import patch
        from config.errores import RecursoNoEncontrado
        from gestion_economica.models import Cupon
        from gestion_economica.services import asignar_cupon_a_paciente
        Cupon.objects.create(codigo='AJ1', porcentaje_descuento=10, estado='medico',
                             id_usuario=usuario('gerente', GERENTE_MEDICO), id_medico=self.medico)
        payload = type('o', (object,), {'medico_id': str(self.medico.pk), 'paciente_id': str(self.ajeno.pk)})()
        with patch('integraciones.obtener_cliente') as cliente:
            with self.assertRaises(RecursoNoEncontrado):
                asignar_cupon_a_paciente(self.medico, 'AJ1', payload)
        cliente.return_value.asignar_a_paciente.assert_not_called()


class AltaPacienteTests(TestCase):
    """POST /api/pacientes/: alta de Paciente por el Médico tratante (fase 06, feature 1).

    V01 p.1–2, S02 I1, ESC-03, ESC-36. Decisiones del usuario del 2026-11-28: login = DNI; si el DNI ya es de un
    Paciente se lo selecciona sin duplicarlo (06-pacientes §1); 409 si choca con quien no es ese Paciente.
    """

    def setUp(self):
        self.medico = usuario('medico-alta', MEDICO_TRATANTE)
        # El alta exige que el rol Paciente exista (en producción lo siembra cargar_datos_iniciales).
        Rol.objects.get_or_create(nombre=PACIENTE)
        self.cliente = Client()
        self.cliente.force_login(self.medico)

    def _datos(self, **cambios):
        datos = {
            'dni': '30111222', 'nombre': 'Ana', 'apellido': 'Gómez', 'fecha_nacimiento': '1990-05-17',
            'telefono': '221-5551234', 'email': 'Ana.Gomez@Ejemplo.com',
            'resumen_historia_clinica': 'Dolor neuropático desde la infancia.', 'tipo_sospecha': 'Familiar',
        }
        datos.update(cambios)
        return datos

    def _datos_servicio(self, **cambios):
        """Como _datos, pero con la fecha ya como date (en el endpoint la convierte el schema de Ninja)."""
        datos = self._datos(**cambios)
        datos['fecha_nacimiento'] = date.fromisoformat(datos['fecha_nacimiento'])
        return SimpleNamespace(**datos)

    def _post(self, datos=None, cliente=None):
        return (cliente or self.cliente).post(
            '/api/pacientes/', data=json.dumps(self._datos() if datos is None else datos),
            content_type='application/json')

    def _sin_registros(self):
        self.assertFalse(Persona.objects.filter(dni='30111222').exists())
        self.assertFalse(Usuario.objects.filter(login='30111222').exists())
        self.assertEqual(Paciente.objects.count(), 0)

    # ---- caso feliz
    def test_esc03_alta_crea_persona_usuario_y_paciente(self):
        r = self._post()
        self.assertEqual(r.status_code, 201, r.content)
        cuerpo = r.json()
        self.assertEqual((cuerpo['dni'], cuerpo['nombre'], cuerpo['apellido']), ('30111222', 'Ana', 'Gómez'))
        self.assertFalse(cuerpo['existente'])
        paciente = Paciente.objects.get(pk=cuerpo['id_paciente'])
        usuario_p = paciente.id_usuario
        self.assertEqual(usuario_p.login, '30111222')                 # CT: login = DNI
        self.assertEqual(usuario_p.id_rol.nombre, PACIENTE)
        self.assertTrue(usuario_p.debe_cambiar_contrasena)            # ESC-05
        self.assertTrue(usuario_p.has_usable_password())
        self.assertEqual(usuario_p.id_persona.correo, 'ana.gomez@ejemplo.com')   # normalizado
        self.assertEqual(paciente.fecha_nacimiento, date(1990, 5, 17))
        self.assertEqual(paciente.tipo_sospecha, 'Familiar')

    def test_esc03_la_respuesta_no_expone_la_contrasena_inicial(self):
        r = self._post()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(set(r.json()), {'id_paciente', 'dni', 'nombre', 'apellido', 'existente', 'familiograma'})
        self.assertIsNone(r.json()['familiograma'])   # sin Información familiar (features 7 y 8)
        paciente = Paciente.objects.get(pk=r.json()['id_paciente'])
        self.assertNotIn(paciente.id_usuario.password, r.content.decode())

    def test_esc03_tipo_sospecha_familiar_es_valido(self):
        self.assertEqual(self._post(self._datos(tipo_sospecha='Familiar')).status_code, 201)

    def test_esc03_contrasenas_iniciales_distintas(self):
        p1 = services.dar_alta_paciente(actor=self.medico, datos=self._datos_servicio()).contrasena_inicial
        p2 = services.dar_alta_paciente(actor=self.medico, datos=self._datos_servicio(
            dni='30111223', email='otra@ejemplo.com')).contrasena_inicial
        self.assertNotEqual(p1, p2)
        self.assertGreaterEqual(len(p1), 12)

    # ---- 401 / 403
    def test_sin_sesion_401(self):
        self.assertEqual(self._post(cliente=Client()).status_code, 401)

    def test_otros_roles_403(self):
        for i, rol in enumerate((ADMINISTRATIVO, PACIENTE, GERENTE_MEDICO, TRANSPORTISTA, BIOINFORMATICO)):
            c = Client()
            c.force_login(usuario(f'rol-alta-{i}', rol))
            self.assertEqual(self._post(cliente=c).status_code, 403, rol)
        self._sin_registros()

    # ---- 422 (ESC-36)
    def test_esc36_falta_cada_dato_obligatorio(self):
        etiquetas = {
            'dni': 'DNI', 'nombre': 'nombre', 'apellido': 'apellido', 'fecha_nacimiento': 'fecha de nacimiento',
            'telefono': 'teléfono', 'email': 'email', 'resumen_historia_clinica': 'resumen',
            'tipo_sospecha': 'tipo de sospecha',
        }
        for campo, etiqueta in etiquetas.items():
            for vacio in (None, '   '):
                if campo == 'fecha_nacimiento' and vacio == '   ':
                    continue
                datos = self._datos()
                datos[campo] = vacio
                r = self._post(datos)
                self.assertEqual(r.status_code, 422, campo)
                detail = r.json()['detail']
                self.assertIsInstance(detail, str, campo)       # texto, no arreglo: api.ts lo muestra tal cual
                self.assertIn(etiqueta, detail, campo)
        self._sin_registros()

    def test_esc36_campo_ausente_en_el_json_tambien_es_422_con_texto(self):
        datos = self._datos()
        del datos['telefono']
        r = self._post(datos)
        self.assertEqual(r.status_code, 422)
        self.assertIn('teléfono', r.json()['detail'])

    def test_esc36_email_invalido(self):
        r = self._post(self._datos(email='no-es-un-correo'))
        self.assertEqual(r.status_code, 422)
        self.assertIn('email', r.json()['detail'].lower())
        self._sin_registros()

    def test_esc36_tipo_sospecha_fuera_de_clinica_o_familiar(self):
        r = self._post(self._datos(tipo_sospecha='Otra'))
        self.assertEqual(r.status_code, 422)
        self._sin_registros()

    def test_esc36_fecha_de_nacimiento_futura(self):
        futura = (timezone.localdate() + timedelta(days=1)).isoformat()
        self.assertEqual(self._post(self._datos(fecha_nacimiento=futura)).status_code, 422)
        self._sin_registros()

    def test_esc36_dni_con_puntos_o_letras(self):
        for dni in ('30.111.222', '30111A22'):
            self.assertEqual(self._post(self._datos(dni=dni)).status_code, 422, dni)

    def test_esc36_dni_o_nombre_demasiado_largos(self):
        self.assertEqual(self._post(self._datos(dni='1' * 21)).status_code, 422)
        self.assertEqual(self._post(self._datos(nombre='a' * 151)).status_code, 422)

    def test_esc36_todos_los_errores_vienen_por_campo(self):
        # Sin varios obligatorios a la vez: el 422 los nombra todos en `errores` (la SPA los muestra junto a
        # cada campo) y conserva el `detail` en texto.
        r = self._post(self._datos(dni='', nombre='', email='no-es-un-correo', tipo_sospecha='Otra'))
        self.assertEqual(r.status_code, 422, r.content)
        cuerpo = r.json()
        self.assertIsInstance(cuerpo['detail'], str)
        self.assertEqual(set(cuerpo['errores']),
                         {'dni', 'nombre', 'email', 'tipo_sospecha'})
        self.assertIn('DNI', cuerpo['errores']['dni'])
        self.assertIn('nombre', cuerpo['errores']['nombre'])
        self.assertIn('email', cuerpo['errores']['email'].lower())
        self.assertIn('tipo de sospecha', cuerpo['errores']['tipo_sospecha'])
        self._sin_registros()

    def test_esc36_campo_invalido_viene_por_campo(self):
        for cambios, campo in (
            ({'dni': '30.111.222'}, 'dni'),
            ({'fecha_nacimiento': (timezone.localdate() + timedelta(days=1)).isoformat()}, 'fecha_nacimiento'),
            ({'sintomas': [{'sctid': '', 'termino_preferido': 'fiebre'}]}, 'sintomas'),
            ({'patologias': [1]}, 'patologias'),
        ):
            with self.subTest(campo=campo):
                r = self._post(self._datos(**cambios))
                self.assertEqual(r.status_code, 422, (campo, r.content))
                self.assertIn(campo, r.json()['errores'], r.content)
        self._sin_registros()

    # ---- Paciente existente: se selecciona sin duplicarlo (06-pacientes §1)
    def test_paciente_existente_se_selecciona_sin_duplicarlo(self):
        creado = self._post()
        self.assertEqual(creado.status_code, 201)
        r = self._post(self._datos(nombre='Otra', apellido='Persona', email='otra@ejemplo.com'))
        self.assertEqual(r.status_code, 200, r.content)
        cuerpo = r.json()
        self.assertTrue(cuerpo['existente'])
        self.assertEqual(cuerpo['id_paciente'], creado.json()['id_paciente'])
        self.assertEqual(Paciente.objects.count(), 1)
        self.assertEqual(Persona.objects.filter(dni='30111222').count(), 1)

    def test_paciente_existente_no_se_modifica_ni_se_resetea_su_cuenta(self):
        creado = self._post().json()
        paciente = Paciente.objects.get(pk=creado['id_paciente'])
        clave = paciente.id_usuario.password
        self._post(self._datos(nombre='Otra', resumen_historia_clinica='Otro resumen', tipo_sospecha='Familiar',
                               email='otra@ejemplo.com'))
        paciente.refresh_from_db()
        paciente.id_usuario.refresh_from_db()
        paciente.id_usuario.id_persona.refresh_from_db()
        self.assertEqual(paciente.id_usuario.id_persona.nombre, 'Ana')
        self.assertEqual(paciente.id_usuario.id_persona.correo, 'ana.gomez@ejemplo.com')
        self.assertEqual(paciente.resumen_historia_clinica, 'Dolor neuropático desde la infancia.')
        self.assertEqual(paciente.tipo_sospecha, 'Familiar')
        self.assertEqual(paciente.id_usuario.password, clave)          # no se genera otra contraseña

    def test_paciente_existente_solo_devuelve_identificacion(self):
        self._post()
        r = self._post()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(set(r.json()), {'id_paciente', 'dni', 'nombre', 'apellido', 'existente', 'familiograma'})
        self.assertIsNone(r.json()['familiograma'])   # sin Información familiar (features 7 y 8)
        self.assertNotIn('Dolor', r.content.decode())

    def test_paciente_existente_de_otro_medico_tambien_se_selecciona(self):
        # P-43 y la privacidad (zona 25) siguen abiertas: queda registrado como comportamiento vigente.
        creado = self._post().json()
        otro = usuario('medico-otro', MEDICO_TRATANTE)
        c = Client()
        c.force_login(otro)
        r = self._post(cliente=c)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['id_paciente'], creado['id_paciente'])

    def test_paciente_existente_igual_exige_los_datos_obligatorios(self):
        self._post()
        self.assertEqual(self._post(self._datos(telefono='')).status_code, 422)

    # ---- 409: choca con quien no es ese Paciente
    def test_dni_de_una_persona_que_no_es_paciente_409(self):
        otra = usuario('medico-con-dni', MEDICO_TRATANTE)
        otra.id_persona.dni = '30111222'
        otra.id_persona.save()
        r = self._post()
        self.assertEqual(r.status_code, 409)
        self.assertEqual(Paciente.objects.count(), 0)

    def test_correo_de_otra_persona_409(self):
        self.assertEqual(self._post().status_code, 201)
        r = self._post(self._datos(dni='30999888', email='ANA.GOMEZ@ejemplo.com'))
        self.assertEqual(r.status_code, 409)
        self.assertFalse(Persona.objects.filter(dni='30999888').exists())

    def test_login_existente_409(self):
        usuario('30111222', MEDICO_TRATANTE)    # un login igual al DNI ya ocupado
        r = self._post()
        self.assertEqual(r.status_code, 409)
        self.assertEqual(Paciente.objects.count(), 0)

    def test_409_mismo_mensaje_para_cualquier_choque_y_sin_datos_del_existente(self):
        self.assertEqual(self._post().status_code, 201)
        usuario('30999888', MEDICO_TRATANTE)
        por_correo = self._post(self._datos(dni='30999111'))
        por_login = self._post(self._datos(dni='30999888', email='z@ejemplo.com'))
        self.assertEqual((por_correo.status_code, por_login.status_code), (409, 409))
        self.assertEqual(por_correo.json()['detail'], por_login.json()['detail'])
        for dato in ('Ana', 'Gómez', 'ana.gomez', '30111222', 'Dolor'):
            self.assertNotIn(dato, por_correo.content.decode())

    # ---- atomicidad
    def test_alta_atomica_si_falla_el_paciente_no_quedan_persona_ni_usuario(self):
        with patch.object(Paciente.objects, 'create', side_effect=RuntimeError('falla simulada')):
            with self.assertRaises(RuntimeError):
                services.dar_alta_paciente(actor=self.medico, datos=self._datos_servicio())
        self._sin_registros()

    # ---- servicio
    def test_servicio_rol_se_valida_antes_que_los_datos(self):
        with self.assertRaises(PermisoDenegado):
            services.dar_alta_paciente(actor=usuario('adm-s', ADMINISTRATIVO), datos=SimpleNamespace())

    def test_servicio_existente_devuelve_creado_falso_y_sin_contrasena(self):
        primero = services.dar_alta_paciente(actor=self.medico, datos=self._datos_servicio())
        segundo = services.dar_alta_paciente(actor=self.medico, datos=self._datos_servicio())
        self.assertTrue(primero.creado)
        self.assertTrue(primero.contrasena_inicial)
        self.assertFalse(segundo.creado)
        self.assertIsNone(segundo.contrasena_inicial)
        self.assertEqual(segundo.paciente.pk, primero.paciente.pk)

    def test_servicio_excepciones_esperadas(self):
        usuario('30111222', MEDICO_TRATANTE)
        with self.assertRaises(ConflictoDeDominio):
            services.dar_alta_paciente(actor=self.medico, datos=self._datos_servicio())
        with self.assertRaises(DatosInvalidos):
            services.dar_alta_paciente(actor=self.medico, datos=self._datos_servicio(dni=''))
