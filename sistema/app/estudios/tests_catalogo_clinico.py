"""Tests de la carga inicial del catálogo clínico (fase 06, feature 4).

Los SCTID y términos de este archivo son **ficticios** (datos de prueba, sin significado clínico): el catálogo real lo
aporta el equipo médico y nunca se inventa en el código.
"""
import json
import tempfile
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase

from config.errores import ConflictoDeDominio, DatosInvalidos, ErrorDeDominio, IntegracionNoDisponible

from . import catalogo_clinico
from .estados import TipoSintoma
from .models import Patologia, SeAsocia, SeCaracteriza, Sintoma
from .services import _CODIGOS_APIGEN, _normalizar_patologia, _registrar_genes_en_catalogo, validar_catalogo_clinico

CARDINAL, SECUNDARIO = TipoSintoma.CARDINAL, TipoSintoma.SECUNDARIO

# Catálogo ficticio que "devuelve" el SNOMED falso.
SNOMED_FICTICIO = {
    "900000001": "Síntoma de prueba A",
    "900000002": "Síntoma de prueba B",
    "900000003": "Síntoma de prueba C",
    "900000004": "Síntoma de prueba D",
}


def sintoma(sctid, tipo):
    return {"sctid": sctid, "termino_preferido": SNOMED_FICTICIO[sctid], "tipo": tipo}


def patologia(nombre, *sintomas):
    return {"nombre": nombre, "sintomas": list(sintomas)}


def archivo(*patologias):
    return {"patologias": list(patologias)}


class SnomedFalso:
    """Cliente SNOMED de prueba: busca por contenido en el término y cuenta las consultas."""

    def __init__(self, catalogo=None):
        self.catalogo = SNOMED_FICTICIO if catalogo is None else catalogo
        self.consultas = []

    def buscar_sintomas(self, consulta, limite):
        self.consultas.append(consulta)
        resultados = [SimpleNamespace(sctid=s, termino_preferido=t) for s, t in self.catalogo.items()
                      if consulta.casefold() in t.casefold()]
        return SimpleNamespace(publicacion="publicacion-ficticia", resultados=resultados)


class SnomedCaido:
    def buscar_sintomas(self, consulta, limite):
        raise IntegracionNoDisponible("SNOMED caído", servicio="snomed")


class SnomedProhibido:
    """Falla si se lo consulta: prueba que no se llama a SNOMED."""

    def buscar_sintomas(self, consulta, limite):
        raise AssertionError("No debía consultarse a SNOMED.")


class CatalogoBase(TestCase):
    def setUp(self):
        # Las Patologías salen de la semilla real (D-01), no se crean a mano.
        call_command("cargar_datos_iniciales", stdout=StringIO())
        self.fabry = Patologia.objects.get(nombre="Fabry")
        self.pompe = Patologia.objects.get(nombre="Pompe")

    def tipos(self, pat):
        return dict(SeCaracteriza.objects.filter(id_patologia=pat).values_list("id_sintoma_id", "tipo"))

    def cargar(self, datos, **kwargs):
        kwargs.setdefault("cliente_snomed", SnomedFalso())
        return catalogo_clinico.cargar_catalogo_clinico(datos, **kwargs)


