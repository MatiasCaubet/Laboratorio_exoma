// Conversión entre la Información familiar de la API (pacientes/schemas.py) y la que edita la pantalla.
import type { SintomaElegido } from '@/components/sintomas/BuscadorSintomas';
import type { FamiliarOut, FamiliarPayload, SexoFamiliar } from '@/types';

/** Familiar en edición: guarda las etiquetas para mostrarlas sin volver a consultar. */
export interface FamiliarEditable {
  clave: string;
  codigo_parentesco: number;
  parentesco: string;
  nombre: string;
  apellido: string;
  sexo: SexoFamiliar | '';
  edad: string;
  fallecido: boolean;
  sintomas: SintomaElegido[];
  diagnosticos: Array<{ id_patologia: number; nombre: string }>;
}

export function familiarDesdeApi(f: FamiliarOut): FamiliarEditable {
  return {
    clave: `api-${f.id_familiar}`,
    codigo_parentesco: f.codigo_parentesco ?? 0,
    parentesco: f.parentesco,
    nombre: f.nombre,
    apellido: f.apellido,
    sexo: f.sexo ?? '',
    edad: f.edad === null ? '' : String(f.edad),
    fallecido: f.fallecido,
    sintomas: f.sintomas,
    diagnosticos: f.diagnosticos,
  };
}

export function familiarAPayload(f: FamiliarEditable): FamiliarPayload {
  return {
    codigo_parentesco: f.codigo_parentesco,
    nombre: f.nombre.trim(),
    apellido: f.apellido.trim(),
    sexo: f.sexo || null,
    edad: f.edad.trim() === '' ? null : Number(f.edad.replace(',', '.')),
    fallecido: f.fallecido,
    sintomas: f.sintomas.map((s) => ({ sctid: s.sctid, termino_preferido: s.termino_preferido })),
    diagnosticos: f.diagnosticos.map((d) => d.id_patologia),
  };
}
