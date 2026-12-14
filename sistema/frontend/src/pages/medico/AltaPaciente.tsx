// Alta de paciente (ESC-03, ESC-36): secciones numeradas, errores junto a cada campo con foco en el primero,
// Enter envía, «Cancelar» vuelve sin guardar y el éxito se confirma con un aviso (Nielsen N1, N3, N5, N9).
import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { Mic, MicOff } from 'lucide-react';
import {
  Alert, Button, Card, Checkbox, Chip, Combobox, DatePicker, Input, Label, PageHeader, SectionHeader, SegmentedControl, Tag, Textarea,
} from '@/components/ui';
import { avisarExito } from '@/lib/toast';
import { aIsoDia } from '@/lib/formato';
import {
  EDAD_MAYORIA, LARGO, esMenorDeEdad, sinEspacios, soloDigitos, soloNombre, soloTelefono, validarDni, validarEmail,
  validarNombre, validarTelefono, validarTexto,
} from '@/lib/validaciones';
import { useDictado } from '@/hooks/useDictado';
import { BuscadorSintomas, type SintomaElegido } from '@/components/sintomas/BuscadorSintomas';
import { EditorInformacionFamiliar } from '@/components/familia/EditorInformacionFamiliar';
import { familiarAPayload, type FamiliarEditable } from '@/components/familia/familiares';
import { VistaFamiliograma } from '@/components/familia/VistaFamiliograma';
import { ApiError } from '@/services/api';
import { pacientesService } from '@/services/pacientes';
import { listarPatologias } from '@/services/estudios';
import {
  accesoAltaEstudio, erroresDeApiAlta, filtrarPatologiasDisponibles, fusionarPatologiasSeleccionadas, padronSegunError,
  type PadronPaciente,
} from './altaPacienteUtils';
import type {
  AltaPacientePayload,
  AltaPacienteResultado,
  PatologiaOut,
  PatologiasSugeridasResultado,
  ReenvioCredenciales,
  TipoSospecha,
} from '@/types';

const OPCIONES_SOSPECHA: Array<{ value: TipoSospecha; label: string }> = [
  { value: 'Clínica', label: 'Sospecha clínica' },
  { value: 'Familiar', label: 'Sospecha familiar (antecedentes)' },
];

const FORMULARIO_VACIO = {
  dni: '',
  nombre: '',
  apellido: '',
  fechaNacimiento: '',
  telefono: '',
  email: '',
};

type CampoValidado = keyof typeof FORMULARIO_VACIO | 'resumen' | 'correoTutor' | 'patologias' | 'familiares' | 'tipoSospecha';
type ErroresCampo = Partial<Record<CampoValidado, string>>;

/** Prevalidación del cliente (ESC-36), por campo. El backend es la fuente de verdad y repite todas las reglas. */
const REGLAS: Record<keyof typeof FORMULARIO_VACIO, (v: string) => string | null> = {
  dni: (v) => validarDni(v),
  nombre: (v) => validarNombre(v, 'el nombre'),
  apellido: (v) => validarNombre(v, 'el apellido'),
  fechaNacimiento: (v) => (v ? null : 'Elegí la fecha de nacimiento.'),
  telefono: (v) => validarTelefono(v),
  email: (v) => validarEmail(v),
};

/**
 * Feature 10 (S04, P-29 provisorio): el correo del padre, madre o tutor es obligatorio si el paciente es menor. El
 * backend vuelve a calcular la edad con su fecha y es quien decide.
 */
function validarCorreoTutor(valor: string): string | null {
  return valor.trim() ? validarEmail(valor) : 'Ingresá el email del padre, madre o tutor.';
}

function validar(f: typeof FORMULARIO_VACIO, resumen: string, correoTutor: string, esMenor: boolean): ErroresCampo {
  const e: ErroresCampo = {};
  (Object.keys(REGLAS) as Array<keyof typeof FORMULARIO_VACIO>).forEach((campo) => {
    const error = REGLAS[campo](f[campo]);
    if (error) e[campo] = error;
  });
  const errorResumen = validarTexto(resumen, 'el resumen de la historia clínica');
  if (errorResumen) e.resumen = errorResumen;
  if (esMenor) {
    const errorTutor = validarCorreoTutor(correoTutor);
    if (errorTutor) e.correoTutor = errorTutor;
  }
  return e;
}

