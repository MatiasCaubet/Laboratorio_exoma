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
// El modelo no entra en el bundle (20 MB): se descarga en el arranque en frío desde un repositorio
// privado de Hugging Face Hub (API-22), con el token de solo lectura. La descarga está en descarga.ts.
import { env, pipeline } from "transformers";

import { crearCacheDelModelo } from "./descarga.ts";
import type { Codificador } from "./tipos.ts";

export function crearCodificador(urlModelos: string, modelo: string, dtype = "q8", token?: string): Codificador {
  env.allowLocalModels = false;
  env.useBrowserCache = false;
  env.remoteHost = urlModelos.endsWith("/") ? urlModelos : urlModelos + "/";
  env.remotePathTemplate = "{model}/";
  env.useCustomCache = true;
  env.customCache = crearCacheDelModelo(urlModelos, modelo, token);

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
