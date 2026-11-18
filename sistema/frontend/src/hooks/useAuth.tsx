import { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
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
  const [authChecked, setAuthChecked] = useState(false);

  const refreshUser = useCallback(async () => {
    // Permitir refrescar aunque authChecked sea true (para logout/cambio de contraseña)
    const shouldCheck = !authChecked;
    try {
      const userData = await me();
      setUser(userData);
    } catch {
      setUser(null);
    } finally {
      if (shouldCheck) {
        setAuthChecked(true);
      }
      setLoading(false);
    }
  }, [authChecked]);

  useEffect(() => {
    const initAuth = async () => {
      await getCsrfToken();
      await refreshUser();
    };
    initAuth();
  }, [refreshUser]);

  const handleLogin = async (username: string, password: string) => {
    const userData = await login({ login: username, password });
    setUser(userData);
  };

  const handleRegisterMedico = async (data: {
    matricula: string;
    especialidades: number[];
    nombre: string;
    apellido: string;
    telefono?: string;
    email: string;
    login: string;
    password: string;
  }) => {
    const userData = await registroMedico(data);
    setUser(userData);
  };

  const handleObtenerPerfil = async () => {
    return await obtenerPerfil();
  };

  const handleActualizarPerfil = async (data: { telefono?: string | null; email?: string | null }) => {
    const perfil = await actualizarPerfil(data);
    // Refrescar user para que tenga email actualizado
    await refreshUser();
    return perfil;
  };

  const handleCambiarContrasena = async (passwordActual: string, passwordNueva: string) => {
    await cambiarContrasena({ password_actual: passwordActual, password_nueva: passwordNueva });
    // Refrescar user para que debe_cambiar_contrasena pase a false
    await refreshUser();
  };

  const handleLogout = async () => {
    try {
      await logout();
    } finally {
      setUser(null);
      setAuthChecked(false);
      setLoading(false);
      // Redirigir a login
      window.location.href = '/login';
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, login: handleLogin, registerMedico: handleRegisterMedico, obtenerPerfil: handleObtenerPerfil, actualizarPerfil: handleActualizarPerfil, cambiarContrasena: handleCambiarContrasena, logout: handleLogout, refreshUser }}>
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