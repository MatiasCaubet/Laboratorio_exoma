"""Privacidad del roll-up y drill-down (D-41): ningún valor oculto se puede despejar restando entre niveles,
períodos o filtros; el cruce de patología con otro atributo no se ofrece; permisos y entradas inválidas."""
import random
from datetime import datetime, timezone
from fractions import Fraction

from django.test import Client, SimpleTestCase, TestCase

from almacen import models as dw
from almacen.etl import cargar
from config.errores import DatosInvalidos
from config.factories import estudio as crear_estudio, usuario
from estudios.estados import EstadoEstudio as E
from extracciones.models import CentroDeExtraccion, Provincia, Turno
from usuarios.roles import ADMINISTRATIVO, DIRECTOR

from .jerarquias import clave_tiempo
from .privacidad import proteger_jerarquia


def _rango(vectores):
    filas, r = [list(map(Fraction, v)) for v in vectores], 0
    for col in range(len(filas[0]) if filas else 0):
        pivote = next((i for i in range(r, len(filas)) if filas[i][col]), None)
        if pivote is None:
            continue
        filas[r], filas[pivote] = filas[pivote], filas[r]
        for i in range(r + 1, len(filas)):
            factor = filas[i][col] / filas[r][col]
            filas[i] = [a - factor * b for a, b in zip(filas[i], filas[r])]
        r += 1
    return r


