import test from 'node:test';
import assert from 'node:assert/strict';
import { parametrosPresupuestosEmitidos } from './presupuestosUtils.ts';

test('Presupuestos emitidos no restringe el estado del circuito económico', () => {
  const params = parametrosPresupuestosEmitidos(2, 25);
  assert.deepEqual(params, { con_presupuesto: true, pagina: 2, por_pagina: 25 });
  assert.equal('estado' in params, false);
});
