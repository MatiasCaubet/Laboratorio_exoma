import type { PacienteResumen } from '@/types';

/** «Apellido, Nombre» de un Paciente; si faltan, su DNI. */
export const nombrePaciente = (p: PacienteResumen | null | undefined) => {
  if (!p) return '—';
  const nombre = [p.apellido, p.nombre].filter(Boolean).join(', ');
  return nombre || (p.dni ? `DNI ${p.dni}` : '—');
};
