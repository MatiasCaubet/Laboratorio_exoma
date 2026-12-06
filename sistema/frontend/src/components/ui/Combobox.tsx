import { useState, type ReactNode } from 'react';
import { Check, ChevronsUpDown } from 'lucide-react';
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from './shadcn/command';
import { Popover, PopoverContent, PopoverTrigger } from './shadcn/popover';
import { Field } from './Field';
import { CLASE_CAMPO } from './Input';
import { cn } from '@/lib/utils';

export interface OpcionCombobox {
  value: string;
  label: string;
  /** Texto secundario (p. ej. DNI), que también se usa para buscar. */
  detalle?: string;
  disabled?: boolean;
}

interface ComboboxProps {
  label?: string;
  options: OpcionCombobox[];
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  buscarPlaceholder?: string;
  vacio?: ReactNode;
  /** Búsqueda en el servidor: si se pasa, el filtrado local se desactiva. */
  onBuscar?: (texto: string) => void;
  cargando?: boolean;
  error?: string;
  helperText?: string;
  required?: boolean;
  disabled?: boolean;
  id?: string;
  className?: string;
}

/** Selector con búsqueda (shadcn Combobox: Popover + Command). Para listas largas: pacientes, médicos, estudios. */
export function Combobox({
  label, options, value, onChange, placeholder = 'Elegí una opción', buscarPlaceholder = 'Buscar…',
  vacio = 'No hay resultados.', onBuscar, cargando, error, helperText, required, disabled, id, className,
}: ComboboxProps) {
  const [abierto, setAbierto] = useState(false);
  const elegida = options.find((o) => o.value === value);

  return (
    <Field label={label} hint={helperText} error={error} required={required} id={id}>
      {({ id: controlId, describedBy, invalid }) => (
        <Popover open={abierto} onOpenChange={setAbierto}>
          <PopoverTrigger asChild>
            <button type="button" id={controlId} role="combobox" aria-expanded={abierto} disabled={disabled}
              data-slot="input" aria-invalid={invalid || undefined} aria-describedby={describedBy}
              className={cn(CLASE_CAMPO, 'h-10 cursor-pointer items-center justify-between gap-2 text-left', !elegida && 'text-muted-foreground', className)}>
              <span className="truncate">
                {elegida ? (
                  <>
                    {elegida.label}
                    {elegida.detalle && <span className="ml-2 text-muted-foreground">{elegida.detalle}</span>}
                  </>
                ) : placeholder}
              </span>
              <ChevronsUpDown className="size-4 shrink-0 opacity-60" aria-hidden="true" />
            </button>
          </PopoverTrigger>
          <PopoverContent className="w-(--radix-popover-trigger-width) min-w-64 p-0" align="start">
            <Command shouldFilter={!onBuscar}>
              <CommandInput placeholder={buscarPlaceholder} onValueChange={onBuscar} />
              <CommandList>
                <CommandEmpty>{cargando ? 'Buscando…' : vacio}</CommandEmpty>
                <CommandGroup>
                  {options.map((o) => (
                    <CommandItem key={o.value} value={`${o.label} ${o.detalle ?? ''} ${o.value}`} disabled={o.disabled}
                      className="min-h-9 cursor-pointer"
                      onSelect={() => {
                        onChange(o.value === value ? '' : o.value);
                        setAbierto(false);
                      }}>
                      <Check className={cn('size-4', o.value === value ? 'opacity-100' : 'opacity-0')} aria-hidden="true" />
                      <span>{o.label}</span>
                      {o.detalle && <span className="ml-auto text-xs text-muted-foreground">{o.detalle}</span>}
                    </CommandItem>
                  ))}
                </CommandGroup>
              </CommandList>
            </Command>
          </PopoverContent>
        </Popover>
      )}
    </Field>
  );
}
