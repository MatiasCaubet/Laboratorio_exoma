// Cascada de estrategias del endpoint único (API-15, docs/CONTRATO_API.md):
//   1. exacta: si hay resultados, se completan con los de prefijo (los que empiezan igual) y termina (API-21).
//   2. prefijo + léxica, combinadas (el prefijo primero).
//   3. semántica, si no hubo resultados o si la mejor similitud léxica es menor al corte.
// Cada concepto aparece una vez, con la estrategia que lo encontró primero.
import type { Candidato, FilaTermino, Repositorio } from "./tipos.ts";
import { ErrorDeBase } from "./tipos.ts";

export const LEXICO_SIMILITUD_MIN = 0.35; // mismo valor que SNOMED_LEXICO_SIMILITUD_MIN (API-20)
export const LEXICO_CORTE = 0.8; // mismo valor que SNOMED_LEXICO_CORTE
export const MIN_PREFIJO = 3;

export interface CapaSemanticaBuscable {
  buscar(consulta: string, limite: number): Promise<Candidato[]>;
}

export interface Opciones {
  refset: string;
  // Recibe el error de la capa semántica: se registra y la búsqueda sigue sin ella (API-17).
  alFallarSemantica: (error: unknown) => void;
}

const directos = (filas: FilaTermino[], estrategia: "exacta" | "prefijo"): Candidato[] =>
  filas.map((f) => ({ ...f, estrategia, similitud: null, origen: "snomed" }));

function sinRepetidos(candidatos: Candidato[]): Candidato[] {
  const vistos = new Set<string>();
  return candidatos.filter((c) => !vistos.has(c.sctid) && vistos.add(c.sctid));
}

export async function buscarSintomas(
  consulta: string,
  limite: number,
  repositorio: Repositorio,
  semantica: CapaSemanticaBuscable,
  opciones: Opciones,
): Promise<Candidato[]> {
  const { refset } = opciones;
  const exactos = await repositorio.exacta(consulta, refset, limite);
  if (exactos.length) {
    // Los exactos también aparecen entre los de prefijo: se piden de más para completar el límite.
    const prefijos = consulta.length >= MIN_PREFIJO
      ? await repositorio.prefijo(consulta, refset, limite + exactos.length)
      : [];
    return sinRepetidos([...directos(exactos, "exacta"), ...directos(prefijos, "prefijo")]).slice(0, limite);
  }

  const [prefijos, lexicos] = await Promise.all([
    consulta.length >= MIN_PREFIJO ? repositorio.prefijo(consulta, refset, limite) : Promise.resolve([]),
    repositorio.lexica(consulta, refset, limite, LEXICO_SIMILITUD_MIN),
  ]);
  let resultados = sinRepetidos([
    ...directos(prefijos, "prefijo"),
    ...lexicos.map((f): Candidato => ({
      ...f,
      estrategia: "lexica",
      similitud: Math.round(f.similitud * 10_000) / 10_000,
      origen: "snomed",
    })),
  ]);

  const mejorLexica = Math.max(0, ...lexicos.map((f) => f.similitud));
  if (resultados.length === 0 || mejorLexica < LEXICO_CORTE) {
    try {
      resultados = sinRepetidos([...resultados, ...(await semantica.buscar(consulta, limite))]);
    } catch (error) {
      if (error instanceof ErrorDeBase) throw error; // la base caída es un 503, no una degradación
      opciones.alFallarSemantica(error);
    }
  }
  return resultados.slice(0, limite);
}
