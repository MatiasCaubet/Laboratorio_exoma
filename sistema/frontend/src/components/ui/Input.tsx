import type { InputHTMLAttributes, TextareaHTMLAttributes } from 'react';
import { forwardRef } from 'react';
import { Field } from './Field';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, helperText, className = '', id, required, ...props }, ref) => (
    <Field label={label} hint={helperText} error={error} required={required} id={id}>
      {({ id: controlId, describedBy, invalid }) => (
        <input
          ref={ref}
          id={controlId}
          className={`in ${className}`.trim()}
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
  ({ label, error, helperText, className = '', id, required, rows = 3, ...props }, ref) => (
    <Field label={label} hint={helperText} error={error} required={required} id={id}>
      {({ id: controlId, describedBy, invalid }) => (
        <textarea
          ref={ref}
          id={controlId}
          rows={rows}
          className={`in ${className}`.trim()}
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
