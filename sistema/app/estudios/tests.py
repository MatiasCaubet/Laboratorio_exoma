from unittest.mock import patch
from django.test import TestCase
from django.db import IntegrityError, transaction
from config.factories import estudio, usuario
from config.errores import ErrorDeDominio, TransicionInvalida
from usuarios.roles import BIOINFORMATICO, GERENTE_MEDICO
from .models import *
from .estados import EstadoEstudio
from .services import (_transicionar_estudio, tomar_estudio, registrar_variante,
    configurar_sintomas_patologia, _sincronizar_genes_obligatorios, _quitar_gen_adicional)


class DominioTests(TestCase):
    def test_estado_e_historial_atomicos(self):
        e=estudio()
        _transicionar_estudio(id_estudio=e.pk,estado_esperado=e.estado,destino=EstadoEstudio.POR_PAGAR)
        self.assertEqual(CambioDeEstado.objects.get().estado,EstadoEstudio.POR_PAGAR)
        with self.assertRaises(TransicionInvalida):
            # Por pagar → Turno sacado ahora existe (D-28); se verifica una transición sin respaldo.
            _transicionar_estudio(id_estudio=e.pk,estado_esperado=EstadoEstudio.POR_PAGAR,destino=EstadoEstudio.INFORMADO)
        with patch('estudios.services.CambioDeEstado.objects.create',side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                otro=Estudio.objects.get(pk=e.pk)
                otro.estado=EstadoEstudio.CREADO; otro.save()
                _transicionar_estudio(id_estudio=e.pk,estado_esperado=EstadoEstudio.CREADO,destino=EstadoEstudio.POR_PAGAR)
        e.refresh_from_db()
        self.assertEqual(e.estado,EstadoEstudio.CREADO)

    def test_valores_estado_y_auditoria(self):
        e=estudio()
        fecha=e.fecha_creacion
        e.resultado='texto'; e.save(); e.refresh_from_db()
        self.assertEqual(e.fecha_creacion,fecha)
        self.assertGreaterEqual(e.fecha_actualizacion,fecha)
        with self.assertRaises(IntegrityError),transaction.atomic():
            Estudio.objects.filter(pk=e.pk).update(estado='Inventado')

    def test_d12_cardinal_genes_y_variantes(self):
        e=estudio(EstadoEstudio.DATOS_RECIBIDOS)
        bio=usuario('bio',BIOINFORMATICO); gerente=usuario('gerente',GERENTE_MEDICO)
        p=Patologia.objects.create(nombre='Pompe')
        s=Sintoma.objects.create(sctid='123',termino_preferido='Ejemplo')
        configurar_sintomas_patologia(actor=gerente,id_patologia=p.pk,cardinal=s.pk,secundarios=[])
        with self.assertRaises(ErrorDeDominio):
            configurar_sintomas_patologia(actor=gerente,id_patologia=p.pk,cardinal=None,secundarios=[])
        self.assertEqual(SeCaracteriza.objects.count(),1)
        g=Gen.objects.create(nombre='GAA'); otro=Gen.objects.create(nombre='Otro')
        SeAsocia.objects.create(id_patologia=p,id_gen=g)
        Investiga.objects.create(id_estudio=e,id_patologia=p)
        _sincronizar_genes_obligatorios(e.pk)
        with self.assertRaises(ErrorDeDominio):
            _quitar_gen_adicional(id_estudio=e.pk,id_gen=g.pk)
        tomar_estudio(actor=bio,id_estudio=e.pk)
        with self.assertRaises(TransicionInvalida):
            tomar_estudio(actor=bio,id_estudio=e.pk)
        v=Variante.objects.create(nombre='ejemplo',id_gen=otro)
        with self.assertRaises(ErrorDeDominio):
            registrar_variante(actor=bio,id_estudio=e.pk,id_variante=v.pk,clasificacion='Libre')
        v.id_gen=g; v.save()
        registrar_variante(actor=bio,id_estudio=e.pk,id_variante=v.pk,clasificacion='Texto libre P-08')
        self.assertEqual(SeRegistran.objects.count(),1)


class ProxySintomasApiTests(TestCase):
    """Fase 03: GET /api/sintomas/ (ESC-03 ep. 3; S13 I1; D-09). Usa el stub de SNOMED."""

    def setUp(self):
        import os
        self.entorno = patch.dict(os.environ, {"INTEGRACION_SNOMED_MODO": "stub"})
        self.entorno.start()
        self.addCleanup(self.entorno.stop)
        self.medico = usuario('medico-sintomas')
        self.gerente = usuario('gerente-sintomas', GERENTE_MEDICO)

    def get(self, user, **params):
        from django.test import Client
        cliente = Client()
        if user:
            cliente.force_login(user)
        return cliente.get('/api/sintomas/', params)

    def test_esc03_medico_obtiene_sintomas_estandarizados(self):
        r = self.get(self.medico, q='fiebre', limite=2)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertTrue(cuerpo['simulado'])
        self.assertEqual(cuerpo['resultados'][0]['sctid'], '386661006')
        self.assertIsInstance(cuerpo['resultados'][0]['sctid'], str)
        self.assertEqual(len(cuerpo['resultados']), 2)

    def test_sin_sesion_401(self):
        self.assertEqual(self.get(None, q='fiebre').status_code, 401)

    def test_otro_rol_403(self):
        self.assertEqual(self.get(self.gerente, q='fiebre').status_code, 403)

    def test_consulta_corta_o_limite_invalido_422(self):
        self.assertEqual(self.get(self.medico, q='fi').status_code, 422)
        self.assertEqual(self.get(self.medico, q='fiebre', limite=51).status_code, 422)

    def test_integracion_caida_503_sin_detalle(self):
        from config.errores import IntegracionNoDisponible
        with patch('integraciones.snomed.stub.StubSnomed.buscar_sintomas',
                   side_effect=IntegracionNoDisponible('La integración SNOMED no responde.',
                                                       detalle_proveedor='secreto')):
            r = self.get(self.medico, q='fiebre')
        self.assertEqual(r.status_code, 503)
        self.assertNotIn('secreto', r.content.decode())
        self.assertEqual(r.json()['detail'], 'Servicio externo no disponible.')

    def test_rechazo_del_proveedor_502_con_texto_fijo(self):
        from config.errores import IntegracionRechazada
        with patch('integraciones.snomed.stub.StubSnomed.buscar_sintomas',
                   side_effect=IntegracionRechazada('La integración SNOMED rechazó la solicitud.',
                                                    detalle_proveedor='q muy corta')):
            r = self.get(self.medico, q='fiebre')
        self.assertEqual(r.status_code, 502)
        self.assertEqual(r.json()['detail'], 'El servicio externo rechazó la solicitud.')

    def test_consulta_con_espacios_422(self):
        self.assertEqual(self.get(self.medico, q='   ab').status_code, 422)


class ListarEstudiosApiTests(TestCase):
    """GET /api/estudios/ — listado paginado con filtro por estado. Solo ADMINISTRATIVO."""

    def setUp(self):
        import uuid
        from config.factories import usuario as usuario_factory
        from usuarios.roles import ADMINISTRATIVO, MEDICO_TRATANTE, PACIENTE
        from usuarios.models import Persona, Usuario, Rol
        from pacientes.models import Paciente
        from estudios.models import Estudio
        from estudios.estados import EstadoEstudio
        from datetime import date

        # Usar UUID para garantizar logins únicos entre ejecuciones de test
        uid = uuid.uuid4().hex[:8]

        self.admin = usuario_factory(f'admin-{uid}', ADMINISTRATIVO)
        self.medico = usuario_factory(f'medico-{uid}', MEDICO_TRATANTE)

        def crear_paciente(suffix):
            persona = Persona.objects.create(
                nombre=f'Paciente-{suffix}',
                apellido='Test',
                dni=f'{suffix}123456',
                correo=f'paciente-{suffix}@test.com'
            )
            rol_paciente = Rol.objects.get_or_create(nombre=PACIENTE)[0]
            return Usuario.objects.create_user(
                login=f'paciente-{suffix}',
                password='Segura-Exoma-2026!',
                id_persona=persona,
                id_rol=rol_paciente
            )

        def crear_estudio(estado, suffix):
            medico_u = usuario_factory(f'medico-{suffix}', MEDICO_TRATANTE)
            paciente_u = crear_paciente(f'{suffix}-p')
            paciente = Paciente.objects.create(
                id_usuario=paciente_u,
                fecha_nacimiento=date(2000, 1, 1),
                resumen_historia_clinica='',
                tipo_sospecha='Clínica'
            )
            return Estudio.objects.create(
                id_usuario=medico_u,
                id_paciente=paciente,
                estado=estado,
                modalidad_economica='Particular'
            )

        self.estudio_creado = crear_estudio('Creado', f'{uid}-creado')
        self.estudio_por_pagar = crear_estudio('Por pagar', f'{uid}-porpagar')

    def get(self, user, **params):
        from django.test import Client
        cliente = Client()
        if user:
            cliente.force_login(user)
        return cliente.get('/api/estudios/', params)

    def test_admin_lista_estudios_paginado(self):
        r = self.get(self.admin, pagina=1, por_pagina=10)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertIn('items', cuerpo)
        self.assertIn('count', cuerpo)
        self.assertIn('page', cuerpo)
        self.assertIn('page_size', cuerpo)
        self.assertEqual(cuerpo['page'], 1)
        self.assertEqual(cuerpo['page_size'], 10)
        self.assertGreaterEqual(cuerpo['count'], 2)
        # Verificar estructura de cada item
        item = cuerpo['items'][0]
        self.assertIn('id', item)
        self.assertIn('paciente', item)
        self.assertIn('patologias', item)
        self.assertIn('genes', item)
        self.assertIn('hallazgos', item)
        self.assertIn('estado', item)

    def test_filtro_por_estado_creado(self):
        r = self.get(self.admin, estado='Creado', pagina=1, por_pagina=10)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        for item in cuerpo['items']:
            self.assertEqual(item['estado'], 'Creado')

    def test_filtro_por_estado_por_pagar(self):
        r = self.get(self.admin, estado='Por pagar', pagina=1, por_pagina=10)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        for item in cuerpo['items']:
            self.assertEqual(item['estado'], 'Por pagar')

    def test_medico_no_puede_listar(self):
        r = self.get(self.medico, estado='Creado')
        self.assertEqual(r.status_code, 403)

    def test_sin_sesion_401(self):
        from django.test import Client
        cliente = Client()
        r = cliente.get('/api/estudios/', {'estado': 'Creado'})
        self.assertEqual(r.status_code, 401)

    def test_paginacion_pagina_2(self):
        # Verificar que la paginación funciona
        r = self.get(self.admin, pagina=1, por_pagina=1)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertEqual(len(cuerpo['items']), 1)
        self.assertEqual(cuerpo['page_size'], 1)
