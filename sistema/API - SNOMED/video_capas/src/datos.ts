// Contenido del video. Términos, SCTID, estrategias y similitudes copiados de
// respuestas reales de la API (consultadas el 31/10/2026 con limite=3 y 20).
// En el espacio 2D se rotula el termino_coincidente (texto indexado) y, si
// difiere, el término preferido entre paréntesis, como en la tarjeta.
// Las frases explicativas salen de API_SNOMED_presentacion.pptx (diap. 5-11 y 14).

export const CAPAS = [
  { nombre: "Capa 1 · Directa", que: "exacta · prefijo · índice en la base" },
  { nombre: "Capa 2 · Léxica", que: "trigramas · tolera errores de tipeo" },
  { nombre: "Capa 3 · Semántica", que: "modelo E5 · compara significados" },
];

export type Tarjeta = {
  termino: string;
  sctid: string;
  estrategia: string;
  similitud: string;
  origen: string;
  coincide?: string;
  tambien: string[];
};

export const EJEMPLOS: {
  subtitulo: string;
  tarjeta: Tarjeta;
}[] = [
  {
    subtitulo: "EJEMPLO 1 DE 3 · TÉRMINO BIEN ESCRITO",
    tarjeta: {
      termino: "fiebre",
      sctid: "386661006",
      estrategia: "exacta",
      similitud: "—",
      origen: "snomed",
      tambien: ["fiebre baja (prefijo)", "fiebre bifásica (prefijo)"],
    },
  },
  {
    subtitulo: "EJEMPLO 2 DE 3 · CON UN ERROR DE TIPEO",
    tarjeta: {
      termino: "dolor abdominal",
      sctid: "21522001",
      estrategia: "lexica",
      similitud: "0,83",
      origen: "snomed",
      tambien: ["dolor abdominal agudo · 0,65", "dolor abdominal central · 0,60"],
    },
  },
  {
    subtitulo: "EJEMPLO 3 DE 3 · EN LENGUAJE COLOQUIAL",
    tarjeta: {
      termino: "escalofríos",
      sctid: "43724002",
      estrategia: "semantica",
      similitud: "0,96",
      origen: "coloquial",
      coincide: "«chuchos de frío»",
      tambien: ["psicroalgia · 0,91", "fiebre · 0,91"],
    },
  },
];

// Trigramas de «abdominall» con el relleno de pg_trgm (« · » = espacio).
// Los 9 primeros también están en «abdominal»; «all» y «ll·» no.
export const TRIGRAMAS = ["··a", "·ab", "abd", "bdo", "dom", "omi", "min", "ina", "nal", "all", "ll·"];
export const TRIGRAMAS_COMPARTIDOS = 9;

// Ilustración 2D del espacio semántico (el real tiene 384 dimensiones).
// Los dos vecinos con 0,91 están a la misma distancia de la consulta.
// Similitudes reales de la consulta «tengo chuchos de frio».
export const VECINOS = [
  // (x, y): punto; (lx, ly): esquina de la etiqueta; der: etiqueta alineada a la derecha de lx
  { texto: "chuchos de frío", sim: "0,96", x: 222, y: 190, lx: 234, ly: 168, der: false, destacado: true },
  { texto: "sensación de frío dolorosa (psicroalgia)", sim: "0,91", x: 121, y: 148, lx: 40, ly: 112, der: false },
  { texto: "tengo temperatura (fiebre)", sim: "0,91", x: 264, y: 334, lx: 248, ly: 340, der: true },
];

export const PUNTOS_LEJANOS = [
  [40, 40], [150, 30], [330, 60], [385, 120], [30, 230], [100, 300],
  [140, 350], [350, 360], [390, 300], [60, 270], [250, 370], [320, 250],
  [200, 40], [20, 290], [300, 20], [385, 340],
];

// Leyendas inferiores: [desde, hasta, texto]. «**…**» resalta.
export const LEYENDAS: [number, number, string][] = [
  [190, 300, "Va de lo más **barato y seguro** a lo más **caro y difuso**."],
  [300, 372, "El médico escribe el síntoma tal cual."],
  [372, 440, "La consulta entra por la **capa 1**."],
  [440, 630, "Coincidencia exacta → **corta en la capa 1**. Las capas 2 y 3 no se ejecutan."],
  [630, 740, "Ahora con una letra de más: «abdominal**l**»."],
  [740, 800, "La capa 1 no encuentra el término exacto ni un prefijo…"],
  [800, 942, "…así que **baja a la capa 2**: compara grupos de 3 letras."],
  [942, 1050, "Similitud 0,83 ≥ 0,80 → **corta en la capa 2**. La capa 3 no hace falta."],
  [1050, 1160, "Ahora como lo diría un paciente."],
  [1160, 1300, "Ningún síntoma se le parece **ni exacto ni en letras**…"],
  [1300, 1462, "…así que **baja a la capa 3**: compara **significados**, no letras."],
  [1462, 1560, "Resuelve la **capa 3**. Es una sugerencia: **el médico elige**."],
];
