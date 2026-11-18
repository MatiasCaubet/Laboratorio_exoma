import { useState } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { Card, Button, Input, PasswordInput, SectionHeader } from '@/components/ui';

export function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const from = (location.state as { from?: Location })?.from?.pathname || '/';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);

    try {
      await login(username, password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Credenciales inválidas');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px' }}>
      <Card style={{ width: '100%', maxWidth: '400px' }}>
        <SectionHeader title="Iniciar sesión" subtitle="Laboratorio Central · Exoma Clínico" />
        <form onSubmit={handleSubmit}>
          <Input
            label="Usuario o email"
            type="text"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            required
            disabled={submitting}
          />
          <PasswordInput
            label="Contraseña"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
            disabled={submitting}
            showToggle
          />
          {error && (
            <div className="alert alert-danger" style={{ marginBottom: '16px' }}>
              {error}
            </div>
          )}
          <Button type="submit" variant="primary" className="btn-primary" style={{ width: '100%', marginTop: 'var(--space-lg)' }} isLoading={submitting}>
            Ingresar
          </Button>
        </form>
        <div style={{ marginTop: '16px', paddingTop: '16px', borderTop: '1px solid var(--color-divider)', textAlign: 'center', fontSize: '13px', color: '#666' }}>
          <p>¿Olvidó su contraseña?</p>
          <p>Contacte al administrador del sistema.</p>
          <p style={{ marginTop: '12px' }}>
            ¿No tienes cuenta? <Link to="/registro/medico" style={{ color: '#0F5F63', textDecoration: 'underline' }}>Regístrate como Médico</Link>
          </p>
        </div>
      </Card>
    </div>
  );
}