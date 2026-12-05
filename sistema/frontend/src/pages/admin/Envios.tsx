// Ministerio, FedEx y Facility (Administrativo): sellado confirmado (no se puede reabrir), retiro de FedEx en un
// diálogo con calendario y horarios de 9 a 18, y avisos de resultado (Nielsen N1, N5, N10).
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Download, Truck } from 'lucide-react';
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
import type { EtapaLote, ResumenSampleSets, SampleSetLote } from '@/types';

const EN_VIAJE = 'En viaje a la Facility de secuenciación';
const SITUACIONES_FACILITY = [
  { estado: EN_VIAJE, detalle: 'Cuando FedEx informa el retiro', variante: 'bd' },
  { estado: 'Siendo procesado en la Facility de secuenciación', detalle: 'Sin actualización automática por el momento', variante: 'pend' },
  { estado: 'Datos crudos recibidos desde la Facility de secuenciación', detalle: 'Fuente: Facility de secuenciación', variante: 'src' },
  { estado: 'En análisis de un bioinformático', detalle: 'Al tomarlo un bioinformático', variante: 'bd' },
] as const;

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

  const CONTADORES: { nombre: string; clave: EtapaLote }[] = [
    { nombre: 'Autorizado por el Ministerio', clave: 'autorizado' },
    { nombre: 'Sample set sellado', clave: 'sellado' },
    { nombre: 'Retiro programado', clave: 'retiro_programado' },
    { nombre: EN_VIAJE, clave: 'en_viaje' },
  ];

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Ministerio, FedEx y Facility de secuenciación"
        description="Sample sets autorizados por el Ministerio: sellado, programación del retiro de FedEx y seguimiento del envío." />

      <dl className="m-0 grid grid-cols-2 gap-3 lg:grid-cols-4">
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
                  return (
                    <span className="text-sm">
                      {l.url_retiro_fedex ? (
                        <>
                          Retiro {formatearFechaHora(l.fecha_hora_retiro_fedex)} ·{' '}
                          {esUrlSegura(l.url_retiro_fedex)
                            ? <a href={l.url_retiro_fedex} target="_blank" rel="noreferrer">URL de estado (FedEx)</a>
                            : 'URL de estado no disponible'}
                          {l.retiro_fedex_simulado && <> <Tag variant="api">Simulado</Tag></>}
                        </>
                      ) : 'Solicitud de retiro pendiente de conciliación.'}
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
