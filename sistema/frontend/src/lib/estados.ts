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

/**
 * Etiqueta para el Paciente: 
 * - Con habilitación económica completa (pago o autorización 100% OS) y sin turno → "Autorizado por OS" si es obra social, "Habilitación económica completa" si es pago particular
 * - Sino muestra el estado real
 * Es presentación derivada, no un estado.
 */
export function etiquetaEstado(estado: string, habilitado: boolean, modalidadEconomica?: string): string {
  if (habilitado && ESTADOS_PREVIOS_AL_TURNO.includes(estado)) {
    // Si la modalidad es obra_social, fue autorizado por obra social
    return modalidadEconomica === 'obra_social' ? 'Autorizado por OS' : 'Habilitación económica completa';
  }
  return estado;
}

export const OPCIONES_ESTADO_ESTUDIO = [
  { value: '', label: 'Todos los estados' },
  ...ESTADOS_ESTUDIO.map((estado) => ({ value: estado, label: estado })),
];

// Opciones para filtros de vista económica del paciente (Presupuesto)
export const OPCIONES_FILTRO_ECONOMICO = [
  { value: 'pendientes', label: 'Pendientes de pago' },
  { value: 'autorizados_os', label: 'Autorizados por OS' },
  { value: 'todos', label: 'Todos' },
];
