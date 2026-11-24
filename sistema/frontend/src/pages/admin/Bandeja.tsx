import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Alert, Card, Label, Paginador, SectionHeader, StatePill, Table, Tag } from '@/components/ui';
import { notificacionesService } from '@/services/notificaciones';
import { formatearFechaHora } from '@/services/logistica';
import { TAMANIO_PAGINA } from '@/services/resultados';
import type { ElementoBandeja, GrupoBandeja } from '@/types';

// Circuito del Estudio (N-01). Los estados de la Muestra y del Sample set se registran aparte.
const CIRCUITO = [
  'Creado',
  'Por pagar',
  'Pendiente de autorización',
  'Turno sacado',
  'Listo para retirar',
  'En viaje a la Facility de secuenciación',
  'Siendo procesado en la Facility de secuenciación',
  'Datos crudos recibidos desde la Facility de secuenciación',
  'En análisis de un bioinformático',
  'Informado',
];

/** Bandeja inicial del Administrativo (D-17, O47, ESC-70). Compartida y de solo lectura: no transiciona estados. */
export function Bandeja() {
  const [grupos, setGrupos] = useState<GrupoBandeja[] | null>(null);
  const [grupo, setGrupo] = useState<GrupoBandeja | null>(null);
  const [elementos, setElementos] = useState<ElementoBandeja[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [cargando, setCargando] = useState(false);
  const [seleccionado, setSeleccionado] = useState<ElementoBandeja | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    notificacionesService.bandeja()
      .then(setGrupos)
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar la bandeja.'));
  }, []);

  const abrir = useCallback((g: GrupoBandeja, numero = 1) => {
    setGrupo(g);
    setCargando(true);
    notificacionesService.elementosBandeja(g.clave, numero)
      .then((p) => {
        setElementos(p.items);
        setTotal(p.count);
        setPagina(numero);
        setSeleccionado(null);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar los elementos.'))
      .finally(() => setCargando(false));
  }, []);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Bandeja de actividades pendientes</h1>
        <p className="page-subtitle">Actividades pendientes agrupadas por tipo, con su cantidad. La bandeja es compartida por todos los administrativos.</p>
      </div>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px', marginBottom: '16px' }}>
        {grupos === null && !error && <p>Cargando…</p>}
        {grupos?.map((g) => (
          <Card key={g.clave}>
            <button type="button" onClick={() => abrir(g)} aria-pressed={grupo?.clave === g.clave}
              style={{ all: 'unset', cursor: 'pointer', display: 'block', width: '100%' }}>
              <span className="sec">{g.nombre}</span>
              <div style={{ fontSize: '32px', fontWeight: 700, margin: '8px 0' }}>{g.cantidad}</div>
              {g.solo_lectura && <Tag variant="pend">Solo lectura · integración automática</Tag>}
            </button>
          </Card>
        ))}
      </div>

      <p style={{ fontSize: '13px', color: '#4A5563' }}>
        <Tag variant="pend">P-23</Tag> Catálogo de actividades provisorio del proyecto, a confirmar con el PO.
      </p>

      {grupo && (
        <Card>
          <SectionHeader title={`${grupo.nombre} · ${total} elemento(s)`} />
          {grupo.solo_lectura && (
            <Alert variant="info">
              La Autorización del Ministerio se recibe automáticamente: este grupo es informativo y no requiere acción.
            </Alert>
          )}
          {cargando ? <p>Cargando…</p> : (
            <Table<ElementoBandeja>
              columns={[
                { key: 'codigo', header: grupo.tipo === 'estudio' ? 'Estudio' : 'Sample set', render: (e) => e.codigo },
                { key: 'detalle', header: grupo.tipo === 'estudio' ? 'Paciente' : 'Muestras', render: (e) => e.detalle },
                { key: 'estado', header: 'Estado', render: (e) => <StatePill variant="default">{e.estado}</StatePill> },
                { key: 'fecha', header: 'Creado', render: (e) => formatearFechaHora(e.fecha) },
              ]}
              data={elementos}
              keyExtractor={(e) => `${e.tipo}-${e.id}`}
              onRowClick={setSeleccionado}
              emptyMessage="No hay elementos pendientes en este grupo."
            />
          )}
          <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando}
            unidad="elementos" onCambiar={(n) => abrir(grupo, n)} />
        </Card>
      )}

      {grupo && seleccionado && (
        <Card>
          <SectionHeader title={`Detalle · ${seleccionado.codigo}`} />
          <div className="grid-3" style={{ marginBottom: '16px', fontSize: '14px' }}>
            <div><Label>{seleccionado.tipo === 'estudio' ? 'Paciente' : 'Muestras'}</Label> {seleccionado.detalle}</div>
            <div><Label>Estado actual</Label><StatePill variant="default">{seleccionado.estado}</StatePill></div>
            <div><Label>Creado</Label> {formatearFechaHora(seleccionado.fecha)}</div>
          </div>
          {seleccionado.tipo === 'estudio' && (
            <div style={{ paddingTop: '12px', borderTop: '1px solid var(--color-divider)' }}>
              <Label style={{ marginBottom: '8px' }}>Circuito del estudio</Label>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center', fontSize: '12px' }}>
                {CIRCUITO.map((estado, i) => (
                  <span key={estado} style={{ display: 'inline-flex', gap: '6px', alignItems: 'center' }}>
                    {i > 0 && <span aria-hidden="true">→</span>}
                    <StatePill variant={estado === seleccionado.estado ? 'default' : 'muted'}
                      aria-current={estado === seleccionado.estado ? 'step' : undefined}>{estado}</StatePill>
                  </span>
                ))}
              </div>
            </div>
          )}
          <p style={{ marginTop: '16px' }}>
            <Link to={grupo.ruta}>{grupo.solo_lectura ? 'Ver en Muestras y sample sets' : 'Ir a la pantalla para resolverlo'}</Link>
          </p>
        </Card>
      )}
    </div>
  );
}
