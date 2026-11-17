import { api } from './api';

export interface Usuario {
  id: number;
  username: string;
  email: string;
  nombre_completo: string;
  rol: string;
  rol_nombre: string;
  debe_cambiar_contrasena: boolean;
}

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