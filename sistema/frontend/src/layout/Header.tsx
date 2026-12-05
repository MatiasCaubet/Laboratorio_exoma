import { Link, useNavigate } from 'react-router-dom';
import { Bell, ChevronDown, KeyRound, LogOut, Menu, Settings, UserRound, X } from 'lucide-react';
import { DropdownMenu, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { inicioDe } from '@/routes/inicio';
import logoGenomit from '@/assets/logo-genomit-blanco.png';

/** Logo de GenomIT (versión blanca, para el header oscuro; D-29). */
function Logo() {
  return <img className="block h-10 w-auto" src={logoGenomit} alt="GenomIT" width={84} height={40} />;
}

/** Marca: con sesión es un enlace al inicio del rol, desde cualquier pantalla (pedido del usuario del 2026-12-04). */
function Marca({ subtitulo, inicio }: { subtitulo: string; inicio?: string }) {
  const contenido = (
    <>
      <Logo />
      <span className="flex flex-col border-l border-white/25 pl-3 leading-tight">
        <span className="text-lg font-semibold">Exoma clínico</span>
        <span className="text-xs text-[var(--color-text-light)]">{subtitulo}</span>
      </span>
    </>
  );
  if (!inicio) return <div className="flex items-center gap-3">{contenido}</div>;
  return (
    <Link to={inicio} aria-label={`Ir al inicio (${subtitulo})`} title="Ir al inicio"
      className="-m-1.5 flex items-center gap-3 rounded-lg p-1.5 text-white no-underline outline-none transition-colors hover:bg-white/10 hover:text-white hover:no-underline focus-visible:ring-[3px] focus-visible:ring-white/60">
      {contenido}
    </Link>
  );
}

const iniciales = (nombre: string) =>
  nombre.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0]?.toUpperCase()).join('') || '·';

const CLASE_HEADER = 'relative z-40 flex min-h-[72px] flex-wrap items-center justify-between gap-3 bg-[var(--color-header)] px-4 py-3 text-white sm:px-6';

export function Header({ onMenuClick, isMobile = false, isMenuOpen = false }: { onMenuClick?: () => void; isMobile?: boolean; isMenuOpen?: boolean }) {
  const { user, loading, logout } = useAuth();
  const navigate = useNavigate();

  if (loading || user?.debe_cambiar_contrasena) {
    return <header className={CLASE_HEADER}><Marca subtitulo={loading ? 'Cargando' : 'Primer acceso'} /></header>;
  }

  if (!user) {
    return <header className={CLASE_HEADER}><Marca subtitulo="Sin sesión" /></header>;
  }

  const salir = async () => {
    await logout();
    navigate('/login', { replace: true });
  };

  return (
    <header className={CLASE_HEADER}>
      <div className="flex items-center gap-2">
        {isMobile && onMenuClick && (
          <button
            type="button"
            className="inline-flex size-11 cursor-pointer items-center justify-center rounded-lg text-white hover:bg-white/10 focus-visible:ring-[3px] focus-visible:ring-white/60 outline-none"
            aria-label={isMenuOpen ? 'Cerrar menú de navegación' : 'Abrir menú de navegación'}
            aria-expanded={isMenuOpen}
            aria-controls="mobile-menu"
            onClick={onMenuClick}
          >
            {isMenuOpen ? <X className="size-5" aria-hidden="true" /> : <Menu className="size-5" aria-hidden="true" />}
          </button>
        )}
        <Marca subtitulo={user.rol_nombre} inicio={inicioDe(user)} />
      </div>

      <DropdownMenu
        triggerClassName="inline-flex min-h-11 items-center gap-2 rounded-lg border border-transparent px-2 text-white outline-none hover:border-white/15 hover:bg-white/10 focus-visible:ring-[3px] focus-visible:ring-white/60 data-[state=open]:bg-white/10"
        triggerLabel={`Menú de ${user.nombre_completo}`}
        trigger={
          <>
            <span className="inline-flex size-8 items-center justify-center rounded-full bg-white/15 font-mono text-xs font-semibold text-[var(--color-logo-stroke)]" aria-hidden="true">
              {iniciales(user.nombre_completo)}
            </span>
            {!isMobile && <span className="text-sm">{user.nombre_completo}</span>}
            <ChevronDown className="size-4 opacity-80" aria-hidden="true" />
          </>
        }
      >
        <DropdownMenuLabel className="font-normal">
          <div className="font-medium">{user.nombre_completo}</div>
          <div className="text-xs text-muted-foreground">{user.rol_nombre} · <span className="font-mono">{user.login}</span></div>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem asChild className="min-h-9 cursor-pointer">
          <Link to="/mi-perfil"><Settings aria-hidden="true" /> Mi perfil y preferencias</Link>
        </DropdownMenuItem>
        {user.rol === 'paciente' && (
          <DropdownMenuItem asChild className="min-h-9 cursor-pointer">
            <Link to="/paciente/perfil"><UserRound aria-hidden="true" /> Mis datos de contacto</Link>
          </DropdownMenuItem>
        )}
        <DropdownMenuItem asChild className="min-h-9 cursor-pointer">
          <Link to="/cambiar-contrasena"><KeyRound aria-hidden="true" /> Cambiar contraseña</Link>
        </DropdownMenuItem>
        <DropdownMenuItem asChild className="min-h-9 cursor-pointer">
          <Link to="/avisos"><Bell aria-hidden="true" /> Mis avisos</Link>
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem variant="destructive" className="min-h-9 cursor-pointer" onSelect={() => void salir()}>
          <LogOut aria-hidden="true" /> Cerrar sesión
        </DropdownMenuItem>
      </DropdownMenu>
    </header>
  );
}
