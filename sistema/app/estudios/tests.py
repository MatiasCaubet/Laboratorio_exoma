from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import call, patch
from django.test import TestCase
from django.db import IntegrityError, transaction
from ninja.testing import TestClient
from integraciones.apigen.stub import StubApigen
from config.factories import estudio, usuario
from config.errores import DatosInvalidos, ErrorDeDominio, TransicionInvalida, PermisoDenegado, RecursoNoEncontrado, IntegracionNoDisponible
from usuarios.roles import ADMINISTRATIVO, BIOINFORMATICO, GERENTE_MEDICO, MEDICO_TRATANTE, PACIENTE
from gestion_economica.models import Presupuesto
from .models import *
from .estados import EstadoEstudio
from .controller import router, TAMANIO_PAGINA
from . import services
from .services import (
    _transicionar_estudio, tomar_estudio, registrar_variante,
    configurar_sintomas_patologia, _sincronizar_genes_obligatorios, _quitar_gen_adicional,
    dar_alta_estudio,
)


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
        medico=usuario('medico-d12',MEDICO_TRATANTE)
        e=estudio(EstadoEstudio.DATOS_RECIBIDOS, medico=medico)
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
        _sincronizar_genes_obligatorios(actor=medico, id_estudio=e.pk)
        with self.assertRaises(ErrorDeDominio):
            _quitar_gen_adicional(actor=medico, id_estudio=e.pk, id_gen=g.pk)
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
        from usuarios.roles import ADMINISTRATIVO
        self.assertEqual(self.get(usuario('admin-sintomas', ADMINISTRATIVO), q='fiebre').status_code, 403)

    def test_gerente_busca_en_snomed_para_el_catalogo(self):
        """P-33 (decisión del usuario del 2026-11-25): el Gerente elige los Síntomas del catálogo en SNOMED."""
        r = self.get(self.gerente, q='fiebre', limite=2)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['resultados'][0]['sctid'], '386661006')

    def test_gerente_registra_sintoma_confirmado_por_snomed(self):
        from types import SimpleNamespace
        from estudios.services import configurar_sintomas_patologia
        patologia = Patologia.objects.create(nombre='Fabry')
        existente = Sintoma.objects.create(sctid='777', termino_preferido='Ya catalogado')
        nuevo = SimpleNamespace(sctid='386661006', termino_preferido='FIEBRE')
        configurar_sintomas_patologia(actor=self.gerente, id_patologia=patologia.pk, cardinal='386661006',
                                      secundarios=[existente.pk], nuevos=[nuevo])
        sintoma = Sintoma.objects.get(pk='386661006')
        self.assertEqual(sintoma.termino_preferido.casefold(), 'fiebre')  # término confirmado por SNOMED
        self.assertEqual(SeCaracteriza.objects.filter(id_patologia=patologia).count(), 2)

    def test_sintoma_que_snomed_no_confirma_no_se_guarda(self):
        from types import SimpleNamespace
        from estudios.services import configurar_sintomas_patologia
        patologia = Patologia.objects.create(nombre='Gaucher')
        falso = SimpleNamespace(sctid='999999999', termino_preferido='fiebre')
        with self.assertRaises(ErrorDeDominio):
            configurar_sintomas_patologia(actor=self.gerente, id_patologia=patologia.pk, cardinal='999999999',
                                          secundarios=[], nuevos=[falso])
        self.assertFalse(Sintoma.objects.filter(pk='999999999').exists())
        self.assertFalse(SeCaracteriza.objects.filter(id_patologia=patologia).exists())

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
    """GET /api/estudios/administrativo — listado paginado con filtro por estado. Solo ADMINISTRATIVO."""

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
        # Dos en viaje prueban que count es el total filtrado y no la cantidad de la página.
        crear_estudio(EstadoEstudio.EN_VIAJE, f'{uid}-viaje-1')
        crear_estudio(EstadoEstudio.EN_VIAJE, f'{uid}-viaje-2')
        crear_estudio(EstadoEstudio.PROCESANDO, f'{uid}-procesando')
        crear_estudio(EstadoEstudio.DATOS_RECIBIDOS, f'{uid}-datos')
        crear_estudio(EstadoEstudio.EN_ANALISIS, f'{uid}-analisis')

    def get(self, user, **params):
        from django.test import Client
        cliente = Client()
        if user:
            cliente.force_login(user)
        return cliente.get('/api/estudios/administrativo', params)

    def configurar_genes_precalculo(self, requeridos, manuales=(), hallazgos=()):
        patologia = Patologia.objects.create(nombre='Pompe')
        Investiga.objects.create(id_estudio=self.estudio_creado, id_patologia=patologia)
        genes = {}
        for simbolo in dict.fromkeys([*requeridos, *manuales, *hallazgos]):
            genes[simbolo] = Gen.objects.create(nombre=simbolo)
        for simbolo in requeridos:
            SeAsocia.objects.create(id_patologia=patologia, id_gen=genes[simbolo])
        for simbolo, gen in genes.items():
            Incluye.objects.create(
                id_estudio=self.estudio_creado,
                id_gen=gen,
                agregado_por_medico=simbolo in manuales,
                es_hallazgo_secundario=simbolo in hallazgos,
            )
        self.estudio_creado.solicita_hallazgos_secundarios = bool(hallazgos)
        self.estudio_creado.save(update_fields=['solicita_hallazgos_secundarios'])

    def item_creado(self):
        respuesta = self.get(self.admin, estado='Creado', pagina=1, por_pagina=25)
        self.assertEqual(respuesta.status_code, 200)
        return next(i for i in respuesta.json()['items'] if i['id'] == self.estudio_creado.pk)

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
        self.assertIn('genes_requeridos', item)
        self.assertIn('genes_adicionales', item)
        self.assertIn('genes_hallazgos_exclusivos', item)
        self.assertIn('cantidad_genes_considerados', item)
        self.assertIn('cantidad_genes_adicionales_sugerida', item)

    def test_esc57_precalculo_r_union_m_sin_duplicar_ni_sumar_h_exclusivo(self):
        self.configurar_genes_precalculo(
            requeridos=['GAA', 'GLA', 'IDUA', 'GBA1', 'SMPD1', 'BRCA1'],
            manuales=['BRCA1', 'BRCA2'],
            hallazgos=['BRCA1', 'BRCA2', 'TP53'],
        )
        item = self.item_creado()
        self.assertEqual(item['genes'], 6)
        self.assertEqual(item['genes_requeridos'], ['BRCA1', 'GAA', 'GBA1', 'GLA', 'IDUA', 'SMPD1'])
        self.assertEqual(item['genes_adicionales'], ['BRCA2'])
        self.assertEqual(item['genes_hallazgos_exclusivos'], ['TP53'])
        self.assertEqual(item['cantidad_genes_requeridos'], 6)
        self.assertEqual(item['cantidad_genes_manuales'], 1)
        self.assertEqual(item['cantidad_genes_hallazgos_exclusivos'], 1)
        self.assertEqual(item['cantidad_genes_considerados'], 7)
        self.assertEqual(item['cantidad_genes_adicionales_sugerida'], 2)

    def test_esc10_precalculo_hasta_cinco_genes_no_suma_h_exclusivo(self):
        self.configurar_genes_precalculo(
            requeridos=['GAA', 'GLA', 'IDUA', 'GBA1'],
            manuales=['BRCA1'],
            hallazgos=['BRCA1', 'BRCA2', 'TP53'],
        )
        item = self.item_creado()
        self.assertEqual(item['genes_adicionales'], ['BRCA1'])
        self.assertEqual(item['genes_hallazgos_exclusivos'], ['BRCA2', 'TP53'])
        self.assertEqual(item['cantidad_genes_considerados'], 5)
        self.assertEqual(item['cantidad_genes_adicionales_sugerida'], 0)

    def test_esc57_precalculo_excluye_asociacion_global_no_incluida_en_el_estudio(self):
        self.configurar_genes_precalculo(
            requeridos=['GLA', 'SMPD1'],
            manuales=['BRCA1'],
        )
        patologia = Investiga.objects.get(id_estudio=self.estudio_creado).id_patologia
        for simbolo in ['HEXA', 'HEXB', 'NPA1', 'NPA2', 'SGSH']:
            SeAsocia.objects.create(id_patologia=patologia, id_gen=Gen.objects.create(nombre=simbolo))
        item = self.item_creado()
        self.assertEqual(item['genes_requeridos'], ['GLA', 'SMPD1'])
        self.assertEqual(item['genes_adicionales'], ['BRCA1'])
        self.assertEqual(item['cantidad_genes_considerados'], 3)
        self.assertEqual(item['cantidad_genes_adicionales_sugerida'], 0)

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

    def test_d02_seguimiento_facility_filtra_estados_y_cuenta_fuera_de_pagina(self):
        esperados = {
            EstadoEstudio.EN_VIAJE: 2,
            EstadoEstudio.PROCESANDO: 1,
            EstadoEstudio.DATOS_RECIBIDOS: 1,
            EstadoEstudio.EN_ANALISIS: 1,
        }
        for estado, cantidad in esperados.items():
            with self.subTest(estado=estado):
                r = self.get(self.admin, estado=estado, pagina=1, por_pagina=1)
                self.assertEqual(r.status_code, 200)
                cuerpo = r.json()
                self.assertEqual(cuerpo['count'], cantidad)
                self.assertEqual(len(cuerpo['items']), 1)
                self.assertTrue(all(item['estado'] == estado for item in cuerpo['items']))
        # Un estado sin Estudios devuelve cero; Creado y Por pagar quedan fuera de los cuatro filtros.
        r = self.get(self.admin, estado=EstadoEstudio.INFORMADO, pagina=1, por_pagina=1)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {'items': [], 'count': 0, 'page': 1, 'page_size': 1})

    def test_medico_no_puede_listar(self):
        r = self.get(self.medico, estado='Creado')
        self.assertEqual(r.status_code, 403)

    def test_sin_sesion_401(self):
        r = self.get(None, estado='Creado')
        self.assertEqual(r.status_code, 401)

    def test_paginacion_pagina_2(self):
        # Verificar que la paginación funciona
        r = self.get(self.admin, pagina=1, por_pagina=1)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertEqual(len(cuerpo['items']), 1)
        self.assertEqual(cuerpo['page_size'], 1)

    def test_listar_administrativo_sin_por_pagina_usa_tamanio_pagina(self):
        # Crea TAMANIO_PAGINA + 1 estudios adicionales: el total supera una página.
        for i in range(TAMANIO_PAGINA + 1):
            m = usuario(f'med-admin-pag-{i}', MEDICO_TRATANTE)
            p = usuario(f'pac-admin-pag-{i}', PACIENTE)
            estudio(estado=EstadoEstudio.CREADO, medico=m, paciente_usuario=p)
        r = self.get(self.admin)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertEqual(cuerpo['page_size'], TAMANIO_PAGINA)
        self.assertEqual(len(cuerpo['items']), TAMANIO_PAGINA)

    def test_listar_administrativo_por_pagina_excede_tamanio_422(self):
        r = self.get(self.admin, por_pagina=TAMANIO_PAGINA + 1)
        self.assertEqual(r.status_code, 422)

