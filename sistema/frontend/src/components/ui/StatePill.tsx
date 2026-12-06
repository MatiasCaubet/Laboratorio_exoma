import type { HTMLAttributes } from 'react';
import { cn } from '@/lib/utils';

type VariantePill = 'default' | 'muted' | 'success' | 'urgent';

interface StatePillProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: VariantePill;
}

const COLOR: Record<VariantePill, string> = {
  default: 'bg-[var(--color-state-pill-bg)] text-[var(--color-state-pill-text)]',
  muted: 'bg-[var(--color-state-pill-muted-bg)] text-[var(--color-state-pill-muted-text)]',
  success: 'bg-[var(--color-success-bg)] text-[var(--color-success-text)] border border-[var(--color-success-border)]',
  urgent: 'bg-[var(--color-urgent-bg)] text-[var(--color-urgent-text)]',
};

/** Estado de una entidad (Estudio, Muestra, lote), como badge redondeado de shadcn/ui. */
export function StatePill({ children, variant = 'default', className, ...props }: StatePillProps) {
  return (
    <span data-slot="badge"
      className={cn('inline-flex w-fit shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap', COLOR[variant], className)}
      {...props}>
      {children}
    </span>
  );
}
