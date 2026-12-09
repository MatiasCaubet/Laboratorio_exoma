/** Emitidos: solo existencia de Presupuesto; el estado económico puede ser Creado, Por pagar o Pendiente de autorización. */
export function parametrosPresupuestosEmitidos(pagina: number, porPagina: number) {
  return {
    con_presupuesto: true,
    pagina,
    por_pagina: porPagina,
  } as const;
}