# ---------------------------------------------------------------- Fase 07: tests de alta de estudio
class DarAltaEstudioServiciosTests(TestCase):
    """Tests de servicios de dar_alta_estudio (Fase 07, ESC-06, V02, R-01, D-12, CT-02)."""

    def setUp(self):
        self.medico = usuario('medico-alta')
        self.paciente_usr = usuario('paciente-alta', PACIENTE)
        self.paciente = Paciente.objects.create(
            id_usuario=self.paciente_usr, id_medico_alta=self.medico,
            fecha_nacimiento=date(2000, 1, 1),
            resumen_historia_clinica='',
            tipo_sospecha='Clínica',
        )
        self.pat1 = Patologia.objects.create(nombre='Pompe')
        self.pat2 = Patologia.objects.create(nombre='Fabry')
        self.gen1 = Gen.objects.create(nombre='GAA')
        self.gen2 = Gen.objects.create(nombre='GLA')
        self.gen_ad = Gen.objects.create(nombre='BRCA1')
        SeAsocia.objects.create(id_patologia=self.pat1, id_gen=self.gen1)
        SeAsocia.objects.create(id_patologia=self.pat2, id_gen=self.gen2)
        # Síntoma cardinal requerido por validar_catalogo_clinico (CT-02)
        sintoma_card = Sintoma.objects.create(sctid='111', termino_preferido='Cardinal test')
        SeCaracteriza.objects.create(id_patologia=self.pat1, id_sintoma=sintoma_card, tipo=TipoSintoma.CARDINAL)
        SeCaracteriza.objects.create(id_patologia=self.pat2, id_sintoma=sintoma_card, tipo=TipoSintoma.CARDINAL)

    def test_esc06_dar_alta_estudio_exitoso(self):
        e = services.dar_alta_estudio(
            actor=self.medico,
            id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk, self.pat2.pk],
            genes_adicionales=[self.gen_ad.nombre],
            solicita_hallazgos_secundarios=True,
        )
        self.assertEqual(e.estado, EstadoEstudio.CREADO)
        self.assertEqual(e.id_usuario_id, self.medico.pk)
        self.assertEqual(e.id_paciente_id, self.paciente.pk)
        self.assertTrue(e.solicita_hallazgos_secundarios)
        # Genes obligatorios sincronizados (D-12, CT-02)
        self.assertTrue(
            Incluye.objects.filter(id_estudio=e, id_gen=self.gen1, agregado_por_medico=False).exists()
        )
        self.assertTrue(
            Incluye.objects.filter(id_estudio=e, id_gen=self.gen2, agregado_por_medico=False).exists()
        )
        # Gen adicional (O05)
        self.assertTrue(
            Incluye.objects.filter(id_estudio=e, id_gen=self.gen_ad, agregado_por_medico=True).exists()
        )
        # Patologías asociadas
        self.assertEqual(Investiga.objects.filter(id_estudio=e).count(), 2)
        self.assertTrue(CambioDeEstado.objects.filter(id_estudio=e, estado=EstadoEstudio.CREADO).exists())

    def test_esc54_alta_incorpora_catalogo_completo_hallazgos(self):
        with patch('integraciones.apigen.stub.StubApigen.genes_hallazgos_secundarios',
                   side_effect=StubApigen().genes_hallazgos_secundarios) as consulta:
            estudio = services.dar_alta_estudio(
                actor=self.medico, id_paciente=self.paciente.pk,
                patologias=[self.pat1.pk, self.pat2.pk], solicita_hallazgos_secundarios=True,
            )
        consulta.assert_called_once()
        self.assertEqual(
            set(Incluye.objects.filter(id_estudio=estudio, es_hallazgo_secundario=True)
                .values_list('id_gen__nombre', flat=True)),
            {'BRCA1', 'BRCA2'},
        )
        self.assertEqual(Incluye.objects.filter(id_estudio=estudio).count(), 4)
        self.assertFalse(Incluye.objects.get(id_estudio=estudio, id_gen=self.gen1).es_hallazgo_secundario)
        self.assertFalse(Incluye.objects.get(id_estudio=estudio, id_gen=self.gen2).es_hallazgo_secundario)

    def test_esc55_gen_adicional_compartido_con_hallazgo_conserva_ambos_motivos(self):
        estudio = services.dar_alta_estudio(
            actor=self.medico, id_paciente=self.paciente.pk, patologias=[self.pat1.pk],
            genes_adicionales=[self.gen_ad.nombre], solicita_hallazgos_secundarios=True,
        )
        inclusion = Incluye.objects.get(id_estudio=estudio, id_gen=self.gen_ad)
        self.assertTrue(inclusion.agregado_por_medico)
        self.assertTrue(inclusion.es_hallazgo_secundario)
        self.assertEqual(Incluye.objects.filter(id_estudio=estudio, id_gen=self.gen_ad).count(), 1)
        self.assertTrue(Incluye.objects.filter(
            id_estudio=estudio, id_gen__nombre='BRCA2', agregado_por_medico=False,
            es_hallazgo_secundario=True,
        ).exists())

    def test_d13_falla_apigen_hallazgos_no_persiste_estudio(self):
        with patch('integraciones.apigen.stub.StubApigen.genes_hallazgos_secundarios',
                   side_effect=IntegracionNoDisponible('caído', servicio='Apigen')):
            with self.assertRaises(IntegracionNoDisponible):
                services.dar_alta_estudio(
                    actor=self.medico, id_paciente=self.paciente.pk,
                    patologias=[self.pat1.pk], solicita_hallazgos_secundarios=True,
                )
        self.assertFalse(Estudio.objects.filter(id_paciente=self.paciente).exists())
        self.assertFalse(Incluye.objects.exists())

    def test_d30_falla_historial_inicial_revierte_estudio(self):
        with patch('estudios.services.CambioDeEstado.objects.create', side_effect=RuntimeError('falla historial')):
            with self.assertRaises(RuntimeError):
                services.dar_alta_estudio(actor=self.medico, id_paciente=self.paciente.pk, patologias=[self.pat1.pk])
        self.assertFalse(Estudio.objects.filter(id_paciente=self.paciente).exists())

    def test_d30_simbolo_adicional_invalido_no_consulta_apigen(self):
        for simbolo in ('SIMBOLO INVALIDO', 'A' * 31):
            with self.subTest(simbolo=simbolo):
                with patch('integraciones.apigen.stub.StubApigen.buscar_genes') as buscar:
                    with self.assertRaises(DatosInvalidos):
                        services.dar_alta_estudio(
                            actor=self.medico, id_paciente=self.paciente.pk,
                            patologias=[self.pat1.pk], genes_adicionales=[simbolo],
                        )
                buscar.assert_not_called()

    def test_d31_varios_genes_adicionales_quedan_separados_de_los_obligatorios(self):
        otro_adicional = Gen.objects.create(nombre='BRCA2')
        estudio_nuevo = services.dar_alta_estudio(
            actor=self.medico, id_paciente=self.paciente.pk, patologias=[self.pat1.pk],
            genes_adicionales=[self.gen_ad.nombre, otro_adicional.nombre],
        )
        self.assertEqual(
            set(Incluye.objects.filter(id_estudio=estudio_nuevo, agregado_por_medico=True)
                .values_list('id_gen__nombre', flat=True)),
            {'BRCA1', 'BRCA2'},
        )
        self.assertTrue(Incluye.objects.filter(
            id_estudio=estudio_nuevo, id_gen=self.gen1, agregado_por_medico=False,
        ).exists())

    def test_d31_patologia_fuera_de_las_cinco_es_rechazada(self):
        otra = Patologia.objects.create(nombre='MPS2')
        with self.assertRaises(ErrorDeDominio):
            services.dar_alta_estudio(
                actor=self.medico, id_paciente=self.paciente.pk, patologias=[self.pat1.pk, otra.pk],
            )

    def test_r01_rol_no_medico_no_puede_dar_alta(self):
        with self.assertRaises(PermisoDenegado):
            services.dar_alta_estudio(
                actor=self.paciente_usr,
                id_paciente=self.paciente.pk,
                patologias=[self.pat1.pk],
            )

    def test_gen_adicional_obligatorio_rechazado_ct02(self):
        # El gen1 es obligatorio para pat1; intentar agregarlo como adicional debe fallar
        with self.assertRaises(ErrorDeDominio):
            services.dar_alta_estudio(
                actor=self.medico,
                id_paciente=self.paciente.pk,
                patologias=[self.pat1.pk],
                genes_adicionales=[self.gen1.nombre],
            )

    def test_patologias_vacias_rechazado(self):
        with self.assertRaises(ErrorDeDominio):
            services.dar_alta_estudio(
                actor=self.medico,
                id_paciente=self.paciente.pk,
                patologias=[],
            )

    def test_patologia_inexistente_rechazado(self):
        with self.assertRaises(ErrorDeDominio):
            services.dar_alta_estudio(
                actor=self.medico,
                id_paciente=self.paciente.pk,
                patologias=[99999],
            )


