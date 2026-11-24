import type { ButtonHTMLAttributes } from 'react';
import { forwardRef } from 'react';

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'destructive' | 'link';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: 'sm' | 'md' | 'lg';
  block?: boolean;
  isLoading?: boolean;
}

const CLASE_VARIANTE: Record<ButtonVariant, string> = {
  primary: 'btn-primary',
  secondary: '',
  ghost: 'btn-ghost',
  destructive: 'btn-destructive',
  link: 'btn-link',
};

/** Botón del sistema (estilo shadcn sobre tokens.css). Mientras carga conserva su ancho y anuncia el estado. */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = 'secondary', size = 'md', block, isLoading, children, className = '', disabled, ...props }, ref) => {
    const clases = [
      'btn',
      CLASE_VARIANTE[variant],
      size === 'sm' ? 'btn-sm' : size === 'lg' ? 'btn-lg' : '',
      block ? 'btn-block' : '',
      className,
    ].filter(Boolean).join(' ');

    return (
      <button ref={ref} className={clases} disabled={disabled || isLoading} aria-busy={isLoading || undefined} {...props}>
        {isLoading && <span className="spinner" aria-hidden="true" />}
        {children}
      </button>
    );
  },
);

Button.displayName = 'Button';
