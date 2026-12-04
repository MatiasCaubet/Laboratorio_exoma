import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Card, Paginador, SectionHeader, StatePill, Table, Tag, Skeleton } from '@/components/ui';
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

export function Envios() {
  const [lotes, setLotes] = useState<SampleSetLote[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [resumen, setResumen] = useState<ResumenSampleSets | null>(null);
  const [conteosFacility, setConteosFacility] = useState<ConteosFacility | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState<number | null>(null);
  const [formularios, setFormularios] = useState<Record<number, Formulario>>({});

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
    setAviso(null);
    try {
      await operacion();
      setAviso(exito);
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

  const form = (id: number): Formulario => formularios[id] ?? { fecha: '', hora: '10:00', lugar: 'Laboratorio central, La Plata' };
  const editar = (id: number, campo: keyof Formulario, valor: string) =>
    setFormularios({ ...formularios, [id]: { ...form(id), [campo]: valor } });

  const programar = (id: number) => {
    const { fecha, hora, lugar } = form(id);
    // Hora argentina explícita (UTC−3); el backend valida la franja de 9 a 18 (V14).
    const fechaHora = `${fecha}T${hora}:00-03:00`;
    void accion(id, () => logisticaService.programarRetiro(id, fechaHora, lugar), `Retiro de ${codigoLote(id)} programado.`, true);
  };

  const CONTADORES: { nombre: string; clave: EtapaLote }[] = [
    { nombre: 'Autorizado por el Ministerio', clave: 'autorizado' },
    { nombre: 'Sample set sellado', clave: 'sellado' },
    { nombre: 'Retiro programado', clave: 'retiro_programado' },
    { nombre: EN_VIAJE, clave: 'en_viaje' },
  ];

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Ministerio, FedEx y Facility de secuenciación</h1>
        <p className="page-subtitle">
          Sample sets autorizados por el Ministerio: sellado, programación del retiro de FedEx y seguimiento del envío.
        </p>
      </div>

      <div className="grid-3" style={{ marginBottom: '16px' }}>
        {CONTADORES.map(({ nombre, clave }) => (
          <Card key={nombre}><span className="sec">{nombre}</span><div style={{ fontSize: 'var(--text-2xl)', fontWeight: 600 }}>{resumen ? resumen[clave] : '—'}</div></Card>
        ))}
      </div>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}
      {aviso && <Alert variant="info" role="status">{aviso}</Alert>}

      <Card style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px' }}>
          <SectionHeader
            title="Sample sets para envío"
            subtitle="La autorización del Ministerio se gestiona automáticamente; esta pantalla no tiene acciones sobre ella."
          />
        </div>
        {cargando ? <Skeleton etiqueta="Cargando" /> : (
          <Table<SampleSetLote>
            columns={[
              { key: 'lote', header: 'Sample set', render: (l) => `${codigoLote(l.id_sample_set)} · ${l.cantidad} muestras` },
              {
                key: 'ministerio', header: 'Ministerio', render: (l) => (
                  <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                    <Button size="sm" type="button" disabled={!l.tiene_csv}
                      onClick={() => void logisticaService.descargarCsv(l.id_sample_set).catch((e) => setError(e.message))}>CSV</Button>
                    <Button size="sm" type="button"
                      onClick={() => void logisticaService.descargarAutorizacion(l.id_sample_set).catch((e) => setError(e.message))}>Autorización PDF</Button>
                  </div>
                ),
              },
              { key: 'etapa', header: 'Estado', render: (l) => <StatePill>{etapa(l)}</StatePill> },
              {
                key: 'accion', header: 'Acción', render: (l) => {
                  if (!l.sellado) {
                    return (
                      <Button size="sm" variant="primary" type="button" isLoading={ocupado === l.id_sample_set}
                        onClick={() => void accion(l.id_sample_set, () => logisticaService.registrarSellado(l.id_sample_set),
                          `${codigoLote(l.id_sample_set)} sellado.`)}>
                        Registrar sellado
                      </Button>
                    );
                  }
                  if (!l.fecha_hora_retiro_fedex) {
                    const f = form(l.id_sample_set);
                    return (
                      <form style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'flex-end' }}
                        onSubmit={(e) => { e.preventDefault(); programar(l.id_sample_set); }}>
                        <label className="lbl">Día<input className="in" type="date" required value={f.fecha}
                          onChange={(e) => editar(l.id_sample_set, 'fecha', e.target.value)} /></label>
                        <label className="lbl">Hora<input className="in" type="time" required min="09:00" max="18:00" value={f.hora}
                          onChange={(e) => editar(l.id_sample_set, 'hora', e.target.value)} /></label>
                        <label className="lbl">Lugar<input className="in" required maxLength={500} value={f.lugar}
                          onChange={(e) => editar(l.id_sample_set, 'lugar', e.target.value)} /></label>
                        <Button size="sm" variant="primary" type="submit" isLoading={ocupado === l.id_sample_set}>
                          Programar retiro
                        </Button>
                      </form>
                    );
                  }
                  return (
                    <span style={{ fontSize: 'var(--text-sm)' }}>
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

      <div style={{ marginTop: 'var(--space-lg)' }}>
        <SectionHeader title="Seguimiento en la Facility de secuenciación (estudios)" />
      </div>
      <div className="grid-3" style={{ marginTop: 'var(--space-md)' }}>
        {SITUACIONES_FACILITY.map(({ estado, detalle, variante }) => (
          <Card key={estado}>
            <span className="sec">{estado}</span>
            <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 600 }}>
              {conteosFacility ? conteosFacility[estado] : '—'}
            </div>
            <Tag variant={variante}>{detalle}</Tag>
          </Card>
        ))}
      </div>
    </div>
  );
}
