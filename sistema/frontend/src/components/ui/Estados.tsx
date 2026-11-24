import type { ReactNode } from 'react';

/** Marcador de carga con la forma del contenido; reemplaza los «Cargando…» sueltos. */
export function Skeleton({ lineas = 3, etiqueta = 'Cargando' }: { lineas?: number; etiqueta?: string }) {
  return (
    <div role="status" aria-live="polite">
      <span className="sr-only">{etiqueta}…</span>
      {Array.from({ length: lineas }, (_, i) => (
        <span key={i} className="skeleton" style={{ width: `${92 - ((i * 17) % 40)}%` }} aria-hidden="true" />
      ))}
    </div>
  );
}

/** Estado vacío: qué pasa y, si corresponde, qué se puede hacer. */
export function EmptyState({ titulo, children, accion }: { titulo: string; children?: ReactNode; accion?: ReactNode }) {
  return (
    <div className="vacio">
      <span className="vacio-titulo">{titulo}</span>
      {children && <span>{children}</span>}
      {accion}
    </div>
  );
}
