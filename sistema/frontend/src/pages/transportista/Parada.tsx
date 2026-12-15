import { useEffect, useState } from 'react';
// Parada de la Orden del día: el Transportista marca las Muestras que recoge y confirma la recogida (V10, ESC-19).
import { useNavigate, useParams } from 'react-router-dom';
import { Alert, Button, Card, Checkbox, PageHeader, SectionHeader, Skeleton, useConfirmar } from '@/components/ui';
import { avisarExito } from '@/lib/toast';
import { ApiError } from '@/services/api';
import { codigoMuestra, logisticaService } from '@/services/logistica';
import type { ParadaOrden } from '@/types';

export function Parada() {
  const { paradaId } = useParams();
  const idCentro = Number(paradaId);
  const navigate = useNavigate();
  const confirmar = useConfirmar();
  const [parada, setParada] = useState<ParadaOrden | null>(null);
  const [seleccion, setSeleccion] = useState<number[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [registrando, setRegistrando] = useState(false);

  useEffect(() => {
    logisticaService.ordenDelDia()
      .then((orden) => {
        const encontrada = orden.paradas.find((p) => p.id_centro === idCentro) ?? null;
        setParada(encontrada);
        setSeleccion(encontrada?.muestras_para_retirar ?? []);
      })
      .catch((e) => {
        // Sin Orden del día en curso (404): no es una falla; se muestra el mensaje informativo de abajo.
        if (e instanceof ApiError && e.status === 404) return;
        setError(e instanceof Error ? e.message : 'No se pudo cargar la parada.');
      })
      .finally(() => setCargando(false));
  }, [idCentro]);

  const alternar = (id: number) =>
    setSeleccion((actual) => (actual.includes(id) ? actual.filter((x) => x !== id) : [...actual, id]));

  const registrar = async () => {
    const ok = await confirmar({
      titulo: `¿Registrar la recogida de ${seleccion.length} muestra${seleccion.length === 1 ? '' : 's'}?`,
      descripcion: 'Quedan a tu cargo, en transporte al laboratorio central. Las que no marcaste siguen listas para retirar.',
      confirmar: 'Registrar recogida',
    });
    if (!ok) return;
    setRegistrando(true);
    setError(null);
    try {
      await logisticaService.registrarRecogida(idCentro, seleccion);
      avisarExito('Recogida registrada', `${seleccion.length} muestra${seleccion.length === 1 ? '' : 's'} en transporte.`);
      navigate('/transportista/recorrido');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo registrar la recogida.');
    } finally {
      setRegistrando(false);
    }
  };

  const migas = [{ label: 'Recorrido', to: '/transportista/recorrido' }, { label: parada ? `Parada ${parada.posicion}` : 'Parada' }];
  const volver = { to: '/transportista/recorrido', label: 'Volver al recorrido' };

  if (cargando) return <><PageHeader title="Parada" breadcrumbs={migas} /><Card><Skeleton etiqueta="Cargando la parada" /></Card></>;
  if (!parada) {
    return (
      <>
        <PageHeader title="Parada" breadcrumbs={migas} volver={volver} />
        {error ? <Alert variant="danger">{error}</Alert> : <Alert variant="info">Esta parada no está en tu Orden del día en curso.</Alert>}
      </>
    );
  }

  const todas = parada.muestras_para_retirar;
  return (
    <div className="flex flex-col gap-4">
      <PageHeader title={`Parada ${parada.posicion}`} description={parada.centro} breadcrumbs={migas} volver={volver} />

      {error && <Alert variant="danger">{error}</Alert>}

      <Card>
        <SectionHeader title="Muestras listas para retirar"
          actions={todas.length > 1 ? (
            <Button size="sm" variant="ghost" onClick={() => setSeleccion(seleccion.length === todas.length ? [] : todas)}>
              {seleccion.length === todas.length ? 'Desmarcar todas' : 'Marcar todas'}
            </Button>
          ) : undefined} />
        {todas.length === 0 ? (
          <p className="m-0 text-sm text-muted-foreground">No hay muestras para retirar en este centro.</p>
        ) : (
          <fieldset className="m-0 flex flex-col gap-1 border-0 p-0">
            <legend className="mb-2 text-sm text-muted-foreground">Marcá las muestras que recogés</legend>
            {todas.map((id) => (
              <Checkbox key={id} checked={seleccion.includes(id)} onChange={() => alternar(id)}
                label={<span className="font-mono text-base">{codigoMuestra(id)}</span>} className="min-h-11 items-center" />
            ))}
          </fieldset>
        )}
        <Button variant="primary" size="lg" block isLoading={registrando} disabled={seleccion.length === 0}
          onClick={() => void registrar()} className="mt-4">
          Registrar recogida ({seleccion.length})
        </Button>
      </Card>
    </div>
  );
}
