import { createContext, useContext, useState, useEffect, useCallback, useMemo, ReactNode } from 'react';
import { login, logout, me, getCsrfToken, registroMedico, obtenerPerfil, actualizarPerfil, cambiarContrasena, validarCodigo2FA, reenviarCodigo2FA, listarDispositivosConfianza, revocarDispositivoConfianza, Usuario, PerfilPaciente, DispositivoConfianzaOut } from '@/services/auth';

interface AuthContextType {
  user: Usuario | null;
  loading: boolean;
  /** Indica que el login fue exitoso pero falta validar 2FA (cualquier rol con login real, dispositivo no reconocido). */
  requiere2fa: boolean;
  /** Instante absoluto (ms) en que vence el código 2FA, o null si el backend no lo informó. */
  vencimiento2fa: number | null;
  /** Instante absoluto (ms) en que vuelve a estar disponible el reenvío, o null si el backend no lo informó. */
  reenvioDisponible2fa: number | null;
  dispositivosConfianza: DispositivoConfianzaOut[];

  /** Devuelve si falta validar el segundo factor (P-44): la pantalla decide a dónde navegar. */

  login: (username: string, password: string) => Promise<{ requiere2fa: boolean }>;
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
  /** Valida el código 2FA y establece la sesión del usuario. */
  validarCodigo2FA: (codigo: string) => Promise<void>;
  /** Reenvía el código 2FA al correo del usuario. */
  reenviarCodigo2FA: () => Promise<void>;
  /** Lista los dispositivos de confianza del usuario. */
  listarDispositivosConfianza: () => Promise<void>;
  /** Revoca un dispositivo de confianza del usuario. */
  revocarDispositivoConfianza: (idDispositivo: number) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Usuario | null>(null);
  const [loading, setLoading] = useState(true);
  const [requiere2fa, setRequiere2fa] = useState(false);
  const [vencimiento2fa, setVencimiento2fa] = useState<number | null>(null);
  const [reenvioDisponible2fa, setReenvioDisponible2fa] = useState<number | null>(null);
  const [dispositivosConfianza, setDispositivosConfianza] = useState<DispositivoConfianzaOut[]>([]);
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
    const respuesta = await login({ login: username, password });
    // Si el backend devuelve requiere_2fa, no hay sesión completa aún; el usuario
    // debe validar el código en /login/2fa antes de acceder a páginas protegidas.
    if ('requiere_2fa' in respuesta) {
      setRequiere2fa(true);
      setUser(null);
      setVencimiento2fa(respuesta.expira_en_segundos !== undefined
        ? Date.now() + respuesta.expira_en_segundos * 1000
        : null);
      setReenvioDisponible2fa(respuesta.reenvio_en_segundos !== undefined
        ? Date.now() + respuesta.reenvio_en_segundos * 1000
        : null);
      return { requiere2fa: true };
    }
    setUser(respuesta);
    setRequiere2fa(false);
    setVencimiento2fa(null);
    setReenvioDisponible2fa(null);
    return { requiere2fa: false };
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

  const handleValidarCodigo2FA = useCallback(async (codigo: string) => {
    const userData = await validarCodigo2FA(codigo);
    setUser(userData);
    setRequiere2fa(false);
  }, []);

  const handleReenviarCodigo2FA = useCallback(async () => {
    const respuesta = await reenviarCodigo2FA();
    setVencimiento2fa(respuesta.expira_en_segundos !== undefined
      ? Date.now() + respuesta.expira_en_segundos * 1000
      : null);
    setReenvioDisponible2fa(respuesta.reenvio_en_segundos !== undefined
      ? Date.now() + respuesta.reenvio_en_segundos * 1000
      : null);
  }, []);

  const handleListarDispositivosConfianza = useCallback(async () => {
    const dispositivos = await listarDispositivosConfianza();
    setDispositivosConfianza(dispositivos);
  }, []);

  const handleRevocarDispositivoConfianza = useCallback(async (idDispositivo: number) => {
    await revocarDispositivoConfianza(idDispositivo);
    // Refrescar lista
    const dispositivos = await listarDispositivosConfianza();
    setDispositivosConfianza(dispositivos);
  }, []);

  const handleLogout = useCallback(async () => {
    try {
      await logout();
    } finally {
      setUser(null);
      setRequiere2fa(false);
      setVencimiento2fa(null);
      setReenvioDisponible2fa(null);
      setDispositivosConfianza([]);
      setLoading(false);
      // Redirigir a login
      window.location.href = '/login';
    }
  }, []);

  const value = useMemo(() => ({
    user,
    loading,
    requiere2fa,
    vencimiento2fa,
    reenvioDisponible2fa,
    dispositivosConfianza,
    login: handleLogin,
    registerMedico: handleRegisterMedico,
    obtenerPerfil: handleObtenerPerfil,
    actualizarPerfil: handleActualizarPerfil,
    cambiarContrasena: handleCambiarContrasena,
    validarCodigo2FA: handleValidarCodigo2FA,
    reenviarCodigo2FA: handleReenviarCodigo2FA,
    listarDispositivosConfianza: handleListarDispositivosConfianza,
    revocarDispositivoConfianza: handleRevocarDispositivoConfianza,
    logout: handleLogout,
    refreshUser,
  }), [user, loading, requiere2fa, vencimiento2fa, reenvioDisponible2fa, dispositivosConfianza, handleLogin, handleRegisterMedico, handleObtenerPerfil, handleActualizarPerfil, handleCambiarContrasena, handleValidarCodigo2FA, handleReenviarCodigo2FA, handleListarDispositivosConfianza, handleRevocarDispositivoConfianza, handleLogout, refreshUser]);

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