// Shared types for frontend

export interface Usuario {
  id: number;
  username: string;
  email: string;
  nombre_completo: string;
  rol: string;
  rol_nombre: string;
  debe_cambiar_contrasena: boolean;
}

export interface Especialidad {
  id_especialidad: number;
  nombre: string;
}

export interface RegistroMedicoPayload {
  matricula: string;
  especialidades: number[];
  nombre: string;
  apellido: string;
  telefono?: string;
  email: string;
  login: string;
  password: string;
}

export interface PerfilPaciente {
  dni: string;
  nombre: string;
  apellido: string;
  fecha_nacimiento: string;
  telefono: string | null;
  email: string | null;
  obra_social: string | null;
}

export interface ActualizarPerfilPayload {
  telefono?: string | null;
  email?: string | null;
}

export type Rol =
  | 'medico'
  | 'paciente'
  | 'administrativo'
  | 'transportista'
  | 'bioinformatico'
  | 'gerente';

export interface Estudio {
  id: string;
  paciente_nombre: string;
  paciente_dni: string;
  medico_nombre: string;
  patologias: string[];
  genes: number;
  hallazgos_secundarios: boolean;
  estado: string;
  fecha_creacion: string;
  presupuesto?: number;
}

export interface Paciente {
  id: number;
  dni: string;
  nombre: string;
  apellido: string;
  fecha_nacimiento: string;
  telefono: string;
  email: string;
  tutor_nombre?: string;
  tutor_email?: string;
}

export interface Muestra {
  id: string;
  estudio_id: string;
  centro: string;
  volumen_ml: number | null;
  estado: string;
  fecha_recogida?: string;
  fecha_llegada?: string;
}

export interface SampleSet {
  id: string;
  estado: string;
  cantidad_muestras: number;
  sellado: boolean;
  fecha_sellado?: string;
  retiro_programado?: boolean;
}

export interface Variante {
  id: number;
  estudio_id: string;
  gen: string;
  variante_hgvs: string;
  clasificacion: string;
  en_informe: boolean;
}

export interface Informe {
  id: number;
  estudio_id: string;
  resultado: string;
  variantes: Variante[];
  fecha_emision: string;
  medico_nombre: string;
  aviso_enviado: boolean;
}

