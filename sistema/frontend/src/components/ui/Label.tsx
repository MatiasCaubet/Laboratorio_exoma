import type { LabelHTMLAttributes } from 'react';
import { forwardRef } from 'react';

interface LabelProps extends LabelHTMLAttributes<HTMLLabelElement> {
  children: React.ReactNode;
}

export const Label = forwardRef<HTMLLabelElement, LabelProps>(
  ({ children, className = '', ...props }, ref) => {
    return (
      <label ref={ref} className={`lbl ${className}`.trim()} {...props}>
        {children}
      </label>
    );
  }
);

Label.displayName = 'Label';