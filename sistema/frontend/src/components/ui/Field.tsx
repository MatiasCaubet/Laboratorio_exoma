import { useId, type ReactNode } from 'react';

export interface FieldIds {
  id: string;
  describedBy: string | undefined;
  invalid: boolean;
}

interface FieldProps {
  label?: ReactNode;
  hint?: ReactNode;
  error?: ReactNode;
  required?: boolean;
  id?: string;
  className?: string;
  /** Recibe los ids para conectar el control con su etiqueta, ayuda y error (aria-describedby). */
  children: (ids: FieldIds) => ReactNode;
}

/** Etiqueta + control + ayuda + error, con la accesibilidad resuelta. Base de Input, Select y Textarea. */
export function Field({ label, hint, error, required, id, className = '', children }: FieldProps) {
  const generado = useId();
  const controlId = id || `campo${generado.replace(/:/g, '')}`;
  const hintId = hint ? `${controlId}-ayuda` : undefined;
  const errorId = error ? `${controlId}-error` : undefined;
  const describedBy = [errorId, hintId].filter(Boolean).join(' ') || undefined;

  return (
    <div className={`field ${className}`.trim()}>
      {label && (
        <label htmlFor={controlId} className="lbl">
          {label}
          {required && <span className="requerido" aria-hidden="true">*</span>}
        </label>
      )}
      {children({ id: controlId, describedBy, invalid: Boolean(error) })}
      {error && <p id={errorId} className="field-error" role="alert">{error}</p>}
      {hint && !error && <p id={hintId} className="field-hint">{hint}</p>}
    </div>
  );
}