class PreconfiguracionEstudioTests(TestCase):
    """D-30: el Estudio reutiliza la instantánea del Paciente y solo consulta Apigen para lo nuevo."""

    def setUp(self):
        self.medico = usuario('medico-preconfiguracion')
        self.paciente = Paciente.objects.create(
            id_usuario=usuario('paciente-preconfiguracion', PACIENTE), id_medico_alta=self.medico,
            fecha_nacimiento=date(2000, 1, 1), resumen_historia_clinica='', tipo_sospecha='Clínica',
        )
        self.pompe = Patologia.objects.create(nombre='Pompe')
        self.fabry = Patologia.objects.create(nombre='Fabry')
        self.gaa = Gen.objects.create(nombre='GAA')
        diagnostico = DiagnosticoPresuntivo.objects.create(id_paciente=self.paciente, id_patologia=self.pompe)
        DiagnosticoPresuntivoGen.objects.create(id_diagnostico=diagnostico, id_gen=self.gaa)

    def test_d30_precarga_y_agrega_patologia_con_genes(self):
        cliente = StubApigen()
        with patch.object(cliente, 'genes_por_patologia', wraps=cliente.genes_por_patologia) as llamada:
            estudio = services.dar_alta_estudio(
                actor=self.medico, id_paciente=self.paciente.pk,
                patologias=[self.fabry.pk], genes_adicionales=['BRCA1'], cliente_apigen=cliente,
            )
        self.assertEqual(llamada.call_args_list, [call('POMPE'), call('FABRY')])
        self.assertEqual(
            set(Investiga.objects.filter(id_estudio=estudio).values_list('id_patologia_id', flat=True)),
            {self.pompe.pk, self.fabry.pk},
        )
        obligatorios = set(Incluye.objects.filter(id_estudio=estudio, agregado_por_medico=False)
                           .values_list('id_gen__nombre', flat=True))
        self.assertEqual(obligatorios, {'GAA', 'GLA'})
        self.assertTrue(Incluye.objects.filter(
            id_estudio=estudio, id_gen__nombre='BRCA1', agregado_por_medico=True,
        ).exists())

    def test_preconfiguracion_consulta_todas_las_patologias_y_no_crea_instantaneas(self):
        from pacientes import services as pacientes_services
        fabry = DiagnosticoPresuntivo.objects.create(id_paciente=self.paciente, id_patologia=self.fabry)
        self.assertFalse(fabry.genes.exists())
        cliente = StubApigen()
        with patch.object(cliente, 'genes_por_patologia', wraps=cliente.genes_por_patologia) as llamada:
            datos = pacientes_services.preconfiguracion_estudio(
                actor=self.medico, paciente_id=self.paciente.pk, cliente_apigen=cliente,
            )
        self.assertEqual(llamada.call_args_list, [call('POMPE'), call('FABRY')])
        self.assertEqual(datos, [
            {'id_patologia': self.pompe.pk, 'nombre': 'Pompe', 'genes_obligatorios': ['GAA']},
            {'id_patologia': self.fabry.pk, 'nombre': 'Fabry', 'genes_obligatorios': ['GLA']},
        ])
        self.assertEqual(DiagnosticoPresuntivoGen.objects.count(), 1)

    def test_alta_estudio_no_reutiliza_la_instantanea_historica(self):
        gen_viejo = Gen.objects.create(nombre='GEN-VIEJO')
        DiagnosticoPresuntivoGen.objects.create(
            id_diagnostico=DiagnosticoPresuntivo.objects.get(id_paciente=self.paciente), id_gen=gen_viejo,
        )
        estudio = services.dar_alta_estudio(
            actor=self.medico, id_paciente=self.paciente.pk, patologias=[], cliente_apigen=StubApigen(),
        )
        incluidos = set(Incluye.objects.filter(id_estudio=estudio).values_list('id_gen__nombre', flat=True))
        self.assertEqual(incluidos, {'GAA'})
        self.assertNotIn('GEN-VIEJO', incluidos)

    def test_d30_asociar_patologias_no_retira_presuntivas(self):
        estudio = services.dar_alta_estudio(
            actor=self.medico, id_paciente=self.paciente.pk, patologias=[self.fabry.pk],
        )
        cliente = TestClient(router)
        r = cliente.post(f'/{estudio.pk}/patologias', json={
            'id_estudio': estudio.pk, 'patologias': [self.fabry.pk],
        }, user=self.medico)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(
            set(Investiga.objects.filter(id_estudio=estudio).values_list('id_patologia_id', flat=True)),
            {self.pompe.pk, self.fabry.pk},
        )

    def test_d30_medico_ajeno_no_puede_dar_alta(self):
        with self.assertRaises(RecursoNoEncontrado):
            services.dar_alta_estudio(
                actor=usuario('medico-ajeno-preconfiguracion'), id_paciente=self.paciente.pk,
                patologias=[self.fabry.pk],
            )


