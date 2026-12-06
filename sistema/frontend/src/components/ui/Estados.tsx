import type { ReactNode } from 'react';
import { Inbox } from 'lucide-react';
import { Skeleton as SkeletonBase } from './shadcn/skeleton';

/** Marcador de carga con la forma del contenido; reemplaza los «Cargando…» sueltos. */
export function Skeleton({ lineas = 3, etiqueta = 'Cargando' }: { lineas?: number; etiqueta?: string }) {
  return (
    <div role="status" aria-live="polite" className="flex flex-col gap-2 py-2">
      <span className="sr-only">{etiqueta}…</span>
      {Array.from({ length: lineas }, (_, i) => (
        <SkeletonBase key={i} className="h-4 bg-[var(--color-divider)]" style={{ width: `${92 - ((i * 17) % 40)}%` }} aria-hidden="true" />
      ))}
    </div>
  );
}

/** Estado vacío: qué pasa y, si corresponde, qué se puede hacer. */
export function EmptyState({ titulo, children, accion }: { titulo: string; children?: ReactNode; accion?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-2 px-4 py-8 text-center text-sm text-muted-foreground">
      <Inbox className="size-8 text-[var(--color-border-dark)]" aria-hidden="true" />
      <span className="font-medium text-foreground">{titulo}</span>
      {children && <span className="max-w-prose">{children}</span>}
      {accion && <div className="mt-1">{accion}</div>}
    </div>
  );
}
