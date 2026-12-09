// Botones de simulación de la demo (solo Administrativo). Contrato: sistema/app/simulaciones/controller.py.
import { api } from './api';

const BASE = '/simulaciones';

interface Resultado { mensaje: string }

export type TareaSimulada = 'inasistencias' | 'retiros-fedex' | 'autorizaciones-ministerio' | 'plazos-vencidos' | 'avisos' | 'feriados';

export const simulacionesService = {
  estado: () => api.get<{ activas: boolean }>(`${BASE}/estado`),
  ejecutar: (tarea: TareaSimulada) => api.post<Resultado>(`${BASE}/${tarea}`, {}),
};
