<<<<<<< HEAD
// Shared types for frontend - Espejo exacto snake_case de schemas backend (ninja-react-contract)

export interface Usuario {
  // Espejo de usuarios/schemas.py UsuarioOut.
  id_usuario: number;
  login: string;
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

/** D-47: roles que el Administrativo puede dar de alta (espejo de usuarios/schemas.py AltaUsuarioIn.rol). */
export type RolAltaUsuario = 'Gerente médico' | 'Transportista' | 'Bioinformático' | 'Director/a del laboratorio';

/** Espejo de usuarios/schemas.py AltaUsuarioIn. La provincia solo corresponde al Transportista. */
export interface AltaUsuarioPayload {
  rol: RolAltaUsuario;
  login: string;
  password: string;
  nombre: string;
  apellido: string;
  telefono: string;
  email: string;
  id_provincia: number | null;
}

export interface RegistroTransportistaPayload {
  login: string;
  password: string;
  nombre: string;
  apellido: string;
  telefono: string;
  email: string;
  id_provincia: number;
}

export interface ProvinciaOut {
  id_provincia: number;
  nombre: string;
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
  | 'gerente'
  | 'director';

export interface Estudio {
  id: number;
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

export interface SampleSetLote {
  id_sample_set: number;
  localizacion: string;
  url_retiro_fedex: string | null;
  sellado: boolean;
  fecha_autorizacion_ministerio: string | null;
  cantidad: number;
  tiene_csv: boolean;
  fecha_hora_retiro_fedex: string | null;
  origen: Array<{ transportista: string; cantidad: number }>;
  estado_cantidad: string;
  pompe_urgente: boolean;
  fecha_creacion: string;
  /** true si la URL de estado la devolvió el stub de FedEx (skill §11). */
  retiro_fedex_simulado: boolean;
  /** V13 / E19: en condiciones de envío (completo o Pompe urgente); el lote ya no admite Muestras. */
  listo_envio: boolean;
  fecha_listo_envio: string | null;
}

/** Etapas del filtro `GET /logistica/sample-sets?etapa=` (CT, logistica/schemas.py EtapaLote). */
export type EtapaLote =
  | 'pendiente_autorizacion'
  | 'autorizados'
  | 'autorizado'
  | 'sellado'
  | 'retiro_programado'
  | 'en_viaje'
  | 'en_secuenciacion';

/** Espejo de logistica/schemas.py EstudioDeLoteOut: Estudio de un lote, para registrar la entrega de la Facility. */
export interface EstudioDeLote {
  id_estudio: number;
  estudio: string;
  estado: string;
  patologias: string[];
  muestra_inutilizable: boolean;
}

/** Espejo de logistica/schemas.py ResumenSampleSetsOut. */
export type ResumenSampleSets = Record<EtapaLote, number>;

export interface Variante {
  id: number;
  estudio_id: number;
  gen: string;
  variante_hgvs: string;
  clasificacion: string;
  en_informe: boolean;
}

export interface Informe {
  id: number;
  estudio_id: number;
  resultado: string;
  variantes: Variante[];
  fecha_emision: string;
  medico_nombre: string;
  aviso_enviado: boolean;
}

export interface AvisoMuestra {
  id_muestra: number;
  recibido: string;
  centro: string;
  provincia: string;
  estudio: string;
  volumen_ml: string | null;
  insuficiente: boolean | null;
  estado_logistico: string;
  remuestreo: boolean;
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

export interface MuestraTransporte {
  id_muestra: number;
  estado_logistico: string;
  fecha_recogida: string | null;
  fecha_llegada_central: string | null;
}

// ============================================================
// Feature 1: Presupuestos y Obras Sociales
// ============================================================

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
  habilitacion_completa?: boolean | null;
  porcentaje_cobertura?: string | null;
  saldo_a_pagar?: string | null;
  /** D-40: lo calcula el backend; null = no corre plazo */
  vence_en?: string | null;
  vencido?: boolean;
  /** D-43: con el plazo vencido, el Paciente pide un plazo nuevo (una vez) o desiste del estudio */
  puede_renovar_plazo?: boolean;
  plazo_renovado?: boolean;
  desistido?: boolean;
  fecha_desistimiento?: string | null;
}

export interface EmitirPresupuestoPayload {
  id_estudio: number;
  cantidad_genes_adicionales: number;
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

export interface AutorizacionIn {
  id_estudio: number;
  id_obra_social: number;
  resultado: 'Autorizada' | 'Rechazada';
}

export interface Decision {
  id_autorizacion: number;
  resultado: 'Autorizada' | 'Rechazada';
  fecha_creacion: string;
  obra_social_nombre: string | null;
  porcentaje_cobertura: number | string | null;
  motivo_rechazo: string | null;
}

export interface EstudioConDecisiones {
  id_estudio: number;
  ultima_decision: string;
  ultima_decision_fecha: string;
  obra_social_nombre: string | null;
  decisiones: Decision[];
}

export interface RegistroFinancieroOut {
  id: number;
  tipo: string;
  fecha_creacion: string;
  pago_id: number | null;
  autorizacion_id: number | null;
  obra_social_id: number | null;
}

// ============================================================
// Feature 2: Cupones
// ============================================================

export interface CuponLotePayload {
  gerente_id: string;
  cantidad: number;
  porcentaje_descuento: number;
}

export interface CuponLoteResponse {
  cupones: CuponResumen[];
}

export interface CuponResumen {
  codigo: string;
  porcentaje: number;
  estado: string;
  fecha_vencimiento: string;
  gerente_id: string;
}

export interface CuponAsignarMedicoIn {
  gerente_id: string;
  medico_id: string;
}

export interface CuponAsignarPacienteIn {
  medico_id: string;
  paciente_id: string;
}

export interface CuponValidarOut {
  codigo: string;
  valido: boolean;
  motivo: string | null;
  estado_nuevo: string | null;
  porcentaje: number | null;
  fecha_vencimiento: string | null;
}

export interface CuponCanjearIn {
  paciente_id: string;
  codigo: string;
}

export interface Cupon {
  id_cupon: number;
  codigo: string;
  porcentaje_descuento: number;
  estado: string;
  fecha_vencimiento: string;
  id_usuario: number;
  id_medico: number | null;
  id_paciente: number | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
  /** Nombre del médico asignado. */
  medico_nombre?: string | null;
  /** Nombre del paciente; solo llega al Médico tratante. */
  paciente_nombre?: string | null;
  /** Estudio del Pago donde se aplicó el cupón (estado «usado»). */
  id_estudio_uso?: number | null;
}

export interface CuponAsignadoOut {
  codigo: string;
  porcentaje: number;
  estado: string;
  fecha_vencimiento: string;
  id_medico: number | null;
  fecha_asignacion: string;
}

export interface CuponPage {
  items: Cupon[];
  count: number;
  page: number;
  page_size: number;
}

export interface CuponAsignarMedicoPayload {
  gerente_id: string;
  medico_id: string;
}

export interface CuponAsignarPacientePayload {
  medico_id: string;
  paciente_id: string;
}

export interface CuponValidarResponse {
  codigo: string;
  valido: boolean;
  motivo: string | null;
  estado_nuevo: string | null;
  porcentaje: number | null;
  fecha_vencimiento: string | null;
}

export interface CuponCanjearPayload {
  paciente_id: string;
  codigo: string;
}

// ============================================================
// Feature 3: Pagos
// ============================================================

export interface PagoIn {
  id_estudio: number;
  origen?: string;
  cupon_codigo?: string;
}

export interface PagoConCuponIn {
  cupon_codigo: string;
}

export interface ComprobanteARCAOut {
  estado: string;
  tipo_comprobante: number;
  punto_venta: number;
  numero_comprobante: number | null;
  cae: string;
  vencimiento_cae: string | null;
  importe_usd: number;
  cotizacion_usd: number;
  importe_ars: number;
  emisor_cuit: string;
  receptor_nombre: string;
  receptor_doc_tipo: string;
  receptor_doc_nro: string;
}

export interface Pago {
  id_pago: number;
  importe: number;
  origen: string;
  id_estudio: number;
  id_cupon: number | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
  importe_neto: number | null;
  porcentaje_descuento_aplicado: number | null;
  cuotas_totales?: number;
  cuota_actual?: number;
  monto_por_cuota?: number;
  comprobante_arca?: ComprobanteARCAOut;
}

export interface MPPreferenciaIn {
  id_estudio: number;
  cupon_codigo?: string;
  cuotas?: number;
}

export interface MPPreferenciaOut {
  preference_id: string;
  init_point: string;
  sandbox_init_point: string;
}

export interface RegistroFinanciero {
  id: number;
  tipo: string;
  fecha_creacion: string;
  pago_id: number | null;
  autorizacion_id: number | null;
  obra_social_id: number | null;
}

// ============================================================
// Feature 4-11: Logística / Extracciones / Bioinformática / Resultados
// ============================================================

export interface CentroExtraccion {
  id_centro: number;
  nombre: string;
  ubicacion: string;
  id_provincia: number;
  provincia: string;
  /** Coordenadas opcionales para el mapa; sin ellas el Centro solo aparece en la lista. */
  lat: number | null;
  lon: number | null;
}

/** Espejo de extracciones/schemas.py CentroAdminOut: vista del Administrativo (D-45/D-48). */
export interface CentroAdmin extends CentroExtraccion {
  /** Falso si el centro está desactivado: no da turnos nuevos, pero conserva los reservados. */
  activo: boolean;
  fecha_desactivacion: string | null;
  /** Transportista de la provincia del centro; null si la provincia todavía no tiene. */
  transportista: string | null;
  /** Turnos futuros reservados y no cancelados. */
  turnos_futuros: number;
}

/** Espejo de extracciones/schemas.py CentroIn (alta y edición del Administrativo). */
export interface CentroIn {
  nombre: string;
  ubicacion: string;
  id_provincia: number;
  lat: number | null;
  lon: number | null;
}

/** Simulación de la demo: turno todavía sin aviso del centro de extracción. */
export interface TurnoSinAviso {
  id_turno: number;
  fecha_hora: string;
  estudio: string;
  centro: string;
}

/** Día sin turnos por feriado (calendario oficial de feriados nacionales). */
export interface FeriadoTurno {
  fecha: string;
  nombre: string;
}

export interface EstudioTurno {
  id_estudio: number;
  patologias: string[];
  estado: string;
  medico_tratante: string | null;
  inasistencias: number;
  remuestreo: boolean;
  /** Causa del remuestreo: menos de 2 ml o muestra que la Facility informó inutilizable. */
  motivo_remuestreo?: 'insuficiente' | 'inutilizable' | null;
  turno_activo: {
    id_turno: number;
    fecha_hora: string;
    centro: string;
  } | null;
  habilitado: boolean;
  motivo: string;
  habilitacion_economica: boolean;
}

export interface TurnoExtraccion {
  id_turno: number;
  estudio_id: number;
  centro_id: number;
  hora_inicio: string;
  hora_fin: string;
  estado: string;
}

export interface ParadaOrden {
  id_recorre: number;
  id_centro: number;
  posicion: number;
  centro: string;
  lat: number | null;
  lon: number | null;
  muestras_para_retirar: number[];
  recogidas: number;
}

/** CT (P-54): Orden del día anterior del Transportista. Muestras atribuidas por fecha de recogida. */
export interface ParadaHistorial {
  posicion: number;
  centro: string;
}

export interface RecorridoHistorial {
  id_orden: number;
  fecha: string;
  paradas: ParadaHistorial[];
  muestras_recogidas: number;
  muestras_con_llegada: number;
}

export interface OrdenDelDia {
  id_orden: number;
  fecha: string;
  paradas: ParadaOrden[];
  en_transporte: number;
  /** null = no aplicada; true = stub; false = respuesta HTTP de optimización previa. */
  optimizacion_simulada: boolean | null;
  /** Orden estimado en el sistema por cercanía desde el laboratorio central. */
  orden_por_cercania: boolean;
  /** Laboratorio central: inicio y fin del recorrido en el mapa. */
  laboratorio_lat: number;
  laboratorio_lon: number;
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

export interface EstudioBandeja {
  id_estudio: number;
  patologias: string[];
  cantidad_genes: number;
  solicita_hallazgos_secundarios: boolean;
  fecha_recepcion_datos_crudos: string;
  pompe_urgente: boolean;
  estado: string;
}

export interface EstudioInformado {
  id_estudio: number;
  patologias: string[];
  cantidad_genes: number;
  cantidad_variantes: number;
  fecha_publicacion: string;
  resultado: string | null;
}

export interface EstudioHistorial {
  id_estudio: number;
  patologias: string[];
  medico_tratante: string | null;
  fecha_publicacion: string | null;
  informe_disponible: boolean;
  estado: string;
}

export interface InformeEmitido {
  id_informe: number;
  estudio_id: number;
  resultado: string;
  variantes: Variante[];
  fecha_emision: string;
  medico_nombre: string;
  aviso_enviado: boolean;
}

export interface DetalleEstudioBio {
  id_estudio: number;
  paciente: string;
  medico_tratante: string | null;
  patologias: string[];
  genes: Array<{ nombre: string }>;
  solicita_hallazgos_secundarios: boolean;
  fecha_recepcion_datos_crudos: string | null;
  tiene_datos_crudos: boolean;
  estado: string;
  variantes: VarianteRegistrada[];
}

export interface VarianteDisponible {
  identificador: string;
  proteina: string | null;
  clasificacion: string | null;
}

export interface VarianteRegistrada {
  id_variante: number;
  gen: string;
  identificador: string;
  clasificacion: string;
  en_informe: boolean;
}

export interface VariantesDisponibles {
  variantes: VarianteDisponible[];
  total: number;
  desplazamiento: number;
  simulado: boolean;
}

// ============================================================
// Tipos genéricos y utilitarios
// ============================================================

export interface Page<T> {
  items: T[];
  count: number;
}

// Alias para compatibilidad con servicios existentes
export type Pagina<T> = Page<T>;

export interface PagoPayload {
  id_estudio: number;
  origen?: string;
  cupon_codigo?: string;
  cuotas_totales?: 1 | 3 | 6 | 12;
}

export interface PagoConCuponPayload {
  cupon_codigo: string;
}

// ============================================================
// Feature 07: Estudios
// ============================================================

export interface AltaEstudioPayload {
  id_paciente: number;
  patologias: number[];
  genes_adicionales?: string[];
  solicita_hallazgos_secundarios?: boolean;
}

export interface EstudioOut {
  id_estudio: number;
  estado: string;
  solicita_hallazgos_secundarios: boolean;
  modalidad_economica: string;
  fecha_creacion: string;
  fecha_actualizacion: string;
  id_paciente: number;
  id_usuario: number;
  patologias: string[];
  genes_adicionales: number[];
  cantidad_genes: number;
}

export interface EstudioListOut {
  id: number;
  paciente: string;
  patologias: string;
  genes: number;
  hallazgos: string;
  estado: string;
}

export interface PatologiaOut {
  id_patologia: number;
  nombre: string;
}

export interface GenOut {
  id_gen: number;
  nombre: string;
}

// ============================================================
// Feature 07: Estudios — tipos adicionales para contrato backend
// ============================================================

export interface SintomaPatologiaOut {
  sctid: string;
  termino_preferido: string;
  tipo: 'Cardinal' | 'Secundario';
}

export interface CDSSConsultaOut {
  compatible: boolean;
  estrategia: string | null;
  patologias: Array<{ codigo: string; nombre: string }>;
  mensaje: string | null;
  simulado: boolean;
}

// ============================================================
// Fase 12: bandeja del Administrativo y Avisos internos (espejo de notificaciones/schemas.py)
// ============================================================

export type TipoElementoBandeja = 'estudio' | 'sample_set';

export interface GrupoBandeja {
  clave: string;
  nombre: string;
  tipo: TipoElementoBandeja;
  cantidad: number;
  /** true para el grupo del Ministerio: informativo, sin acción del Administrativo (P-23). */
  solo_lectura: boolean;
  ruta: string;
}

export interface ElementoBandeja {
  tipo: TipoElementoBandeja;
  id: number;
  codigo: string;
  detalle: string;
  estado: string;
  fecha: string;
}

/** Respuesta del Chatbot de pacientes (ESC-34; contrato del módulo 8 §3). */
export interface RespuestaChatbot {
  respuesta: string;
  conversacion_id: string | null;
  tipo: 'respuesta' | 'fuera_de_alcance' | 'derivar_medico' | 'sin_informacion' | string;
  simulado: boolean;
}

export interface AvisoInterno {
  id: number;
  evento: string;
  canal: string;
  fecha_envio: string;
  id_estudio: number | null;
  codigo_estudio: string | null;
}

// ============================================================
// Feature 12: Segundo Factor (2FA) por email - Paciente
// Espejo de usuarios/schemas.py
// ============================================================

export interface Codigo2FAIn {
  codigo: string; // exactamente 6 dígitos (0-9)
}

export interface Codigo2FAOut {
  exito: boolean;
  mensaje: string;
  expira_en_segundos?: number;
  reenvio_en_segundos?: number;
}

/** Reenvío de código 2FA: sin campos de entrada, el token viaja en cookie HttpOnly */
export type ReenviarCodigoIn = void;

export interface Requiere2FAOut {
  requiere_2fa: boolean;
}

/** Respuesta de login cuando requiere 2FA: espejo del backend con vencimientos opcionales. */
export interface Requiere2FAResponse {
  requiere_2fa: boolean;
  expira_en_segundos?: number;
  reenvio_en_segundos?: number;
}

export interface DispositivoConfianzaOut {
  id_dispositivo: number;
  nombre_legible: string;
  fecha_ultimo_uso: string;
  activo: boolean;
  huella: string; // últimos 8 chars del token_hash, no el hash completo
}

// ============================================================
// Fase 06: Pacientes (espejo de pacientes/schemas.py)
// ============================================================

/** O21, V01 p.7: valores que valida el backend (pacientes/services.py::TIPOS_SOSPECHA). */
export type TipoSospecha = 'Clínica' | 'Familiar';

/** Feature 2: síntoma elegido en el buscador de SNOMED (pacientes/schemas.py::SintomaAltaIn). */
export interface SintomaAltaPayload {
  sctid: string;
  termino_preferido: string;
}

export interface AltaPacientePayload {
  dni: string;
  nombre: string;
  apellido: string;
  /** Formato ISO yyyy-mm-dd (valor de <input type="date">). */
  fecha_nacimiento: string;
  telefono: string;
  email: string;
  resumen_historia_clinica: string;
  tipo_sospecha: TipoSospecha;
  /** Opcionales en el contrato: V01 y la exención P-01 se validan en el servicio. Se ignoran si el DNI ya existe. */
  sintomas?: SintomaAltaPayload[];
  /**
   * IDs mostrados por la vista previa. D-31: el backend recalcula V01 ∩ CDSS ∩ D-01 y autoincluye todas las
   * coincidencias, aunque el cliente omita alguna; una explícita ajena se rechaza. Se omiten si no hay síntomas.
   */
  patologias?: number[];

