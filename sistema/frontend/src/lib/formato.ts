// Formatos de presentación únicos para toda la app (es-AR, Nielsen N4 «consistencia»). Plan:
// app/plans/features/frontend/plan-ui-shadcn-ux.md. Fechas de solo día ('aaaa-mm-dd') se leen como hora local,
// para que no se corran un día por la zona horaria.

const SOLO_DIA = /^\d{4}-\d{2}-\d{2}$/;

function aFecha(valor: string | Date | null | undefined): Date | null {
  if (!valor) return null;
  if (valor instanceof Date) return Number.isNaN(valor.getTime()) ? null : valor;
  const fecha = SOLO_DIA.test(valor) ? new Date(`${valor}T00:00:00`) : new Date(valor);
  return Number.isNaN(fecha.getTime()) ? null : fecha;
}

const FECHA = new Intl.DateTimeFormat('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric' });
const FECHA_LARGA = new Intl.DateTimeFormat('es-AR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
const FECHA_HORA = new Intl.DateTimeFormat('es-AR', {
  day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false,
});
const HORA = new Intl.DateTimeFormat('es-AR', { hour: '2-digit', minute: '2-digit', hour12: false });

/** 04/12/2026 */
export const fecha = (valor: string | Date | null | undefined, vacio = '—') => {
  const f = aFecha(valor);
  return f ? FECHA.format(f) : vacio;
};

/** viernes, 4 de diciembre de 2026 */
export const fechaLarga = (valor: string | Date | null | undefined, vacio = '—') => {
  const f = aFecha(valor);
  return f ? FECHA_LARGA.format(f) : vacio;
};

/** 04/12/2026 09:15 */
export const fechaHora = (valor: string | Date | null | undefined, vacio = '—') => {
  const f = aFecha(valor);
  return f ? FECHA_HORA.format(f).replace(',', '') : vacio;
};

/** 09:15 */
export const hora = (valor: string | Date | null | undefined, vacio = '—') => {
  const f = aFecha(valor);
  return f ? HORA.format(f) : vacio;
};

/** 'aaaa-mm-dd' de una fecha local (para enviar al backend). */
export const aIsoDia = (f: Date) =>
  `${f.getFullYear()}-${String(f.getMonth() + 1).padStart(2, '0')}-${String(f.getDate()).padStart(2, '0')}`;

/** Lee 'aaaa-mm-dd' como fecha local. */
export const deIsoDia = (valor: string | null | undefined) => (valor && SOLO_DIA.test(valor) ? new Date(`${valor}T00:00:00`) : undefined);

const codigo = (prefijo: string) => (id: number | string | null | undefined) =>
  id === null || id === undefined || id === '' ? '—' : `${prefijo}-${String(id).padStart(4, '0')}`;

/** EST-0042 */
export const codigoEstudio = codigo('EST');
/** M-0007 */
export const codigoMuestra = codigo('M');
/** SS-0003 */
export const codigoLote = codigo('SS');

/** $ 12.500,00 (pesos) o US$ 1.200,00. Acepta Decimal como texto, como lo envía el backend. */
export function moneda(valor: number | string | null | undefined, divisa: 'ARS' | 'USD' = 'ARS', vacio = '—') {
  if (valor === null || valor === undefined || valor === '') return vacio;
  const numero = typeof valor === 'number' ? valor : Number(valor);
  if (!Number.isFinite(numero)) return vacio;
  return new Intl.NumberFormat('es-AR', { style: 'currency', currency: divisa, minimumFractionDigits: 2 }).format(numero);
}

/** 1.234 */
export const numero = (valor: number | null | undefined, vacio = '—') =>
  valor === null || valor === undefined ? vacio : new Intl.NumberFormat('es-AR').format(valor);

/** Fines de semana (sábado y domingo), para turnos y retiros de lunes a viernes. */
export const esFinDeSemana = (dia: Date) => dia.getDay() === 0 || dia.getDay() === 6;
