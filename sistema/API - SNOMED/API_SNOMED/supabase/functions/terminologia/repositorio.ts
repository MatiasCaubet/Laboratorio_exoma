// Acceso a PostgreSQL con postgres.js, directo y no por PostgREST: las tablas tienen RLS sin
// políticas y la API REST de Supabase no las expone (API-10). Solo llama a las funciones SQL de
// la migración 0003, las mismas que usan los servicios Python.
import postgres from "postgres";

import type { FilaLexica, FilaTermino, FilaVector, Repositorio } from "./tipos.ts";
import { ErrorDeBase } from "./tipos.ts";

export function crearRepositorio(url: string): Repositorio {
  // prepare: false para funcionar también detrás del pooler de transacciones de Supabase.
  const sql = postgres(url, { prepare: false, max: 3, idle_timeout: 20, connect_timeout: 10 });

  // Un error del servidor (SQL) es un 500; no poder conectarse es un 503.
  async function consultar<T>(consulta: () => Promise<T>): Promise<T> {
    try {
      return await consulta();
    } catch (error) {
      if (error instanceof postgres.PostgresError) throw error;
      throw new ErrorDeBase(`La base no responde: ${error instanceof Error ? error.message : error}`);
    }
  }

  return {
    exacta: (consulta, refset, limite) =>
      consultar(() =>
        sql<FilaTermino[]>`SELECT sctid, termino_preferido, termino_coincidente
                             FROM buscar_exacta(${consulta}, ${refset}, ${limite}::int)`
      ),
    prefijo: (consulta, refset, limite) =>
      consultar(() =>
        sql<FilaTermino[]>`SELECT sctid, termino_preferido, termino_coincidente
                             FROM buscar_prefijo(${consulta}, ${refset}, ${limite}::int)`
      ),
    lexica: (consulta, refset, limite, similitudMin) =>
      consultar(async () => {
        const filas = await sql<FilaLexica[]>`
          SELECT sctid, termino_preferido, termino_coincidente, similitud
            FROM buscar_lexica(${consulta}, ${refset}, ${limite}::int, ${similitudMin}::real)`;
        return filas.map((f) => ({ ...f, similitud: Number(f.similitud) }));
      }),
    vectores: (refset, modelo) =>
      consultar(() =>
        sql<FilaVector[]>`SELECT sctid, termino_preferido, texto, origen, vector
                            FROM vectores_semanticos(${refset}, ${modelo})`
      ),
    disponibles: (refset, sctids) =>
      consultar(async () => {
        if (!sctids.length) return new Set<string>();
        const filas = await sql<{ sctid: string }[]>`
          SELECT sctid FROM sintomas_disponibles(${refset}) WHERE sctid = ANY(${sctids}::varchar[])`;
        return new Set(filas.map((f) => f.sctid));
      }),
  };
}
