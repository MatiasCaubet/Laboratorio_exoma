import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Alert, Button, StatePill, Tag, Skeleton } from '@/components/ui';
import { ApiError } from '@/services/api';
import { logisticaService } from '@/services/logistica';
import type { Llegada, OrdenDelDia } from '@/types';

function estadoParada(muestras: number, recogidas: number) {
  if (muestras === 0 && recogidas > 0) return 'Recogida';
  if (muestras > 0) return 'Pendiente';
  return 'Sin muestras';
}

export function Recorrido() {
  const [orden, setOrden] = useState<OrdenDelDia | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [registrando, setRegistrando] = useState(false);
  const [llegada, setLlegada] = useState<Llegada | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const cargar = useCallback(() =>
    logisticaService.ordenDelDia()
      .then(setOrden)
      .catch((e) => {
        // Sin Orden del día hoy (404) es una situación normal, no un error.
        if (e instanceof ApiError && e.status === 404) {
          setOrden(null);
          return;
        }
        setError(e instanceof Error ? e.message : 'No se pudo cargar la Orden del día.');
      })
      .finally(() => setCargando(false)), []);

  useEffect(() => {
    void cargar();
  }, [cargar]);

  const registrarLlegada = async () => {
    setRegistrando(true);
    setError(null);
    setInfo(null);
    try {
      setLlegada(await logisticaService.registrarLlegada());
      await cargar();
    } catch (e) {
      // 409: no hay Muestras en transporte; se informa sin tratarlo como falla.
      if (e instanceof ApiError && e.status === 409) {
        setInfo(e.message);
        return;
      }
      setError(e instanceof Error ? e.message : 'No se pudo registrar la llegada.');
    } finally {
      setRegistrando(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      <header style={{ padding: '16px', background: 'var(--color-header)', color: '#FFFFFF', display: 'flex', flexDirection: 'column', gap: '4px', borderRadius: '8px' }}>
        <span style={{ fontWeight: 600, fontSize: '0.9375rem' }}>Orden del día</span>
        <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-light)' }}>
          {orden ? new Date(`${orden.fecha}T00:00:00`).toLocaleDateString('es-AR') : 'Hoy'} · orden fijo de paradas
        </span>
      </header>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}
      {info && <Alert variant="info" role="status">{info}</Alert>}
      {llegada && (
        <Alert variant="info" role="status">
          Llegada registrada: {llegada.recibidas.length} muestras recibidas en el laboratorio central.
          Los Sample sets se arman automáticamente.
        </Alert>
      )}

      {cargando ? (
        <Skeleton etiqueta="Cargando" />
      ) : !orden ? (
        <>
          <Alert variant="info" role="status">No tenés una Orden del día para hoy.</Alert>
          {/* La llegada no exige Orden del día: puede haber Muestras en transporte de un día anterior. */}
          <div className="stop" style={{ border: '1px solid var(--color-border)', flexDirection: 'column', alignItems: 'stretch', gap: '8px' }}>
            <span style={{ fontWeight: 600, fontSize: 'var(--text-md)' }}>Laboratorio central · La Plata</span>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>
              Si tenés Muestras en transporte de un día anterior, registrá su llegada.
            </span>
            <Button variant="primary" type="button" isLoading={registrando} onClick={() => void registrarLlegada()}>
              Registrar llegada al laboratorio central
            </Button>
          </div>
        </>
      ) : (
        <>
          {orden.paradas.map((parada) => {
            const estado = estadoParada(parada.muestras_para_retirar.length, parada.recogidas);
            return (
              <Link key={parada.id_centro} to={`/transportista/recorrido/${parada.id_centro}`} className="stop"
                style={{ border: estado === 'Pendiente' ? '2px solid var(--color-primary)' : '1px solid var(--color-border)' }}>
                <span className={`num ${estado === 'Recogida' ? 'done' : estado === 'Pendiente' ? 'current' : ''}`}>
                  {estado === 'Recogida' ? '✓' : parada.posicion}
                </span>
                <span style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '2px' }}>
                  <span style={{ fontWeight: 600, fontSize: 'var(--text-md)' }}>{parada.centro}</span>
                  <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>
                    {parada.muestras_para_retirar.length} listas para retirar · {parada.recogidas} recogidas hoy
                  </span>
                </span>
                <StatePill variant={estado === 'Recogida' ? 'success' : estado === 'Pendiente' ? 'default' : 'muted'}>
                  {estado}
                </StatePill>
              </Link>
            );
          })}

          <div className="stop" style={{ border: '1px solid var(--color-border)', flexDirection: 'column', alignItems: 'stretch', gap: '8px' }}>
            <span style={{ fontWeight: 600, fontSize: 'var(--text-md)' }}>Laboratorio central · La Plata</span>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>
              {orden.en_transporte} muestras en transporte. Se entregan todas juntas.
            </span>
            <Button variant="primary" type="button" isLoading={registrando} disabled={orden.en_transporte === 0}
              onClick={() => void registrarLlegada()}>
              Registrar llegada al laboratorio central
            </Button>
          </div>
        </>
      )}

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', alignItems: 'center' }}>
        <Tag variant="pend">P-26</Tag> Quién arma la Orden del día: pendiente.
        <Tag variant="pend">P-11</Tag> Optimización del recorrido y mapa: deseable.
      </div>
    </div>
  );
}
