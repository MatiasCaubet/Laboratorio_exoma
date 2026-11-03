// Tests de la Edge Function sin base ni modelo: repositorio y codificador falsos.
// Correr: deno test --config supabase/functions/terminologia/deno.json supabase/functions/tests/
import { assert, assertEquals } from "jsr:@std/assert@1.0.13";

import { clavesDelEntorno, crearApp, leerClaves } from "../terminologia/app.ts";
import { crearCacheDelModelo } from "../terminologia/descarga.ts";
import { buscarSintomas } from "../terminologia/orquestador.ts";
import { CapaSemantica, IndiceSemantico } from "../terminologia/semantica.ts";
import type { Candidato, FilaLexica, FilaTermino, FilaVector, Repositorio } from "../terminologia/tipos.ts";
import { ErrorDeBase } from "../terminologia/tipos.ts";

const CLAVE = "clave-de-prueba";

function vector(...valores: number[]): Uint8Array {
  const norma = Math.hypot(...valores);
  return new Uint8Array(new Float32Array(valores.map((v) => v / norma)).buffer);
}

interface Datos {
  exacta?: FilaTermino[];
  prefijo?: FilaTermino[];
  lexica?: FilaLexica[];
  vectores?: FilaVector[];
  noDisponibles?: string[];
  falla?: Error;
}

function repositorio(datos: Datos = {}): Repositorio & { llamadas: string[] } {
  const llamadas: string[] = [];
  const responder = <T>(nombre: string, valor: T) => {
    llamadas.push(nombre);
    if (datos.falla) return Promise.reject(datos.falla);
    return Promise.resolve(valor);
  };
  return {
    llamadas,
    exacta: () => responder("exacta", datos.exacta ?? []),
    prefijo: () => responder("prefijo", datos.prefijo ?? []),
    lexica: () => responder("lexica", datos.lexica ?? []),
    vectores: () => responder("vectores", datos.vectores ?? []),
    disponibles: (_r, sctids) =>
      responder("disponibles", new Set(sctids.filter((s) => !(datos.noDisponibles ?? []).includes(s)))),
  };
}

const semanticaFija = (candidatos: Candidato[] | Error) => ({
  llamado: 0,
  buscar(_q: string, _l: number) {
    this.llamado++;
    return candidatos instanceof Error ? Promise.reject(candidatos) : Promise.resolve(candidatos);
  },
});

const sem = (sctid: string, similitud = 0.9): Candidato => ({
  sctid, termino_preferido: `t${sctid}`, termino_coincidente: `t${sctid}`, estrategia: "semantica", similitud, origen: "snomed",
});
const fila = (sctid: string): FilaTermino => ({ sctid, termino_preferido: `t${sctid}`, termino_coincidente: `t${sctid}` });

function app(repo: Repositorio = repositorio(), semantica = semanticaFija([]), eventos: unknown[] = []) {
  return crearApp({
    repositorio: repo, semantica, claves: leerClaves(`grupo-prueba:${CLAVE}`), refset: "450828004",
    publicacion: "2026-08-20", servidorOpenApi: "/functions/v1", registrar: (e) => eventos.push(e),
  });
}

const pedir = (a: ReturnType<typeof app>, ruta: string, init: RequestInit = {}, conClave = true) =>
  a.request(ruta, { ...init, headers: { ...(conClave ? { "X-API-Key": CLAVE } : {}), ...(init.headers ?? {}) } });

// --- Códigos HTTP ------------------------------------------------------------------------------

Deno.test("200 con resultados exactos y publicación", async () => {
  const r = await pedir(app(repositorio({ exacta: [fila("386661006")] })), "/terminologia/sintomas?q=fiebre");
  assertEquals(r.status, 200);
  const cuerpo = await r.json();
  assertEquals(cuerpo.publicacion, "2026-08-20");
  assertEquals(cuerpo.resultados[0], {
    sctid: "386661006", termino_preferido: "t386661006", termino_coincidente: "t386661006",
    estrategia: "exacta", similitud: null, origen: "snomed",
  });
});

