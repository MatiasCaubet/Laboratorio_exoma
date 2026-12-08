// Ministerio, FedEx y Facility (Administrativo): sellado confirmado (no se puede reabrir), retiro de FedEx en un
// diálogo con calendario y horarios de 9 a 18, y avisos de resultado (Nielsen N1, N5, N10). La Facility no usa el
// sistema: el Administrativo registra cada etapa con los mismos nombres que ve el Paciente («Muestra en viaje»,
// «Secuenciación», «Datos recibidos»), siempre con confirmación (Mandel 1, Nielsen N2/N5).
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Download, FlaskConical, Plane, Truck } from 'lucide-react';
import {
  Alert, Button, Card, DatePicker, Input, Modal, PageHeader, Paginador, SectionHeader, StatePill, Table, Tag,
  Skeleton, useConfirmar,
} from '@/components/ui';
import { avisarExito } from '@/lib/toast';
import { aIsoDia, fechaLarga } from '@/lib/formato';
import { validarTexto } from '@/lib/validaciones';
import { codigoLote, esUrlSegura, formatearFechaHora, logisticaService } from '@/services/logistica';
import { listarEstudiosAdministrativo } from '@/services/estudios';
import { TAMANIO_PAGINA } from '@/services/resultados';
import type { EstudioDeLote, EtapaLote, ResumenSampleSets, SampleSetLote } from '@/types';

const EN_VIAJE = 'En viaje a la Facility de secuenciación';
const EN_SECUENCIACION = 'Siendo procesado en la Facility de secuenciación';
const DATOS_RECIBIDOS = 'Datos crudos recibidos desde la Facility de secuenciación';
const SITUACIONES_FACILITY = [
  { estado: EN_VIAJE, detalle: 'Al registrar «Muestra en viaje» o cuando FedEx informa el retiro', variante: 'bd' },
  { estado: EN_SECUENCIACION, detalle: 'Al registrar «Secuenciación» en el lote', variante: 'bd' },
  { estado: DATOS_RECIBIDOS, detalle: 'Al registrar «Datos recibidos» en cada estudio', variante: 'src' },
  { estado: 'En análisis de un bioinformático', detalle: 'Al tomarlo un bioinformático', variante: 'bd' },
] as const;

// Mismos nombres que la línea de tiempo del Paciente (components/estudios/LineaDeTiempoEstudio.tsx).
const ETIQUETA_ESTADO: Record<string, string> = {
  [EN_VIAJE]: 'Muestra en viaje',
  [EN_SECUENCIACION]: 'Secuenciación',
  [DATOS_RECIBIDOS]: 'Datos recibidos',
};

type SituacionFacility = typeof SITUACIONES_FACILITY[number]['estado'];
type ConteosFacility = Record<SituacionFacility, number>;

async function contarEstudiosFacility(): Promise<ConteosFacility> {
  const conteos = await Promise.all(SITUACIONES_FACILITY.map(async ({ estado }) => {
    const pagina = await listarEstudiosAdministrativo({ estado, pagina: 1, por_pagina: 1 });
    return [estado, pagina.count] as const;
  }));
  return Object.fromEntries(conteos) as ConteosFacility;
}

function etapa(l: SampleSetLote) {
  if (l.localizacion === EN_SECUENCIACION) return EN_SECUENCIACION;
  if (l.localizacion === EN_VIAJE) return EN_VIAJE;
  if (l.url_retiro_fedex) return 'Retiro programado';
  if (l.sellado) return 'Sample set sellado';
  if (l.fecha_autorizacion_ministerio) return 'Autorizado por el Ministerio';
  return 'Pendiente de autorización';
}

interface Formulario {
  fecha: string;
  hora: string;
  lugar: string;
}

// Retiro de FedEx (V14, ESC-21, D-24): cualquier momento futuro entre las 9 y las 18; el backend repite la validación.
const hoy = () => aIsoDia(new Date());

