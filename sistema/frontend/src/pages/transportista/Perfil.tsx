import { Card, SectionHeader, Input, PasswordInput, Button } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { useState } from 'react';
import { validarContrasenaCliente, AYUDA_CONTRASENA } from '@/services/password';

export function Perfil() {
  const { user, cambiarContrasena } = useAuth();
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    if (newPassword !== confirmPassword) {
      setError('Las contraseñas no coinciden');
      return;
    }

    const errorContrasena = validarContrasenaCliente(newPassword);
    if (errorContrasena) {
      setError(errorContrasena);
      return;
    }

    setLoading(true);
    try {
      await cambiarContrasena(currentPassword, newPassword);
      setSuccess('Contraseña cambiada correctamente');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al cambiar contraseña');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      <header style={{ padding: '16px', background: 'var(--color-header)', color: '#FFFFFF', display: 'flex', flexDirection: 'column', gap: '4px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontWeight: 600, fontSize: '0.9375rem' }}>Mis datos</span>
        </div>
        <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-light)' }}>Transportista</span>
      </header>

      <Card>
        <SectionHeader title="Datos personales" />
        <div className="grid-2">
          <Input label="Usuario" defaultValue={user?.login || '—'} readOnly />
          <Input label="Nombre completo" defaultValue={user?.nombre_completo || '—'} readOnly />
          <Input label="Email" type="email" defaultValue={user?.email || '—'} readOnly />
          <Input label="Provincia" defaultValue="—" readOnly />
        </div>
      </Card>

      <Card>
        <SectionHeader title="Cambiar contraseña" />
        <form onSubmit={handleChangePassword}>
          <PasswordInput
            label="Contraseña actual"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
            disabled={loading}
            showToggle
          />
          <PasswordInput
            label="Nueva contraseña"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
            disabled={loading}
            helperText={AYUDA_CONTRASENA}
            showToggle
          />
          <PasswordInput
            label="Confirmar nueva contraseña"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
            disabled={loading}
            showToggle
          />
          {error && <div className="alert alert-danger" style={{ marginBottom: '12px' }}>{error}</div>}
          {success && <div className="alert alert-info" style={{ marginBottom: '12px' }}>{success}</div>}
          <Button variant="primary" type="submit" isLoading={loading} style={{ width: '100%', marginTop: 'var(--space-lg)' }}>
            Cambiar contraseña
          </Button>
        </form>
      </Card>
    </div>
  );
}