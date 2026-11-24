import { NavLink, useLocation } from 'react-router-dom';

const BOTTOM_NAV_ITEMS = [
  { label: 'Recorrido', path: '/transportista/recorrido' },
  { label: 'Historial', path: '/transportista/historial' },
  { label: 'Mis datos', path: '/transportista/perfil' },
];

export function BottomNavTransportista() {
  const location = useLocation();

  return (
    <nav className="bottom-nav" aria-label="Navegación del transportista" role="navigation">
      {BOTTOM_NAV_ITEMS.map((item) => (
        <NavLink
          key={item.path}
          to={item.path}
          className={({ isActive }) => `bottom-nav-item ${isActive ? 'active' : ''}`}
          aria-current={location.pathname === item.path ? 'page' : undefined}
        >
          {item.label}
        </NavLink>
      ))}
    </nav>
  );
}