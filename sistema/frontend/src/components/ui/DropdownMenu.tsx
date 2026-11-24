import { useEffect, useId, useRef, useState, type KeyboardEvent, type MouseEvent as EventoMouse, type ReactNode } from 'react';

interface DropdownMenuProps {
  /** Contenido del botón disparador. */
  trigger: ReactNode;
  triggerLabel: string;
  triggerClassName?: string;
  /** Ítems con role="menuitem"; activar cualquiera cierra el menú. */
  children: ReactNode;
}

/** Menú desplegable accesible: aria-expanded, Esc y clic afuera cierran, flechas recorren los ítems. */
export function DropdownMenu({ trigger, triggerLabel, triggerClassName = 'btn', children }: DropdownMenuProps) {
  const [abierto, setAbierto] = useState(false);
  const contenedor = useRef<HTMLDivElement>(null);
  const boton = useRef<HTMLButtonElement>(null);
  const panelId = `menu${useId().replace(/:/g, '')}`;

  const items = () => Array.from(contenedor.current?.querySelectorAll<HTMLElement>('[role="menuitem"]') ?? []);

  const cerrarMenu = () => {
    setAbierto(false);
    boton.current?.focus();
  };

  const alActivarItem = (e: EventoMouse<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest('[role="menuitem"]')) setAbierto(false);
  };

  useEffect(() => {
    if (!abierto) return undefined;
    contenedor.current?.querySelector<HTMLElement>('[role="menuitem"]')?.focus();
    const alClicAfuera = (e: MouseEvent) => {
      if (contenedor.current && !contenedor.current.contains(e.target as Node)) setAbierto(false);
    };
    document.addEventListener('mousedown', alClicAfuera);
    return () => document.removeEventListener('mousedown', alClicAfuera);
  }, [abierto]);

  const alTeclear = (e: KeyboardEvent<HTMLDivElement>) => {
    if (!abierto) return;
    if (e.key === 'Escape') {
      e.preventDefault();
      cerrarMenu();
      return;
    }
    if (e.key === 'Tab') {
      setAbierto(false);
      return;
    }
    const lista = items();
    const indice = lista.indexOf(document.activeElement as HTMLElement);
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      const paso = e.key === 'ArrowDown' ? 1 : -1;
      lista[(indice + paso + lista.length) % lista.length]?.focus();
    } else if (e.key === 'Home' || e.key === 'End') {
      e.preventDefault();
      (e.key === 'Home' ? lista[0] : lista[lista.length - 1])?.focus();
    }
  };

  return (
    <div className="menu" ref={contenedor} onKeyDown={alTeclear}>
      <button
        ref={boton}
        type="button"
        className={triggerClassName}
        aria-haspopup="menu"
        aria-expanded={abierto}
        aria-controls={abierto ? panelId : undefined}
        aria-label={triggerLabel}
        onClick={() => setAbierto((a) => !a)}
      >
        {trigger}
      </button>
      {abierto && (
        <div id={panelId} className="menu-panel" role="menu" aria-label={triggerLabel} onClick={alActivarItem}>
          {children}
        </div>
      )}
    </div>
  );
}