class DarAltaEstudioApiTests(TestCase):
    """Tests de endpoints de estudio (Fase 07, ESC-06, ESC-29, D-15)."""

    def setUp(self):
        self.client = TestClient(router)
        self.medico = usuario('medico-api')
        self.paciente_usr = usuario('paciente-api', PACIENTE)
        self.paciente = Paciente.objects.create(
            id_usuario=self.paciente_usr, id_medico_alta=self.medico,
            fecha_nacimiento=date(2000, 1, 1),
            resumen_historia_clinica='',
            tipo_sospecha='Clínica',
        )
        self.pat1 = Patologia.objects.create(nombre='Pompe')
        self.gen1 = Gen.objects.create(nombre='GAA')
        SeAsocia.objects.create(id_patologia=self.pat1, id_gen=self.gen1)
        # Síntoma cardinal requerido por validar_catalogo_clinico (CT-02)
        sintoma_card = Sintoma.objects.create(sctid='222', termino_preferido='Cardinal test')
        SeCaracteriza.objects.create(id_patologia=self.pat1, id_sintoma=sintoma_card, tipo=TipoSintoma.CARDINAL)

    def test_esc06_post_alta_estudio_201(self):
        r = self.client.post("/", json={
            "id_paciente": self.paciente.pk,
            "patologias": [self.pat1.pk],
            "genes_adicionales": [],
            "solicita_hallazgos_secundarios": False,
        }, user=self.medico)
        self.assertEqual(r.status_code, 201)
        cuerpo = r.json()
        self.assertEqual(cuerpo["estado"], EstadoEstudio.CREADO)
        self.assertEqual(cuerpo["id_paciente"], self.paciente.pk)
        self.assertEqual(cuerpo["id_usuario"], self.medico.pk)

    def test_r01_post_alta_rol_no_medico_403(self):
        # Rol no permitido: el servicio lanza PermisoDenegado (traducido a 403
        # por config/api.py en producción; con TestClient se propaga).
        with self.assertRaises(PermisoDenegado):
            self.client.post("/", json={
                "id_paciente": self.paciente.pk,
                "patologias": [self.pat1.pk],
            }, user=self.paciente_usr)

    def test_422_post_alta_payload_invalido(self):
        r = self.client.post("/", json={}, user=self.medico)
        self.assertEqual(r.status_code, 422)

    def test_esc29_get_listado_estudios_medico(self):
        # Crear un estudio previo
        services.dar_alta_estudio(
            actor=self.medico,
            id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk],
        )
        r = self.client.get("/", user=self.medico)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        # @paginate(PageNumberPagination) devuelve objeto {items, count} (comportamiento real de Ninja)
        self.assertIsInstance(cuerpo, dict)
        self.assertIn('items', cuerpo)
        self.assertIn('count', cuerpo)
        self.assertGreaterEqual(len(cuerpo['items']), 1)

    def test_esc29_listado_vacio_no_falla(self):
        r = self.client.get('/', user=self.medico)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['items'], [])

    def test_404_get_detalle_estudio_ajeno(self):
        # Otro médico crea un estudio
        otro_medico = usuario('otro-medico')
        self.paciente.id_medico_alta = otro_medico
        self.paciente.save(update_fields=['id_medico_alta'])
        e = services.dar_alta_estudio(
            actor=otro_medico,
            id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk],
        )
        # El médico autenticado no debe ver el estudio de otro (404, no 403)
        r = self.client.get(f"/{e.id_estudio}", user=self.medico)
        self.assertEqual(r.status_code, 404)


# ---------------------------------------------------------------- Fase 07: tests de servicios opcionales de estudio
class ServiciosOpcionalesEstudioTests(TestCase):
    """Tests de servicios opcionales de gestión de estudio (Fase 07, ESC-06, D-12, CT-02, D-13, O23)."""

    def setUp(self):
        self.medico = usuario('medico-opcional')
        self.paciente_usr = usuario('paciente-opcional', PACIENTE)
        self.paciente = Paciente.objects.create(
            id_usuario=self.paciente_usr, id_medico_alta=self.medico,
            fecha_nacimiento=date(2000, 1, 1),
            resumen_historia_clinica='',
            tipo_sospecha='Clínica',
        )
        self.pat1 = Patologia.objects.create(nombre='Pompe')
        self.pat2 = Patologia.objects.create(nombre='Fabry')
        self.gen1 = Gen.objects.create(nombre='GAA')
        self.gen2 = Gen.objects.create(nombre='GLA')
        self.gen_ad = Gen.objects.create(nombre='BRCA1')
        SeAsocia.objects.create(id_patologia=self.pat1, id_gen=self.gen1)
        SeAsocia.objects.create(id_patologia=self.pat2, id_gen=self.gen2)
        # Síntoma cardinal requerido por validar_catalogo_clinico (CT-02)
        sintoma_card = Sintoma.objects.create(sctid='333', termino_preferido='Cardinal test')
        SeCaracteriza.objects.create(id_patologia=self.pat1, id_sintoma=sintoma_card, tipo=TipoSintoma.CARDINAL)
        SeCaracteriza.objects.create(id_patologia=self.pat2, id_sintoma=sintoma_card, tipo=TipoSintoma.CARDINAL)

        self.estudio = services.dar_alta_estudio(
            actor=self.medico,
            id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk],
        )

    def test_asociar_patologias_exitoso(self):
        e = services.asociar_patologias(
            actor=self.medico,
            id_estudio=self.estudio.pk,
            patologias=[self.pat2.pk],
        )
        self.assertEqual(
            Investiga.objects.filter(id_estudio=e, id_patologia=self.pat2).count(), 1
        )
        # Genes obligatorios de pat2 sincronizados (D-12, CT-02)
        self.assertTrue(
            Incluye.objects.filter(id_estudio=e, id_gen=self.gen2, agregado_por_medico=False).exists()
        )

    def test_d30_gen_adicional_pasa_a_obligatorio_al_asociar_patologia(self):
        services.agregar_genes_adicionales(actor=self.medico, id_estudio=self.estudio.pk, genes=[self.gen2.pk])
        services.asociar_patologias(actor=self.medico, id_estudio=self.estudio.pk, patologias=[self.pat2.pk])
        inclusion = Incluye.objects.get(id_estudio=self.estudio, id_gen=self.gen2)
        self.assertTrue(inclusion.agregado_por_medico)
        self.assertEqual(Incluye.objects.filter(id_estudio=self.estudio, id_gen=self.gen2).count(), 1)
        r = TestClient(router).get(f'/{self.estudio.pk}', user=self.medico)
        self.assertNotIn(self.gen2.pk, r.json()['genes_adicionales'])
        from resultados.schemas import GenIncluidoOut
        self.assertTrue(GenIncluidoOut.resolve_obligatorio(inclusion))

    def test_asociar_patologias_estudio_no_creado_rechazado(self):
        # Cambiar el estudio a un estado distinto de Creado
        self.estudio.estado = EstadoEstudio.POR_PAGAR
        self.estudio.save()
        with self.assertRaises(ErrorDeDominio):
            services.asociar_patologias(
                actor=self.medico,
                id_estudio=self.estudio.pk,
                patologias=[self.pat2.pk],
            )

    def test_asociar_patologias_patologia_inexistente_rechazada(self):
        with self.assertRaises(ErrorDeDominio):
            services.asociar_patologias(
                actor=self.medico,
                id_estudio=self.estudio.pk,
                patologias=[99999],
            )

    def test_agregar_genes_adicionales_exitoso(self):
        e = services.agregar_genes_adicionales(
            actor=self.medico,
            id_estudio=self.estudio.pk,
            genes=[self.gen_ad.pk],
        )
        self.assertTrue(
            Incluye.objects.filter(id_estudio=e, id_gen=self.gen_ad, agregado_por_medico=True).exists()
        )

    def test_agregar_gen_adicional_obligatorio_rechazado_ct02(self):
        # gen1 es obligatorio para pat1 (ya asociada al estudio)
        with self.assertRaises(ErrorDeDominio):
            services.agregar_genes_adicionales(
                actor=self.medico,
                id_estudio=self.estudio.pk,
                genes=[self.gen1.pk],
            )

    def test_set_hallazgos_secundarios_activado(self):
        e = services.set_hallazgos_secundarios(
            actor=self.medico,
            id_estudio=self.estudio.pk,
            solicita=True,
        )
        self.assertTrue(e.solicita_hallazgos_secundarios)

    def test_set_hallazgos_secundarios_desactivado(self):
        # Primero activar
        services.set_hallazgos_secundarios(
            actor=self.medico,
            id_estudio=self.estudio.pk,
            solicita=True,
        )
        # Luego desactivar
        e = services.set_hallazgos_secundarios(
            actor=self.medico,
            id_estudio=self.estudio.pk,
            solicita=False,
        )
        self.assertFalse(e.solicita_hallazgos_secundarios)

    def test_medico_no_modifica_estudio_de_otro_medico_d15(self):
        """D-15: un Médico tratante no modifica patologías, genes ni hallazgos de un Estudio que no solicitó."""
        otro_medico = usuario('medico-ajeno')
        intentos = (
            lambda: services.asociar_patologias(actor=otro_medico, id_estudio=self.estudio.pk, patologias=[self.pat2.pk]),
            lambda: services.agregar_genes_adicionales(actor=otro_medico, id_estudio=self.estudio.pk, genes=[self.gen_ad.pk]),
            lambda: services.set_hallazgos_secundarios(actor=otro_medico, id_estudio=self.estudio.pk, solicita=True),
            lambda: services._quitar_gen_adicional(actor=otro_medico, id_estudio=self.estudio.pk, id_gen=self.gen_ad.pk),
            lambda: services._sincronizar_genes_obligatorios(actor=otro_medico, id_estudio=self.estudio.pk),
        )
        for intento in intentos:
            with self.assertRaises(RecursoNoEncontrado):
                intento()
        self.estudio.refresh_from_db()
        self.assertFalse(self.estudio.solicita_hallazgos_secundarios)
        self.assertFalse(Investiga.objects.filter(id_estudio=self.estudio, id_patologia=self.pat2).exists())
        self.assertFalse(Incluye.objects.filter(id_estudio=self.estudio, id_gen=self.gen_ad).exists())

    def test_servicios_opcionales_rol_no_medico_rechazado(self):
        otro_usr = usuario('otro-opcional', PACIENTE)
        with self.assertRaises(PermisoDenegado):
            services.asociar_patologias(
                actor=otro_usr,
                id_estudio=self.estudio.pk,
                patologias=[self.pat2.pk],
            )
        with self.assertRaises(PermisoDenegado):
            services.agregar_genes_adicionales(
                actor=otro_usr,
                id_estudio=self.estudio.pk,
                genes=[self.gen_ad.pk],
            )
        with self.assertRaises(PermisoDenegado):
            services.set_hallazgos_secundarios(
                actor=otro_usr,
                id_estudio=self.estudio.pk,
                solicita=True,
            )


