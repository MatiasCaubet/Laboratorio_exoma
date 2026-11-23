import { useState, useCallback } from 'react';
import type {
  AltaEstudioPayload,
  EstudioOut,
  EstudioListOut,
  PatologiaOut,
} from '@/types';
import {
  darAltaEstudio,
  listarEstudios,
  obtenerEstudio,
  listarSintomas,
  listarPatologias,
} from '@/services/estudios';
import { ApiError } from '@/services/api';

interface UseEstudiosReturn {
  darAltaEstudio: (payload: AltaEstudioPayload) => Promise<EstudioOut | null>;
  listarEstudios: (params?: {
    estado?: string;
    patologia?: string;
    pagina?: number;
    por_pagina?: number;
  }) => Promise<{ items: EstudioListOut[]; count: number; page: number; page_size: number } | null>;
  obtenerEstudio: (idEstudio: number) => Promise<EstudioOut | null>;
  listarSintomas: (q: string, limite?: number) => Promise<{
    resultados: Array<{
      sctid: string;
      termino_preferido: string;
      estrategia: string;
      termino_coincidente: string | null;
      similitud: number | null;
      origen: string | null;
    }>;
    simulado: boolean;
  } | null>;
  listarPatologias: () => Promise<PatologiaOut[] | null>;
  loading: boolean;
  error: string | null;
  clearError: () => void;
}

export function useEstudios(): UseEstudiosReturn {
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

  const darAltaEstudioFn = useCallback(
    (payload: AltaEstudioPayload) => handleRequest(() => darAltaEstudio(payload)),
    [handleRequest]
  );

  const listarEstudiosFn = useCallback(
    (params?: {
      estado?: string;
      patologia?: string;
      pagina?: number;
      por_pagina?: number;
    }) => handleRequest(() => listarEstudios(params)),
    [handleRequest]
  );

  const obtenerEstudioFn = useCallback(
    (idEstudio: number) => handleRequest(() => obtenerEstudio(idEstudio)),
    [handleRequest]
  );

  const listarSintomasFn = useCallback(
    (q: string, limite?: number) => handleRequest(() => listarSintomas(q, limite ?? 10)),
    [handleRequest]
  );

  const listarPatologiasFn = useCallback(
    () => handleRequest(() => listarPatologias()),
    [handleRequest]
  );

  return {
    darAltaEstudio: darAltaEstudioFn,
    listarEstudios: listarEstudiosFn,
    obtenerEstudio: obtenerEstudioFn,
    listarSintomas: listarSintomasFn,
    listarPatologias: listarPatologiasFn,
    loading,
    error,
    clearError,
  };
}
