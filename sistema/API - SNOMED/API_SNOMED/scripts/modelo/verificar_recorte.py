"""
Verifica la calidad del modelo recortado contra E5 small completo (sentence-transformers, fp32).

1. Tokens: los textos del corpus se tokenizan con las mismas piezas.
2. Vectores: coseno entre el vector del modelo completo y el del recortado (fp32, q8 y fp16).
   Se prueban consultas que NO están en el corpus y una muestra del corpus.
3. Ranking: el primer resultado de 15 consultas, con el índice completo y con el recortado.
   Es la comparación de SEM-01: 10 de 15 con q8 y 15 de 15 con fp16 (2026-10-28).

Uso (desde API_SNOMED/, después de recortar_vocabulario.py):
    python scripts/modelo/verificar_recorte.py
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from sentence_transformers import SentenceTransformer
from tokenizers import Tokenizer

sys.stdout.reconfigure(encoding="utf-8")

RAIZ = Path(__file__).resolve().parents[2]  # API_SNOMED/: las salidas quedan en data/, que no se versiona
MODELO = "intfloat/multilingual-e5-small"
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"  # la misma que recortar_vocabulario.py
PREFIJO = "query: "

CONSULTAS = [
    "me falta el aire", "hormigueo en las manos", "mucha temperatura", "anda con chuchos",
    "le duele mucho la panza", "se le duermen los pies", "el nene está muy blandito",
    "dolor de cabeza fuerte", "orina con espuma", "se cansa rápido", "fiebre", "sin fiebre",
    "tiene la panza hinchada", "se ahoga cuando camina", "le cuesta tragar",
]


class Recortado:
    def __init__(self, destino: Path, archivo_onnx: str):
        self.tokenizer = Tokenizer.from_file(str(destino / "tokenizer.json"))
        self.sesion = ort.InferenceSession(str(destino / "onnx" / archivo_onnx), providers=["CPUExecutionProvider"])

    def encode(self, textos: list[str]) -> np.ndarray:
        salida = []
        for texto in textos:  # de a uno: sin padding, igual que una consulta en la Edge Function
            ids = np.array([self.tokenizer.encode(texto).ids], dtype=np.int64)
            mascara = np.ones_like(ids)
            oculto = self.sesion.run(None, {"input_ids": ids, "attention_mask": mascara})[0]
            vector = oculto[0].astype(np.float32).mean(axis=0)  # mean pooling, como en transformers.js
            salida.append(vector / np.linalg.norm(vector))
        return np.array(salida, dtype=np.float32)


def top_conceptos(puntajes: np.ndarray, preferidos: list[str], k: int = 5) -> list[str]:
    salida = []
    for i in np.argsort(-puntajes):
        if preferidos[i] not in salida:
            salida.append(preferidos[i])
        if len(salida) == k:
            break
    return salida


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--corpus", type=Path, default=RAIZ / "data/modelo/corpus_descripciones.tsv")
    parser.add_argument("--destino", type=Path, default=RAIZ / "data/modelo_recortado")
    args = parser.parse_args()

    completo = SentenceTransformer(MODELO, revision=REVISION)
    variantes = {nombre: Recortado(args.destino, archivo) for nombre, archivo in
                 (("fp32", "model.onnx"), ("q8", "model_quantized.onnx"), ("fp16", "model_fp16.onnx"))}
    fp32 = variantes["fp32"]

    # 1. Tokens: mismas piezas en el corpus SNOMED.
    with args.corpus.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo, delimiter="\t"))
    textos = [PREFIJO + f["termino"] for f in filas]
    distintos = sum(
        completo.tokenizer.convert_ids_to_tokens(completo.tokenizer(t)["input_ids"])
        != fp32.tokenizer.encode(t).tokens
        for t in textos
    )
    print(f"1. Tokens: {distintos} de {len(textos)} descripciones con piezas distintas")
    fuera = [c for c in CONSULTAS if "<unk>" in fp32.tokenizer.encode(PREFIJO + c).tokens]
    print(f"   Consultas con <unk>: {fuera or 'ninguna'}")

    # 2. Vectores.
    muestra = [PREFIJO + c for c in CONSULTAS] + textos[:: max(1, len(textos) // 200)]
    referencia = completo.encode(muestra, normalize_embeddings=True)
    for nombre, modelo in variantes.items():
        cosenos = (referencia * modelo.encode(muestra)).sum(axis=1)
        print(f"2. Coseno completo vs recortado {nombre}: mínimo {cosenos.min():.4f}, medio {cosenos.mean():.4f}")

    # 3. Ranking con el índice completo de sentence-transformers vs. cada variante recortada.
    preferidos = [f["termino_preferido"] for f in filas]
    indice_completo = completo.encode(textos, normalize_embeddings=True, batch_size=128)
    for nombre in ("q8", "fp16"):
        modelo = variantes[nombre]
        indice = modelo.encode(textos)
        iguales = 0
        for consulta in CONSULTAS:
            top_c = top_conceptos(indice_completo @ completo.encode(PREFIJO + consulta, normalize_embeddings=True),
                                  preferidos)
            top_r = top_conceptos(indice @ modelo.encode([PREFIJO + consulta])[0], preferidos)
            iguales += top_c[0] == top_r[0]
            print(f"   {'=' if top_c[0] == top_r[0] else '≠'} {consulta!r}: completo {top_c[:3]} | {nombre} {top_r[:3]}")
        print(f"3. {nombre}: mismo primer resultado en {iguales} de {len(CONSULTAS)} consultas")


if __name__ == "__main__":
    main()