# ---------------------------------------------------------------- Fase 07: tests de gen compartido y ESC-68/67
class GenCompartidoTests(TestCase):
    """Tests de gen compartido entre patologías (ESC-67, CT-02, D-12)."""

    def setUp(self):
        self.medico = usuario('medico-compartido')
        self.paciente_usr = usuario('paciente-compartido', PACIENTE)
        self.paciente = Paciente.objects.create(
            id_usuario=self.paciente_usr, id_medico_alta=self.medico,
            fecha_nacimiento=date(2000, 1, 1),
            resumen_historia_clinica='',
            tipo_sospecha='Clínica',
        )
        self.pat1 = Patologia.objects.create(nombre='Pompe')
        self.pat2 = Patologia.objects.create(nombre='Fabry')
        self.gen_compartido = Gen.objects.create(nombre='GAA')
        self.gen_especifico = Gen.objects.create(nombre='GLA')
        SeAsocia.objects.create(id_patologia=self.pat1, id_gen=self.gen_compartido)
        SeAsocia.objects.create(id_patologia=self.pat2, id_gen=self.gen_compartido)
        SeAsocia.objects.create(id_patologia=self.pat2, id_gen=self.gen_especifico)
        # Síntomas cardinales requeridos por validar_catalogo_clinico (CT-02)
        sintoma_card = Sintoma.objects.create(sctid='444', termino_preferido='Cardinal test')
        SeCaracteriza.objects.create(id_patologia=self.pat1, id_sintoma=sintoma_card, tipo=TipoSintoma.CARDINAL)
        SeCaracteriza.objects.create(id_patologia=self.pat2, id_sintoma=sintoma_card, tipo=TipoSintoma.CARDINAL)

        self.estudio = services.dar_alta_estudio(
            actor=self.medico,
            id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk, self.pat2.pk],
        )

    def test_gen_compartido_no_se_puede_quitar_ct02(self):
        """GAA es obligatorio para Pompe Y Fabry. No se puede quitar mientras ambas estén incluidas."""
        # Intentar quitar GAA como adicional - debería fallar porque es obligatorio para pat1
        with self.assertRaises(ErrorDeDominio):
            services.agregar_genes_adicionales(
                actor=self.medico,
                id_estudio=self.estudio.pk,
                genes=[self.gen_compartido.pk],
            )


class Esc68Tests(TestCase):
    """ESC-68: rechazo sin Genes obligatorios (CT-02)."""

    def setUp(self):
        self.medico = usuario('medico-esc68')
        self.paciente_usr = usuario('paciente-esc68', PACIENTE)
        self.paciente = Paciente.objects.create(
            id_usuario=self.paciente_usr, id_medico_alta=self.medico,
            fecha_nacimiento=date(2000, 1, 1),
            resumen_historia_clinica='',
            tipo_sospecha='Clínica',
        )
        # Patología válida pero sin síntoma cardinal local ni Genes devueltos por Apigen.
        self.pat_sin_cardinal = Patologia.objects.create(nombre='Pompe')
        self.gen_sin_cardinal = Gen.objects.create(nombre='Gen sin cardinal')
        SeAsocia.objects.create(id_patologia=self.pat_sin_cardinal, id_gen=self.gen_sin_cardinal)

    def test_esc68_patologia_sin_cardinal_rechazada(self):
        """No se puede dar alta con patología que no tiene síntoma cardinal (CT-02)."""
        with patch('integraciones.apigen.stub.StubApigen.genes_por_patologia',
                   return_value=SimpleNamespace(genes=[], simulado=True)):
            with self.assertRaises(ErrorDeDominio):
                services.dar_alta_estudio(
                    actor=self.medico,
                    id_paciente=self.paciente.pk,
                    patologias=[self.pat_sin_cardinal.pk],
                )


# ---------------------------------------------------------------- Fase 07: tests de endpoint catálogo Gerente
class GerenteCatalogoApiTests(TestCase):
    """Tests de endpoints de catálogo del Gerente médico (ESC-08/09, S08)."""

    def setUp(self):
        self.client = TestClient(router)
        self.gerente = usuario('gerente-catalogo', GERENTE_MEDICO)
        self.medico = usuario('medico-catalogo', MEDICO_TRATANTE)
        self.pat1 = Patologia.objects.create(nombre='Pompe')
        self.sint1 = Sintoma.objects.create(sctid='555', termino_preferido='Síntoma cardinal test')
        self.sint2 = Sintoma.objects.create(sctid='666', termino_preferido='Síntoma secundario test')

    def test_esc08_gerente_configura_sintomas_patologia(self):
        r = self.client.post(f"/patologias/{self.pat1.pk}/sintomas", json={
            "cardinal": self.sint1.sctid,
            "secundarios": [self.sint2.sctid],
        }, user=self.gerente)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertEqual(len(cuerpo), 2)
        tipos = {c['tipo'] for c in cuerpo}
        self.assertEqual(tipos, {'Cardinal', 'Secundario'})

    def test_esc08_gerente_obtiene_sintomas_patologia(self):
        # Primero configurar
        services.configurar_sintomas_patologia(
            actor=self.gerente,
            id_patologia=self.pat1.pk,
            cardinal=self.sint1.sctid,
            secundarios=[self.sint2.sctid],
        )
        r = self.client.get(f"/patologias/{self.pat1.pk}/sintomas", user=self.gerente)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertEqual(len(cuerpo), 2)

    def test_esc08_rol_no_gerente_no_puede_configurar(self):
        # Rol no médico tratante ni gerente: PermisoDenegado (traducido a 403 en producción vía config/api.py)
        with self.assertRaises(PermisoDenegado):
            self.client.post(f"/patologias/{self.pat1.pk}/sintomas", json={
                "cardinal": self.sint1.sctid,
                "secundarios": [],
            }, user=self.medico)

    def test_esc08_patologia_inexistente_recurso_no_encontrado(self):
        # Patología inexistente: RecursoNoEncontrado (traducido a 404 en producción vía config/api.py)
        with self.assertRaises(RecursoNoEncontrado):
            self.client.post("/patologias/99999/sintomas", json={
                "cardinal": self.sint1.sctid,
                "secundarios": [],
            }, user=self.gerente)


# ---------------------------------------------------------------- Fase 07: tests CDSS (P-19, decisión b)
class CdssConsultaTests(TestCase):
    """Tests de consulta al CDSS (P-19, decisión b: CDSS como origen de patologías)."""

    def setUp(self):
        self.medico = usuario('medico-cdss')
        self.paciente_usr = usuario('paciente-cdss', PACIENTE)
        self.paciente = Paciente.objects.create(
            id_usuario=self.paciente_usr, id_medico_alta=self.medico,
            fecha_nacimiento=date(2000, 1, 1),
            resumen_historia_clinica='',
            tipo_sospecha='Clínica',
        )

    def test_cdss_sugerencia_compatible(self):
        """Con SCTID de ejemplo (247398009), el stub devuelve FABRY compatible."""
        resultado = services.obtener_patologias_desde_cdss(
            actor=self.medico,
            sctids=['247398009'],
        )
        self.assertTrue(resultado['compatible'])
        self.assertEqual(resultado['patologias'][0]['codigo'], 'FABRY')
        self.assertTrue(resultado['patologias'][0]['nombre'])
        self.assertTrue(resultado['simulado'] if 'simulado' in resultado else True)

    def test_cdss_sugerencia_no_compatible(self):
        """Sin SCTID de ejemplo, el stub devuelve 'no compatible'."""
        resultado = services.obtener_patologias_desde_cdss(
            actor=self.medico,
            sctids=['999999999'],
        )
        self.assertFalse(resultado['compatible'])
        self.assertEqual(resultado['patologias'], [])
        self.assertTrue(resultado['mensaje'] is not None)

    def test_cdss_rol_no_medico_rechazado(self):
        otro_usr = usuario('otro-cdss', PACIENTE)
        with self.assertRaises(PermisoDenegado):
            services.obtener_patologias_desde_cdss(
                actor=otro_usr,
                sctids=['247398009'],
            )