class CargaDelCatalogoTests(CatalogoBase):
    def test_carga_sintomas_y_tipos_confirmados_por_snomed(self):
        resultado = self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL),
                                                  sintoma("900000002", SECUNDARIO),
                                                  sintoma("900000003", SECUNDARIO))))
        self.assertEqual(self.tipos(self.fabry), {"900000001": CARDINAL, "900000002": SECUNDARIO,
                                                  "900000003": SECUNDARIO})
        self.assertEqual(resultado.acciones[0].accion, catalogo_clinico.ACCION_CREAR)
        self.assertEqual(resultado.acciones[0].sintomas_nuevos, 3)
        # P-33: se guarda lo que SNOMED confirma, incluida su publicación.
        self.assertEqual(Sintoma.objects.get(pk="900000001").publicacion, "publicacion-ficticia")

    def test_segunda_corrida_no_cambia_nada_ni_consulta_a_snomed(self):
        datos = archivo(patologia("Fabry", sintoma("900000001", CARDINAL), sintoma("900000002", SECUNDARIO)))
        self.cargar(datos)
        segundo = SnomedFalso()
        resultado = self.cargar(datos, cliente_snomed=segundo)
        self.assertEqual(resultado.acciones[0].accion, catalogo_clinico.ACCION_SIN_CAMBIOS)
        self.assertEqual(segundo.consultas, [])
        self.assertEqual(SeCaracteriza.objects.filter(id_patologia=self.fabry).count(), 2)

    def test_solo_confirma_en_snomed_los_sintomas_que_faltan(self):
        Sintoma.objects.create(sctid="900000001", termino_preferido="Síntoma de prueba A")
        snomed = SnomedFalso()
        self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL), sintoma("900000002", SECUNDARIO))),
                    cliente_snomed=snomed)
        self.assertEqual(snomed.consultas, ["Síntoma de prueba B"])

    def test_un_sintoma_existente_nunca_se_modifica_y_se_advierte(self):
        Sintoma.objects.create(sctid="900000001", termino_preferido="Término local distinto", publicacion="p0")
        resultado = self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))))
        local = Sintoma.objects.get(pk="900000001")
        self.assertEqual((local.termino_preferido, local.publicacion), ("Término local distinto", "p0"))
        self.assertTrue(any("ya existe con otro término" in t for t in resultado.advertencias))

    def test_varias_patologias_pueden_compartir_un_sintoma(self):
        self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL), sintoma("900000002", SECUNDARIO)),
                            patologia("Pompe", sintoma("900000003", CARDINAL), sintoma("900000002", SECUNDARIO))))
        self.assertEqual(set(self.tipos(self.fabry)), {"900000001", "900000002"})
        self.assertEqual(set(self.tipos(self.pompe)), {"900000003", "900000002"})

    def test_el_nombre_de_la_patologia_no_distingue_mayusculas(self):
        self.cargar(archivo(patologia("fabry", sintoma("900000001", CARDINAL))))
        self.assertEqual(set(self.tipos(self.fabry)), {"900000001"})

    def test_el_tipo_no_distingue_mayusculas(self):
        datos = archivo(patologia("Fabry", {"sctid": "900000001", "termino_preferido": "Síntoma de prueba A",
                                            "tipo": CARDINAL.upper()}))
        self.cargar(datos)
        self.assertEqual(self.tipos(self.fabry), {"900000001": CARDINAL})


