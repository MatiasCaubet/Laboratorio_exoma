import { NavLink } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { useState, useEffect } from 'react';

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

export function Sidebar() {
  const { user, loading } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const checkMobile = () => setIsMobile(window.innerWidth <= 768);
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  if (loading || !user) {
    return <nav className="sidebar" aria-label="Menú principal" />;
  }

  const menuItems = MENU_ITEMS[user.rol] || [];

  if (isMobile) {
    return (
      <>
        <button
          className="hamburger"
          aria-label={isOpen ? 'Cerrar menú' : 'Abrir menú'}
          aria-expanded={isOpen}
          aria-controls="mobile-menu"
          onClick={() => setIsOpen(!isOpen)}
        >
          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            {isOpen ? (
              <path d="M6 18L18 6M6 6l12 12" />
            ) : (
              <path d="M3 12h18M3 6h18M3 18h18" />
            )}
          </svg>
        </button>

        <div className={`sidebar-overlay ${isOpen ? 'open' : ''}`} onClick={() => setIsOpen(false)} />

        <nav
          id="mobile-menu"
          className={`sidebar ${isOpen ? 'open' : ''}`}
          aria-label="Menú principal"
          role="navigation"
        >
          <div style={{ marginBottom: '16px', fontWeight: 600, fontSize: '16px' }}>
            Menú {user.rol_nombre}
          </div>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {menuItems.map((item) => (
              <li key={item.path} style={{ marginBottom: '4px' }}>
                <NavLink
                  to={item.path}
                  className={({ isActive }) =>
                    `nav-link ${isActive ? 'active' : ''}`
                  }
                  onClick={() => setIsOpen(false)}
                  style={{
                    display: 'block',
                    padding: '14px 16px',
                    fontSize: '16px',
                  }}
                >
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </>
    );
  }

  return (
    <nav className="sidebar" aria-label="Menú principal" role="navigation">
      <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
        {menuItems.map((item) => (
          <li key={item.path} style={{ marginBottom: '4px' }}>
            <NavLink
              to={item.path}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
            >
              {item.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}