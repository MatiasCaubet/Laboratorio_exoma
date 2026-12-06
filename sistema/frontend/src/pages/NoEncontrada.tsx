// Ruta inexistente o error inesperado de una pantalla: explica qué pasó y ofrece volver al inicio (Nielsen N9, N3).
import { Link, isRouteErrorResponse, useRouteError } from 'react-router-dom';
import { Compass, TriangleAlert } from 'lucide-react';
import { Card } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { inicioDe } from '@/routes/inicio';

const CLASE_LINK_PRIMARIO =
  'inline-flex h-10 items-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground no-underline hover:text-primary-foreground hover:no-underline hover:opacity-90';

export function NoEncontrada() {
  const { user } = useAuth();
  return (
    <div className="flex w-full justify-center py-10">
      <Card className="flex w-full max-w-md flex-col items-center gap-3 text-center">
        <Compass className="size-10 text-[var(--color-border-dark)]" aria-hidden="true" />
        <h1 className="m-0 text-xl font-semibold">No encontramos esta página</h1>
        <p className="m-0 text-sm text-muted-foreground">
          Puede que el enlace esté mal escrito o que la página ya no exista.
        </p>
        <Link to={inicioDe(user)} className={CLASE_LINK_PRIMARIO}>Volver al inicio</Link>
      </Card>
    </div>
  );
}

/** Pantalla de error del router (errorElement): un fallo de una página no deja la aplicación en blanco. */
export function ErrorDePagina() {
  const error = useRouteError();
  const noExiste = isRouteErrorResponse(error) && error.status === 404;
  if (noExiste) return <NoEncontrada />;
  return (
    <div className="flex min-h-screen w-full items-center justify-center p-6">
      <Card className="flex w-full max-w-md flex-col items-center gap-3 text-center">
        <TriangleAlert className="size-10 text-[var(--color-warn-border)]" aria-hidden="true" />
        <h1 className="m-0 text-xl font-semibold">Algo salió mal en esta pantalla</h1>
        <p className="m-0 text-sm text-muted-foreground">
          No se perdió ningún dato guardado. Volvé al inicio y repetí la operación; si el problema sigue, avisá al equipo.
        </p>
        <Link to="/" className={CLASE_LINK_PRIMARIO}>Volver al inicio</Link>
      </Card>
    </div>
  );
}
