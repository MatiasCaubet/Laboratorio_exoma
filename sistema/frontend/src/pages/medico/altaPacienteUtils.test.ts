import test from 'node:test';
import assert from 'node:assert/strict';
import {
  accesoAltaEstudio, erroresDeApiAlta, fusionarPatologiasSeleccionadas, filtrarPatologiasDisponibles, padronSegunError,
} from './altaPacienteUtils.ts';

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

test('los errores del 422 se reparten junto a cada campo del alta', () => {
  const r = erroresDeApiAlta({
    dni: 'El DNI tiene que tener entre 6 y 8 números.',
    fecha_nacimiento: 'La fecha de nacimiento no puede ser futura.',
    email: 'Formato de email inválido.',
    resumen_historia_clinica: 'El resumen de historia clínica es obligatorio.',
    correo_tutor: 'El email del padre, madre o tutor es obligatorio para un paciente menor de 18 años.',
    tipo_sospecha: 'El tipo de sospecha debe ser Clínica o Familiar.',
    patologias: 'No se puede indicar una patología sospechada sin síntomas.',
    familiares: 'Familiar 1: el nombre es obligatorio.',
    sintomas: 'Ingresá síntomas para evaluar la sospecha clínica. Sin síntomas solo se admite la sospecha familiar.',
  });
  assert.deepEqual(r.campos, {
    dni: 'El DNI tiene que tener entre 6 y 8 números.',
    fechaNacimiento: 'La fecha de nacimiento no puede ser futura.',
    email: 'Formato de email inválido.',
    resumen: 'El resumen de historia clínica es obligatorio.',
    correoTutor: 'El email del padre, madre o tutor es obligatorio para un paciente menor de 18 años.',
    tipoSospecha: 'El tipo de sospecha debe ser Clínica o Familiar.',
    patologias: 'No se puede indicar una patología sospechada sin síntomas.',
    familiares: 'Familiar 1: el nombre es obligatorio.',
  });
  assert.equal(r.sintomas, 'Ingresá síntomas para evaluar la sospecha clínica. Sin síntomas solo se admite la sospecha familiar.');
  assert.deepEqual(r.sinMapear, []);
});

test('un campo sin input propio en el alta queda para el aviso general', () => {
  const r = erroresDeApiAlta({ campo_raro: 'Algo pasó.' });
  assert.deepEqual(r.campos, {});
  assert.deepEqual(r.sinMapear, ['Algo pasó.']);
});

test('los mensajes estructurales de Ninja llegan en español y por campo', () => {
  const r = erroresDeApiAlta({ fecha_nacimiento: 'Input should be a valid date or datetime', dni: 'Field required' });
  assert.equal(r.campos.fechaNacimiento, 'Ingresá una fecha válida.');
  assert.equal(r.campos.dni, 'Completá este campo.');
});

test('alta de Estudio desde el resultado: nuevo, existente propio, ajeno, error y consultando', () => {
  const nuevo = { existente: false, id_paciente: 7 };
  const existente = { existente: true, id_paciente: 8 };
  assert.equal(accesoAltaEstudio(null, null), 'sin_alta');
  assert.equal(accesoAltaEstudio(nuevo, null), 'propio');
  assert.equal(accesoAltaEstudio(existente, null), 'consultando');
  assert.equal(accesoAltaEstudio(existente, { id: 3, estado: 'propio' }), 'consultando');   // respuesta de otro
  assert.equal(accesoAltaEstudio(existente, { id: 8, estado: 'propio' }), 'propio');
  assert.equal(accesoAltaEstudio(existente, { id: 8, estado: padronSegunError(404) }), 'ajeno');
  for (const status of [403, 500, 503, undefined]) {
    assert.equal(accesoAltaEstudio(existente, { id: 8, estado: padronSegunError(status) }), 'error');
  }
});
