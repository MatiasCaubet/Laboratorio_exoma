// Capa 3, parte online (SEM-01): vectores en memoria, similitud coseno, un candidato por concepto.
//
// Los vectores se cargan una vez por worker (2217 × 384 con el subconjunto de 1500 síntomas). Como tienen largo 1, el
// coseno es el producto escalar. Igual que `vectores @ q` en el laboratorio de Python.
import type { Candidato, Codificador, FilaVector, Repositorio } from "./tipos.ts";

export const PREFIJO = "query: "; // E5 en tarea simétrica: el mismo prefijo que al indexar

export class IndiceSemantico {
  private constructor(
    readonly dimension: number,
    private readonly matriz: Float32Array, // N filas × dimension, contiguas
    private readonly filas: Omit<FilaVector, "vector">[],
  ) {}

  get tamano(): number {
    return this.filas.length;
  }

  static desdeFilas(filas: FilaVector[]): IndiceSemantico {
    const dimension = filas.length ? filas[0].vector.byteLength / 4 : 0;
    const matriz = new Float32Array(filas.length * dimension);
    filas.forEach((fila, i) => {
      // Copia: el Uint8Array puede no estar alineado a 4 bytes dentro de su buffer.
      const copia = new Uint8Array(fila.vector).buffer;
      matriz.set(new Float32Array(copia), i * dimension);
    });
    return new IndiceSemantico(
      dimension,
      matriz,
      filas.map(({ vector: _vector, ...resto }) => resto),
    );
  }

  /** Candidatos ordenados de mayor a menor coseno, uno por SCTID, con coseno >= umbral. */
  buscar(consulta: Float32Array, limite: number, umbral: number): Candidato[] {
    if (consulta.length !== this.dimension) {
      throw new Error(`El vector de la consulta tiene ${consulta.length} dimensiones y el índice ${this.dimension}`);
    }
    const puntajes = new Float32Array(this.filas.length);
    for (let i = 0; i < this.filas.length; i++) {
      let suma = 0;
      const base = i * this.dimension;
      for (let j = 0; j < this.dimension; j++) suma += this.matriz[base + j] * consulta[j];
      puntajes[i] = suma;
    }
    const orden = Array.from(puntajes.keys()).sort((a, b) => puntajes[b] - puntajes[a]);

    const candidatos: Candidato[] = [];
    const vistos = new Set<string>();
    for (const i of orden) {
      if (puntajes[i] < umbral) break; // ordenado: los que siguen tampoco pasan
      const fila = this.filas[i];
      if (vistos.has(fila.sctid)) continue; // varias descripciones del mismo concepto
      vistos.add(fila.sctid);
      candidatos.push({
        sctid: fila.sctid,
        termino_preferido: fila.termino_preferido,
        termino_coincidente: fila.texto,
        estrategia: "semantica",
        similitud: Math.round(puntajes[i] * 10_000) / 10_000,
        origen: fila.origen,
      });
      if (candidatos.length === limite) break;
    }
    return candidatos;
  }
}

/** Capa 3 completa: carga perezosa del índice, vector de la consulta y filtro RN01 por request. */
export class CapaSemantica {
  private indice: Promise<IndiceSemantico> | null = null;

  constructor(
    private readonly repositorio: Repositorio,
    private readonly codificador: Codificador,
    private readonly refset: string,
    private readonly modelo: string,
    private readonly umbral: number,
  ) {}

  private cargarIndice(): Promise<IndiceSemantico> {
    this.indice ??= this.repositorio.vectores(this.refset, this.modelo).then(IndiceSemantico.desdeFilas);
    // Si falla, el próximo request vuelve a intentar.
    this.indice.catch(() => (this.indice = null));
    return this.indice;
  }

  async buscar(consulta: string, limite: number): Promise<Candidato[]> {
    // Sin normalizar(): el modelo entiende tildes y mayúsculas (SEM-01, diverge de API-06).
    const [indice, vector] = await Promise.all([
      this.cargarIndice(),
      this.codificador.codificar(PREFIJO + consulta),
    ]);
    if (indice.tamano === 0) return [];
    // Se piden de más porque el filtro RN01 puede descartar algunos.
    const candidatos = indice.buscar(vector, limite * 2, this.umbral);
    // RN01: los vectores en memoria pueden ser viejos; un concepto rechazado después de cargarlos
    // no tiene que salir. La consulta es por los pocos SCTID candidatos.
    const vigentes = await this.repositorio.disponibles(this.refset, candidatos.map((c) => c.sctid));
    return candidatos.filter((c) => vigentes.has(c.sctid)).slice(0, limite);
  }
}
