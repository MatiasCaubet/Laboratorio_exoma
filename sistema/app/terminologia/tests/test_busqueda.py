from datetime import date
from terminologia.normalizacion import normalizar
from terminologia.models import TerminologyRelease, Concept, Description
from terminologia.services import buscar_terminos


def test_normalizar():
    assert normalizar("Miocardio Periférico") == "miocardio periferico"
    assert normalizar("Cáncer de pulmón") == "cancer de pulmon"
    assert normalizar("  múltiples   espacios  ") == "multiples espacios"
    assert normalizar("Término, con: puntuación!") == "termino con puntuacion"


def test_busqueda_paginacion_y_etapas(django_db_setup, django_db_blocker):
    # Crear datos mínimos
    release = TerminologyRelease.objects.create(
        name="test", effective_date=date.today(), source="test", is_published=True
    )
    concepto1 = Concept.objects.create(
        release=release,
        sctid="123456",
        effective_time=date.today(),
        active=True,
        module_id="900000000000207008",
        definition_status_id="900000000000548008",
    )
    concepto2 = Concept.objects.create(
        release=release,
        sctid="789012",
        effective_time=date.today(),
        active=True,
        module_id="900000000000207008",
        definition_status_id="900000000000548008",
    )
    Description.objects.create(
        release=release,
        description_id="d1",
        concept=concepto1,
        effective_time=date.today(),
        active=True,
        module_id="900000000000207008",
        language_code="es",
        type_id="900000000000013009",
        term="Infarto de miocardio",
        term_normalized=normalizar("Infarto de miocardio"),
        case_significance_id="900000000000448009",
    )
    Description.objects.create(
        release=release,
        description_id="d2",
        concept=concepto2,
        effective_time=date.today(),
        active=True,
        module_id="900000000000207008",
        language_code="es",
        type_id="900000000000013009",
        term="Infarto miocardico",
        term_normalized=normalizar("Infarto miocardico"),
        case_significance_id="900000000000448009",
    )

    # Etapa 1: coincidencia exacta
    res = buscar_terminos("infarto de miocardio", release_id=release.id, pagina=1, tamano=10)
    assert res["total"] >= 1
    assert res["resultados"][0]["etapa"] == 1
    assert res["resultados"][0]["sctid"] == "123456"

    # Paginación
    res_pag = buscar_terminos("infarto", release_id=release.id, pagina=1, tamano=1)
    assert len(res_pag["resultados"]) == 1
    assert res_pag["pagina"] == 1
    assert res_pag["tamano"] == 1

    # Sin duplicados por concepto
    res_all = buscar_terminos("infarto", release_id=release.id, pagina=1, tamano=10)
    sctids = [r["sctid"] for r in res_all["resultados"]]
    assert len(sctids) == len(set(sctids))
