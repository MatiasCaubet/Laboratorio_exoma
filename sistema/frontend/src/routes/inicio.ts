// Pantalla de inicio de cada rol: a dónde lleva el logo, el ítem «Inicio» y la ruta «/» (decisión del usuario del
// 2026-12-04: la pantalla principal actual de cada rol). Única fuente; antes estaba copiada en tres archivos.
import type { Usuario } from '@/types';

export const INICIO_POR_ROL: Record<string, string> = {
  medico: '/medico/estudios',
  paciente: '/paciente/presupuesto',
  administrativo: '/admin/bandeja',
  transportista: '/transportista/recorrido',
  bioinformatico: '/bioinformatico/bandeja',
  gerente: '/gerente/catalogo',
  director: '/director/tablero',
};

/** Inicio del usuario; sin sesión, el login. */
export function inicioDe(user: Pick<Usuario, 'rol'> | null | undefined): string {
  if (!user) return '/login';
  return INICIO_POR_ROL[user.rol] ?? '/avisos';
}
