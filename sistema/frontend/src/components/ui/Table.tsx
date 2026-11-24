import type { KeyboardEvent, ReactNode } from 'react';
import { EmptyState } from './Estados';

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
  className?: string;
  onRowClick?: (item: T) => void;
  /** Clave de la fila elegida, para marcarla (aria-selected). */
  selectedKey?: string | null;
  striped?: boolean;
}

export function Table<T>({
  columns,
  data,
  keyExtractor,
  emptyMessage = 'No hay datos disponibles',
  className = '',
  onRowClick,
  selectedKey,
}: TableProps<T>) {
  if (data.length === 0) {
    return <EmptyState titulo={emptyMessage} />;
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
    <div className={`table-container ${className}`.trim()}>
      <table>
        <thead>
          <tr>
            {columns.map((col) => (
              <th key={col.key} scope="col" className={col.className}>
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((item, index) => {
            const clave = keyExtractor(item);
            const elegida = selectedKey != null && clave === selectedKey;
            const clases = [onRowClick ? 'fila-accion' : '', elegida ? 'fila-seleccionada' : ''].filter(Boolean).join(' ');
            return (
              <tr
                key={clave}
                className={clases || undefined}
                onClick={onRowClick ? () => onRowClick(item) : undefined}
                onKeyDown={onRowClick ? alTeclear(item) : undefined}
                tabIndex={onRowClick ? 0 : undefined}
              >
                {columns.map((col) => (
                  <td key={col.key} className={col.className}>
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
