import { Card, SectionHeader, Input, Button, Tag } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { useState, useEffect } from 'react';

export function Perfil() {
  const { obtenerPerfil, actualizarPerfil, refreshUser } = useAuth();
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

  // Load profile on mount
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
    setSaving(true);

    try {
      const data = await actualizarPerfil({
        telefono: telefono.trim() || null,
        email: email.trim() || null,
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

    if (newPassword.length < 8) {
      setPwdError('La contraseña debe tener al menos 8 caracteres');
      return;
    }

    setPwdLoading(true);
    try {
      await (await import('@/services/auth')).cambiarContrasena({ password_actual: currentPassword, password_nueva: newPassword });
      setPwdSuccess('Contraseña cambiada correctamente');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      // Refrescar usuario para actualizar flag debe_cambiar_contrasena
      await refreshUser();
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
          <h1 className="page-title">Mi perfil</h1>
          <p className="page-subtitle">Cargando...</p>
        </div>
        <div style={{ display: 'flex', justifyContent: 'center', padding: '48px' }}>
          <div className="card" style={{ textAlign: 'center' }}>
            <div className="sec">Cargando perfil...</div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Mi perfil</h1>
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
              type="tel"
              value={telefono}
              onChange={(e) => setTelefono(e.target.value)}
              autoComplete="tel"
              disabled={saving}
            />
            <Input
              label="Email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              disabled={saving}
            />
          </div>
          {error && <div className="alert alert-danger" style={{ marginBottom: '12px', marginTop: '12px' }}>{error}</div>}
          {success && <div className="alert alert-info" style={{ marginBottom: '12px', marginTop: '12px' }}>{success}</div>}
          <Button variant="primary" type="submit" isLoading={saving} style={{ width: '100%' }}>
            Guardar cambios
          </Button>
        </form>
      </Card>

      <Card>
        <SectionHeader title="Cambiar contraseña" tag={<Tag variant="bd">3 · POST /api/usuarios/cambiar-contrasena</Tag>} />
        <form onSubmit={handleChangePassword}>
          <Input
            label="Contraseña actual"
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
            disabled={pwdLoading}
          />
          <Input
            label="Nueva contraseña"
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
            disabled={pwdLoading}
            helperText="Mínimo 8 caracteres"
          />
          <Input
            label="Confirmar nueva contraseña"
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
            disabled={pwdLoading}
          />
          {pwdError && <div className="alert alert-danger" style={{ marginBottom: '12px' }}>{pwdError}</div>}
          {pwdSuccess && <div className="alert alert-info" style={{ marginBottom: '12px' }}>{pwdSuccess}</div>}
          <Button variant="primary" type="submit" isLoading={pwdLoading} style={{ width: '100%' }}>
            Cambiar contraseña
          </Button>
        </form>
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '12px' }}>
          Requiere sesión activa.
        </p>
      </Card>
    </div>
  );
}