Deno.test("200 con lista vacía cuando no hay resultados", async () => {
  const r = await pedir(app(), "/terminologia/sintomas?q=xyzxyz");
  assertEquals(r.status, 200);
  assertEquals((await r.json()).resultados, []);
});

Deno.test("401 sin clave o con clave inválida", async () => {
  const a = app();
  assertEquals((await pedir(a, "/terminologia/sintomas?q=fiebre", {}, false)).status, 401);
  const r = await pedir(a, "/terminologia/sintomas?q=fiebre", { headers: { "X-API-Key": "otra" } }, false);
  assertEquals(r.status, 401);
  assertEquals(await r.json(), { detalle: "API key ausente o inválida" });
});

Deno.test("401 si no hay claves configuradas", async () => {
  const a = crearApp({
    repositorio: repositorio(), semantica: semanticaFija([]), claves: leerClaves(""), refset: "x",
    servidorOpenApi: "/", registrar: () => {},
  });
  assertEquals((await pedir(a, "/terminologia/sintomas?q=fiebre")).status, 401);
});

for (const [caso, query] of [
  ["sin q", ""], ["q corta", "?q=ab"], ["q de espacios", "?q=%20%20ab%20"], ["limite 0", "?q=fiebre&limite=0"],
  ["limite 51", "?q=fiebre&limite=51"], ["limite texto", "?q=fiebre&limite=abc"], ["limite decimal", "?q=fiebre&limite=2.5"],
]) {
  Deno.test(`400 ${caso}`, async () => {
    const r = await pedir(app(), `/terminologia/sintomas${query}`);
    assertEquals(r.status, 400);
    assert(typeof (await r.json()).detalle === "string");
  });
}

Deno.test("405 con POST, aunque falte la clave", async () => {
  const r = await pedir(app(), "/terminologia/sintomas?q=fiebre", { method: "POST" }, false);
  assertEquals(r.status, 405);
  assertEquals(r.headers.get("Allow"), "GET");
});

Deno.test("404 en una ruta inexistente", async () => {
  const r = await pedir(app(), "/terminologia/sintomas/autocompletar?q=fie");
  assertEquals(r.status, 404);
  assertEquals(await r.json(), { detalle: "Ruta inexistente" });
});

Deno.test("503 si la base no responde", async () => {
  const r = await pedir(app(repositorio({ falla: new ErrorDeBase("sin conexión") })), "/terminologia/sintomas?q=fiebre");
  assertEquals(r.status, 503);
  assertEquals(await r.json(), { detalle: "La base de datos no responde" });
});

Deno.test("500 sin detalles internos ante un error inesperado", async () => {
  const r = await pedir(app(repositorio({ falla: new Error("columna inexistente") })), "/terminologia/sintomas?q=fiebre");
  assertEquals(r.status, 500);
  assertEquals(await r.json(), { detalle: "Error inesperado" });
});

Deno.test("OpenAPI y Swagger sin clave", async () => {
  const a = app();
  const doc = await pedir(a, "/terminologia/openapi.json", {}, false);
  assertEquals(doc.status, 200);
  const spec = await doc.json();
  assert(spec.paths["/terminologia/sintomas"].get);
  assertEquals(spec.components.securitySchemes.ApiKey.name, "X-API-Key");
  assertEquals((await pedir(a, "/terminologia/docs", {}, false)).status, 200);
});

Deno.test("CORS: el preflight acepta x-region y X-API-Key", async () => {
  const r = await app().request("/terminologia/sintomas?q=fiebre", {
    method: "OPTIONS",
    headers: { Origin: "https://otro-grupo.example", "Access-Control-Request-Method": "GET",
               "Access-Control-Request-Headers": "x-api-key,x-region" },
  });
  const permitidos = (r.headers.get("Access-Control-Allow-Headers") ?? "").toLowerCase();
  assert(permitidos.includes("x-region") && permitidos.includes("x-api-key"), permitidos);
});

