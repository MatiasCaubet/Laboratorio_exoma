"""
Curaduría de síntomas CUR-01 y CUR-02 (docs/DECISIONES.md).

Criterios del equipo, reproducibles sobre cualquier release RF2. Se apoyan en la noción de
Síntoma del LEL (O17: «manifestación clínica registrada para un Paciente… terminología provista
por SNOMED») y en la organización de SNOMED CT. No son una validación clínica individual.

CUR-01 (regla general). Un concepto es síntoma si:
1. está activo;
2. desciende («es un» inferido, activo) de 404684003 |hallazgo clínico|;
3. no desciende de 64572001 |enfermedad (trastorno)| ni de ninguna SUBJERARQUIAS_EXCLUIDAS
   (basta un camino: en polijerarquía, una rama excluida excluye) y no está en
   EXCLUSIONES_PUNTUALES;
4. no tiene relaciones de atributo inferidas activas hacia trastornos, sustancias, productos,
   medicamentos u organismos (ATRIBUTOS_EXCLUIDOS);
5. su FSN preferido en el refset de idioma termina en «(hallazgo)», no nombra una enfermedad,
   trastorno, infección, organismo, fármaco, sustancia, síndrome, tumor, prueba o puntaje
   (TEXTO_EXCLUIDO), no describe un hallazgo normal o neutro, una capacidad conservada, el contexto
   o la muerte (NO_MANIFESTACION) y no es un agrupador de navegación (AGRUPADOR).

CUR-02 (lista cerrada). Manifestaciones de las cinco patologías lisosomales (D-01) que CUR-01
excluye, casi siempre porque SNOMED las tipifica como «(trastorno)». Nunca incluye las
patologías en sí. Lista del equipo, a validar por el Gerente médico (LEL O18, O19).
"""
import re
from collections import defaultdict
from dataclasses import dataclass, field

from .models import ACEPTABILIDAD_PREFERIDA, TIPO_ES_UN, TIPO_FSN

VERSION = "CUR-01 v1"
VERSION_LISTA = "CUR-02 v1"

HALLAZGO_CLINICO = "404684003"
ENFERMEDAD = "64572001"
CARACTERISTICA_INFERIDA = "900000000000011006"

# Subjerarquías de 404684003 que no son manifestaciones clínicas del paciente, o que SNOMED
# tipifica como hallazgo pero describen enfermedades, medicamentos o resultados de pruebas.
SUBJERARQUIAS_EXCLUIDAS = {
    # Contexto, gestión y atención
    "127325009": "hallazgo relacionado con un procedimiento",
    "307824009": "estados administrativos",
    "108329005": "hallazgo en el contexto social",
    "250869005": "equipamiento-hallazgo",
    "1156072000": "hallazgo sobre dispositivo",
    "1281820001": "hallazgo relacionado con nivel de riesgo",
    "105729006": "patrón de percepción y de manejo de la salud",
    "870752006": "hallazgo relacionado con conocimientos sobre la salud",
    "386673006": "cumple con el tratamiento (adherencia)",
    "41829006": "dieta",
    "248982007": "hallazgo relacionado con el embarazo, parto y puerperio",
    "106112009": "hallazgo fetal",
    "420109006": "clasificación de heridas quirúrgicas de los CDC",
    "879862001": "perforación del cuerpo (piercing)",
    "371339004": "hallazgo en restos humanos",
    "440091008": "hallazgo relacionado con la donación de sangre, órganos o tejidos",
    "116149007": "porcentaje de discapacidad (puntaje de evaluación)",
    "225577002": "hallazgo de estoma (ostomía quirúrgica)",
    "302083008": "puntaje de Apgar",
    "405533003": "resultado de incidente adverso",
    "65367001": "clase de víctima (maltrato)",
    "409029008": "hallazgo relacionado con el proceso de muerte",
    # Resultados de pruebas
    "118240005": "hallazgo mediante un método (resultados de pruebas)",
    "195675009": "aquinesia cardíaca (hallazgo de ecocardiografía)",
    "366238008": "susceptibilidad a las caries (medición odontológica)",
    # Enfermedades
    "395557000": "tumor - hallazgo (estadificación y anatomía patológica de neoplasias)",
    "371314008": "hallazgo de condición de la enfermedad (estado o control de una enfermedad)",
    "105499002": "convalecencia",
    "39104002": "afección (estados genéricos de enfermedad, como terminal o similar a la gripe)",
    "29679002": "portador de un trastorno",
    "1371143000": "clasificación GOLD de EPOC, grado 1",
    "1371144006": "clasificación GOLD de EPOC, grado 2",
    "1371145007": "clasificación GOLD de EPOC, grado 3",
    "1371146008": "clasificación GOLD de EPOC, grado 4",
    "371915000": "enfermedad difusa de la arteria coronaria",
    "51178009": "síndrome de muerte súbita del lactante",
    "422840005": "lesión tumoral cerebral",
    # Medicamentos y sustancias
    "420134006": "propensión a experimentar reacciones adversas (alergias e intolerancias)",
    "473010000": "estado de hipersensibilidad",
    "309298003": "hallazgo relacionado con tratamiento farmacológico",
    "69449002": "acción de un fármaco",
    "102475006": "hallazgo en la reacción del paciente (respuesta a fármacos y terapias)",
    "79899007": "interacción farmacológica",
    "424017009": "hallazgo relacionado con la actividad enzimática (inducción e inhibición por fármacos)",
    "73395004": "respuesta a la inmunización (vacunas)",
    "250763003": "hallazgo relacionado con agente anestésico",
    "365980008": "hallazgo relacionado con el consumo y la exposición al tabaco",
    "228273003": "hallazgo relacionado con la conducta de consumo de alcohol",
    "228366006": "hallazgo relacionado con la conducta derivada del abuso de sustancias",
    "32709003": "adicción",
    "5401000175106": "obtiene medicamentos de múltiples farmacias",
}

