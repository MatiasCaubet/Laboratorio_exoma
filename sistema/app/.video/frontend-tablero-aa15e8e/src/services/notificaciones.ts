// Llamadas de la bandeja del Administrativo y de los Avisos internos (fase 12).
// Contrato: sistema/app/notificaciones/controller.py.
import { api } from './api';
import type { AvisoInterno, ElementoBandeja, GrupoBandeja, Pagina, RespuestaChatbot } from '@/types';

const BASE = '/notificaciones';

export const notificacionesService = {
  bandeja: () => api.get<GrupoBandeja[]>(`${BASE}/bandeja`),
  elementosBandeja: (grupo: string, pagina = 1) =>
    api.get<Pagina<ElementoBandeja>>(`${BASE}/bandeja/${encodeURIComponent(grupo)}?page=${pagina}`),
  misAvisos: (pagina = 1) => api.get<Pagina<AvisoInterno>>(`${BASE}/mis-avisos?page=${pagina}`),
  /** Chatbot de pacientes (ESC-34): el backend reenvía al módulo 8; el token nunca llega al navegador. */
  consultarChatbot: (mensaje: string, conversacionId: string | null) =>
    api.post<RespuestaChatbot>('/chatbot/', { mensaje, conversacion_id: conversacionId }),
};
