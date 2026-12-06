// Historial e informe del Paciente: lista de estudios con acceso al detalle; en el detalle, el informe y el recorrido
// completo del estudio (pasos hechos, actual y pendientes), con vuelta a la lista (Nielsen N1, N2, N3).
import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Download, FileText } from 'lucide-react';
import { Alert, Button, Card, PageHeader, SectionHeader, Skeleton, StatePill, Table } from '@/components/ui';
import { LineaDeTiempoEstudio } from '@/components/estudios/LineaDeTiempoEstudio';
import { resultadosService } from '@/services/resultados';
import { codigoEstudio, fecha } from '@/lib/formato';
import type { EstudioHistorial } from '@/types';

export function Historial() {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  const idEstudio = id ? parseInt(id, 10) : null;
  const [estudios, setEstudios] = useState<EstudioHistorial[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [descargando, setDescargando] = useState<number | null>(null);

  // El historial trae todos los estudios del Paciente: el detalle se deriva de la lista.
  useEffect(() => {
    resultadosService.historial()
      .then(setEstudios)
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar el historial.'))
      .finally(() => setCargando(false));
  }, []);

  const descargar = async (idDescarga: number) => {
    setDescargando(idDescarga);
    setError(null);
    try {
      await resultadosService.descargarInforme(idDescarga);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo descargar el informe.');
    } finally {
      setDescargando(null);
    }
  };

  const botonInforme = (e: EstudioHistorial, size: 'sm' | 'md' = 'sm') => (
    <Button size={size} variant="primary" isLoading={descargando === e.id_estudio}
      onClick={(ev) => { ev.stopPropagation(); void descargar(e.id_estudio); }}>
      <Download aria-hidden="true" /> Descargar informe
    </Button>
  );

  if (!idEstudio) {
    return (
      <div className="flex flex-col gap-4">
        <PageHeader title="Historial e informe" description="Tus estudios y su informe cuando está listo. Elegí un estudio para ver en qué etapa está." />
        {error && <Alert variant="danger">{error}</Alert>}
        <Card className="p-0">
          {cargando ? (
            <div className="p-4"><Skeleton etiqueta="Cargando tus estudios" /></div>
          ) : (
            <Table<EstudioHistorial>
              columns={[
                { key: 'estudio', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id_estudio)}</span> },
                { key: 'patologias', header: 'Patologías', render: (e) => e.patologias.join(', ') || '—' },
                { key: 'medico', header: 'Médico tratante', render: (e) => e.medico_tratante ?? '—' },
                { key: 'estado', header: 'Estado', render: (e) => <StatePill variant={e.informe_disponible ? 'success' : 'default'}>{e.estado}</StatePill> },
                {
                  key: 'informe', header: 'Informe', render: (e) => e.informe_disponible
                    ? botonInforme(e)
                    : <span className="text-sm text-muted-foreground">En proceso</span>,
                },
              ]}
              data={estudios}
              keyExtractor={(e) => String(e.id_estudio)}
              onRowClick={(e) => navigate(`/paciente/historial/${e.id_estudio}`)}
              emptyMessage="Todavía no tenés estudios registrados"
            />
          )}
        </Card>
      </div>
    );
  }

  const estudio = estudios.find((e) => e.id_estudio === idEstudio) ?? null;
  const migas = [{ label: 'Historial e informe', to: '/paciente/historial' }, { label: codigoEstudio(idEstudio) }];
  const volver = { to: '/paciente/historial', label: 'Volver al historial' };

  if (cargando) {
    return <><PageHeader title={`Estudio ${codigoEstudio(idEstudio)}`} breadcrumbs={migas} /><Card><Skeleton etiqueta="Cargando" /></Card></>;
  }

  if (!estudio) {
    return (
      <>
        <PageHeader title={`Estudio ${codigoEstudio(idEstudio)}`} breadcrumbs={migas} volver={volver} />
        <Alert variant="danger">{error ?? 'No encontramos este estudio entre los tuyos.'}</Alert>
      </>
    );
  }

  const otros = estudios.filter((e) => e.id_estudio !== estudio.id_estudio);

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title={`Estudio ${codigoEstudio(estudio.id_estudio)}`}
        description={`${estudio.patologias.join(', ') || 'Exoma clínico'} · Médico tratante: ${estudio.medico_tratante ?? '—'}`}
        breadcrumbs={migas}
        volver={volver}
        tag={<StatePill variant={estudio.informe_disponible ? 'success' : 'default'}>{estudio.estado}</StatePill>}
      />

      {error && <Alert variant="danger">{error}</Alert>}

      <Card className={estudio.informe_disponible ? 'border-primary' : undefined}>
        <SectionHeader title="Informe" />
        {estudio.informe_disponible ? (
          <div className="flex flex-col gap-3">
            <p className="m-0 flex items-center gap-2 text-sm">
              <FileText className="size-4 text-primary" aria-hidden="true" />
              Tu informe está listo desde el {fecha(estudio.fecha_publicacion)}. Revisalo junto con tu médico tratante.
            </p>
            <div>{botonInforme(estudio, 'md')}</div>
          </div>
        ) : (
          <p className="m-0 text-sm text-muted-foreground">Todavía no está listo. Te vamos a avisar cuando puedas descargarlo.</p>
        )}
      </Card>

      <Card>
        <SectionHeader title="Recorrido del estudio" />
        <LineaDeTiempoEstudio estado={estudio.estado} />
      </Card>

      {otros.length > 0 && (
        <Card className="p-0">
          <div className="px-4 pt-4"><SectionHeader title="Tus otros estudios" /></div>
          <Table<EstudioHistorial>
            columns={[
              { key: 'estudio', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id_estudio)}</span> },
              { key: 'patologias', header: 'Patologías', render: (e) => e.patologias.join(', ') || '—' },
              { key: 'estado', header: 'Estado', render: (e) => <StatePill>{e.estado}</StatePill> },
            ]}
            data={otros}
            keyExtractor={(e) => String(e.id_estudio)}
            onRowClick={(e) => navigate(`/paciente/historial/${e.id_estudio}`)}
          />
        </Card>
      )}
    </div>
  );
}