# Conceptos agrupadores que se excluyen sin sus descendientes, porque estos sí son síntomas.
EXCLUSIONES_PUNTUALES = {
    "105721009": "problema y/o enfermedad general (agrupa también síntomas como aura o pesadez)",
    "871840004": "episodio de depresión (episodio de un trastorno del ánimo; se conservan los síntomas depresivos)",
}

# Un hallazgo con una relación de atributo hacia estas jerarquías referencia una enfermedad,
# un medicamento o un agente infeccioso (p. ej. «cefalea debida a neoplasia»).
ATRIBUTOS_EXCLUIDOS = {
    "trastorno (síntoma debido a o asociado con una enfermedad)": [ENFERMEDAD],
    "sustancia, producto o medicamento": ["105590001", "373873005", "410942007"],
    "organismo (infección, colonización o portador)": ["410607006"],
}

ETIQUETA_HALLAZGO = "(hallazgo)"

# Reglas textuales sobre el FSN preferido, aplicadas a todos los candidatos de CUR-01 (no a la
# lista cerrada CUR-02, que es la excepción decidida).
# TEXTO_EXCLUIDO: el FSN nombra una enfermedad o un trastorno, una infección o un organismo, un
# fármaco, una medicación o una sustancia (incluidas vitaminas e ingesta), un síndrome, un tumor o
# una lesión ocupante, un embarazo, una prueba, un puntaje o una escala de anestesia.
TEXTO_EXCLUIDO = re.compile(
    r"enfermedad|trastorno|(?<!\bno )infecci|intoxicaci|envenenamiento|sobredosis|f[áa]rmaco|farmacol"
    r"|medicament|droga|vacun|antibi[óo]tic|c[áa]ncer|neoplas|carcinom|\btumor\b|\bvih\b"
    r"|virus|bacteri|gusano|par[áa]sit|helmint|larva|piojo|[áa]caro|diverticulosis|ocupante"
    r"|s[íi]ndrome|alcohol|tabaco|puntaje|rango de referencia|embarazo"
    r"|medicaci|analg[ée]sic|anest[ée]sic|anestesist|cormack|opioide|opi[áa]ceo|insulina|vitamina"
    r"|\bingesta\b|\bprueba\b",
    re.IGNORECASE,
)

# NO_MANIFESTACION: el FSN describe un hallazgo normal o neutro («reflejo rotuliano normal»,
# «diente presente», «articulación estable», «nervio intacto», «pelvis simétrica», «vía aérea
# permeable»), una capacidad conservada («capaz de…»), el cumplimiento de una indicación o un
# criterio («cumple…»), la lateralidad, cómo se halló a la persona o un estado de muerte. Un
# síntoma es una anormalidad. Se conservan las incapacidades («incapaz de…», «dificultad para…»),
# la asimetría, lo no permeable y los temores o pensamientos sobre la muerte.
NO_MANIFESTACION = re.compile(
    r"\bnormal(es|mente)?\b|^capaz de|\bpresentes?\b|\bestables?\b|\bintact[oa]s?\b"
    r"|(?<!a)sim[ée]tric|(?<!a)simetr[íi]a|(?<!\bno )\bpermeables?\b|^cumple\b|lateralidad"
    r"|^hallad[oa]\b|^muert[eo]\b|muerte del tronco|^fallecid",
    re.IGNORECASE,
)

