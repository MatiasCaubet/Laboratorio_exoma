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
            _transicionar_estudio(id_estudio=e.pk,estado_esperado=EstadoEstudio.POR_PAGAR,destino=EstadoEstudio.TURNO_SACADO)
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
