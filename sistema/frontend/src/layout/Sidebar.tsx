import { NavLink, useLocation } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';

const MENU_ITEMS: Record<string, { label: string; path: string }[]> = {
  medico: [
    { label: 'Alta de paciente', path: '/medico/pacientes/alta' },
    { label: 'Alta de estudio', path: '/medico/estudios/alta' },
    { label: 'Estudios de mis pacientes', path: '/medico/estudios' },
    { label: 'Cupones', path: '/medico/cupones' },
  ],
  paciente: [
    { label: 'Presupuesto y pago', path: '/paciente/presupuesto' },
    { label: 'Turno de extracción', path: '/paciente/turno' },
    { label: 'Historial e informe', path: '/paciente/historial' },
    { label: 'Mis datos de contacto', path: '/paciente/perfil' },
  ],
  administrativo: [
    { label: 'Bandeja de actividades pendientes', path: '/admin/bandeja' },
    { label: 'Presupuestos y obras sociales', path: '/admin/presupuestos' },
    { label: 'Muestras y sample sets', path: '/admin/muestras' },
    { label: 'Ministerio, FedEx y Facility', path: '/admin/envios' },
  ],
  transportista: [
    { label: 'Recorrido', path: '/transportista/recorrido' },
    { label: 'Historial', path: '/transportista/historial' },
    { label: 'Mis datos', path: '/transportista/perfil' },
  ],
  bioinformatico: [
    { label: 'Estudios disponibles', path: '/bioinformatico/bandeja' },
    { label: 'Estudios asignados en análisis', path: '/bioinformatico/bandeja?tab=asignados' },
    { label: 'Informados', path: '/bioinformatico/informados' },
  ],
  gerente: [
    { label: 'Patologías y síntomas', path: '/gerente/catalogo' },
    { label: 'Cupones', path: '/gerente/cupones' },
  ],
};

export function Sidebar({ isOpen, onClose, isMobile }: { isOpen: boolean; onClose: () => void; isMobile: boolean }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading || !user || user.debe_cambiar_contrasena) {
    return null;
  }

  // Avisos internos (ESC-48, Deseable): disponible para cualquier rol.
  const menuItems = [...(MENU_ITEMS[user.rol] || []), { label: 'Mis avisos', path: '/avisos' }];

  const nav = (
    <nav
      id={isMobile ? 'mobile-menu' : undefined}
      className={`sidebar sidebar-panel ${isMobile && isOpen ? 'open' : ''}`.trim()}
      aria-label="Menú principal"
    >
      <div className="sidebar-titulo">{user.rol_nombre}</div>
      <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: 2 }}>
        {menuItems.map((item) => (
          <li key={item.path}>
            <NavLink
              to={item.path}
              end
              // Dos ítems pueden compartir ruta y diferir solo en la query (?tab=): se compara también la query.
              className={({ isActive }) => {
                const [, query = ''] = item.path.split('?');
                const activo = isActive && location.search.replace(/^\?/, '') === query;
                return `nav-link ${activo ? 'active' : ''}`.trim();
              }}
              onClick={onClose}
            >
              {item.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );

  if (isMobile) {
    return (
      <>
        <div className={`sidebar-overlay ${isOpen ? 'open' : ''}`.trim()} onClick={onClose} aria-hidden="true" />
        {nav}
      </>
    );
  }

  return nav;
}
