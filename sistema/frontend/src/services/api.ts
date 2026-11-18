const API_BASE = import.meta.env.VITE_API_BASE || '/api';

function getCsrfToken(): string | null {
  const name = 'csrftoken';
  const cookies = document.cookie.split(';');
  for (const cookie of cookies) {
    const [key, value] = cookie.trim().split('=');
    if (key === name) return value;
  }
  return null;
}

/** Error de la API con el código HTTP y el `detail` de Ninja (skill react-feature-ui §3). */
export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

function detalleDeError(cuerpo: unknown, status: number): string {
  const detail = (cuerpo as { detail?: unknown } | null)?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return 'Datos inválidos.';
  return `Error ${status}`;
}

interface RequestOptions extends RequestInit {
  /** Si true, no redirige a /login en 401 (útil para chequeo inicial de auth) */
  skipAuthRedirect?: boolean;
}

async function request<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const { skipAuthRedirect, ...fetchOptions } = options;
  const url = `${API_BASE}${endpoint}`;
  const csrfToken = getCsrfToken();

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(fetchOptions.headers as Record<string, string>),
  };

  if (csrfToken) {
    headers['X-CSRFToken'] = csrfToken;
  }

  const response = await fetch(url, {
    ...fetchOptions,
    headers,
    credentials: 'include',
  });

  if (response.status === 401) {
    if (!skipAuthRedirect) {
      window.location.href = '/login';
    }
    throw new Error('No autorizado');
  }

  if (response.status === 403) {
    throw new ApiError(403, 'Sin permiso');
  }

  if (!response.ok) {
    const cuerpo = await response.json().catch(() => null);
    throw new ApiError(response.status, detalleDeError(cuerpo, response.status));
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json();
}

/** Descarga un archivo binario (PDF, ACTG) del backend con la sesión y lo guarda en el equipo. */
async function descargar(endpoint: string, nombreArchivo: string): Promise<void> {
  const response = await fetch(`${API_BASE}${endpoint}`, { credentials: 'include' });
  if (response.status === 401) {
    window.location.href = '/login';
    throw new ApiError(401, 'No autorizado');
  }
  if (!response.ok) {
    const cuerpo = await response.json().catch(() => null);
    throw new ApiError(response.status, detalleDeError(cuerpo, response.status));
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const enlace = document.createElement('a');
  enlace.href = url;
  enlace.download = nombreArchivo;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  descargar,

  get: <T>(endpoint: string, options?: RequestOptions) =>
    request<T>(endpoint, { method: 'GET', ...options }),

  post: <T>(endpoint: string, data: unknown, options?: RequestOptions) =>
    request<T>(endpoint, {
      method: 'POST',
      body: JSON.stringify(data),
      ...options,
    }),

  patch: <T>(endpoint: string, data: unknown, options?: RequestOptions) =>
    request<T>(endpoint, {
      method: 'PATCH',
      body: JSON.stringify(data),
      ...options,
    }),

  delete: <T>(endpoint: string, options?: RequestOptions) =>
    request<T>(endpoint, { method: 'DELETE', ...options }),
};