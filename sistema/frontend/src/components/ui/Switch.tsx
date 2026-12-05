import { useId, type ReactNode } from 'react';
import { Switch as SwitchBase } from './shadcn/switch';

interface SwitchProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label: ReactNode;
  description?: ReactNode;
  disabled?: boolean;
}

/** Interruptor de shadcn/ui (role="switch") con su etiqueta clickeable. */
export function Switch({ checked, onChange, label, description, disabled }: SwitchProps) {
  const id = `sw${useId().replace(/:/g, '')}`;
  return (
    <div className="flex items-start gap-3 py-1">
      <SwitchBase id={id} checked={checked} onCheckedChange={onChange} disabled={disabled}
        aria-describedby={description ? `${id}-desc` : undefined} className="mt-0.5 cursor-pointer" />
      <label htmlFor={id} className="cursor-pointer text-sm leading-snug">
        <span className="block font-medium">{label}</span>
        {description && <span id={`${id}-desc`} className="block text-muted-foreground">{description}</span>}
      </label>
    </div>
  );
}
