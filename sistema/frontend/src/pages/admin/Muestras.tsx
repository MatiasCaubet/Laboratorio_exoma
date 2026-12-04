import { useEffect, useRef, useState } from 'react';
import { Alert, Button, Card, Paginador, SectionHeader, StatePill, Table, Skeleton } from '@/components/ui';
import { extraccionesService } from '@/services/extracciones';
import { TAMANIO_PAGINA } from '@/services/resultados';
import { codigoLote, codigoMuestra, formatearFechaHora, logisticaService } from '@/services/logistica';
import type { AvisoMuestra, EtapaLote, MuestraRecibida, ResumenSampleSets, SampleSetLote } from '@/types';

function envioDelLote(l: SampleSetLote) {
  if (l.localizacion) return l.localizacion;
  if (l.fecha_hora_retiro_fedex) return `Retiro programado: ${formatearFechaHora(l.fecha_hora_retiro_fedex)}`;
  if (l.sellado) return 'Sample set sellado';
  if (l.fecha_autorizacion_ministerio) return 'Autorizado por el Ministerio';
  if (l.listo_envio) {
    return (
      <span>En condiciones de envío · pendiente de Autorización del Ministerio</span>
    );
  }
  return 'Esperando completar';
}

function volumen(m: MuestraRecibida) {
  if (m.volumen_ml === null) return <span style={{ color: 'var(--color-text-muted)' }}>Sin dato</span>;
  return m.insuficiente ? <StatePill variant="urgent">{m.volumen_ml} ml · Muestra insuficiente</StatePill> : `${m.volumen_ml} ml`;
}