# Signos patológicos cuyo FSN dice «presente»: NO_MANIFESTACION no los excluye. Los reflejos
# primitivos son normales en el lactante pero patológicos después; el nistagmo es siempre anormal.
SIGNOS_PRESENTES_CONSERVADOS = {
    "307699005": "nistagmo presente",
    "299741008": "reflejo de Moro presente (reflejo primitivo)",
    "299756004": "reflejo de succión presente (reflejo primitivo)",
    "299765006": "reflejo de prensión plantar presente (reflejo primitivo)",
    "299798001": "reflejo de prensión palmar presente (reflejo primitivo)",
}

# Conceptos agrupadores de navegación de SNOMED («hallazgo relacionado con…», «… - hallazgo»,
# «síntoma: …»): ordenan la jerarquía pero no describen una manifestación concreta.
AGRUPADOR = re.compile(r"^hallazgo\b|\s-\shallazgo\b|^s[íi]ntoma:", re.IGNORECASE)

# CUR-02: manifestaciones de las cinco patologías (D-01) que CUR-01 excluye.
# SCTID → (término, patologías). Verificados activos en la release 20260820.
MANIFESTACIONES_LISOSOMALES = {
    "16294009": ("esplenomegalia", "Gaucher, ASMD, Mucopolisacaridosis I"),
    "80515008": ("hepatomegalia", "Gaucher, ASMD, Mucopolisacaridosis I, Pompe"),
    "36760000": ("hepatoesplenomegalia", "Gaucher, ASMD, Mucopolisacaridosis I"),
    "302215000": ("trastorno trombocitopénico (trombocitopenia)", "Gaucher, ASMD"),
    "271737000": ("anemia", "Gaucher, ASMD"),
    "127034005": ("pancitopenia", "Gaucher, ASMD"),
    "312894000": ("osteopenia", "Gaucher, ASMD"),
    "397758007": ("necrosis avascular ósea", "Gaucher"),
    "268029009": ("fractura patológica", "Gaucher"),
    "233703007": ("enfermedad pulmonar intersticial", "ASMD"),
    "55822004": ("hiperlipidemia", "ASMD"),
    "64634000": ("opacidad corneal", "Fabry, Mucopolisacaridosis I"),
    "45004005": ("hipohidrosis", "Fabry"),
    "39659002": ("anhidrosis", "Fabry"),
    "254788004": ("angioqueratoma cutáneo", "Fabry"),
    "29738008": ("proteinuria", "Fabry"),
    "698247007": ("arritmia cardíaca", "Fabry"),
    "85898001": ("miocardiopatía", "Fabry, Pompe"),
    "233873004": ("miocardiopatía hipertrófica", "Fabry, Pompe"),
    "55827005": ("hipertrofia ventricular izquierda", "Fabry, Pompe"),
    "8186001": ("cardiomegalia", "Pompe"),
    "25273001": ("agrandamiento de la lengua (macroglosia)", "Pompe, Mucopolisacaridosis I"),
    "205294008": ("hipotonía neonatal", "Pompe"),
    "409623005": ("insuficiencia respiratoria", "Pompe"),
    "73430006": ("apnea del sueño", "Pompe, Mucopolisacaridosis I"),
    "430099007": ("retraso en el desarrollo de la motricidad gruesa", "Pompe, Mucopolisacaridosis I"),
    "442168001": ("retraso del desarrollo físico", "Mucopolisacaridosis I"),
    "425805004": ("retraso del desarrollo cognitivo", "Mucopolisacaridosis I"),
    "254069004": ("disostosis múltiple", "Mucopolisacaridosis I"),
    "396347007": ("hernia umbilical", "Mucopolisacaridosis I"),
    "396232000": ("hernia inguinal", "Mucopolisacaridosis I"),
    "230745008": ("hidrocefalia", "Mucopolisacaridosis I"),
    "368009": ("valvulopatía", "Mucopolisacaridosis I, Fabry"),
    "57406009": ("síndrome del túnel carpiano", "Mucopolisacaridosis I"),
}

# Conceptos auxiliares que se cargan sin ser síntomas: la raíz de la jerarquía (destino de
# las relaciones «es un» de primer nivel) y el tipo de relación «es un».
AUXILIARES = {HALLAZGO_CLINICO, TIPO_ES_UN}


@dataclass
class Grafo:
    hijos: dict = field(default_factory=lambda: defaultdict(set))
    destinos_de_atributos: dict = field(default_factory=lambda: defaultdict(set))

    def descendientes(self, raiz):
        encontrados, pendientes = set(), [raiz]
        while pendientes:
            for hijo in self.hijos.get(pendientes.pop(), ()):
                if hijo not in encontrados:
                    encontrados.add(hijo)
                    pendientes.append(hijo)
        return encontrados