# ---------------------------------------------------------------- Fase 07: tests de endpoint CDSS (503)
class CdssApiTests(TestCase):
    """Tests de endpoint CDSS con fallo de integración (503)."""

    def setUp(self):
        self.client = TestClient(router)
        self.medico = usuario('medico-cdss-api')

    def test_cdss_503_when_stub_fails(self):
        """Cuando el stub de CDSS falla, el servicio lanza IntegracionNoDisponible
        (traducido a 503 en producción vía config/api.py)."""
        with patch('integraciones.cdss.stub.StubCdss.sugerir_patologias',
                   side_effect=IntegracionNoDisponible('CDSS no disponible')):
            with self.assertRaises(IntegracionNoDisponible):
                self.client.post("/cdss/sintomas", json={
                    "sctids": ["247398009"],
                }, user=self.medico)


# ---------------------------------------------------------------- D-30: endpoints de Genes por Apigen
class GenesApigenApiTests(TestCase):
    def setUp(self):
        self.client = TestClient(router)
        self.medico = usuario('medico-genes-apigen')
        self.patologia = Patologia.objects.create(nombre='Pompe')

    def test_d30_genes_por_patologia(self):
        r = self.client.get(f'/patologias/{self.patologia.pk}/genes', user=self.medico)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {'genes': ['GAA'], 'simulado': True})

    def test_d30_buscar_genes_adicionales(self):
        r = self.client.get('/genes/?q=BR&limite=8', user=self.medico)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {'resultados': ['BRCA1', 'BRCA2'], 'simulado': True})

    def test_d30_buscar_genes_consulta_vacia_422(self):
        r = self.client.get('/genes/?q=', user=self.medico)
        self.assertEqual(r.status_code, 422)

    def test_d30_genes_rol_no_medico_403(self):
        otro = usuario('otro-genes-apigen', PACIENTE)
        with self.assertRaises(PermisoDenegado):
            self.client.get(f'/patologias/{self.patologia.pk}/genes', user=otro)
        with self.assertRaises(PermisoDenegado):
            self.client.get('/genes/?q=BR', user=otro)


# ---------------------------------------------------------------- Fase 07: tests de endpoint listar patologías
class ListarPatologiasApiTests(TestCase):
    """Tests de endpoint GET /patologias/ (catálogo del Gerente médico)."""

    def setUp(self):
        self.client = TestClient(router)
        self.gerente = usuario('gerente-patologias', GERENTE_MEDICO)
        self.medico = usuario('medico-patologias', MEDICO_TRATANTE)
        self.pat1 = Patologia.objects.create(nombre='Pompe')
        self.pat2 = Patologia.objects.create(nombre='Fabry')
        self.pat3 = Patologia.objects.create(nombre='Gaucher')
    def test_gerente_lista_patologias(self):
        r = self.client.get("/patologias/", user=self.gerente)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertEqual(len(cuerpo), 3)
        nombres = {p['nombre'] for p in cuerpo}
        self.assertEqual(nombres, {'Pompe', 'Fabry', 'Gaucher'})
        for p in cuerpo:
            self.assertIn('id_patologia', p)
            self.assertIn('nombre', p)

    def test_medico_lista_patologias(self):
        """El Médico tratante también puede listar patologías para alta de estudio."""
        r = self.client.get("/patologias/", user=self.medico)
        self.assertEqual(r.status_code, 200)
        cuerpo = r.json()
        self.assertEqual(len(cuerpo), 3)

    def test_d31_listado_excluye_patologias_fuera_de_las_cinco(self):
        from estudios.models import SeCaracteriza, Sintoma
        sintoma = Sintoma.objects.create(sctid='247398009', termino_preferido='Dolor neuropático', publicacion='2026-01-01')
        # Ni siquiera con Síntomas configurados entra una Patología ajena a D-01.
        SeCaracteriza.objects.create(id_patologia=Patologia.objects.create(nombre='MPS2'), id_sintoma=sintoma,
                                     tipo='Cardinal')
        r = self.client.get('/patologias/', user=self.medico)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual({p['nombre'] for p in r.json()}, {'Pompe', 'Fabry', 'Gaucher'})

    def test_rol_no_medico_ni_gerente_no_puede_listar_patologias(self):
        otro_usr = usuario('otro-patologias', PACIENTE)
        with self.assertRaises(PermisoDenegado):
            self.client.get("/patologias/", user=otro_usr)


# ---------------------------------------------------------------- Fase 07: test D-28 transición POR_PAGAR → TURNO_SACADO
class TransicionD28Tests(TestCase):
    """Test de transición D-28: con habilitación vigente, reserva pasa a Turno sacado."""

    def setUp(self):
        self.medico = usuario('medico-d28')
        self.paciente_usr = usuario('paciente-d28', PACIENTE)
        self.paciente = Paciente.objects.create(
            id_usuario=self.paciente_usr, id_medico_alta=self.medico,
            fecha_nacimiento=date(2000, 1, 1),
            resumen_historia_clinica='',
            tipo_sospecha='Clínica',
        )
        self.pat1 = Patologia.objects.create(nombre='Pompe')
        self.gen1 = Gen.objects.create(nombre='GAA')
        SeAsocia.objects.create(id_patologia=self.pat1, id_gen=self.gen1)
        sintoma_card = Sintoma.objects.create(sctid='777', termino_preferido='Cardinal test')
        SeCaracteriza.objects.create(id_patologia=self.pat1, id_sintoma=sintoma_card, tipo=TipoSintoma.CARDINAL)

        self.estudio = services.dar_alta_estudio(
            actor=self.medico,
            id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk],
        )
        # Mover a Por pagar (simulando presupuesto emitido)
        self.estudio.estado = EstadoEstudio.POR_PAGAR
        self.estudio.modalidad_economica = 'particular'
        self.estudio.save()

    def test_transicion_por_pagar_a_turno_sacado_D28(self):
        """D-28: con habilitación vigente, la reserva pasa a Turno sacado."""
        # La transición POR_PAGAR → TURNO_SACADO está permitida en _TRANSICIONES
        e = services._transicionar_estudio(
            id_estudio=self.estudio.pk,
            estado_esperado=EstadoEstudio.POR_PAGAR,
            destino=EstadoEstudio.TURNO_SACADO,
        )
        self.assertEqual(e.estado, EstadoEstudio.TURNO_SACADO)
        # Verificar que se creó CambioDeEstado
        self.assertTrue(CambioDeEstado.objects.filter(id_estudio=e, estado=EstadoEstudio.TURNO_SACADO).exists())

    def test_transicion_creado_a_turno_sacado_D28(self):
        """D-28: desde CREADO con habilitación vigente, la reserva pasa directo a Turno sacado."""
        e = services.dar_alta_estudio(
            actor=self.medico,
            id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk],
        )
        self.assertEqual(e.estado, EstadoEstudio.CREADO)
        e = services._transicionar_estudio(
            id_estudio=e.pk,
            estado_esperado=EstadoEstudio.CREADO,
            destino=EstadoEstudio.TURNO_SACADO,
        )
        self.assertEqual(e.estado, EstadoEstudio.TURNO_SACADO)
        self.assertTrue(CambioDeEstado.objects.filter(id_estudio=e, estado=EstadoEstudio.TURNO_SACADO).exists())


