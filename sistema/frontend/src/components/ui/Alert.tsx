import type { HTMLAttributes } from 'react';

interface AlertProps extends HTMLAttributes<HTMLDivElement> {
  variant?: 'info' | 'warn' | 'danger' | 'success';
}

export function Alert({ children, variant = 'info', className = '', role, ...props }: AlertProps) {
  // Los errores se anuncian de inmediato; el resto, sin interrumpir.
  const rol = role ?? (variant === 'danger' ? 'alert' : 'status');
  return (
    <div className={`alert alert-${variant} ${className}`.trim()} role={rol} {...props}>
      {children}
    </div>
  );
}
