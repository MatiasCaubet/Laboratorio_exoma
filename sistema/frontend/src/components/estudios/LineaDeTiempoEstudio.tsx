// Recorrido de un Estudio en lenguaje del Paciente: pasos cumplidos, el actual y los que faltan (Nielsen N1, N2).
// «Por pagar» y «Pendiente de autorización» son caminos alternativos (particular u obra social): se muestran como un
// solo paso para no sugerir que el estudio pasa por los dos.
import { Check } from 'lucide-react';
import { ESTADOS_ESTUDIO, ESTADOS_PREVIOS_AL_TURNO } from '@/lib/estados';
import { cn } from '@/lib/utils';

interface Paso { estados: string[]; titulo: string; detalle: string }

const PASOS: Paso[] = [
  { estados: ['Creado'], titulo: 'Estudio registrado', detalle: 'Tu médico registró el estudio.' },
  { estados: ['Por pagar', 'Pendiente de autorización'], titulo: 'Pago o cobertura', detalle: 'Pago particular o autorización de tu obra social.' },
  { estados: ['Turno sacado'], titulo: 'Turno de extracción', detalle: 'Tenés turno para la extracción de sangre.' },
  { estados: ['Listo para retirar'], titulo: 'Muestra extraída', detalle: 'La muestra espera el traslado al laboratorio.' },
  { estados: ['En viaje a la Facility de secuenciación'], titulo: 'Muestra en viaje', detalle: 'Viaja al laboratorio que hace la secuenciación.' },
  { estados: ['Siendo procesado en la Facility de secuenciación'], titulo: 'Secuenciación', detalle: 'El laboratorio está secuenciando tu muestra.' },
  { estados: ['Datos crudos recibidos desde la Facility de secuenciación'], titulo: 'Datos recibidos', detalle: 'Llegaron los datos de la secuenciación.' },
  { estados: ['En análisis de un bioinformático'], titulo: 'Análisis', detalle: 'Un especialista analiza los resultados.' },
  { estados: ['Informado'], titulo: 'Informe listo', detalle: 'Podés descargar tu informe y verlo con tu médico.' },
];

export function LineaDeTiempoEstudio({ estado, habilitado = false }: { estado: string; habilitado?: boolean }) {
  const indiceEstado = ESTADOS_ESTUDIO.indexOf(estado as (typeof ESTADOS_ESTUDIO)[number]);
  const esperaTurno = habilitado && ESTADOS_PREVIOS_AL_TURNO.includes(estado);
  const actual = esperaTurno
    ? PASOS.findIndex((p) => p.estados.includes('Turno sacado'))
    : PASOS.findIndex((p) => p.estados.includes(estado));
  return (
    <ol className="m-0 flex list-none flex-col p-0" aria-label="Recorrido del estudio">
      {PASOS.map((paso, i) => {
        const hecho = i < actual || (estado === 'Informado' && i === actual);
        const esActual = i === actual && estado !== 'Informado';
        return (
          <li key={paso.titulo} className="flex gap-3" aria-current={esActual ? 'step' : undefined}>
            <div className="flex flex-col items-center">
              <span className={cn('mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full border-2 text-xs',
                hecho && 'border-primary bg-primary text-primary-foreground',
                esActual && 'border-primary bg-accent text-accent-foreground ring-4 ring-accent',
                !hecho && !esActual && 'border-[var(--color-border-dark)] bg-card text-muted-foreground')}>
                {hecho ? <Check className="size-3.5" aria-hidden="true" /> : i + 1}
              </span>
              {i < PASOS.length - 1 && <span className={cn('my-1 w-0.5 flex-1 min-h-6', i < actual ? 'bg-primary' : 'bg-[var(--color-divider)]')} aria-hidden="true" />}
            </div>
            <div className={cn('pb-4', !hecho && !esActual && 'opacity-70')}>
              <div className={cn('text-sm font-medium', esActual && 'text-[var(--color-nav-active-text)]')}>
                {paso.titulo}
                {esActual && <span className="ml-2 rounded-full bg-accent px-2 py-0.5 text-xs">En curso</span>}
                <span className="sr-only">{hecho ? ' (completado)' : esActual ? '' : ' (pendiente)'}</span>
              </div>
              <div className="text-xs text-muted-foreground">{esperaTurno && esActual ? 'Ya podés reservar tu turno.' : paso.detalle}</div>
            </div>
          </li>
        );
      })}
      {indiceEstado < 0 && <li className="text-sm text-muted-foreground">Estado actual: {estado}</li>}
    </ol>
  );
}
