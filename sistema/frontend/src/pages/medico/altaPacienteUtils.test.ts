import test from 'node:test';
import assert from 'node:assert/strict';
import { fusionarPatologiasSeleccionadas, filtrarPatologiasDisponibles } from './altaPacienteUtils.ts';

const catalogo = [
  { id_patologia: 1, nombre: 'Fabry' },
  { id_patologia: 2, nombre: 'Pompe' },
  { id_patologia: 3, nombre: 'Mucopolisacaridosis I' },
  { id_patologia: 4, nombre: 'Gaucher' },
  { id_patologia: 5, nombre: 'ASMD' },
];

test('autoincluye las sugeridas y conserva manuales sin duplicar', () => {
  assert.deepEqual(fusionarPatologiasSeleccionadas([1, 2], [3, 1], []), [1, 2, 3]);
});

test('al cambiar Síntomas reemplaza sugeridas anteriores pero conserva manuales', () => {
  assert.deepEqual(fusionarPatologiasSeleccionadas([2], [1, 3, 2], [1]), [2, 3]);
});

test('una Patología manual repetida aparece una sola vez', () => {
  assert.deepEqual(fusionarPatologiasSeleccionadas([1], [1, 1, 2], []), [1, 2]);
});

test('el selector excluye sugeridas y manuales ya incluidas', () => {
  assert.deepEqual(
    filtrarPatologiasDisponibles(catalogo, [1, 2, 5]).map((p) => p.id_patologia),
    [3, 4],
  );
});

test('con todas incluidas el selector queda vacío', () => {
  assert.deepEqual(filtrarPatologiasDisponibles(catalogo, [1, 2, 3, 4, 5]), []);
});
