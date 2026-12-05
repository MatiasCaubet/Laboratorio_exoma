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

export const OPCIONES_ESTADO_ESTUDIO = [
  { value: '', label: 'Todos los estados' },
  ...ESTADOS_ESTUDIO.map((estado) => ({ value: estado, label: estado })),
];
