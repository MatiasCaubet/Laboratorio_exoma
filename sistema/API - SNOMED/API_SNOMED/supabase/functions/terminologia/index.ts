// Edge Function `terminologia` (API-16): conecta la app con la base, el modelo y la configuración.
//
// Variables (secretos de la función):
//   SNOMED_API_KEYS          "grupo1:clave1,grupo2:clave2" (obligatoria; sin claves se rechaza todo)
//   SNOMED_MODELOS_URL       URL base de los modelos (Supabase Storage, bucket público "modelos")
//   SNOMED_MODELO_SEMANTICO  nombre del modelo y de sus vectores (por defecto e5-small-es-fp16-v1)
//   SNOMED_REFSET_IDIOMA     por defecto 450828004
//   SNOMED_PUBLICACION       fecha efectiva de la release, p. ej. 2026-08-20 (opcional)
//   SNOMED_SEMANTICA_UMBRAL  coseno mínimo, a calibrar (por defecto 0)
//   SNOMED_DB_URL            solo en local; en Supabase se usa SUPABASE_DB_URL, que ya existe
import { crearApp, leerClaves } from "./app.ts";
import { crearCodificador } from "./codificador.ts";
import { crearRepositorio } from "./repositorio.ts";
import { CapaSemantica } from "./semantica.ts";

const variable = (nombre: string, defecto?: string): string => {
  const valor = Deno.env.get(nombre) ?? defecto;
  if (valor === undefined) throw new Error(`Falta la variable ${nombre}`);
  return valor;
};

const refset = variable("SNOMED_REFSET_IDIOMA", "450828004");
const modelo = variable("SNOMED_MODELO_SEMANTICO", "e5-small-es-fp16-v1");
const repositorio = crearRepositorio(Deno.env.get("SNOMED_DB_URL") ?? variable("SUPABASE_DB_URL"));
const semantica = new CapaSemantica(
  repositorio,
  crearCodificador(variable("SNOMED_MODELOS_URL"), modelo),
  refset,
  modelo,
  Number(variable("SNOMED_SEMANTICA_UMBRAL", "0")),
);

const app = crearApp({
  repositorio,
  semantica,
  claves: leerClaves(variable("SNOMED_API_KEYS", "")),
  refset,
  publicacion: Deno.env.get("SNOMED_PUBLICACION"),
  servidorOpenApi: variable("SNOMED_SERVIDOR_OPENAPI", "/functions/v1"),
});

Deno.serve(app.fetch);
