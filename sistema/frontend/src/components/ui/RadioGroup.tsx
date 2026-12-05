import { useId, type ReactNode } from 'react';
import { RadioGroup as RadioRaiz, RadioGroupItem } from './shadcn/radio-group';
import { cn } from '@/lib/utils';

interface OpcionRadio {
  value: string;
  label: ReactNode;
  description?: ReactNode;
  disabled?: boolean;
}

interface RadioGroupProps {
  value: string;
  onChange: (value: string) => void;
  options: OpcionRadio[];
  /** Nombre accesible del grupo. */
  ariaLabel: string;
  className?: string;
}

/** Opciones excluyentes con descripción (shadcn RadioGroup), cuando las opciones necesitan explicarse. */
export function RadioGroup({ value, onChange, options, ariaLabel, className }: RadioGroupProps) {
  const base = `rg${useId().replace(/:/g, '')}`;
  return (
    <RadioRaiz value={value} onValueChange={onChange} aria-label={ariaLabel} className={cn('gap-2', className)}>
      {options.map((o, i) => (
        <label key={o.value} htmlFor={`${base}-${i}`}
          className={cn('flex cursor-pointer items-start gap-3 rounded-lg border border-border p-3 text-sm transition-colors hover:bg-accent/50',
            value === o.value && 'border-primary bg-accent/60', o.disabled && 'cursor-not-allowed opacity-60')}>
          <RadioGroupItem id={`${base}-${i}`} value={o.value} disabled={o.disabled} className="mt-0.5" />
          <span>
            <span className="block font-medium">{o.label}</span>
            {o.description && <span className="block text-muted-foreground">{o.description}</span>}
          </span>
        </label>
      ))}
    </RadioRaiz>
  );
}
