import type { InputHTMLAttributes, TextareaHTMLAttributes } from 'react';
import { forwardRef } from 'react';
import { Field } from './Field';
import { cn } from '@/lib/utils';

/** Clases de los campos de texto (shadcn/ui), con 40 px de alto para uso táctil. */
export const CLASE_CAMPO =
  'flex w-full min-w-0 rounded-md border border-input bg-[var(--color-input-bg)] px-3 text-base text-foreground shadow-xs ' +
  'transition-[color,box-shadow] outline-none placeholder:text-muted-foreground ' +
  'focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/30 ' +
  'aria-invalid:border-destructive aria-invalid:ring-destructive/20 ' +
  'disabled:cursor-not-allowed disabled:opacity-60 read-only:bg-muted md:text-sm';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, helperText, className, id, required, ...props }, ref) => (
    <Field label={label} hint={helperText} error={error} required={required} id={id}>
      {({ id: controlId, describedBy, invalid }) => (
        <input
          ref={ref}
          id={controlId}
          data-slot="input"
          className={cn(CLASE_CAMPO, 'h-10 py-1', className)}
          required={required}
          aria-invalid={invalid || undefined}
          aria-describedby={describedBy}
          {...props}
        />
      )}
    </Field>
  ),
);

Input.displayName = 'Input';

interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
  helperText?: string;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ label, error, helperText, className, id, required, rows = 3, ...props }, ref) => (
    <Field label={label} hint={helperText} error={error} required={required} id={id}>
      {({ id: controlId, describedBy, invalid }) => (
        <textarea
          ref={ref}
          id={controlId}
          rows={rows}
          data-slot="textarea"
          className={cn(CLASE_CAMPO, 'min-h-20 py-2', className)}
          required={required}
          aria-invalid={invalid || undefined}
          aria-describedby={describedBy}
          {...props}
        />
      )}
    </Field>
  ),
);

Textarea.displayName = 'Textarea';