class ErroresDeCargaTests(CatalogoBase):
    def test_snomed_que_no_confirma_el_sintoma_falla_y_no_deja_nada(self):
        with self.assertRaises(ErrorDeDominio):
            self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))),
                        cliente_snomed=SnomedFalso(catalogo={}))
        self.assertFalse(SeCaracteriza.objects.exists())
        self.assertFalse(Sintoma.objects.exists())

    def test_snomed_caido_503_no_escribe_ninguna_relacion(self):
        with self.assertRaises(IntegracionNoDisponible):
            self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))), cliente_snomed=SnomedCaido())
        self.assertFalse(SeCaracteriza.objects.exists())

    def test_patologia_no_sembrada_pide_sembrarla_antes(self):
        with self.assertRaisesMessage(ErrorDeDominio, "cargar_datos_iniciales"):
            self.cargar(archivo(patologia("Inexistente", sintoma("900000001", CARDINAL))))

    def test_patologia_duplicada_en_la_base_es_ambigua(self):
        Patologia.objects.create(nombre="FABRY")
        with self.assertRaisesMessage(ErrorDeDominio, "ambiguo"):
            self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))))

    def test_catalogo_distinto_ya_cargado_es_conflicto_y_no_se_toca_nada(self):
        self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))))
        with self.assertRaises(ConflictoDeDominio):
            # Pompe es nueva y Fabry cambia: ninguna de las dos se modifica (todo o nada).
            self.cargar(archivo(patologia("Pompe", sintoma("900000003", CARDINAL)),
                                patologia("Fabry", sintoma("900000002", CARDINAL))))
        self.assertEqual(self.tipos(self.fabry), {"900000001": CARDINAL})
        self.assertEqual(self.tipos(self.pompe), {})

    def test_reemplazar_sustituye_el_catalogo_vigente(self):
        self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL), sintoma("900000002", SECUNDARIO))))
        resultado = self.cargar(archivo(patologia("Fabry", sintoma("900000003", CARDINAL))), reemplazar=True)
        self.assertEqual(self.tipos(self.fabry), {"900000003": CARDINAL})
        self.assertEqual(resultado.acciones[0].accion, catalogo_clinico.ACCION_REEMPLAZAR)
        self.assertTrue(any("se reemplaza" in t for t in resultado.advertencias))

    def test_dry_run_no_consulta_a_snomed_ni_escribe(self):
        resultado = self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))), dry_run=True,
                                cliente_snomed=SnomedProhibido())
        self.assertTrue(resultado.simulacion)
        self.assertEqual(resultado.acciones[0].accion, catalogo_clinico.ACCION_CREAR)
        self.assertFalse(SeCaracteriza.objects.exists())
        self.assertFalse(Sintoma.objects.exists())

    def test_dry_run_igual_detecta_los_conflictos(self):
        self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))))
        with self.assertRaises(ConflictoDeDominio):
            self.cargar(archivo(patologia("Fabry", sintoma("900000002", CARDINAL))), dry_run=True)

    def test_carga_concurrente_que_choca_con_la_base_es_409_y_no_deja_nada(self):
        # Simula la carrera: la restricción de base rechaza lo que aparece entre el plan y la carga.
        with patch.object(SeCaracteriza.objects, "bulk_create", side_effect=IntegrityError("simulado")):
            with self.assertRaises(ConflictoDeDominio):
                self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))))
        self.assertFalse(SeCaracteriza.objects.exists())


class SinConfirmarSnomedTests(CatalogoBase):
    def test_carga_desde_el_archivo_sin_consultar_a_snomed_y_sin_publicacion(self):
        resultado = self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))),
                                confirmar_snomed=False, cliente_snomed=SnomedProhibido())
        local = Sintoma.objects.get(pk="900000001")
        self.assertEqual((local.termino_preferido, local.publicacion), ("Síntoma de prueba A", None))
        self.assertFalse(resultado.confirmado_en_snomed)
        self.assertEqual(self.tipos(self.fabry), {"900000001": CARDINAL})


class CardinalesTests(CatalogoBase):
    """Ajuste 19 (O11, O18, S08 I3), decisión del usuario del 2026-12-02: a lo sumo un Cardinal por Patología."""

    def test_dos_cardinales_se_rechazan_y_no_se_carga_nada(self):
        with self.assertRaisesMessage(DatosInvalidos, "a lo sumo un Síntoma Cardinal"):
            self.cargar(archivo(patologia("Pompe", sintoma("900000003", CARDINAL)),
                                patologia("Fabry", sintoma("900000001", CARDINAL), sintoma("900000002", CARDINAL))))
        self.assertFalse(SeCaracteriza.objects.exists())

    def test_sin_cardinal_se_carga_con_advertencia(self):
        resultado = self.cargar(archivo(patologia("Fabry", sintoma("900000001", SECUNDARIO),
                                                  sintoma("900000002", SECUNDARIO))))
        self.assertEqual(set(self.tipos(self.fabry).values()), {SECUNDARIO})
        self.assertTrue(any("sin Síntoma Cardinal" in t for t in resultado.advertencias))

    def test_la_base_tambien_rechaza_un_segundo_cardinal(self):
        self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))))
        Sintoma.objects.create(sctid="900000002", termino_preferido="Síntoma de prueba B")
        with self.assertRaises(IntegrityError), transaction.atomic():
            SeCaracteriza.objects.create(id_patologia=self.fabry, id_sintoma_id="900000002", tipo=CARDINAL)

    def test_el_catalogo_cargado_no_habilita_por_si_solo_validar_catalogo_clinico(self):
        """Los Genes obligatorios los registra el alta del Paciente con Apigen (D-30), no esta carga."""
        self.cargar(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))))
        with self.assertRaises(ErrorDeDominio):
            validar_catalogo_clinico(self.fabry.pk)
        _registrar_genes_en_catalogo(self.fabry, ["GLA"])
        self.assertTrue(SeAsocia.objects.filter(id_patologia=self.fabry).exists())
        validar_catalogo_clinico(self.fabry.pk)  # no lanza


