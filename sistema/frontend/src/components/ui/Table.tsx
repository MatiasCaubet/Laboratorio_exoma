import type { KeyboardEvent, ReactNode } from 'react';
import { EmptyState } from './Estados';
import { cn } from '@/lib/utils';

interface Column<T> {
  key: string;
  header: string;
  render?: (item: T, index: number) => ReactNode;
  className?: string;
}

interface TableProps<T> {
  columns: Column<T>[];
  data: T[];
  keyExtractor: (item: T) => string;
  emptyMessage?: string;
  /** Acción del estado vacío (p. ej. un botón para crear el primero). */
  emptyAction?: ReactNode;
  className?: string;
  onRowClick?: (item: T) => void;
  /** Clave de la fila elegida, para marcarla (aria-selected). */
  selectedKey?: string | null;
  striped?: boolean;
}

/** Tabla de shadcn/ui. En pantallas angostas cada fila se apila como tarjeta con la etiqueta de cada dato. */
export function Table<T>({
  columns,
  data,
  keyExtractor,
  emptyMessage = 'No hay datos para mostrar',
  emptyAction,
  className,
  onRowClick,
  selectedKey,
}: TableProps<T>) {
  if (data.length === 0) {
    return <EmptyState titulo={emptyMessage} accion={emptyAction} />;
  }

  // Las filas con acción también se operan con teclado (Enter o espacio).
  const alTeclear = (item: T) => (e: KeyboardEvent<HTMLTableRowElement>) => {
    if (e.target !== e.currentTarget) return; // un botón o enlace dentro de la celda maneja su propia tecla
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onRowClick?.(item);
    }
  };

  return (
    <div data-slot="table-container" className={cn('tabla-apilable relative w-full overflow-x-auto', className)}>
      <table data-slot="table" className="w-full caption-bottom text-sm">
        <thead data-slot="table-header">
          <tr data-slot="table-row" className="border-b border-border">
            {columns.map((col) => (
              <th key={col.key} scope="col" data-slot="table-head"
                className={cn('h-10 bg-[var(--color-table-header-bg)] px-3 text-left align-middle font-medium whitespace-nowrap text-muted-foreground', col.className)}>
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody data-slot="table-body">
          {data.map((item, index) => {
            const clave = keyExtractor(item);
            const elegida = selectedKey != null && clave === selectedKey;
            return (
              <tr
                key={clave}
                data-slot="table-row"
                aria-selected={onRowClick ? elegida : undefined}
                className={cn('border-b border-[var(--color-divider)] transition-colors last:border-0',
                  onRowClick && 'cursor-pointer hover:bg-accent/60 focus-visible:bg-accent/60 outline-none',
                  elegida && 'bg-accent')}
                onClick={onRowClick ? () => onRowClick(item) : undefined}
                onKeyDown={onRowClick ? alTeclear(item) : undefined}
                tabIndex={onRowClick ? 0 : undefined}
              >
                {columns.map((col) => (
                  <td key={col.key} data-slot="table-cell" data-label={col.header}
                    className={cn('px-3 py-2.5 align-middle tabular-nums', col.className)}>
                    {col.render ? col.render(item, index) : String(item[col.key as keyof T] ?? '')}
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
