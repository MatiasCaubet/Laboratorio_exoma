// Datos de contacto del Paciente. Los datos personales se muestran como texto (no son editables); teléfono y email
// sí. La contraseña se cambia desde una sola pantalla, enlazada acá (Mandel 3, Nielsen N4).
import { useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { KeyRound } from 'lucide-react';
import { Alert, Button, Card, DatoLectura, Input, PageHeader, SectionHeader, Skeleton } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { avisarExito } from '@/lib/toast';
import { fecha } from '@/lib/formato';
import { LARGO, sinEspacios, soloTelefono, validarEmail, validarTelefono } from '@/lib/validaciones';

interface PerfilPaciente {
  dni: string;
  nombre: string;
  apellido: string;
  fecha_nacimiento: string;
  telefono: string | null;
  email: string | null;
  obra_social: string | null;
}

export function Perfil() {
  const { obtenerPerfil, actualizarPerfil } = useAuth();
  const [perfil, setPerfil] = useState<PerfilPaciente | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [errorEmail, setErrorEmail] = useState('');
  const [errorTelefono, setErrorTelefono] = useState('');
  const [saving, setSaving] = useState(false);
  const [telefono, setTelefono] = useState('');
  const [email, setEmail] = useState('');

  // Carga el perfil una sola vez: obtenerPerfil es estable, así no pisa lo que el paciente está escribiendo.
  useEffect(() => {
    obtenerPerfil()
      .then((data) => {
        setPerfil(data);
        setTelefono(data.telefono || '');
        setEmail(data.email || '');
      })
      .catch(() => setError('No se pudieron cargar tus datos. Recargá la página.'))
      .finally(() => setLoading(false));
  }, [obtenerPerfil]);

  const cambios = Boolean(perfil) && (telefono !== (perfil?.telefono || '') || email !== (perfil?.email || ''));

  const guardar = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setErrorEmail('');
    // El email es el canal de credenciales y avisos: si el Paciente lo tenía, no puede vaciarlo.
    // Sin email previo («pacientes sin correo», caso abierto, Análisis §5 zona 24) puede guardar solo el teléfono.
    const emailIngresado = email.trim();
    if (!emailIngresado && perfil?.email) {
      setErrorEmail('Ingresá un email: es donde recibís tus avisos.');
      return;
    }
    // El email es obligatorio si ya lo tenía; el teléfono se puede vaciar. Si están escritos, tienen que ser válidos.
    const eEmail = validarEmail(emailIngresado, Boolean(perfil?.email));
    const eTelefono = validarTelefono(telefono, false);
    setErrorEmail(eEmail ?? '');
    setErrorTelefono(eTelefono ?? '');
    if (eEmail || eTelefono) return;
    setSaving(true);
    try {
      // "" en teléfono lo vacía; un campo omitido queda sin cambios.
      const data = await actualizarPerfil({ telefono: telefono.trim(), ...(emailIngresado ? { email: emailIngresado } : {}) });
      setPerfil(data);
      setTelefono(data.telefono || '');
      setEmail(data.email || '');
      avisarExito('Datos de contacto actualizados');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudieron guardar los cambios.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Mis datos de contacto" description="Revisá tus datos y mantené actualizados tu teléfono y tu email." />

      {loading ? <Card><Skeleton etiqueta="Cargando tus datos" lineas={5} /></Card> : (
        <>
          {perfil && (
            <Card>
              <SectionHeader title="Datos personales" subtitle="Si algún dato es incorrecto, pedile a tu médico que lo corrija." />
              <dl className="m-0 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <DatoLectura etiqueta="Nombre y apellido">{perfil.nombre} {perfil.apellido}</DatoLectura>
                <DatoLectura etiqueta="DNI">{perfil.dni || '—'}</DatoLectura>
                <DatoLectura etiqueta="Fecha de nacimiento">{fecha(perfil.fecha_nacimiento)}</DatoLectura>
                <DatoLectura etiqueta="Obra social">{perfil.obra_social || 'Sin obra social'}</DatoLectura>
              </dl>
            </Card>
          )}

          <Card>
            <SectionHeader title="Contacto" />
            <form onSubmit={guardar} className="flex flex-col gap-4" noValidate>
              <div className="grid gap-4 sm:grid-cols-2">
                <Input label="Teléfono" maxLength={LARGO.telefono} type="tel" value={telefono} placeholder="221 456-7890"
                  onChange={(e) => { setTelefono(soloTelefono(e.target.value)); setErrorTelefono(''); }}
                  onBlur={() => setErrorTelefono(validarTelefono(telefono, false) ?? '')}
                  autoComplete="tel" disabled={saving} error={errorTelefono} />
                <Input label="Email" maxLength={LARGO.email} type="email" value={email} placeholder="nombre@ejemplo.com"
                  onChange={(e) => { setEmail(sinEspacios(e.target.value, LARGO.email)); setErrorEmail(''); }}
                  onBlur={() => setErrorEmail(validarEmail(email, Boolean(perfil?.email)) ?? '')}
                  autoComplete="email" required={Boolean(perfil?.email)} disabled={saving} error={errorEmail}
                  helperText="Ahí te llegan los avisos de tus estudios." />
              </div>
              {error && <Alert variant="danger">{error}</Alert>}
              <div className="flex justify-end gap-2">
                <Button variant="ghost" disabled={!cambios || saving}
                  onClick={() => { setTelefono(perfil?.telefono || ''); setEmail(perfil?.email || ''); setErrorEmail(''); }}>
                  Descartar cambios
                </Button>
                <Button variant="primary" type="submit" isLoading={saving} disabled={!cambios}>Guardar cambios</Button>
              </div>
            </form>
          </Card>

          <Card>
            <SectionHeader title="Seguridad" />
            <p className="m-0 mb-3 text-sm text-muted-foreground">Cambiá tu contraseña cuando quieras.</p>
            <Link to="/cambiar-contrasena" className="inline-flex h-10 items-center gap-2 rounded-md border border-input px-4 text-sm font-medium text-foreground no-underline hover:bg-accent hover:text-foreground hover:no-underline">
              <KeyRound className="size-4" aria-hidden="true" /> Cambiar contraseña
            </Link>
          </Card>
        </>
      )}
    </div>
  );
}
