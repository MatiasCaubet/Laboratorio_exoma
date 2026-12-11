import { useAuth } from './useAuth';

export function useRol() {
  const { user } = useAuth();

  return {
    rol: user?.rol ?? null,
    rolNombre: user?.rol_nombre ?? null,
    isMedico: user?.rol === 'medico',
    isPaciente: user?.rol === 'paciente',
    isAdministrativo: user?.rol === 'administrativo',
    isTransportista: user?.rol === 'transportista',
    isBioinformatico: user?.rol === 'bioinformatico',
    isGerente: user?.rol === 'gerente',
    isDirector: user?.rol === 'director',
    hasRole: (roles: string[]) => user ? roles.includes(user.rol) : false,
  };
}