import { useEffect } from 'react';
import { useBlocker } from 'react-router-dom';
import { useConfirmar } from '@/components/ui';

/** Pide confirmación antes de salir de una pantalla con cambios sin guardar: al navegar dentro de la app (diálogo
 *  propio) y al cerrar o recargar la pestaña (aviso del navegador). Nielsen N3 y N5. */
export function useAvisoCambiosSinGuardar(hayCambios: boolean) {
  const confirmar = useConfirmar();
  const bloqueo = useBlocker(({ currentLocation, nextLocation }) =>
    hayCambios && currentLocation.pathname !== nextLocation.pathname);

  useEffect(() => {
    if (bloqueo.state !== 'blocked') return;
    void confirmar({
      titulo: '¿Salir sin guardar?',
      descripcion: 'Tenés cambios sin guardar en esta pantalla. Si salís, se pierden.',
      confirmar: 'Salir sin guardar',
      cancelar: 'Seguir editando',
      peligro: true,
    }).then((salir) => (salir ? bloqueo.proceed() : bloqueo.reset()));
  }, [bloqueo, confirmar]);

  useEffect(() => {
    if (!hayCambios) return undefined;
    const avisar = (e: BeforeUnloadEvent) => {
      e.preventDefault();
    };
    window.addEventListener('beforeunload', avisar);
    return () => window.removeEventListener('beforeunload', avisar);
  }, [hayCambios]);
}