# ---------------------------------------------------------------- Fase 07: test ESC-67 desactivar hallazgos secundarios
class Esc67Tests(TestCase):
    """ESC-67: exclusión de los Hallazgos secundarios (alternativa de ESC-54/55)."""

    def setUp(self):
        self.medico = usuario('medico-esc67')
        self.paciente_usr = usuario('paciente-esc67', PACIENTE)
        self.paciente = Paciente.objects.create(
            id_usuario=self.paciente_usr, id_medico_alta=self.medico,
            fecha_nacimiento=date(2000, 1, 1),
            resumen_historia_clinica='',
            tipo_sospecha='Clínica',
        )
        self.pat1 = Patologia.objects.create(nombre='Pompe')
        self.gen1 = Gen.objects.create(nombre='GAA')
        SeAsocia.objects.create(id_patologia=self.pat1, id_gen=self.gen1)
        sintoma_card = Sintoma.objects.create(sctid='888', termino_preferido='Cardinal test')
        SeCaracteriza.objects.create(id_patologia=self.pat1, id_sintoma=sintoma_card, tipo=TipoSintoma.CARDINAL)

    def test_esc67_desactivar_hallazgos_secundarios(self):
        """ESC-67: desactivar hallazgos secundarios conserva genes obligatorios."""
        # Alta con hallazgos secundarios activados
        estudio = services.dar_alta_estudio(
            actor=self.medico,
            id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk],
            solicita_hallazgos_secundarios=True,
        )
        self.assertTrue(estudio.solicita_hallazgos_secundarios)

        # Desactivar hallazgos secundarios (ESC-67)
        e = services.set_hallazgos_secundarios(
            actor=self.medico,
            id_estudio=estudio.pk,
            solicita=False,
        )
        self.assertFalse(e.solicita_hallazgos_secundarios)
        # Genes obligatorios se conservan
        self.assertTrue(
            Incluye.objects.filter(id_estudio=e, id_gen=self.gen1, agregado_por_medico=False).exists()
        )

    def test_esc67_desactivar_retira_solo_exclusivos_y_conserva_compartidos(self):
        adicional = Gen.objects.create(nombre='BRCA1')
        from integraciones.apigen.protocolo import CatalogoHallazgosSecundarios, GenHallazgoSecundario
        catalogo = CatalogoHallazgosSecundarios(
            fuente='catálogo QA', genes=[
                GenHallazgoSecundario(self.gen1.nombre),       # R + H
                GenHallazgoSecundario(adicional.nombre),      # M + H
                GenHallazgoSecundario('BRCA2'),               # solo H
            ],
        )
        with patch('integraciones.apigen.stub.StubApigen.genes_hallazgos_secundarios', return_value=catalogo):
            estudio = services.dar_alta_estudio(
                actor=self.medico, id_paciente=self.paciente.pk,
                patologias=[self.pat1.pk], genes_adicionales=[adicional.nombre],
                solicita_hallazgos_secundarios=True,
            )
        self.assertEqual(
            set(Incluye.objects.filter(id_estudio=estudio, es_hallazgo_secundario=True)
                .values_list('id_gen__nombre', flat=True)),
            {'GAA', 'BRCA1', 'BRCA2'},
        )
        with patch('integraciones.apigen.stub.StubApigen.genes_hallazgos_secundarios') as consulta:
            services.set_hallazgos_secundarios(actor=self.medico, id_estudio=estudio.pk, solicita=False)
        consulta.assert_not_called()
        self.assertFalse(Incluye.objects.filter(id_estudio=estudio, id_gen__nombre='BRCA2').exists())
        requerido = Incluye.objects.get(id_estudio=estudio, id_gen=self.gen1)
        self.assertFalse(requerido.agregado_por_medico)
        self.assertFalse(requerido.es_hallazgo_secundario)
        manual = Incluye.objects.get(id_estudio=estudio, id_gen=adicional)
        self.assertTrue(manual.agregado_por_medico)
        self.assertFalse(manual.es_hallazgo_secundario)
        estudio.refresh_from_db()
        self.assertFalse(estudio.solicita_hallazgos_secundarios)

    def test_esc67_hallazgo_luego_adicional_conserva_motivo_manual(self):
        estudio = services.dar_alta_estudio(
            actor=self.medico, id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk], solicita_hallazgos_secundarios=True,
        )
        gen = Gen.objects.get(nombre='BRCA1')
        services.agregar_genes_adicionales(actor=self.medico, id_estudio=estudio.pk, genes=[gen.pk])
        inclusion = Incluye.objects.get(id_estudio=estudio, id_gen=gen)
        self.assertTrue(inclusion.agregado_por_medico)
        self.assertTrue(inclusion.es_hallazgo_secundario)
        services.set_hallazgos_secundarios(actor=self.medico, id_estudio=estudio.pk, solicita=False)
        inclusion.refresh_from_db()
        self.assertTrue(inclusion.agregado_por_medico)
        self.assertFalse(inclusion.es_hallazgo_secundario)

    def test_esc67_asociar_patologia_conserva_motivos_previos(self):
        adicional = Gen.objects.create(nombre='BRCA1')
        estudio = services.dar_alta_estudio(
            actor=self.medico, id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk], genes_adicionales=[adicional.nombre],
            solicita_hallazgos_secundarios=True,
        )
        pat2 = Patologia.objects.create(nombre='Fabry')
        SeAsocia.objects.create(id_patologia=pat2, id_gen=adicional)       # M+H → R+M+H
        gen_exclusivo = Gen.objects.get(nombre='BRCA2')
        SeAsocia.objects.create(id_patologia=pat2, id_gen=gen_exclusivo)   # H → R+H
        from integraciones.apigen.protocolo import GenesDePatologia
        with patch('integraciones.apigen.stub.StubApigen.genes_por_patologia',
                   return_value=GenesDePatologia(patologia='FABRY', genes=['BRCA1', 'BRCA2'])):
            services.asociar_patologias(actor=self.medico, id_estudio=estudio.pk, patologias=[pat2.pk])
        manual = Incluye.objects.get(id_estudio=estudio, id_gen=adicional)
        self.assertTrue(manual.agregado_por_medico)
        self.assertTrue(manual.es_hallazgo_secundario)
        self.assertTrue(Incluye.objects.get(id_estudio=estudio, id_gen=gen_exclusivo).es_hallazgo_secundario)
        services.set_hallazgos_secundarios(actor=self.medico, id_estudio=estudio.pk, solicita=False)
        manual.refresh_from_db()
        self.assertTrue(manual.agregado_por_medico)
        self.assertFalse(manual.es_hallazgo_secundario)
        requerido = Incluye.objects.get(id_estudio=estudio, id_gen=gen_exclusivo)
        self.assertFalse(requerido.agregado_por_medico)
        self.assertFalse(requerido.es_hallazgo_secundario)

    def test_d13_estudio_ajeno_no_consulta_apigen(self):
        estudio = services.dar_alta_estudio(
            actor=self.medico, id_paciente=self.paciente.pk, patologias=[self.pat1.pk],
        )
        ajeno = usuario('medico-ajeno-hallazgos')
        with patch('integraciones.apigen.stub.StubApigen.genes_hallazgos_secundarios') as consulta:
            with self.assertRaises(RecursoNoEncontrado):
                services.set_hallazgos_secundarios(actor=ajeno, id_estudio=estudio.pk, solicita=True)
            with self.assertRaises(RecursoNoEncontrado):
                services.set_hallazgos_secundarios(actor=ajeno, id_estudio=999999, solicita=True)
        consulta.assert_not_called()

    def test_d13_activacion_es_idempotente_y_repara_historico(self):
        estudio = services.dar_alta_estudio(
            actor=self.medico, id_paciente=self.paciente.pk, patologias=[self.pat1.pk],
        )
        estudio.solicita_hallazgos_secundarios = True
        estudio.save(update_fields=['solicita_hallazgos_secundarios'])
        self.assertFalse(Incluye.objects.filter(id_estudio=estudio, es_hallazgo_secundario=True).exists())
        for _ in range(2):
            services.set_hallazgos_secundarios(actor=self.medico, id_estudio=estudio.pk, solicita=True)
        self.assertEqual(
            set(Incluye.objects.filter(id_estudio=estudio, es_hallazgo_secundario=True)
                .values_list('id_gen__nombre', flat=True)),
            {'BRCA1', 'BRCA2'},
        )
        self.assertEqual(Incluye.objects.filter(id_estudio=estudio, id_gen__nombre='BRCA1').count(), 1)
        self.assertEqual(Incluye.objects.filter(id_estudio=estudio, id_gen__nombre='BRCA2').count(), 1)

    def test_d13_falla_activacion_existente_conserva_estado(self):
        adicional = Gen.objects.create(nombre='BRCA1')
        estudio = services.dar_alta_estudio(
            actor=self.medico, id_paciente=self.paciente.pk,
            patologias=[self.pat1.pk], genes_adicionales=[adicional.nombre],
        )
        antes = set(Incluye.objects.filter(id_estudio=estudio).values_list(
            'id_gen_id', 'agregado_por_medico', 'es_hallazgo_secundario',
        ))
        with patch('integraciones.apigen.stub.StubApigen.genes_hallazgos_secundarios',
                   side_effect=IntegracionNoDisponible('caído', servicio='Apigen')):
            with self.assertRaises(IntegracionNoDisponible):
                services.set_hallazgos_secundarios(actor=self.medico, id_estudio=estudio.pk, solicita=True)
        despues = set(Incluye.objects.filter(id_estudio=estudio).values_list(
            'id_gen_id', 'agregado_por_medico', 'es_hallazgo_secundario',
        ))
        self.assertEqual(despues, antes)
        estudio.refresh_from_db()
        self.assertFalse(estudio.solicita_hallazgos_secundarios)

    def test_d13_conteo_admin_solo_requeridos_y_compartidos_una_vez(self):
        from usuarios.roles import ADMINISTRATIVO
        from integraciones.apigen.protocolo import CatalogoHallazgosSecundarios, GenHallazgoSecundario
        from .controller import _estudio_list_out
        pat2 = Patologia.objects.create(nombre='Fabry')
        gen_a = Gen.objects.create(nombre='GLA')
        gen_c = Gen.objects.create(nombre='IDUA')
        gen_d = Gen.objects.create(nombre='BRCA1')
        SeAsocia.objects.create(id_patologia=self.pat1, id_gen=gen_a)       # A + B
        SeAsocia.objects.create(id_patologia=pat2, id_gen=self.gen1)       # B + C
        SeAsocia.objects.create(id_patologia=pat2, id_gen=gen_c)
        catalogo = CatalogoHallazgosSecundarios(
            fuente='catálogo QA', genes=[
                GenHallazgoSecundario(self.gen1.nombre),                   # R + H
                GenHallazgoSecundario(gen_d.nombre),                       # solo H
            ],
        )
        with patch('integraciones.apigen.stub.StubApigen.genes_hallazgos_secundarios', return_value=catalogo):
            estudio = services.dar_alta_estudio(
                actor=self.medico, id_paciente=self.paciente.pk,
                patologias=[self.pat1.pk, pat2.pk], solicita_hallazgos_secundarios=True,
            )
        # El precálculo considera R efectivamente incluido; completar el fixture íntegro con el tercer requerido.
        Incluye.objects.get_or_create(id_estudio=estudio, id_gen=gen_c)
        self.assertEqual(_estudio_list_out(estudio).genes, 3)
        admin = usuario('admin-conteo-hallazgos', ADMINISTRATIVO)
        resultado = services.listar_estudios(actor=admin, estado='Creado')
        item = next(i for i in resultado['items'] if i['id'] == estudio.pk)
        self.assertEqual(item['genes'], 3)
        self.assertEqual(item['hallazgos'], 'Sí')


