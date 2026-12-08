// Llamadas del módulo extracciones (fase 09). Contrato: sistema/app/extracciones/controller.py.
import { api } from './api';
import type { AvisoMuestra, CentroExtraccion, EstudioTurno, FeriadoTurno, Pagina, TurnoExtraccion } from '@/types';

const BASE = '/extracciones';

export const extraccionesService = {
  misEstudios: () => api.get<EstudioTurno[]>(`${BASE}/mis-estudios`),
  centros: () => api.get<CentroExtraccion[]>(`${BASE}/centros`),
  feriados: (desde: string, hasta: string) =>
    api.get<FeriadoTurno[]>(`${BASE}/feriados?desde=${desde}&hasta=${hasta}`),
  disponibilidad: (idCentro: number, fecha: string) =>
    api.get<string[]>(`${BASE}/centros/${idCentro}/disponibilidad?fecha=${fecha}`),
  reservar: (idEstudio: number, idCentro: number, fechaHora: string) =>
    api.post<TurnoExtraccion>(`${BASE}/estudios/${idEstudio}/turnos`, { id_centro: idCentro, fecha_hora: fechaHora }),
  cancelar: (idTurno: number) => api.post<TurnoExtraccion>(`${BASE}/turnos/${idTurno}/cancelacion`, {}),
  descargarOrden: (idTurno: number) =>
    api.descargar(`${BASE}/turnos/${idTurno}/orden.pdf`, `orden-extraccion-${idTurno}.pdf`),
  descargarConsentimiento: (idTurno: number) =>
    api.descargar(`${BASE}/turnos/${idTurno}/consentimiento.pdf`, `consentimiento-${idTurno}.pdf`),
  avisos: (pagina = 1) => api.get<Pagina<AvisoMuestra>>(`${BASE}/avisos?page=${pagina}`),
};

export const horaLocal = (iso: string) =>
  new Date(iso).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit' });
