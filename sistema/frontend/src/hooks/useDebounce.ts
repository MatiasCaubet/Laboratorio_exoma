import { useEffect, useState } from 'react';

/** Valor que se actualiza recién cuando el usuario deja de escribir (filtros de listados, 300 ms). */
export function useDebounce<T>(valor: T, espera = 300): T {
  const [demorado, setDemorado] = useState(valor);
  useEffect(() => {
    const t = window.setTimeout(() => setDemorado(valor), espera);
    return () => window.clearTimeout(t);
  }, [valor, espera]);
  return demorado;
}
