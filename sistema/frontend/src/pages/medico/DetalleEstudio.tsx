// Detalle de un Estudio del Médico tratante: nombre del Paciente en lugar de su número interno, fechas en es-AR,
// migas y vuelta al listado arriba (Nielsen N2, N3, N6; Mandel 2). Con el Estudio informado, el médico que lo
// solicitó descarga el informe en PDF (D-26); el resultado de la descarga se avisa con un toast (N1, N9). El médico
// que dio de alta al paciente puede reenviarle las credenciales iniciales mientras no haya ingresado.
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Download, KeyRound, Users } from 'lucide-react';
import { Alert, Button, Card, Chip, PageHeader, SectionHeader, Skeleton, StatePill, Tag, useConfirmar } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import { useAuth } from '@/hooks/useAuth';
import { pacientesService } from '@/services/pacientes';
import { resultadosService } from '@/services/resultados';
import { avisarError, avisarExito } from '@/lib/toast';
import { codigoEstudio, fechaHora } from '@/lib/formato';
import { nombrePaciente } from '@/lib/personas';
import type { EstudioOut, PacienteResumen } from '@/types';

function Dato({ etiqueta, children }: { etiqueta: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <dt className="text-xs text-muted-foreground">{etiqueta}</dt>
      <dd className="m-0 text-sm">{children}</dd>
    </div>
  );
}

const MIGAS_BASE = [{ label: 'Estudios de mis pacientes', to: '/medico/estudios' }];

