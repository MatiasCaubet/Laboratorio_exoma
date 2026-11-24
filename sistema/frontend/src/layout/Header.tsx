import { Link, useNavigate } from 'react-router-dom';
import { DropdownMenu } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';

/** Marca: doble hélice trazada, en el color del rótulo. */
function Logo() {
  return (
    <svg className="logo-icon" viewBox="0 0 24 24" fill="none" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M7 3c0 6 10 6 10 12s-10 0-10 6" />
      <path d="M17 3c0 6-10 6-10 12s10 0 10 6" />
      <path d="M9 7h6M9 17h6" />
    </svg>
  );
}

function Marca({ subtitulo }: { subtitulo: string }) {
  return (
    <div className="header-brand">
      <Logo />
      <div>
        <div className="header-title">Laboratorio central · Exoma clínico</div>
        <div className="header-subtitle">{subtitulo}</div>
      </div>
    </div>
  );
}

const iniciales = (nombre: string) =>
  nombre.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0]?.toUpperCase()).join('') || '·';

export function Header({ onMenuClick, isMobile = false, isMenuOpen = false }: { onMenuClick?: () => void; isMobile?: boolean; isMenuOpen?: boolean }) {
  const { user, loading, logout } = useAuth();
  const navigate = useNavigate();

  if (loading || user?.debe_cambiar_contrasena) {
    return <header className="header"><Marca subtitulo={loading ? 'Cargando' : 'Primer acceso'} /></header>;
  }

  if (!user) {
    return <header className="header"><Marca subtitulo="Sin sesión" /></header>;
  }

  const salir = async () => {
    await logout();
    navigate('/login', { replace: true });
  };

  return (
    <header className="header" style={{ position: 'relative', zIndex: 40 }}>
      <div className="header-brand">
        {isMobile && onMenuClick && (
          <button
            type="button"
            className="header-ghost"
            style={{ padding: 6 }}
            aria-label={isMenuOpen ? 'Cerrar menú de navegación' : 'Abrir menú de navegación'}
            aria-expanded={isMenuOpen}
            aria-controls="mobile-menu"
            onClick={onMenuClick}
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"
              strokeLinecap="round" aria-hidden="true">
              {isMenuOpen ? <path d="M6 18L18 6M6 6l12 12" /> : <path d="M3 12h18M3 6h18M3 18h18" />}
            </svg>
          </button>
        )}
        <Logo />
        <div>
          <div className="header-title">Laboratorio central · Exoma clínico</div>
          <div className="header-subtitle">{user.rol_nombre}</div>
        </div>
      </div>

      <div className="header-user">
        <DropdownMenu
          triggerClassName="header-ghost"
          triggerLabel={`Menú de ${user.nombre_completo}`}
          trigger={
            <>
              <span className="avatar" aria-hidden="true">{iniciales(user.nombre_completo)}</span>
              {!isMobile && <span>{user.nombre_completo}</span>}
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"
                strokeLinecap="round" aria-hidden="true">
                <path d="M6 9l6 6 6-6" />
              </svg>
            </>
          }
        >
              <div className="menu-cabecera">
                <div style={{ fontWeight: 500 }}>{user.nombre_completo}</div>
                <div className="text-muted text-sm">{user.rol_nombre} · <span className="mono">{user.login}</span></div>
              </div>
              <Link role="menuitem" className="menu-item" to="/mi-perfil">Mi perfil y preferencias</Link>
              <Link role="menuitem" className="menu-item" to="/cambiar-contrasena">Cambiar contraseña</Link>
              {user.rol === 'paciente' && (
                <Link role="menuitem" className="menu-item" to="/paciente/perfil">Mis datos de contacto</Link>
              )}
              <Link role="menuitem" className="menu-item" to="/avisos">Mis avisos</Link>
              <div className="menu-separador" role="separator" />
              <button type="button" role="menuitem" className="menu-item peligro" onClick={() => void salir()}>
                Cerrar sesión
              </button>
        </DropdownMenu>
      </div>
    </header>
  );
}
