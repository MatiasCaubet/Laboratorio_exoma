import { Card, SectionHeader, PasswordInput, Button } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { useState } from 'react';
import { validarContrasenaCliente, AYUDA_CONTRASENA } from '@/services/password';

export function CambiarContrasena() {
  const { user, cambiarContrasena } = useAuth();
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

    const errorContrasena = validarContrasenaCliente(newPassword);
    if (errorContrasena) {
      setError(errorContrasena);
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
            background: 'var(--color-warn-bg)', 
            border: '1px solid var(--color-warn-border)', 
            borderRadius: '4px',
            color: 'var(--color-warn-text)',
            fontSize: 'var(--text-sm)'
          }}>
            <strong>Acceso restringido:</strong> Su cuenta requiere cambio de contraseña obligatorio. 
            No podrá acceder a otras secciones hasta completar este paso.
          </div>
        )}
        <form onSubmit={handleChangePassword}>
          <PasswordInput
            label="Contraseña actual"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            required
            disabled={loading}
            autoComplete="current-password"
            showToggle
          />
          <PasswordInput
            label="Nueva contraseña"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
            disabled={loading}
            autoComplete="new-password"
            helperText={AYUDA_CONTRASENA}
            showToggle
          />
          <PasswordInput
            label="Confirmar nueva contraseña"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
            disabled={loading}
            autoComplete="new-password"
            showToggle
          />
          {error && <div className="alert alert-danger" style={{ marginBottom: '12px' }}>{error}</div>}
          {success && <div className="alert alert-info" style={{ marginBottom: '12px' }}>{success}</div>}
          <Button variant="primary" type="submit" isLoading={loading} style={{ width: '100%', marginTop: 'var(--space-lg)' }}>
            {isForced ? 'Actualizar y continuar' : 'Cambiar contraseña'}
          </Button>
        </form>
      </Card>
    </div>
  );
}