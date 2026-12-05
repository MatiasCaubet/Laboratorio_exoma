import { ChevronLeft, ChevronRight } from 'lucide-react';
import { Button } from './Button';

interface PaginadorProps {
  pagina: number;
  total: number;
  tamanio: number;
  cargando?: boolean;
  unidad: string;
  onCambiar: (pagina: number) => void;
}

/** Paginación de listados (patrón Pagination de shadcn/ui). Se oculta si todo entra en una página. */
export function Paginador({ pagina, total, tamanio, cargando = false, unidad, onCambiar }: PaginadorProps) {
  if (total <= tamanio) return null;
  const paginas = Math.max(1, Math.ceil(total / tamanio));
  return (
    <nav aria-label={`Paginación de ${unidad}`} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-sm">
      <span className="text-muted-foreground" aria-live="polite">
        Página {pagina} de {paginas} · {total} {unidad}
      </span>
      <div className="flex gap-2">
        <Button size="sm" disabled={pagina <= 1 || cargando} onClick={() => onCambiar(pagina - 1)} aria-label="Página anterior">
          <ChevronLeft aria-hidden="true" /> Anterior
        </Button>
        <Button size="sm" disabled={pagina >= paginas || cargando} onClick={() => onCambiar(pagina + 1)} aria-label="Página siguiente">
          Siguiente <ChevronRight aria-hidden="true" />
        </Button>
      </div>
    </nav>
  );
}
