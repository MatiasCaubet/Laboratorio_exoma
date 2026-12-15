import type { PatologiaOut } from '@/types';

/**
 * Une sugeridas nuevas con manuales inferidos (actuales - sugeridas_anteriores),
 * sin duplicados. Mantiene la firma compatible con tests existentes.
 */
export function fusionarPatologiasSeleccionadas(
  nuevasSugeridas: number[],
  actuales: number[],
  sugeridasAnteriores: number[],
): number[] {
  const anteriores = new Set(sugeridasAnteriores);
  const manuales = actuales.filter((id) => !anteriores.has(id));
  return [...new Set([...nuevasSugeridas, ...manuales])];
}

/** El selector no ofrece Patologías ya incluidas, sean sugeridas o manuales. */
export function filtrarPatologiasDisponibles(
  disponibles: PatologiaOut[],
  seleccionadas: number[],
): PatologiaOut[] {
  const ids = new Set(seleccionadas);
  return disponibles.filter((patologia) => !ids.has(patologia.id_patologia));
}

/** Claves de `ErroresCampo` de AltaPaciente con mensaje propio junto al campo. */
export type CampoAltaPaciente =
  | 'dni' | 'nombre' | 'apellido' | 'fechaNacimiento' | 'telefono' | 'email'
  | 'resumen' | 'correoTutor' | 'patologias' | 'familiares' | 'tipoSospecha';

export interface ErroresDeApiAlta {
  campos: Partial<Record<CampoAltaPaciente, string>>;
  /** Error del buscador de Síntomas: se muestra debajo de ese buscador, no como alerta general. */
  sintomas?: string;
  /** Mensajes de campos sin input propio en esta pantalla: quedan para el aviso general. */
  sinMapear: string[];
}

// Campo del payload (backend) → campo del formulario. El resto va a `sinMapear`.
const CAMPO_DE_API: Record<string, CampoAltaPaciente> = {
  dni: 'dni',
  nombre: 'nombre',
  apellido: 'apellido',
  fecha_nacimiento: 'fechaNacimiento',
  telefono: 'telefono',
  email: 'email',
  resumen_historia_clinica: 'resumen',
  correo_tutor: 'correoTutor',
  patologias: 'patologias',
  familiares: 'familiares',
  tipo_sospecha: 'tipoSospecha',
};

/** Traduce los mensajes estructurales de Ninja/Pydantic (en inglés) a un texto corto en español por campo. */
function mensajeDeCampo(campoApi: string, mensaje: string): string {
  if (/required/i.test(mensaje)) return 'Completá este campo.';
  if (campoApi === 'fecha_nacimiento' && /date/i.test(mensaje)) return 'Ingresá una fecha válida.';
  if (/integer/i.test(mensaje)) return 'Ingresá un número válido.';
  return mensaje;
}

/**
 * Reparte los errores por campo del 422 (`ApiError.errores`) entre los inputs del alta, para que cada mensaje
 * se vea junto a su campo y no en un solo aviso general. Los Síntomas van aparte (su buscador ya muestra el
 * error debajo) y lo que no tiene input propio queda para el aviso general.
 */
export function erroresDeApiAlta(errores: Record<string, string>): ErroresDeApiAlta {
  const campos: ErroresDeApiAlta['campos'] = {};
  const sinMapear: string[] = [];
  let sintomas: string | undefined;
  for (const [campoApi, mensaje] of Object.entries(errores)) {
    const texto = mensajeDeCampo(campoApi, mensaje);
    if (campoApi === 'sintomas') {
      sintomas = texto;
    } else if (CAMPO_DE_API[campoApi]) {
      campos[CAMPO_DE_API[campoApi]] = texto;
    } else {
      sinMapear.push(texto);
    }
  }
  return { campos, sintomas, sinMapear };
}

/** Resultado de consultar el padrón del Médico para un Paciente existente (D-32). Solo el 404 significa ajeno. */
export type PadronPaciente = 'propio' | 'ajeno' | 'error';

export function padronSegunError(status: number | undefined): PadronPaciente {
  return status === 404 ? 'ajeno' : 'error';
}

/**
 * Qué ofrecer en el resultado del alta para dar de alta un Estudio: el Paciente nuevo siempre es propio; el
 * existente, según el padrón del Médico (P-43 sigue abierto para el ajeno). `consultando` mientras no hay respuesta
 * para ese Paciente.
 */
export function accesoAltaEstudio(
  creado: { existente: boolean; id_paciente: number } | null,
  padron: { id: number; estado: PadronPaciente } | null,
): 'sin_alta' | 'consultando' | PadronPaciente {
  if (!creado) return 'sin_alta';
  if (!creado.existente) return 'propio';
  return padron?.id === creado.id_paciente ? padron.estado : 'consultando';
}