class SupresionJerarquicaTests(SimpleTestCase):
    def test_ejemplo_de_la_revision(self):
        """Fabry=2 no se despeja restando Gaucher y ASMD al grupo."""
        esfingo = ("Lisosomales", "Esfingolipidosis")
        nodos = {("Lisosomales",): [35], esfingo: [10], ("Lisosomales", "Glucogenosis"): [5],
                 ("Lisosomales", "Muco"): [20], (*esfingo, "Fabry"): [2], (*esfingo, "Gaucher"): [8],
                 (*esfingo, "ASMD"): [0], ("Lisosomales", "Glucogenosis", "Pompe"): [5],
                 ("Lisosomales", "Muco", "MPS"): [20]}
        ocultas, retener = proteger_jerarquia(nodos)
        self.assertFalse(retener)
        self.assertEqual([ocultas[(*esfingo, n)][0] for n in ("Fabry", "Gaucher", "ASMD")], [True, True, False])

    def test_ningun_valor_oculto_se_puede_despejar_del_arbol(self):
        """Con valores al azar: ningún nodo oculto es combinación lineal de los publicados (total incluido)."""
        azar = random.Random(7)
        for caso in range(300):
            hojas = {}
            for p in range(azar.randint(1, 3)):
                for h in range(azar.randint(1, 3)):
                    for n in range(azar.randint(1, 3)):
                        hojas[(f"r{p}", f"p{h}", f"c{n}")] = azar.choice([0, 1, 2, 4, 5, 6, 9, 20])
            caminos = sorted({h[:i] for h in hojas for i in (1, 2, 3)})
            vector = {cam: [1 if h[:len(cam)] == cam else 0 for h in hojas] for cam in [(), *caminos]}
            valor = {cam: sum(v for v, m in zip(hojas.values(), vector[cam]) if m) for cam in vector}
            ocultas, retener = proteger_jerarquia({cam: [valor[cam]] for cam in caminos})
            if retener:
                continue
            visibles = [vector[cam] for cam in caminos if not ocultas[cam][0]] + [vector[()]]
            base = _rango(visibles)
            for cam in caminos:
                if ocultas[cam][0]:
                    with self.subTest(caso=caso, camino=cam):
                        self.assertGreater(_rango(visibles + [vector[cam]]), base)

    def test_periodos_ningun_miembro_queda_con_un_solo_periodo_oculto(self):
        ocultas, retener = proteger_jerarquia({("a",): [2, 8, 9], ("b",): [7, 6, 9]})
        self.assertFalse(retener)
        for camino in (("a",), ("b",)):
            self.assertNotEqual(sum(ocultas[camino]), 1)

    def assertNoDespejable(self, filas):
        """Comprobación independiente: con lo publicado (celdas visibles, totales del rango de la vista sin tiempo y
        totales por período), ningún valor oculto de 1 a 4 es combinación lineal."""
        nodos = {camino: list(fila) for camino, fila in filas.items()}
        periodos = len(next(iter(nodos.values())))
        ocultas, retener = proteger_jerarquia(nodos)
        fijas, retener_fijas = proteger_jerarquia({c: [sum(f)] for c, f in nodos.items()})
        hojas = [c for c in nodos if not any(o != c and o[:len(c)] == c for o in nodos)]

        def vector(camino, j=None):
            return [1 if h[:len(camino)] == camino and (j is None or k == j) else 0
                    for h in hojas for k in range(periodos)]

        publicados = [vector((), j) for j in range(periodos)]
        if not retener_fijas:
            publicados += [vector(c) for c in nodos if not fijas[c][0]]
        if not retener:
            publicados += [vector(c, j) for c in nodos for j in range(periodos) if not ocultas[c][j]]
        base = _rango(publicados)
        totales_publicos = [vector((), j) for j in range(periodos)]
        secretos = [(c, j) for c in nodos for j in range(periodos) if 0 < nodos[c][j] < 5]
        secretos += [(c, None) for c in nodos if 0 < sum(nodos[c]) < 5]
        for camino, j in secretos:
            # Con todo retenido solo queda el total: lo que se deduce de él no depende de la supresión.
            if retener and _rango(totales_publicos + [vector(camino, j)]) == _rango(totales_publicos):
                continue
            with self.subTest(camino=camino, periodo=j, filas=filas):
                self.assertGreater(_rango(publicados + [vector(camino, j)]), base)

    def test_miembro_unico_de_arriba_no_publica_un_subconjunto_chico(self):
        """En un subconjunto (Pompe urgente, positivos) el total no se publica: el nivel superior no puede mostrarlo."""
        for nodos in ({("region",): [3], ("region", "a"): [1], ("region", "b"): [2]},
                      {("familia",): [3], ("familia", "Fabry"): [1], ("familia", "Pompe"): [2]},
                      {("familia",): [3, 9], ("familia", "Fabry"): [1, 4], ("familia", "Pompe"): [2, 5]}):
            with self.subTest(nodos=nodos):
                ocultas, retener = proteger_jerarquia(nodos)
                for camino, fila in nodos.items():
                    for j, valor in enumerate(fila):
                        if 0 < valor < 5:
                            self.assertTrue(retener or ocultas[camino][j])

    def test_serie_no_se_cruza_con_la_vista_sin_tiempo(self):
        self.assertNoDespejable({("A",): [1, 1], ("X",): [8, 8], ("B",): [6, 20], ("C",): [20, 6]})
        self.assertNoDespejable({("A",): [1, 1, 10, 10], ("B",): [1, 1, 10, 10], ("E",): [10, 1, 1, 10],
                                 ("C",): [10, 10, 1, 1], ("D",): [10, 10, 1, 1]})

    def test_periodos_al_azar_no_son_despejables(self):
        azar = random.Random(11)
        for _ in range(150):
            periodos = azar.randint(2, 4)
            hojas = {(f"p{p}", f"c{n}"): [azar.choice([0, 1, 2, 4, 6, 9, 20]) for _ in range(periodos)]
                     for p in range(azar.randint(1, 3)) for n in range(azar.randint(1, 3))}
            padres = {(p,): [sum(v) for v in zip(*(f for h, f in hojas.items() if h[0] == p))]
                      for p, _ in hojas}
            self.assertNoDespejable({**padres, **hojas})

    def test_periodo_invalido_es_422_y_no_500(self):
        for campo, texto in (("anio", "abc"), ("clave_semestre", "abc"), ("clave_mes", "xx 2026")):
            with self.subTest(campo=campo), self.assertRaises(DatosInvalidos):
                clave_tiempo(campo, texto)