  /** Features 7 y 8: Información familiar opcional (O46). Se ignora si el DNI ya existe. */
  familiares?: FamiliarPayload[];
}

/** Estado de la sugerencia del CDSS (P-19 provisorio): con `una` o `varias` el alta es posible. */
export type EstadoSugerenciaPatologias = 'una' | 'varias' | 'sin_coincidencias' | 'no_compatible';

export interface PatologiaSugerida {
  id_patologia: number;
  nombre: string;
  genes_obligatorios: string[];
}

/** Identificación devuelta por GET /api/pacientes; el ID solo se usa internamente. */
export interface PacienteResumen {
  id_paciente: number;
  dni: string | null;
  nombre: string | null;
  apellido: string | null;
}

export interface PreconfiguracionEstudio {
  id_paciente: number;
  patologias: PatologiaSugerida[];
}

/**
 * Patología de la vista previa del alta. `cumple_validacion` es V01 (feature 5, D-23): los síntomas elegidos incluyen su
 * cardinal o al menos dos secundarios según el catálogo propio del core. Si no cumple, `mensaje_validacion` es un
 * texto del core. El alta lo vuelve a evaluar en el servidor.
 */
export interface PatologiaSugeridaPrevia extends PatologiaSugerida {
  cumple_validacion: boolean;
  mensaje_validacion: string | null;
}

/** Respuesta de POST /api/pacientes/patologias-sugeridas/. `mensaje` es del core, no del CDSS. */
export interface PatologiasSugeridasResultado {
  estado: EstadoSugerenciaPatologias;
  puede_continuar: boolean;
  patologias: PatologiaSugeridaPrevia[];
  mensaje: string;
  simulado: boolean;
}

/**
 * Respuesta del alta: 201 si creó al Paciente, 200 si ya existía y se lo seleccionó (`existente`).
 * No incluye la contraseña inicial ni datos clínicos.
 */
export interface AltaPacienteResultado {
  id_paciente: number;
  dni: string | null;
  nombre: string | null;
  apellido: string | null;
  existente: boolean;
  /** Familiograma inicial (ESC-04). null si no se cargó Información familiar o el Paciente ya existía. */
  familiograma: GeneracionFamiliograma | null;
}

// ------------------------------------------------------------
// Fase 06, features 7 y 8: Información familiar y Familiograma
// (espejo de pacientes/schemas.py; plan-familiograma.md)
// ------------------------------------------------------------

/** Valores del Módulo de familiograma. CT: dato del contrato, no está en O46. */
export type SexoFamiliar = 'hombre' | 'mujer' | 'no_identificado';

export interface FamiliarPayload {
  /** id del catálogo GET /pacientes/parentescos (1–15; el 0 es el paciente). */
  codigo_parentesco: number;
  nombre: string;
  apellido: string;
  sexo?: SexoFamiliar | null;
  edad?: number | null;
  fallecido: boolean;
  sintomas: SintomaAltaPayload[];
  /** ids de Patologías del catálogo (diagnóstico conocido). */
  diagnosticos: number[];
}

export interface Parentesco {
  id: number;
  parentesco: string;
}

export interface ParentescosOut {
  parentescos: Parentesco[];
  simulado: boolean;
}

export type EstadoGeneracionFamiliograma = 'generado' | 'no_generado' | 'sin_informacion';

export interface GeneracionFamiliograma {
  estado: EstadoGeneracionFamiliograma;
  mensaje: string | null;
  advertencias: string[];
  tipo_contenido: string | null;
  /** SVG en base64: solo en la respuesta del alta. Mostrar siempre con <img>. */
  imagen_base64: string | null;
  simulado: boolean;
}

export interface FamiliarOut {
  id_familiar: number;
  codigo_parentesco: number | null;
  parentesco: string;
  nombre: string;
  apellido: string;
  sexo: SexoFamiliar | null;
  edad: number | null;
  fallecido: boolean;
  sintomas: SintomaAltaPayload[];
  diagnosticos: Array<{ id_patologia: number; nombre: string }>;
}

/** Último Familiograma generado. `actual` es false si la Información familiar cambió después (D-11). */
export interface FamiliogramaOut {
  id_familiograma: number;
  fecha_generacion: string;
  actual: boolean;
  advertencias: string[];
  simulado: boolean;
}

export interface InformacionFamiliar {
  id_paciente: number;
  version: number;
  familiares: FamiliarOut[];
  familiograma: FamiliogramaOut | null;
  generacion: GeneracionFamiliograma | null;
}

// ============================================================
// Feature 07: Gestión Económica - Solicitudes de Obra Social
// ============================================================

/** Estados de la solicitud (espejo de SolicitudEstado del backend). */
export type EstadoSolicitud =
  | 'pendiente'
  | 'autorizada'
  | 'rechazada'
  | 'desistida'
  | 'en_reclamo';

/** Payload para crear una solicitud (POST /solicitudes).
 *  id_obra_social es el id del catálogo externo del módulo de obras sociales (str, ej. "sim-os-001").
 *  Espejo de CrearSolicitudIn del backend. */
export interface CrearSolicitudPayload {
  id_estudio: number;
  id_obra_social: string;
  numero_afiliado: string;
}

/** Solicitud de obra social - salida para Administrativo (CON url_autorizar y url_rechazar).
 *  Espejo de SolicitudOut del backend. */
export interface SolicitudOut {
  id_solicitud: number;
  referencia_externa: number;
  id_solicitud_externa: string | null;
  id_obra_social: number;
  numero_afiliado: string;
  estado: EstadoSolicitud;
  url_autorizar: string | null;
  url_rechazar: string | null;
  porcentaje_cobertura: number | null;
  porcentaje_cobertura_defecto?: number | string | null;
  motivo_rechazo: string | null;
  reclamo_cargado: boolean;
  demanda_presentada_en: string | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
  obra_social_nombre?: string | null;
}

/** Solicitud de obra social - salida para Paciente (SIN url_autorizar ni url_rechazar).
 *  Nunca expone la ruta ni URL del archivo.
 *  Espejo de SolicitudOutPaciente del backend. */
export interface SolicitudOutPaciente {
  id_solicitud: number;
  referencia_externa: number;
  id_solicitud_externa: string | null;
  id_obra_social: number;
  numero_afiliado: string;
  estado: EstadoSolicitud;
  porcentaje_cobertura: string | null;
  motivo_rechazo: string | null;
  reclamo_cargado: boolean;
  demanda_presentada_en: string | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

// Fase 06, feature 9 (reenvío de credenciales; espejo de pacientes/schemas.py)
export interface ReenvioCredenciales {
  enviado: boolean;
  mensaje: string;
=======
// Shared types for frontend - Espejo exacto snake_case de schemas backend (ninja-react-contract)

export interface Usuario {
  // Espejo de usuarios/schemas.py UsuarioOut.
  id_usuario: number;
  login: string;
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

export interface RegistroTransportistaPayload {
  login: string;
  password: string;
  nombre: string;
  apellido: string;
  telefono: string;
  email: string;
  id_provincia: number;
}

export interface ProvinciaOut {
  id_provincia: number;
  nombre: string;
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
  | 'gerente'
  | 'director';

export interface Estudio {
  id: number;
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

export interface SampleSetLote {
  id_sample_set: number;
  localizacion: string;
  url_retiro_fedex: string | null;
  sellado: boolean;
  fecha_autorizacion_ministerio: string | null;
  cantidad: number;
  tiene_csv: boolean;
  fecha_hora_retiro_fedex: string | null;
  origen: Array<{ transportista: string; cantidad: number }>;
  estado_cantidad: string;
  pompe_urgente: boolean;
  fecha_creacion: string;
  /** true si la URL de estado la devolvió el stub de FedEx (skill §11). */
  retiro_fedex_simulado: boolean;
  /** V13 / E19: en condiciones de envío (completo o Pompe urgente); el lote ya no admite Muestras. */
  listo_envio: boolean;
  fecha_listo_envio: string | null;
}

/** Etapas del filtro `GET /logistica/sample-sets?etapa=` (CT, logistica/schemas.py EtapaLote). */
export type EtapaLote =
  | 'pendiente_autorizacion'
  | 'autorizados'
  | 'autorizado'
  | 'sellado'
  | 'retiro_programado'
  | 'en_viaje';

/** Espejo de logistica/schemas.py ResumenSampleSetsOut. */
export type ResumenSampleSets = Record<EtapaLote, number>;

export interface Variante {
  id: number;
  estudio_id: number;
  gen: string;
  variante_hgvs: string;
  clasificacion: string;
  en_informe: boolean;
}

export interface Informe {
  id: number;
  estudio_id: number;
  resultado: string;
  variantes: Variante[];
  fecha_emision: string;
  medico_nombre: string;
  aviso_enviado: boolean;
}

export interface AvisoMuestra {
  id_muestra: number;
  recibido: string;
  centro: string;
  provincia: string;
  estudio: string;
  volumen_ml: string | null;
  insuficiente: boolean | null;
  estado_logistico: string;
  remuestreo: boolean;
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

export interface MuestraTransporte {
  id_muestra: number;
  estado_logistico: string;
  fecha_recogida: string | null;
  fecha_llegada_central: string | null;
}

// ============================================================
// Feature 1: Presupuestos y Obras Sociales
// ============================================================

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
  habilitacion_completa?: boolean | null;
  porcentaje_cobertura?: string | null;
  saldo_a_pagar?: string | null;
  /** D-40: lo calcula el backend; null = no corre plazo */
  vence_en?: string | null;
  vencido?: boolean;
  /** D-43: con el plazo vencido, el Paciente pide un plazo nuevo (una vez) o desiste del estudio */
  puede_renovar_plazo?: boolean;
  plazo_renovado?: boolean;
  desistido?: boolean;
  fecha_desistimiento?: string | null;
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

export interface AutorizacionIn {
  id_estudio: number;
  id_obra_social: number;
  resultado: 'Autorizada' | 'Rechazada';
}

export interface RegistroFinancieroOut {
  id: number;
  tipo: string;
  fecha_creacion: string;
  pago_id: number | null;
  autorizacion_id: number | null;
  obra_social_id: number | null;
}

// ============================================================
// Feature 2: Cupones
// ============================================================

export interface CuponLotePayload {
  gerente_id: string;
  cantidad: number;
  porcentaje_descuento: number;
}

export interface CuponLoteResponse {
  cupones: CuponResumen[];
}

export interface CuponResumen {
  codigo: string;
  porcentaje: number;
  estado: string;
  fecha_vencimiento: string;
  gerente_id: string;
}

export interface CuponAsignarMedicoIn {
  gerente_id: string;
  medico_id: string;
}

export interface CuponAsignarPacienteIn {
  medico_id: string;
  paciente_id: string;
}

export interface CuponValidarOut {
  codigo: string;
  valido: boolean;
  motivo: string | null;
  estado_nuevo: string | null;
  porcentaje: number | null;
  fecha_vencimiento: string | null;
}

export interface CuponCanjearIn {
  paciente_id: string;
  codigo: string;
}

export interface Cupon {
  id_cupon: number;
  codigo: string;
  porcentaje_descuento: number;
  estado: string;
  fecha_vencimiento: string;
  id_usuario: number;
  id_medico: number | null;
  id_paciente: number | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
  /** Nombre del médico asignado. */
  medico_nombre?: string | null;
  /** Nombre del paciente; solo llega al Médico tratante. */
  paciente_nombre?: string | null;
  /** Estudio del Pago donde se aplicó el cupón (estado «usado»). */
  id_estudio_uso?: number | null;
}

export interface CuponAsignadoOut {
  codigo: string;
  porcentaje: number;
  estado: string;
  fecha_vencimiento: string;
  id_medico: number | null;
  fecha_asignacion: string;
}

export interface CuponPage {
  items: Cupon[];
  count: number;
  page: number;
  page_size: number;
}

export interface CuponAsignarMedicoPayload {
  gerente_id: string;
  medico_id: string;
}

export interface CuponAsignarPacientePayload {
  medico_id: string;
  paciente_id: string;
}

export interface CuponValidarResponse {
  codigo: string;
  valido: boolean;
  motivo: string | null;
  estado_nuevo: string | null;
  porcentaje: number | null;
  fecha_vencimiento: string | null;
}

export interface CuponCanjearPayload {
  paciente_id: string;
  codigo: string;
}

// ============================================================
// Feature 3: Pagos
// ============================================================

export interface PagoIn {
  id_estudio: number;
  origen?: string;
  cupon_codigo?: string;
}

export interface PagoConCuponIn {
  cupon_codigo: string;
}

export interface ComprobanteARCAOut {
  estado: string;
  tipo_comprobante: number;
  punto_venta: number;
  numero_comprobante: number | null;
  cae: string;
  vencimiento_cae: string | null;
  importe_usd: number;
  cotizacion_usd: number;
  importe_ars: number;
  emisor_cuit: string;
  receptor_nombre: string;
  receptor_doc_tipo: string;
  receptor_doc_nro: string;
}

export interface Pago {
  id_pago: number;
  importe: number;
  origen: string;
  id_estudio: number;
  id_cupon: number | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
  importe_neto: number | null;
  porcentaje_descuento_aplicado: number | null;
  cuotas_totales?: number;
  cuota_actual?: number;
  monto_por_cuota?: number;
  comprobante_arca?: ComprobanteARCAOut;
}

export interface MPPreferenciaIn {
  id_estudio: number;
  cupon_codigo?: string;
  cuotas?: number;
}

export interface MPPreferenciaOut {
  preference_id: string;
  init_point: string;
  sandbox_init_point: string;
}

export interface RegistroFinanciero {
  id: number;
  tipo: string;
  fecha_creacion: string;
  pago_id: number | null;
  autorizacion_id: number | null;
  obra_social_id: number | null;
}

// ============================================================
// Feature 4-11: Logística / Extracciones / Bioinformática / Resultados
// ============================================================

export interface CentroExtraccion {
  id_centro: number;
  ubicacion: string;
  provincia: string;
  /** Coordenadas opcionales para el mapa; sin ellas el Centro solo aparece en la lista. */
  lat: number | null;
  lon: number | null;
}

/** Día sin turnos por feriado (calendario oficial de feriados nacionales). */
export interface FeriadoTurno {
  fecha: string;
  nombre: string;
}

export interface EstudioTurno {
  id_estudio: number;
  patologias: string[];
  estado: string;
  inasistencias: number;
  remuestreo: boolean;
  turno_activo: {
    id_turno: number;
    fecha_hora: string;
    centro: string;
  } | null;
  habilitado: boolean;
  motivo: string;
  habilitacion_economica: boolean;
}

export interface TurnoExtraccion {
  id_turno: number;
  estudio_id: number;
  centro_id: number;
  hora_inicio: string;
  hora_fin: string;
  estado: string;
}

export interface ParadaOrden {
  id_recorre: number;
  id_centro: number;
  posicion: number;
  centro: string;
  lat: number | null;
  lon: number | null;
  muestras_para_retirar: number[];
  recogidas: number;
}

/** CT (P-54): Orden del día anterior del Transportista. Muestras atribuidas por fecha de recogida. */
export interface ParadaHistorial {
  posicion: number;
  centro: string;
}

export interface RecorridoHistorial {
  id_orden: number;
  fecha: string;
  paradas: ParadaHistorial[];
  muestras_recogidas: number;
  muestras_con_llegada: number;
}

export interface OrdenDelDia {
  id_orden: number;
  fecha: string;
  paradas: ParadaOrden[];
  en_transporte: number;
  /** null = no aplicada; true = stub; false = respuesta HTTP de optimización previa. */
  optimizacion_simulada: boolean | null;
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

export interface EstudioBandeja {
  id_estudio: number;
  patologias: string[];
  cantidad_genes: number;
  solicita_hallazgos_secundarios: boolean;
  fecha_recepcion_datos_crudos: string;
  pompe_urgente: boolean;
  estado: string;
}

export interface EstudioInformado {
  id_estudio: number;
  patologias: string[];
  cantidad_genes: number;
  cantidad_variantes: number;
  fecha_publicacion: string;
  resultado: string | null;
}

export interface EstudioHistorial {
  id_estudio: number;
  patologias: string[];
  medico_tratante: string | null;
  fecha_publicacion: string | null;
  informe_disponible: boolean;
  estado: string;
}

export interface InformeEmitido {
  id_informe: number;
  estudio_id: number;
  resultado: string;
  variantes: Variante[];
  fecha_emision: string;
  medico_nombre: string;
  aviso_enviado: boolean;
}

export interface DetalleEstudioBio {
  id_estudio: number;
  paciente: string;
  medico_tratante: string | null;
  patologias: string[];
  genes: Array<{ nombre: string }>;
  solicita_hallazgos_secundarios: boolean;
  fecha_recepcion_datos_crudos: string | null;
  tiene_datos_crudos: boolean;
  estado: string;
  variantes: VarianteRegistrada[];
}

export interface VarianteDisponible {
  identificador: string;
  proteina: string | null;
  clasificacion: string | null;
}

export interface VarianteRegistrada {
  id_variante: number;
  gen: string;
  identificador: string;
  clasificacion: string;
  en_informe: boolean;
}

export interface VariantesDisponibles {
  variantes: VarianteDisponible[];
  total: number;
  desplazamiento: number;
  simulado: boolean;
}

// ============================================================
// Tipos genéricos y utilitarios
// ============================================================

export interface Page<T> {
  items: T[];
  count: number;
}

// Alias para compatibilidad con servicios existentes
export type Pagina<T> = Page<T>;

export interface PagoPayload {
  id_estudio: number;
  origen?: string;
  cupon_codigo?: string;
  cuotas_totales?: 1 | 3 | 6 | 12;
}

export interface PagoConCuponPayload {
  cupon_codigo: string;
}

// ============================================================
// Feature 07: Estudios
// ============================================================

export interface AltaEstudioPayload {
  id_paciente: number;
  patologias: number[];
  genes_adicionales?: string[];
  solicita_hallazgos_secundarios?: boolean;
}

export interface EstudioOut {
  id_estudio: number;
  estado: string;
  solicita_hallazgos_secundarios: boolean;
  modalidad_economica: string;
  fecha_creacion: string;
  fecha_actualizacion: string;
  id_paciente: number;
  id_usuario: number;
  patologias: string[];
  genes_adicionales: number[];
  cantidad_genes: number;
}

export interface EstudioListOut {
  id: number;
  paciente: string;
  patologias: string;
  genes: number;
  hallazgos: string;
  estado: string;
}

export interface PatologiaOut {
  id_patologia: number;
  nombre: string;
}

export interface GenOut {
  id_gen: number;
  nombre: string;
}

// ============================================================
// Feature 07: Estudios — tipos adicionales para contrato backend
// ============================================================

export interface SintomaPatologiaOut {
  sctid: string;
  termino_preferido: string;
  tipo: 'Cardinal' | 'Secundario';
}

export interface CDSSConsultaOut {
  compatible: boolean;
  estrategia: string | null;
  patologias: Array<{ codigo: string; nombre: string }>;
  mensaje: string | null;
  simulado: boolean;
}

// ============================================================
// Fase 12: bandeja del Administrativo y Avisos internos (espejo de notificaciones/schemas.py)
// ============================================================

export type TipoElementoBandeja = 'estudio' | 'sample_set';

export interface GrupoBandeja {
  clave: string;
  nombre: string;
  tipo: TipoElementoBandeja;
  cantidad: number;
  /** true para el grupo del Ministerio: informativo, sin acción del Administrativo (P-23). */
  solo_lectura: boolean;
  ruta: string;
}

export interface ElementoBandeja {
  tipo: TipoElementoBandeja;
  id: number;
  codigo: string;
  detalle: string;
  estado: string;
  fecha: string;
}

/** Respuesta del Chatbot de pacientes (ESC-34; contrato del módulo 8 §3). */
export interface RespuestaChatbot {
  respuesta: string;
  conversacion_id: string | null;
  tipo: 'respuesta' | 'fuera_de_alcance' | 'derivar_medico' | 'sin_informacion' | string;
  simulado: boolean;
}

export interface AvisoInterno {
  id: number;
  evento: string;
  canal: string;
  fecha_envio: string;
  id_estudio: number | null;
  codigo_estudio: string | null;
}

// ============================================================
// Feature 12: Segundo Factor (2FA) por email - Paciente
// Espejo de usuarios/schemas.py
// ============================================================

export interface Codigo2FAIn {
  codigo: string; // exactamente 6 dígitos (0-9)
}

export interface Codigo2FAOut {
  exito: boolean;
  mensaje: string;
  expira_en_segundos?: number;
  reenvio_en_segundos?: number;
}

/** Reenvío de código 2FA: sin campos de entrada, el token viaja en cookie HttpOnly */
export type ReenviarCodigoIn = void;

export interface Requiere2FAOut {
  requiere_2fa: boolean;
}

/** Respuesta de login cuando requiere 2FA: espejo del backend con vencimientos opcionales. */
export interface Requiere2FAResponse {
  requiere_2fa: boolean;
  expira_en_segundos?: number;
  reenvio_en_segundos?: number;
}

export interface DispositivoConfianzaOut {
  id_dispositivo: number;
  nombre_legible: string;
  fecha_ultimo_uso: string;
  activo: boolean;
  huella: string; // últimos 8 chars del token_hash, no el hash completo
}

// ============================================================
// Fase 06: Pacientes (espejo de pacientes/schemas.py)
// ============================================================

/** O21, V01 p.7: valores que valida el backend (pacientes/services.py::TIPOS_SOSPECHA). */
export type TipoSospecha = 'Clínica' | 'Familiar';

/** Feature 2: síntoma elegido en el buscador de SNOMED (pacientes/schemas.py::SintomaAltaIn). */
export interface SintomaAltaPayload {
  sctid: string;
  termino_preferido: string;
}

export interface AltaPacientePayload {
  dni: string;
  nombre: string;
  apellido: string;
  /** Formato ISO yyyy-mm-dd (valor de <input type="date">). */
  fecha_nacimiento: string;
  telefono: string;
  email: string;
  resumen_historia_clinica: string;
  tipo_sospecha: TipoSospecha;
  /** Opcionales en el contrato: V01 y la exención P-01 se validan en el servicio. Se ignoran si el DNI ya existe. */
  sintomas?: SintomaAltaPayload[];
  /**
   * IDs mostrados por la vista previa. D-31: el backend recalcula V01 ∩ CDSS ∩ D-01 y autoincluye todas las
   * coincidencias, aunque el cliente omita alguna; una explícita ajena se rechaza. Se omiten si no hay síntomas.
   */
  patologias?: number[];

