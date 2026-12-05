// Datos del Transportista: identificación como texto y acceso al cambio de contraseña (pantalla única, Mandel 3).
import { Link } from 'react-router-dom';
import { KeyRound } from 'lucide-react';
import { Card, DatoLectura, PageHeader, SectionHeader } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';

export function Perfil() {
  const { user } = useAuth();
  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Mis datos" description="Tus datos de acceso al sistema." />
      <Card>
        <SectionHeader title="Datos personales" />
        <dl className="m-0 grid gap-4 sm:grid-cols-2">
          <DatoLectura etiqueta="Nombre completo">{user?.nombre_completo || '—'}</DatoLectura>
          <DatoLectura etiqueta="Usuario"><span className="font-mono">{user?.login || '—'}</span></DatoLectura>
          <DatoLectura etiqueta="Email">{user?.email || '—'}</DatoLectura>
        </dl>
      </Card>
      <Card>
        <SectionHeader title="Seguridad" />
        <Link to="/cambiar-contrasena" className="inline-flex h-10 items-center gap-2 rounded-md border border-input px-4 text-sm font-medium text-foreground no-underline hover:bg-accent hover:text-foreground hover:no-underline">
          <KeyRound className="size-4" aria-hidden="true" /> Cambiar contraseña
        </Link>
      </Card>
    </div>
  );
}
