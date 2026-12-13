import type { ReactNode } from 'react';

/** Dato de solo lectura como texto (no como campo deshabilitado que parece editable). Va dentro de un `<dl>`. */
export function DatoLectura({ etiqueta, children }: { etiqueta: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-0.5">
      <dt className="text-xs text-muted-foreground">{etiqueta}</dt>
      <dd className="m-0 text-sm text-foreground">{children}</dd>
    </div>
  );
}
