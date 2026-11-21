import { useState, useCallback } from 'react';
import type { Presupuesto, EmitirPresupuestoPayload, ObraSocialPage, Autorizacion, CuponAsignadoOut } from '@/types';
import {
  emitirPresupuesto,
  obtenerPresupuesto,
  listarObrasSociales,
  registrarAutorizacion,
  listarAutorizaciones,
  obtenerCuponPaciente,
} from '@/services/gestionEconomica';
import { ApiError } from '@/services/api';

interface UseGestionEconomicaReturn {
  // Presupuestos
  emitirPresupuesto: (payload: EmitirPresupuestoPayload) => Promise<Presupuesto | null>;
  obtenerPresupuesto: (estudioId: number) => Promise<Presupuesto | null>;
  // Obras Sociales
  listarObrasSociales: (params?: { buscar?: string; pagina?: number; por_pagina?: number }) => Promise<ObraSocialPage | null>;
  // Autorizaciones
  registrarAutorizacion: (payload: { id_estudio: number; id_obra_social: number; resultado: 'Autorizada' | 'Rechazada' }) => Promise<Autorizacion | null>;
  listarAutorizaciones: (estudioId?: number) => Promise<Autorizacion[] | null>;
  // Cupones
  obtenerCuponPaciente: () => Promise<CuponAsignadoOut | null>;
  // Estado
  loading: boolean;
  error: string | null;
  clearError: () => void;
}

export function useGestionEconomica(): UseGestionEconomicaReturn {
  // const { user } = useAuth(); // reserved for future use
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const clearError = useCallback(() => setError(null), []);

  const handleRequest = useCallback(async <T,>(fn: () => Promise<T>): Promise<T | null> => {
    setLoading(true);
    setError(null);
    try {
      const result = await fn();
      return result;
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.detail);
      } else if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Error desconocido');
      }
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  const emitirPresupuestoWrapper = useCallback(
    (payload: EmitirPresupuestoPayload) =>
      handleRequest(() => emitirPresupuesto(payload)),
    [handleRequest]
  );

  const obtenerPresupuestoWrapper = useCallback(
    (estudioId: number) =>
      handleRequest(() => obtenerPresupuesto(estudioId)),
    [handleRequest]
  );

  const listarObrasSocialesWrapper = useCallback(
    (params?: { buscar?: string; pagina?: number; por_pagina?: number }) =>
      handleRequest(() => listarObrasSociales(params)),
    [handleRequest]
  );

  const registrarAutorizacionWrapper = useCallback(
    (payload: { id_estudio: number; id_obra_social: number; resultado: 'Autorizada' | 'Rechazada' }) =>
      handleRequest(() => registrarAutorizacion(payload)),
    [handleRequest]
  );

  const listarAutorizacionesWrapper = useCallback(
    (estudioId?: number) =>
      handleRequest(() => listarAutorizaciones(estudioId)),
    [handleRequest]
  );

  const obtenerCuponPacienteWrapper = useCallback(
    () => handleRequest(() => obtenerCuponPaciente()),
    [handleRequest]
  );

  return {
    emitirPresupuesto: emitirPresupuestoWrapper,
    obtenerPresupuesto: obtenerPresupuestoWrapper,
    listarObrasSociales: listarObrasSocialesWrapper,
    registrarAutorizacion: registrarAutorizacionWrapper,
    listarAutorizaciones: listarAutorizacionesWrapper,
    obtenerCuponPaciente: obtenerCuponPacienteWrapper,
    loading,
    error,
    clearError,
  };
}