class ValidacionDelArchivoTests(CatalogoBase):
    def test_estructura_y_valores_invalidos_son_422_y_no_escriben(self):
        valido = sintoma("900000001", CARDINAL)
        casos = {
            "no es un objeto": [],
            "claves de más": {"patologias": [], "otra": 1},
            "sin patologías": {"patologias": []},
            "patología con claves de más": archivo({**patologia("Fabry", valido), "x": 1}),
            "nombre vacío": archivo(patologia("  ", valido)),
            "patología repetida": archivo(patologia("Fabry", valido), patologia("FABRY", valido)),
            "sin síntomas": archivo(patologia("Fabry")),
            "síntoma con claves de más": archivo(patologia("Fabry", {**valido, "x": 1})),
            "sctid numérico": archivo(patologia("Fabry", {**valido, "sctid": 900000001})),
            "sctid con letras": archivo(patologia("Fabry", {**valido, "sctid": "90A"})),
            "sctid demasiado largo": archivo(patologia("Fabry", {**valido, "sctid": "9" * 51})),
            "término corto": archivo(patologia("Fabry", {**valido, "termino_preferido": "ab"})),
            "término no es texto": archivo(patologia("Fabry", {**valido, "termino_preferido": 5})),
            "tipo inválido": archivo(patologia("Fabry", {**valido, "tipo": "Principal"})),
            "tipo no es texto": archivo(patologia("Fabry", {**valido, "tipo": None})),
            "sctid repetido en la patología": archivo(patologia("Fabry", valido, {**valido, "tipo": SECUNDARIO})),
            "mismo sctid con términos distintos": archivo(
                patologia("Fabry", valido),
                patologia("Pompe", {**valido, "termino_preferido": "Otro término"})),
        }
        for descripcion, datos in casos.items():
            with self.subTest(descripcion), self.assertRaises(DatosInvalidos):
                self.cargar(datos, cliente_snomed=SnomedProhibido())
        self.assertFalse(SeCaracteriza.objects.exists())
        self.assertFalse(Sintoma.objects.exists())

    def test_archivo_inexistente_o_con_json_roto(self):
        with tempfile.TemporaryDirectory() as carpeta:
            roto = Path(carpeta) / "roto.json"
            roto.write_text("{no es json", encoding="utf-8")
            for ruta in (roto, Path(carpeta) / "no_existe.json"):
                with self.subTest(ruta.name), self.assertRaises(DatosInvalidos):
                    catalogo_clinico.leer_archivo(ruta)


