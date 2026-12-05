// Cambio de contraseña. Forzado en el primer acceso (ESC-05): pantalla propia, sin menú, hasta completarlo.
// Voluntario: dentro del Shell, con migas y «Cancelar» para volver sin cambiar nada (Nielsen N3).
import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Button, Card, PageHeader, PasswordInput } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { validarContrasenaCliente, AYUDA_CONTRASENA } from '@/services/password';
import { inicioDe } from '@/routes/inicio';
import { avisarExito } from '@/lib/toast';

export function CambiarContrasena() {
  const { user, cambiarContrasena } = useAuth();
  const navigate = useNavigate();
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [errores, setErrores] = useState<{ actual?: string; nueva?: string; confirmar?: string; general?: string }>({});
  const [loading, setLoading] = useState(false);

  const isForced = user?.debe_cambiar_contrasena === true;
  const inicio = inicioDe(user);

  const handleChangePassword = async (e: FormEvent) => {
    e.preventDefault();
    const nuevos: typeof errores = {};
    const errorContrasena = validarContrasenaCliente(newPassword);
    if (errorContrasena) nuevos.nueva = errorContrasena;
    if (newPassword !== confirmPassword) nuevos.confirmar = 'Las contraseñas no coinciden.';
    setErrores(nuevos);
    if (Object.keys(nuevos).length) return;

    setLoading(true);
    try {
      await cambiarContrasena(currentPassword, newPassword);
      // cambiarContrasena ya refrescó la sesión: se vuelve al inicio del rol sin recargar la página.
      avisarExito('Contraseña cambiada', 'Ya podés seguir usando el sistema.');
      navigate(inicio, { replace: true });
    } catch (err) {
      setErrores({ general: err instanceof Error ? err.message : 'No se pudo cambiar la contraseña. Probá de nuevo.' });
    } finally {
      setLoading(false);
    }
  };

  const formulario = (
    <Card className="w-full max-w-lg">
      {isForced && (
        <Alert variant="warn">
          <strong>Primer acceso.</strong> Para proteger tu cuenta, cambiá la contraseña inicial. Después vas a poder usar
          todas las secciones.
        </Alert>
      )}
      <form onSubmit={handleChangePassword} className="flex flex-col gap-4" noValidate>
        <PasswordInput
          label="Contraseña actual"
          value={currentPassword}
          onChange={(e) => setCurrentPassword(e.target.value)}
          required
          disabled={loading}
          autoComplete="current-password"
          error={errores.actual}
        />
        <PasswordInput
          label="Nueva contraseña"
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          required
          disabled={loading}
          autoComplete="new-password"
          helperText={AYUDA_CONTRASENA}
          error={errores.nueva}
        />
        <PasswordInput
          label="Repetí la nueva contraseña"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          required
          disabled={loading}
          autoComplete="new-password"
          error={errores.confirmar}
        />
        {errores.general && <Alert variant="danger">{errores.general}</Alert>}
        <div className="mt-2 flex flex-wrap justify-end gap-2">
          {!isForced && (
            <Button type="button" variant="ghost" onClick={() => navigate(-1)} disabled={loading}>Cancelar</Button>
          )}
          <Button variant="primary" type="submit" isLoading={loading} block={isForced}>
            {isForced ? 'Guardar y continuar' : 'Cambiar contraseña'}
          </Button>
        </div>
      </form>
    </Card>
  );

  if (isForced) {
    return (
      <div className="flex w-full flex-col items-center gap-4 py-6">
        <div className="w-full max-w-lg">
          <PageHeader title="Cambiá tu contraseña" description="Es el único paso pendiente para empezar a usar GenomIT." />
        </div>
        {formulario}
      </div>
    );
  }

  return (
    <>
      <PageHeader
        title="Cambiar contraseña"
        description="La nueva contraseña reemplaza a la actual en todos tus dispositivos."
        breadcrumbs={[{ label: 'Inicio', to: inicio }, { label: 'Mi perfil', to: '/mi-perfil' }, { label: 'Cambiar contraseña' }]}
      />
      {formulario}
    </>
  );
}
