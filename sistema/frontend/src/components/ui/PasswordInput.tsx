import type { InputHTMLAttributes } from 'react';
import { forwardRef, useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';
import { Field } from './Field';
import { CLASE_CAMPO } from './Input';
import { cn } from '@/lib/utils';

interface PasswordInputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label?: string;
  error?: string;
  helperText?: string;
  showToggle?: boolean; // por defecto true
}

/** Campo de contraseña con botón para mostrarla u ocultarla (skill exoma-ux-ui §2.1). */
export const PasswordInput = forwardRef<HTMLInputElement, PasswordInputProps>(
  ({ label, error, helperText, showToggle = true, className, id, required, ...props }, ref) => {
    const [visible, setVisible] = useState(false);

    return (
      <Field label={label} hint={helperText} error={error} required={required} id={id}>
        {({ id: controlId, describedBy, invalid }) => (
          <div className="relative">
            <input
              ref={ref}
              id={controlId}
              type={visible ? 'text' : 'password'}
              data-slot="input"
              className={cn(CLASE_CAMPO, 'h-10 py-1', showToggle && 'pr-11', className)}
              required={required}
              aria-invalid={invalid || undefined}
              aria-describedby={describedBy}
              {...props}
            />
            {showToggle && (
              <button
                type="button"
                data-slot="button"
                className="absolute inset-y-0 right-0 flex w-10 items-center justify-center rounded-r-md text-muted-foreground hover:text-foreground focus-visible:ring-[3px] focus-visible:ring-ring/30 outline-none"
                onClick={() => setVisible((v) => !v)}
                aria-label={visible ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                aria-pressed={visible}
              >
                {visible ? <EyeOff className="size-4" aria-hidden="true" /> : <Eye className="size-4" aria-hidden="true" />}
              </button>
            )}
          </div>
        )}
      </Field>
    );
  },
);

PasswordInput.displayName = 'PasswordInput';
