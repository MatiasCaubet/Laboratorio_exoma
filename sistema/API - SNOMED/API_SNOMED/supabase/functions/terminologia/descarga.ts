// Descarga de los archivos del modelo semántico (SEM-01, API-22).
//
// Los archivos viven en un repositorio privado de Hugging Face Hub (API-22): bajarlos de Supabase
// Storage hacía que cada worker nuevo consumiera ≈ 35 MB de Cached Egress del plan Free. La build web
// de transformers.js no manda encabezados de autorización, así que se le entrega una "caché" propia
// (`env.customCache`) que descarga cada archivo del modelo con el token. No guarda nada: cada worker
// descarga una vez, y transformers.js no vuelve a pedir lo que ya cargó.
//
// Además une el .onnx fp16 partido: Storage del plan Free no aceptaba archivos de más de 50 MB y el
// fp16 pesa 69 MB, así que está partido en bytes (model_fp16.onnx.parte0, .parte1) con un manifiesto
// (model_fp16.onnx.partes.json). Solo se usa con SNOMED_MODELO_DTYPE=fp16, que hoy no entra en
// Supabase (546 WORKER_RESOURCE_LIMIT). Los datos externos de ONNX no sirven: el ORT nativo del
// edge-runtime busca el segundo fragmento en disco. Por eso se le entrega a transformers.js un stream
// que concatena las partes, con el largo total en Content-Length: el modelo queda en memoria una sola vez.

const ARCHIVO_PARTIDO = "onnx/model_fp16.onnx";

interface Manifiesto {
  bytes: number;
  partes: { archivo: string; bytes: number }[];
}

type Buscar = (url: string, init?: RequestInit) => Promise<Response>;

function encabezados(token?: string): HeadersInit {
  // Hugging Face responde con una redirección a su CDN, cuya URL firmada no necesita el token. Según
  // la especificación de Fetch, Authorization no se reenvía a otro origen. Es un supuesto: no se probó
  // todavía en el edge-runtime de Supabase (se verifica en el primer despliegue, Pendientes de API-22).
  return token ? { Authorization: `Bearer ${token}` } : {};
}

/** El token de Hugging Face solo se manda a Hugging Face, aunque la URL de los modelos apunte a otro lado. */
function esHuggingFace(url: string): boolean {
  const host = new URL(url).hostname;
  return host === "huggingface.co" || host.endsWith(".huggingface.co");
}

async function obtener(url: string, token: string | undefined, buscar: Buscar): Promise<Response> {
  const respuesta = await buscar(url, { headers: encabezados(token) });
  if (!respuesta.ok) throw new Error(`No se pudo descargar ${url}: ${respuesta.status}`);
  return respuesta;
}

/** Un Response cuyo cuerpo son las partes, una detrás de otra, leídas a pedido (sin acumular). */
async function unirPartes(base: string, token: string | undefined, buscar: Buscar): Promise<Response> {
  const manifiesto: Manifiesto = await (await obtener(`${base}.partes.json`, token, buscar)).json();
  const carpeta = base.slice(0, base.lastIndexOf("/") + 1);
  let indice = 0;
  let lector: ReadableStreamDefaultReader<Uint8Array> | null = null;
  const cuerpo = new ReadableStream<Uint8Array>({
    async pull(controlador) {
      while (true) {
        if (!lector) {
          if (indice === manifiesto.partes.length) return controlador.close();
          lector = (await obtener(carpeta + manifiesto.partes[indice++].archivo, token, buscar)).body!.getReader();
        }
        const { done, value } = await lector.read();
        if (!done) return controlador.enqueue(value);
        lector = null; // terminó esta parte: seguir con la próxima
      }
    },
  });
  return new Response(cuerpo, { headers: { "Content-Length": String(manifiesto.bytes) } });
}

/**
 * La caché que recibe transformers.js. `match` se llama primero con la ruta local (no es una URL: se
 * ignora) y después con la URL remota. Solo atiende los archivos de `modelo` bajo `urlModelos`; para
 * el resto devuelve undefined y transformers.js descarga normalmente. Si el archivo no existe (p. ej.
 * uno opcional), también devuelve undefined y transformers.js resuelve el error como siempre.
 */
export function crearCacheDelModelo(urlModelos: string, modelo: string, token?: string, buscar: Buscar = fetch) {
  const prefijo = `${urlModelos.endsWith("/") ? urlModelos : urlModelos + "/"}${modelo}/`;
  if (token && !esHuggingFace(prefijo)) token = undefined;
  return {
    async match(clave: string | Request): Promise<Response | undefined> {
      const url = typeof clave === "string" ? clave : clave.url;
      if (!url.startsWith(prefijo)) return undefined;
      if (url.endsWith(ARCHIVO_PARTIDO)) return unirPartes(url, token, buscar);
      const respuesta = await buscar(url, { headers: encabezados(token) });
      if (respuesta.ok) return respuesta;
      // transformers.js lo vuelve a pedir sin token y su error («Unauthorized access…») no dice por qué.
      console.warn(`Descarga del modelo: ${respuesta.status} en ${url}`);
      return undefined;
    },
    put: () => Promise.resolve(),
  };
}
