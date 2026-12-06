import test from 'node:test';
import assert from 'node:assert/strict';
import type { PatologiaSugerida } from '@/types';
import {
  avanzarSolicitud,
  esSolicitudVigente,
  fusionarPatologiasPrecargadas,
  type ControlSolicitud,
} from './altaEstudioUtils.ts';

const fabry: PatologiaSugerida = { id_patologia: 1, nombre: 'Fabry', genes_obligatorios: ['GLA'] };
const pompe: PatologiaSugerida = { id_patologia: 2, nombre: 'Pompe', genes_obligatorios: ['GAA'] };

function diferido<T>() {
  let resolver!: (valor: T) => void;
  const promesa = new Promise<T>((resolve) => { resolver = resolve; });
  return { promesa, resolver };
}

test('D-30: una precarga tardía conserva la Patología manual agregada primero', async () => {
  const precarga = diferido<PatologiaSugerida[]>();
  const genesManuales = diferido<PatologiaSugerida>();
  let actuales: PatologiaSugerida[] = [];

  const agregarManual = async () => {
    const manual = await genesManuales.promesa;
    actuales = [...actuales, manual];
  };
  const precargar = async () => {
    const snapshot = await precarga.promesa;
    actuales = fusionarPatologiasPrecargadas(snapshot, actuales);
  };

  const manualPendiente = agregarManual();
  const precargaPendiente = precargar();
  genesManuales.resolver(pompe);
  await manualPendiente;
  precarga.resolver([fabry]);
  await precargaPendiente;

  assert.deepEqual(actuales, [fabry, pompe]);
});

test('D-30: la fusión no duplica una Patología presente en el snapshot', () => {
  assert.deepEqual(fusionarPatologiasPrecargadas([fabry], [fabry, pompe]), [fabry, pompe]);
});

test('D-32: editar la consulta invalida inmediatamente los candidatos anteriores', async () => {
  const control: ControlSolicitud = { current: 0 };
  const respuestaA = diferido<string[]>();
  const respuestaB = diferido<string[]>();
  let candidatos: string[] = [];

  const buscar = async (respuesta: Promise<string[]>) => {
    const pedido = avanzarSolicitud(control);
    const resultado = await respuesta;
    if (esSolicitudVigente(control, pedido)) candidatos = resultado;
  };

  const busquedaA = buscar(respuestaA.promesa);
  avanzarSolicitud(control); // `escribirPaciente`: invalida A antes del efecto/debounce de B.
  const busquedaB = buscar(respuestaB.promesa);

  respuestaA.resolver(['Paciente A']);
  await busquedaA;
  assert.deepEqual(candidatos, []);

  respuestaB.resolver(['Paciente B']);
  await busquedaB;
  assert.deepEqual(candidatos, ['Paciente B']);
});
