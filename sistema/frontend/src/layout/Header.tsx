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

export function Header({ onMenuClick, isMobile = false, isMenuOpen = false }: { onMenuClick?: () => void; isMobile?: boolean; isMenuOpen?: boolean }) {
  const { user, loading, logout } = useAuth();

  if (loading || user?.debe_cambiar_contrasena) {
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

  if (!user) {
    return (
      <header className="header">
        <div className="header-brand">
          {logoSVG}
          <div>
            <div className="header-title">Laboratorio Central · Exoma Clínico</div>
            <div className="header-subtitle">Sin sesión</div>
          </div>
        </div>
      </header>
    );
  }

  return (
    <header className="header" style={{ position: 'relative', zIndex: 40 }}>
      <div className="header-brand">
        {isMobile && onMenuClick && (
          <button
            type="button"
            className="hamburger"
            aria-label={isMenuOpen ? 'Cerrar menú de navegación' : 'Abrir menú de navegación'}
            aria-expanded={isMenuOpen}
            aria-controls="mobile-menu"
            onClick={onMenuClick}
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: '44px',
              height: '44px',
              background: 'transparent',
              border: 'none',
              cursor: 'pointer',
              padding: 0,
              marginRight: '8px',
              borderRadius: 'var(--radius-md)',
              transition: 'background var(--transition-fast)',
            }}
            onMouseEnter={(e) => { e.currentTarget.style.background = 'var(--color-nav-hover)'; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
          >
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#FFFFFF"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              {isMenuOpen ? (
                <path d="M6 18L18 6M6 6l12 12" />
              ) : (
                <path d="M3 12h18M3 6h18M3 18h18" />
              )}
            </svg>
          </button>
        )}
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