// Vector de la consulta con transformers.js (SEM-01).
//
// Lo aprendido en la prueba de viabilidad (2026-10-28, edge-runtime con límites de Supabase):
// - La build "node" de transformers.js importa `sharp` (nativo, no soportado): se usa la web.
// - El edge-runtime trae su propio ONNX Runtime nativo; con él la lista de dispositivos de
//   transformers.js queda vacía y el valor por defecto ("wasm") falla. "auto" deja que ORT use CPU.
// - E5 small completo no entra en 256 MB; se usa el vocabulario recortado en fp16 (≈ 105 MB).
// El modelo no entra en el bundle (20 MB): se descarga de Supabase Storage en el arranque en frío.
import { env, pipeline } from "transformers";

import type { Codificador } from "./tipos.ts";

export function crearCodificador(urlModelos: string, modelo: string): Codificador {
  env.allowLocalModels = false;
  env.useBrowserCache = false;
  env.remoteHost = urlModelos.endsWith("/") ? urlModelos : urlModelos + "/";
  env.remotePathTemplate = "{model}/";

  // deno-lint-ignore no-explicit-any
  let extractor: Promise<any> | null = null;
  return {
    async codificar(texto: string): Promise<Float32Array> {
      if (!extractor) {
        const cargando = pipeline("feature-extraction", modelo, { dtype: "fp16", device: "auto" });
        cargando.catch(() => (extractor = null)); // reintentar en el próximo request
        extractor = cargando;
      }
      const salida = await (await extractor)(texto, { pooling: "mean", normalize: true });
      return new Float32Array(salida.data);
    },
  };
}
