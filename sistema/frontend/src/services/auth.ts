import { api } from './api';
import type { Usuario, Especialidad, RegistroMedicoPayload, PerfilPaciente, ActualizarPerfilPayload } from '@/types';

export type { Usuario, Especialidad, RegistroMedicoPayload, PerfilPaciente, ActualizarPerfilPayload };

export interface LoginPayload {
  login: string;
  password: string;
}

export interface CambiarContrasenaPayload {
  password_actual: string;
  password_nueva: string;
}

export async function login(payload: LoginPayload): Promise<Usuario> {
  return api.post<Usuario>('/usuarios/login', payload, { skipAuthRedirect: true });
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

export async function obtenerPerfil(): Promise<PerfilPaciente> {
  return api.get<PerfilPaciente>('/usuarios/perfil');
}

export async function actualizarPerfil(payload: ActualizarPerfilPayload): Promise<PerfilPaciente> {
  return api.patch<PerfilPaciente>('/usuarios/perfil', payload);
}