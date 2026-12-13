import type { PatologiaSugerida } from '@/types';

export interface ControlSolicitud {
  current: number;
}

/** Invalida inmediatamente cualquier respuesta anterior y devuelve el pedido vigente. */
export function avanzarSolicitud(control: ControlSolicitud): number {
  control.current += 1;
  return control.current;
}

export function esSolicitudVigente(control: ControlSolicitud, pedido: number): boolean {
  return control.current === pedido;
}

/** Conserva las Patologías manuales agregadas mientras la instantánea del Paciente estaba cargando. */
export function fusionarPatologiasPrecargadas(
  precargadas: PatologiaSugerida[],
  actuales: PatologiaSugerida[],
): PatologiaSugerida[] {
  const idsPrecargadas = new Set(precargadas.map((patologia) => patologia.id_patologia));
  return [
    ...precargadas,
    ...actuales.filter((patologia) => !idsPrecargadas.has(patologia.id_patologia)),
  ];
}
