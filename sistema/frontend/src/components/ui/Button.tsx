import type { ButtonHTMLAttributes } from 'react';
import { forwardRef } from 'react';
import { Loader2 } from 'lucide-react';
import { buttonVariants } from './shadcn/button';
import { cn } from '@/lib/utils';

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'destructive' | 'link';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: 'sm' | 'md' | 'lg';
  block?: boolean;
  isLoading?: boolean;
}

const VARIANTE = {
  primary: 'default',
  secondary: 'outline',
  ghost: 'ghost',
  destructive: 'destructive',
  link: 'link',
} as const;

// Alturas táctiles: 36 px en tablas (sm), 40 px por defecto y 44 px en acciones principales (lg).
const TAMANIO = { sm: 'h-9 px-3', md: 'h-10 px-4', lg: 'h-11 px-6 text-base' } as const;

/** Botón del sistema (shadcn/ui con la paleta GenomIT). Mientras carga conserva su ancho y anuncia el estado. */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = 'secondary', size = 'md', block, isLoading, children, className, disabled, ...props }, ref) => (
    <button
      ref={ref}
      data-slot="button"
      className={cn(buttonVariants({ variant: VARIANTE[variant] }), TAMANIO[size], 'cursor-pointer', block && 'w-full', className)}
      disabled={disabled || isLoading}
      aria-busy={isLoading || undefined}
      {...props}
    >
      {isLoading && <Loader2 className="animate-spin" aria-hidden="true" />}
      {children}
    </button>
  ),
);

Button.displayName = 'Button';
