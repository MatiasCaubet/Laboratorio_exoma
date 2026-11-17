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
  const { user, loading, logout } = useAuth();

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
        {user && <span style={{ fontSize: '14px', marginRight: '12px' }}>{user.nombre_completo}</span>}
        {user && (
          <button
            type="button"
            className="btn"
            onClick={() => logout()}
            style={{
              padding: '6px 12px',
              fontSize: '13px',
              background: 'transparent',
              borderColor: '#9FD6D2',
              color: '#9FD6D2',
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = '#9FD6D2';
              e.currentTarget.style.color = '#12313A';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent';
              e.currentTarget.style.color = '#9FD6D2';
            }}
          >
            Cerrar sesión
          </button>
        )}
      </div>
    </header>
  );
}