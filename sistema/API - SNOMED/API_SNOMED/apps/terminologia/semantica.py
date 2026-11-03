"""
Capa semántica, parte offline (SEM-01, SEM-02): glosario coloquial y vectores de los síntomas.

La parte online (vector de la consulta y coseno) está en la Edge Function `terminologia`.
Regla de oro: los dos lados usan el MISMO modelo (E5 small con vocabulario recortado al
castellano, q8, prefijo "query: ", mean pooling y largo 1). Si cambia el modelo, se reindexa.
"""
import csv
from dataclasses import dataclass
from pathlib import Path

from django.db import connection, transaction

from .models import ExpresionColoquial, TextoIndexado
from .subconjunto import GLOSARIO

PREFIJO = "query: "  # E5 en tarea simétrica: el mismo prefijo en la consulta y en los textos


class ErrorDeGlosario(Exception):
    pass


# --- Glosario coloquial ------------------------------------------------------------------------

def leer_glosario(ruta=None):
    with Path(ruta or GLOSARIO).open(encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter="\t"))


def cargar_glosario(refset, ruta=None):
    """
    Reemplaza el glosario en la base (una transacción). Cada expresión tiene que apuntar a un
    síntoma ofrecible, y su `termino_esperado` tiene que ser el preferido de ese SCTID: esa
    columna redundante detecta un SCTID con un dígito cambiado que existe y es otro síntoma.
    """
    filas = leer_glosario(ruta)
    with connection.cursor() as cur:
        cur.execute(
            "SELECT s.sctid, s.termino_preferido, c.id FROM sintomas_disponibles(%s) s"
            " JOIN concepto c ON c.sctid = s.sctid",
            [refset],
        )
        ofrecibles = {sctid: (preferido, id_concepto) for sctid, preferido, id_concepto in cur.fetchall()}

    errores, nuevas = [], []
    for numero, fila in enumerate(filas, start=2):  # la 1 es el encabezado
        dato = ofrecibles.get(fila["sctid"])
        if dato is None:
            errores.append(f"línea {numero}: {fila['sctid']} no es un síntoma ofrecible")
        elif dato[0] != fila["termino_esperado"]:
            errores.append(f"línea {numero}: {fila['sctid']} es «{dato[0]}», no «{fila['termino_esperado']}»")
        else:
            nuevas.append(
                ExpresionColoquial(
                    concepto_id=dato[1],
                    expresion=fila["expresion"],
                    fuente=fila["fuente"],
                    estado=fila["estado"],
                    nota=fila.get("nota") or "",
                )
            )
    if errores:
        raise ErrorDeGlosario("El glosario tiene errores:\n  " + "\n  ".join(errores))
    with transaction.atomic():
        ExpresionColoquial.objects.all().delete()
        ExpresionColoquial.objects.bulk_create(nuevas)
    return len(nuevas)


# --- Corpus del recorte del modelo -------------------------------------------------------------

def corpus_del_modelo(seleccion, criterios, refset):
    """
    Descripciones del corpus con que se recortó el vocabulario del modelo (SEM-01): las activas,
    sin FSN y con miembro activo en el refset, de los síntomas curados que tienen término
    preferido. Es lo que ofrecía `sintomas_disponibles()` con el conjunto completo (CUR-01 + CUR-02,
    sin el subconjunto CUR-05), leído de la release y no de la base.
    Devuelve filas (sctid, sctid_descripcion, termino, termino_preferido) ordenadas.
    """
    from .importacion import terminos_preferidos
    from .models import TIPO_FSN

    preferidos = terminos_preferidos(seleccion.descripciones, seleccion.miembros, refset)
    con_miembro = {fila[5] for fila in seleccion.miembros if fila[4] == refset and fila[2] == "1"}
    return sorted(
        (fila[4], fila[0], fila[7], preferidos[fila[4]])
        for fila in seleccion.descripciones
        if fila[4] in criterios and fila[4] in preferidos
        and fila[2] == "1" and fila[6] != TIPO_FSN and fila[0] in con_miembro
    )


