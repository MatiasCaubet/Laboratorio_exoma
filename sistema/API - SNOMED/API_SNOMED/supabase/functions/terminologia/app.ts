// Endpoint único de la API (API-15) con sus códigos HTTP (API-17) y su documentación OpenAPI.
// La lógica de búsqueda está en orquestador.ts; acá solo hay HTTP: validar, autenticar, responder.
import { swaggerUI } from "@hono/swagger-ui";
import { createRoute, OpenAPIHono, z } from "@hono/zod-openapi";
import { cors } from "hono/cors";

import { buscarSintomas, type CapaSemanticaBuscable } from "./orquestador.ts";
import { ErrorDeBase, type Repositorio } from "./tipos.ts";

export const LIMITE_POR_DEFECTO = 10;
export const LIMITE_MAXIMO = 50;
export const LARGO_MINIMO = 3;
// Región donde se ejecuta la función (API-19, API-23). La base está en sa-east-1, pero ahí Supabase apaga
// cada worker apenas termina (EarlyDrop) y casi toda búsqueda semántica recarga el modelo (≈ 8 s). En
// us-east-1 los workers se reutilizan: mediana ≈ 1,2 s, medido el 2026-11-02.
export const REGION_RECOMENDADA = "us-east-1";

export interface Dependencias {
  repositorio: Repositorio;
  semantica: CapaSemanticaBuscable;
  claves: Map<string, string>; // clave → nombre del consumidor
  refset: string;
  publicacion?: string;
  servidorOpenApi: string; // URL base para "Try it out" en Swagger (en Supabase, /functions/v1)
  registrar?: (evento: Record<string, unknown>) => void;
}

/** "grupo1:clave1,grupo2:clave2" → clave → grupo. Mismo formato que SNOMED_API_KEYS en Django. */
export function leerClaves(crudo: string): Map<string, string> {
  const claves = new Map<string, string>();
  for (const par of crudo.split(",").map((p) => p.trim()).filter(Boolean)) {
    const separador = par.indexOf(":");
    const nombre = par.slice(0, separador).trim();
    const clave = par.slice(separador + 1).trim();
    if (separador < 1 || !clave) throw new Error("SNOMED_API_KEYS debe tener el formato nombre:clave,nombre:clave");
    claves.set(clave, nombre);
  }
  return claves;
}

const PREFIJO_CLAVE = "SNOMED_API_KEY_";

/**
 * Una variable por consumidor (SNOMED_API_KEY_GRUPO1=clave → consumidor "grupo1"), más la lista
 * SNOMED_API_KEYS del formato anterior, que se sigue aceptando mientras se migra.
 */
export function clavesDelEntorno(entorno: Record<string, string>): Map<string, string> {
  const claves = leerClaves(entorno.SNOMED_API_KEYS ?? "");
  for (const [variable, valor] of Object.entries(entorno)) {
    if (!variable.startsWith(PREFIJO_CLAVE) || !valor.trim()) continue;
    claves.set(valor.trim(), variable.slice(PREFIJO_CLAVE.length).toLowerCase());
  }
  return claves;
}

const codificador = new TextEncoder();

/** Comparación en tiempo constante; se recorren todas las claves para no filtrar información. */
function consumidorDe(recibida: string, claves: Map<string, string>): string | null {
  const a = codificador.encode(recibida);
  let encontrado: string | null = null;
  for (const [clave, nombre] of claves) {
    const b = codificador.encode(clave);
    let diferencia = a.length ^ b.length;
    for (let i = 0; i < Math.max(a.length, b.length); i++) diferencia |= (a[i] ?? 0) ^ (b[i] ?? 0);
    if (diferencia === 0) encontrado = nombre;
  }
  return encontrado;
}

// --- Esquemas (validación y documentación a la vez) --------------------------------------------

const Error_ = z.object({ detalle: z.string() }).openapi("Error");

const Candidato = z.object({
  sctid: z.string().openapi({ example: "267036007", description: "SCTID como texto (RN04)" }),
  termino_preferido: z.string().openapi({ example: "disnea", description: "El término que se muestra (RN07)" }),
  termino_coincidente: z.string().openapi({
    example: "falta de aire",
    description: "Texto que coincidió: sinónimo de SNOMED o, con origen coloquial, una expresión del glosario",
  }),
  estrategia: z.enum(["exacta", "prefijo", "lexica", "semantica"]),
  similitud: z.number().nullable().openapi({
    description: "null en exacta y prefijo. No es una probabilidad ni es comparable entre estrategias",
  }),
  origen: z.enum(["snomed", "coloquial"]),
}).openapi("Candidato");

const Respuesta = z.object({
  publicacion: z.string().optional().openapi({ example: "2026-08-20" }),
  resultados: z.array(Candidato),
}).openapi("Respuesta");

const Consulta = z.object({
  q: z.string({ error: "Falta el parámetro 'q'" }).trim()
    .min(LARGO_MINIMO, { error: `'q' necesita al menos ${LARGO_MINIMO} caracteres` })
    .openapi({ param: { name: "q", in: "query" }, example: "me falta el aire" }),
  limite: z.coerce.number({ error: "'limite' debe ser un entero" })
    .int({ error: "'limite' debe ser un entero" })
    .min(1, { error: `'limite' va de 1 a ${LIMITE_MAXIMO}` })
    .max(LIMITE_MAXIMO, { error: `'limite' va de 1 a ${LIMITE_MAXIMO}` })
    .default(LIMITE_POR_DEFECTO)
    .openapi({ param: { name: "limite", in: "query" }, example: 10 }),
});

