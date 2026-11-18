import { Card, SectionHeader, Input, Button } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { useState } from 'react';

export function CambiarContrasena() {
  const { user, cambiarContrasena, logout } = useAuth();
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  const isForced = user?.debe_cambiar_contrasena === true;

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
      await cambiarContrasena(currentPassword, newPassword);
      setSuccess('Contraseña cambiada correctamente. Redirigiendo...');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      // La navegación se desbloquea automáticamente tras refreshUser en cambiarContrasena
      // Redirigir según rol tras breve delay
      setTimeout(() => {
        const roleHome: Record<string, string> = {
          medico: '/medico/estudios',
          paciente: '/paciente/presupuesto',
          administrativo: '/admin/bandeja',
          transportista: '/transportista/recorrido',
          bioinformatico: '/bioinformatico/bandeja',
          gerente: '/gerente/catalogo',
        };
        window.location.href = roleHome[user?.rol || ''] || '/';
      }, 1500);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al cambiar contraseña');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    // logout ya redirige a /login
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px' }}>
      <Card style={{ width: '100%', maxWidth: '500px' }}>
        <SectionHeader 
          title={isForced ? 'Primer acceso: Cambiar contraseña' : 'Cambiar contraseña'} 
          subtitle={isForced 
            ? 'Debe actualizar su contraseña inicial para continuar. Use una contraseña segura.' 
            : 'Laboratorio Central · Exoma Clínico'} 
        />
        {isForced && (
          <div style={{ 
            marginBottom: '16px', 
            padding: '12px', 
            background: '#FFF4CC', 
            border: '1px solid #D9B84A', 
            borderRadius: '4px',
            color: '#6B4F00',
            fontSize: '13px'
          }}>
            <strong>Acceso restringido:</strong> Su cuenta requiere cambio de contraseña obligatorio. 
            No podrá acceder a otras secciones hasta completar este paso.
          </div>
        )}
        <form onSubmit={handleChangePassword}>
          <Input
            label="Contraseña actual"
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
            disabled={loading}
            autoComplete="current-password"
          />
          <Input
            label="Nueva contraseña"
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
            disabled={loading}
            autoComplete="new-password"
            helperText="Mínimo 8 caracteres"
          />
          <Input
            label="Confirmar nueva contraseña"
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
            disabled={loading}
            autoComplete="new-password"
          />
          {error && <div className="alert alert-danger" style={{ marginBottom: '12px' }}>{error}</div>}
          {success && <div className="alert alert-info" style={{ marginBottom: '12px' }}>{success}</div>}
          <Button variant="primary" type="submit" isLoading={loading} style={{ width: '100%' }}>
            {isForced ? 'Actualizar y continuar' : 'Cambiar contraseña'}
          </Button>
        </form>
        {isForced && (
          <div style={{ marginTop: '16px', paddingTop: '16px', borderTop: '1px solid var(--color-divider)', textAlign: 'center', fontSize: '13px', color: '#666' }}>
            <button
              type="button"
              onClick={handleLogout}
              style={{
                background: 'transparent',
                border: 'none',
                color: '#0F5F63',
                textDecoration: 'underline',
                cursor: 'pointer',
                fontSize: '13px',
                padding: 0,
              }}
            >
              Cerrar sesión
            </button>
          </div>
        )}
      </Card>
    </div>
  );
}