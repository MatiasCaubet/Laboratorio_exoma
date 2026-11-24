import type { ReactNode } from 'react';

interface SwitchProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label: ReactNode;
  description?: ReactNode;
  disabled?: boolean;
}

/** Interruptor accesible (role="switch"). La etiqueta es parte del botón, así todo el renglón es clickeable. */
export function Switch({ checked, onChange, label, description, disabled }: SwitchProps) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      className="switch"
      disabled={disabled}
      onClick={() => onChange(!checked)}
    >
      <span className="switch-pista" aria-hidden="true" />
      <span>
        <span style={{ display: 'block' }}>{label}</span>
        {description && <span className="field-hint" style={{ display: 'block' }}>{description}</span>}
      </span>
    </button>
  );
}
