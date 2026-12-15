// Turno de extracción del Paciente (O30, V07): centros tercerizados, bloques de 15 minutos de lunes a viernes de 9 a
// 20 sin feriados. El mapa permite elegir el Centro (V07 paso 1, ESC-15). El calendario no deja elegir fines de semana
// ni feriados nacionales (calendario oficial); la reserva y la cancelación se confirman y se avisan; si el estudio no
// está habilitado se explica por qué y se ofrece ir al Presupuesto (Nielsen N5, N9; Mandel 1).
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download } from 'lucide-react';
import {
  Alert, Button, Card, DatePicker, EmptyState, PageHeader, SectionHeader, Select, Skeleton, StatePill, useConfirmar,
} from '@/components/ui';
import { MapaCentros } from '@/components/extracciones/MapaCentros';
import { extraccionesService, horaLocal, nombreCentro } from '@/services/extracciones';
import { avisarExito } from '@/lib/toast';
import { aIsoDia, codigoEstudio, esFinDeSemana, fechaHora, fechaLarga } from '@/lib/formato';
import { cn } from '@/lib/utils';
import { etiquetaEstado } from '@/lib/estados';
import type { CentroExtraccion, EstudioTurno, FeriadoTurno } from '@/types';

const DIAS_DE_AGENDA = 365;   // días hacia adelante en los que se buscan feriados para el calendario

// Primer día hábil desde hoy (el backend acepta franjas de hoy posteriores a la hora actual).
const primerDiaHabil = (feriados: Map<string, string>) => {
  const d = new Date();
  while (esFinDeSemana(d) || feriados.has(aIsoDia(d))) d.setDate(d.getDate() + 1);
  return aIsoDia(d);
};