function errorHora(fecha: string, hora: string): string | null {
  const m = /^(\d{1,2}):(\d{2})$/.exec(hora.trim());
  if (!m) return 'Escribí la hora como HH:MM, por ejemplo 10:15.';
  const minutos = Number(m[1]) * 60 + Number(m[2]);
  if (Number(m[2]) > 59 || minutos < 9 * 60 || minutos > 18 * 60) return 'El retiro tiene que ser entre las 9:00 y las 18:00.';
  if (fecha === hoy()) {
    const ahora = new Date();
    if (minutos <= ahora.getHours() * 60 + ahora.getMinutes()) return 'Esa hora ya pasó: elegí una más tarde.';
  }
  return null;
}

const normalizarHora = (hora: string) => {
  const [h, mm] = hora.trim().split(':');
  return `${h.padStart(2, '0')}:${mm}`;
};

export function Envios() {
  const [lotes, setLotes] = useState<SampleSetLote[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [resumen, setResumen] = useState<ResumenSampleSets | null>(null);
  const [conteosFacility, setConteosFacility] = useState<ConteosFacility | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState<number | null>(null);
  const [retiro, setRetiro] = useState<{ id: number; form: Formulario } | null>(null);
  const [panel, setPanel] = useState<{ id: number; estudios: EstudioDeLote[] | null; error: string | null } | null>(null);
  const [estudioOcupado, setEstudioOcupado] = useState<number | null>(null);
  const confirmar = useConfirmar();

  // El filtro por etapa y los contadores los resuelve el servidor: no dependen de la página cargada.
  const cargar = useCallback((numero: number) =>
    Promise.all([
      logisticaService.sampleSets(numero, 'autorizados'),
      logisticaService.resumenSampleSets(),
      contarEstudiosFacility(),
    ])
      .then(([p, r, conteos]) => {
        setLotes(p.items);
        setTotal(p.count);
        setPagina(numero);
        setResumen(r);
        setConteosFacility(conteos);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar los envíos.'))
      .finally(() => setCargando(false)), []);

  useEffect(() => {
    void cargar(1);
  }, [cargar]);

  const accion = async (id: number, operacion: () => Promise<unknown>, exito: string, recargarTrasError = false) => {
    setOcupado(id);
    setError(null);
    try {
      await operacion();
      avisarExito(exito);
      await cargar(pagina);
    } catch (e) {
      const mensaje = e instanceof Error ? e.message : 'No se pudo completar la operación.';
      if (recargarTrasError) await cargar(pagina);
      // Conserva el error de la operación aunque también falle la recarga posterior.
      setError(mensaje);
    } finally {
      setOcupado(null);
    }
  };

  const abrirRetiro = (id: number) =>
    setRetiro({ id, form: { fecha: hoy(), hora: '', lugar: 'Laboratorio central, La Plata' } });
  const editar = (campo: keyof Formulario, valor: string) =>
    setRetiro((r) => (r ? { ...r, form: { ...r.form, [campo]: valor } } : r));

  const programar = async (e: FormEvent) => {
    e.preventDefault();
    if (!retiro) return;
    const { id } = retiro;
    if (errorHora(retiro.form.fecha, retiro.form.hora)) return;
    const form = { ...retiro.form, hora: normalizarHora(retiro.form.hora) };
    const ok = await confirmar({
      titulo: `¿Programar el retiro de ${codigoLote(id)}?`,
      descripcion: `${fechaLarga(form.fecha)} a las ${form.hora} en ${form.lugar}. FedEx recibe el pedido y no se vuelve a emitir.`,
      confirmar: 'Programar retiro',
    });
    if (!ok) return;
    setRetiro(null);
    // Hora argentina explícita (UTC−3); el backend valida la franja de 9 a 18 (V14).
    const fechaHora = `${form.fecha}T${form.hora}:00-03:00`;
    void accion(id, () => logisticaService.programarRetiro(id, fechaHora, form.lugar), `Retiro de ${codigoLote(id)} programado.`, true);
  };

  const sellar = async (l: SampleSetLote) => {
    const ok = await confirmar({
      titulo: `¿Sellar ${codigoLote(l.id_sample_set)}?`,
      descripcion: `${l.cantidad} muestras. Un lote sellado ya no se puede reabrir ni sumar muestras.`,
      confirmar: 'Sellar lote',
      peligro: true,
    });
    if (ok) void accion(l.id_sample_set, () => logisticaService.registrarSellado(l.id_sample_set), `${codigoLote(l.id_sample_set)} sellado.`);
  };

  const enViaje = async (l: SampleSetLote) => {
    const ok = await confirmar({
      titulo: `¿Registrar «Muestra en viaje» para ${codigoLote(l.id_sample_set)}?`,
      descripcion: `FedEx retiró el lote. Sus ${l.cantidad} estudios pasan a «Muestra en viaje» y el lote ya no vuelve al laboratorio.`,
      confirmar: 'Registrar en viaje',
    });
    if (ok) void accion(l.id_sample_set, () => logisticaService.marcarEnViaje(l.id_sample_set), `${codigoLote(l.id_sample_set)} en viaje a la Facility.`, true);
  };

  const enSecuenciacion = async (l: SampleSetLote) => {
    const ok = await confirmar({
      titulo: `¿Registrar «Secuenciación» para ${codigoLote(l.id_sample_set)}?`,
      descripcion: 'La Facility recibió el lote y empezó a procesarlo. Los estudios del lote pasan a «Secuenciación».',
      confirmar: 'Registrar secuenciación',
    });
    if (ok) void accion(l.id_sample_set, () => logisticaService.marcarEnSecuenciacion(l.id_sample_set), `${codigoLote(l.id_sample_set)} en secuenciación.`, true);
  };

  const abrirPanel = (id: number) => {
    setPanel({ id, estudios: null, error: null });
    logisticaService.estudiosDeLote(id)
      .then((estudios) => setPanel((p) => (p && p.id === id ? { ...p, estudios } : p)))
      .catch((e) => setPanel((p) => (p && p.id === id ? { ...p, error: e instanceof Error ? e.message : 'No se pudieron cargar los estudios.' } : p)));
  };

  const accionEstudio = async (e: EstudioDeLote, tipo: 'datos' | 'inutilizable') => {
    const datos = tipo === 'datos';
    const ok = await confirmar(datos ? {
      titulo: `¿Registrar «Datos recibidos» para ${e.estudio}?`,
      descripcion: 'Llegaron los datos crudos de la Facility. Se avisa a los bioinformáticos para que lo tomen.',
      confirmar: 'Registrar datos recibidos',
    } : {
      titulo: `¿Informar la muestra de ${e.estudio} como inutilizable?`,
      descripcion: 'La Facility informó que la muestra no sirve para el análisis. Se avisa al paciente y a su médico, y el paciente saca un turno nuevo sin pagar otra vez. No se puede deshacer.',
      confirmar: 'Informar inutilizable',
      peligro: true,
    });
    if (!ok || !panel) return;
    setEstudioOcupado(e.id_estudio);
    try {
      const actualizado = datos
        ? await logisticaService.registrarDatosRecibidos(e.id_estudio)
        : await logisticaService.registrarMuestraInutilizable(e.id_estudio);
      setPanel((p) => (p ? { ...p, error: null, estudios: (p.estudios ?? []).map((x) => (x.id_estudio === e.id_estudio ? actualizado : x)) } : p));
      avisarExito(datos ? `Datos recibidos de ${e.estudio}.` : `Muestra de ${e.estudio} informada como inutilizable.`);
      await cargar(pagina);
    } catch (err) {
      setPanel((p) => (p ? { ...p, error: err instanceof Error ? err.message : 'No se pudo completar la operación.' } : p));
    } finally {
      setEstudioOcupado(null);
    }
  };

  const CONTADORES: { nombre: string; clave: EtapaLote }[] = [
    { nombre: 'Autorizado por el Ministerio', clave: 'autorizado' },
    { nombre: 'Sample set sellado', clave: 'sellado' },
    { nombre: 'Retiro programado', clave: 'retiro_programado' },
    { nombre: EN_VIAJE, clave: 'en_viaje' },
    { nombre: EN_SECUENCIACION, clave: 'en_secuenciacion' },
  ];

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Ministerio, FedEx y Facility de secuenciación"
        description="Sample sets autorizados por el Ministerio: sellado, programación del retiro de FedEx y seguimiento del envío." />

      <dl className="m-0 grid grid-cols-2 gap-3 lg:grid-cols-5">
        {CONTADORES.map(({ nombre, clave }) => (
          <Card key={nombre} className="flex flex-col gap-1">
            <dt className="text-sm text-muted-foreground">{nombre}</dt>
            <dd className="m-0 text-2xl font-semibold tabular-nums">{resumen ? resumen[clave] : '—'}</dd>
          </Card>
        ))}
      </dl>

      {error && <Alert variant="danger">{error}</Alert>}

      <Card className="p-0">
        <div className="px-4 pt-4">
          <SectionHeader
            title="Sample sets para envío"
            subtitle="La autorización del Ministerio se gestiona automáticamente; esta pantalla no tiene acciones sobre ella."
          />
        </div>
        {cargando ? <div className="p-4"><Skeleton etiqueta="Cargando sample sets" /></div> : (
          <Table<SampleSetLote>
            columns={[
              { key: 'lote', header: 'Sample set', render: (l) => `${codigoLote(l.id_sample_set)} · ${l.cantidad} muestras` },
              {
                key: 'ministerio', header: 'Ministerio', render: (l) => (
                  <div className="flex flex-wrap gap-1.5">
                    <Button size="sm" disabled={!l.tiene_csv}
                      onClick={() => void logisticaService.descargarCsv(l.id_sample_set).catch((e) => setError(e.message))}>
                      <Download aria-hidden="true" /> CSV
                    </Button>
                    <Button size="sm"
                      onClick={() => void logisticaService.descargarAutorizacion(l.id_sample_set).catch((e) => setError(e.message))}>
                      <Download aria-hidden="true" /> Autorización
                    </Button>
                  </div>
                ),
              },
              { key: 'etapa', header: 'Estado', render: (l) => <StatePill>{etapa(l)}</StatePill> },
              {
                key: 'accion', header: 'Acción', render: (l) => {
                  if (!l.sellado) {
                    return (
                      <Button size="sm" variant="primary" isLoading={ocupado === l.id_sample_set} onClick={() => void sellar(l)}>
                        Registrar sellado
                      </Button>
                    );
                  }
                  if (!l.fecha_hora_retiro_fedex) {
                    return (
                      <Button size="sm" variant="primary" isLoading={ocupado === l.id_sample_set} onClick={() => abrirRetiro(l.id_sample_set)}>
                        <Truck aria-hidden="true" /> Programar retiro
                      </Button>
                    );
                  }
                  if (l.localizacion === EN_SECUENCIACION) {
                    return (
                      <Button size="sm" variant="primary" onClick={() => abrirPanel(l.id_sample_set)}>
                        <FlaskConical aria-hidden="true" /> Ver estudios
                      </Button>
                    );
                  }
                  if (l.localizacion === EN_VIAJE) {
                    return (
                      <Button size="sm" variant="primary" isLoading={ocupado === l.id_sample_set} onClick={() => void enSecuenciacion(l)}>
                        <FlaskConical aria-hidden="true" /> Secuenciación
                      </Button>
                    );
                  }
                  return (
                    <span className="flex flex-col items-start gap-1.5 text-sm">
                      {l.url_retiro_fedex ? (
                        <>
                          Retiro {formatearFechaHora(l.fecha_hora_retiro_fedex)} ·{' '}
                          {esUrlSegura(l.url_retiro_fedex)
                            ? <a href={l.url_retiro_fedex} target="_blank" rel="noreferrer">URL de estado (FedEx)</a>
                            : 'URL de estado no disponible'}
                          {l.retiro_fedex_simulado && <> <Tag variant="api">Simulado</Tag></>}
                        </>
                      ) : 'Solicitud de retiro pendiente de conciliación.'}
                      {l.url_retiro_fedex && (
                        <Button size="sm" variant="primary" isLoading={ocupado === l.id_sample_set} onClick={() => void enViaje(l)}>
                          <Plane aria-hidden="true" /> Muestra en viaje
                        </Button>
                      )}
                    </span>
                  );
                },
              },
            ]}
            data={lotes}
            keyExtractor={(l) => String(l.id_sample_set)}
            emptyMessage="No hay Sample sets autorizados para envío."
          />
        )}
        <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando}
          unidad="sample sets" onCambiar={(n) => { setCargando(true); void cargar(n); }} />
      </Card>

      <SectionHeader title="Seguimiento de estudios en la Facility de secuenciación" />
      <dl className="m-0 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {SITUACIONES_FACILITY.map(({ estado, detalle, variante }) => (
          <Card key={estado} className="flex flex-col gap-2">
            <dt className="text-sm text-muted-foreground">{estado}</dt>
            <dd className="m-0 text-2xl font-semibold tabular-nums">{conteosFacility ? conteosFacility[estado] : '—'}</dd>
            <Tag variant={variante}>{detalle}</Tag>
          </Card>
        ))}
      </dl>

      <Modal isOpen={panel !== null} onClose={() => setPanel(null)} size="lg" title={`Estudios de ${panel ? codigoLote(panel.id) : ''}`}
        description="Registrá lo que informa la Facility para cada estudio del lote.">
        {panel && (
          <div className="flex flex-col gap-3">
            {panel.error && <Alert variant="danger" role="alert">{panel.error}</Alert>}
            {panel.estudios === null ? <Skeleton etiqueta="Cargando estudios" /> : (
              <Table<EstudioDeLote>
                columns={[
                  { key: 'estudio', header: 'Estudio', render: (e) => e.estudio },
                  { key: 'patologias', header: 'Patologías', render: (e) => e.patologias.join(', ') || '—' },
                  {
                    key: 'estado', header: 'Etapa', render: (e) => (e.muestra_inutilizable
                      ? <StatePill variant="urgent">Muestra inutilizable</StatePill>
                      : <StatePill>{ETIQUETA_ESTADO[e.estado] ?? e.estado}</StatePill>),
                  },
                  {
                    key: 'accion', header: 'Acción', render: (e) => (e.estado === EN_SECUENCIACION && !e.muestra_inutilizable ? (
                      <div className="flex flex-wrap gap-1.5">
                        <Button size="sm" variant="primary" isLoading={estudioOcupado === e.id_estudio}
                          disabled={estudioOcupado !== null} onClick={() => void accionEstudio(e, 'datos')}>
                          Datos recibidos
                        </Button>
                        <Button size="sm" variant="ghost" disabled={estudioOcupado !== null}
                          onClick={() => void accionEstudio(e, 'inutilizable')}>
                          Muestra inutilizable
                        </Button>
                      </div>
                    ) : '—'),
                  },
                ]}
                data={panel.estudios}
                keyExtractor={(e) => String(e.id_estudio)}
                emptyMessage="El lote no tiene estudios."
              />
            )}
          </div>
        )}
      </Modal>

      <Modal isOpen={retiro !== null} onClose={() => setRetiro(null)} title={`Programar el retiro de ${retiro ? codigoLote(retiro.id) : ''}`}
        description="FedEx retira el lote el día y la hora indicados, entre las 9 y las 18.">
        {retiro && (
          <form onSubmit={programar} className="flex flex-col gap-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <DatePicker label="Día" required value={retiro.form.fecha} min={hoy()}
                onChange={(v) => editar('fecha', v)} />
              <Input label="Hora" required inputMode="numeric" placeholder="10:15" maxLength={5} value={retiro.form.hora}
                onChange={(e) => editar('hora', e.target.value.replace(/[^\d:]/g, ''))} helperText="Entre las 9:00 y las 18:00."
                error={retiro.form.hora.trim() && errorHora(retiro.form.fecha, retiro.form.hora) ? errorHora(retiro.form.fecha, retiro.form.hora) ?? undefined : undefined} />
            </div>
            <Input label="Lugar de retiro" required maxLength={500} value={retiro.form.lugar} onChange={(e) => editar('lugar', e.target.value)}
              error={validarTexto(retiro.form.lugar, 'el lugar de retiro', 500) ?? undefined} />
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setRetiro(null)}>Cancelar</Button>
              <Button variant="primary" type="submit" disabled={!retiro.form.fecha || !retiro.form.lugar.trim() || Boolean(errorHora(retiro.form.fecha, retiro.form.hora))}>Continuar</Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}
