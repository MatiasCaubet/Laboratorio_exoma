import type { PatologiaOut } from '@/types';

/**
 * Une sugeridas nuevas con manuales inferidos (actuales - sugeridas_anteriores),
 * sin duplicados. Mantiene la firma compatible con tests existentes.
 */
export function fusionarPatologiasSeleccionadas(
  nuevasSugeridas: number[],
  actuales: number[],
  sugeridasAnteriores: number[],
): number[] {
  const anteriores = new Set(sugeridasAnteriores);
  const manuales = actuales.filter((id) => !anteriores.has(id));
  return [...new Set([...nuevasSugeridas, ...manuales])];
}

/** El selector no ofrece Patologías ya incluidas, sean sugeridas o manuales. */
export function filtrarPatologiasDisponibles(
  disponibles: PatologiaOut[],
  seleccionadas: number[],
): PatologiaOut[] {
  const ids = new Set(seleccionadas);
  return disponibles.filter((patologia) => !ids.has(patologia.id_patologia));
}