class ComandoTests(CatalogoBase):
    def _correr(self, datos, *opciones):
        salida = StringIO()
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "catalogo.json"
            ruta.write_text(json.dumps(datos), encoding="utf-8")
            call_command("cargar_catalogo_clinico", str(ruta), *opciones, stdout=salida)
        return salida.getvalue()

    def test_carga_sin_confirmar_snomed_e_informa_por_patologia(self):
        texto = self._correr(archivo(patologia("Fabry", sintoma("900000001", CARDINAL),
                                               sintoma("900000002", SECUNDARIO))), "--sin-confirmar-snomed")
        self.assertIn("Fabry: cargada (2 síntomas, 2 nuevos en el catálogo).", texto)
        self.assertIn("sin confirmar en SNOMED", texto)
        self.assertEqual(set(self.tipos(self.fabry)), {"900000001", "900000002"})

    def test_es_idempotente(self):
        datos = archivo(patologia("Fabry", sintoma("900000001", CARDINAL)))
        self._correr(datos, "--sin-confirmar-snomed")
        self.assertIn("Fabry: sin cambios", self._correr(datos, "--sin-confirmar-snomed"))

    def test_dry_run_no_escribe(self):
        texto = self._correr(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))), "--dry-run")
        self.assertIn("Fabry: se cargaría", texto)
        self.assertFalse(SeCaracteriza.objects.exists())

    def test_archivo_ilegible_es_command_error(self):
        with self.assertRaisesMessage(CommandError, "No se pudo leer el archivo JSON"):
            call_command("cargar_catalogo_clinico", "/ruta/que/no/existe.json", stdout=StringIO())

    def test_catalogo_distinto_ya_cargado_es_command_error_y_no_se_modifica(self):
        self._correr(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))), "--sin-confirmar-snomed")
        with self.assertRaisesMessage(CommandError, "Ya tienen un catálogo clínico distinto: Fabry"):
            self._correr(archivo(patologia("Fabry", sintoma("900000002", CARDINAL))), "--sin-confirmar-snomed")
        self.assertEqual(self.tipos(self.fabry), {"900000001": CARDINAL})

    def test_reemplazar_por_comando(self):
        self._correr(archivo(patologia("Fabry", sintoma("900000001", CARDINAL))), "--sin-confirmar-snomed")
        texto = self._correr(archivo(patologia("Fabry", sintoma("900000002", CARDINAL))),
                             "--sin-confirmar-snomed", "--reemplazar")
        self.assertIn("Fabry: reemplazada", texto)
        self.assertEqual(self.tipos(self.fabry), {"900000002": CARDINAL})


class ContratoConLosMapeosDeLaSemillaTests(CatalogoBase):
    """Las Patologías sembradas (D-01) deben coincidir con los dos mapeos por nombre que ya existen.

    - CDSS: `pacientes.services._patologia_local` relaciona el código del CDSS con `Patologia.nombre` (feature 3).
    - Apigen: `estudios.services._CODIGOS_APIGEN` relaciona `Patologia.nombre` con el código de Apigen (D-30).
    Si alguien renombra una Patología sembrada, estos tests fallan antes de que el alta de Paciente deje de funcionar.
    CT: se asume que el CDSS real usa los mismos códigos que Apigen (FABRY, POMPE, MPS1, GAUCHER, ASMD); el stub y el
    alias `mps1` de la feature 3 lo respaldan, pero GenLab P04/P17 sigue abierto.
    """

    CODIGOS = {"Fabry": "FABRY", "Pompe": "POMPE", "Mucopolisacaridosis I": "MPS1", "Gaucher": "GAUCHER",
               "ASMD": "ASMD"}

    def test_las_cinco_patologias_de_d01_estan_sembradas(self):
        self.assertEqual(set(Patologia.objects.values_list("nombre", flat=True)), set(self.CODIGOS))

    def test_cada_patologia_sembrada_se_relaciona_con_el_codigo_del_cdss(self):
        from pacientes.services import _normalizar, _patologia_local

        catalogo = [(p, _normalizar(p.nombre)) for p in Patologia.objects.all()]
        for nombre, codigo in self.CODIGOS.items():
            with self.subTest(codigo):
                encontrada = _patologia_local(SimpleNamespace(codigo=codigo, nombre=None), catalogo)
                self.assertIsNotNone(encontrada)
                self.assertEqual(encontrada.nombre, nombre)

    def test_el_nombre_que_informa_el_stub_del_cdss_tambien_se_relaciona(self):
        from pacientes.services import _normalizar, _patologia_local

        catalogo = [(p, _normalizar(p.nombre)) for p in Patologia.objects.all()]
        encontrada = _patologia_local(SimpleNamespace(codigo="FABRY", nombre="Enfermedad de Fabry"), catalogo)
        self.assertEqual(encontrada.nombre, "Fabry")

    def test_cada_patologia_sembrada_tiene_su_codigo_de_apigen(self):
        for nombre, codigo in self.CODIGOS.items():
            with self.subTest(nombre):
                self.assertEqual(_CODIGOS_APIGEN[_normalizar_patologia(nombre)], codigo)
