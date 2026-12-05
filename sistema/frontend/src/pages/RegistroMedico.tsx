import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { obtenerEspecialidades } from '@/services/auth';
import { Alert, Card, Button, Input, PasswordInput, SelectChips } from '@/components/ui';
import { validarContrasenaCliente, AYUDA_CONTRASENA } from '@/services/password';
import {
  LARGO, sinEspacios, soloNombre, soloTelefono, validarEmail, validarLogin, validarMatricula, validarNombre, validarTelefono,
} from '@/lib/validaciones';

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
        setError('No se pudieron cargar las especialidades. Recargá la página.');
      } finally {
        setLoadingEspecialidades(false);
      }
    };
    cargar();
  }, []);

  const handleEspecialidadChange = (value: number[]) => {
    setEspecialidadesSeleccionadas(value);
  };

  type Campo = 'matricula' | 'especialidades' | 'nombre' | 'apellido' | 'telefono' | 'email' | 'login' | 'password' | 'confirmar';
  const [errores, setErrores] = useState<Partial<Record<Campo, string>>>({});
  const limpiar = (campo: Campo) => setErrores((e) => ({ ...e, [campo]: undefined }));
  // Al salir de un campo con algo escrito, se valida ese campo.
  const alSalir = (campo: Campo, valor: string, validar: (v: string) => string | null) => () => {
    if (valor.trim()) setErrores((e) => ({ ...e, [campo]: validar(valor) ?? undefined }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    // Validación por campo (Nielsen N9): todos los errores juntos, cada uno junto a su campo.
    const nuevos: Partial<Record<Campo, string>> = {};
    const reglas: Array<[Campo, string | null]> = [
      ['matricula', validarMatricula(matricula)],
      ['especialidades', especialidadesSeleccionadas.length === 0 ? 'Elegí al menos una especialidad.' : null],
      ['nombre', validarNombre(nombre, 'tu nombre')],
      ['apellido', validarNombre(apellido, 'tu apellido')],
      ['telefono', validarTelefono(telefono)],
      ['email', validarEmail(email)],
      ['login', validarLogin(login)],
    ];
    reglas.forEach(([campo, error]) => { if (error) nuevos[campo] = error; });
    const errorContrasena = password ? validarContrasenaCliente(password) : 'Elegí una contraseña.';
    if (errorContrasena) nuevos.password = errorContrasena;
    if (password && password !== confirmPassword) nuevos.confirmar = 'Las contraseñas no coinciden.';
    setErrores(nuevos);
    if (Object.keys(nuevos).length) {
      window.setTimeout(() => document.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus(), 0);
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
      setError(err instanceof Error ? err.message : 'No se pudo crear la cuenta. Probá de nuevo.');
    } finally {
      setSubmitting(false);
    }
  };

  const bloqueado = submitting;
  return (
    <div className="flex w-full justify-center py-6">
      <Card className="w-full max-w-2xl">
        <div className="mb-5 flex flex-col gap-1">
          <h1 className="m-0 text-2xl font-semibold tracking-tight">Registro de médico tratante</h1>
          <p className="m-0 text-sm text-muted-foreground">Creá tu cuenta para dar de alta pacientes y estudios. Los campos con * son obligatorios.</p>
        </div>
        <form onSubmit={handleSubmit} className="flex flex-col gap-6" noValidate>
          <fieldset className="m-0 flex flex-col gap-4 border-0 p-0">
            <legend className="mb-3 text-sm font-semibold">Datos profesionales</legend>
            <Input label="Matrícula" maxLength={50} value={matricula} autoComplete="off" required disabled={bloqueado || loadingEspecialidades}
              onChange={(e) => { setMatricula(e.target.value); limpiar('matricula'); }} onBlur={alSalir('matricula', matricula, validarMatricula)} error={errores.matricula} />
            <SelectChips
              label="Especialidades"
              options={especialidades.map((x) => ({ value: x.id_especialidad, label: x.nombre }))}
              value={especialidadesSeleccionadas}
              onChange={(v) => { handleEspecialidadChange(v as number[]); limpiar('especialidades'); }}
              disabled={bloqueado || loadingEspecialidades}
              required
              placeholder={loadingEspecialidades ? 'Cargando especialidades…' : 'Elegí una o más'}
              error={errores.especialidades}
            />
          </fieldset>

          <fieldset className="m-0 flex flex-col gap-4 border-0 p-0">
            <legend className="mb-3 text-sm font-semibold">Datos de contacto</legend>
            <div className="grid gap-4 sm:grid-cols-2">
              <Input label="Nombre" maxLength={150} value={nombre} autoComplete="given-name" required disabled={bloqueado}
                onChange={(e) => { setNombre(soloNombre(e.target.value)); limpiar('nombre'); }} onBlur={alSalir('nombre', nombre, (v) => validarNombre(v, 'tu nombre'))} error={errores.nombre} />
              <Input label="Apellido" maxLength={150} value={apellido} autoComplete="family-name" required disabled={bloqueado}
                onChange={(e) => { setApellido(soloNombre(e.target.value)); limpiar('apellido'); }} onBlur={alSalir('apellido', apellido, (v) => validarNombre(v, 'tu apellido'))} error={errores.apellido} />
              <Input label="Teléfono" maxLength={30} type="tel" value={telefono} autoComplete="tel" required disabled={bloqueado}
                placeholder="221 456-7890" onChange={(e) => { setTelefono(soloTelefono(e.target.value)); limpiar('telefono'); }} onBlur={alSalir('telefono', telefono, validarTelefono)} error={errores.telefono} />
              <Input label="Email" maxLength={254} type="email" value={email} autoComplete="email" required disabled={bloqueado}
                placeholder="nombre@ejemplo.com" onChange={(e) => { setEmail(sinEspacios(e.target.value, LARGO.email)); limpiar('email'); }} onBlur={alSalir('email', email, validarEmail)} error={errores.email} />
            </div>
          </fieldset>

          <fieldset className="m-0 flex flex-col gap-4 border-0 p-0">
            <legend className="mb-3 text-sm font-semibold">Acceso al sistema</legend>
            <Input label="Nombre de usuario" maxLength={150} value={login} autoComplete="username" required disabled={bloqueado}
              helperText="Lo vas a usar para ingresar. Letras, números y @ . + - _, sin espacios. Distingue mayúsculas."
              onChange={(e) => { setLogin(sinEspacios(e.target.value, LARGO.login)); limpiar('login'); }} onBlur={alSalir('login', login, validarLogin)} error={errores.login} />
            <div className="grid gap-4 sm:grid-cols-2">
              <PasswordInput label="Contraseña" value={password} autoComplete="new-password" required disabled={bloqueado}
                helperText={AYUDA_CONTRASENA} onChange={(e) => { setPassword(e.target.value); limpiar('password'); }} error={errores.password} />
              <PasswordInput label="Repetí la contraseña" value={confirmPassword} autoComplete="new-password" required disabled={bloqueado}
                onChange={(e) => { setConfirmPassword(e.target.value); limpiar('confirmar'); }} error={errores.confirmar} />
            </div>
          </fieldset>

          {error && <Alert variant="danger">{error}</Alert>}

          <Button type="submit" variant="primary" size="lg" block isLoading={submitting} disabled={loadingEspecialidades}>
            Crear cuenta
          </Button>
        </form>
        <p className="m-0 mt-5 border-t border-[var(--color-divider)] pt-4 text-center text-sm text-muted-foreground">
          ¿Ya tenés cuenta? <Link to="/login" className="font-medium underline">Iniciá sesión</Link>
        </p>
      </Card>
    </div>
  );
}
