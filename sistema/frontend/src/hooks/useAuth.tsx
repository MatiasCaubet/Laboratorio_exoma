import { createContext, useContext, useState, useEffect, useCallback, useMemo, ReactNode } from 'react';
import { login, logout, me, getCsrfToken, registroMedico, obtenerPerfil, actualizarPerfil, cambiarContrasena, Usuario, PerfilPaciente } from '@/services/auth';

interface AuthContextType {
  user: Usuario | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  registerMedico: (data: {
    matricula: string;
    especialidades: number[];
    nombre: string;
    apellido: string;
    telefono?: string;
    email: string;
    login: string;
    password: string;
  }) => Promise<void>;
  obtenerPerfil: () => Promise<PerfilPaciente>;
  actualizarPerfil: (data: { telefono?: string | null; email?: string | null }) => Promise<PerfilPaciente>;
  cambiarContrasena: (passwordActual: string, passwordNueva: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Usuario | null>(null);
  const [loading, setLoading] = useState(true);
  // refreshUser es estable (sin dependencias): la carga inicial corre una sola vez.
  const refreshUser = useCallback(async () => {
    try {
      const userData = await me();
      setUser(userData);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const initAuth = async () => {
      await getCsrfToken();
      await refreshUser();
    };
    initAuth();
  }, [refreshUser]);

  const handleLogin = useCallback(async (username: string, password: string) => {
    const userData = await login({ login: username, password });
    setUser(userData);
  }, []);

  const handleRegisterMedico = useCallback(async (data: {
    matricula: string;
    especialidades: number[];
    nombre: string;
    apellido: string;
    telefono?: string;
    email: string;
    login: string;
    password: string;
  }) => {
    // El backend inicia la sesión al registrar (ESC-01); se toma el usuario devuelto.
    const userData = await registroMedico(data);
    setUser(userData);
  }, []);

  const handleObtenerPerfil = useCallback(async () => {
    return await obtenerPerfil();
  }, []);

  const handleActualizarPerfil = useCallback(async (data: { telefono?: string | null; email?: string | null }) => {
    const perfil = await actualizarPerfil(data);
    // Refrescar user para que tenga email actualizado
    await refreshUser();
    return perfil;
  }, [refreshUser]);

  const handleCambiarContrasena = useCallback(async (passwordActual: string, passwordNueva: string) => {
    await cambiarContrasena({ password_actual: passwordActual, password_nueva: passwordNueva });
    // Refrescar user para que debe_cambiar_contrasena pase a false
    await refreshUser();
  }, [refreshUser]);

  const handleLogout = useCallback(async () => {
    try {
      await logout();
    } finally {
      setUser(null);
      setLoading(false);
      // Redirigir a login
      window.location.href = '/login';
    }
  }, []);

  const value = useMemo(() => ({
    user,
    loading,
    login: handleLogin,
    registerMedico: handleRegisterMedico,
    obtenerPerfil: handleObtenerPerfil,
    actualizarPerfil: handleActualizarPerfil,
    cambiarContrasena: handleCambiarContrasena,
    logout: handleLogout,
    refreshUser,
  }), [user, loading, handleLogin, handleRegisterMedico, handleObtenerPerfil, handleActualizarPerfil, handleCambiarContrasena, handleLogout, refreshUser]);

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}