export function DetalleEstudio() {
  const { id } = useParams<{ id: string }>();
  const idEstudio = id ? parseInt(id, 10) : 0;
  const { user } = useAuth();
  const { obtenerEstudio, loading, error } = useEstudios();
  const [estudio, setEstudio] = useState<EstudioOut | null>(null);
  const [paciente, setPaciente] = useState<PacienteResumen | null>(null);
  const [consultado, setConsultado] = useState(false);
  const [descargando, setDescargando] = useState(false);
  const [reenviando, setReenviando] = useState(false);
  const confirmar = useConfirmar();

  useEffect(() => {
    if (!idEstudio) return;
    obtenerEstudio(idEstudio)
      .then((data) => {
        if (data) {
          setEstudio(data);
          pacientesService.obtener(data.id_paciente).then(setPaciente).catch(() => setPaciente(null));
        }
      })
      .finally(() => setConsultado(true));
  }, [obtenerEstudio, idEstudio]);

  const codigo = codigoEstudio(idEstudio);
  const volver = { to: '/medico/estudios', label: 'Volver a Estudios de mis pacientes' };

  if (loading || (!consultado && !estudio)) {
    return (
      <>
        <PageHeader title={`Estudio ${codigo}`} breadcrumbs={[...MIGAS_BASE, { label: codigo }]} />
        <Card><Skeleton etiqueta="Cargando el estudio" lineas={6} /></Card>
      </>
    );
  }

  if (!estudio) {
    return (
      <>
        <PageHeader title={`Estudio ${codigo}`} breadcrumbs={[...MIGAS_BASE, { label: codigo }]} volver={volver} />
        <Alert variant="danger">
          {error ?? 'No encontramos este estudio entre los tuyos.'} Revisá el número o volvé al listado.
        </Alert>
      </>
    );
  }

  const esSolicitante = estudio.id_usuario === user?.id_usuario;
  const medico = esSolicitante ? user.nombre_completo : 'Otro médico tratante';
  const informado = estudio.estado === 'Informado';

  // Reenvío de las credenciales iniciales (plan-reenvio-credenciales.md): solo el Médico que dio de alta al Paciente
  // y antes de su primer acceso. Genera una contraseña nueva; la anterior deja de servir.
  const reenviarCredenciales = async () => {
    if (!paciente) return;
    const ok = await confirmar({
      titulo: '¿Reenviar las credenciales iniciales?',
      descripcion: `Se genera una contraseña nueva para ${nombrePaciente(paciente)} y se envía a su correo (y al del padre, madre o tutor si es menor). La contraseña anterior deja de servir.`,
      confirmar: 'Reenviar credenciales',
    });
    if (!ok) return;
    setReenviando(true);
    try {
      const r = await pacientesService.reenviarCredenciales(paciente.id_paciente);
      if (r.enviado) avisarExito(r.mensaje);
      else avisarError(r.mensaje);
    } catch (e) {
      avisarError('No se pudieron reenviar las credenciales.', e instanceof Error ? e.message : undefined);
    } finally {
      setReenviando(false);
    }
  };

  const descargarInforme = async () => {
    setDescargando(true);
    try {
      await resultadosService.descargarInforme(estudio.id_estudio);
      avisarExito(`Informe de ${codigo} descargado.`);
    } catch (e) {
      avisarError('No se pudo descargar el informe.', e instanceof Error ? e.message : undefined);
    } finally {
      setDescargando(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title={`Estudio ${codigo}`}
        description={`Paciente: ${nombrePaciente(paciente)}`}
        breadcrumbs={[...MIGAS_BASE, { label: codigo }]}
        volver={volver}
        tag={<StatePill variant={informado ? 'success' : 'default'}>{estudio.estado}</StatePill>}
      />

      {informado && (
        <Card>
          <SectionHeader title="Informe" />
          {esSolicitante ? (
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="m-0 text-sm text-muted-foreground">El bioinformático emitió el informe individual de este estudio.</p>
              <Button variant="primary" isLoading={descargando} onClick={() => void descargarInforme()}>
                <Download aria-hidden="true" /> Descargar informe
              </Button>
            </div>
          ) : (
            <p className="m-0 text-sm text-muted-foreground">El informe lo descarga el médico que solicitó el estudio.</p>
          )}
        </Card>
      )}

      <Card>
        <SectionHeader title="Información general" />
        <dl className="m-0 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <Dato etiqueta="Paciente">
            <span className="block">{nombrePaciente(paciente)}</span>
            {paciente?.dni && <span className="block text-xs text-muted-foreground">DNI {paciente.dni}</span>}
            <Link to={`/medico/pacientes/${estudio.id_paciente}/familia`} className="mt-1 inline-flex items-center gap-1 text-sm">
              <Users className="size-3.5" aria-hidden="true" /> Información familiar y familiograma
            </Link>
            {paciente?.alta_propia && paciente.credenciales_reenviables && (
              <Button size="sm" variant="ghost" className="mt-1 self-start" isLoading={reenviando}
                onClick={() => void reenviarCredenciales()}
                title="El paciente todavía no ingresó por primera vez.">
                <KeyRound aria-hidden="true" /> Reenviar credenciales
              </Button>
            )}
          </Dato>
          <Dato etiqueta="Médico solicitante">{medico}</Dato>
          <Dato etiqueta="Modalidad económica">{estudio.modalidad_economica || 'Sin elegir todavía'}</Dato>
          <Dato etiqueta="Creado">{fechaHora(estudio.fecha_creacion)}</Dato>
          <Dato etiqueta="Última actualización">{fechaHora(estudio.fecha_actualizacion)}</Dato>
        </dl>
      </Card>

      <Card>
        <SectionHeader title="Patologías incluidas" />
        {estudio.patologias.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {estudio.patologias.map((p) => <Chip key={p}>{p}</Chip>)}
          </div>
        ) : (
          <p className="m-0 text-sm text-muted-foreground">Sin patologías asociadas.</p>
        )}
      </Card>

      <Card>
        <SectionHeader title="Genes y hallazgos secundarios" />
        <dl className="m-0 grid gap-4 sm:grid-cols-3">
          <Dato etiqueta="Genes analizados">{estudio.cantidad_genes}</Dato>
          <Dato etiqueta="Genes adicionales">
            {estudio.genes_adicionales.length > 0
              ? `${estudio.genes_adicionales.length} agregados por ${estudio.id_usuario === user?.id_usuario ? 'vos' : 'el médico solicitante'}`
              : 'Ninguno'}
          </Dato>
          <Dato etiqueta="Hallazgos secundarios">
            {estudio.solicita_hallazgos_secundarios
              ? <Tag variant="api">Solicitados (conjunto completo)</Tag>
              : <Tag variant="muted">No solicitados</Tag>}
          </Dato>
        </dl>
      </Card>
    </div>
  );
}
