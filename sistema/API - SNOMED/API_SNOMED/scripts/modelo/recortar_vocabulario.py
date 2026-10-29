"""
Recorta el vocabulario de E5 small multilingüe para que entre en la Edge Function (SEM-01).

Por qué funciona:
- De los ~118 M de parámetros, ~96 M son la tabla de embeddings: 250 002 tokens × 384, para ~100
  idiomas. La API solo usa castellano.
- Quitar filas de esa tabla NO cambia el resto de la red. Si un texto se tokeniza con las mismas
  piezas, su vector es idéntico al del modelo completo (salvo la cuantización).
- El tokenizer es Unigram (SentencePiece): elige la segmentación de mayor puntaje entre las piezas
  disponibles. Si se conservan todas las piezas de la segmentación original de un texto, esa
  segmentación sigue siendo la mejor. Por eso los textos del corpus se tokenizan igual. Para
  palabras nuevas se usan piezas más chicas; como se conservan todas las piezas de un carácter,
  casi nunca se cae en <unk>.

Corpus (solo elige tokens; nada de esto se redistribuye):
- las descripciones de los 15 777 síntomas de CUR-01 + CUR-02: `manage.py exportar_corpus`;
- el glosario coloquial: apps/terminologia/glosario/coloquiales.tsv;
- las 50 000 palabras más frecuentes del castellano (FrequencyWords, OpenSubtitles 2018; contenido
  CC BY-SA 4.0, código MIT). Se descarga si falta, se verifica su SHA-256 y no se versiona.

Salida:
- data/modelo_recortado/: config.json, tokenizer*.json, special_tokens_map.json y onnx/ con
  model.onnx (fp32), model_quantized.onnx (q8, el que se usa) y model_fp16.onnx (alternativa);
- data/modelo_storage/: lo que se sube al bucket `modelos` de Supabase Storage, una carpeta por
  modelo (e5-small-es-q8-v1, e5-small-es-fp16-v1). fp16 va partido en bytes, porque Storage del
  plan Free acepta archivos de hasta 50 MB.

Con la misma release, el mismo glosario y las versiones de requirements.txt se obtienen los mismos
archivos que hay en Storage: scripts/modelo/huellas.json tiene sus SHA-256 (verificar_storage.py).

Uso (desde API_SNOMED/, en un entorno con scripts/modelo/requirements.txt):
    poetry run python manage.py exportar_corpus --release <carpeta RF2>
    python scripts/modelo/recortar_vocabulario.py
"""
import argparse
import csv
import hashlib
import json
import shutil
import sys
import urllib.request
from pathlib import Path

import torch
from huggingface_hub import hf_hub_download
from onnxruntime.quantization import QuantType, quantize_dynamic
from tokenizers import Tokenizer
from transformers import AutoModel

sys.stdout.reconfigure(encoding="utf-8")

RAIZ = Path(__file__).resolve().parents[2]  # API_SNOMED/: las salidas quedan en data/, que no se versiona
MODELO = "intfloat/multilingual-e5-small"
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"  # la usada el 2026-10-28
PREFIJO = "query: "  # el mismo que semantica.PREFIJO y semantica.ts
PALABRAS_URL = "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/es/es_50k.txt"
PALABRAS_SHA256 = "dcff3ad4316192f4dc4ff7d26e637c6ff314ef1ca0f3f720c5649018a71056c0"
TAMANO_PARTE = 40 * 1024 * 1024  # < 50 MB, el límite de Storage en el plan Free

# Carpeta de Storage → archivo ONNX que lleva (y si va partido).
PUBLICACIONES = {
    "e5-small-es-q8-v1": ("model_quantized.onnx", False),
    "e5-small-es-fp16-v1": ("model_fp16.onnx", True),
}
ARCHIVOS_COMUNES = ("config.json", "special_tokens_map.json", "tokenizer.json", "tokenizer_config.json")


class SoloEstadoOculto(torch.nn.Module):
    """Envoltorio para exportar: argumentos por nombre y solo la salida que usa transformers.js."""

    def __init__(self, modelo):
        super().__init__()
        self.modelo = modelo

    def forward(self, input_ids, attention_mask):
        return self.modelo(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state


def sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def lista_de_palabras(ruta: Path) -> Path:
    if not ruta.exists():
        ruta.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(PALABRAS_URL, ruta)
    if sha256(ruta) != PALABRAS_SHA256:
        sys.exit(f"{ruta} no es la lista de palabras esperada (SHA-256 distinto): borrala para volver a bajarla")
    return ruta


def leer_corpus(corpus: Path, glosario: Path, palabras: Path) -> list[str]:
    with corpus.open(encoding="utf-8", newline="") as archivo:
        textos = [fila["termino"] for fila in csv.DictReader(archivo, delimiter="\t")]
    with glosario.open(encoding="utf-8", newline="") as archivo:
        textos += [fila["expresion"] for fila in csv.DictReader(archivo, delimiter="\t")]
    with palabras.open(encoding="utf-8") as archivo:
        lista = [linea.split()[0] for linea in archivo if linea.strip()]
    # Cada palabra sola y con mayúscula inicial: el tokenizer distingue mayúsculas.
    textos += lista + [p.capitalize() for p in lista]
    return [PREFIJO + t for t in textos]


def recortar(corpus: list[str], destino: Path):
    original = Tokenizer.from_file(hf_hub_download(MODELO, "tokenizer.json", revision=REVISION))
    datos_tok = json.loads(original.to_str())
    vocab = datos_tok["model"]["vocab"]  # lista de [pieza, puntaje]; la posición es el id

    conservar = {t["id"] for t in datos_tok["added_tokens"]}  # <s>, <pad>, </s>, <unk>, <mask>
    conservar |= {i for i, (pieza, _) in enumerate(vocab) if len(pieza.lstrip("▁")) <= 1}
    for codificacion in original.encode_batch(corpus, add_special_tokens=False):
        conservar.update(codificacion.ids)
    ids = sorted(conservar)  # se mantiene el orden: los especiales siguen siendo 0..3
    nuevo_id = {viejo: nuevo for nuevo, viejo in enumerate(ids)}
    print(f"Vocabulario: {len(vocab)} → {len(ids)} tokens ({len(corpus)} textos de corpus)")

    # 1. Tokenizer recortado: mismas piezas y puntajes, ids nuevos.
    datos_tok["model"]["vocab"] = [vocab[i] for i in ids]
    datos_tok["model"]["unk_id"] = nuevo_id[datos_tok["model"]["unk_id"]]
    for token in datos_tok["added_tokens"]:
        token["id"] = nuevo_id[token["id"]]
    for especial in datos_tok["post_processor"]["special_tokens"].values():
        especial["ids"] = [nuevo_id[i] for i in especial["ids"]]
    if datos_tok.get("padding"):
        datos_tok["padding"]["pad_id"] = nuevo_id[datos_tok["padding"]["pad_id"]]

    if destino.exists():
        shutil.rmtree(destino)
    (destino / "onnx").mkdir(parents=True)
    (destino / "tokenizer.json").write_text(json.dumps(datos_tok, ensure_ascii=False), encoding="utf-8")
    for nombre in ("tokenizer_config.json", "special_tokens_map.json"):
        shutil.copy(hf_hub_download(MODELO, nombre, revision=REVISION), destino / nombre)

    # 2. Modelo recortado: solo cambian las filas de la tabla de embeddings.
    modelo = AutoModel.from_pretrained(MODELO, revision=REVISION)
    tabla = modelo.embeddings.word_embeddings
    recortada = torch.nn.Embedding(len(ids), tabla.embedding_dim, padding_idx=nuevo_id[tabla.padding_idx])
    recortada.weight.data = tabla.weight.data[ids].clone()
    modelo.embeddings.word_embeddings = recortada
    modelo.config.vocab_size = len(ids)
    modelo.config.save_pretrained(destino)
    modelo.eval()

    # 3. ONNX fp32, q8 (pesos int8 por tensor, como model_quantized.onnx de Xenova) y fp16.
    fp32 = destino / "onnx" / "model.onnx"
    ejemplo = (torch.tensor([[0, 5, 6, 2]]), torch.tensor([[1, 1, 1, 1]]))
    torch.onnx.export(
        SoloEstadoOculto(modelo),
        ejemplo,
        fp32,
        input_names=["input_ids", "attention_mask"],
        output_names=["last_hidden_state"],
        dynamic_axes={n: {0: "lote", 1: "largo"} for n in ("input_ids", "attention_mask", "last_hidden_state")},
        opset_version=17,
        dynamo=False,
    )
    quantize_dynamic(fp32, destino / "onnx" / "model_quantized.onnx", weight_type=QuantType.QInt8)

    import onnx
    from onnxruntime.transformers.float16 import convert_float_to_float16

    onnx.save(convert_float_to_float16(onnx.load(fp32), keep_io_types=True), destino / "onnx" / "model_fp16.onnx")


def partir(archivo: Path, carpeta: Path):
    """Parte un archivo en bytes con un manifiesto; codificador.ts las vuelve a unir (SEM-01)."""
    datos = archivo.read_bytes()
    partes = []
    for inicio in range(0, len(datos), TAMANO_PARTE):
        nombre = f"{archivo.name}.parte{len(partes)}"
        trozo = datos[inicio:inicio + TAMANO_PARTE]
        (carpeta / nombre).write_bytes(trozo)
        partes.append({"archivo": nombre, "bytes": len(trozo)})
    manifiesto = {"archivo": archivo.name, "bytes": len(datos), "sha256": hashlib.sha256(datos).hexdigest(),
                  "partes": partes}
    with (carpeta / f"{archivo.name}.partes.json").open("w") as salida:
        json.dump(manifiesto, salida, indent=2)


def armar_storage(destino: Path, storage: Path):
    for carpeta, (archivo_onnx, partido) in PUBLICACIONES.items():
        raiz = storage / carpeta
        if raiz.exists():
            shutil.rmtree(raiz)
        (raiz / "onnx").mkdir(parents=True)
        for nombre in ARCHIVOS_COMUNES:
            shutil.copy(destino / nombre, raiz / nombre)
        if partido:
            partir(destino / "onnx" / archivo_onnx, raiz / "onnx")
        else:
            shutil.copy(destino / "onnx" / archivo_onnx, raiz / "onnx" / archivo_onnx)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--corpus", type=Path, default=RAIZ / "data/modelo/corpus_descripciones.tsv")
    parser.add_argument("--glosario", type=Path, default=RAIZ / "apps/terminologia/glosario/coloquiales.tsv")
    parser.add_argument("--palabras", type=Path, default=RAIZ / "data/modelo/es_50k.txt")
    parser.add_argument("--destino", type=Path, default=RAIZ / "data/modelo_recortado")
    parser.add_argument("--storage", type=Path, default=RAIZ / "data/modelo_storage")
    args = parser.parse_args()
    if not args.corpus.exists():
        sys.exit(f"Falta {args.corpus}: generarlo con `manage.py exportar_corpus --release <carpeta RF2>`")

    recortar(leer_corpus(args.corpus, args.glosario, lista_de_palabras(args.palabras)), args.destino)
    armar_storage(args.destino, args.storage)
    for archivo in sorted((args.destino / "onnx").iterdir()):
        print(f"{archivo.name}: {archivo.stat().st_size / 1048576:.1f} MB")
    print(f"→ {args.destino} y {args.storage}. Comparar con las huellas: python scripts/modelo/verificar_storage.py --local")


if __name__ == "__main__":
    main()
