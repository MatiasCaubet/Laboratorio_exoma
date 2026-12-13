import { Link, Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import type { ReactNode } from 'react';
import { ShieldAlert } from 'lucide-react';
import { Card, Skeleton } from '@/components/ui';
import { inicioDe } from './inicio';

interface RequireAuthProps {
  allowedRoles?: string[];
}

/** Pantalla mientras se resuelve la sesión: misma forma que el contenido (Nielsen N1). */
function Cargando({ texto }: { texto: string }) {
  return (
    <div className="flex w-full justify-center py-10">
      <Card className="w-full max-w-md"><Skeleton etiqueta={texto} lineas={3} /></Card>
    </div>
  );
}

export function RequireAuth({ allowedRoles }: RequireAuthProps) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <Cargando texto="Cargando sesión" />;
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // ESC-05: Forzar cambio de contraseña si es el primer acceso
  if (user.debe_cambiar_contrasena) {
    // Permitir acceso a la página de cambio de contraseña y logout
    const allowedPaths = ['/cambiar-contrasena', '/login'];
    if (!allowedPaths.includes(location.pathname)) {
      return <Navigate to="/cambiar-contrasena" state={{ from: location }} replace />;
    }
  }

  if (allowedRoles && allowedRoles.length > 0 && !allowedRoles.includes(user.rol)) {
    return (
      <div className="flex w-full justify-center py-10">
        <Card className="flex w-full max-w-md flex-col items-center gap-3 text-center">
          <ShieldAlert className="size-10 text-[var(--color-warn-border)]" aria-hidden="true" />
          <h1 className="m-0 text-xl font-semibold">No tenés acceso a esta sección</h1>
          <p className="m-0 text-sm text-muted-foreground">
            Esta sección corresponde a otro rol. Tu rol es <strong>{user.rol_nombre}</strong>.
          </p>
          <Link to={inicioDe(user)} className="inline-flex h-10 items-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground no-underline hover:text-primary-foreground hover:no-underline hover:opacity-90">
            Volver al inicio
          </Link>
        </Card>
      </div>
    );
  }

  return <Outlet />;
}

export function PublicOnly({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();

  if (loading) {
    return <Cargando texto="Cargando" />;
  }

  if (user) {
    // ESC-05: Si debe cambiar contraseña, redirigir a esa página
    if (user.debe_cambiar_contrasena) {
      return <Navigate to="/cambiar-contrasena" replace />;
    }
    return <Navigate to={inicioDe(user)} replace />;
  }

  return children;
}
/** Ruta «/»: lleva al inicio del rol con sesión (RequireAuth ya resolvió la sesión y el primer acceso). */
export function IrAlInicio() {
  const { user } = useAuth();
  return <Navigate to={inicioDe(user)} replace />;
}
