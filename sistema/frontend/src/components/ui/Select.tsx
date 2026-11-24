import { ReactNode, SelectHTMLAttributes, forwardRef } from 'react';
import { Field } from './Field';

interface SelectOption {
  value: string;
  label: string;
}

interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, 'children'> {
  label?: string;
  options: SelectOption[];
  placeholder?: string;
  error?: string;
  helperText?: string;
  children?: ReactNode;
}

export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  ({ label, options, placeholder, error, helperText, className = '', id, required, ...props }, ref) => (
    <Field label={label} hint={helperText} error={error} required={required} id={id}>
      {({ id: controlId, describedBy, invalid }) => (
        <select
          ref={ref}
          id={controlId}
          className={`in ${className}`.trim()}
          required={required}
          aria-invalid={invalid || undefined}
          aria-describedby={describedBy}
          {...props}
        >
          {placeholder && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      )}
    </Field>
  ),
);

Select.displayName = 'Select';
