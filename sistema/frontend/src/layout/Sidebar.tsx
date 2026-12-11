import { NavLink, useLocation } from 'react-router-dom';
import {
  Bell, BookOpen, ChartColumn, ClipboardList, Dna, FilePlus2, FlaskConical, History, House, Inbox, MapPinned, Package, Receipt,
  CalendarClock, MapPin, Route, Ticket, Truck, UserPlus, UserRound, Wrench, type LucideIcon,
} from 'lucide-react';
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { useSimulacionesActivas } from '@/hooks/useSimulaciones';
import { inicioDe } from '@/routes/inicio';
import { cn } from '@/lib/utils';

interface ItemMenu { label: string; path: string; icono: LucideIcon }

const MENU_ITEMS: Record<string, ItemMenu[]> = {
  medico: [
    { label: 'Estudios de mis pacientes', path: '/medico/estudios', icono: ClipboardList },
    { label: 'Alta de paciente', path: '/medico/pacientes/alta', icono: UserPlus },
    { label: 'Alta de estudio', path: '/medico/estudios/alta', icono: FilePlus2 },
    { label: 'Cupones', path: '/medico/cupones', icono: Ticket },
  ],
  paciente: [
    { label: 'Presupuesto y pago', path: '/paciente/presupuesto', icono: Receipt },
    { label: 'Turno de extracción', path: '/paciente/turno', icono: CalendarClock },
    { label: 'Historial e informe', path: '/paciente/historial', icono: History },
    { label: 'Mis datos de contacto', path: '/paciente/perfil', icono: UserRound },
  ],
  administrativo: [
    { label: 'Bandeja de actividades pendientes', path: '/admin/bandeja', icono: Inbox },
    { label: 'Presupuestos y obras sociales', path: '/admin/presupuestos', icono: Receipt },
    { label: 'Muestras y sample sets', path: '/admin/muestras', icono: Package },
    { label: 'Ministerio, FedEx y Facility', path: '/admin/envios', icono: Truck },
    { label: 'Órdenes del día', path: '/admin/ordenes-del-dia', icono: Route },
    { label: 'Centros de extracción', path: '/admin/centros', icono: MapPin },
    { label: 'Alta de usuario', path: '/admin/usuarios/alta', icono: UserPlus },
  ],
  transportista: [
    { label: 'Recorrido', path: '/transportista/recorrido', icono: MapPinned },
    { label: 'Historial', path: '/transportista/historial', icono: History },
    { label: 'Mis datos', path: '/transportista/perfil', icono: UserRound },
  ],
  bioinformatico: [
    { label: 'Estudios disponibles', path: '/bioinformatico/bandeja', icono: FlaskConical },
    { label: 'Estudios asignados en análisis', path: '/bioinformatico/bandeja?tab=asignados', icono: Dna },
    { label: 'Informados', path: '/bioinformatico/informados', icono: BookOpen },
  ],
  gerente: [
    { label: 'Patologías y síntomas', path: '/gerente/catalogo', icono: BookOpen },
    { label: 'Cupones', path: '/gerente/cupones', icono: Ticket },
  ],
  director: [
    { label: 'Tablero de métricas', path: '/director/tablero', icono: ChartColumn },
  ],
};

export function Sidebar({ isOpen, onClose, isMobile }: { isOpen: boolean; onClose: () => void; isMobile: boolean }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  // Botones de simulación de la demo: solo se muestran si el servidor los tiene activados.
  const simulaciones = useSimulacionesActivas(
    Boolean(user && !user.debe_cambiar_contrasena && user.rol === 'administrativo'));

  if (loading || !user || user.debe_cambiar_contrasena) {
    return null;
  }

  const inicio = inicioDe(user);
  // La pantalla de inicio del rol va primero, con su nombre de siempre (p. ej. «Estudios de mis pacientes», D-15),
  // el ícono de casa y la marca «Inicio». Avisos internos (ESC-48, Deseable) para cualquier rol.
  const propios = MENU_ITEMS[user.rol] || [];
  const menuItems: ItemMenu[] = [
    ...propios.filter((item) => item.path === inicio).map((item) => ({ ...item, icono: House })),
    ...propios.filter((item) => item.path !== inicio),
    ...(simulaciones ? [{ label: 'Tareas del sistema (demo)', path: '/admin/tareas', icono: Wrench }] : []),
    { label: 'Mis avisos', path: '/avisos', icono: Bell },
  ];

  const lista = (
    <ul className="m-0 flex list-none flex-col gap-0.5 p-0">
      {menuItems.map((item) => {
        const Icono = item.icono;
        return (
          <li key={item.label}>
            <NavLink
              to={item.path}
              end
              // Dos ítems pueden compartir ruta y diferir solo en la query (?tab=): se compara también la query.
              className={({ isActive }) => {
                const [, query = ''] = item.path.split('?');
                const activo = isActive && location.search.replace(/^\?/, '') === query;
                return cn(
                  'flex min-h-10 items-center gap-3 rounded-lg px-3 py-2 text-sm text-foreground no-underline transition-colors outline-none',
                  'hover:bg-[var(--color-nav-hover)] hover:text-foreground hover:no-underline focus-visible:ring-[3px] focus-visible:ring-ring/30',
                  activo && 'bg-[var(--color-nav-active)] font-medium text-[var(--color-nav-active-text)] hover:text-[var(--color-nav-active-text)]',
                );
              }}
              onClick={onClose}
            >
              <Icono className="size-4 shrink-0" aria-hidden="true" />
              <span className="flex-1">{item.label}</span>
              {item.path === inicio && (
                <span className="rounded-full border border-[var(--color-logo-stroke)] px-1.5 text-[0.6875rem] text-[var(--color-nav-active-text)]">Inicio</span>
              )}
            </NavLink>
          </li>
        );
      })}
    </ul>
  );

  if (isMobile) {
    return (
      <Sheet open={isOpen} onOpenChange={(abierto) => { if (!abierto) onClose(); }}>
        <SheetContent side="left" id="mobile-menu" className="w-72 bg-[var(--color-nav-bg)] p-4">
          <SheetHeader className="p-0">
            <SheetTitle>{user.rol_nombre}</SheetTitle>
            <SheetDescription className="sr-only">Menú principal</SheetDescription>
          </SheetHeader>
          <nav aria-label="Menú principal">{lista}</nav>
        </SheetContent>
      </Sheet>
    );
  }

  return (
    <nav className="sidebar sidebar-panel" aria-label="Menú principal">
      <div className="sidebar-titulo">{user.rol_nombre}</div>
      {lista}
    </nav>
  );
}
