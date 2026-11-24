import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Alert, Button, Card, StatePill, Table, Tag, Skeleton } from '@/components/ui';
import { ApiError } from '@/services/api';
import { TAMANIO_PAGINA, codigoEstudio, formatearFecha, resultadosService } from '@/services/resultados';
import type { EstudioBandeja } from '@/types';

type Pestania = 'disponibles' | 'asignados';

export function Bandeja() {
  const navigate = useNavigate();
  const [parametros, setParametros] = useSearchParams();
  const pestania: Pestania = parametros.get('tab') === 'asignados' ? 'asignados' : 'disponibles';
  const setPestania = (valor: Pestania) => setParametros(valor === 'asignados' ? { tab: 'asignados' } : {});
  const [disponibles, setDisponibles] = useState<EstudioBandeja[]>([]);
  const [totalDisponibles, setTotalDisponibles] = useState(0);
  const [paginaCola, setPaginaCola] = useState(1);
  const [asignados, setAsignados] = useState<EstudioBandeja[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tomando, setTomando] = useState<number | null>(null);

  // Solo actualiza estado al resolver la promesa (regla react-hooks/set-state-in-effect).
  const cargar = useCallback((numero = 1) =>
    Promise.all([resultadosService.bandeja(numero), resultadosService.enAnalisis()])
      .then(([cola, propios]) => {
        setDisponibles(cola.items);
        setTotalDisponibles(cola.count);
        setPaginaCola(numero);
        setAsignados(propios);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar la bandeja.'))
      .finally(() => setCargando(false)), []);

  useEffect(() => {
    void cargar();
  }, [cargar]);

  const tomar = async (id: number) => {
    setTomando(id);
    setError(null);
    try {
      await resultadosService.tomar(id);
      navigate(`/bioinformatico/variantes/${id}`);
    } catch (e) {
      // 409: otro bioinformático lo tomó primero (toma exclusiva, S06 I1).
      setError(e instanceof ApiError && e.status === 409
        ? 'Otro bioinformático ya tomó este estudio. La cola se actualizó.'
        : e instanceof Error ? e.message : 'No se pudo tomar el estudio.');
      await cargar();
    } finally {
      setTomando(null);
    }
  };

  const columnas = [
    {
      key: 'prioridad',
      header: 'Prioridad',
      render: (item: EstudioBandeja, indice: number) =>
        item.pompe_urgente
          ? <StatePill variant="urgent">Pompe urgente</StatePill>
          : <span>{(paginaCola - 1) * TAMANIO_PAGINA + indice + 1}</span>,
    },
    { key: 'estudio', header: 'Estudio', render: (item: EstudioBandeja) => codigoEstudio(item.id_estudio) },
    { key: 'patologias', header: 'Patologías', render: (item: EstudioBandeja) => item.patologias.join(', ') },
    { key: 'genes', header: 'Genes', render: (item: EstudioBandeja) => item.cantidad_genes },
    {
      key: 'hallazgos',
      header: 'Hallazgos secundarios',
      render: (item: EstudioBandeja) => (item.solicita_hallazgos_secundarios ? 'Sí' : 'No'),
    },
    {
      key: 'datos',
      header: 'Datos crudos',
      render: (item: EstudioBandeja) => `${formatearFecha(item.fecha_recepcion_datos_crudos)} · ACTG`,
    },
    { key: 'estado', header: 'Estado', render: (item: EstudioBandeja) => <StatePill>{item.estado}</StatePill> },
    {
      key: 'accion',
      header: 'Acción',
      render: (item: EstudioBandeja) => (
        <Button variant="primary" type="button" isLoading={tomando === item.id_estudio}
          disabled={tomando !== null} onClick={() => void tomar(item.id_estudio)}>
          Tomar estudio
        </Button>
      ),
    },
  ];

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Estudios disponibles para análisis</h1>
        <p className="page-subtitle">
          Estudios con datos crudos recibidos desde la Facility de secuenciación, todavía sin bioinformático
          asignado. Pompe urgente con prioridad; después, por fecha de recepción de los datos crudos.
        </p>
      </div>

      <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }} role="tablist">
        <button type="button" role="tab" aria-selected={pestania === 'disponibles'}
          className={`btn ${pestania === 'disponibles' ? 'btn-primary' : ''}`} onClick={() => setPestania('disponibles')}>
          Estudios disponibles ({totalDisponibles})
        </button>
        <button type="button" role="tab" aria-selected={pestania === 'asignados'}
          className={`btn ${pestania === 'asignados' ? 'btn-primary' : ''}`} onClick={() => setPestania('asignados')}>
          Estudios asignados en análisis ({asignados.length})
        </button>
      </div>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}

      {cargando ? (
        <Card><Skeleton etiqueta="Cargando estudios" /></Card>
      ) : pestania === 'disponibles' ? (
        <Card style={{ padding: 0, overflow: 'hidden' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '8px', padding: '16px 20px' }}>
            <h2 className="sec">Cola de estudios</h2>
            <Tag variant="bd">Datos crudos recibidos desde la Facility de secuenciación</Tag>
          </div>
          <Table<EstudioBandeja> columns={columnas} data={disponibles}
            keyExtractor={(item) => String(item.id_estudio)} emptyMessage="No hay estudios disponibles para tomar."
            striped={false} />
          {totalDisponibles > TAMANIO_PAGINA && (
            <div style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-sm)', padding: '12px 20px' }}>
              <Button size="sm" type="button" disabled={paginaCola <= 1}
                onClick={() => { setCargando(true); void cargar(paginaCola - 1); }}>Anterior</Button>
              <span>Página {paginaCola} de {Math.ceil(totalDisponibles / TAMANIO_PAGINA)}</span>
              <Button size="sm" type="button" disabled={paginaCola * TAMANIO_PAGINA >= totalDisponibles}
                onClick={() => { setCargando(true); void cargar(paginaCola + 1); }}>Siguiente</Button>
            </div>
          )}
          <div style={{ padding: '12px 20px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
            Al tomarlo, el estudio pasa a «En análisis de un bioinformático» y sale de la cola de los demás.
          </div>
        </Card>
      ) : (
        <Card>
          <h2 className="sec" style={{ marginBottom: '12px' }}>Estudios asignados en análisis</h2>
          {asignados.length === 0 ? (
            <p style={{ color: 'var(--color-text-muted)' }}>No tenés estudios en análisis.</p>
          ) : (
            asignados.map((estudio) => (
              <div key={estudio.id_estudio} style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: '8px', fontSize: 'var(--text-md)', padding: '8px 0', borderBottom: '1px solid var(--color-divider)' }}>
                <span>
                  {codigoEstudio(estudio.id_estudio)} · {estudio.patologias.join(', ')}
                  {estudio.pompe_urgente && <> · <StatePill variant="urgent">Pompe urgente</StatePill></>}
                </span>
                <span>
                  <StatePill>{estudio.estado}</StatePill> ·{' '}
                  <a href={`/bioinformatico/variantes/${estudio.id_estudio}`}
                    onClick={(e) => { e.preventDefault(); navigate(`/bioinformatico/variantes/${estudio.id_estudio}`); }}>
                    Registrar variantes
                  </a>
                </span>
              </div>
            ))
          )}
        </Card>
      )}

      <div style={{ marginTop: '12px', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
        <Tag variant="pend">P-12</Tag> Lista de avisos internos pendiente; el aviso de datos crudos llega por correo.
        <Tag variant="pend">Zona 10</Tag> La edad para Pompe urgente se evalúa a la fecha de la consulta.
      </div>
    </div>
  );
}
