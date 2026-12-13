import { api } from './api';
import type { AltaUsuarioPayload, Usuario, Especialidad, RegistroMedicoPayload, RegistroTransportistaPayload, ProvinciaOut, PerfilPaciente, ActualizarPerfilPayload, Codigo2FAOut, DispositivoConfianzaOut, Requiere2FAResponse } from '@/types';

export type { Usuario, Especialidad, RegistroMedicoPayload, PerfilPaciente, ActualizarPerfilPayload, Codigo2FAOut, DispositivoConfianzaOut, Requiere2FAResponse };

export interface LoginPayload {
  login: string;
  password: string;
}

export interface CambiarContrasenaPayload {
  password_actual: string;
  password_nueva: string;
}

export async function login(payload: LoginPayload): Promise<Usuario | Requiere2FAResponse> {
  return api.post<Usuario | Requiere2FAResponse>('/usuarios/login', payload, { skipAuthRedirect: true });
}

export async function logout(): Promise<void> {
  await api.post<void>('/usuarios/logout', {}, { skipAuthRedirect: true });
}

export async function me(): Promise<Usuario> {
  // skipAuthRedirect: true evita el redirect a /login en 401 durante el chequeo inicial de auth
  return api.get<Usuario>('/usuarios/me', { skipAuthRedirect: true });
}

export async function cambiarContrasena(payload: CambiarContrasenaPayload): Promise<void> {
  await api.post<void>('/usuarios/cambiar-contrasena', payload);
}

export async function getCsrfToken(): Promise<void> {
  await api.get<{ detail: string }>('/usuarios/csrf-token');
}

export async function obtenerEspecialidades(): Promise<Especialidad[]> {
  return api.get<Especialidad[]>('/usuarios/especialidades', { skipAuthRedirect: true });
}

export async function registroMedico(payload: RegistroMedicoPayload): Promise<Usuario> {
  return api.post<Usuario>('/usuarios/registro/medico', payload, { skipAuthRedirect: true });
}

export async function registroTransportista(payload: RegistroTransportistaPayload): Promise<Usuario> {
  return api.post<Usuario>('/usuarios/registro/transportista', payload);
}

/** D-47: alta de Gerente médico, Transportista, Bioinformático o Director/a por el Administrativo. */
export async function altaUsuario(payload: AltaUsuarioPayload): Promise<Usuario> {
  return api.post<Usuario>('/usuarios/registro/usuario', payload);
}

export async function obtenerProvinciasDisponibles(): Promise<ProvinciaOut[]> {
  return api.get<ProvinciaOut[]>('/usuarios/provincias/disponibles');
}

export async function obtenerPerfil(): Promise<PerfilPaciente> {
  return api.get<PerfilPaciente>('/usuarios/perfil');
}

export async function actualizarPerfil(payload: ActualizarPerfilPayload): Promise<PerfilPaciente> {
  return api.patch<PerfilPaciente>('/usuarios/perfil', payload);
}

// ============================================================
// Segundo Factor (2FA) - t-3-12-5
// ============================================================

export interface ValidarCodigo2FAIn {
  codigo: string;
}

export async function validarCodigo2FA(codigo: string): Promise<Usuario> {
  return api.post<Usuario>('/usuarios/login/2fa/validar', { codigo });
}

export async function reenviarCodigo2FA(): Promise<Codigo2FAOut> {
  return api.post<Codigo2FAOut>('/usuarios/login/2fa/reenviar', {});
}

export async function listarDispositivosConfianza(): Promise<DispositivoConfianzaOut[]> {
  return api.get<DispositivoConfianzaOut[]>('/usuarios/login/2fa/dispositivos');
}

export async function revocarDispositivoConfianza(idDispositivo: number): Promise<void> {
  return api.delete<void>(`/usuarios/login/2fa/dispositivos/${idDispositivo}`);
}