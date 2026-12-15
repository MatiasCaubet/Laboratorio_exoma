/** Tests frontend: selector patologías nuevas - Commit 6 de 7 */
import test from 'node:test';
import assert from 'node:assert/strict';
import { filtrarPatologiasDisponibles, fusionarPatologiasSeleccionadas } from './altaPacienteUtils';

test('filtrarPatologiasDisponibles incluye patologías nuevas con SeCaracteriza', () => {
  const patologiasDisponibles = [
    { id_patologia: 1, nombre: 'Fabry' },
    { id_patologia: 6, nombre: 'NuevaPatologia' }, // Nueva patología agregada por Gerente
  ];
  const patologiasElegidas: number[] = [1]; // Fabry ya elegida
  
  const disponibles = filtrarPatologiasDisponibles(patologiasDisponibles, patologiasElegidas);
  
  // NuevaPatologia debe estar disponible (no elegida aún)
  const nombres = disponibles.map(p => p.nombre);
  assert.ok(nombres.includes('NuevaPatologia'), 'Patología nueva debe aparecer en disponibles');
  assert.ok(!nombres.includes('Fabry'), 'Fabry ya elegida no debe aparecer');
});

test('fusionarPatologiasSeleccionadas mantiene patologías manuales nuevas', () => {
  const actuales = [1]; // Fabry
  const nuevasSugeridas = [2, 6]; // Pompe, NuevaPatologia
  const idsManuales = new Set([6]); // NuevaPatologia agregada manualmente
  
  const resultado = fusionarPatologiasSeleccionadas(nuevasSugeridas, actuales, idsManuales);
  
  // Debe mantener Fabry (actual) + Pompe (nueva sugerida) + NuevaPatologia (manual)
  assert.deepEqual(resultado.sort(), [1, 2, 6]);
});

test('selector no duplica patología nueva agregada manualmente', () => {
  const actuales = [1, 6]; // Fabry + NuevaPatologia manual
  const nuevasSugeridas = [6]; // NuevaPatologia también en sugeridas
  const idsManuales = new Set([6]);
  
  const resultado = fusionarPatologiasSeleccionadas(nuevasSugeridas, actuales, idsManuales);
  
  // NuevaPatologia solo debe aparecer una vez
  const count = resultado.filter(id => id === 6).length;
  assert.equal(count, 1, 'Patología nueva manual no debe duplicarse');
});

test('cambiar síntomas reemplaza sugeridas pero conserva manuales nuevas', () => {
  const actuales = [1, 6]; // Fabry + NuevaPatologia manual
  const nuevasSugeridas = [2, 6]; // Pompe + NuevaPatologia (nueva sugerencia)
  const idsManuales = new Set([6]);
  
  const resultado = fusionarPatologiasSeleccionadas(nuevasSugeridas, actuales, idsManuales);
  
  // Debe mantener manual (6) + nuevas sugeridas no manuales (2)
  assert.ok(resultado.includes(1), 'Mantiene Fabry');
  assert.ok(resultado.includes(6), 'Mantiene NuevaPatologia manual');
  assert.ok(resultado.includes(2), 'Agrega Pompe de nuevas sugeridas');
  assert.equal(resultado.length, 3, 'Total 3 patologías');
});