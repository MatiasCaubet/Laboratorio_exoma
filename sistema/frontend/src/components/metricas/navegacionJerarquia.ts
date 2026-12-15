// Navegación de una jerarquía (roll-up y drill-down): transiciones entre niveles y ruta de miembros elegidos.
import type { CategoriaNiveles } from '@/types/metricas';

/** Estado de navegación de una jerarquía y sus transiciones: el clic en un miembro lo suma a la ruta y baja un nivel. */
export interface VistaCategoria {
  jerarquia: string;
  nivel: string;
  filtros: { nivel: string; valor: string }[];
}

const indiceDe = (c: CategoriaNiveles, nivel: string) => c.niveles.findIndex((n) => n.clave === nivel);

export function vistaDe(c: CategoriaNiveles): VistaCategoria {
  return { jerarquia: c.jerarquia, nivel: c.nivel, filtros: c.ruta.map((r) => ({ nivel: r.nivel, valor: r.valor })) };
}

export function subir(c: CategoriaNiveles): VistaCategoria {
  const i = indiceDe(c, c.nivel);
  // Al subir se suelta el miembro elegido en el nivel al que se vuelve.
  const nivel = c.niveles[Math.max(0, i - 1)].clave;
  return { jerarquia: c.jerarquia, nivel, filtros: c.ruta.filter((r) => indiceDe(c, r.nivel) < i - 1).map((r) => ({ nivel: r.nivel, valor: r.valor })) };
}

export function bajar(c: CategoriaNiveles, miembro?: string): VistaCategoria {
  const i = indiceDe(c, c.nivel);
  const filtros = c.ruta.map((r) => ({ nivel: r.nivel, valor: r.valor }));
  if (miembro !== undefined && c.nivel !== 'total') filtros.push({ nivel: c.nivel, valor: miembro });
  return { jerarquia: c.jerarquia, nivel: c.niveles[Math.min(c.niveles.length - 1, i + 1)].clave, filtros };
}

/** Miga de pan: vuelve al nivel anterior al elegido en `indice` (0 = todos). */
export function irA(c: CategoriaNiveles, indice: number): VistaCategoria {
  const filtros = c.ruta.slice(0, indice).map((r) => ({ nivel: r.nivel, valor: r.valor }));
  const destino = indice < c.ruta.length ? c.ruta[indice].nivel : c.nivel;
  return { jerarquia: c.jerarquia, nivel: destino, filtros };
}
