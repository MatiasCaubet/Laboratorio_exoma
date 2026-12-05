import type { HTMLAttributes } from 'react';
import { cn } from '@/lib/utils';

type VarianteTag = 'api' | 'bd' | 'out' | 'src' | 'pend' | 'default' | 'urgent' | 'muted';

interface TagProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: VarianteTag;
}

// Colores de los tokens GenomIT (tokens.css): cambian con el tema oscuro y el de contraste alto.
const COLOR: Record<VarianteTag, string> = {
  default: 'bg-accent text-accent-foreground border-[var(--color-logo-stroke)]',
  api: 'bg-[var(--color-tag-api-bg)] text-[var(--color-tag-api-text)] border-[var(--color-tag-api-border)]',
  bd: 'bg-[var(--color-tag-bd-bg)] text-foreground border-[var(--color-tag-bd-border)]',
  out: 'bg-[var(--color-tag-out-bg)] text-[var(--color-tag-out-text)] border-[var(--color-tag-out-border)]',
  src: 'bg-[var(--color-tag-src-bg)] text-[var(--color-tag-src-text)] border-[var(--color-tag-src-border)]',
  pend: 'bg-[var(--color-tag-pend-bg)] text-[var(--color-tag-pend-text)] border-[var(--color-tag-pend-border)]',
  urgent: 'bg-[var(--color-tag-urgent-bg)] text-[var(--color-tag-urgent-text)] border-[var(--color-tag-urgent-border)]',
  muted: 'bg-[var(--color-tag-muted-bg)] text-[var(--color-tag-muted-text)] border-[var(--color-tag-muted-border)]',
};

/** Etiqueta (shadcn Badge con la paleta GenomIT): procedencia de un dato, marcas y avisos breves. */
export function Tag({ children, variant = 'default', className, ...props }: TagProps) {
  return (
    <span data-slot="badge"
      className={cn('inline-flex w-fit shrink-0 items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium whitespace-nowrap', COLOR[variant], className)}
      {...props}>
      {children}
    </span>
  );
}