Deno.test("OpenAPI declara x-region con us-east-1 por defecto", async () => {
  const spec = await (await pedir(app(), "/terminologia/openapi.json", {}, false)).json();
  const param = spec.paths["/terminologia/sintomas"].get.parameters.find((p: { name: string }) => p.name === "x-region");
  assertEquals([param.in, param.schema.default], ["header", "us-east-1"]);
});

Deno.test("forceFunctionRegion en la URL no rompe la validación", async () => {
  const r = await pedir(app(repositorio({ exacta: [fila("1")] })), "/terminologia/sintomas?q=fiebre&forceFunctionRegion=us-east-1");
  assertEquals(r.status, 200);
});

Deno.test("CORS: openapi.json se puede leer desde otra Swagger UI", async () => {
  const r = await pedir(app(), "/terminologia/openapi.json", { headers: { Origin: "null" } }, false);
  assertEquals(r.status, 200);
  assertEquals(r.headers.get("Access-Control-Allow-Origin"), "*");
});

Deno.test("CORS: la respuesta permite cualquier origen", async () => {
  const r = await pedir(app(), "/terminologia/sintomas?q=fiebre", { headers: { Origin: "https://otro-grupo.example" } });
  assertEquals(r.headers.get("Access-Control-Allow-Origin"), "*");
});

// --- Cascada -----------------------------------------------------------------------------------

const opciones = (fallas: unknown[] = []) => ({ refset: "r", alFallarSemantica: (e: unknown) => fallas.push(e) });

Deno.test("exacta se completa con prefijo y corta la cascada (API-21)", async () => {
  const repo = repositorio({
    exacta: [fila("1")],
    prefijo: [fila("1"), fila("4"), fila("5")],
    lexica: [{ ...fila("2"), similitud: 0.6 }],
  });
  const s = semanticaFija([sem("3")]);
  const r = await buscarSintomas("fiebre", 10, repo, s, opciones());
  assertEquals(r.map((c) => [c.sctid, c.estrategia]), [["1", "exacta"], ["4", "prefijo"], ["5", "prefijo"]]);
  assertEquals(repo.llamadas, ["exacta", "prefijo"]);
  assertEquals(s.llamado, 0);
});

Deno.test("exacta + prefijo respetan el límite", async () => {
  const repo = repositorio({ exacta: [fila("1")], prefijo: [fila("1"), fila("4"), fila("5")] });
  const r = await buscarSintomas("fiebre", 2, repo, semanticaFija([]), opciones());
  assertEquals(r.map((c) => c.sctid), ["1", "4"]);
});

Deno.test("prefijo y léxica combinadas, sin repetir conceptos, el prefijo primero", async () => {
  const repo = repositorio({ prefijo: [fila("1")], lexica: [{ ...fila("1"), similitud: 0.9 }, { ...fila("2"), similitud: 0.85 }] });
  const s = semanticaFija([sem("9")]);
  const r = await buscarSintomas("fieb", 10, repo, s, opciones());
  assertEquals(r.map((c) => [c.sctid, c.estrategia]), [["1", "prefijo"], ["2", "lexica"]]);
  assertEquals(s.llamado, 0, "con similitud léxica >= 0,80 no se llama a la semántica");
});

Deno.test("semántica cuando la mejor léxica es menor a 0,80", async () => {
  const s = semanticaFija([sem("2"), sem("3")]);
  const r = await buscarSintomas("me falta el aire", 10, repositorio({ lexica: [{ ...fila("2"), similitud: 0.55 }] }), s, opciones());
  assertEquals(r.map((c) => [c.sctid, c.estrategia]), [["2", "lexica"], ["3", "semantica"]]);
});

Deno.test("semántica cuando no hubo nada antes, y respeta el límite", async () => {
  const r = await buscarSintomas("chuchos", 2, repositorio(), semanticaFija([sem("1"), sem("2"), sem("3")]), opciones());
  assertEquals(r.map((c) => c.sctid), ["1", "2"]);
});

