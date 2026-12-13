// Muestras y sample sets (Administrativo): tres vistas en pestañas en lugar de tres tablas apiladas, con esqueletos de
// carga y filtros con nombres claros (Nielsen N1, N8). Solo lectura: los lotes se arman solos con la llegada (D-18).
// Con las simulaciones de la demo activas, una pestaña más permite registrar el aviso del centro (CT, P-16).
import { useEffect, useRef, useState } from 'react';
import {
  Alert, Card, PageHeader, Paginador, Select, StatePill, Table, Skeleton, Tabs, TabsContent, TabsList, TabsTrigger,
} from '@/components/ui';
import { AvisoCentroDemo } from '@/components/simulaciones/AvisoCentroDemo';
import { useSimulacionesActivas } from '@/hooks/useSimulaciones';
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
  if (m.volumen_ml === null) return <span className="text-muted-foreground">Sin dato</span>;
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
  const simulaciones = useSimulacionesActivas();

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
    <div className="flex flex-col gap-4">
      <PageHeader title="Muestras y sample sets"
        description="Avisos de los centros, muestras recibidas en el laboratorio central y lotes que se arman automáticamente al registrarse la llegada." />

      {error && <Alert variant="danger" role="alert">{error}</Alert>}
      {urgentes > 0 && (
        <Alert variant="warn">
          Hay {urgentes} muestra(s) Pompe urgente en esta página: el lote que las contiene se envía tal como esté.
          Una muestra insuficiente no entra en ningún lote y requiere una nueva extracción.
        </Alert>
      )}

      <Tabs defaultValue="recibidas" className="gap-4">
        <TabsList className="h-auto flex-wrap">
          <TabsTrigger value="recibidas" className="h-9 cursor-pointer px-3">Muestras recibidas ({totalMuestras})</TabsTrigger>
          <TabsTrigger value="lotes" className="h-9 cursor-pointer px-3">Sample sets ({totalLotes})</TabsTrigger>
          <TabsTrigger value="avisos" className="h-9 cursor-pointer px-3">Avisos de centros ({totalAvisos})</TabsTrigger>
          {simulaciones && <TabsTrigger value="turnos" className="h-9 cursor-pointer px-3">Turnos sin aviso</TabsTrigger>}
        </TabsList>

      {simulaciones && (
        <TabsContent value="turnos">
          <AvisoCentroDemo alRegistrar={() => irAPaginaAvisos(1)} />
        </TabsContent>
      )}

      <TabsContent value="avisos">
      <Card className="p-0">
        <p className="m-0 px-4 pt-4 text-sm text-muted-foreground">Avisos de los últimos 90 días, recibidos por mensajería desde los centros de extracción.</p>
        {cargando || cargandoAvisos ? <div className="p-4"><Skeleton etiqueta="Cargando avisos" /></div> : (
          <Table<AvisoMuestra>
            columns={[
              { key: 'recibido', header: 'Recibido', render: (a) => formatearFechaHora(a.recibido) },
              { key: 'centro', header: 'Centro · Provincia', render: (a) => `${a.centro} · ${a.provincia}` },
              { key: 'estudio', header: 'Estudio', render: (a) => a.estudio },
              {
                key: 'volumen', header: 'Volumen', render: (a) => a.volumen_ml === null
                  ? <span className="text-muted-foreground">Sin dato</span>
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
        <Paginador pagina={paginaAvisos} total={totalAvisos} tamanio={TAMANIO_PAGINA} cargando={cargandoAvisos}
          unidad="avisos" onCambiar={irAPaginaAvisos} />
      </Card>
      </TabsContent>

      <TabsContent value="recibidas">
      <Card className="p-0">
        {cargando || cargandoMuestras ? <div className="p-4"><Skeleton etiqueta="Cargando muestras" /></div> : (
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
      </TabsContent>

      <TabsContent value="lotes">
      <Card className="p-0">
        <div className="flex flex-col gap-3 p-4">
          {resumen && (
            <dl className="m-0 grid grid-cols-2 gap-3 sm:grid-cols-6">
              {[
                ['Esperan autorización', resumen.pendiente_autorizacion],
                ['Autorizados', resumen.autorizados],
                ['Sellados', resumen.sellado],
                ['Con retiro programado', resumen.retiro_programado],
                ['En viaje', resumen.en_viaje],
                ['Siendo procesados', resumen.en_secuenciacion],
              ].map(([etiqueta, valor]) => (
                <div key={etiqueta as string} className="rounded-lg border border-border px-3 py-2">
                  <dt className="text-xs text-muted-foreground">{etiqueta}</dt>
                  <dd className="m-0 text-xl font-semibold tabular-nums">{valor}</dd>
                </div>
              ))}
            </dl>
          )}
          <div className="w-full sm:w-80">
            <Select
              label="Etapa"
              value={etapaFiltro}
              onValueChange={(v) => cambiarEtapa(v as EtapaLote | '')}
              options={[
                { value: '', label: 'Todas las etapas' },
                { value: 'pendiente_autorizacion', label: 'Esperan autorización del Ministerio' },
                { value: 'autorizados', label: 'Autorizados (sellados o no)' },
                { value: 'autorizado', label: 'Autorizados sin sellar' },
                { value: 'sellado', label: 'Sellados' },
                { value: 'retiro_programado', label: 'Con retiro programado' },
                { value: 'en_viaje', label: 'En viaje a la Facility de secuenciación' },
                { value: 'en_secuenciacion', label: 'Siendo procesado en la Facility de secuenciación' },
              ]}
            />
          </div>
          <div className="flex flex-col gap-1 text-xs text-muted-foreground">
            {/* CT provisorios de P-24 y P-37 (DECISIONES.md): si cambian, actualizar este texto. */}
            <span>Los lotes se arman automáticamente al registrarse la llegada de las muestras. Si hay varios lotes incompletos, se completa primero el más antiguo.</span>
            <span>Las muestras con menos de 2 ml (Muestra insuficiente) requieren una nueva extracción y no se incorporan a un lote.</span>
          </div>
        </div>
        {cargando || cargandoLotes ? <div className="px-4 pb-4"><Skeleton etiqueta="Cargando sample sets" /></div> : (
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
      </TabsContent>
      </Tabs>
    </div>
  );
}
