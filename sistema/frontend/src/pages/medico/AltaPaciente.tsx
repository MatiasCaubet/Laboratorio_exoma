import { useCallback, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Button, Card, Input, Label, SectionHeader, SegmentedControl, Textarea } from '@/components/ui';
import { useDictado } from '@/hooks/useDictado';
import { BuscadorSintomas, type SintomaElegido } from '@/components/sintomas/BuscadorSintomas';
import { EditorInformacionFamiliar } from '@/components/familia/EditorInformacionFamiliar';
import { familiarAPayload, type FamiliarEditable } from '@/components/familia/familiares';
import { VistaFamiliograma } from '@/components/familia/VistaFamiliograma';
import { ApiError } from '@/services/api';
import { pacientesService } from '@/services/pacientes';
import type {
  AltaPacientePayload,
  AltaPacienteResultado,
  PatologiasSugeridasResultado,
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

/** Prevalidación del cliente (ESC-36). El backend es la fuente de verdad y repite todas las reglas. */
function validar(f: typeof FORMULARIO_VACIO, resumen: string): string | null {
  if (!f.dni.trim()) return 'El DNI es obligatorio.';
  if (!/^\d+$/.test(f.dni.trim())) return 'El DNI debe contener solo números, sin puntos.';
  if (!f.nombre.trim()) return 'El nombre es obligatorio.';
  if (!f.apellido.trim()) return 'El apellido es obligatorio.';
  if (!f.fechaNacimiento) return 'La fecha de nacimiento es obligatoria.';
  if (!f.telefono.trim()) return 'El teléfono es obligatorio.';
  if (!f.email.trim()) return 'El email es obligatorio.';
  if (!resumen.trim()) return 'El resumen de historia clínica es obligatorio.';
  return null;
}

export function AltaPaciente() {
  const navigate = useNavigate();
  const [form, setForm] = useState(FORMULARIO_VACIO);
  const [tipoSospecha, setTipoSospecha] = useState<TipoSospecha>('Clínica');
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [creado, setCreado] = useState<AltaPacienteResultado | null>(null);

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

  // Feature 3 (D-10, P-19 provisorio): el sistema consulta al CDSS al cambiar los síntomas y autocompleta la
  // Patología sospechada. Con varias sugeridas el médico elige una o más; sin coincidencias o «no compatible» no se
  // puede dar el alta. El backend vuelve a consultar al CDSS al guardar. La consulta se dispara desde los handlers
  // (no desde un efecto): `solicitud` descarta respuestas de consultas viejas.
  const [sugerencia, setSugerencia] = useState<PatologiasSugeridasResultado | null>(null);
  const [consultandoCdss, setConsultandoCdss] = useState(false);
  const [errorCdss, setErrorCdss] = useState<string | null>(null);
  const [patologiasElegidas, setPatologiasElegidas] = useState<number[]>([]);
  const solicitud = useRef(0);
  const temporizador = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  const consultarPatologias = (elegidos: SintomaElegido[]) => {
    const numero = ++solicitud.current;
    clearTimeout(temporizador.current);
    setSugerencia(null);
    setErrorCdss(null);
    setPatologiasElegidas([]);
    if (elegidos.length === 0) {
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
        setPatologiasElegidas(resultado.patologias.map((p) => p.id_patologia));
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
    setSintomas(nuevos);
    consultarPatologias(nuevos);
  };

  const quitarSintoma = (sctid: string) => {
    const nuevos = sintomas.filter((x) => x.sctid !== sctid);
    setSintomas(nuevos);
    consultarPatologias(nuevos);
  };

  const alternarPatologia = (id: number) =>
    setPatologiasElegidas((actual) => (actual.includes(id) ? actual.filter((x) => x !== id) : [...actual, id]));

  const cambiar = (campo: keyof typeof FORMULARIO_VACIO) => (e: React.ChangeEvent<HTMLInputElement>) => {
    setForm((actual) => ({ ...actual, [campo]: e.target.value }));
    setCreado(null);
  };

  /** Devuelve el Paciente creado, o null si falló (el motivo queda en `error`). */
  const guardar = async (): Promise<AltaPacienteResultado | null> => {
    setError(null);
    setCreado(null);
    const falta = validar(form, resumen);
    if (falta) {
      setError(falta);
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
    };
    setGuardando(true);
    try {
      const paciente = await pacientesService.alta(payload);
      setFamiliaDescartada(paciente.existente && familiares.length > 0);
      setCreado(paciente);
      return paciente;
    } catch (e) {
      // 409: el DNI, correo o login chocan con otra persona o cuenta; 422: dato faltante o inválido (el `detail`
      // ya lo nombra).
      setError(e instanceof ApiError ? e.detail : 'No se pudo dar de alta al paciente.');
      return null;
    } finally {
      setGuardando(false);
    }
  };

  const guardarPaciente = async () => {
    const paciente = await guardar();
    if (paciente) {
      setForm(FORMULARIO_VACIO);
      setResumen('');
      setTipoSospecha('Clínica');
      setSintomas([]);
      setFamiliares([]);
      consultarPatologias([]);
      setCreado(paciente);
    }
  };

  const guardarYCrearEstudio = async () => {
    const paciente = await guardar();
    // La pantalla de Alta de estudio (fase 07) todavía no lee `state.idPaciente`: queda pendiente de conectar.
    if (paciente) navigate('/medico/estudios/alta', { state: { idPaciente: paciente.id_paciente } });
  };

  const familiograma = creado?.familiograma ?? null;

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Alta de paciente</h1>
        <p className="page-subtitle">Solo el médico tratante puede dar de alta pacientes y estudios.</p>
      </div>

      {error && <Alert variant="danger">{error}</Alert>}
      {creado && (
        <Alert variant="success">
          {creado.existente
            ? `El paciente ya estaba registrado: ${creado.nombre} ${creado.apellido} (DNI ${creado.dni}). Se lo seleccionó sin crear uno nuevo y no se modificaron sus datos${familiaDescartada ? ': la información familiar cargada no se guardó' : ''}.`
            : `Paciente dado de alta: ${creado.nombre} ${creado.apellido} (DNI ${creado.dni}). Su usuario es el DNI. El envío de las credenciales por correo todavía no está disponible.`}
        </Alert>
      )}

      <Card>
        <SectionHeader title="Datos personales" />
        <div className="grid-2">
          <Input label="DNI" placeholder="Sin puntos" required inputMode="numeric" value={form.dni}
            onChange={cambiar('dni')} />
          <Input label="Nombre" required value={form.nombre} onChange={cambiar('nombre')} />
          <Input label="Apellido" required value={form.apellido} onChange={cambiar('apellido')} />
          <Input label="Fecha de nacimiento" type="date" required value={form.fechaNacimiento}
            max={new Date().toISOString().slice(0, 10)} onChange={cambiar('fechaNacimiento')} />
          <Input label="Teléfono" type="tel" required value={form.telefono} onChange={cambiar('telefono')} />
          <Input label="Email" type="email" placeholder="nombre@ejemplo.com" required value={form.email}
            onChange={cambiar('email')} />
        </div>
        <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
          Si el DNI ya corresponde a un paciente, se lo selecciona sin duplicarlo y no se modifican sus datos.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Datos clínicos" />
        <div className="form-group">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
            <Label htmlFor="resumen-historia" style={{ margin: 0 }}>Resumen de historia clínica</Label>
            {dictado.soportado && (
              <Button size="sm" type="button" aria-pressed={dictado.dictando}
                onClick={dictado.dictando ? dictado.detener : dictado.iniciar}>
                {dictado.dictando ? 'Detener dictado' : 'Dictar'}
              </Button>
            )}
          </div>
          <Textarea id="resumen-historia" rows={3} required placeholder="Antecedentes y motivo de la consulta"
            value={resumen} onChange={(e) => setResumen(e.target.value)} />
          {dictado.soportado && (
            <p style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginTop: '6px' }} aria-live="polite">
              {dictado.dictando ? 'Escuchando… ' : ''}El dictado usa el reconocimiento de voz del navegador: el audio
              lo procesa el proveedor del navegador. Revisá el texto antes de guardar.
            </p>
          )}
          {dictado.error && <Alert variant="warn">{dictado.error}</Alert>}
        </div>
        <div className="form-group">
          <BuscadorSintomas
            seleccionados={sintomas}
            onAgregar={agregarSintoma}
            onQuitar={quitarSintoma}
          />
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
            Ingresá un síntoma cardinal o al menos dos síntomas secundarios.
          </p>
        </div>
        <div style={{ background: 'var(--color-info-bg)', border: '1px solid var(--color-info-border)', borderRadius: '6px', padding: '14px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <Label style={{ margin: 0 }}>Diagnóstico presuntivo · Patología sospechada</Label>
          </div>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginBottom: '8px' }}>
            El sistema completa la patología sospechada a partir de los síntomas ingresados; no se escribe a mano. Es presuntiva: no es un diagnóstico definitivo.
          </p>
          {sintomas.length === 0 && (
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
              Ingresá síntomas para que el sistema sugiera la patología.
            </p>
          )}
          {consultandoCdss && (
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }} aria-live="polite">
              Consultando patologías sugeridas…
            </p>
          )}
          {errorCdss && <Alert variant="warn">{errorCdss}</Alert>}
          {sugerencia && !sugerencia.puede_continuar && <Alert variant="warn">{sugerencia.mensaje}</Alert>}
          {sugerencia?.puede_continuar && (
            <div role="group" aria-label="Patologías sospechadas" style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {sugerencia.patologias.map((p) => (
                <label key={p.id_patologia} style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-sm)' }}>
                  <input type="checkbox" checked={patologiasElegidas.includes(p.id_patologia)}
                    disabled={sugerencia.patologias.length === 1} onChange={() => alternarPatologia(p.id_patologia)} />
                  {p.nombre}
                </label>
              ))}
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', margin: 0 }}>
                {sugerencia.mensaje}{sugerencia.simulado ? ' (respuesta simulada)' : ''}
              </p>
            </div>
          )}
        </div>
        <div style={{ marginTop: '12px' }}>
          <Label>Tipo de sospecha</Label>
          <SegmentedControl ariaLabel="Tipo de sospecha" value={tipoSospecha} options={OPCIONES_SOSPECHA}
            onChange={(valor) => setTipoSospecha(valor as TipoSospecha)} />
        </div>
      </Card>

      <Card>
        <SectionHeader title="Información familiar (opcional)" />
        <EditorInformacionFamiliar familiares={familiares} disabled={guardando}
          onChange={(lista) => { setFamiliares(lista); setCreado(null); }} />
      </Card>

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
              + 'podés volver a generarlo desde la Información familiar del paciente, una vez creado su estudio.'
            : null}
        />
      </Card>

      <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
        <Button variant="primary" type="button" isLoading={guardando} onClick={guardarPaciente}>
          Guardar paciente
        </Button>
        <Button type="button" disabled={guardando} onClick={guardarYCrearEstudio}>
          Guardar y crear estudio
        </Button>
      </div>
    </div>
  );
}