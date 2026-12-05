export const API_BASE = import.meta.env.VITE_API_BASE || '/api';

function getCsrfToken(): string | null {
  const name = 'csrftoken';
  const cookies = document.cookie.split(';');
  for (const cookie of cookies) {
    const [key, value] = cookie.trim().split('=');
    if (key === name) return value;
  }
  return null;
}

/** Error de la API con el código HTTP, el `detail` de Ninja y el detalle del proveedor externo. */
export class ApiError extends Error {
  status: number;
  detail: string;
  detalleProveedor?: string;

  constructor(status: number, detail: string, detalleProveedor?: string) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
    this.detalleProveedor = detalleProveedor;
  }
}

function detalleDeError(cuerpo: unknown, status: number): { detail: string; detalleProveedor?: string } {
  const cuerpoObj = cuerpo as { detail?: unknown; detalle_proveedor?: string } | null;
  const detail = cuerpoObj?.detail;
  const detalleProveedor = cuerpoObj?.detalle_proveedor;
  if (typeof detail === 'string') {
    return { detail, detalleProveedor };
  }
  if (Array.isArray(detail)) {
    return { detail: 'Datos inválidos.', detalleProveedor };
  }
  return { detail: `Error ${status}`, detalleProveedor };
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

  const headers: Record<string, string> = {};
  if (!(fetchOptions.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }
  Object.assign(headers, fetchOptions.headers as Record<string, string>);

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
    let detail = 'Sin permiso';
    try {
      const cuerpo = await response.json();
      if (cuerpo && typeof cuerpo.detail === 'string') {
        detail = cuerpo.detail;
      }
    } catch {
      // Se usa el respaldo 'Sin permiso' si no se puede leer el cuerpo.
    }
    throw new ApiError(403, detail);
  }

  if (!response.ok) {
    const cuerpo = await response.json().catch(() => null);
    const { detail, detalleProveedor } = detalleDeError(cuerpo, response.status);
    throw new ApiError(response.status, detail, detalleProveedor);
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
    const { detail, detalleProveedor } = detalleDeError(cuerpo, response.status);
    throw new ApiError(response.status, detail, detalleProveedor);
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

  /** POST multipart/form-data (para subir PDFs, etc.).
   *  No fija Content-Type: el navegador lo hace automáticamente con el boundary.
   *  Preserva X-CSRFToken igual que el resto de métodos. */
  postForm: <T>(endpoint: string, formData: FormData, options?: RequestOptions) =>
    request<T>(endpoint, {
      method: 'POST',
      body: formData,
      ...options,
    }),

  patch: <T>(endpoint: string, data: unknown, options?: RequestOptions) =>
    request<T>(endpoint, {
      method: 'PATCH',
      body: JSON.stringify(data),
      ...options,
    }),

  put: <T>(endpoint: string, data: unknown, options?: RequestOptions) =>
    request<T>(endpoint, {
      method: 'PUT',
      body: JSON.stringify(data),
      ...options,
    }),

  delete: <T>(endpoint: string, options?: RequestOptions) =>
    request<T>(endpoint, { method: 'DELETE', ...options }),
};