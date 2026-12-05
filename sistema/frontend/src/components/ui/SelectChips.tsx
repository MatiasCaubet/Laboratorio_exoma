import { forwardRef, useImperativeHandle, useRef, useState } from 'react';
import { Check, ChevronsUpDown } from 'lucide-react';
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from './shadcn/command';
import { Popover, PopoverContent, PopoverTrigger } from './shadcn/popover';
import { Field } from './Field';
import { Chip } from './Chip';
import { CLASE_CAMPO } from './Input';
import { cn } from '@/lib/utils';

export interface SelectChipOption {
  value: string | number;
  label: string;
  disabled?: boolean;
}

interface SelectChipsProps {
  label?: string;
  error?: string;
  helperText?: string;
  options: SelectChipOption[];
  value: (string | number)[];
  onChange: (value: (string | number)[]) => void;
  required?: boolean;
  disabled?: boolean;
  placeholder?: string;
  /** Se conserva por compatibilidad: la lista ahora se despliega en un Popover con búsqueda. */
  maxHeight?: string;
}

interface SelectChipsRef {
  focus: () => void;
}

/** Selección múltiple con búsqueda (shadcn Popover + Command); lo elegido se muestra como chips que se pueden quitar.
 *  Reemplaza al `<select multiple>` nativo (skill exoma-ux-ui §2.2). */
export const SelectChips = forwardRef<SelectChipsRef, SelectChipsProps>(
  ({ label, error, helperText, options, value, onChange, required, disabled, placeholder = 'Elegí una o más opciones' }, ref) => {
    const [abierto, setAbierto] = useState(false);
    const disparador = useRef<HTMLButtonElement>(null);
    useImperativeHandle(ref, () => ({ focus: () => disparador.current?.focus() }));

    const alternar = (valor: string | number) =>
      onChange(value.includes(valor) ? value.filter((v) => v !== valor) : [...value, valor]);
    const elegidas = options.filter((o) => value.includes(o.value));

    return (
      <Field label={label} hint={helperText} error={error} required={required}>
        {({ id: controlId, describedBy, invalid }) => (
          <div className="flex flex-col gap-2">
            <Popover open={abierto} onOpenChange={setAbierto}>
              <PopoverTrigger asChild>
                <button ref={disparador} type="button" id={controlId} role="combobox" aria-expanded={abierto}
                  disabled={disabled} data-slot="input" aria-invalid={invalid || undefined} aria-describedby={describedBy}
                  className={cn(CLASE_CAMPO, 'h-10 cursor-pointer items-center justify-between gap-2 text-left text-muted-foreground')}>
                  <span className="truncate">
                    {elegidas.length ? `${elegidas.length} elegida${elegidas.length === 1 ? '' : 's'}` : placeholder}
                  </span>
                  <ChevronsUpDown className="size-4 shrink-0 opacity-60" aria-hidden="true" />
                </button>
              </PopoverTrigger>
              <PopoverContent className="w-(--radix-popover-trigger-width) min-w-64 p-0" align="start">
                <Command>
                  <CommandInput placeholder="Buscar…" />
                  <CommandList>
                    <CommandEmpty>No hay resultados.</CommandEmpty>
                    <CommandGroup>
                      {options.map((o) => {
                        const marcada = value.includes(o.value);
                        return (
                          <CommandItem key={o.value} value={`${o.label} ${o.value}`} disabled={o.disabled}
                            className="min-h-9 cursor-pointer" onSelect={() => alternar(o.value)}
                            aria-selected={marcada}>
                            <span className={cn('flex size-4 items-center justify-center rounded-sm border border-input',
                              marcada && 'border-primary bg-primary text-primary-foreground')} aria-hidden="true">
                              {marcada && <Check className="size-3" />}
                            </span>
                            {o.label}
                          </CommandItem>
                        );
                      })}
                    </CommandGroup>
                  </CommandList>
                </Command>
              </PopoverContent>
            </Popover>
            {elegidas.length > 0 && (
              <div className="flex flex-wrap gap-1.5" aria-label="Elegidas">
                {elegidas.map((o) => (
                  <Chip key={o.value} removable={!disabled} onRemove={() => alternar(o.value)} etiquetaQuitar={`Quitar ${o.label}`}>
                    {o.label}
                  </Chip>
                ))}
              </div>
            )}
          </div>
        )}
      </Field>
    );
  },
);

SelectChips.displayName = 'SelectChips';
