import { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
import { login, logout, me, getCsrfToken, registroMedico, Usuario } from '@/services/auth';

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
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Usuario | null>(null);
  const [loading, setLoading] = useState(true);
  const [authChecked, setAuthChecked] = useState(false);

  const refreshUser = useCallback(async () => {
    if (authChecked) return;
    try {
      const userData = await me();
      setUser(userData);
    } catch {
      setUser(null);
    } finally {
      setAuthChecked(true);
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
    <AuthContext.Provider value={{ user, loading, login: handleLogin, registerMedico: handleRegisterMedico, logout: handleLogout, refreshUser }}>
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