export function Muestras() {
  const [muestras, setMuestras] = useState<MuestraRecibida[]>([]);
  const [totalMuestras, setTotalMuestras] = useState(0);
  const [paginaMuestras, setPaginaMuestras] = useState(1);
  const [cargandoMuestras, setCargandoMuestras] = useState(false);
  const [lotes, setLotes] = useState<SampleSetLote[]>([]);
  const [totalLotes, setTotalLotes] = useState(0);
  const [paginaLotes, setPaginaLotes] = useState(1);
  const [cargandoLotes, setCargandoLotes] = useState(false);
  const [etapaFiltro, setEtapaFiltro] = useState<EtapaLote | ''>('');
  const [resumen, setResumen] = useState<ResumenSampleSets | null>(null);
  const solicitudLotes = useRef(0);
  const [avisos, setAvisos] = useState<AvisoMuestra[]>([]);
  const [totalAvisos, setTotalAvisos] = useState(0);
  const [paginaAvisos, setPaginaAvisos] = useState(1);
  const [cargandoAvisos, setCargandoAvisos] = useState(false);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const id = ++solicitudLotes.current;
    Promise.all([logisticaService.muestrasRecibidas(), logisticaService.sampleSets(), extraccionesService.avisos(),
                 logisticaService.resumenSampleSets()])
      .then(([m, l, a, r]) => {
        // Muestras, Avisos y resumen siempre se aplican; solo los lotes se invalidan si hay otra solicitud vigente.
        setMuestras(m.items);
        setTotalMuestras(m.count);
        setAvisos(a.items);
        setTotalAvisos(a.count);
        setResumen(r);
        if (id === solicitudLotes.current) {
          setLotes(l.items);
          setTotalLotes(l.count);
        }
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar las muestras.'))
      .finally(() => setCargando(false));
  }, []);

  // Cuenta las Pompe urgente de la página visible de Muestras recibidas.
  const urgentes = muestras.filter((m) => m.pompe_urgente).length;

  const irAPaginaMuestras = (numero: number) => {
    setCargandoMuestras(true);
    logisticaService.muestrasRecibidas(numero)
      .then((m) => {
        setMuestras(m.items);
        setTotalMuestras(m.count);
        setPaginaMuestras(numero);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar las muestras.'))
      .finally(() => setCargandoMuestras(false));
  };

  const irAPaginaLotes = (numero: number, etapa?: EtapaLote | '') => {
    const id = ++solicitudLotes.current;
    setCargandoLotes(true);
    logisticaService.sampleSets(numero, etapa || undefined)
      .then((l) => {
        if (id !== solicitudLotes.current) return;
        setLotes(l.items);
        setTotalLotes(l.count);
        setPaginaLotes(numero);
      })
      .catch((e) => {
        if (id !== solicitudLotes.current) return;
        setError(e instanceof Error ? e.message : 'No se pudieron cargar los sample sets.');
      })
      .finally(() => {
        if (id === solicitudLotes.current) setCargandoLotes(false);
      });
  };

  const cambiarEtapa = (etapa: EtapaLote | '') => {
    setEtapaFiltro(etapa);
    irAPaginaLotes(1, etapa);
  };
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
        <Alert variant="warn">
          Hay {urgentes} muestra(s) Pompe urgente en esta página: el lote que las contiene se envía tal como esté.
          Una muestra insuficiente no entra en ningún lote y requiere una nueva extracción.
        </Alert>
      )}

      <Card style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px' }}>
          <SectionHeader title="Avisos de centros de extracción" subtitle="Últimos 90 días · recibidos por mensajería" />
        </div>
        {!cargando && (
          <Table<AvisoMuestra>
            columns={[
              { key: 'recibido', header: 'Recibido', render: (a) => formatearFechaHora(a.recibido) },
              { key: 'centro', header: 'Centro · Provincia', render: (a) => `${a.centro} · ${a.provincia}` },
              { key: 'estudio', header: 'Estudio', render: (a) => a.estudio },
              {
                key: 'volumen', header: 'Volumen', render: (a) => a.volumen_ml === null
                  ? <span style={{ color: 'var(--color-text-muted)' }}>Sin dato</span>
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
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-sm)', padding: '10px 20px' }}>
            <Button size="sm" type="button" disabled={paginaAvisos <= 1 || cargandoAvisos}
              onClick={() => irAPaginaAvisos(paginaAvisos - 1)}>Anterior</Button>
            <span>Página {paginaAvisos} de {paginasAvisos} · {totalAvisos} avisos</span>
            <Button size="sm" type="button" disabled={paginaAvisos >= paginasAvisos || cargandoAvisos}
              onClick={() => irAPaginaAvisos(paginaAvisos + 1)}>Siguiente</Button>
          </div>
        )}
      </Card>

      <Card style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px' }}><SectionHeader title="Muestras recibidas en laboratorio central" /></div>
        {cargando ? <Skeleton etiqueta="Cargando" /> : (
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
        <Paginador pagina={paginaMuestras} total={totalMuestras} tamanio={TAMANIO_PAGINA} cargando={cargandoMuestras}
          unidad="muestras" onCambiar={irAPaginaMuestras} />
      </Card>

      <Card style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <SectionHeader title="Sample sets generados" />
          {resumen && (
            <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', fontSize: 'var(--text-sm)' }}>
              <span>Pendiente autorización: {resumen.pendiente_autorizacion}</span>
              <span>Autorizados: {resumen.autorizados}</span>
              <span>Sellados: {resumen.sellado}</span>
              <span>Retiro programado: {resumen.retiro_programado}</span>
              <span>En viaje: {resumen.en_viaje}</span>
            </div>
          )}
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
            <label htmlFor="filtro-etapa" style={{ fontSize: 'var(--text-sm)' }}>Filtrar por etapa:</label>
            <select id="filtro-etapa" className="in" value={etapaFiltro}
              onChange={(e) => cambiarEtapa(e.target.value as EtapaLote | '')}
              style={{ maxWidth: '240px' }}>
              <option value="">Todas</option>
              <option value="pendiente_autorizacion">Pendiente autorización</option>
              <option value="autorizados">Autorizados</option>
              <option value="autorizado">Autorizado (sin sellar)</option>
              <option value="sellado">Sellado</option>
              <option value="retiro_programado">Retiro programado</option>
              <option value="en_viaje">En viaje</option>
            </select>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>
            {/* CT provisorios de P-24 y P-37 (DECISIONES.md): si cambian, actualizar este texto. */}
            <span>Los lotes se arman automáticamente al registrarse la llegada de las muestras. Si hay varios lotes incompletos, se completa primero el más antiguo.</span>
            <span>Las muestras con menos de 2 ml (Muestra insuficiente) requieren una nueva extracción y no se incorporan a un lote.</span>
          </div>
        </div>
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
                key: 'envio', header: 'Envío', render: envioDelLote,
              },
              { key: 'pompe', header: 'Pompe', render: (l) => (l.pompe_urgente ? <StatePill variant="urgent">Pompe urgente</StatePill> : '—') },
            ]}
            data={lotes}
            keyExtractor={(l) => String(l.id_sample_set)}
            emptyMessage="Todavía no hay lotes."
          />
        )}
        <Paginador pagina={paginaLotes} total={totalLotes} tamanio={TAMANIO_PAGINA} cargando={cargandoLotes}
          unidad="sample sets" onCambiar={(n) => irAPaginaLotes(n, etapaFiltro)} />
      </Card>
    </div>
  );
}
