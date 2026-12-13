import { useId, type ReactNode } from 'react';
import { Checkbox as CheckboxBase } from './shadcn/checkbox';
import { cn } from '@/lib/utils';

interface CheckboxProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label: ReactNode;
  description?: ReactNode;
  disabled?: boolean;
  id?: string;
  className?: string;
}

/** Casilla de shadcn/ui con su etiqueta clickeable (área táctil de todo el renglón). */
export function Checkbox({ checked, onChange, label, description, disabled, id, className }: CheckboxProps) {
  const generado = `cb${useId().replace(/:/g, '')}`;
  const controlId = id ?? generado;
  return (
    <div className={cn('flex items-start gap-3 py-1', className)}>
      <CheckboxBase id={controlId} checked={checked} onCheckedChange={(v) => onChange(v === true)} disabled={disabled}
        aria-describedby={description ? `${controlId}-desc` : undefined} className="mt-0.5 size-5 cursor-pointer" />
      <label htmlFor={controlId} className={cn('cursor-pointer text-sm leading-snug', disabled && 'cursor-not-allowed opacity-60')}>
        <span className="block">{label}</span>
        {description && <span id={`${controlId}-desc`} className="block text-muted-foreground">{description}</span>}
      </label>
    </div>
  );
}
