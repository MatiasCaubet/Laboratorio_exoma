from django.test import TestCase
from django.utils import timezone
from ..models import Concepto, Descripcion, MiembroDeRefsetDeIdioma, ClasificacionDeSintoma
from ..normalizacion import normalizar
from ..services.capa1_exacta import buscar_directa

REFSET = "450828004"
ACEPT_PREF = "900000000000548007"
ACEPT_ACEP = "900000000000549004"
TIPO_FSN = "900000000000003001"
TIPO_SIN = "900000000000013009"


def _concepto(sctid="1000001", activo=True):
    return Concepto.objects.create(
        sctid=sctid,
        fecha_efectiva="2026-01-01",
        activo=activo,
        modulo="1000000",
        estado_de_definicion="900000000000073002",
    )


def _descripcion(concepto, sctid_desc, termino, activa=True, tipo=TIPO_SIN):
    return Descripcion.objects.create(
        sctid_descripcion=sctid_desc,
        concepto=concepto,
        fecha_efectiva="2026-01-01",
        activa=activa,
        modulo="1000000",
        codigo_de_idioma="es",
        tipo=tipo,
        termino=termino,
        sensibilidad_a_mayusculas="900000000000448004",
    )


def _miembro(descripcion, refset=REFSET, activo=True, aceptabilidad=ACEPT_PREF):
    import uuid
    return MiembroDeRefsetDeIdioma.objects.create(
        uuid=uuid.uuid4(),
        descripcion=descripcion,
        fecha_efectiva="2026-01-01",
        activo=activo,
        modulo="1000000",
        refset=refset,
        aceptabilidad=aceptabilidad,
    )


def _clasificacion(concepto, estado="aprobado"):
    from datetime import timedelta
    now = timezone.now()
    fecha_registro = now - timedelta(minutes=1)
    fecha_validacion = now if estado != "pendiente" else None
    obj = ClasificacionDeSintoma.objects.create(
        concepto=concepto,
        estado_de_habilitacion=estado,
        criterio_de_seleccion="test",
        fecha_de_registro=fecha_registro,
        fecha_de_validacion=fecha_validacion,
    )
    return obj


