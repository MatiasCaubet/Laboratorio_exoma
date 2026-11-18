import { useEffect, useState } from 'react';
import { Alert, Button, Card, SectionHeader, StatePill, Table, Tag } from '@/components/ui';
import { extraccionesService } from '@/services/extracciones';
import { TAMANIO_PAGINA } from '@/services/resultados';
import { codigoLote, codigoMuestra, formatearFechaHora, logisticaService } from '@/services/logistica';
import type { AvisoMuestra, MuestraRecibida, SampleSetLote } from '@/types';

function volumen(m: MuestraRecibida) {
  if (m.volumen_ml === null) return <span style={{ color: '#4A5563' }}>Sin dato <Tag variant="pend">P-02</Tag></span>;
  return m.insuficiente ? <StatePill variant="urgent">{m.volumen_ml} ml · Muestra insuficiente</StatePill> : `${m.volumen_ml} ml`;
}

export function Muestras() {
  const [muestras, setMuestras] = useState<MuestraRecibida[]>([]);
  const [lotes, setLotes] = useState<SampleSetLote[]>([]);
  const [avisos, setAvisos] = useState<AvisoMuestra[]>([]);
  const [totalAvisos, setTotalAvisos] = useState(0);
  const [paginaAvisos, setPaginaAvisos] = useState(1);
  const [cargandoAvisos, setCargandoAvisos] = useState(false);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([logisticaService.muestrasRecibidas(), logisticaService.sampleSets(), extraccionesService.avisos()])
      .then(([m, l, a]) => {
        setMuestras(m.items);
        setLotes(l.items);
        setAvisos(a.items);
        setTotalAvisos(a.count);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar las muestras.'))
      .finally(() => setCargando(false));
  }, []);

  const urgentes = muestras.filter((m) => m.pompe_urgente).length;
  const paginasAvisos = Math.max(1, Math.ceil(totalAvisos / TAMANIO_PAGINA));

  const irAPaginaAvisos = (numero: number) => {
    setCargandoAvisos(true);
    extraccionesService.avisos(numero)
      .then((a) => {
        setAvisos(a.items);
        setTotalAvisos(a.count);
        setPaginaAvisos(numero);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar los avisos.'))
      .finally(() => setCargandoAvisos(false));
  };

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Muestras y sample sets</h1>
        <p className="page-subtitle">
          Muestras recibidas en el laboratorio central y lotes generados automáticamente al registrarse la llegada.
        </p>
      </div>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}
      {urgentes > 0 && (
        <Alert variant="warn">Hay {urgentes} muestra(s) Pompe urgente: su lote se envía tal como esté.</Alert>
      )}

      <Card style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px' }}>
          <SectionHeader title="Avisos de centros de extracción" subtitle="Últimos 90 días"
            tag={<Tag variant="api">Bot de mensajería</Tag>} />
        </div>
        {!cargando && (
          <Table<AvisoMuestra>
            columns={[
              { key: 'recibido', header: 'Recibido', render: (a) => formatearFechaHora(a.recibido) },
              { key: 'centro', header: 'Centro · Provincia', render: (a) => `${a.centro} · ${a.provincia}` },
              { key: 'estudio', header: 'Estudio', render: (a) => a.estudio },
              {
                key: 'volumen', header: 'Volumen', render: (a) => a.volumen_ml === null
                  ? <span style={{ color: '#4A5563' }}>Sin dato <Tag variant="pend">P-02</Tag></span>
                  : a.insuficiente ? <StatePill variant="urgent">{a.volumen_ml} ml · Muestra insuficiente</StatePill> : `${a.volumen_ml} ml`,
              },
              { key: 'estado', header: 'Estado', render: (a) => <StatePill>{a.estado_logistico}</StatePill> },
              { key: 'obs', header: 'Observación', render: (a) => (a.remuestreo ? 'Remuestreo habilitado' : '—') },
            ]}
            data={avisos}
            keyExtractor={(a) => String(a.id_muestra)}
            emptyMessage="No hay avisos de muestras en los últimos 90 días."
          />
        )}
        {totalAvisos > TAMANIO_PAGINA && (
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: '13px', padding: '10px 20px' }}>
            <Button size="sm" type="button" disabled={paginaAvisos <= 1 || cargandoAvisos}
              onClick={() => irAPaginaAvisos(paginaAvisos - 1)}>Anterior</Button>
            <span>Página {paginaAvisos} de {paginasAvisos} · {totalAvisos} avisos</span>
            <Button size="sm" type="button" disabled={paginaAvisos >= paginasAvisos || cargandoAvisos}
              onClick={() => irAPaginaAvisos(paginaAvisos + 1)}>Siguiente</Button>
          </div>
        )}
        <div style={{ padding: '10px 20px', fontSize: '12px', color: '#4A5563', display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
          <Tag variant="pend">P-16</Tag> Formato e identificación del aviso. <Tag variant="pend">P-23</Tag> Vista del Administrativo: criterio técnico.
        </div>
      </Card>

      <Card style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px' }}><SectionHeader title="Muestras recibidas en laboratorio central" /></div>
        {cargando ? <p style={{ padding: '0 20px 20px' }} aria-live="polite">Cargando…</p> : (
          <Table<MuestraRecibida>
            columns={[
              { key: 'muestra', header: 'Muestra', render: (m) => codigoMuestra(m.id_muestra) },
              { key: 'estudio', header: 'Estudio', render: (m) => m.estudio },
              { key: 'paciente', header: 'Paciente', render: (m) => m.paciente },
              { key: 'centro', header: 'Centro', render: (m) => m.centro },
              { key: 'transportista', header: 'Transportista', render: (m) => m.transportista ?? '—' },
              { key: 'llegada', header: 'Llegada', render: (m) => formatearFechaHora(m.fecha_llegada_central) },
              { key: 'volumen', header: 'Volumen', render: volumen },
              {
                key: 'lote', header: 'Lote', render: (m) => (
                  <span>
                    {m.id_sample_set ? codigoLote(m.id_sample_set) : 'Sin lote'}
                    {m.pompe_urgente && <> <StatePill variant="urgent">Pompe urgente</StatePill></>}
                  </span>
                ),
              },
            ]}
            data={muestras}
            keyExtractor={(m) => String(m.id_muestra)}
            emptyMessage="No hay muestras recibidas."
          />
        )}
      </Card>

      <Card style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px' }}><SectionHeader title="Sample sets generados" /></div>
        {!cargando && (
          <Table<SampleSetLote>
            columns={[
              { key: 'lote', header: 'Sample set', render: (l) => codigoLote(l.id_sample_set) },
              { key: 'cantidad', header: 'Cantidad', render: (l) => `${l.cantidad} de 10` },
              { key: 'estado', header: 'Estado', render: (l) => <StatePill>{l.estado_cantidad}</StatePill> },
              {
                key: 'origen', header: 'Origen', render: (l) =>
                  l.origen.map((o) => `${o.transportista} (${o.cantidad})`).join(', ') || '—',
              },
              {
                key: 'envio', header: 'Envío', render: (l) => l.localizacion || (l.sellado ? 'Sample set sellado'
                  : l.fecha_autorizacion_ministerio ? 'Autorizado por el Ministerio' : 'Esperando completar'),
              },
              { key: 'pompe', header: 'Pompe', render: (l) => (l.pompe_urgente ? <StatePill variant="urgent">Pompe urgente</StatePill> : '—') },
            ]}
            data={lotes}
            keyExtractor={(l) => String(l.id_sample_set)}
            emptyMessage="Todavía no hay lotes."
          />
        )}
      </Card>

      <div style={{ marginTop: '12px', fontSize: '12px', color: '#4A5563', display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
        <Tag variant="pend">P-24</Tag> Orden de llenado entre lotes incompletos: criterio provisorio, el más antiguo primero.
        <Tag variant="pend">P-37</Tag> La muestra insuficiente no entra en un lote (remuestreo).
        <Tag variant="pend">P-17</Tag> Muestra inutilizable: pendiente.
      </div>
    </div>
  );
}
