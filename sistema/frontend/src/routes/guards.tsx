import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import type { ReactNode } from 'react';

interface RequireAuthProps {
  allowedRoles?: string[];
}

export function RequireAuth({ allowedRoles }: RequireAuthProps) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '200px' }}>
        <div className="card" style={{ textAlign: 'center' }}>
          <div className="sec">Cargando sesión...</div>
        </div>
      </div>
    );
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
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '300px' }}>
        <div className="card" style={{ textAlign: 'center', maxWidth: '400px' }}>
          <div className="sec" style={{ marginBottom: '16px' }}>Sin permiso</div>
          <p style={{ margin: '0 0 16px', color: 'var(--color-text-muted)' }}>
            No tienes permiso para acceder a esta sección.
          </p>
          <p style={{ margin: '0 0 16px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
            Tu rol actual: <strong>{user.rol_nombre}</strong>
          </p>
        </div>
      </div>
    );
  }

  return <Outlet />;
}

export function PublicOnly({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '200px' }}>
        <div className="card" style={{ textAlign: 'center' }}>
          <div className="sec">Cargando...</div>
        </div>
      </div>
    );
  }

  if (user) {
    // ESC-05: Si debe cambiar contraseña, redirigir a esa página
    if (user.debe_cambiar_contrasena) {
      return <Navigate to="/cambiar-contrasena" replace />;
    }
    const roleHome: Record<string, string> = {
      medico: '/medico/estudios',
      paciente: '/paciente/presupuesto',
      administrativo: '/admin/bandeja',
      transportista: '/transportista/recorrido',
      bioinformatico: '/bioinformatico/bandeja',
      gerente: '/gerente/catalogo',
    };
    return <Navigate to={roleHome[user.rol] || '/'} replace />;
  }

  return children;
}