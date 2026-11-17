import { Card, SectionHeader, Input, Button, Tag } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { cambiarContrasena } from '@/services/auth';
import { useState } from 'react';

export function Perfil() {
  const { user } = useAuth();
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

    if (newPassword.length < 8) {
      setError('La contraseña debe tener al menos 8 caracteres');
      return;
    }

    setLoading(true);
    try {
      await cambiarContrasena({ password_actual: currentPassword, password_nueva: newPassword });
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
      <header style={{ padding: '16px', background: '#12313A', color: '#FFFFFF', display: 'flex', flexDirection: 'column', gap: '4px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontWeight: 600, fontSize: '15px' }}>Mi perfil</span>
          <Tag variant="pend">MAQUETA</Tag>
        </div>
        <span style={{ fontSize: '12px', color: '#C9DEDC' }}>Transportista · [Provincia]</span>
      </header>

      <Card>
        <SectionHeader title="Datos personales" tag={<Tag variant="bd">1 · BD: transportista</Tag>} />
        <div className="grid-2">
          <Input label="Usuario" defaultValue={user?.username || '[usuario]'} readOnly />
          <Input label="Nombre completo" defaultValue={user?.nombre_completo || '[Nombre Apellido]'} readOnly />
          <Input label="Email" type="email" defaultValue={user?.email || '[email]'} readOnly />
          <Input label="Provincia" defaultValue="[Provincia]" readOnly />
        </div>
      </Card>

      <Card>
        <SectionHeader title="Cambiar contraseña" tag={<Tag variant="bd">2 · BD: usuario</Tag>} />
        <form onSubmit={handleChangePassword}>
          <Input
            label="Contraseña actual"
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
            disabled={loading}
          />
          <Input
            label="Nueva contraseña"
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
            disabled={loading}
            helperText="Mínimo 8 caracteres"
          />
          <Input
            label="Confirmar nueva contraseña"
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
            disabled={loading}
          />
          {error && <div className="alert alert-danger" style={{ marginBottom: '12px' }}>{error}</div>}
          {success && <div className="alert alert-info" style={{ marginBottom: '12px' }}>{success}</div>}
          <Button variant="primary" type="submit" isLoading={loading} style={{ width: '100%' }}>
            Cambiar contraseña
          </Button>
        </form>
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '12px' }}>
          <Tag variant="bd">3 · POST /api/usuarios/cambiar-contrasena</Tag> Requiere sesión activa.
        </p>
      </Card>
    </div>
  );
}