class UbicacionDelPacienteTests(TestCase):
    def test_usa_el_centro_del_primer_turno_no_cancelado(self):
        estudio = crear_estudio(E.CREADO, medico=usuario("m0"), paciente_usuario=usuario("p0", "Paciente"))
        provincia = Provincia.objects.create(nombre="Córdoba")
        centros = [CentroDeExtraccion.objects.create(nombre=n, ubicacion=n, id_provincia=provincia)
                   for n in ("Cancelado", "Primero", "Segundo")]
        for dia, (centro, cancelado) in enumerate(zip(centros, (True, False, False)), start=1):
            Turno.objects.create(id_estudio=estudio, id_centro_de_extraccion=centro, cancelado=cancelado,
                                 fecha_hora=datetime(2026, 11, dia, 9, tzinfo=timezone.utc))
        cargar()
        self.assertEqual(dw.HechoPaciente.objects.get().centro.nombre, "Primero")


class VistasProtegidasTests(TestCase):
    def setUp(self):
        self.director = usuario("dir", DIRECTOR)
        self.c = Client()
        self.c.force_login(self.director)
        medico = usuario("m0")
        for i in range(8):
            crear_estudio(E.CREADO, medico=medico, paciente_usuario=usuario(f"p{i}", "Paciente"))
        cargar()

    def _tarjeta(self, **datos):
        base = {"titulo": "T", "medida": "estudios_solicitados", "visual": "numero"}
        r = self.c.post("/api/metricas/tarjetas", data={**base, **datos}, content_type="application/json")
        self.assertIn(r.status_code, (200, 201), r.content)
        return r.json()

    def test_tarjeta_filtrada_por_patologia_no_se_desglosa(self):
        dw.DimPatologia.objects.update_or_create(
            id_patologia=999, defaults={"nombre": "Pompe", "grupo": "Glucogenosis", "familia": "Lisosomales"})
        t = self._tarjeta(filtro_dimension="patologia", filtro_valor="Pompe")
        self.assertEqual(t["indicador"]["jerarquias"], [])
        self.assertEqual(self.c.get(f"/api/metricas/tarjetas/{t['id_tarjeta']}/desglose").status_code, 404)

    def test_tarjeta_filtrada_por_provincia_no_se_abre_por_patologia(self):
        provincia = dw.DimCentro.objects.create(id_centro=999, nombre="Centro X", provincia="Córdoba",
                                                region="Pampeana").provincia
        t = self._tarjeta(filtro_dimension="provincia", filtro_valor=provincia)
        self.assertNotIn("patologia", [j["valor"] for j in t["indicador"]["jerarquias"]])
        url = f"/api/metricas/tarjetas/{t['id_tarjeta']}/desglose?jerarquia=patologia"
        self.assertEqual(self.c.get(url).status_code, 422)

    def test_permisos_de_los_endpoints_de_navegacion(self):
        tarjeta = self._tarjeta()["id_tarjeta"]
        urls = ("/api/metricas/graficos/estudios.por_estado", "/api/metricas/indicadores/estudios.altas/desglose",
                f"/api/metricas/tarjetas/{tarjeta}", f"/api/metricas/tarjetas/{tarjeta}/desglose")
        anonimo, administrativo, otro = Client(), Client(), Client()
        administrativo.force_login(usuario("adm", ADMINISTRATIVO))
        otro.force_login(usuario("dir2", DIRECTOR))
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(anonimo.get(url).status_code, 401)
                self.assertEqual(administrativo.get(url).status_code, 403)
                if "tarjetas" in url:
                    self.assertEqual(otro.get(url).status_code, 404)

    def test_filtro_de_periodo_invalido_422(self):
        r = self.c.get("/api/metricas/indicadores/estudios.altas/desglose?jerarquia=tiempo&nivel_cat=mes"
                       "&filtro=anio:abc")
        self.assertEqual(r.status_code, 422, r.content)

    def test_clic_en_sin_dato_encuentra_los_casos(self):
        url = "/api/metricas/graficos/estudios.por_estado?jerarquia=geografia"
        provincia = self.c.get(f"{url}&nivel_cat=centro&filtro=region:Sin dato").json()
        self.assertGreater(sum(f["cantidad"] or 0 for f in provincia["datos"]), 0)
