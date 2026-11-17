import { useAuth } from '@/hooks/useAuth';

const logoSVG = (
  <svg
    width="28"
    height="28"
    viewBox="0 0 24 24"
    fill="none"
    stroke="#9FD6D2"
    strokeWidth="1.8"
    strokeLinecap="round"
    strokeLinejoin="round"
    aria-hidden="true"
  >
    <path d="M7 3c0 6 10 6 10 12s-10 0-10 6" />
    <path d="M17 3c0 6-10 6-10 12s10 0 10 6" />
    <path d="M9 7h6M9 17h6" />
  </svg>
);

export function Header() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <header className="header">
        <div className="header-brand">
          {logoSVG}
          <div>
            <div className="header-title">Laboratorio Central · Exoma Clínico</div>
            <div className="header-subtitle">Cargando...</div>
          </div>
        </div>
      </header>
    );
  }

  return (
    <header className="header">
      <div className="header-brand">
        {logoSVG}
        <div>
          <div className="header-title">Laboratorio Central · Exoma Clínico</div>
          <div className="header-subtitle">
            {user ? `Rol: ${user.rol_nombre}` : 'Sin sesión'}
          </div>
        </div>
      </div>
      <div className="header-user">
        {user && <span style={{ fontSize: '14px' }}>{user.nombre_completo}</span>}
      </div>
    </header>
  );
}