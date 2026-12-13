import { forwardRef, type ChangeEvent, type ReactNode } from 'react';
import { Field } from './Field';
import {
  Select as SelectRaiz, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from './shadcn/select';
import { cn } from '@/lib/utils';

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

interface SelectProps {
  label?: string;
  options: SelectOption[];
  placeholder?: string;
  error?: string;
  helperText?: string;
  value?: string;
  defaultValue?: string;
  /** Se conserva la firma del `<select>` nativo: `e.target.value` trae la opción elegida. */
  onChange?: (e: ChangeEvent<HTMLSelectElement>) => void;
  /** Alternativa directa al `onChange` nativo. */
  onValueChange?: (value: string) => void;
  disabled?: boolean;
  required?: boolean;
  name?: string;
  id?: string;
  className?: string;
  'aria-label'?: string;
  children?: ReactNode;
}

// Radix Select no admite opciones con valor vacío: se traduce a un centinela interno.
const VACIO = '__vacio__';
const aInterno = (v: string | undefined) => (v === '' ? VACIO : v);
const aExterno = (v: string) => (v === VACIO ? '' : v);

/** Selector desplegable de shadcn/ui (Radix), accesible con teclado y lector de pantalla. Reemplaza al `<select>`. */
export const Select = forwardRef<HTMLButtonElement, SelectProps>(
  ({ label, options, placeholder, error, helperText, value, defaultValue, onChange, onValueChange, disabled,
    required, name, id, className, 'aria-label': ariaLabel }, ref) => {
    const hayVacia = options.some((o) => o.value === '');
    // Sin opción vacía explícita, el valor '' muestra el placeholder.
    const interno = value === undefined ? undefined : value === '' && !hayVacia ? '' : aInterno(value);
    const cambiar = (v: string) => {
      const externo = aExterno(v);
      onValueChange?.(externo);
      onChange?.({ target: { value: externo, name }, currentTarget: { value: externo, name } } as unknown as ChangeEvent<HTMLSelectElement>);
    };
    return (
      <Field label={label} hint={helperText} error={error} required={required} id={id}>
        {({ id: controlId, describedBy, invalid }) => (
          <SelectRaiz value={interno} defaultValue={aInterno(defaultValue)} onValueChange={cambiar} disabled={disabled}
            required={required} name={name}>
            <SelectTrigger ref={ref} id={controlId} aria-invalid={invalid || undefined} aria-describedby={describedBy}
              aria-label={ariaLabel} className={cn('h-10 w-full bg-[var(--color-input-bg)] cursor-pointer', className)}>
              <SelectValue placeholder={placeholder ?? 'Elegí una opción'} />
            </SelectTrigger>
            <SelectContent position="popper" className="max-h-72">
              {options.map((o) => (
                <SelectItem key={o.value || VACIO} value={aInterno(o.value) as string} disabled={o.disabled}
                  className="min-h-9 cursor-pointer">
                  {o.label}
                </SelectItem>
              ))}
            </SelectContent>
          </SelectRaiz>
        )}
      </Field>
    );
  },
);

Select.displayName = 'Select';
