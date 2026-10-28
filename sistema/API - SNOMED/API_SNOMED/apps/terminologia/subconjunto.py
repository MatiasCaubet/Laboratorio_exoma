"""
CUR-05: subconjunto de trabajo de síntomas (docs/DECISIONES.md).

La cátedra permitió trabajar con unos 1000–1500 síntomas para que el procesamiento sea liviano.
El subconjunto se elige SOLO entre los síntomas que ya ofrecen CUR-01 y CUR-02: nunca agrega un
concepto que la curaduría excluye (RN14). SNOMED no trae frecuencia de uso, así que se combinan,
en este orden:

1. Siempre incluidos: la lista cerrada CUR-02 y los destinos del glosario coloquial (SEM-02).
2. Semillas: síntomas generales de consulta (lista del agente, a validar por el Gerente médico).
3. Relleno por familias: los descendientes ofrecibles de los obligatorios (p. ej. los tipos de
   dolor o de convulsión), de más a menos descendientes propios por «es un» inferido.
   Desempatan la menor profundidad, el término más corto y el SCTID (determinista). Si las
   familias no alcanzan, se completa con el resto en el mismo orden.

Por qué familias y no el orden global por descendientes: medido sobre la release 20260820, el
orden global traía agrupadores («signo», «problema»), capacidades conservadas («se comunica») y
contexto («edad avanzada») y superaba el tope de CUR-04 (≈ 16,7 % en una muestra de 300).
"""
import csv
from pathlib import Path

from . import curaduria

VERSION = "CUR-05 v1"
MAXIMO_POR_DEFECTO = 1500
GLOSARIO = Path(__file__).parent / "glosario" / "coloquiales.tsv"

# Lista del agente (2026-10-28), a validar por el Gerente médico. Son síntomas generales de
# consulta que deben estar aunque tengan pocos descendientes. Si alguno deja de ser ofrecible,
# la importación se aborta (como CUR-02): un SCTID mal tipeado no pasa en silencio.
# Algunos síntomas frecuentes no figuran porque CUR-01 no los ofrece en esta release (SNOMED los
# tipifica como trastorno, p. ej. «vómito»); se usó el concepto ofrecible más cercano.
SEMILLAS = {
    "386661006": "fiebre",
    "25064002": "cefalea",
    "49727002": "tos",
    "267036007": "disnea",
    "422587007": "náuseas",
    "249497008": "síntoma de vómito",
    "62315008": "diarrea",
    "14760008": "estreñimiento",
    "21522001": "dolor abdominal",
    "41931001": "distensión abdominal",
    "404640003": "mareo",
    "399153001": "vértigo",
    "84229001": "fatiga",
    "79915001": "fatigabilidad",
    "13791008": "astenia",
    "367391008": "malestar general",
    "26544005": "debilidad muscular",
    "1137501002": "debilidad muscular generalizada",
    "29857009": "dolor de pecho",
    "80313002": "palpitaciones",
    "3424008": "taquicardia",
    "48867003": "bradicardia",
    "271594007": "síncope",
    "91175000": "convulsión",
    "91019004": "parestesia",
    "247398009": "dolor neuropático",
    "22253000": "dolor",
    "68962001": "mialgia",
    "12584003": "dolor óseo",
    "279039007": "lumbalgia",
    "161891005": "dolor de espalda",
    "84445001": "rigidez articular",
    "271587009": "rigidez",
    "55300003": "calambre",
    "26079004": "temblor",
    "20262006": "ataxia",
    "22325002": "marcha anormal",
    "267038008": "edema",
    "65124004": "tumefacción",
    "18165001": "ictericia",
    "418290006": "prurito",
    "302227002": "equimosis",
    "3415004": "cianosis",
    "398979000": "tez pálida",
    "43724002": "escalofríos",
    "52613005": "sudoración excesiva",
    "262285001": "peso disminuido",
    "248342006": "bajo peso",
    "79890006": "pérdida del apetito",
    "288939007": "dificultad para tragar",
    "162397003": "dolor de garganta",
    "56018004": "sibilancias",
    "66857006": "hemoptisis",
    "271782001": "somnolencia",
    "40917007": "confusión",
    "48694002": "ansiedad",
    "55929007": "sentimiento de irritabilidad",
    "444951002": "lactante irritable",
    "111516008": "imagen visual borrosa",
    "103276001": "audición disminuida",
    "60862001": "acúfenos",
    "34436003": "hematuria",
    "49650001": "disuria",
    "28442001": "poliuria",
}


def destinos_del_glosario(ruta=None):
    """SCTID a los que apunta alguna expresión del glosario coloquial."""
    # GLOSARIO se lee al llamar, no como valor por defecto (que se fija al definir la función).
    ruta = ruta or GLOSARIO
    if not ruta.exists():
        return set()
    with ruta.open(encoding="utf-8", newline="") as archivo:
        return {fila["sctid"] for fila in csv.DictReader(archivo, delimiter="\t")}


def obligatorios():
    """Los que entran siempre, antes del relleno: CUR-02, glosario y semillas."""
    return set(curaduria.MANIFESTACIONES_LISOSOMALES) | destinos_del_glosario() | set(SEMILLAS)


def profundidades(grafo, raiz=curaduria.HALLAZGO_CLINICO):
    """Distancia mínima por «es un» desde la raíz (recorrido a lo ancho)."""
    distancia, nivel = {raiz: 0}, [raiz]
    while nivel:
        siguiente = []
        for padre in nivel:
            for hijo in grafo.hijos.get(padre, ()):
                if hijo not in distancia:
                    distancia[hijo] = distancia[padre] + 1
                    siguiente.append(hijo)
        nivel = siguiente
    return distancia


def elegir(grafo, sintomas, terminos, maximo):
    """
    Devuelve el subconjunto (un set de SCTID) de `sintomas`, que son los ofrecibles por CUR-01 y
    CUR-02. `terminos` es el término preferido de cada síntoma (desempate). `maximo` 0 = todos.
    Lanza ValueError si un obligatorio no es ofrecible o si los obligatorios no entran.
    """
    fijos = obligatorios()
    no_ofrecibles = sorted(fijos - set(sintomas))
    if no_ofrecibles:
        raise ValueError(f"Semillas o destinos del glosario que no son síntomas ofrecibles: {no_ofrecibles}")
    if not maximo or maximo >= len(sintomas):
        return set(sintomas)
    if len(fijos) > maximo:
        raise ValueError(f"El máximo ({maximo}) es menor que los síntomas obligatorios ({len(fijos)})")

    distancia = profundidades(grafo)
    ofrecibles = set(sintomas)

    def orden(sctid):
        descendientes = len(grafo.descendientes(sctid) & ofrecibles)
        termino = terminos.get(sctid, "")
        return (-descendientes, distancia.get(sctid, float("inf")), len(termino), sctid)

    familias = set()
    for sctid in fijos:
        familias |= grafo.descendientes(sctid)
    familias = (familias & ofrecibles) - fijos
    relleno = sorted(familias, key=orden) + sorted(ofrecibles - fijos - familias, key=orden)
    return fijos | set(relleno[: maximo - len(fijos)])
