import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Alert, Button, Card, SectionHeader, StatePill, Tag, Table } from '@/components/ui';
import { resultadosService } from '@/services/resultados';
import type { EstudioHistorial } from '@/types';
import { codigoEstudio, formatearFecha } from '@/services/resultados';

export function Historial() {
  const { id } = useParams<{ id: string }>();
  const idEstudio = id ? parseInt(id, 10) : null;
  const [estudio, setEstudio] = useState<EstudioHistorial | null>(null);
  const [estudios, setEstudios] = useState<EstudioHistorial[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [descargando, setDescargando] = useState<number | null>(null);

  useEffect(() => {
    if (idEstudio) {
      // Cargar detalle del estudio específico
      resultadosService.historial()
        .then((data) => {
          if (data) {
            setEstudios(data);
            const encontrado = data.find(e => e.id_estudio === idEstudio);
            if (encontrado) {
              setEstudio(encontrado);
            } else {
              setError('Estudio no encontrado');
            }
          }
        })
        .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar el historial.'))
        .finally(() => setCargando(false));
    } else {
      // Cargar lista general si no hay ID
      resultadosService.historial()
        .then(setEstudios)
        .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar el historial.'))
        .finally(() => setCargando(false));
    }
  }, [idEstudio]);

  const descargar = async (id: number) => {
    setDescargando(id);
    setError(null);
    try {
      await resultadosService.descargarInforme(id);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo descargar el informe.');
    } finally {
      setDescargando(null);
    }
  };

  // Estados en orden N-01 para el timeline
  const estadosOrden = [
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

  if (!idEstudio) {
    // Vista lista (fallback si no hay ID)
    return (
      <div>
        <div className="page-header">
          <h1 className="page-title">Historial e informe</h1>
          <div className="page-subtitle">
            Tus estudios de exoma clínico y el informe individual cuando está disponible.
          </div>
        </div>

        {error && <Alert variant="danger" role="alert">{error}</Alert>}

        <Card style={{ padding: 0, overflow: 'hidden' }}>
          <div style={{ padding: '16px 20px' }}><SectionHeader title="Historial de estudios" /></div>
          {cargando ? (
            <p style={{ padding: '0 20px 20px' }} aria-live="polite">Cargando…</p>
          ) : (
            <Table<EstudioHistorial>
              columns={[
                { key: 'estudio', header: 'Estudio', render: (e) => codigoEstudio(e.id_estudio) },
                { key: 'patologias', header: 'Patologías', render: (e) => e.patologias.join(', ') },
                { key: 'medico', header: 'Médico tratante', render: (e) => e.medico_tratante ?? '—' },
                { key: 'estado', header: 'Estado', render: (e) => <StatePill>{e.estado}</StatePill> },
                { key: 'fecha', header: 'Informe', render: (e) => formatearFecha(e.fecha_publicacion) },
                {
                  key: 'accion', header: 'Acción', render: (e) => e.informe_disponible ? (
                    <Button size="sm" variant="primary" type="button" isLoading={descargando === e.id_estudio}
                      onClick={() => void descargar(e.id_estudio)}>
                      Descargar informe PDF
                    </Button>
                  ) : <span style={{ color: '#4A5563' }}>En proceso</span>,
                },
              ]}
              data={estudios}
              keyExtractor={(e) => String(e.id_estudio)}
              emptyMessage="Todavía no tenés estudios registrados."
            />
          )}
        </Card>

        <div style={{ marginTop: '12px', fontSize: '12px', color: '#4A5563', display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
          <Tag variant="pend">P-29</Tag> Acceso del Tutor al informe del paciente menor: pendiente.
        </div>
      </div>
    );
  }

  if (!estudio && !cargando) {
    return (
      <div>
        <div className="page-header">
          <h1 className="page-title">Estudio no encontrado</h1>
          <div className="page-subtitle">
            El estudio solicitado no existe o no tiene permisos para verlo.
          </div>
        </div>
        <Link to="/paciente/historial">
          <Button variant="secondary" type="button">Volver al historial</Button>
        </Link>
      </div>
    );
  }

  const estadoActualIndex = estadosOrden.indexOf(estudio.estado);
  const estadosCompletados = estadosOrden.slice(0, estadoActualIndex + 1);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Historial del estudio</h1>
        <div className="page-subtitle">
          Estudio <strong>{codigoEstudio(estudio.id_estudio)}</strong> · {estudio.patologias.join(', ')} · Dr/a. {estudio.medico_tratante ?? '—'}
        </div>
      </div>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}

      {cargando ? (
        <p style={{ padding: '20px' }} aria-live="polite">Cargando…</p>
      ) : (
        <>
          <Card style={{ borderColor: '#0F5F63' }}>
            <SectionHeader title="Informe disponible" tag={<Tag variant="out">2 · SALIDA: informe PDF</Tag>} />
            <div style={{ fontSize: '15px', lineHeight: 1.5, marginBottom: '16px' }}>
              Su informe individual está listo. Consulte el resultado con su médico tratante.
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', alignItems: 'center' }}>
              <Button variant="primary" type="button" isLoading={descargando === estudio.id_estudio} onClick={() => void descargar(estudio.id_estudio)}>
                Descargar informe (PDF)
              </Button>
              <Tag variant="bd">{formatearFecha(estudio.fecha_publicacion)}</Tag>
            </div>
          </Card>

          <Card>
            <SectionHeader title="Recorrido del estudio" />
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {estadosCompletados.map((estado, index) => {
                const esActual = estado === estudio.estado;
                const esUltimo = index === estadosCompletados.length - 1;
                return (
                  <div key={estado} className="step" style={{ display: 'flex', gap: '14px', alignItems: 'flex-start' }}>
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                      <div className="dot" style={{
                        width: '14px',
                        height: '14px',
                        borderRadius: '50%',
                        marginTop: '3px',
                        background: esActual ? '#0F5F63' : '#9AA6A3',
                        boxShadow: esActual ? '0 0 0 4px #CDE5E3' : 'none',
                        flexShrink: 0,
                      }} />
                      {!esUltimo && <div style={{ width: '2px', height: '40px', background: '#ECEFEE', marginTop: '4px' }} />}
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div className="st" style={{ fontSize: '14px', fontWeight: 600, color: esActual ? '#0F5F63' : '#1B2430' }}>
                        {estado}
                        {esActual && <Tag variant="bd" style={{ marginLeft: '8px', fontSize: '10px' }}>ACTUAL</Tag>}
                      </div>
                      <div className="dt" style={{ fontSize: '12px', color: '#4A5563', marginTop: '2px' }}>
                        {/* Aquí irían las fechas reales si las tuviéramos en el modelo */}
                        <span style={{ color: '#8F3E07' }}>[fecha del estado]</span>
                        {estado === 'Por pagar' && <Tag variant="pend">P-13</Tag>}
                        {estado === 'Siendo procesado en la Facility de secuenciación' && <Tag variant="pend">P-03</Tag>}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          <Card>
            <SectionHeader title="Otros estudios" />
            <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: '8px', fontSize: '14px', padding: '8px 0', borderBottom: '1px solid #ECEFEE' }}>
              <span><strong>Estudio</strong></span>
              <span style={{ color: '#4A5563' }}>Estado</span>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {estudios.filter(e => e.id_estudio !== estudio.id_estudio).map((e) => (
                <div key={e.id_estudio} style={{ display: 'flex', justifyContent: 'space-between', gap: '8px', fontSize: '14px', padding: '8px 0', borderBottom: '1px solid #ECEFEE' }}>
                  <span>{codigoEstudio(e.id_estudio)} · {e.patologias.join(', ')}</span>
                  <span style={{ color: '#4A5563' }}>{e.estado} · <a href={`/paciente/historial/${e.id_estudio}`} style={{ color: '#0F5F63' }}>Ver detalle</a></span>
                </div>
              ))}
              {estudios.length <= 1 && <p style={{ fontSize: '14px', color: '#4A5563', padding: '16px 0', textAlign: 'center' }}>No hay otros estudios registrados.</p>}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}