import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { obtenerEspecialidades } from '@/services/auth';
import { Card, Button, Input, SectionHeader } from '@/components/ui';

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

  const handleEspecialidadChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const selectedOptions = Array.from(e.target.selectedOptions);
    const values = selectedOptions.map(opt => Number(opt.value));
    setEspecialidadesSeleccionadas(values);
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
    // Validación básica de fortaleza (mínimo 8 chars, mayúscula, minúscula, número, especial)
    if (!/(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}/.test(password)) {
      setError('La contraseña debe tener al menos 8 caracteres, una mayúscula, una minúscula, un número y un carácter especial');
      return;
    }

    setSubmitting(true);

    try {
      await registerMedico({
        matricula: matricula.trim(),
        especialidades: especialidadesSeleccionadas,
        nombre: nombre.trim(),
        apellido: apellido.trim(),
        telefono: telefono.trim() || undefined,
        email: email.trim(),
        login: login.trim(),
        password,
      });
      navigate('/medico/estudios', { replace: true });
    } catch (_err: unknown) {
      const message = _err instanceof Error ? _err.message : 'Error en el registro';
      // Extraer detail del error si viene del backend
      if (message.includes('detail')) {
        try {
          const parsed = JSON.parse(message);
          setError(parsed.detail?.join?.(' ') || parsed.detail || 'Error en el registro');
        } catch {
          setError(message);
        }
      } else {
        setError(message);
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px' }}>
      <Card style={{ width: '100%', maxWidth: '500px' }}>
        <SectionHeader title="Registro de Médico" subtitle="Laboratorio Central · Exoma Clínico" />
        <form onSubmit={handleSubmit}>
          <Input
            label="Matrícula"
            type="text"
            value={matricula}
            onChange={(e) => setMatricula(e.target.value)}
            autoComplete="off"
            required
            disabled={submitting || loadingEspecialidades}
          />

          <div className="form-group" style={{ width: '100%' }}>
            <label htmlFor="especialidades" className="lbl">Especialidades <span style={{color: '#8F3E07'}}>*</span></label>
            <select
              id="especialidades"
              multiple
              className="in"
              disabled={submitting || loadingEspecialidades}
              style={{ minHeight: '120px' }}
              onChange={handleEspecialidadChange}
              required
            >
              {loadingEspecialidades ? (
                <option disabled>Cargando especialidades...</option>
              ) : (
                especialidades.map(esp => (
                  <option key={esp.id_especialidad} value={esp.id_especialidad} selected={especialidadesSeleccionadas.includes(esp.id_especialidad)}>
                    {esp.nombre}
                  </option>
                ))
              )}
            </select>
            <p style={{ color: '#666', fontSize: '12px', marginTop: '4px' }}>
              Mantenga Ctrl (Cmd en Mac) para seleccionar múltiples
            </p>
          </div>

          <Input
            label="Nombre"
            type="text"
            value={nombre}
            onChange={(e) => setNombre(e.target.value)}
            autoComplete="given-name"
            required
            disabled={submitting}
          />
          <Input
            label="Apellido"
            type="text"
            value={apellido}
            onChange={(e) => setApellido(e.target.value)}
            autoComplete="family-name"
            required
            disabled={submitting}
          />
          <Input
            label="Teléfono (opcional)"
            type="tel"
            value={telefono}
            onChange={(e) => setTelefono(e.target.value)}
            autoComplete="tel"
            disabled={submitting}
          />
          <Input
            label="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            required
            disabled={submitting}
          />
          <Input
            label="Login (usuario)"
            type="text"
            value={login}
            onChange={(e) => setLogin(e.target.value)}
            autoComplete="username"
            required
            disabled={submitting}
          />
          <Input
            label="Contraseña"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="new-password"
            required
            disabled={submitting}
            helperText="Mínimo 8 caracteres, mayúscula, minúscula, número y carácter especial"
          />
          <Input
            label="Confirmar contraseña"
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            autoComplete="new-password"
            required
            disabled={submitting}
          />

          {error && (
            <div className="alert alert-danger" style={{ marginBottom: '16px' }}>
              {error}
            </div>
          )}

          <Button type="submit" variant="primary" className="btn-primary" style={{ width: '100%' }} isLoading={submitting || loadingEspecialidades} disabled={loadingEspecialidades}>
            {loadingEspecialidades ? 'Cargando...' : 'Registrarse'}
          </Button>
        </form>
        <div style={{ marginTop: '16px', paddingTop: '16px', borderTop: '1px solid var(--color-divider)', textAlign: 'center', fontSize: '13px', color: '#666' }}>
          <p>¿Ya tienes cuenta? <Link to="/login" style={{ color: '#0F5F63', textDecoration: 'underline' }}>Inicia sesión</Link></p>
        </div>
      </Card>
    </div>
  );
}