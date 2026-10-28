// Vector de la consulta con transformers.js (SEM-01).
//
// Lo aprendido en la prueba de viabilidad (2026-10-28, edge-runtime con límites de Supabase):
// - La build "node" de transformers.js importa `sharp` (nativo, no soportado): se usa la web.
// - El edge-runtime trae su propio ONNX Runtime nativo; con él la lista de dispositivos de
//   transformers.js queda vacía y el valor por defecto ("wasm") falla. "auto" deja que ORT use CPU.
// - E5 small completo no entra en 256 MB; se usa el vocabulario recortado.
// - En Supabase (2026-10-28) fp16 (69 MB) da 546 WORKER_RESOURCE_LIMIT ya al descargarlo; q8
//   (35 MB) carga en 1,0–1,4 s, usa ≈ 105 MB y codifica en 14 ms. Por eso q8 es el valor por defecto.
//
// El modelo no entra en el bundle (20 MB): se descarga de Supabase Storage en el arranque en frío.
// Lo que sigue solo se usa con fp16 (SNOMED_MODELO_DTYPE=fp16), que hoy no entra en Supabase: queda
// como camino para volver a fp16 si cambian el plan o la región (SEM-01). Con q8 no interviene.
// Storage del plan Free acepta archivos de hasta 50 MB y el .onnx fp16 pesa 69 MB, así que está partido
// en bytes (model_fp16.onnx.parte0, .parte1) con un manifiesto (model_fp16.onnx.partes.json). Los
// datos externos de ONNX no sirven: el ORT nativo del edge-runtime busca el segundo fragmento en
// disco. Una caché propia le entrega a transformers.js un stream que concatena las partes, con el
// largo total en Content-Length: el modelo queda en memoria una sola vez.
import { env, pipeline } from "transformers";

import type { Codificador } from "./tipos.ts";

const ARCHIVO_PARTIDO = "onnx/model_fp16.onnx";

interface Manifiesto {
  bytes: number;
  partes: { archivo: string; bytes: number }[];
}

async function obtener(url: string): Promise<Response> {
  const respuesta = await fetch(url);
  if (!respuesta.ok) throw new Error(`No se pudo descargar ${url}: ${respuesta.status}`);
  return respuesta;
}

/** Un Response cuyo cuerpo son las partes, una detrás de otra, leídas a pedido (sin acumular). */
async function unirPartes(base: string): Promise<Response> {
  const manifiesto: Manifiesto = await (await obtener(`${base}.partes.json`)).json();
  const carpeta = base.slice(0, base.lastIndexOf("/") + 1);
  let indice = 0;
  let lector: ReadableStreamDefaultReader<Uint8Array> | null = null;
  const cuerpo = new ReadableStream<Uint8Array>({
    async pull(controlador) {
      while (true) {
        if (!lector) {
          if (indice === manifiesto.partes.length) return controlador.close();
          lector = (await obtener(carpeta + manifiesto.partes[indice++].archivo)).body!.getReader();
        }
        const { done, value } = await lector.read();
        if (!done) return controlador.enqueue(value);
        lector = null; // terminó esta parte: seguir con la próxima
      }
    },
  });
  return new Response(cuerpo, { headers: { "Content-Length": String(manifiesto.bytes) } });
}

export function crearCodificador(urlModelos: string, modelo: string, dtype = "q8"): Codificador {
  env.allowLocalModels = false;
  env.useBrowserCache = false;
  env.remoteHost = urlModelos.endsWith("/") ? urlModelos : urlModelos + "/";
  env.remotePathTemplate = "{model}/";
  // La "caché" solo intercepta el archivo partido; para el resto devuelve undefined y
  // transformers.js descarga normalmente. No guarda nada: cada worker descarga una vez.
  env.useCustomCache = true;
  env.customCache = {
    match(clave: string | Request) {
      const url = typeof clave === "string" ? clave : clave.url;
      if (!url.startsWith("http") || !url.endsWith(`${modelo}/${ARCHIVO_PARTIDO}`)) return Promise.resolve(undefined);
      return unirPartes(url);
    },
    put: () => Promise.resolve(),
  };

  // deno-lint-ignore no-explicit-any
  let extractor: Promise<any> | null = null;
  return {
    async codificar(texto: string): Promise<Float32Array> {
      if (!extractor) {
        // deno-lint-ignore no-explicit-any
        const cargando = pipeline("feature-extraction", modelo, { dtype: dtype as any, device: "auto" });
        cargando.catch(() => (extractor = null)); // reintentar en el próximo request
        extractor = cargando;
      }
      const salida = await (await extractor)(texto, { pooling: "mean", normalize: true });
      return new Float32Array(salida.data);
    },
  };
}
