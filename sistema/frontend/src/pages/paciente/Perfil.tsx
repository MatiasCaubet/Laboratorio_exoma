import { Card, SectionHeader, Input, PasswordInput, Button, Tag, Skeleton } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { useState, useEffect } from 'react';
import { validarContrasenaCliente, AYUDA_CONTRASENA } from '@/services/password';

export function Perfil() {
  const { obtenerPerfil, actualizarPerfil, cambiarContrasena } = useAuth();
  const [perfil, setPerfil] = useState<{
    dni: string;
    nombre: string;
    apellido: string;
    fecha_nacimiento: string;
    telefono: string | null;
    email: string | null;
    obra_social: string | null;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [saving, setSaving] = useState(false);

  // Form state for editable fields
  const [telefono, setTelefono] = useState('');
  const [email, setEmail] = useState('');

  // Change password state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [pwdError, setPwdError] = useState('');
  const [pwdSuccess, setPwdSuccess] = useState('');
  const [pwdLoading, setPwdLoading] = useState(false);

  // Carga el perfil una sola vez al montar: obtenerPerfil es estable (useCallback en useAuth),
  // así que refreshUser() no vuelve a pisar lo que el paciente está escribiendo.
  useEffect(() => {
    const cargarPerfil = async () => {
      try {
        const data = await obtenerPerfil();
        setPerfil(data);
        setTelefono(data.telefono || '');
        setEmail(data.email || '');
      } catch (err) {
        setError('Error al cargar el perfil');
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    cargarPerfil();
  }, [obtenerPerfil]);

  const handleSaveContact = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    // El email es el canal de credenciales y avisos: si el Paciente lo tenía, no puede vaciarlo.
    // Si nunca tuvo email («pacientes sin correo», caso abierto, Análisis §5 zona 24) puede
    // guardar solo el teléfono: el email no se envía y queda sin cambios.
    const emailIngresado = email.trim();
    if (!emailIngresado && perfil?.email) {
      setError('El email es obligatorio');
      return;
    }

    setSaving(true);
    try {
      // "" en teléfono lo vacía; un campo omitido queda sin cambios.
      const data = await actualizarPerfil({
        telefono: telefono.trim(),
        ...(emailIngresado ? { email: emailIngresado } : {}),
      });
      setPerfil(data);
      setTelefono(data.telefono || '');
      setEmail(data.email || '');
      setSuccess('Datos de contacto actualizados correctamente');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al actualizar perfil');
    } finally {
      setSaving(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwdError('');
    setPwdSuccess('');

    if (newPassword !== confirmPassword) {
      setPwdError('Las contraseñas no coinciden');
      return;
    }

    const errorContrasena = validarContrasenaCliente(newPassword);
    if (errorContrasena) {
      setPwdError(errorContrasena);
      return;
    }

    setPwdLoading(true);
    try {
      await cambiarContrasena(currentPassword, newPassword);
      setPwdSuccess('Contraseña cambiada correctamente');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      // refreshUser ya se llama dentro de cambiarContrasena en useAuth
    } catch (err) {
      setPwdError(err instanceof Error ? err.message : 'Error al cambiar contraseña');
    } finally {
      setPwdLoading(false);
    }
  };

  if (loading) {
    return (
      <div>
        <div className="page-header">
          <h1 className="page-title">Mis datos de contacto</h1>
          <Skeleton etiqueta="Cargando" />
        </div>
        <div style={{ display: 'flex', justifyContent: 'center', padding: '48px' }}>
          <div className="card" style={{ textAlign: 'center' }}>
            <Skeleton etiqueta="Cargando perfil" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Mis datos de contacto</h1>
        <p className="page-subtitle">Datos personales y seguridad de la cuenta.</p>
      </div>

      {perfil && (
        <Card>
          <SectionHeader title="Datos personales" tag={<Tag variant="bd">1 · BD: paciente</Tag>} />
          <div className="grid-2">
            <Input label="DNI" defaultValue={perfil.dni || '[DNI]'} readOnly />
            <Input label="Nombre" defaultValue={perfil.nombre || '[Nombre]'} readOnly />
            <Input label="Apellido" defaultValue={perfil.apellido || '[Apellido]'} readOnly />
            <Input label="Fecha de nacimiento" defaultValue={perfil.fecha_nacimiento || '[Fecha]'} readOnly />
            <Input label="Obra social" defaultValue={perfil.obra_social || 'Sin obra social asignada'} readOnly />
          </div>
        </Card>
      )}

      <Card>
        <SectionHeader title="Datos de contacto" tag={<Tag variant="bd">2 · PATCH /api/usuarios/perfil</Tag>} />
        <form onSubmit={handleSaveContact}>
          <div className="grid-2">
            <Input
              label="Teléfono"
              maxLength={30}
              type="tel"
              value={telefono}
              onChange={(e) => setTelefono(e.target.value)}
              autoComplete="tel"
              disabled={saving}
            />
            <Input
              label="Email"
              maxLength={254}
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              required={Boolean(perfil?.email)}
              disabled={saving}
            />
          </div>
          {error && <div className="alert alert-danger" style={{ marginBottom: '12px', marginTop: '12px' }}>{error}</div>}
          {success && <div className="alert alert-info" style={{ marginBottom: '12px', marginTop: '12px' }}>{success}</div>}
          <Button variant="primary" type="submit" isLoading={saving} style={{ width: '100%', marginTop: 'var(--space-lg)' }}>
            Guardar cambios
          </Button>
        </form>
      </Card>

      <Card>
        <SectionHeader title="Cambiar contraseña" tag={<Tag variant="bd">3 · POST /api/usuarios/cambiar-contrasena</Tag>} />
        <form onSubmit={handleChangePassword}>
          <PasswordInput
            label="Contraseña actual"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
            disabled={pwdLoading}
            showToggle
          />
          <PasswordInput
            label="Nueva contraseña"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
            disabled={pwdLoading}
            helperText={AYUDA_CONTRASENA}
            showToggle
          />
          <PasswordInput
            label="Confirmar nueva contraseña"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
            disabled={pwdLoading}
            showToggle
          />
          {pwdError && <div className="alert alert-danger" style={{ marginBottom: '12px' }}>{pwdError}</div>}
          {pwdSuccess && <div className="alert alert-info" style={{ marginBottom: '12px' }}>{pwdSuccess}</div>}
          <Button variant="primary" type="submit" isLoading={pwdLoading} style={{ width: '100%', marginTop: 'var(--space-lg)' }}>
            Cambiar contraseña
          </Button>
        </form>
        <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '12px' }}>
          Requiere sesión activa.
        </p>
      </Card>
    </div>
  );
}