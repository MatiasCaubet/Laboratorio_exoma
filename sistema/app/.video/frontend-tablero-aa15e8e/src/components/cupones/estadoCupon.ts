import type { Cupon } from '@/types';

const ETIQUETA_ESTADO: Record<string, string> = {
  disponible: 'Disponible',
  medico: 'Asignado a médico',
  paciente: 'Asignado a paciente',
  usado: 'Usado',
};

const VARIANTE_ESTADO: Record<string, 'success' | 'default' | 'urgent' | 'muted'> = {
  disponible: 'success',
  medico: 'default',
  paciente: 'urgent',
  usado: 'muted',
};

export const etiquetaEstadoCupon = (estado: string) => ETIQUETA_ESTADO[estado] ?? estado;
export const varianteEstadoCupon = (estado: string) => VARIANTE_ESTADO[estado] ?? 'default';

export const formatearFechaCupon = (fecha: string) =>
  new Date(fecha).toLocaleDateString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric' });

/** Un cupón usado ya no vence: la marca solo aplica a los que siguen sin canjear. */
export const cuponVencido = (cupon: Cupon) => cupon.estado !== 'usado' && new Date(cupon.fecha_vencimiento) < new Date();
