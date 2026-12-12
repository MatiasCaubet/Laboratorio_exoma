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
  /** Errores por campo del payload (snake_case del backend → mensaje), para mostrarlos junto a cada input. */
  errores?: Record<string, string>;

  constructor(status: number, detail: string, detalleProveedor?: string, errores?: Record<string, string>) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
    this.detalleProveedor = detalleProveedor;
    this.errores = errores;
  }
}

/** `{campo: mensaje}` de un cuerpo de error: el `errores` propio del backend o el arreglo 422 de Ninja/Pydantic. */
function erroresDe(cuerpo: unknown, detail: unknown): Record<string, string> | undefined {
  const propios = (cuerpo as { errores?: unknown } | null)?.errores;
  if (propios && typeof propios === 'object' && !Array.isArray(propios)) {
    const mapa = Object.fromEntries(
      Object.entries(propios).filter((par): par is [string, string] => typeof par[1] === 'string'),
    );
    if (Object.keys(mapa).length) return mapa;
  }
  if (Array.isArray(detail)) {
    const mapa: Record<string, string> = {};
    for (const e of detail) {
      const loc = (e as { loc?: unknown[] })?.loc;
      const msg = (e as { msg?: unknown })?.msg;
      // loc trae el campo del payload como primer segmento útil (p. ej. ['body', 'familiares', 0, 'edad']).
      const campo = Array.isArray(loc)
        ? loc.find((x): x is string => typeof x === 'string' && !['body', 'query', 'path', 'payload'].includes(x))
        : null;
      if (campo && typeof msg === 'string' && !(campo in mapa)) mapa[campo] = msg;
    }
    if (Object.keys(mapa).length) return mapa;
  }
  return undefined;
}

function detalleDeError(cuerpo: unknown, status: number): { detail: string; detalleProveedor?: string; errores?: Record<string, string> } {
  const cuerpoObj = cuerpo as { detail?: unknown; detalle_proveedor?: string } | null;
  const detail = cuerpoObj?.detail;
  const detalleProveedor = cuerpoObj?.detalle_proveedor;
  const errores = erroresDe(cuerpo, detail);
  if (typeof detail === 'string') {
    return { detail, detalleProveedor, errores };
  }
  if (Array.isArray(detail)) {
    return { detail: mensajeValidacion(detail), detalleProveedor, errores };
  }
  return { detail: MENSAJE_POR_ESTADO[status] ?? MENSAJE_GENERICO, detalleProveedor, errores };
}

// Mensajes legibles cuando el servidor no manda un `detail` en texto (Nielsen N9: qué pasó y qué hacer).
const MENSAJE_GENERICO = 'Algo salió mal. Probá de nuevo en unos minutos.';
const MENSAJE_POR_ESTADO: Record<number, string> = {
  400: 'No se pudo completar la operación con esos datos. Revisalos y probá de nuevo.',
  401: 'Tu sesión venció. Volvé a ingresar.',
  403: 'No tenés permiso para hacer esto.',
  404: 'No encontramos lo que buscás. Puede que ya no exista.',
  409: 'La operación choca con el estado actual. Recargá la página y revisá los datos.',
  413: 'El archivo o los datos son demasiado grandes.',
  429: 'Hiciste demasiados intentos. Esperá un momento y probá de nuevo.',
  500: 'Hubo un problema en el servidor. Probá de nuevo en unos minutos.',
  502: 'Un servicio externo respondió con un error. Probá de nuevo en unos minutos.',
  503: 'Un servicio externo no está disponible en este momento. Probá de nuevo en unos minutos.',
  504: 'El servidor tardó demasiado en responder. Probá de nuevo.',
};

/** 422 de Django Ninja: lista de errores por campo ({loc, msg}). Se nombran los campos para poder corregirlos. */
function mensajeValidacion(errores: unknown[]): string {
  const campos = errores
    .map((e) => {
      const loc = (e as { loc?: unknown[] })?.loc;
      const campo = Array.isArray(loc) ? loc.filter((x) => typeof x === 'string' && !['body', 'query', 'path', 'payload'].includes(x)).pop() : null;
      return typeof campo === 'string' ? campo.replace(/_/g, ' ') : null;
    })
    .filter((c): c is string => Boolean(c));
  const unicos = Array.from(new Set(campos));
  return unicos.length
    ? `Revisá ${unicos.length === 1 ? 'el campo' : 'los campos'}: ${unicos.join(', ')}.`
    : 'Algunos datos no son válidos. Revisalos y probá de nuevo.';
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
    const { detail, detalleProveedor, errores } = detalleDeError(cuerpo, response.status);
    throw new ApiError(response.status, detail, detalleProveedor, errores);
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
    const { detail, detalleProveedor, errores } = detalleDeError(cuerpo, response.status);
    throw new ApiError(response.status, detail, detalleProveedor, errores);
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