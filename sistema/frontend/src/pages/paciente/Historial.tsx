// Historial e informe del Paciente: lista de estudios con acceso al detalle; en el detalle, el informe y el recorrido
// completo del estudio (pasos hechos, actual y pendientes), con vuelta a la lista (Nielsen N1, N2, N3).
import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Download, FileText } from 'lucide-react';
import { Alert, Button, Card, PageHeader, Paginador, SectionHeader, Skeleton, StatePill, Table } from '@/components/ui';
import { LineaDeTiempoEstudio } from '@/components/estudios/LineaDeTiempoEstudio';
import { resultadosService, TAMANIO_PAGINA } from '@/services/resultados';
import { codigoEstudio, fecha } from '@/lib/formato';
import { etiquetaEstado } from '@/lib/estados';
import type { EstudioHistorial } from '@/types';

function BotonInforme({ estudio, size, onError }: { estudio: EstudioHistorial; size?: 'sm' | 'md'; onError: (mensaje: string | null) => void }) {
  const [descargando, setDescargando] = useState<number | null>(null);

  const descargarInforme = async () => {
    setDescargando(estudio.id_estudio);
    onError(null);
    try {
      await resultadosService.descargarInforme(estudio.id_estudio);
    } catch (err) {
      const mensaje = err instanceof Error ? err.message : 'No se pudo descargar el informe.';
      onError(mensaje);
    } finally {
      setDescargando(null);
    }
  };

  return (
    <Button size={size} variant="primary" isLoading={descargando === estudio.id_estudio}
      onClick={(ev) => { ev.stopPropagation(); void descargarInforme(); }}>
      <Download aria-hidden="true" /> Descargar informe
    </Button>
  );
}

function HistorialDetalle({ idEstudio, volver }: { idEstudio: number; volver: { to: string; label: string } }) {
  const [estudio, setEstudio] = useState<EstudioHistorial | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let activo = true;
    resultadosService.historialDetalle(idEstudio)
      .then((resultado) => { if (activo) setEstudio(resultado); })
      .catch((e) => { if (activo) setError(e instanceof Error ? e.message : 'No se pudo cargar el detalle del estudio.'); })
      .finally(() => { if (activo) setCargando(false); });
    return () => { activo = false; };
  }, [idEstudio]);

  const migas = [{ label: 'Historial e informe', to: '/paciente/historial' }, { label: codigoEstudio(idEstudio) }];

  if (cargando) {
    return (<>
      <PageHeader title={`Estudio ${codigoEstudio(idEstudio)}`} breadcrumbs={migas} />
      <Card><Skeleton etiqueta="Cargando" /></Card>
    </>);
  }

  if (!estudio) {
    return (<>
      <PageHeader title={`Estudio ${codigoEstudio(idEstudio)}`} breadcrumbs={migas} volver={volver} />
      <Alert variant="danger">{error ?? 'No encontramos este estudio entre los tuyos.'}</Alert>
    </>);
  }

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title={`Estudio ${codigoEstudio(estudio.id_estudio)}`}
        description={`${estudio.patologias.join(', ') || 'Exoma clínico'} · Médico tratante: ${estudio.medico_tratante ?? '—'}`}
        breadcrumbs={migas}
        volver={volver}
        tag={<StatePill variant={estudio.informe_disponible ? 'success' : 'default'}>{etiquetaEstado(estudio.estado, estudio.habilitado)}</StatePill>}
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
            <div><BotonInforme estudio={estudio} size="md" onError={setError} /></div>
          </div>
        ) : (
          <p className="m-0 text-sm text-muted-foreground">Todavía no está listo. Te vamos a avisar cuando puedas descargarlo.</p>
        )}
      </Card>

      <Card>
        <SectionHeader title="Recorrido del estudio" />
        <LineaDeTiempoEstudio estado={estudio.estado} habilitado={estudio.habilitado} />
      </Card>
    </div>
  );
}

export function Historial() {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  const idEstudio = id ? parseInt(id, 10) : null;
  const [estudios, setEstudios] = useState<EstudioHistorial[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // El historial trae los estudios del Paciente, paginados (más reciente primero).
  useEffect(() => {
    let activo = true;
    resultadosService.historial(pagina)
      .then((resultado) => { if (activo) { setEstudios(resultado.items); setTotal(resultado.count); } })
      .catch((e) => { if (activo) setError(e instanceof Error ? e.message : 'No se pudo cargar el historial.'); })
      .finally(() => { if (activo) setCargando(false); });
    return () => { activo = false; };
  }, [pagina]);

  const cambiarPagina = (nuevaPagina: number) => {
    if (nuevaPagina === pagina) return;
    setCargando(true);
    setError(null);
    setPagina(nuevaPagina);
  };

  const volver = { to: '/paciente/historial', label: 'Volver al historial' };
  const otros = estudios.filter((e) => e.id_estudio !== idEstudio);

  if (!idEstudio) {
    return (
      <div className="flex flex-col gap-4">
        <PageHeader title="Historial e informe" description="Tus estudios y su informe cuando está listo. Elegí un estudio para ver en qué etapa está." />
        {error && <Alert variant="danger">{error}</Alert>}
        <Card className="p-0">
          {cargando && estudios.length === 0 ? (
            <div className="p-4"><Skeleton etiqueta="Cargando tus estudios" /></div>
          ) : (
            <Table<EstudioHistorial>
              columns={[
                { key: 'estudio', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id_estudio)}</span> },
                { key: 'patologias', header: 'Patologías', render: (e) => e.patologias.join(', ') || '—' },
                { key: 'medico', header: 'Médico tratante', render: (e) => e.medico_tratante ?? '—' },
                { key: 'estado', header: 'Estado', render: (e) => <StatePill variant={e.informe_disponible ? 'success' : 'default'}>{etiquetaEstado(e.estado, e.habilitado)}</StatePill> },
                {
                  key: 'informe', header: 'Informe', render: (e) => e.informe_disponible
                    ? <BotonInforme estudio={e} size="sm" onError={setError} />
                    : <span className="text-sm text-muted-foreground">En proceso</span>,
                },
              ]}
              data={estudios}
              keyExtractor={(e) => String(e.id_estudio)}
              onRowClick={(e) => navigate(`/paciente/historial/${e.id_estudio}`)}
              emptyMessage="Todavía no tenés estudios registrados"
            />
          )}
          <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando}
            unidad="estudios" onCambiar={cambiarPagina} />
        </Card>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <HistorialDetalle key={idEstudio} idEstudio={idEstudio} volver={volver} />

      {otros.length > 0 && (
        <Card className="p-0">
          <div className="px-4 pt-4"><SectionHeader title="Tus otros estudios" /></div>
          <Table<EstudioHistorial>
            columns={[
              { key: 'estudio', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id_estudio)}</span> },
              { key: 'patologias', header: 'Patologías', render: (e) => e.patologias.join(', ') || '—' },
              { key: 'estado', header: 'Estado', render: (e) => <StatePill>{etiquetaEstado(e.estado, e.habilitado)}</StatePill> },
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
