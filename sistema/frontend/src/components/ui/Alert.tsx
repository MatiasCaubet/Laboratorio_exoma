import type { HTMLAttributes } from 'react';

interface AlertProps extends HTMLAttributes<HTMLDivElement> {
  variant?: 'info' | 'warn' | 'danger';
}

export function Alert({ children, variant = 'info', className = '', ...props }: AlertProps) {
  const variantClasses = {
    info: 'alert alert-info',
    warn: 'alert alert-warn',
    danger: 'alert alert-danger',
  };

  return (
    <div className={`${variantClasses[variant]} ${className}`.trim()} {...props}>
      {children}
    </div>
  );
}