// No lo lee la función: lo usa el gateway de Supabase para elegir la región. Se declara para que
// Swagger lo mande por defecto y quede documentado (API-19).
const Encabezados = z.object({
  "x-region": z.string().optional().openapi({
    param: { name: "x-region", in: "header" },
    default: REGION_RECOMENDADA,
    example: REGION_RECOMENDADA,
    description: `Región donde se ejecuta la función. Con ${REGION_RECOMENDADA} la mayoría de las búsquedas responde en ≈ 1,2 s; ` +
      "sin él, casi toda búsqueda que llega a la capa semántica tarda ≈ 8 s. Alternativa sin encabezado: " +
      `?forceFunctionRegion=${REGION_RECOMENDADA}`,
  }),
});

const respuestaError = (descripcion: string) => ({
  description: descripcion,
  content: { "application/json": { schema: Error_ } },
});

const ruta = createRoute({
  method: "get",
  path: "/sintomas",
  summary: "Buscar síntomas",
  description:
    "Devuelve el síntoma exacto o los más cercanos a lo que escribió el Médico tratante. Cascada: " +
    "exacta, completada con prefijo (los que empiezan igual); si no hay exactos, prefijo + léxica; semántica si no hubo resultados o la mejor similitud léxica " +
    "es menor a 0,80. Son candidatos: el médico confirma (no es un diagnóstico).",
  security: [{ ApiKey: [] }],
  request: { query: Consulta, headers: Encabezados },
  responses: {
    200: { description: "Búsqueda correcta (también sin resultados)", content: { "application/json": { schema: Respuesta } } },
    400: respuestaError("Parámetros inválidos"),
    401: respuestaError("Falta X-API-Key o no es válida"),
    405: respuestaError("Método distinto de GET"),
    500: respuestaError("Error inesperado"),
    503: respuestaError("La base de datos no responde"),
  },
});

// --- Aplicación --------------------------------------------------------------------------------

export function crearApp(deps: Dependencias) {
  const registrar = deps.registrar ?? ((evento) => console.log(JSON.stringify(evento)));

  const app = new OpenAPIHono({
    // Errores de validación: 400 con el mensaje del primer problema (no el 422 por defecto).
    defaultHook: (resultado, c) => {
      if (!resultado.success) {
        return c.json({ detalle: resultado.error.issues[0]?.message ?? "Parámetros inválidos" }, 400);
      }
    },
  }).basePath("/terminologia");

  app.openAPIRegistry.registerComponent("securitySchemes", "ApiKey", {
    type: "apiKey",
    in: "header",
    name: "X-API-Key",
  });

  // CORS abierto (API-17, criterio técnico): un frontend puede llamar desde el navegador; la clave
  // queda expuesta en ese caso, por eso conviene llamar desde el backend de cada grupo.
  app.use("/sintomas", cors({ origin: "*", allowHeaders: ["X-API-Key", "Content-Type", "x-region"], allowMethods: ["GET", "OPTIONS"] }));
  // Supabase entrega el HTML de las funciones como text/plain, así que /docs no se ve en *.supabase.co.
  // La Swagger se abre desde otro origen (docs/swagger.html), que lee esta especificación.
  app.use("/openapi.json", cors({ origin: "*", allowMethods: ["GET", "OPTIONS"] }));

  app.use("/sintomas", async (c, next) => {
    if (c.req.method !== "GET" && c.req.method !== "HEAD") {
      return c.json({ detalle: "Método no permitido: usar GET" }, 405, { Allow: "GET" });
    }
    const consumidor = consumidorDe(c.req.header("X-API-Key") ?? "", deps.claves);
    if (!consumidor) return c.json({ detalle: "API key ausente o inválida" }, 401);
    c.set("consumidor" as never, consumidor as never);
    await next();
  });

  app.openapi(ruta, async (c) => {
    const inicio = performance.now();
    const { q, limite } = c.req.valid("query");
    const resultados = await buscarSintomas(q, limite, deps.repositorio, deps.semantica, {
      refset: deps.refset,
      alFallarSemantica: (error) =>
        registrar({ evento: "semantica_no_disponible", error: String(error) }),
    });
    registrar({
      evento: "busqueda",
      consumidor: c.get("consumidor" as never),
      resultados: resultados.length,
      estrategias: [...new Set(resultados.map((r) => r.estrategia))],
      ms: Math.round(performance.now() - inicio),
    });
    return c.json({ ...(deps.publicacion ? { publicacion: deps.publicacion } : {}), resultados }, 200);
  });

  app.doc31("/openapi.json", {
    openapi: "3.1.0",
    info: {
      title: "API de terminología SNOMED CT — síntomas",
      version: "2.2.0",
      description:
        "Endpoint único de búsqueda de síntomas (SNOMED CT Edición Argentina). Contrato: " +
        "docs/CONTRATO_API.md v2.2. Requiere el encabezado X-API-Key con la clave de tu grupo.",
    },
    servers: [{ url: deps.servidorOpenApi }],
  });
  app.get("/docs", swaggerUI({ url: "openapi.json" }));

  app.notFound((c) => c.json({ detalle: "Ruta inexistente" }, 404));
  app.onError((error, c) => {
    if (error instanceof ErrorDeBase) {
      registrar({ evento: "base_no_disponible", error: error.message });
      return c.json({ detalle: "La base de datos no responde" }, 503);
    }
    registrar({ evento: "error", error: String(error), pila: error instanceof Error ? error.stack : undefined });
    return c.json({ detalle: "Error inesperado" }, 500);
  });

  return app;
}
