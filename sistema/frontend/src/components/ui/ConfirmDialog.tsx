import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from 'react';
import {
  AlertDialog, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader,
  AlertDialogTitle,
} from './shadcn/alert-dialog';
import { Button } from './Button';

export interface OpcionesConfirmar {
  titulo: string;
  /** Qué pasa si confirma, en lenguaje de uso (p. ej. «El lote queda sellado y ya no se puede reabrir»). */
  descripcion?: ReactNode;
  /** Verbo de la acción (p. ej. «Sellar lote»). Nunca «Aceptar» a secas. */
  confirmar: string;
  cancelar?: string;
  peligro?: boolean;
}

type Confirmar = (opciones: OpcionesConfirmar) => Promise<boolean>;

const Contexto = createContext<Confirmar | null>(null);

/** Diálogo de confirmación (shadcn AlertDialog) para acciones irreversibles. Reemplaza a `window.confirm`. */
export function ConfirmarProvider({ children }: { children: ReactNode }) {
  const [opciones, setOpciones] = useState<OpcionesConfirmar | null>(null);
  const resolver = useRef<(valor: boolean) => void>(() => undefined);

  const confirmar = useCallback<Confirmar>((nuevas) => {
    setOpciones(nuevas);
    return new Promise<boolean>((resolve) => {
      resolver.current = resolve;
    });
  }, []);

  const cerrar = (valor: boolean) => {
    resolver.current(valor);
    setOpciones(null);
  };

  return (
    <Contexto.Provider value={confirmar}>
      {children}
      <AlertDialog open={opciones !== null} onOpenChange={(abierto) => { if (!abierto) cerrar(false); }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{opciones?.titulo}</AlertDialogTitle>
            <AlertDialogDescription asChild={typeof opciones?.descripcion !== 'string'}>
              {typeof opciones?.descripcion === 'string' || !opciones?.descripcion
                ? opciones?.descripcion ?? ''
                : <div>{opciones.descripcion}</div>}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel className="h-10 cursor-pointer">{opciones?.cancelar ?? 'Cancelar'}</AlertDialogCancel>
            <Button variant={opciones?.peligro ? 'destructive' : 'primary'} onClick={() => cerrar(true)}>
              {opciones?.confirmar}
            </Button>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </Contexto.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useConfirmar(): Confirmar {
  const contexto = useContext(Contexto);
  if (!contexto) throw new Error('useConfirmar debe usarse dentro de ConfirmarProvider');
  return contexto;
}
