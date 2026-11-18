import { useEffect, useState } from 'react';
import { Alert, Button, Card, SectionHeader, StatePill, Table, Tag } from '@/components/ui';
import { codigoEstudio, formatearFecha, resultadosService } from '@/services/resultados';
import type { EstudioHistorial } from '@/types';

export function Historial() {
  const [estudios, setEstudios] = useState<EstudioHistorial[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [descargando, setDescargando] = useState<number | null>(null);

  useEffect(() => {
    resultadosService.historial()
      .then(setEstudios)
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar el historial.'))
      .finally(() => setCargando(false));
  }, []);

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

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Historial e informe</h1>
        <p className="page-subtitle">Tus estudios de exoma clínico y el informe individual cuando está disponible.</p>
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
