import { loadFont as cargarInter } from "@remotion/google-fonts/Inter";
import { loadFont as cargarMono } from "@remotion/google-fonts/JetBrainsMono";

export const { fontFamily: SANS } = cargarInter("normal", {
  weights: ["400", "500", "600", "700", "800"],
  subsets: ["latin", "latin-ext"],
});
export const { fontFamily: MONO } = cargarMono("normal", {
  weights: ["400", "600", "700"],
  subsets: ["latin", "latin-ext"],
});

// Paleta: fondo azul noche como el video de referencia; un color por capa,
// tomado de los acentos 1-3 del tema de API_SNOMED_presentacion.pptx
// (0E7C86, B05E00, 6B4FBB), aclarados para leerse sobre fondo oscuro.
export const C = {
  fondo: "#0A1220",
  panel: "#101B2D",
  panelClaro: "#16243A",
  borde: "#24344D",
  texto: "#E8EEF6",
  tenue: "#8C9DB5",
  muyTenue: "#55657D",
  ok: "#3DD68C",
  falla: "#F2685A",
  capas: ["#2BB8C4", "#F0A23B", "#A08AF7"],
};

// Geometría (1920×1080)
export const G = {
  capaX: 560,
  capaAncho: 820,
  capaAlto: 190,
  capaY: [262, 476, 690],
  entradaY: 140,
  entradaAlto: 72,
  derX: 1440,
  derAncho: 410,
};
