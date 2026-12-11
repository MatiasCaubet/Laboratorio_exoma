// Formatos de las métricas del tablero (es-AR). El dinero está en USD, la moneda del Presupuesto.
import type { FilaMetrica, FormatoMetrica, GraficoMetrica } from '@/types/metricas';

const ENTERO = new Intl.NumberFormat('es-AR', { maximumFractionDigits: 0 });
const DECIMAL = new Intl.NumberFormat('es-AR', { maximumFractionDigits: 1 });
const DINERO = new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });

/** Texto de un valor; null es un valor oculto por privacidad o sin datos. */
export function formatearValor(valor: number | null | undefined, formato: FormatoMetrica, vacio = 'Sin datos'): string {
  if (valor === null || valor === undefined || Number.isNaN(valor)) return vacio;
  switch (formato) {
    case 'dinero': return DINERO.format(valor);
    case 'porcentaje': return `${DECIMAL.format(valor)} %`;
    case 'dias': return `${DECIMAL.format(valor)} ${valor === 1 ? 'día' : 'días'}`;
    case 'decimal': return DECIMAL.format(valor);
    default: return ENTERO.format(valor);
  }
}

/** Versión corta para los ejes de los gráficos. */
export function formatearEje(valor: number, formato: FormatoMetrica): string {
  if (formato === 'dinero') return valor >= 1000 ? `${DECIMAL.format(valor / 1000)} k` : ENTERO.format(valor);
  if (formato === 'porcentaje') return `${ENTERO.format(valor)} %`;
  return DECIMAL.format(valor);
}

/** Valor de una celda para tablas y exportación: los rangos [mín, máx] se muestran como «mín – máx». Un valor nulo
 *  es un valor oculto por privacidad, salvo donde no corresponde (`vacio`: p. ej. un período sin estimación). */
export function textoCelda(valor: FilaMetrica[string], formato: FormatoMetrica, vacio = '< 5 u oculto'): string {
  if (Array.isArray(valor)) return valor.map((v) => formatearValor(v, formato)).join(' – ');
  if (typeof valor === 'number') return formatearValor(valor, formato);
  if (valor === null || valor === undefined) return vacio;
  return valor;
}

/** Texto para el nulo según el tipo de gráfico: en una proyección un período pasado no tiene estimación y uno futuro
 *  no tiene valor real; no es un dato oculto por privacidad. */
export const vacioDe = (tipo: string) => (tipo === 'proyeccion' ? 'sin dato' : '< 5 u oculto');

/** CSV del dato agregado (ya con la supresión aplicada en el servidor), con BOM para que Excel respete los acentos. */
export function descargarCsv(grafico: GraficoMetrica) {
  const columnas = [grafico.eje, ...grafico.series.map((s) => s.clave)];
  const encabezado = [grafico.eje_etiqueta, ...grafico.series.map((s) => s.etiqueta)];
  const escapar = (texto: string) => (/[";\n]/.test(texto) ? `"${texto.replace(/"/g, '""')}"` : texto);
  const filas = grafico.datos.map((fila) => columnas.map((c) => {
    const v = fila[c];
    if (v === null || v === undefined) return '';
    return escapar(Array.isArray(v) ? v.join(' - ') : String(v));
  }).join(';'));
  const contenido = '﻿' + [encabezado.map(escapar).join(';'), ...filas].join('\n');
  const url = URL.createObjectURL(new Blob([contenido], { type: 'text/csv;charset=utf-8' }));
  const enlace = document.createElement('a');
  enlace.href = url;
  enlace.download = `${grafico.clave.replace('.', '-')}.csv`;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  URL.revokeObjectURL(url);
}