/** Lleva el foco al primer campo con error, después de que se pinten los mensajes. */
const enfocarPrimerError = () =>
  window.setTimeout(() => document.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus(), 0);

export function AltaPaciente() {
  const navigate = useNavigate();
  const [form, setForm] = useState(FORMULARIO_VACIO);
  const [tipoSospecha, setTipoSospecha] = useState<TipoSospecha>('Clínica');
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errores, setErrores] = useState<ErroresCampo>({});
  const [intentoGuardar, setIntentoGuardar] = useState(false);
  const [creado, setCreado] = useState<AltaPacienteResultado | null>(null);
  // Feature 10 (S04, P-29 provisorio): solo el correo del Tutor, sin cuenta. Se pide si el paciente es menor.
  const [correoTutor, setCorreoTutor] = useState('');
  const esMenor = form.fechaNacimiento ? esMenorDeEdad(form.fechaNacimiento) : false;
  // Si el alta creada incluyó al Tutor, el aviso de éxito lo menciona (el formulario ya se vació).
  const [copiaTutor, setCopiaTutor] = useState(false);
  // Reenvío de credenciales iniciales (plan-reenvio-credenciales.md): solo para Pacientes dados de alta aquí.
  const [reenviando, setReenviando] = useState(false);
  const [reenvio, setReenvio] = useState<ReenvioCredenciales | null>(null);
  const [errorReenvio, setErrorReenvio] = useState<string | null>(null);
  // Dictado por voz del resumen (t-3-12-4, Deseable): agrega al texto actual, que sigue editable.
  const [resumen, setResumen] = useState('');
  const agregarDictado = useCallback(
    (fragmento: string) => setResumen((actual) => (actual.trim() ? `${actual.trimEnd()} ${fragmento}` : fragmento)),
    [],
  );
  const dictado = useDictado(agregarDictado);
  // Feature 2: los síntomas elegidos se envían en el alta (el backend los confirma en SNOMED, P-33).
  const [sintomas, setSintomas] = useState<SintomaElegido[]>([]);
  // Features 7 y 8: Información familiar opcional (O46). El Familiograma inicial se genera al guardar (P-20 a).
  const [familiares, setFamiliares] = useState<FamiliarEditable[]>([]);
  // Paciente existente: la Información familiar enviada se ignora (feature 1); se avisa solo si se había cargado.
  const [familiaDescartada, setFamiliaDescartada] = useState(false);
  // Alta de Estudio desde el resultado (decisión del usuario del 2026-12-14: un solo botón de alta). Un Paciente que
  // ya existía puede ser de otro Médico: Alta Estudio solo admite Pacientes propios (D-32; P-43 abierto), así que la
  // acción se ofrece si el padrón del Médico lo incluye (`GET /api/pacientes/{id}`). Solo el 404 significa ajeno;
  // cualquier otro error se muestra como «no se pudo verificar», con reintento.
  const [padron, setPadron] = useState<{ id: number; estado: PadronPaciente } | null>(null);
  const [intentoPadron, setIntentoPadron] = useState(0);
  useEffect(() => {
    if (!creado?.existente) return;
    let vigente = true;
    const id = creado.id_paciente;
    pacientesService.obtener(id)
      .then(() => { if (vigente) setPadron({ id, estado: 'propio' }); })
      .catch((e: unknown) => {
        if (vigente) setPadron({ id, estado: padronSegunError(e instanceof ApiError ? e.status : undefined) });
      });
    return () => { vigente = false; };
  }, [creado, intentoPadron]);
  const accesoEstudio = accesoAltaEstudio(creado, padron);
  const reintentarPadron = () => { setPadron(null); setIntentoPadron((n) => n + 1); };

  // D-31: el sistema intersecta V01 local con el CDSS y autoincluye todas las coincidencias de las cinco Patologías.
  // Sin coincidencias o «no compatible» no se puede dar el alta. El backend recalcula todo al guardar. La consulta
  // se dispara desde los handlers (no desde un efecto): `solicitud` descarta respuestas de consultas viejas.
  const [sugerencia, setSugerencia] = useState<PatologiasSugeridasResultado | null>(null);
  const [consultandoCdss, setConsultandoCdss] = useState(false);
  const [errorCdss, setErrorCdss] = useState<string | null>(null);
  const [patologiasElegidas, setPatologiasElegidas] = useState<number[]>([]);
  const [patologiasDisponibles, setPatologiasDisponibles] = useState<PatologiaOut[]>([]);
  const [patologiaManual, setPatologiaManual] = useState('');
  const [idsManuales, setIdsManuales] = useState<Set<number>>(new Set());
  const solicitud = useRef(0);
  const sugeridasAnteriores = useRef<number[]>([]);
  // Feature 6 (P-01 provisorio, ESC-37/ESC-38): la sospecha Clínica exige síntomas; la Familiar puede no tenerlos.
  const [errorSintomas, setErrorSintomas] = useState<string | null>(null);
  const seccionSintomas = useRef<HTMLDivElement>(null);
  const temporizador = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  useEffect(() => {
    let vigente = true;
    listarPatologias()
      .then((data) => { if (vigente && data) setPatologiasDisponibles(data); })
      .catch((e) => { if (vigente) setErrorCdss(e instanceof ApiError ? e.detail : 'No se pudo cargar el catálogo de patologías.'); });
    return () => { vigente = false; };
  }, []);

  const consultarPatologias = (elegidos: SintomaElegido[]) => {
    const numero = ++solicitud.current;
    clearTimeout(temporizador.current);
    setSugerencia(null);
    setErrorCdss(null);
    if (elegidos.length === 0) {
      setIdsManuales(new Set());
      setPatologiasElegidas([]);
      setPatologiaManual('');
      setConsultandoCdss(false);
      return;
    }
    setConsultandoCdss(true);
    temporizador.current = setTimeout(async () => {
      try {
        const resultado = await pacientesService.sugerirPatologias(
          elegidos.map((s) => ({ sctid: s.sctid, termino_preferido: s.termino_preferido })),
        );
        if (numero !== solicitud.current) return;
        setSugerencia(resultado);
        const nuevasSugeridas = resultado.patologias.map((p) => p.id_patologia);
        setPatologiasElegidas((actuales) =>
          fusionarPatologiasSeleccionadas(nuevasSugeridas, actuales, sugeridasAnteriores.current),
        );
        sugeridasAnteriores.current = resultado.patologias.map((p) => p.id_patologia);
      } catch (e) {
        if (numero !== solicitud.current) return;
        setErrorCdss(e instanceof ApiError ? e.detail : 'No se pudo consultar la patología sospechada.');
      } finally {
        if (numero === solicitud.current) setConsultandoCdss(false);
      }
    }, 400);
  };

  const agregarSintoma = (s: SintomaElegido) => {
    if (sintomas.some((x) => x.sctid === s.sctid)) return;
    const nuevos = [...sintomas, s];
    setErrorSintomas(null);
    setSintomas(nuevos);
    consultarPatologias(nuevos);
  };

  const quitarSintoma = (sctid: string) => {
    const nuevos = sintomas.filter((x) => x.sctid !== sctid);
    setSintomas(nuevos);
    consultarPatologias(nuevos);
  };

  const agregarPatologiaManual = (valor: string) => {
    if (!valor) return;
    setErrores((a) => ({ ...a, patologias: undefined }));
    const id = Number(valor);
    setPatologiasElegidas((actuales) => {
      const nuevos = [...new Set([...actuales, id])];
      setIdsManuales((prev) => new Set([...prev, id]));
      return nuevos;
    });
    setPatologiaManual('');
  };

  const quitarPatologiaManual = (id: number) => {
    setPatologiasElegidas((actuales) => {
      setIdsManuales((prev) => {
        const nueva = new Set(prev);
        nueva.delete(id);
        return nueva;
      });
      return actuales.filter((actual) => actual !== id);
    });
  };


  const cambiarTipoSospecha = (valor: string) => {
    setTipoSospecha(valor as TipoSospecha);
    setErrorSintomas(null);
    setErrores((a) => ({ ...a, tipoSospecha: undefined }));
    setCreado(null);
  };

  const cambiarValor = (campo: keyof typeof FORMULARIO_VACIO, valor: string) => {
    setForm((actual) => ({ ...actual, [campo]: valor }));
    // Cambiar la fecha puede ocultar el correo del Tutor: su error deja de aplicar.
    setErrores((actual) => ({
      ...actual, [campo]: undefined, ...(campo === 'fechaNacimiento' ? { correoTutor: undefined } : {}),
    }));

    setCreado(null);
  };
  const cambiar = (campo: keyof typeof FORMULARIO_VACIO, filtro: (v: string) => string = (v) => v) =>
    (e: React.ChangeEvent<HTMLInputElement>) => cambiarValor(campo, filtro(e.target.value));
  // Al salir de un campo se valida ese campo, vacío o no: si quedó vacío muestra su mensaje de obligatorio.
  const alSalir = (campo: keyof typeof FORMULARIO_VACIO) => () => {
    setErrores((actual) => ({ ...actual, [campo]: REGLAS[campo](form[campo]) ?? undefined }));
  };

  /** Devuelve el Paciente creado, o null si falló (el motivo queda en `error`). */
  const guardar = async (): Promise<AltaPacienteResultado | null> => {
    setError(null);
    setCreado(null);
    setReenvio(null);
    setErrorReenvio(null);
    const faltan = validar(form, resumen, correoTutor, esMenor);    // ESC-37: la sospecha Clínica sin síntomas no se puede registrar; la familiar asintomática sí (ESC-38, P-01
    // provisorio). El backend vuelve a validarlo.
    const faltaSintomas = tipoSospecha === 'Clínica' && sintomas.length === 0;
    setIntentoGuardar(true);
    setErrores(faltan);
    setErrorSintomas(faltaSintomas
      ? 'Elegí al menos un síntoma para evaluar la sospecha clínica. Si la persona no tiene síntomas, elegí «Sospecha familiar».'
      : null);
    if (Object.keys(faltan).length) {
      enfocarPrimerError();
      return null;
    }
    if (faltaSintomas) {
      window.setTimeout(() => {
        seccionSintomas.current?.scrollIntoView({ block: 'center', behavior: 'smooth' });
        seccionSintomas.current?.focus();
      }, 0);
      return null;
    }
    if (sintomas.length > 0) {
      // P-19 provisorio: sin una Patología sugerida no se puede dar el alta.
      if (consultandoCdss) {
        setError('Esperá a que el sistema termine de consultar la patología sospechada.');
        return null;
      }
      if (!sugerencia) {
        setError(errorCdss ?? 'No se pudo determinar la patología sospechada. Volvé a elegir los síntomas.');
        return null;
      }
      if (!sugerencia.puede_continuar) {
        setError(sugerencia.mensaje);
        return null;
      }
      if (patologiasElegidas.length === 0) {
        setError('Elegí al menos una patología sospechada.');
        return null;
      }
    }
    const payload: AltaPacientePayload = {
      dni: form.dni.trim(),
      nombre: form.nombre.trim(),
      apellido: form.apellido.trim(),
      fecha_nacimiento: form.fechaNacimiento,
      telefono: form.telefono.trim(),
      email: form.email.trim(),
      resumen_historia_clinica: resumen.trim(),
      tipo_sospecha: tipoSospecha,
      sintomas: sintomas.map((s) => ({ sctid: s.sctid, termino_preferido: s.termino_preferido })),
      familiares: familiares.map(familiarAPayload),
      patologias: sintomas.length > 0 ? patologiasElegidas : undefined,
      // Feature 10: solo para el menor; para el mayor el backend lo rechaza (422).
      correo_tutor: esMenor ? correoTutor.trim() : undefined,
    };
    setGuardando(true);
    try {
      const paciente = await pacientesService.alta(payload);
      setFamiliaDescartada(paciente.existente && familiares.length > 0);
      setCopiaTutor(!paciente.existente && esMenor);
      setCreado(paciente);
      return paciente;
    } catch (e) {
      // 422: los errores por campo (`errores` del backend, o el arreglo de Ninja) se muestran junto a cada input
      // en vez de un solo aviso general; lo que no tiene input propio queda en el aviso general. 409: el DNI,
      // correo o login chocan con otra persona o cuenta (mensaje único, sin revelar cuál; no es un error de campo).
      if (e instanceof ApiError && e.errores) {
        const mapeados = erroresDeApiAlta(e.errores);
        if (Object.keys(mapeados.campos).length || mapeados.sintomas) {
          setErrores((actual) => ({ ...actual, ...mapeados.campos }));
          if (mapeados.sintomas) setErrorSintomas(mapeados.sintomas);
          setIntentoGuardar(true);
          if (mapeados.sinMapear.length) setError(mapeados.sinMapear.join(' '));
          enfocarPrimerError();
          return null;
        }
      }
      setError(e instanceof ApiError ? e.detail : 'No se pudo dar de alta al paciente.');
      return null;
    } finally {
      setGuardando(false);
    }
  };

  const guardarPaciente = async (e?: FormEvent) => {
    e?.preventDefault();
    const paciente = await guardar();
    if (paciente) {
      avisarExito(paciente.existente ? 'Paciente ya registrado' : 'Paciente dado de alta',
        `${paciente.apellido}, ${paciente.nombre} · DNI ${paciente.dni}`);
      window.scrollTo({ top: 0, behavior: 'smooth' });
      setForm(FORMULARIO_VACIO);
      setCorreoTutor('');
      setResumen('');
      setTipoSospecha('Clínica');
      setSintomas([]);
      setFamiliares([]);
      consultarPatologias([]);
      setCreado(paciente);
    }
  };

  // Lleva a Alta Estudio con el Paciente elegido; ahí se precargan sus Patologías y Genes (D-30).
  const crearEstudio = () => {
    if (!creado) return;
    navigate('/medico/estudios/alta', {
      state: {
        idPaciente: creado.id_paciente,
        paciente: { id_paciente: creado.id_paciente, dni: creado.dni, nombre: creado.nombre, apellido: creado.apellido },
      },
    });
  };

  const reenviarCredenciales = async () => {
    if (!creado || creado.existente) return;
    setReenviando(true);
    setReenvio(null);
    setErrorReenvio(null);
    try {
      setReenvio(await pacientesService.reenviarCredenciales(creado.id_paciente));
    } catch (e) {
      // 409: el Paciente ya cambió su contraseña inicial; 404: no fue dado de alta por este médico.
      setErrorReenvio(e instanceof ApiError ? e.detail : 'No se pudieron reenviar las credenciales.');
    } finally {
      setReenviando(false);
    }
  };

  const familiograma = creado?.familiograma ?? null;
  
  return (
    <form onSubmit={guardarPaciente} className="flex flex-col gap-4" noValidate>
      <PageHeader
        title="Alta de paciente"
        description="Completá los datos del paciente. Los campos con * son obligatorios. Si el DNI ya está registrado, se usa ese paciente sin duplicarlo."
        breadcrumbs={[{ label: 'Estudios de mis pacientes', to: '/medico/estudios' }, { label: 'Alta de paciente' }]}
      />

      {intentoGuardar && Object.keys(errores).some((k) => errores[k as CampoValidado]) && (
        <Alert variant="danger">Revisá los campos marcados antes de guardar.</Alert>
      )}
      {error && <Alert variant="danger">{error}</Alert>}
      {creado && (
        <Alert variant="success">
          {creado.existente
            ? `El paciente ya estaba registrado: ${creado.nombre} ${creado.apellido} (DNI ${creado.dni}). Se lo seleccionó sin crear uno nuevo y no se modificaron sus datos${familiaDescartada ? ': la información familiar cargada no se guardó' : ''}.`
            : `Paciente dado de alta: ${creado.nombre} ${creado.apellido} (DNI ${creado.dni}). Su usuario es el DNI. El envío de las credenciales iniciales por correo${copiaTutor ? ', con copia al padre, madre o tutor,' : ''} quedó programado.`}
        </Alert>
      )}
      {(accesoEstudio === 'propio' || accesoEstudio === 'consultando') && (
        <div>
          <Button variant="primary" type="button" onClick={crearEstudio}
            isLoading={accesoEstudio === 'consultando'} disabled={accesoEstudio === 'consultando'}>
            Dar de alta estudio para este paciente
          </Button>
        </div>
      )}
      {accesoEstudio === 'ajeno' && (
        <Alert variant="info">
          Este paciente no está entre tus pacientes: no podés darle de alta un estudio desde acá.
        </Alert>
      )}
      {accesoEstudio === 'error' && (
        <Alert variant="warn">
          <div className="flex flex-wrap items-center gap-3">
            <span>No se pudo verificar si podés darle de alta un estudio a este paciente.</span>
            <Button size="sm" type="button" onClick={reintentarPadron}>Reintentar</Button>
          </div>
        </Alert>
      )}

      {creado && !creado.existente && (
        <div className="flex flex-col gap-3">
          <div>
            <Button size="sm" type="button" isLoading={reenviando} disabled={reenviando} onClick={reenviarCredenciales}>
              Reenviar credenciales
            </Button>
          </div>
          {reenvio && <Alert variant={reenvio.enviado ? 'success' : 'warn'}>{reenvio.mensaje}</Alert>}
          {errorReenvio && <Alert variant="danger">{errorReenvio}</Alert>}
        </div>
      )}

      <Card>
        <SectionHeader title="1. Datos personales" />
        <div className="grid gap-4 sm:grid-cols-2">
          <Input label="DNI" placeholder="Sin puntos" required inputMode="numeric" value={form.dni} maxLength={LARGO.dni}
            onChange={cambiar('dni', (v) => soloDigitos(v, LARGO.dni))} onBlur={alSalir('dni')} error={errores.dni} autoComplete="off" />
          <DatePicker label="Fecha de nacimiento" required seleccionAnio value={form.fechaNacimiento}
            max={aIsoDia(new Date())} onChange={(v) => cambiarValor('fechaNacimiento', v)} error={errores.fechaNacimiento} />
          <Input label="Nombre" required value={form.nombre} maxLength={LARGO.nombre} autoComplete="off"
            onChange={cambiar('nombre', soloNombre)} onBlur={alSalir('nombre')} error={errores.nombre} />
          <Input label="Apellido" required value={form.apellido} maxLength={LARGO.nombre} autoComplete="off"
            onChange={cambiar('apellido', soloNombre)} onBlur={alSalir('apellido')} error={errores.apellido} />
          <Input label="Teléfono" type="tel" required value={form.telefono} maxLength={LARGO.telefono} placeholder="221 456-7890"
            onChange={cambiar('telefono', soloTelefono)} onBlur={alSalir('telefono')} error={errores.telefono} />
          <Input label="Email" type="email" placeholder="nombre@ejemplo.com" required value={form.email} maxLength={LARGO.email}
            onChange={cambiar('email', (v) => sinEspacios(v, LARGO.email))} onBlur={alSalir('email')} error={errores.email}
            helperText="Ahí recibe sus credenciales y los avisos." />
        </div>
        {/* Feature 10 (S04, P-29 provisorio): aparece al elegir una fecha de nacimiento de un menor. */}
        <div aria-live="polite">
          {esMenor && (
            <div className="mt-4 border-t border-border pt-4">
              <p className="text-sm text-muted" style={{ marginTop: 0 }}>
                El paciente es menor de {EDAD_MAYORIA} años: su padre, madre o tutor recibe una copia de las
                credenciales iniciales para operar por él.
              </p>
              <div className="grid gap-4 sm:grid-cols-2">
                <Input label="Email del padre, madre o tutor" type="email" placeholder="nombre@ejemplo.com" required
                  value={correoTutor} maxLength={LARGO.email} error={errores.correoTutor} autoComplete="off"
                  onChange={(e) => {
                    setCorreoTutor(sinEspacios(e.target.value, LARGO.email));
                    setErrores((a) => ({ ...a, correoTutor: undefined }));
                    setCreado(null);
                  }}
                  onBlur={() => {
                    setErrores((a) => ({ ...a, correoTutor: validarCorreoTutor(correoTutor) ?? undefined }));
                  }} />
              </div>
            </div>
          )}
        </div>
      </Card>

      <Card>
        <SectionHeader title="2. Datos clínicos" />
        <div className="form-group">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
            <Label htmlFor="resumen-historia" style={{ margin: 0 }}>Resumen de historia clínica <span className="text-destructive" aria-hidden="true">*</span></Label>
            {dictado.soportado && (
              <Button size="sm" type="button" aria-pressed={dictado.dictando}
                onClick={dictado.dictando ? dictado.detener : dictado.iniciar}>
                {dictado.dictando ? <><MicOff aria-hidden="true" /> Detener dictado</> : <><Mic aria-hidden="true" /> Dictar</>}
              </Button>
            )}
          </div>
          <Textarea id="resumen-historia" rows={4} required maxLength={LARGO.textoLargo} placeholder="Antecedentes y motivo de la consulta"
            value={resumen} error={errores.resumen}
            onChange={(e) => { setResumen(e.target.value); setErrores((a) => ({ ...a, resumen: undefined })); }}
            onBlur={() => setErrores((a) => ({ ...a, resumen: validarTexto(resumen, 'el resumen de la historia clínica') ?? undefined }))} />
          {dictado.soportado && (
            <p style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginTop: '6px' }} aria-live="polite">
              {dictado.dictando ? 'Escuchando… ' : ''}El dictado usa el reconocimiento de voz del navegador: el audio
              lo procesa el proveedor del navegador. Revisá el texto antes de guardar.
            </p>
          )}
          {dictado.error && <Alert variant="warn">{dictado.error}</Alert>}
        </div>
        <div className="form-group" ref={seccionSintomas} tabIndex={-1}>
          <BuscadorSintomas
            seleccionados={sintomas}
            onAgregar={agregarSintoma}
            onQuitar={quitarSintoma}
            mostrarAyuda={false}
          />
          {errorSintomas && <Alert variant="danger">{errorSintomas}</Alert>}
        </div>
        <div className="form-group">
          <Combobox
            label="Agregar otra patología"
            options={filtrarPatologiasDisponibles(patologiasDisponibles, patologiasElegidas)
              .map((p) => ({ value: String(p.id_patologia), label: p.nombre }))}
            value={patologiaManual}
            onChange={agregarPatologiaManual}
            placeholder="Elegí una patología para agregarla"
          />
          {errores.patologias && <p className="text-sm text-destructive" role="alert">{errores.patologias}</p>}
          {patologiasElegidas.filter((id) => idsManuales.has(id)).length > 0 && (
            <div className="flex flex-wrap items-center gap-2" aria-label="Patologías adicionales elegidas manualmente">
              <span className="text-sm text-muted-foreground">Adicionales:</span>
              {patologiasElegidas
                .filter((id) => idsManuales.has(id))
                .map((id) => {
                  const patologia = patologiasDisponibles.find((p) => p.id_patologia === id);
                  return patologia ? (
                    <Chip key={id} removable onRemove={() => quitarPatologiaManual(id)}>{patologia.nombre}</Chip>
                  ) : null;
                })}
            </div>
          )}
        </div>
        <div aria-live="polite" aria-busy={consultandoCdss}>
          {sintomas.length === 0 ? (
            // ESC-38 (P-01 provisorio): sin síntomas no se consulta al CDSS ni se asigna una patología sospechada.
            tipoSospecha === 'Familiar' && (
              <p className="text-sm text-muted">
                Sin síntomas, el paciente se registra con su sospecha familiar y la información familiar, sin
                patología sospechada. Las patologías se podrán elegir al crear el estudio.
              </p>
            )
          ) : consultandoCdss ? (
            <p className="text-sm text-muted">Buscando la patología sospechada según los síntomas…</p>
          ) : errorCdss ? (
            <Alert variant="warn">{errorCdss}</Alert>
          ) : sugerencia && !sugerencia.puede_continuar ? (
            <Alert variant="warn">{sugerencia.mensaje}</Alert>
          ) : sugerencia?.puede_continuar ? (

            <div role="group" aria-label="Patologías incluidas automáticamente" className="flex flex-col gap-2 rounded-lg border border-border p-3">
              <div className="flex flex-wrap items-center gap-2 text-sm font-medium">
                Patologías sospechadas
                {sugerencia.simulado && <Tag variant="pend">Simulado</Tag>}
              </div>
              <p className="m-0 text-xs text-muted-foreground">
                El sistema incluye automáticamente todas las coincidencias del catálogo clínico y el CDSS.
                No es un diagnóstico definitivo.
              </p>
              {sugerencia.patologias.map((p) => (
                <div key={p.id_patologia}>
                  <Checkbox checked disabled onChange={() => undefined} label={p.nombre} />
                </div>
              ))}
            </div>
          ) : null}
        </div>
        <div style={{ marginTop: '12px' }}>
          <Label>Tipo de sospecha</Label>
          <SegmentedControl ariaLabel="Tipo de sospecha" value={tipoSospecha} options={OPCIONES_SOSPECHA}
            onChange={cambiarTipoSospecha} />
          {errores.tipoSospecha && <p className="text-sm text-destructive" role="alert">{errores.tipoSospecha}</p>}
          <p className="text-sm text-muted" style={{ marginTop: '6px' }}>
            {tipoSospecha === 'Clínica'
              ? 'La sospecha clínica requiere al menos un síntoma.'
              : 'La sospecha familiar admite registrar al paciente sin síntomas. Cargá la información familiar en la sección 3.'}
          </p>
        </div>
      </Card>

      <Card>
        <SectionHeader title="3. Información familiar (opcional)" />
        <EditorInformacionFamiliar familiares={familiares} disabled={guardando}
          onChange={(lista) => { setFamiliares(lista); setErrores((a) => ({ ...a, familiares: undefined })); setCreado(null); }} />
        {errores.familiares && <p className="mt-2 text-sm text-destructive" role="alert">{errores.familiares}</p>}
      </Card>

      {creado && familiograma && (
      <Card>
        <SectionHeader title="Familiograma" />
        {/* ESC-04: el Familiograma inicial llega en la respuesta del alta. Si el módulo falla, el alta no falla (ESC-36). */}
        <VistaFamiliograma
          src={familiograma?.imagen_base64 ? `data:image/svg+xml;base64,${familiograma.imagen_base64}` : null}
          actual={familiograma?.estado === 'generado'}
          advertencias={familiograma?.advertencias ?? []}
          simulado={familiograma?.simulado}
          mensaje={familiograma && familiograma.estado !== 'generado'
            ? `${familiograma.mensaje ?? 'No se pudo generar el familiograma.'} La información familiar quedó guardada: `
              + 'podés volver a generarlo desde la Información familiar del paciente.'
            : null}
        />
      </Card>
      )}

      <div className="flex flex-wrap items-center justify-end gap-3">
        <Button variant="ghost" type="button" disabled={guardando} onClick={() => navigate('/medico/estudios')}>
          Cancelar
        </Button>
        <Button variant="primary" size="lg" type="submit" isLoading={guardando}>
          Dar de alta paciente
        </Button>
      </div>
    </form>
  );
}