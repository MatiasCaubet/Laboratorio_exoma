// Edge Function `terminologia` (API-16): conecta la app con la base, el modelo y la configuración.
//
// Variables (secretos de la función):
//   SNOMED_API_KEY_<NOMBRE>  una por consumidor, p. ej. SNOMED_API_KEY_GRUPO1 (sin claves se rechaza todo)
//   SNOMED_API_KEYS          formato anterior, "grupo1:clave1,grupo2:clave2" (se sigue aceptando)
//   SNOMED_MODELOS_URL       URL base de los modelos: https://huggingface.co/<repo>/resolve/<commit>/ (API-22)
//   SNOMED_MODELOS_TOKEN     token de solo lectura de Hugging Face, si el repositorio es privado (opcional)
//   SNOMED_MODELO_SEMANTICO  nombre del modelo y de sus vectores (por defecto e5-small-es-q8-v1)
//   SNOMED_MODELO_DTYPE      variante que carga transformers.js: q8 (por defecto) o fp16
//   SNOMED_REFSET_IDIOMA     por defecto 450828004
//   SNOMED_PUBLICACION       fecha efectiva de la release, p. ej. 2026-08-20 (opcional)
//   SNOMED_SEMANTICA_UMBRAL  coseno mínimo, a calibrar (por defecto 0)
//   SNOMED_DB_URL            solo en local; en Supabase se usa SUPABASE_DB_URL, que ya existe
//   SNOMED_SERVIDOR_OPENAPI  servidor de la especificación (por defecto SUPABASE_URL + /functions/v1)
import { clavesDelEntorno, crearApp } from "./app.ts";
import { crearCodificador } from "./codificador.ts";
import { crearRepositorio } from "./repositorio.ts";
import { CapaSemantica } from "./semantica.ts";

const variable = (nombre: string, defecto?: string): string => {
  const valor = Deno.env.get(nombre) ?? defecto;
  if (valor === undefined) throw new Error(`Falta la variable ${nombre}`);
  return valor;
};

const urlSupabase = Deno.env.get("SUPABASE_URL") ?? "";
const refset = variable("SNOMED_REFSET_IDIOMA", "450828004");
const modelo = variable("SNOMED_MODELO_SEMANTICO", "e5-small-es-q8-v1");
const repositorio = crearRepositorio(Deno.env.get("SNOMED_DB_URL") ?? variable("SUPABASE_DB_URL"));
const semantica = new CapaSemantica(
  repositorio,
  crearCodificador(
    variable("SNOMED_MODELOS_URL"),
    modelo,
    variable("SNOMED_MODELO_DTYPE", "q8"),
    Deno.env.get("SNOMED_MODELOS_TOKEN") || undefined,
  ),
  refset,
  modelo,
  Number(variable("SNOMED_SEMANTICA_UMBRAL", "0")),
);

const app = crearApp({
  repositorio,
  semantica,
  claves: clavesDelEntorno(Deno.env.toObject()),
  refset,
  publicacion: Deno.env.get("SNOMED_PUBLICACION"),
  // Absoluta en Supabase: la Swagger corre en otro origen (docs/swagger.html) y llama a esta URL.
  // En local SUPABASE_URL puede ser interna de Docker (http://kong:8000): ahí queda relativa.
  servidorOpenApi: Deno.env.get("SNOMED_SERVIDOR_OPENAPI") ??
    (urlSupabase.endsWith(".supabase.co") ? `${urlSupabase}/functions/v1` : "/functions/v1"),
});

Deno.serve(app.fetch);
