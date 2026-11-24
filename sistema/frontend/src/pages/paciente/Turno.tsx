import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Card, SectionHeader, StatePill, Tag, Skeleton } from '@/components/ui';
import { extraccionesService, horaLocal } from '@/services/extracciones';
import { formatearFechaHora } from '@/services/logistica';
import { codigoEstudio } from '@/services/resultados';
import type { CentroExtraccion, EstudioTurno } from '@/types';

// Fecha local (no UTC): el backend acepta franjas de hoy posteriores a la hora actual.
const hoyLocal = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

function ReservaForm({ estudio, centros, alReservar }: {
  estudio: EstudioTurno; centros: CentroExtraccion[]; alReservar: () => Promise<void>;
}) {
  const [idCentro, setIdCentro] = useState(centros[0]?.id_centro ?? 0);
  const [fecha, setFecha] = useState(hoyLocal());
  const [recarga, setRecarga] = useState(0);
  const [franjas, setFranjas] = useState<string[] | null>(null);
  const [franja, setFranja] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [reservando, setReservando] = useState(false);

  useEffect(() => {
    if (!idCentro || !fecha) return;
    let vigente = true;
    extraccionesService.disponibilidad(idCentro, fecha)
      .then((libres) => {
        if (vigente) {
          setFranjas(libres);
          setFranja('');
        }
      })
      .catch((e) => {
        if (vigente) {
          setFranjas([]);
          setError(e instanceof Error ? e.message : 'No se pudo consultar la disponibilidad.');
        }
      });
    return () => {
      vigente = false;
    };
  }, [idCentro, fecha, recarga]);

  const reservar = async () => {
    setReservando(true);
    setError(null);
    try {
      await extraccionesService.reservar(estudio.id_estudio, idCentro, franja);
      await alReservar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo reservar el turno.');
      setRecarga((n) => n + 1);          // p. ej. 409 por horario ocupado: se vuelven a pedir las franjas
    } finally {
      setReservando(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      {error && <Alert variant="danger" role="alert">{error}</Alert>}
      <div className="grid-2">
        <label className="lbl">Centro de extracción
          <select className="in" value={idCentro} onChange={(e) => setIdCentro(Number(e.target.value))}>
            {centros.map((c) => <option key={c.id_centro} value={c.id_centro}>{c.ubicacion} · {c.provincia}</option>)}
          </select>
        </label>
        <label className="lbl">Día
          <input className="in" type="date" value={fecha} min={hoyLocal()} onChange={(e) => setFecha(e.target.value)} />
        </label>
      </div>
      <div>
        <span className="lbl">Franjas libres (15 minutos)</span>
        {centros.length === 0 ? <p style={{ color: 'var(--color-text-muted)' }}>No hay centros de extracción cargados (P-27).</p>
          : franjas === null ? <p aria-live="polite">Consultando…</p> : franjas.length === 0 ? (
          <p style={{ color: 'var(--color-text-muted)' }}>No hay franjas libres ese día (fin de semana, feriado o agenda completa).</p>
        ) : (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }} role="radiogroup" aria-label="Franjas libres">
            {franjas.map((f) => (
              <button key={f} type="button" role="radio" aria-checked={franja === f}
                className={`btn btn-sm ${franja === f ? 'btn-primary' : ''}`} onClick={() => setFranja(f)}>
                {horaLocal(f)}
              </button>
            ))}
          </div>
        )}
      </div>
      <Button variant="primary" type="button" disabled={!franja} isLoading={reservando} onClick={() => void reservar()}>
        Confirmar turno
      </Button>
    </div>
  );
}

export function Turno() {
  const [estudios, setEstudios] = useState<EstudioTurno[]>([]);
  const [centros, setCentros] = useState<CentroExtraccion[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  const cargar = useCallback(() =>
    Promise.all([extraccionesService.misEstudios(), extraccionesService.centros()])
      .then(([e, c]) => {
        setEstudios(e);
        setCentros(c);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar tus estudios.'))
      .finally(() => setCargando(false)), []);

  useEffect(() => {
    void cargar();
  }, [cargar]);

  const cancelar = async (idTurno: number) => {
    if (!window.confirm('¿Cancelar el turno? No tiene penalidad y no cuenta como inasistencia.')) return;
    setError(null);
    try {
      await extraccionesService.cancelar(idTurno);
      setAviso('Turno cancelado. Podés reservar otro.');
      await cargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo cancelar el turno.');
    }
  };

  const descargar = (fn: () => Promise<void>) => void fn().catch((e) => setError(e instanceof Error ? e.message : 'No se pudo descargar.'));

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Turno de extracción</h1>
        <p className="page-subtitle">Centros de extracción tercerizados. Bloques de 15 minutos, de lunes a viernes de 9 a 18, sin feriados.</p>
      </div>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}
      {aviso && <Alert variant="info" role="status">{aviso}</Alert>}

      {cargando ? <Card><Skeleton etiqueta="Cargando" /></Card> : estudios.length === 0 ? (
        <Card><p>No tenés estudios registrados.</p></Card>
      ) : estudios.map((estudio) => (
        <Card key={estudio.id_estudio}>
          <SectionHeader title={`${codigoEstudio(estudio.id_estudio)} · ${estudio.patologias.join(', ') || 'Estudio'}`}
            tag={<StatePill>{estudio.estado}</StatePill>} />

          {estudio.inasistencias > 0 && (
            <Alert variant={estudio.inasistencias > 5 ? 'danger' : 'warn'}>
              Inasistencias registradas: {estudio.inasistencias}. Con más de 5 el estudio vuelve a Por pagar.
            </Alert>
          )}
          {estudio.remuestreo && (
            <Alert variant="warn">La muestra no alcanzó el volumen requerido: reservá un nuevo turno, sin costo adicional.</Alert>
          )}

          {estudio.turno_activo ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <p style={{ margin: 0, fontSize: '0.9375rem' }}>
                <strong>Turno:</strong> {formatearFechaHora(estudio.turno_activo.fecha_hora)} · {estudio.turno_activo.centro}
              </p>
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <Button type="button" onClick={() => descargar(() => extraccionesService.descargarOrden(estudio.turno_activo!.id_turno))}>
                  Descargar orden de extracción (PDF)
                </Button>
                <Button type="button" onClick={() => descargar(() => extraccionesService.descargarConsentimiento(estudio.turno_activo!.id_turno))}>
                  Descargar consentimiento (PDF)
                </Button>
                <Button type="button" onClick={() => void cancelar(estudio.turno_activo!.id_turno)}>
                  Cancelar turno (sin penalidad)
                </Button>
              </div>
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', margin: 0 }}>
                El consentimiento se imprime, se completa y se firma en papel. No hace falta preparación especial.
              </p>
            </div>
          ) : estudio.habilitado ? (
            <ReservaForm estudio={estudio} centros={centros} alReservar={async () => {
              setAviso('Turno reservado. Descargá la orden de extracción.');
              await cargar();
            }} />
          ) : (
            <p style={{ color: 'var(--color-text-muted)', margin: 0 }}>{estudio.motivo}</p>
          )}
        </Card>
      ))}

      <div style={{ marginTop: '12px', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
        <Tag variant="pend">P-27</Tag> Mapa de centros: pendiente de las direcciones de los centros.
        <Tag variant="pend">P-10</Tag> Inasistencias: contador y reinicio a definir.
        <Tag variant="pend">P-29</Tag> Reserva por el tutor: pendiente.
      </div>
    </div>
  );
}