class BusquedaDirectaTest(TestCase):
    def test_exacta_varios_conceptos(self):
        c1 = _concepto("1000001")
        d1 = _descripcion(c1, "2000001", "Fiebre")
        _miembro(d1)
        _clasificacion(c1)

        c2 = _concepto("1000002")
        d2 = _descripcion(c2, "2000002", "Fiebre alta")
        _miembro(d2)
        _clasificacion(c2)

        res = buscar_directa(normalizar("fiebre"), REFSET, 10)
        self.assertTrue(any(r.sctid == "1000001" for r in res))
        self.assertEqual(res[0].metodo, "directa_exacta")

    def test_prefijo_autocompletar(self):
        c = _concepto("1000010")
        d = _descripcion(c, "2000010", "Fiebre")
        _miembro(d)
        _clasificacion(c)
        res = buscar_directa(normalizar("fie"), REFSET, 10)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].metodo, "directa_prefijo")
        self.assertEqual(res[0].sctid, "1000010")

    def test_un_concepto_varias_descripciones_una_sola_vez(self):
        c = _concepto("1000020")
        d1 = _descripcion(c, "2000021", "Dolor")
        d2 = _descripcion(c, "2000022", "Dolor intenso")
        _miembro(d1)
        _miembro(d2)
        _clasificacion(c)
        res = buscar_directa(normalizar("dolor"), REFSET, 10)
        sctids = [r.sctid for r in res]
        self.assertEqual(sctids.count("1000020"), 1)

    def test_excluye_fsn(self):
        c = _concepto("1000030")
        d = _descripcion(c, "2000030", "Fiebre (hallazgo)", tipo=TIPO_FSN)
        _miembro(d)
        _clasificacion(c)
        res = buscar_directa(normalizar("fiebre"), REFSET, 10)
        self.assertFalse(any(r.sctid == "1000030" for r in res))

    def test_excluye_concepto_inactivo(self):
        c = _concepto("1000040", activo=False)
        d = _descripcion(c, "2000040", "Tos")
        _miembro(d)
        _clasificacion(c)
        res = buscar_directa(normalizar("tos"), REFSET, 10)
        self.assertFalse(any(r.sctid == "1000040" for r in res))

    def test_excluye_clasificacion_rechazada(self):
        c = _concepto("1000050")
        d = _descripcion(c, "2000050", "Náusea")
        _miembro(d)
        _clasificacion(c, estado="rechazado")
        res = buscar_directa(normalizar("náusea"), REFSET, 10)
        self.assertFalse(any(r.sctid == "1000050" for r in res))

    def test_excluye_miembro_inactivo(self):
        c = _concepto("1000060")
        d = _descripcion(c, "2000060", "Vómito")
        _miembro(d, activo=False)
        _clasificacion(c)
        res = buscar_directa(normalizar("vómito"), REFSET, 10)
        self.assertFalse(any(r.sctid == "1000060" for r in res))

    def test_no_mezcla_refset(self):
        c = _concepto("1000070")
        d = _descripcion(c, "2000070", "Cefalea")
        _miembro(d, refset="999999999")
        _clasificacion(c)
        res = buscar_directa(normalizar("cefalea"), REFSET, 10)
        self.assertFalse(any(r.sctid == "1000070" for r in res))

    def test_conserva_ñ(self):
        c = _concepto("1000080")
        d = _descripcion(c, "2000080", "Niño")
        _miembro(d)
        _clasificacion(c)
        res = buscar_directa(normalizar("niño"), REFSET, 10)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].sctid, "1000080")

    def test_comodines_escapados(self):
        c = _concepto("1000090")
        d = _descripcion(c, "2000090", "Tos % aguda")
        _miembro(d)
        _clasificacion(c)
        # La consulta incluye % literal; debe ser escapada y no actuar como comodín
        res = buscar_directa(normalizar("tos % aguda"), REFSET, 10)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].sctid, "1000090")

    def test_normalizar_consistente_con_columna(self):
        textos = ["Fiebre", "Niño", "Árbol", "Dolor de cabeza", "Tos % aguda"]
        c = _concepto("1000100")
        _clasificacion(c)
        for i, t in enumerate(textos, start=1):
            d = _descripcion(c, f"20001{i}", t)
            _miembro(d)
        # Verifica normalización Python vs columna generada
        for d in Descripcion.objects.filter(concepto=c):
            self.assertEqual(normalizar(d.termino), d.termino_normalizado)

    def test_termino_coincidente_determinista_con_prioridad_preferida(self):
        c = _concepto("1000200")
        _clasificacion(c)
        # Descripción preferida que coincide
        d_pref = _descripcion(c, "2000201", "Dolor abdominal")
        _miembro(d_pref, aceptabilidad=ACEPT_PREF)
        # Descripción aceptable que también coincide con la misma consulta
        d_acep = _descripcion(c, "2000202", "Dolor abdominal")
        _miembro(d_acep, aceptabilidad=ACEPT_ACEP)
        # Otra descripción aceptable diferente
        d_otro = _descripcion(c, "2000203", "Dolor abdominal agudo")
        _miembro(d_otro, aceptabilidad=ACEPT_ACEP)
        res = buscar_directa(normalizar("dolor abdominal"), REFSET, 10)
        self.assertEqual(len(res), 1)
        # Debe elegirse la descripción con aceptabilidad preferida
        self.assertEqual(res[0].sctid, "1000200")
        self.assertEqual(res[0].termino_coincidente, "Dolor abdominal")
        # Determinismo: repetir búsqueda devuelve mismo termino_coincidente
        res2 = buscar_directa(normalizar("dolor abdominal"), REFSET, 10)
        self.assertEqual(res[0].termino_coincidente, res2[0].termino_coincidente)

    def test_exacta_corta_y_no_mezcla_prefijos(self):
        c1 = _concepto("1000001")
        _miembro(_descripcion(c1, "2000001", "Fiebre"))
        _clasificacion(c1)
        c2 = _concepto("1000002")
        _miembro(_descripcion(c2, "2000002", "Fiebre alta"))
        _clasificacion(c2)
        res = buscar_directa(normalizar("fiebre"), REFSET, 10)
        self.assertEqual([(r.sctid, r.metodo) for r in res], [("1000001", "directa_exacta")])

    def test_prefijo_corto_no_busca(self):
        c = _concepto("1000003")
        _miembro(_descripcion(c, "2000003", "Fiebre"))
        _clasificacion(c)
        self.assertEqual(buscar_directa(normalizar("fi"), REFSET, 10), [])
    def test_exacta_varios_conceptos_mismo_termino(self):
        for sctid, desc in (("1000301", "2000301"), ("1000302", "2000302")):
            c = _concepto(sctid)
            _miembro(_descripcion(c, desc, "Mareo"))
            _clasificacion(c)
        res = buscar_directa("mareo", REFSET, 10)
        self.assertEqual({r.sctid for r in res}, {"1000301", "1000302"})
        self.assertTrue(all(r.metodo == "directa_exacta" for r in res))

    def test_sinonimo_coincide_pero_se_muestra_el_preferido(self):
        c = _concepto("1000303")
        _miembro(_descripcion(c, "2000303", "Fiebre"))
        _miembro(_descripcion(c, "2000304", "Pirexia"), aceptabilidad=ACEPT_ACEP)
        _clasificacion(c)
        res = buscar_directa("pirexia", REFSET, 10)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].termino_preferido, "Fiebre")
        self.assertEqual(res[0].termino_coincidente, "Pirexia")