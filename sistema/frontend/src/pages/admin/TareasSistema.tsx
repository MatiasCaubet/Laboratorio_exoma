// Tareas del sistema: en un entorno real corren solas o las dispara otro sistema; para la demo el
// Administrativo las ejecuta con un botón y ve el resultado. Cada botón se confirma (Nielsen N1, N3, N5; Mandel 1).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarDays, ClipboardList, Landmark, Mail, Play, Receipt, Route, Truck, Clock, CheckCircle, AlertCircle, Loader2 } from 'lucide-react';
import { Alert, Button, Card, PageHeader, useConfirmar } from '@/components/ui';
import { useSimulacionesActivas } from '@/hooks/useSimulaciones';
import { avisarExito } from '@/lib/toast';
import { ApiError } from '@/services/api';
import { simulacionesService, type TareaSimulada } from '@/services/simulaciones';
import { logisticaService } from '@/services/logistica';
import type { SchedulerEstadoOut, SchedulerJobOut } from '@/types';

const TAREAS: { tarea: TareaSimulada; titulo: string; detalle: string; icono: typeof Play }[] = [
  { tarea: 'inasistencias', titulo: 'Registrar inasistencias', icono: ClipboardList,
    detalle: 'Marca como inasistencia los turnos que ya pasaron sin muestra. Con más de 5, el estudio vuelve a Por pagar.' },
  { tarea: 'retiros-fedex', titulo: 'Consultar retiros de FedEx', icono: Truck,
    detalle: 'Pregunta a FedEx por los retiros programados; los lotes retirados pasan a «Muestra en viaje».' },
  { tarea: 'autorizaciones-ministerio', titulo: 'Reintentar autorizaciones del Ministerio', icono: Landmark,
    detalle: 'Vuelve a pedir la autorización de los lotes listos para enviar que todavía no la tienen.' },
  { tarea: 'plazos-vencidos', titulo: 'Avisar plazos de pago vencidos', icono: Receipt,
    detalle: 'Avisa por correo a los pacientes cuyo plazo para pagar venció y todavía no recibieron el aviso.' },
  { tarea: 'avisos', titulo: 'Reintentar avisos fallidos', icono: Mail,
    detalle: 'Vuelve a enviar los avisos por correo que no se pudieron enviar. Las credenciales iniciales que fallaron las reenvía el médico desde el detalle del estudio del paciente.' },
  { tarea: 'feriados', titulo: 'Actualizar feriados', icono: CalendarDays,
    detalle: 'Descarga el calendario oficial de feriados de este año y el próximo.' },
  ];

const mensajeDe = (e: unknown) => (e instanceof ApiError ? e.detail : e instanceof Error ? e.message : 'No se pudo ejecutar la tarea.');

