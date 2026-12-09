// Tareas del sistema (demo): en un entorno real corren solas o las dispara otro sistema; para la demo el
// Administrativo las ejecuta con un botón y ve el resultado. Cada botón se confirma (Nielsen N1, N3, N5; Mandel 1).
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarDays, ClipboardList, Landmark, Mail, Play, Receipt, Route, Truck } from 'lucide-react';
import { Alert, Button, Card, PageHeader, useConfirmar } from '@/components/ui';
import { useSimulacionesActivas } from '@/hooks/useSimulaciones';
import { avisarExito } from '@/lib/toast';
import { ApiError } from '@/services/api';
import { simulacionesService, type TareaSimulada } from '@/services/simulaciones';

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

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Tareas del sistema (demo)"
        description="Tareas que en funcionamiento normal corren solas. Para la demostración se ejecutan acá, una por vez." />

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
