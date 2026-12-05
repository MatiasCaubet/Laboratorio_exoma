// Avisos breves no bloqueantes (shadcn Sonner) para confirmar que una acción terminó (Nielsen N1). El <Toaster/> se
// monta en layout/Shell.tsx. Los errores que requieren acción del usuario siguen mostrándose junto al formulario.
import { toast } from 'sonner';

export const avisarExito = (mensaje: string, detalle?: string) => toast.success(mensaje, { description: detalle });
export const avisarError = (mensaje: string, detalle?: string) => toast.error(mensaje, { description: detalle });
export const avisarInfo = (mensaje: string, detalle?: string) => toast.info(mensaje, { description: detalle });
