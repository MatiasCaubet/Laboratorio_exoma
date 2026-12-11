// Llamadas del módulo extracciones (fase 09). Contrato: sistema/app/extracciones/controller.py.
import { api } from './api';
import type {
  AvisoMuestra, CentroAdmin, CentroExtraccion, CentroIn, EstudioTurno, FeriadoTurno, Pagina, ProvinciaOut, TurnoExtraccion, TurnoSinAviso,
} from '@/types';

const BASE = '/extracciones';

/** Nombre del Centro con su dirección (los Centros viejos pueden no tener nombre propio). */
export const nombreCentro = (c: Pick<CentroExtraccion, 'nombre' | 'ubicacion'>) =>
  c.nombre && c.nombre !== c.ubicacion ? `${c.nombre} · ${c.ubicacion}` : c.ubicacion;

/** Centros de extracción del Administrativo (alta, edición, desactivación y reactivación). */
export const centrosAdminService = {
  listar: (pagina = 1) => api.get<Pagina<CentroAdmin>>(`${BASE}/admin/centros?page=${pagina}`),
  provincias: () => api.get<ProvinciaOut[]>(`${BASE}/admin/provincias`),
  crear: (datos: CentroIn) => api.post<CentroAdmin>(`${BASE}/admin/centros`, datos),
  editar: (id: number, datos: CentroIn) => api.put<CentroAdmin>(`${BASE}/admin/centros/${id}`, datos),
  desactivar: (id: number) => api.post<CentroAdmin>(`${BASE}/admin/centros/${id}/desactivar`, {}),
  reactivar: (id: number) => api.post<CentroAdmin>(`${BASE}/admin/centros/${id}/reactivar`, {}),
};

/** Simulación de la demo: aviso del centro de extracción registrado por el Administrativo. */
export const avisoCentroService = {
  turnosSinAviso: (pagina = 1) => api.get<Pagina<TurnoSinAviso>>(`${BASE}/simulacion/turnos-sin-aviso?page=${pagina}`),
  registrar: (idTurno: number, volumenMl: string | null) =>
    api.post<AvisoMuestra>(`${BASE}/simulacion/turnos/${idTurno}/aviso-centro`, { volumen_ml: volumenMl }),
};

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
