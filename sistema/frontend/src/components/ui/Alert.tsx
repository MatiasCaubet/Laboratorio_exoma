import type { HTMLAttributes } from 'react';
import { CircleAlert, CircleCheck, Info, TriangleAlert } from 'lucide-react';
import { cn } from '@/lib/utils';

type VarianteAlert = 'info' | 'warn' | 'danger' | 'success';

interface AlertProps extends HTMLAttributes<HTMLDivElement> {
  variant?: VarianteAlert;
}

const ESTILO: Record<VarianteAlert, string> = {
  info: 'bg-[var(--color-info-bg)] border-[var(--color-info-border)] text-[var(--color-info-text)]',
  warn: 'bg-[var(--color-warn-bg)] border-[var(--color-warn-border)] text-[var(--color-warn-text)]',
  danger: 'bg-[var(--color-danger-bg)] border-[var(--color-danger-border)] text-[var(--color-danger-text)]',
  success: 'bg-[var(--color-success-bg)] border-[var(--color-success-border)] text-[var(--color-success-text)]',
};
const ICONO = { info: Info, warn: TriangleAlert, danger: CircleAlert, success: CircleCheck };

/** Mensaje en línea (shadcn Alert con la paleta GenomIT). Los errores se anuncian de inmediato; el resto, sin interrumpir. */
export function Alert({ children, variant = 'info', className, role, ...props }: AlertProps) {
  const rol = role ?? (variant === 'danger' ? 'alert' : 'status');
  const Icono = ICONO[variant];
  return (
    <div data-slot="alert" role={rol}
      className={cn('my-2 flex items-start gap-3 rounded-lg border px-4 py-3 text-sm', ESTILO[variant], className)} {...props}>
      <Icono className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1 [&_a]:font-medium [&_a]:underline">{children}</div>
    </div>
  );
}