export interface Presupuesto {
  id_presupuesto: number;
  importe: number;
  estudio_base_usd: number;
  genes_adicionales_usd: number;
  cantidad_genes_adicionales: number;
  hallazgos_secundarios_registrados: boolean;
  total_usd: number;
  id_estudio: number;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

export interface EmitirPresupuestoPayload {
  id_estudio: number;
  cantidad_genes_adicionales: number;
  hallazgos_secundarios: boolean;
}

export interface ObraSocialCatalogo {
  id: string;
  rnos_codigo: string | null;
  nombre: string;
  sigla: string | null;
  porcentaje_cobertura_informado: number | null;
  simulado: boolean;
}

export interface ObraSocialPage {
  items: ObraSocialCatalogo[];
  count: number;
  page: number;
  page_size: number;
}

export interface Autorizacion {
  id_autorizacion: number;
  resultado: 'Autorizada' | 'Rechazada';
  id_estudio: number;
  id_obra_social: number | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

export interface Pago {
  id: number;
  estudio_id: string;
  importe_usd: number;
  fecha: string;
  cupon_id?: string;
}

export interface Autorizacion {
  id: number;
  estudio_id: string;
  obra_social: string;
  numero_afiliado: string;
  decision: 'autorizada' | 'rechazada';
  fecha: string;
  registrado_por: string;
}

export interface Cupón {
  id: string;
  porcentaje: number;
  medico_id: number | null;
  paciente_id: number | null;
  usado: boolean;
  fecha_vencimiento: string;
}

export interface CuponAsignadoOut {
  codigo: string;
  porcentaje: number;
  estado: string;
  fecha_vencimiento: string;
  id_medico: number | null;
  fecha_asignacion: string;
}

export interface OrdenDelDiaItem {
  id: number;
  orden: number;
  centro_id: number;
  centro_nombre: string;
  centro_direccion: string;
  centro_localidad: string;
  muestras_pendientes: number;
  estado: 'pendiente' | 'recogida' | 'entregada';
  fecha_recogida?: string;
  fecha_entrega?: string;
}

export interface ParadaDetalle {
  parada_id: number;
  centro_nombre: string;
  centro_direccion: string;
  centro_localidad: string;
  muestras: MuestraParada[];
}

export interface MuestraParada {
  id: string;
  estudio_id: string;
  volumen_ml: number;
  es_pompe_urgente: boolean;
  estado: string;
}
// ---------------------------------------------------------------- Fase 11: resultados
// Espejo de sistema/app/resultados/schemas.py (snake_case del backend).

export interface Pagina<T> {
  items: T[];
  count: number;
}

export interface EstudioBandeja {
  id_estudio: number;
  estado: string;
  patologias: string[];
  cantidad_genes: number;
  solicita_hallazgos_secundarios: boolean;
  fecha_recepcion_datos_crudos: string | null;
  pompe_urgente: boolean;
}

export interface GenIncluido {
  nombre: string;
  obligatorio: boolean;
}

export interface VarianteRegistrada {
  id_variante: number;
  gen: string;
  identificador: string;
  clasificacion: string;
}

export interface DetalleEstudioBio {
  id_estudio: number;
  estado: string;
  paciente: string;
  medico_tratante: string | null;
  patologias: string[];
  solicita_hallazgos_secundarios: boolean;
  fecha_recepcion_datos_crudos: string | null;
  tiene_datos_crudos: boolean;
  genes: GenIncluido[];
  variantes: VarianteRegistrada[];
}

export interface VarianteDisponible {
  identificador: string;
  hgvs_c: string | null;
  proteina: string | null;
  clasificacion: string | null;
}

export interface VariantesDisponibles {
  gen: string;
  variantes: VarianteDisponible[];
  total: number | null;
  limite: number;
  desplazamiento: number;
  simulado: boolean;
}

export interface InformeEmitido {
  id_informe: number;
  id_estudio: number;
  fecha_publicacion: string;
}

export interface EstudioInformado {
  id_estudio: number;
  patologias: string[];
  cantidad_genes: number;
  cantidad_variantes: number;
  resultado: string | null;
  fecha_publicacion: string | null;
}

export interface EstudioHistorial {
  id_estudio: number;
  estado: string;
  patologias: string[];
  medico_tratante: string | null;
  fecha_creacion: string;
  informe_disponible: boolean;
  fecha_publicacion: string | null;
}

// ---------------------------------------------------------------- Fase 10: logística
// Espejo de sistema/app/logistica/schemas.py.

export interface ParadaOrden {
  posicion: number;
  id_centro: number;
  centro: string;
  muestras_para_retirar: number[];
  recogidas: number;
}

export interface OrdenDelDia {
  id_orden: number;
  fecha: string;
  paradas: ParadaOrden[];
  en_transporte: number;
}

export interface MuestraTransporte {
  id_muestra: number;
  estado_logistico: string;
  fecha_recogida: string | null;
  fecha_llegada_central: string | null;
}

export interface LoteResumen {
  id_sample_set: number;
  cantidad: number;
  estado_cantidad: string;
}

export interface Llegada {
  recibidas: MuestraTransporte[];
  lotes: LoteResumen[];
}

export interface MuestraRecibida {
  id_muestra: number;
  estudio: string;
  paciente: string;
  centro: string;
  transportista: string | null;
  fecha_llegada_central: string | null;
  volumen_ml: string | null;
  insuficiente: boolean | null;
  pompe_urgente: boolean;
  id_sample_set: number | null;
}

export interface SampleSetLote {
  id_sample_set: number;
  cantidad: number;
  estado_cantidad: string;
  pompe_urgente: boolean;
  origen: { transportista: string; cantidad: number }[];
  fecha_autorizacion_ministerio: string | null;
  tiene_csv: boolean;
  sellado: boolean;
  fecha_hora_retiro_fedex: string | null;
  url_retiro_fedex: string | null;
  localizacion: string;
  fecha_creacion: string;
}

// ---------------------------------------------------------------- Fase 09: extracciones
// Espejo de sistema/app/extracciones/schemas.py.

export interface CentroExtraccion {
  id_centro: number;
  ubicacion: string;
  provincia: string;
}

export interface TurnoExtraccion {
  id_turno: number;
  id_estudio: number;
  fecha_hora: string;
  centro: string;
  cancelado: boolean;
}

export interface EstudioTurno {
  id_estudio: number;
  estado: string;
  patologias: string[];
  habilitado: boolean;
  motivo: string;
  inasistencias: number;
  remuestreo: boolean;
  turno_activo: TurnoExtraccion | null;
}

export interface AvisoMuestra {
  id_muestra: number;
  recibido: string;
  estudio: string;
  centro: string;
  provincia: string;
  volumen_ml: string | null;
  insuficiente: boolean | null;
  estado_logistico: string;
  remuestreo: boolean;
}
