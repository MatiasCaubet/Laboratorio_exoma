from django.test import TestCase
from ..services.candidato import Candidato
from ..services.orquestador import buscar_sintomas, autocompletar, _deduplicar
from unittest.mock import patch

class OrquestadorTest(TestCase):
    def test_deduplicacion_conserva_primera_aparicion(self):
        c1 = Candidato(sctid="100", termino_preferido="A", termino_coincidente="A", metodo="directa_exacta")
        c2 = Candidato(sctid="100", termino_preferido="A", termino_coincidente="A2", metodo="directa_prefijo")
        lista = [c1, c2]
        dedup = _deduplicar(lista)
        self.assertEqual(len(dedup), 1)
        self.assertEqual(dedup[0].metodo, "directa_exacta")

    def test_paginacion_no_vacia_pagina2(self):
        # Simula orquestador sin DB usando capa simulada
        from ..services import orquestador
        original = orquestador.buscar_exactos
        def fake_exactos(q, refset, limite):
            return [Candidato(sctid=str(i), termino_preferido="T", termino_coincidente="T", metodo="directa_exacta") for i in range(limite*3)]
        orquestador.buscar_exactos = fake_exactos
        try:
            res1 = buscar_sintomas("x", "450828004", limite=5, pagina=1)
            res2 = buscar_sintomas("x", "450828004", limite=5, pagina=2)
            self.assertEqual(len(res1), 5)
            self.assertEqual(len(res2), 5)
            self.assertNotEqual([c.sctid for c in res1], [c.sctid for c in res2])
        finally:
            orquestador.buscar_exactos = original

    def test_falla_capa_no_cascada(self):
        from ..services import orquestador
        def falla(*args, **kwargs):
            raise RuntimeError("fail")
        original = orquestador.buscar_exactos
        orquestador.buscar_exactos = falla
        try:
            res = buscar_sintomas("x", "450828004", limite=5, pagina=1)
            # Debe devolver lista parcial vacía sin propagar excepción
            self.assertIsInstance(res, list)
        finally:
            orquestador.buscar_exactos = original

    def test_corte_lexico_no_llama_capa3_cuando_mejor_alcanza(self):
        from ..services import orquestador
        called_semantica = []
        def fake_lexica(q, refset, limite):
            return [Candidato(sctid="1", termino_preferido="A", termino_coincidente="A", metodo="lexica", similitud=0.85)]
        def fake_semantica(q, refset, limite):
            called_semantica.append(True)
            return []
        with patch.object(orquestador, "buscar_exactos", return_value=[]):
            with patch.object(orquestador, "buscar", return_value=[]):
                pass
        # Usar patch directo en módulos
        with patch("apps.terminologia.services.orquestador.buscar_exactos", return_value=[]):
            with patch("apps.terminologia.services.orquestador.buscar_lexica", return_value=[Candidato(sctid="1", termino_preferido="A", termino_coincidente="A", metodo="lexica", similitud=0.85)]):
                with patch("apps.terminologia.services.orquestador.buscar_semantica", side_effect=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("debe no llamarse"))):
                    res = buscar_sintomas("x", "450828004", limite=10, pagina=1)
                    self.assertEqual(len(res), 1)

    def test_corte_lexico_si_mejor_bajo_llama_capa3(self):
        with patch("apps.terminologia.services.orquestador.buscar_exactos", return_value=[]):
            with patch("apps.terminologia.services.orquestador.buscar_lexica", return_value=[Candidato(sctid="1", termino_preferido="A", termino_coincidente="A", metodo="lexica", similitud=0.60)]):
                with patch("apps.terminologia.services.orquestador.buscar_semantica", return_value=[Candidato(sctid="2", termino_preferido="B", termino_coincidente="B", metodo="semantica", similitud=0.70)]):
                    res = buscar_sintomas("x", "450828004", limite=10, pagina=1)
                    self.assertEqual(len(res), 2)

    def test_lexico_descarta_menor_0_50(self):
        with patch("apps.terminologia.services.orquestador.buscar_exactos", return_value=[]):
            with patch("apps.terminologia.services.orquestador.buscar_lexica", return_value=[
                Candidato(sctid="1", termino_preferido="A", termino_coincidente="A", metodo="lexica", similitud=0.40),
                Candidato(sctid="2", termino_preferido="B", termino_coincidente="B", metodo="lexica", similitud=0.55),
            ]):
                with patch("apps.terminologia.services.orquestador.buscar_semantica", return_value=[]):
                    res = buscar_sintomas("x", "450828004", limite=10, pagina=1)
                    self.assertEqual(len(res), 1)
                    self.assertEqual(res[0].sctid, "2")

    def test_autocompletar_no_llama_capa2_ni_3(self):
        called = {}
        def fake_lexica(*a, **k):
            called["lex"] = True
            return []
        def fake_semantica(*a, **k):
            called["sem"] = True
            return []
        with patch("apps.terminologia.services.orquestador.buscar_exactos", return_value=[]):
            with patch("apps.terminologia.services.orquestador.buscar_lexica", side_effect=fake_lexica):
                with patch("apps.terminologia.services.orquestador.buscar_semantica", side_effect=fake_semantica):
                    res = autocompletar("abc", "450828004", limite=10, pagina=1)
        self.assertNotIn("lex", called)
        self.assertNotIn("sem", called)