# --- Vectores ----------------------------------------------------------------------------------

@dataclass
class Texto:
    id_concepto: int
    id_descripcion: int | None
    texto: str
    origen: str


def textos_a_indexar(refset):
    """Descripciones elegibles (como en la capa 1) y expresiones coloquiales de síntomas ofrecibles."""
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT c.id, d.id, d.termino
              FROM sintomas_disponibles(%s) e
              JOIN concepto c ON c.sctid = e.sctid
              JOIN descripcion d ON d.id_concepto = c.id AND d.activa AND NOT d.es_fsn
              JOIN miembro_de_refset_de_idioma m ON m.id_descripcion = d.id AND m.refset = %s AND m.activo
                                                AND m.aceptabilidad IN ('900000000000548007', '900000000000549004')
             ORDER BY c.id, d.id
            """,
            [refset, refset],
        )
        textos = [Texto(c, d, t, TextoIndexado.Origen.SNOMED) for c, d, t in cur.fetchall()]
        cur.execute(
            """
            SELECT ec.id_concepto, ec.expresion
              FROM expresion_coloquial ec
              JOIN concepto c ON c.id = ec.id_concepto
              JOIN sintomas_disponibles(%s) e ON e.sctid = c.sctid
             ORDER BY ec.id
            """,
            [refset],
        )
        textos += [Texto(c, None, t, TextoIndexado.Origen.COLOQUIAL) for c, t in cur.fetchall()]
    return textos


def indexar(codificador, nombre_modelo, refset, lote=64):
    """
    Calcula el vector de cada texto y reemplaza los del modelo en una transacción.
    `codificador.encode(lista de str)` devuelve una matriz float32 con filas de largo 1.
    """
    textos = textos_a_indexar(refset)
    filas = []
    for inicio in range(0, len(textos), lote):
        bloque = textos[inicio:inicio + lote]
        vectores = codificador.encode([PREFIJO + t.texto for t in bloque])
        for texto, vector in zip(bloque, vectores):
            filas.append(
                TextoIndexado(
                    concepto_id=texto.id_concepto,
                    descripcion_id=texto.id_descripcion,
                    texto=texto.texto,
                    origen=texto.origen,
                    modelo=nombre_modelo,
                    vector=vector.astype("<f4").tobytes(),
                )
            )
    with transaction.atomic():
        TextoIndexado.objects.filter(modelo=nombre_modelo).delete()
        TextoIndexado.objects.bulk_create(filas, batch_size=500)
    return filas


class CodificadorOnnx:
    """
    El modelo recortado (onnx/model_quantized.onnx u otra variante + tokenizer.json) con ONNX Runtime en Python.
    Hace lo mismo que transformers.js en la Edge Function: tokeniza con el mismo tokenizer,
    promedia el último estado oculto sobre los tokens reales (mean pooling) y normaliza.
    """

    def __init__(self, directorio, archivo_onnx="onnx/model_quantized.onnx"):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self._np = np
        directorio = Path(directorio)
        self.tokenizer = Tokenizer.from_file(str(directorio / "tokenizer.json"))
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id("<pad>"), pad_token="<pad>")
        self.tokenizer.enable_truncation(max_length=512)
        self.sesion = ort.InferenceSession(str(directorio / archivo_onnx), providers=["CPUExecutionProvider"])

    def encode(self, textos):
        np = self._np
        codificados = self.tokenizer.encode_batch(textos)
        ids = np.array([c.ids for c in codificados], dtype=np.int64)
        mascara = np.array([c.attention_mask for c in codificados], dtype=np.int64)
        oculto = self.sesion.run(None, {"input_ids": ids, "attention_mask": mascara})[0].astype(np.float32)
        peso = mascara[:, :, None].astype(np.float32)
        promedio = (oculto * peso).sum(axis=1) / peso.sum(axis=1)
        return promedio / np.linalg.norm(promedio, axis=1, keepdims=True)
