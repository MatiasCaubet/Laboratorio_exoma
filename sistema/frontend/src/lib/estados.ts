// Estados del Estudio en su orden de avance, con las etiquetas completas N-01 (backend: estudios/estados.py).
// Única lista para filtros y líneas de tiempo del frontend.
export const ESTADOS_ESTUDIO = [
  'Creado',
  'Por pagar',
  'Pendiente de autorización',
  'Turno sacado',
  'Listo para retirar',
  'En viaje a la Facility de secuenciación',
  'Siendo procesado en la Facility de secuenciación',
  'Datos crudos recibidos desde la Facility de secuenciación',
  'En análisis de un bioinformático',
  'Informado',
] as const;

// Estados anteriores al turno: con habilitación económica el pago ya está resuelto y sigue la reserva (D-28).
export const ESTADOS_PREVIOS_AL_TURNO: readonly string[] = ['Creado', 'Por pagar', 'Pendiente de autorización'];

// Etiqueta para el Paciente: con el pago resuelto y sin turno muestra la habilitación, no «Por pagar» (D-35, D-52).
// Es presentación derivada, no un estado.
export function etiquetaEstado(estado: string, habilitado: boolean): string {
  return habilitado && ESTADOS_PREVIOS_AL_TURNO.includes(estado) ? 'Habilitación económica completa' : estado;
}

export const OPCIONES_ESTADO_ESTUDIO = [
  { value: '', label: 'Todos los estados' },
  ...ESTADOS_ESTUDIO.map((estado) => ({ value: estado, label: estado })),
];
