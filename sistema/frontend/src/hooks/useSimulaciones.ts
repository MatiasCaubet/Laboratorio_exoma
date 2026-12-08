import { useEffect, useState } from 'react';
import { simulacionesService } from '@/services/simulaciones';

let consulta: Promise<boolean> | null = null;

/** Si el servidor tiene activadas las simulaciones de la demo. Se consulta una vez (solo con `consultar`) y se
 *  reutiliza la respuesta; si falla, se vuelve a consultar en el próximo uso. */
export function useSimulacionesActivas(consultar = true): boolean {
  const [activas, setActivas] = useState(false);
  useEffect(() => {
    if (!consultar) return undefined;
    consulta ??= simulacionesService.estado()
      .then((r) => r.activas)
      .catch(() => {
        consulta = null;
        return false;
      });
    let vigente = true;
    void consulta.then((valor) => {
      if (vigente) setActivas(valor);
    });
    return () => {
      vigente = false;
    };
  }, [consultar]);
  return consultar && activas;
}
