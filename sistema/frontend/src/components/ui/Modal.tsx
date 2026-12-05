import type { ReactNode } from 'react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './shadcn/dialog';
import { cn } from '@/lib/utils';

interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  /** Texto breve bajo el título (qué se hace en el diálogo). */
  description?: ReactNode;
  children: ReactNode;
  size?: 'sm' | 'md' | 'lg' | 'xl';
}

const ANCHO = { sm: 'sm:max-w-md', md: 'sm:max-w-xl', lg: 'sm:max-w-3xl', xl: 'sm:max-w-5xl' };

/** Diálogo modal de shadcn/ui (Radix): foco atrapado, Esc y clic afuera cierran, foco devuelto al cerrar. */
export function Modal({ isOpen, onClose, title, description, children, size = 'md' }: ModalProps) {
  return (
    <Dialog open={isOpen} onOpenChange={(abierto) => { if (!abierto) onClose(); }}>
      <DialogContent className={cn('max-h-[90vh] overflow-y-auto', ANCHO[size])}>
        <DialogHeader className={title ? undefined : 'sr-only'}>
          <DialogTitle>{title ?? 'Diálogo'}</DialogTitle>
          {description ? <DialogDescription>{description}</DialogDescription> : <DialogDescription className="sr-only">{title ?? 'Diálogo'}</DialogDescription>}
        </DialogHeader>
        {children}
      </DialogContent>
    </Dialog>
  );
}

interface ModalOverlayProps {
  isOpen: boolean;
  onClose: () => void;
  children: ReactNode;
}

export function ModalOverlay({ isOpen, onClose, children }: ModalOverlayProps) {
  return (
    <Modal isOpen={isOpen} onClose={onClose}>
      {children}
    </Modal>
  );
}
