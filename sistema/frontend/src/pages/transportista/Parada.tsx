import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Alert, Button, Card, Tag, Skeleton } from '@/components/ui';
import { ApiError } from '@/services/api';
import { codigoMuestra, logisticaService } from '@/services/logistica';
import type { ParadaOrden } from '@/types';

export function Parada() {
  const { paradaId } = useParams();
  const idCentro = Number(paradaId);
  const navigate = useNavigate();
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
        // Sin Orden del día hoy (404): no es una falla; se muestra el mensaje informativo de abajo.
        if (e instanceof ApiError && e.status === 404) return;
        setError(e instanceof Error ? e.message : 'No se pudo cargar la parada.');
      })
      .finally(() => setCargando(false));
  }, [idCentro]);

  const alternar = (id: number) =>
    setSeleccion((actual) => (actual.includes(id) ? actual.filter((x) => x !== id) : [...actual, id]));

  const registrar = async () => {
    setRegistrando(true);
    setError(null);
    try {
      await logisticaService.registrarRecogida(idCentro, seleccion);
      navigate('/transportista/recorrido');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo registrar la recogida.');
    } finally {
      setRegistrando(false);
    }
  };

  if (cargando) return <Skeleton etiqueta="Cargando" />;
  if (!parada) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
        {error && <Alert variant="danger" role="alert">{error}</Alert>}
        <p>Esta parada no está en tu Orden del día de hoy.</p>
        <Link to="/transportista/recorrido">Volver al recorrido</Link>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      <Link to="/transportista/recorrido" style={{ fontSize: 'var(--text-sm)' }}>← Volver al recorrido</Link>
      <h1 style={{ margin: 0, fontSize: 'var(--text-xl)' }}>Parada {parada.posicion} · {parada.centro}</h1>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}

      <Card>
        <h2 className="sec" style={{ marginBottom: '8px' }}>Muestras listas para retirar</h2>
        {parada.muestras_para_retirar.length === 0 ? (
          <p style={{ color: 'var(--color-text-muted)' }}>No hay muestras para retirar en este centro.</p>
        ) : (
          <fieldset style={{ border: 0, padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <legend style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>Marcá las muestras que recogés</legend>
            {parada.muestras_para_retirar.map((id) => (
              <label key={id} style={{ display: 'flex', gap: '10px', alignItems: 'center', fontSize: '0.9375rem', minHeight: '44px' }}>
                <input type="checkbox" checked={seleccion.includes(id)} onChange={() => alternar(id)} />
                {codigoMuestra(id)}
              </label>
            ))}
          </fieldset>
        )}
        <Button variant="primary" type="button" isLoading={registrando} disabled={seleccion.length === 0}
          onClick={() => void registrar()} style={{ marginTop: '12px', width: '100%' }}>
          Registrar recogida ({seleccion.length})
        </Button>
        <p style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
          Las muestras no marcadas siguen listas para retirar.
        </p>
      </Card>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', alignItems: 'center' }}>
        <Tag variant="pend">P-02</Tag> Volumen de la muestra: lo registra un actor pendiente de definir.
      </div>
    </div>
  );
}