Deno.test("si falla el modelo, responde con las otras capas y lo registra", async () => {
  const fallas: unknown[] = [];
  const r = await buscarSintomas("fieb", 10, repositorio({ prefijo: [fila("1")] }), semanticaFija(new Error("modelo")), opciones(fallas));
  assertEquals(r.map((c) => c.estrategia), ["prefijo"]);
  assertEquals(fallas.length, 1);
});

Deno.test("la degradación también llega por HTTP como 200", async () => {
  const eventos: Record<string, unknown>[] = [];
  const r = await pedir(app(repositorio({ prefijo: [fila("1")] }), semanticaFija(new Error("modelo")), eventos), "/terminologia/sintomas?q=fieb");
  assertEquals(r.status, 200);
  assert(eventos.some((e) => e.evento === "semantica_no_disponible"));
});

// --- Capa semántica ----------------------------------------------------------------------------

const filaVector = (sctid: string, texto: string, ...valores: number[]): FilaVector => ({
  sctid, termino_preferido: `pref ${sctid}`, texto, origen: texto.startsWith("col:") ? "coloquial" : "snomed",
  vector: vector(...valores),
});

Deno.test("índice: orden por coseno, un candidato por concepto y umbral", () => {
  const indice = IndiceSemantico.desdeFilas([
    filaVector("A", "a1", 1, 0, 0), filaVector("A", "a2", 0.9, 0.1, 0), filaVector("B", "b", 0, 1, 0),
    filaVector("C", "col: c", 0.7, 0.7, 0),
  ]);
  const consulta = new Float32Array(new Uint8Array(vector(1, 0.2, 0)).buffer);
  const r = indice.buscar(consulta, 10, 0.1);
  assertEquals(r.map((c) => c.sctid), ["A", "C", "B"]);
  assertEquals(r[0].termino_coincidente, "a2"); // (0.9, 0.1) está más cerca de (1, 0.2) que (1, 0)
  assertEquals(r[1].origen, "coloquial");
  assertEquals(indice.buscar(consulta, 10, 0.5).map((c) => c.sctid), ["A", "C"]);
});

Deno.test("índice vacío no devuelve nada", async () => {
  const capa = new CapaSemantica(repositorio(), { codificar: () => Promise.resolve(new Float32Array(3)) }, "r", "m", 0);
  assertEquals(await capa.buscar("algo", 5), []);
});

Deno.test("RN01: un concepto rechazado después de cargar los vectores no sale", async () => {
  const repo = repositorio({
    vectores: [filaVector("A", "a", 1, 0), filaVector("B", "b", 0.9, 0.1)],
    noDisponibles: ["A"],
  });
  const capa = new CapaSemantica(repo, { codificar: () => Promise.resolve(new Float32Array([1, 0])) }, "r", "m", 0);
  const r = await capa.buscar("algo", 5);
  assertEquals(r.map((c) => c.sctid), ["B"]);
  assert(repo.llamadas.includes("disponibles"));
});

Deno.test("los vectores se cargan una vez por worker", async () => {
  const repo = repositorio({ vectores: [filaVector("A", "a", 1, 0)] });
  const capa = new CapaSemantica(repo, { codificar: () => Promise.resolve(new Float32Array([1, 0])) }, "r", "m", 0);
  await capa.buscar("uno", 5);
  await capa.buscar("dos", 5);
  assertEquals(repo.llamadas.filter((l) => l === "vectores").length, 1);
});

Deno.test("claves: formato inválido", () => {
  let error = "";
  try { leerClaves("sin-separador"); } catch (e) { error = String(e); }
  assert(error.includes("nombre:clave"));
});

Deno.test("claves: una variable por consumidor, junto con la lista anterior", () => {
  const claves = clavesDelEntorno({
    SNOMED_API_KEY_GRUPO1: " clave-uno ",
    SNOMED_API_KEY_CALENTADOR: "clave-ping",
    SNOMED_API_KEY_VACIA: "  ",
    SNOMED_API_KEYS: "orquestador:clave-core",
    OTRA_VARIABLE: "no-es-clave",
  });
  assertEquals(Object.fromEntries(claves), {
    "clave-core": "orquestador", "clave-uno": "grupo1", "clave-ping": "calentador",
  });
});