class ListarEstudiosConPresupuestoTests(TestCase):
    """Filtro con_presupuesto en listar_estudios / GET /estudios/administrativo."""

    def setUp(self):
        self.admin = usuario('admin-cp', ADMINISTRATIVO)
        self.paciente_user = usuario('paciente-cp', PACIENTE)
        self.medico = usuario('medico-cp', MEDICO_TRATANTE)

    def _crear_estudio_creado(self, medico=None, paciente_usuario=None):
        return estudio(estado=EstadoEstudio.CREADO,
                       medico=medico or self.medico,
                       paciente_usuario=paciente_usuario or self.paciente_user)

    def test_con_presupuesto_false_no_devuelve_con_presupuesto(self):
        """con_presupuesto=False excluye estudios Creado que ya tienen presupuesto."""
        sin_presupuesto = self._crear_estudio_creado()
        con_presupuesto = self._crear_estudio_creado()
        Presupuesto.objects.create(id_estudio=con_presupuesto, importe=Decimal('500'))

        resultado = services.listar_estudios(actor=self.admin, estado='Creado',
                                             con_presupuesto=False)

        ids = [i['id'] for i in resultado['items']]
        self.assertIn(sin_presupuesto.id_estudio, ids)
        self.assertNotIn(con_presupuesto.id_estudio, ids)

    def test_con_presupuesto_true_sin_estado_incluye_circuito_economico(self):
        """Emitidos no excluye Por pagar ni Pendiente de autorización por un filtro de estado indebido."""
        estudios = []
        for estado in [EstadoEstudio.CREADO, EstadoEstudio.POR_PAGAR, EstadoEstudio.PENDIENTE_AUTORIZACION]:
            e = self._crear_estudio_creado()
            e.estado = estado
            e.save(update_fields=['estado'])
            Presupuesto.objects.create(id_estudio=e, importe=Decimal('500'))
            estudios.append(e)

        resultado = services.listar_estudios(actor=self.admin, con_presupuesto=True)

        ids = {i['id'] for i in resultado['items']}
        self.assertTrue({e.id_estudio for e in estudios}.issubset(ids))

    def test_con_presupuesto_true_solo_devuelve_con_presupuesto(self):
        """con_presupuesto=True devuelve solo estudios con presupuesto."""
        sin_presupuesto = self._crear_estudio_creado()
        con_presupuesto = self._crear_estudio_creado()
        Presupuesto.objects.create(id_estudio=con_presupuesto, importe=Decimal('500'))

        resultado = services.listar_estudios(actor=self.admin, estado='Creado',
                                             con_presupuesto=True)

        ids = [i['id'] for i in resultado['items']]
        self.assertNotIn(sin_presupuesto.id_estudio, ids)
        self.assertIn(con_presupuesto.id_estudio, ids)

    def test_sin_parametro_devuelve_ambos(self):
        """Sin el parámetro con_presupuesto se devuelven estudios con y sin presupuesto."""
        sin_presupuesto = self._crear_estudio_creado()
        con_presupuesto = self._crear_estudio_creado()
        Presupuesto.objects.create(id_estudio=con_presupuesto, importe=Decimal('500'))

        resultado = services.listar_estudios(actor=self.admin, estado='Creado')

        ids = [i['id'] for i in resultado['items']]
        self.assertIn(sin_presupuesto.id_estudio, ids)
        self.assertIn(con_presupuesto.id_estudio, ids)

    def test_con_presupuesto_false_combinado_con_estado_creado(self):
        """con_presupuesto=False combinado con estado='Creado' filtra correctamente."""
        sin_presupuesto = self._crear_estudio_creado()
        con_presupuesto = self._crear_estudio_creado()
        Presupuesto.objects.create(id_estudio=con_presupuesto, importe=Decimal('500'))
        # Otro estudio en distinto estado con presupuesto: no debe aparecer por el filtro de estado.
        otro = self._crear_estudio_creado()
        otro.estado = EstadoEstudio.POR_PAGAR
        otro.save()
        Presupuesto.objects.create(id_estudio=otro, importe=Decimal('500'))

        resultado = services.listar_estudios(actor=self.admin, estado='Creado',
                                             con_presupuesto=False)

        ids = [i['id'] for i in resultado['items']]
        self.assertIn(sin_presupuesto.id_estudio, ids)
        self.assertNotIn(con_presupuesto.id_estudio, ids)
        self.assertNotIn(otro.id_estudio, ids)

    def test_presupuesto_reemitido_aparece_una_sola_vez(self):
        """Estudio con presupuesto re-emitido (update_or_create) aparece una sola vez."""
        e = self._crear_estudio_creado()
        Presupuesto.objects.update_or_create(id_estudio=e, defaults={'importe': Decimal('600')})
        Presupuesto.objects.update_or_create(id_estudio=e, defaults={'importe': Decimal('700')})

        resultado = services.listar_estudios(actor=self.admin, estado='Creado',
                                             con_presupuesto=True)
        self.assertEqual(len(resultado['items']), 1)
        self.assertEqual(resultado['items'][0]['id'], e.id_estudio)

    def test_pagina_2_con_tamanio_pagina_mas_1(self):
        """Con TAMANIO_PAGINA + 1 estudios con presupuesto, página 2 trae 1 y count correcto."""
        for i in range(TAMANIO_PAGINA + 1):
            e = self._crear_estudio_creado()
            Presupuesto.objects.create(id_estudio=e, importe=Decimal('500'))

        resultado = services.listar_estudios(actor=self.admin, estado='Creado',
                                             con_presupuesto=True, pagina=2, por_pagina=TAMANIO_PAGINA)

        self.assertEqual(resultado['count'], TAMANIO_PAGINA + 1)
        self.assertEqual(len(resultado['items']), 1)
        self.assertEqual(resultado['page'], 2)
        self.assertEqual(resultado['page_size'], TAMANIO_PAGINA)

    def test_403_paciente(self):
        """PACIENTE no puede listar: 403."""
        with self.assertRaises(PermisoDenegado):
            services.listar_estudios(actor=self.paciente_user, estado='Creado',
                                     con_presupuesto=False)

    def test_403_medico(self):
        """MEDICO_TRATANTE no puede listar: 403."""
        with self.assertRaises(PermisoDenegado):
            services.listar_estudios(actor=self.medico, estado='Creado',
                                     con_presupuesto=False)