  /** Features 7 y 8: Información familiar opcional (O46). Se ignora si el DNI ya existe. */
  familiares?: FamiliarPayload[];

  /**
   * Feature 10 (S04, P-29 provisorio): correo del padre, madre o tutor. Obligatorio si el paciente es menor de
   * `EDAD_MAYORIA` años (`lib/validaciones.ts`); enviarlo para un mayor da 422. Recibe copia de las credenciales
   * iniciales. Se ignora si el DNI ya existe. La respuesta no lo devuelve.
   */
  correo_tutor?: string;
}

/** Estado de la sugerencia del CDSS (P-19 provisorio): con `una` o `varias` el alta es posible. */
export type EstadoSugerenciaPatologias = 'una' | 'varias' | 'sin_coincidencias' | 'no_compatible';

export interface PatologiaSugerida {
  id_patologia: number;
  nombre: string;
  genes_obligatorios: string[];
}

/** Identificación devuelta por GET /api/pacientes; el ID solo se usa internamente. */
export interface PacienteResumen {
  id_paciente: number;
  dni: string | null;
  nombre: string | null;
  apellido: string | null;
}

export interface PreconfiguracionEstudio {
  id_paciente: number;
  patologias: PatologiaSugerida[];
}

/**
 * Patología de la vista previa del alta. `cumple_validacion` es V01 (feature 5, D-23): los síntomas elegidos incluyen su
 * cardinal o al menos dos secundarios según el catálogo propio del core. Si no cumple, `mensaje_validacion` es un
 * texto del core. El alta lo vuelve a evaluar en el servidor.
 */
export interface PatologiaSugeridaPrevia extends PatologiaSugerida {
  cumple_validacion: boolean;
  mensaje_validacion: string | null;
}

/** Respuesta de POST /api/pacientes/patologias-sugeridas/. `mensaje` es del core, no del CDSS. */
export interface PatologiasSugeridasResultado {
  estado: EstadoSugerenciaPatologias;
  puede_continuar: boolean;
  patologias: PatologiaSugeridaPrevia[];
  mensaje: string;
  simulado: boolean;
}

/**
 * Respuesta del alta: 201 si creó al Paciente, 200 si ya existía y se lo seleccionó (`existente`).
 * No incluye la contraseña inicial ni datos clínicos.
 */
export interface AltaPacienteResultado {
  id_paciente: number;
  dni: string | null;
  nombre: string | null;
  apellido: string | null;
  existente: boolean;
  /** Familiograma inicial (ESC-04). null si no se cargó Información familiar o el Paciente ya existía. */
  familiograma: GeneracionFamiliograma | null;
}

// ------------------------------------------------------------
// Fase 06, features 7 y 8: Información familiar y Familiograma
// (espejo de pacientes/schemas.py; plan-familiograma.md)
// ------------------------------------------------------------

/** Valores del Módulo de familiograma. CT: dato del contrato, no está en O46. */
export type SexoFamiliar = 'hombre' | 'mujer' | 'no_identificado';

export interface FamiliarPayload {
  /** id del catálogo GET /pacientes/parentescos (1–15; el 0 es el paciente). */
  codigo_parentesco: number;
  nombre: string;
  apellido: string;
  sexo?: SexoFamiliar | null;
  edad?: number | null;
  fallecido: boolean;
  sintomas: SintomaAltaPayload[];
  /** ids de Patologías del catálogo (diagnóstico conocido). */
  diagnosticos: number[];
}

export interface Parentesco {
  id: number;
  parentesco: string;
}

export interface ParentescosOut {
  parentescos: Parentesco[];
  simulado: boolean;
}

export type EstadoGeneracionFamiliograma = 'generado' | 'no_generado' | 'sin_informacion';

export interface GeneracionFamiliograma {
  estado: EstadoGeneracionFamiliograma;
  mensaje: string | null;
  advertencias: string[];
  tipo_contenido: string | null;
  /** SVG en base64: solo en la respuesta del alta. Mostrar siempre con <img>. */
  imagen_base64: string | null;
  simulado: boolean;
}

export interface FamiliarOut {
  id_familiar: number;
  codigo_parentesco: number | null;
  parentesco: string;
  nombre: string;
  apellido: string;
  sexo: SexoFamiliar | null;
  edad: number | null;
  fallecido: boolean;
  sintomas: SintomaAltaPayload[];
  diagnosticos: Array<{ id_patologia: number; nombre: string }>;
}

/** Último Familiograma generado. `actual` es false si la Información familiar cambió después (D-11). */
export interface FamiliogramaOut {
  id_familiograma: number;
  fecha_generacion: string;
  actual: boolean;
  advertencias: string[];
  simulado: boolean;
}

export interface InformacionFamiliar {
  id_paciente: number;
  version: number;
  familiares: FamiliarOut[];
  familiograma: FamiliogramaOut | null;
  generacion: GeneracionFamiliograma | null;
}

// ============================================================
// Feature 07: Gestión Económica - Solicitudes de Obra Social
// ============================================================

/** Estados de la solicitud (espejo de SolicitudEstado del backend). */
export type EstadoSolicitud =
  | 'pendiente'
  | 'autorizada'
  | 'rechazada'
  | 'desistida'
  | 'en_reclamo';

/** Payload para crear una solicitud (POST /solicitudes).
 *  id_obra_social es el id del catálogo externo del módulo de obras sociales (str, ej. "sim-os-001").
 *  Espejo de CrearSolicitudIn del backend. */
export interface CrearSolicitudPayload {
  id_estudio: number;
  id_obra_social: string;
  numero_afiliado: string;
}

/** Solicitud de obra social - salida para Administrativo (CON url_autorizar y url_rechazar).
 *  Espejo de SolicitudOut del backend. */
export interface SolicitudOut {
  id_solicitud: number;
  referencia_externa: number;
  id_solicitud_externa: string | null;
  id_obra_social: number;
  numero_afiliado: string;
  estado: EstadoSolicitud;
  url_autorizar: string | null;
  url_rechazar: string | null;
  porcentaje_cobertura: number | null;
  porcentaje_cobertura_defecto?: number | string | null;
  motivo_rechazo: string | null;
  reclamo_cargado: boolean;
  demanda_presentada_en: string | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
  obra_social_nombre?: string | null;
}

/** Solicitud de obra social - salida para Paciente (SIN url_autorizar ni url_rechazar).
 *  Nunca expone la ruta ni URL del archivo.
 *  Espejo de SolicitudOutPaciente del backend. */
export interface SolicitudOutPaciente {
  id_solicitud: number;
  referencia_externa: number;
  id_solicitud_externa: string | null;
  id_obra_social: number;
  numero_afiliado: string;
  estado: EstadoSolicitud;
  porcentaje_cobertura: string | null;
  motivo_rechazo: string | null;
  reclamo_cargado: boolean;
  demanda_presentada_en: string | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

// Fase 06, feature 9 (reenvío de credenciales; espejo de pacientes/schemas.py)
export interface ReenvioCredenciales {
  enviado: boolean;
  mensaje: string;
>>>>>>> e8e45b1759c0e71db52bc2a873305cdadbdfc487
}