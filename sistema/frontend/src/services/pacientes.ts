// Llamadas del módulo pacientes (fase 06). Contrato: sistema/app/pacientes/controller.py.
import { api } from './api';
import type { AltaPacientePayload, AltaPacienteResultado } from '@/types';

const BASE = '/pacientes';

export const pacientesService = {
  /**
   * Alta de Paciente por el Médico tratante (V01 p.1–2, ESC-03). Si el DNI ya corresponde a un Paciente lo
   * selecciona sin duplicarlo (`existente`). 409 si el DNI, correo o login chocan con otra persona o cuenta.
   */
  alta: (payload: AltaPacientePayload) => api.post<AltaPacienteResultado>(`${BASE}/`, payload),
};
