// Llamadas del módulo pacientes (fase 06). Contrato: sistema/app/pacientes/controller.py.
import { API_BASE, api } from './api';
import type {
  AltaPacientePayload,
  AltaPacienteResultado,
  FamiliarPayload,
  InformacionFamiliar,
  PacienteResumen,
  ParentescosOut,
  PatologiasSugeridasResultado,
  PreconfiguracionEstudio,
  SintomaAltaPayload,
  ReenvioCredenciales,
} from '@/types';

const BASE = '/pacientes';

export const pacientesService = {
  /**
   * Alta de Paciente por el Médico tratante (V01 p.1–2, ESC-03). Si el DNI ya corresponde a un Paciente lo
   * selecciona sin duplicarlo (`existente`). 409 si el DNI, correo o login chocan con otra persona o cuenta.
   * Con `familiares`, la respuesta trae el Familiograma inicial (ESC-04).
   */
  alta: (payload: AltaPacientePayload) => api.post<AltaPacienteResultado>(`${BASE}/`, payload),

  /** D-32: búsqueda por DNI, nombre o apellido, limitada por backend a Pacientes del Médico. */
  buscar: (consulta: string) =>
    api.get<PacienteResumen[]>(`${BASE}/?${new URLSearchParams({ buscar: consulta }).toString()}`),

  /**
   * Vista previa de la Patología sospechada (D-10, D-23, P-19 provisorio). No escribe nada: el alta vuelve a
   * consultar al CDSS. 422 sin síntomas; 503/502 si el CDSS no responde o rechaza el pedido.
   */
  sugerirPatologias: (sintomas: SintomaAltaPayload[]) =>
    api.post<PatologiasSugeridasResultado>(`${BASE}/patologias-sugeridas/`, { sintomas }),

  /** Identificación del Paciente (DNI, nombre y apellido), con el mismo alcance D-32 que `buscar`. */
  obtener: (idPaciente: number) => api.get<PacienteResumen>(`${BASE}/${idPaciente}`),

  /** Precarga Patologías del Paciente y obtiene sus Genes con Apigen en Alta Estudio. */
  preconfiguracionEstudio: (idPaciente: number) =>
    api.get<PreconfiguracionEstudio>(`${BASE}/${idPaciente}/preconfiguracion-estudio`),

  /** Catálogo del Módulo de familiograma, sin el paciente (id 0). */
  parentescos: () => api.get<ParentescosOut>(`${BASE}/parentescos`),

  /** Información familiar (O46) y estado del último Familiograma (D-11). */
  informacionFamiliar: (idPaciente: number) =>
    api.get<InformacionFamiliar>(`${BASE}/${idPaciente}/informacion-familiar`),

  /** Reemplaza la lista (ESC-65), desactualiza y regenera al guardar (P-20 a, ESC-66). */
  guardarInformacionFamiliar: (idPaciente: number, familiares: FamiliarPayload[]) =>
    api.put<InformacionFamiliar>(`${BASE}/${idPaciente}/informacion-familiar`, { familiares }),

  /** Vuelve a pedir el Familiograma con la Información familiar vigente. */
  regenerarFamiliograma: (idPaciente: number) =>
    api.post<InformacionFamiliar>(`${BASE}/${idPaciente}/familiograma`, {}),

    /** Reenvío de credenciales iniciales (plan-reenvio-credenciales.md). Solo si el Paciente no cambió la contraseña. */
  reenviarCredenciales: (idPaciente: number) =>
    api.post<ReenvioCredenciales>(`${BASE}/${idPaciente}/credenciales`, {}),

  /**
   * URL del SVG del último Familiograma, para usar solo en <img> (nunca insertarlo como HTML). `version` evita que
   * el navegador muestre uno anterior.
   */
  familiogramaUrl: (idPaciente: number, version: number) =>
    `${API_BASE}${BASE}/${idPaciente}/familiograma?v=${version}`,
};
