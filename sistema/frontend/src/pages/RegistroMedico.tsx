import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { obtenerEspecialidades } from '@/services/auth';
import { Card, Button, Input, PasswordInput, SelectChips, SectionHeader } from '@/components/ui';
import { validarContrasenaCliente, AYUDA_CONTRASENA } from '@/services/password';

export function RegistroMedico() {
  const navigate = useNavigate();
  const { registerMedico } = useAuth();
  const [especialidades, setEspecialidades] = useState<Array<{ id_especialidad: number; nombre: string }>>([]);
  const [loadingEspecialidades, setLoadingEspecialidades] = useState(true);

  // Form state
  const [matricula, setMatricula] = useState('');
  const [especialidadesSeleccionadas, setEspecialidadesSeleccionadas] = useState<number[]>([]);
  const [nombre, setNombre] = useState('');
  const [apellido, setApellido] = useState('');
  const [telefono, setTelefono] = useState('');
  const [email, setEmail] = useState('');
  const [login, setLogin] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  // Cargar especialidades al montar
  useEffect(() => {
    const cargar = async () => {
      try {
        const data = await obtenerEspecialidades();
        setEspecialidades(data);
      } catch {
        setError('Error al cargar especialidades');
      } finally {
        setLoadingEspecialidades(false);
      }
    };
    cargar();
  }, []);

  const handleEspecialidadChange = (value: number[]) => {
    setEspecialidadesSeleccionadas(value);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    // Validaciones cliente
    if (!matricula.trim()) {
      setError('La matrícula es obligatoria');
      return;
    }
    if (especialidadesSeleccionadas.length === 0) {
      setError('Debe seleccionar al menos una especialidad');
      return;
    }
    if (!nombre.trim() || !apellido.trim()) {
      setError('Nombre y apellido son obligatorios');
      return;
    }
    if (!telefono.trim()) {
      setError('El teléfono es obligatorio');
      return;
    }
    if (!email.trim()) {
      setError('El email es obligatorio');
      return;
    }
    if (!login.trim()) {
      setError('El login es obligatorio');
      return;
    }
    if (!password) {
      setError('La contraseña es obligatoria');
      return;
    }
    if (password !== confirmPassword) {
      setError('Las contraseñas no coinciden');
      return;
    }
    // Misma prevalidación que el resto de las pantallas; el backend aplica la política completa.
    const errorContrasena = validarContrasenaCliente(password);
    if (errorContrasena) {
      setError(errorContrasena);
      return;
    }

    setSubmitting(true);

    try {
      await registerMedico({
        matricula: matricula.trim(),
        especialidades: especialidadesSeleccionadas,
        nombre: nombre.trim(),
        apellido: apellido.trim(),
        telefono: telefono.trim(),
        email: email.trim(),
        login: login.trim(),
        password,
      });
      navigate('/medico/estudios', { replace: true });
    } catch (err: unknown) {
      // El backend devuelve el motivo en `detail` (texto); ApiError lo expone en message.
      setError(err instanceof Error ? err.message : 'Error en el registro');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px' }}>
      <Card style={{ width: '100%', maxWidth: '600px' }}>
        <SectionHeader title="Registro de Médico tratante" subtitle="Laboratorio Central · Exoma Clínico" />
        <form onSubmit={handleSubmit}>
          <Input
            label="Matrícula"
            maxLength={50}
            type="text"
            value={matricula}
            onChange={(e) => setMatricula(e.target.value)}
            autoComplete="off"
            required
            disabled={submitting || loadingEspecialidades}
          />

          <div className="form-group" style={{ width: '100%' }}>
            <label className="lbl">Especialidades *</label>
            <SelectChips
              options={especialidades.map(e => ({ value: e.id_especialidad, label: e.nombre }))}
              value={especialidadesSeleccionadas}
              onChange={handleEspecialidadChange}
              disabled={submitting || loadingEspecialidades}
              required
              maxHeight="200px"
            />
            {loadingEspecialidades && (
              <p style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-xs)', marginTop: '4px' }}>Cargando especialidades...</p>
            )}
          </div>

          <div className="grid-2">
            <Input
              label="Nombre"
              maxLength={150}
              type="text"
              value={nombre}
              onChange={(e) => setNombre(e.target.value)}
              autoComplete="given-name"
              required
              disabled={submitting}
            />
            <Input
              label="Apellido"
              maxLength={150}
              type="text"
              value={apellido}
              onChange={(e) => setApellido(e.target.value)}
              autoComplete="family-name"
              required
              disabled={submitting}
            />
            <Input
              label="Teléfono"
              maxLength={30}
              type="tel"
              value={telefono}
              onChange={(e) => setTelefono(e.target.value)}
              autoComplete="tel"
              required
              disabled={submitting}
            />
            <Input
              label="Email"
              maxLength={254}
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              required
              disabled={submitting}
            />
          </div>

          <Input
            label="Login (usuario)"
            maxLength={150}
            type="text"
            value={login}
            onChange={(e) => setLogin(e.target.value)}
            autoComplete="username"
            required
            disabled={submitting}
          />

          <PasswordInput
            label="Contraseña"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="new-password"
            required
            disabled={submitting}
            showToggle
            helperText={AYUDA_CONTRASENA}
          />
          <PasswordInput
            label="Confirmar contraseña"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            autoComplete="new-password"
            required
            disabled={submitting}
            showToggle
          />

          {error && (
            <div className="alert alert-danger" style={{ marginBottom: '16px' }}>
              {error}
            </div>
          )}

          <Button type="submit" variant="primary" className="btn-primary" style={{ width: '100%', marginTop: 'var(--space-lg)' }} isLoading={submitting || loadingEspecialidades} disabled={loadingEspecialidades}>
            {loadingEspecialidades ? 'Cargando...' : 'Registrarse'}
          </Button>
        </form>
        <div style={{ marginTop: '16px', paddingTop: '16px', borderTop: '1px solid var(--color-divider)', textAlign: 'center', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
          <p>¿Ya tienes cuenta? <Link to="/login" style={{ color: 'var(--color-primary)', textDecoration: 'underline' }}>Inicia sesión</Link></p>
        </div>
      </Card>
    </div>
  );
}