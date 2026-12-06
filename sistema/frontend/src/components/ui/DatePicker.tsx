import { useState } from 'react';
import { CalendarDays } from 'lucide-react';
import { es } from 'react-day-picker/locale';
import { Calendar } from './shadcn/calendar';
import { Popover, PopoverContent, PopoverTrigger } from './shadcn/popover';
import { Field } from './Field';
import { CLASE_CAMPO } from './Input';
import { aIsoDia, deIsoDia, fecha } from '@/lib/formato';
import { cn } from '@/lib/utils';

interface DatePickerProps {
  label?: string;
  /** Fecha elegida como 'aaaa-mm-dd' ('' sin fecha), igual que el `<input type="date">` que reemplaza. */
  value: string;
  onChange: (value: string) => void;
  /** Límites como 'aaaa-mm-dd'. */
  min?: string;
  max?: string;
  /** Días que no se pueden elegir (p. ej. fines de semana y feriados). */
  deshabilitar?: (dia: Date) => boolean;
  placeholder?: string;
  error?: string;
  helperText?: string;
  required?: boolean;
  disabled?: boolean;
  id?: string;
  className?: string;
  'aria-label'?: string;
  /** Muestra selectores de mes y año (fechas lejanas, como la de nacimiento). */
  seleccionAnio?: boolean;
}

/** Selector de fecha de shadcn/ui (Calendar en español dentro de un Popover). Reemplaza al `<input type="date">`. */
export function DatePicker({
  label, value, onChange, min, max, deshabilitar, placeholder = 'Elegí una fecha', error, helperText, required,
  disabled, id, className, 'aria-label': ariaLabel, seleccionAnio = false,
}: DatePickerProps) {
  const [abierto, setAbierto] = useState(false);
  const elegida = deIsoDia(value);
  const desde = deIsoDia(min);
  const hasta = deIsoDia(max);
  const fueraDeRango = (dia: Date) => Boolean((desde && dia < desde) || (hasta && dia > hasta) || deshabilitar?.(dia));

  return (
    <Field label={label} hint={helperText} error={error} required={required} id={id}>
      {({ id: controlId, describedBy, invalid }) => (
        <Popover open={abierto} onOpenChange={setAbierto}>
          <PopoverTrigger asChild>
            <button type="button" id={controlId} disabled={disabled} data-slot="input"
              aria-invalid={invalid || undefined} aria-describedby={describedBy} aria-label={ariaLabel}
              aria-haspopup="dialog"
              className={cn(CLASE_CAMPO, 'h-10 cursor-pointer items-center justify-between gap-2 text-left', !elegida && 'text-muted-foreground', className)}>
              <span>{elegida ? fecha(elegida) : placeholder}</span>
              <CalendarDays className="size-4 opacity-70" aria-hidden="true" />
            </button>
          </PopoverTrigger>
          <PopoverContent className="w-auto p-0" align="start">
            <Calendar
              mode="single"
              locale={es}
              selected={elegida}
              defaultMonth={elegida ?? desde}
              onSelect={(dia) => {
                onChange(dia ? aIsoDia(dia) : '');
                setAbierto(false);
              }}
              disabled={fueraDeRango}
              captionLayout={seleccionAnio ? 'dropdown' : 'label'}
              startMonth={desde ?? (seleccionAnio ? new Date(1900, 0) : undefined)}
              endMonth={hasta ?? (seleccionAnio ? new Date(new Date().getFullYear() + 1, 11) : undefined)}
              autoFocus
            />
          </PopoverContent>
        </Popover>
      )}
    </Field>
  );
}