def construir_grafo(filas_relacion):
    """Grafo de relaciones inferidas activas: «es un» (padre → hijos) y destinos de atributos."""
    grafo = Grafo()
    for fila in filas_relacion:
        if fila[2] != "1" or fila[8] != CARACTERISTICA_INFERIDA:
            continue
        origen, destino, tipo = fila[4], fila[5], fila[7]
        if tipo == TIPO_ES_UN:
            grafo.hijos[destino].add(origen)
        else:
            grafo.destinos_de_atributos[origen].add(destino)
    return grafo


@dataclass
class Informe:
    candidatos: int = 0
    excluidos: dict = field(default_factory=dict)
    lista_cerrada: int = 0
    # CUR-05 (subconjunto.py): conjunto completo antes del recorte, para exportarlo.
    sintomas_completos: dict = field(default_factory=dict)
    terminos: dict = field(default_factory=dict)
    fuera_del_subconjunto: set = field(default_factory=set)


def candidatos(grafo, activos, informe):
    """CUR-01, condiciones 1 a 4 (todo lo que no requiere leer descripciones)."""
    hallazgos = grafo.descendientes(HALLAZGO_CLINICO) & activos
    informe.candidatos = len(hallazgos)

    restantes = set(hallazgos)
    excluir = {ENFERMEDAD: "enfermedad (trastorno)", **SUBJERARQUIAS_EXCLUIDAS}
    for raiz, motivo in excluir.items():
        rama = (grafo.descendientes(raiz) | {raiz}) & restantes
        informe.excluidos[f"{raiz} {motivo}"] = len(rama)
        restantes -= rama
    for sctid, motivo in EXCLUSIONES_PUNTUALES.items():
        informe.excluidos[f"{sctid} {motivo} (solo el concepto)"] = int(sctid in restantes)
        restantes.discard(sctid)

    for categoria, raices in ATRIBUTOS_EXCLUIDOS.items():
        prohibidos = set(raices)
        for raiz in raices:
            prohibidos |= grafo.descendientes(raiz)
        con_atributo = {
            concepto
            for concepto in restantes
            if grafo.destinos_de_atributos.get(concepto, set()) & prohibidos
        }
        informe.excluidos[f"atributo hacia {categoria}"] = len(con_atributo)
        restantes -= con_atributo
    return restantes


def fsn_preferidos(descripciones, miembros, refset):
    """SCTID de concepto → término del FSN activo y preferido en el refset."""
    preferidas = {
        fila[5]
        for fila in miembros
        if fila[4] == refset and fila[2] == "1" and fila[6] == ACEPTABILIDAD_PREFERIDA
    }
    return {
        fila[4]: fila[7]
        for fila in descripciones
        if fila[2] == "1" and fila[6] == TIPO_FSN and fila[0] in preferidas
    }


def filtrar_por_fsn(conceptos, fsn, informe):
    """CUR-01, condición 5: etiqueta «(hallazgo)» y regla textual."""
    con_etiqueta = {c for c in conceptos if fsn.get(c, "").rstrip().endswith(ETIQUETA_HALLAZGO)}
    informe.excluidos["FSN sin etiqueta «(hallazgo)» en el refset"] = len(conceptos) - len(con_etiqueta)
    sin_texto = {c for c in con_etiqueta if not TEXTO_EXCLUIDO.search(fsn[c])}
    informe.excluidos[
        "FSN que nombra enfermedad, trastorno, infección, organismo, fármaco, sustancia, síndrome, "
        "tumor, prueba o puntaje"
    ] = len(con_etiqueta) - len(sin_texto)
    curados = {
        c for c in sin_texto if c in SIGNOS_PRESENTES_CONSERVADOS or not NO_MANIFESTACION.search(fsn[c])
    }
    informe.excluidos[
        "FSN que describe un hallazgo normal o neutro, una capacidad conservada, el contexto o la muerte"
    ] = len(sin_texto) - len(curados)
    concretos = {c for c in curados if not AGRUPADOR.search(fsn[c])}
    informe.excluidos["agrupador de navegación («hallazgo relacionado con…», «… - hallazgo»)"] = (
        len(curados) - len(concretos)
    )
    return concretos


def lista_cerrada(grafo, activos, fsn, curados, informe):
    """CUR-02: devuelve los SCTID de la lista que no entraron por CUR-01 y los inválidos."""
    hallazgos = grafo.descendientes(HALLAZGO_CLINICO)
    invalidos = [
        sctid
        for sctid in MANIFESTACIONES_LISOSOMALES
        if sctid not in activos or sctid not in hallazgos or sctid not in fsn
    ]
    agregados = set(MANIFESTACIONES_LISOSOMALES) - curados
    informe.lista_cerrada = len(agregados)
    return agregados, invalidos
