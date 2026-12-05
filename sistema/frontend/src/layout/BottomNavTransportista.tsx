import { NavLink } from 'react-router-dom';
import { Bell, History, MapPinned, UserRound } from 'lucide-react';
import { cn } from '@/lib/utils';

// En el celular, el Recorrido es el inicio del Transportista; se suman Avisos para no depender del menú lateral.
const BOTTOM_NAV_ITEMS = [
  { label: 'Recorrido', path: '/transportista/recorrido', icono: MapPinned },
  { label: 'Historial', path: '/transportista/historial', icono: History },
  { label: 'Avisos', path: '/avisos', icono: Bell },
  { label: 'Mis datos', path: '/transportista/perfil', icono: UserRound },
];

/** Navegación inferior del Transportista: solo en el celular (en escritorio está el menú lateral). */
export function BottomNavTransportista() {
  return (
    <nav aria-label="Navegación del transportista"
      className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-4 border-t border-border bg-[var(--color-nav-bg)] pb-[env(safe-area-inset-bottom)]">
      {BOTTOM_NAV_ITEMS.map((item) => {
        const Icono = item.icono;
        return (
          <NavLink key={item.path} to={item.path} end
            className={({ isActive }) => cn(
              'flex min-h-14 flex-col items-center justify-center gap-0.5 text-xs text-muted-foreground no-underline outline-none',
              'hover:text-foreground hover:no-underline focus-visible:ring-[3px] focus-visible:ring-inset focus-visible:ring-ring/30',
              isActive && 'font-medium text-[var(--color-nav-active-text)] hover:text-[var(--color-nav-active-text)]')}>
            <Icono className="size-5" aria-hidden="true" />
            {item.label}
          </NavLink>
        );
      })}
    </nav>
  );
}
