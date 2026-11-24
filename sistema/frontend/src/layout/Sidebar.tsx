import { NavLink } from 'react-router-dom';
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
    { label: 'Mi perfil', path: '/paciente/perfil' },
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
    { label: 'Perfil', path: '/transportista/perfil' },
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

  if (loading || !user || user.debe_cambiar_contrasena) {
    return <nav className="sidebar" aria-label="Menú principal" style={{ display: 'none' }} />;
  }

  // Avisos internos (ESC-48, Deseable): disponible para cualquier rol.
  const menuItems = [...(MENU_ITEMS[user.rol] || []), { label: 'Mis avisos', path: '/avisos' }];

  const navContent = (
    <nav
      className="sidebar"
      aria-label="Menú principal"
      role="navigation"
      style={{
        background: 'var(--color-card-bg)',
        borderRight: '1px solid var(--color-border)',
        boxShadow: 'var(--shadow-card)',
      }}
    >
      <div style={{ padding: '16px 12px 8px', fontWeight: 600, fontSize: '13px', color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', borderBottom: '1px solid var(--color-divider)', marginBottom: '8px' }}>
        Menú {user.rol_nombre}
      </div>
      <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
        {menuItems.map((item) => (
          <li key={item.path} style={{ marginBottom: '2px' }}>
            <NavLink
              to={item.path}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              onClick={onClose}
              style={{
                display: 'block',
                padding: '12px 16px',
                fontSize: '14px',
                borderRadius: 'var(--radius-md)',
                margin: '0 8px',
                transition: 'background var(--transition-fast), color var(--transition-fast)',
              }}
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
        <div className={`sidebar-overlay ${isOpen ? 'open' : ''}`} onClick={onClose} />
        <nav
          id="mobile-menu"
          className={`sidebar ${isOpen ? 'open' : ''}`}
          aria-label="Menú principal"
          role="navigation"
          style={{
            background: 'var(--color-card-bg)',
            borderRight: '1px solid var(--color-border)',
            boxShadow: 'var(--shadow-card)',
          }}
        >
          <div style={{ padding: '16px 12px 8px', fontWeight: 600, fontSize: '16px', color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', borderBottom: '1px solid var(--color-divider)', marginBottom: '8px' }}>
            Menú {user.rol_nombre}
          </div>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {menuItems.map((item) => (
              <li key={item.path} style={{ marginBottom: '2px' }}>
                <NavLink
                  to={item.path}
                  className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
                  onClick={onClose}
                  style={{
                    display: 'block',
                    padding: '14px 16px',
                    fontSize: '16px',
                    borderRadius: 'var(--radius-md)',
                    margin: '0 8px',
                  }}
                >
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        <div className={`sidebar-overlay ${isOpen ? 'open' : ''}`} onClick={onClose} />
      </>
    );
  }

  return navContent;
}