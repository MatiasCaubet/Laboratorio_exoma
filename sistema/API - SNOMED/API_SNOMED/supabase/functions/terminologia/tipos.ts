// Tipos compartidos de la Edge Function `terminologia` (contrato: docs/CONTRATO_API.md v2.0).

export type Estrategia = "exacta" | "prefijo" | "lexica" | "semantica";
export type Origen = "snomed" | "coloquial";

export interface Candidato {
  sctid: string; // texto, nunca número (RN04)
  termino_preferido: string; // el que se muestra (RN07)
  termino_coincidente: string;
  estrategia: Estrategia;
  similitud: number | null; // null en exacta y prefijo; no comparable entre estrategias
  origen: Origen;
}

export interface FilaTermino {
  sctid: string;
  termino_preferido: string;
  termino_coincidente: string;
}

export interface FilaLexica extends FilaTermino {
  similitud: number;
}

export interface FilaVector {
  sctid: string;
  termino_preferido: string;
  texto: string;
  origen: Origen;
  vector: Uint8Array; // float32 little-endian, largo 1
}

/** Acceso a datos: las funciones SQL de la migración 0003. */
export interface Repositorio {
  exacta(consulta: string, refset: string, limite: number): Promise<FilaTermino[]>;
  prefijo(consulta: string, refset: string, limite: number): Promise<FilaTermino[]>;
  lexica(consulta: string, refset: string, limite: number, similitudMin: number): Promise<FilaLexica[]>;
  vectores(refset: string, modelo: string): Promise<FilaVector[]>;
  /** De estos SCTID, los que hoy son ofrecibles (RN01). */
  disponibles(refset: string, sctids: string[]): Promise<Set<string>>;
}

/** Convierte un texto en un vector de largo 1 (mismo modelo que el índice). */
export interface Codificador {
  codificar(texto: string): Promise<Float32Array>;
}

/** La base no respondió: se traduce en 503. */
export class ErrorDeBase extends Error {}