Deno.test("claves: sin variables no hay ninguna", () => {
  assertEquals(clavesDelEntorno({}).size, 0);
});

// ---------- Descarga del modelo (API-22) ----------

const BASE_MODELOS = "https://huggingface.co/equipo/modelos/resolve/abc123";

function buscadorFalso(archivos: Record<string, string>) {
  const pedidos: { url: string; autorizacion: string | null }[] = [];
  const buscar = (url: string, init?: RequestInit) => {
    pedidos.push({ url, autorizacion: new Headers(init?.headers).get("Authorization") });
    const cuerpo = archivos[url];
    return Promise.resolve(cuerpo === undefined ? new Response("no", { status: 404 }) : new Response(cuerpo));
  };
  return { buscar, pedidos };
}

Deno.test("modelo: descarga los archivos del modelo con el token", async () => {
  const url = `${BASE_MODELOS}/e5/config.json`;
  const { buscar, pedidos } = buscadorFalso({ [url]: "{}" });
  const respuesta = await crearCacheDelModelo(BASE_MODELOS, "e5", "tok", buscar).match(url);
  assertEquals(await respuesta!.text(), "{}");
  assertEquals(pedidos, [{ url, autorizacion: "Bearer tok" }]);
});

Deno.test("modelo: sin token no manda Authorization", async () => {
  const url = `${BASE_MODELOS}/e5/config.json`;
  const { buscar, pedidos } = buscadorFalso({ [url]: "{}" });
  assert(await crearCacheDelModelo(`${BASE_MODELOS}/`, "e5", undefined, buscar).match(url));
  assertEquals(pedidos[0].autorizacion, null);
});

Deno.test("modelo: el token de Hugging Face no se manda a otro host", async () => {
  const base = "https://ref.supabase.co/storage/v1/object/public/modelos";
  const url = `${base}/e5/config.json`;
  const { buscar, pedidos } = buscadorFalso({ [url]: "{}" });
  assert(await crearCacheDelModelo(base, "e5", "tok", buscar).match(url));
  assertEquals(pedidos[0].autorizacion, null);
});

Deno.test("modelo: ignora rutas locales y URLs de otro modelo o host", async () => {
  const { buscar, pedidos } = buscadorFalso({});
  const cache = crearCacheDelModelo(BASE_MODELOS, "e5", "tok", buscar);
  for (const clave of ["/models/e5/config.json", `${BASE_MODELOS}/otro/config.json`, "https://otro.host/e5/config.json"]) {
    assertEquals(await cache.match(clave), undefined);
  }
  assertEquals(pedidos.length, 0);
});

Deno.test("modelo: un archivo que no existe queda para transformers.js", async () => {
  const { buscar } = buscadorFalso({});
  assertEquals(await crearCacheDelModelo(BASE_MODELOS, "e5", "tok", buscar).match(`${BASE_MODELOS}/e5/opcional.json`), undefined);
});

Deno.test("modelo: une el .onnx fp16 partido, con token en cada parte", async () => {
  const onnx = `${BASE_MODELOS}/e5/onnx/model_fp16.onnx`;
  const { buscar, pedidos } = buscadorFalso({
    [`${onnx}.partes.json`]: JSON.stringify({ bytes: 6, partes: [{ archivo: "model_fp16.onnx.parte0", bytes: 3 }, { archivo: "model_fp16.onnx.parte1", bytes: 3 }] }),
    [`${onnx}.parte0`]: "abc",
    [`${onnx}.parte1`]: "def",
  });
  const respuesta = await crearCacheDelModelo(BASE_MODELOS, "e5", "tok", buscar).match(onnx);
  assertEquals(respuesta!.headers.get("Content-Length"), "6");
  assertEquals(await respuesta!.text(), "abcdef");
  assertEquals(pedidos.map((p) => p.autorizacion), ["Bearer tok", "Bearer tok", "Bearer tok"]);
});