function ReservaForm({ estudio, centros, feriados, alReservar }: {
  estudio: EstudioTurno; centros: CentroExtraccion[]; feriados: Map<string, string>; alReservar: () => Promise<void>;
}) {
  const confirmar = useConfirmar();
  const [idCentro, setIdCentro] = useState(centros[0]?.id_centro ?? 0);
  const [fecha, setFecha] = useState(() => primerDiaHabil(feriados));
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
          setError(null);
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

  const centro = centros.find((c) => c.id_centro === idCentro);
  const elegirCentro = useCallback((id: number) => { setIdCentro(id); setFranjas(null); }, []);
  const feriadoElegido = feriados.get(fecha);

  const reservar = async () => {
    const ok = await confirmar({
      titulo: '¿Confirmás el turno?',
      descripcion: `${fechaLarga(fecha)} a las ${horaLocal(franja)} en ${centro ? nombreCentro(centro) : 'el centro elegido'}. Si después no podés ir, podés cancelarlo sin penalidad.`,
      confirmar: 'Reservar turno',
    });
    if (!ok) return;
    setReservando(true);
    setError(null);
    try {
      await extraccionesService.reservar(estudio.id_estudio, idCentro, franja);
      avisarExito('Turno reservado', 'Descargá la orden de extracción y el consentimiento.');
      await alReservar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo reservar el turno.');
      setRecarga((n) => n + 1);          // p. ej. 409 por horario ocupado: se vuelven a pedir las franjas
    } finally {
      setReservando(false);
    }
  };

  if (centros.length === 0) {
    return <EmptyState titulo="Todavía no hay centros de extracción disponibles">Probá de nuevo más tarde.</EmptyState>;
  }

  return (
    <div className="flex flex-col gap-4">
      {error && <Alert variant="danger">{error}</Alert>}
      <MapaCentros centros={centros} seleccionado={idCentro} onElegir={elegirCentro} />
      <div className="grid gap-4 sm:grid-cols-2">
        <Select
          label="Centro de extracción"
          value={String(idCentro)}
          options={centros.map((c) => ({ value: String(c.id_centro), label: `${nombreCentro(c)} · ${c.provincia}` }))}
          onValueChange={(v) => elegirCentro(Number(v))}
        />
        <DatePicker
          label="Día"
          value={fecha}
          min={aIsoDia(new Date())}
          deshabilitar={(dia) => esFinDeSemana(dia) || feriados.has(aIsoDia(dia))}
          onChange={(v) => { setFecha(v); setFranjas(null); }}
          helperText="De lunes a viernes. Los feriados no tienen turnos."
          error={feriadoElegido ? `Es feriado: ${feriadoElegido}. Elegí otro día.` : undefined}
        />
      </div>
      <div className="flex flex-col gap-2">
        <span className="text-sm font-medium">Horarios libres (15 minutos)</span>
        {franjas === null ? (
          <Skeleton etiqueta="Buscando horarios libres" lineas={1} />
        ) : franjas.length === 0 ? (
          <p className="m-0 text-sm text-muted-foreground">No quedan horarios libres ese día (feriado o agenda completa). Probá con otro día.</p>
        ) : (
          <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Horarios libres">
            {franjas.map((f) => (
              <button key={f} type="button" role="radio" aria-checked={franja === f} onClick={() => setFranja(f)}
                className={cn('h-10 min-w-20 cursor-pointer rounded-md border border-input px-3 text-sm font-medium transition-colors outline-none',
                  'hover:bg-accent focus-visible:ring-[3px] focus-visible:ring-ring/30',
                  franja === f && 'border-primary bg-primary text-primary-foreground hover:bg-primary')}>
                {horaLocal(f)}
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="flex justify-end">
        <Button variant="primary" size="lg" disabled={!franja} isLoading={reservando} onClick={() => void reservar()}>
          Reservar turno
        </Button>
      </div>
    </div>
  );
}

export function Turno() {
  const confirmar = useConfirmar();
  const [estudios, setEstudios] = useState<EstudioTurno[]>([]);
  const [centros, setCentros] = useState<CentroExtraccion[]>([]);
  const [feriados, setFeriados] = useState<Map<string, string>>(new Map());
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [descargando, setDescargando] = useState<string | null>(null);

  const cargar = useCallback(() => {
    const hoy = new Date();
    const hasta = new Date(hoy);
    hasta.setDate(hasta.getDate() + DIAS_DE_AGENDA);
    // Si el calendario no responde, la pantalla sigue: el servidor igual rechaza los feriados al reservar.
    const pedidoFeriados = extraccionesService.feriados(aIsoDia(hoy), aIsoDia(hasta)).catch((): FeriadoTurno[] => []);
    return Promise.all([extraccionesService.misEstudios(), extraccionesService.centros(), pedidoFeriados])
      .then(([e, c, f]) => {
        setEstudios(e);
        setCentros(c);
        setFeriados(new Map(f.map((d) => [d.fecha, d.nombre])));
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar tus estudios.'))
      .finally(() => setCargando(false));
  }, []);

  useEffect(() => {
    void cargar();
  }, [cargar]);

  const cancelar = async (idTurno: number) => {
    const ok = await confirmar({
      titulo: '¿Cancelar el turno?',
      descripcion: 'No tiene penalidad y no cuenta como inasistencia. Después podés reservar otro.',
      confirmar: 'Cancelar turno',
      cancelar: 'Mantener turno',
      peligro: true,
    });
    if (!ok) return;
    setError(null);
    try {
      await extraccionesService.cancelar(idTurno);
      avisarExito('Turno cancelado', 'Podés reservar otro cuando quieras.');
      await cargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo cancelar el turno.');
    }
  };

  const descargar = (clave: string, fn: () => Promise<void>) => {
    setDescargando(clave);
    fn()
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo descargar el archivo.'))
      .finally(() => setDescargando(null));
  };

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title="Turno de extracción"
        description="Reservá en un centro de extracción. Turnos de 15 minutos, de lunes a viernes de 9 a 20, sin feriados."
      />

      {error && <Alert variant="danger">{error}</Alert>}

      {cargando ? <Card><Skeleton etiqueta="Cargando tus estudios" /></Card> : estudios.length === 0 ? (
        <Card><EmptyState titulo="Todavía no tenés estudios">Cuando tu médico registre un estudio, vas a poder sacar turno acá.</EmptyState></Card>
      ) : estudios.map((estudio) => {
        const turno = estudio.turno_activo;
        return (
          <Card key={estudio.id_estudio}>
            <SectionHeader title={`${codigoEstudio(estudio.id_estudio)} · ${estudio.patologias.join(', ') || 'Estudio'}`}
              tag={<StatePill>{etiquetaEstado(estudio.estado, estudio.habilitacion_economica)}</StatePill>} />

            {estudio.inasistencias > 0 && (
              <Alert variant={estudio.inasistencias > 5 ? 'danger' : 'warn'}>
                Faltaste a {estudio.inasistencias} turno{estudio.inasistencias === 1 ? '' : 's'}. Con más de 5 inasistencias el estudio
                vuelve a quedar pendiente de pago.
              </Alert>
            )}
            {estudio.remuestreo && (
              <Alert variant="warn">
                {estudio.motivo_remuestreo === 'inutilizable'
                  ? 'El laboratorio que hace la secuenciación informó que la muestra no se pudo usar para el análisis: reservá un nuevo turno, sin costo adicional.'
                  : 'La muestra no alcanzó el volumen necesario: reservá un nuevo turno, sin costo adicional.'}
              </Alert>
            )}

            {turno ? (
              <div className="flex flex-col gap-3">
                <p className="m-0 text-base">
                  <strong>Tu turno:</strong> {fechaHora(turno.fecha_hora)} · {turno.centro}
                </p>
                <div className="flex flex-wrap gap-2">
                  <Button isLoading={descargando === `orden-${turno.id_turno}`}
                    onClick={() => descargar(`orden-${turno.id_turno}`, () => extraccionesService.descargarOrden(turno.id_turno))}>
                    <Download aria-hidden="true" /> Orden de extracción (PDF)
                  </Button>
                  <Button isLoading={descargando === `cons-${turno.id_turno}`}
                    onClick={() => descargar(`cons-${turno.id_turno}`, () => extraccionesService.descargarConsentimiento(turno.id_turno))}>
                    <Download aria-hidden="true" /> Consentimiento (PDF)
                  </Button>
                  <Button variant="ghost" onClick={() => void cancelar(turno.id_turno)}>Cancelar turno</Button>
                </div>
                <p className="m-0 text-sm text-muted-foreground">
                  Imprimí el consentimiento, completalo y firmalo en papel. No hace falta preparación especial.
                </p>
              </div>
            ) : estudio.habilitado ? (
              <ReservaForm estudio={estudio} centros={centros} feriados={feriados} alReservar={cargar} />
            ) : (
              <Alert variant="info">
                {estudio.motivo} <Link to="/paciente/presupuesto">Ver presupuesto y pago</Link>
              </Alert>
            )}
          </Card>
        );
      })}
    </div>
  );
}
