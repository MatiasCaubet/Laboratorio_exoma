import type { HTMLAttributes } from 'react';
import { X } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ChipProps extends HTMLAttributes<HTMLSpanElement> {
  onRemove?: () => void;
  removable?: boolean;
  /** Texto del botón de quitar para lectores de pantalla (p. ej. «Quitar hepatomegalia»). */
  etiquetaQuitar?: string;
}

/** Valor elegido (síntoma, gen, especialidad) con botón opcional para quitarlo. */
export function Chip({ children, className, onRemove, removable = false, etiquetaQuitar, ...props }: ChipProps) {
  return (
    <span data-slot="badge"
      className={cn('inline-flex items-center gap-1 rounded-full border border-border bg-[var(--color-chip-bg)] py-1 pl-3 text-sm text-[var(--color-chip-text)]',
        removable && onRemove ? 'pr-1' : 'pr-3', className)}
      {...props}>
      {children}
      {removable && onRemove && (
        <button type="button" onClick={onRemove} aria-label={etiquetaQuitar ?? 'Quitar'}
          className="inline-flex size-6 cursor-pointer items-center justify-center rounded-full hover:bg-black/10 focus-visible:ring-[3px] focus-visible:ring-ring/30 outline-none">
          <X className="size-3.5" aria-hidden="true" />
        </button>
      )}
    </span>
  );
}