export function TareasSistema() {
  const activas = useSimulacionesActivas();
  const confirmar = useConfirmar();
  const [ejecutando, setEjecutando] = useState<string | null>(null);
  const [resultados, setResultados] = useState<Record<string, { ok: boolean; texto: string }>>({});
  const [schedulerEstado, setSchedulerEstado] = useState<SchedulerEstadoOut | null>(null);
  const [cargandoScheduler, setCargandoScheduler] = useState(true);

  const cargarEstadoScheduler = async () => {
    try {
      const estado = await logisticaService.obtenerEstadoScheduler();
      setSchedulerEstado(estado);
    } catch {
      // Ignorar errores silenciosamente
    } finally {
      setCargandoScheduler(false);
    }
  };

  useEffect(() => {
    cargarEstadoScheduler();
    // Actualizar cada 30 segundos
    const intervalo = setInterval(cargarEstadoScheduler, 30000);
    return () => clearInterval(intervalo);
  }, []);

  const correr = async (clave: string, titulo: string, operacion: () => Promise<{ mensaje: string }>) => {
    setEjecutando(clave);
    try {
      const { mensaje } = await operacion();
      setResultados((r) => ({ ...r, [clave]: { ok: true, texto: mensaje } }));
      avisarExito(`${titulo}: listo.`);
    } catch (e) {
      setResultados((r) => ({ ...r, [clave]: { ok: false, texto: mensajeDe(e) } }));
    } finally {
      setEjecutando(null);
    }
  };

  const ejecutar = async (tarea: TareaSimulada, titulo: string, detalle: string) => {
    const ok = await confirmar({ titulo: `¿${titulo}?`, descripcion: detalle, confirmar: 'Ejecutar' });
    if (ok) void correr(tarea, titulo, () => simulacionesService.ejecutar(tarea));
  };

  const resultado = (clave: string) => resultados[clave] && (
    <Alert variant={resultados[clave].ok ? 'success' : 'danger'} role="status">{resultados[clave].texto}</Alert>
  );

  const formatearFechaHora = (fechaISO: string | null) => {
    if (!fechaISO) return '—';
    const fecha = new Date(fechaISO);
    return fecha.toLocaleString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  };

  const obtenerIconoEstado = (job: SchedulerJobOut) => {
    if (!job.next_run_time) return <AlertCircle className="size-5 text-muted-foreground" />;
    const ahora = new Date();
    const proxima = new Date(job.next_run_time);
    const diffMin = (proxima.getTime() - ahora.getTime()) / (1000 * 60);
    if (diffMin < 0) return <AlertCircle className="size-5 text-destructive" />;
    if (diffMin < 5) return <Loader2 className="size-5 text-primary animate-spin" />;
    return <CheckCircle className="size-5 text-green-600" />;
  }

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Tareas del sistema"
        description="Tareas de mantenimiento y polling automático. El Administrativo puede ejecutarlas manualmente o monitorear el polling automático." />

      {!activas && <Alert variant="info">Las tareas de demostración no están activadas en este servidor.</Alert>}

      {/* Estado del Scheduler (Polling FedEx) */}
      <Card className="flex flex-col gap-3">
        <div className="flex items-start gap-3">
          <Clock className="mt-0.5 size-5 shrink-0 text-primary" aria-hidden="true" />
          <div className="flex flex-col gap-1">
            <h2 className="m-0 text-base font-semibold">Polling automático de FedEx (D-24)</h2>
            <p className="m-0 text-sm text-muted-foreground">
              Consulta periódica del estado de retiros FedEx. Avanza lotes a «En viaje a la Facility» cuando FedEx informa RETIRADO.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium">
              {schedulerEstado?.activo ? (
                <>
                  <CheckCircle className="size-4 text-green-600" />
                  <span className="text-green-700 font-medium">Activo</span>
                </>
              ) : (
                <>
                  <AlertCircle className="size-4 text-destructive" />
                  <span className="text-red-700 font-medium">Inactivo</span>
                </>
              )}
            </span>
            </div>
            {schedulerEstado?.proximo_fedex && (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Clock className="size-4" />
                <span>Próxima consulta: {formatearFechaHora(schedulerEstado.proximo_fedex)}</span>
              </div>
            )}
            {cargandoScheduler && <Loader2 className="size-4 text-muted-foreground animate-spin" />}
          </div>

          <div className="flex flex-wrap gap-2">
            {schedulerEstado?.jobs.map((job) => (
              <div key={job.id} className="flex items-center gap-2 rounded-lg border p-2 text-xs bg-muted">
                <span className="font-mono">{job.name}</span>
                {obtenerIconoEstado(job)}
                <span className="text-muted-foreground">
                  Próxima: {job.next_run_time ? formatearFechaHora(job.next_run_time) : '—'}
                </span>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap gap-2">
            <Button variant="primary" className="self-start" onClick={() => cargarEstadoScheduler()} disabled={cargandoScheduler} isLoading={cargandoScheduler}>
              <Loader2 className="size-4 animate-spin" /> Actualizar
            </Button>
          </div>
        </Card>

      {!activas && <Alert variant="info">Las tareas de demostración no están activadas en este servidor.</Alert>}

      <div className="grid gap-3 md:grid-cols-2">
        {TAREAS.map(({ tarea, titulo, detalle, icono: Icono }) => (
          <Card key={tarea} className="flex flex-col gap-3">
            <div className="flex items-start gap-3">
              <Icono className="mt-0.5 size-5 shrink-0 text-primary" aria-hidden="true" />
              <div className="flex flex-col gap-1">
                <h2 className="m-0 text-base font-semibold">{titulo}</h2>
                <p className="m-0 text-sm text-muted-foreground">{detalle}</p>
              </div>
            </div>
            {resultado(tarea)}
            <Button variant="primary" className="self-start" disabled={!activas || ejecutando !== null}
              isLoading={ejecutando === tarea} onClick={() => void ejecutar(tarea, titulo, detalle)}>
              <Play aria-hidden="true" /> Ejecutar
            </Button>
          </Card>
        ))}

        <Card className="flex flex-col gap-3">
          <div className="flex items-start gap-3">
            <Route className="mt-0.5 size-5 shrink-0 text-primary" aria-hidden="true" />
            <div className="flex flex-col gap-1">
              <h2 className="m-0 text-base font-semibold">Órdenes del día</h2>
              <p className="m-0 text-sm text-muted-foreground">
                Las órdenes del próximo día hábil se arman, revisan y ajustan en su propia pantalla.
              </p>
            </div>
          </div>
          <Link to="/admin/ordenes-del-dia" className="self-start text-sm font-medium">Ir a Órdenes del día</Link>
        </Card>
      </div>
    </div>
  );
}