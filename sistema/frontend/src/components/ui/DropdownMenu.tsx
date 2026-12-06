import type { ReactNode } from 'react';
import {
  DropdownMenu as MenuRaiz, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator,
  DropdownMenuTrigger,
} from './shadcn/dropdown-menu';
import { cn } from '@/lib/utils';

interface DropdownMenuProps {
  /** Contenido del botón disparador. */
  trigger: ReactNode;
  triggerLabel: string;
  triggerClassName?: string;
  /** Ítems: `DropdownMenuItem` (con `asChild` para enlaces), `DropdownMenuLabel` y `DropdownMenuSeparator`. */
  children: ReactNode;
}

/** Menú desplegable de shadcn/ui: Esc y clic afuera cierran, flechas recorren, letras buscan. */
export function DropdownMenu({ trigger, triggerLabel, triggerClassName, children }: DropdownMenuProps) {
  return (
    <MenuRaiz modal={false}>
      <DropdownMenuTrigger className={cn('cursor-pointer', triggerClassName)} aria-label={triggerLabel}>
        {trigger}
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="min-w-64">
        {children}
      </DropdownMenuContent>
    </MenuRaiz>
  );
}

export { DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator };
