import { Button } from './Button';

interface PaginadorProps {
  pagina: number;
  total: number;
  tamanio: number;
  cargando?: boolean;
  unidad: string;
  onCambiar: (pagina: number) => void;
}

/** Controles Anterior/Siguiente para listados paginados del backend (PageNumberPagination). */
export function Paginador({ pagina, total, tamanio, cargando = false, unidad, onCambiar }: PaginadorProps) {
  if (total <= tamanio) return null;
  const paginas = Math.max(1, Math.ceil(total / tamanio));
  return (
    <div style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-sm)', padding: '10px 20px' }}>
      <Button size="sm" type="button" disabled={pagina <= 1 || cargando} onClick={() => onCambiar(pagina - 1)}>
        Anterior
      </Button>
      <span>Página {pagina} de {paginas} · {total} {unidad}</span>
      <Button size="sm" type="button" disabled={pagina >= paginas || cargando} onClick={() => onCambiar(pagina + 1)}>
        Siguiente
      </Button>
    </div>
  );
}
