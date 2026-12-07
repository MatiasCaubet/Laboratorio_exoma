import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Button, Card, Input, PageHeader, PasswordInput, Select } from '@/components/ui';
import { ApiError } from '@/services/api';
import { obtenerProvinciasDisponibles, registroTransportista } from '@/services/auth';
import { validarContrasenaCliente, AYUDA_CONTRASENA } from '@/services/password';
import {
  LARGO, sinEspacios, soloNombre, soloTelefono, validarEmail, validarLogin, validarNombre, validarTelefono,
} from '@/lib/validaciones';
import type { ProvinciaOut } from '@/types';

const FORMULARIO_VACIO = {
  login: '', nombre: '', apellido: '', telefono: '', email: '', password: '', confirmar: '', id_provincia: '',
};
type Campo = keyof typeof FORMULARIO_VACIO;
type Errores = Partial<Record<Campo, string>>;

export function AltaTransportista() {
  const navigate = useNavigate();
  const [form, setForm] = useState(FORMULARIO_VACIO);
  const [provincias, setProvincias] = useState<ProvinciaOut[]>([]);
  const [cargandoProvincias, setCargandoProvincias] = useState(true);
  const [errorProvincias, setErrorProvincias] = useState<string | null>(null);
  const [errores, setErrores] = useState<Errores>({});
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  const cargarProvincias = useCallback(async () => {
    setCargandoProvincias(true);
    setErrorProvincias(null);
    try {
      setProvincias(await obtenerProvinciasDisponibles());
    } catch (e) {
      setErrorProvincias(e instanceof ApiError ? e.detail : 'No se pudieron cargar las provincias.');
    } finally {
      setCargandoProvincias(false);
    }
  }, []);

  useEffect(() => {
    obtenerProvinciasDisponibles()
      .then(setProvincias)
      .catch((e) => setErrorProvincias(e instanceof ApiError ? e.detail : 'No se pudieron cargar las provincias.'))
      .finally(() => setCargandoProvincias(false));
  }, [cargarProvincias]);

  const cambiar = (campo: Campo, valor: string) => {
    setForm((actual) => ({ ...actual, [campo]: valor }));
    setErrores((actual) => ({ ...actual, [campo]: undefined }));
    setExito(null);
  };

  const alSalir = (campo: Campo, validar: (valor: string) => string | null) => () => {
    const valor = form[campo];
    if (valor.trim()) setErrores((actual) => ({ ...actual, [campo]: validar(valor) ?? undefined }));
  };

  const validar = (): Errores => {
    const nuevos: Errores = {};
    const reglas: Array<[Campo, string | null]> = [
      ['login', validarLogin(form.login)],
      ['nombre', validarNombre(form.nombre, 'el nombre')],
      ['apellido', validarNombre(form.apellido, 'el apellido')],
      ['telefono', validarTelefono(form.telefono)],
      ['email', validarEmail(form.email)],
      ['password', validarContrasenaCliente(form.password)],
      ['confirmar', form.password !== form.confirmar ? 'Las contraseñas no coinciden.' : null],
      ['id_provincia', form.id_provincia ? null : 'Elegí una provincia.'],
    ];
    reglas.forEach(([campo, mensaje]) => { if (mensaje) nuevos[campo] = mensaje; });
    return nuevos;
  };

  const guardar = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setExito(null);
    const nuevos = validar();
    setErrores(nuevos);
    if (Object.keys(nuevos).length) {
      window.setTimeout(() => document.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus(), 0);
      return;
    }
    setGuardando(true);
    try {
      const usuario = await registroTransportista({
        login: form.login.trim(),
        password: form.password,
        nombre: form.nombre.trim(),
        apellido: form.apellido.trim(),
        telefono: form.telefono.trim(),
        email: form.email.trim(),
        id_provincia: Number(form.id_provincia),
      });
      const provincia = provincias.find((p) => String(p.id_provincia) === form.id_provincia);
      setExito(`Transportista ${usuario.nombre_completo} dado de alta en ${provincia?.nombre ?? 'la provincia elegida'}. Debe cambiar la contraseña en su primer acceso.`);
      setForm(FORMULARIO_VACIO);
      setErrores({});
      await cargarProvincias();
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : 'No se pudo dar de alta al transportista.');
    } finally {
      setGuardando(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title="Alta de transportista"
        description="Creá la cuenta y asignale una provincia libre. El transportista deberá cambiar la contraseña inicial en su primer acceso."
        breadcrumbs={[{ label: 'Bandeja de actividades pendientes', to: '/admin/bandeja' }, { label: 'Alta de transportista' }]}
      />

      {error && <Alert variant="danger">{error}</Alert>}
      {exito && <Alert variant="success">{exito}</Alert>}

      <Card>
        <form onSubmit={guardar} className="flex flex-col gap-6" noValidate>
          <fieldset className="m-0 flex flex-col gap-4 border-0 p-0">
            <legend className="mb-3 text-sm font-semibold">Datos personales</legend>
            <div className="grid gap-4 sm:grid-cols-2">
              <Input label="Nombre" required maxLength={LARGO.nombre} value={form.nombre} autoComplete="given-name"
                onChange={(e) => cambiar('nombre', soloNombre(e.target.value))} onBlur={alSalir('nombre', (v) => validarNombre(v, 'el nombre'))}
                error={errores.nombre} disabled={guardando} />
              <Input label="Apellido" required maxLength={LARGO.nombre} value={form.apellido} autoComplete="family-name"
                onChange={(e) => cambiar('apellido', soloNombre(e.target.value))} onBlur={alSalir('apellido', (v) => validarNombre(v, 'el apellido'))}
                error={errores.apellido} disabled={guardando} />
              <Input label="Teléfono" required type="tel" maxLength={LARGO.telefono} value={form.telefono} autoComplete="tel"
                placeholder="221 456-7890" onChange={(e) => cambiar('telefono', soloTelefono(e.target.value))}
                onBlur={alSalir('telefono', validarTelefono)} error={errores.telefono} disabled={guardando} />
              <Input label="Email" required type="email" maxLength={LARGO.email} value={form.email} autoComplete="email"
                placeholder="nombre@ejemplo.com" onChange={(e) => cambiar('email', sinEspacios(e.target.value, LARGO.email))}
                onBlur={alSalir('email', validarEmail)} error={errores.email} disabled={guardando} />
            </div>
          </fieldset>

          <fieldset className="m-0 flex flex-col gap-4 border-0 p-0">
            <legend className="mb-3 text-sm font-semibold">Acceso al sistema</legend>
            <Input label="Nombre de usuario" required maxLength={LARGO.login} value={form.login} autoComplete="username"
              helperText="Letras, números y @ . + - _, sin espacios. Distingue mayúsculas."
              onChange={(e) => cambiar('login', sinEspacios(e.target.value, LARGO.login))}
              onBlur={alSalir('login', validarLogin)} error={errores.login} disabled={guardando} />
            <div className="grid gap-4 sm:grid-cols-2">
              <PasswordInput label="Contraseña inicial" required value={form.password} autoComplete="new-password"
                helperText={AYUDA_CONTRASENA} onChange={(e) => cambiar('password', e.target.value)}
                error={errores.password} disabled={guardando} />
              <PasswordInput label="Repetí la contraseña" required value={form.confirmar} autoComplete="new-password"
                onChange={(e) => cambiar('confirmar', e.target.value)} error={errores.confirmar} disabled={guardando} />
            </div>
          </fieldset>

          <fieldset className="m-0 flex flex-col gap-4 border-0 p-0">
            <legend className="mb-3 text-sm font-semibold">Cobertura</legend>
            <Select
              label="Provincia"
              required
              options={provincias.map((p) => ({ value: String(p.id_provincia), label: p.nombre }))}
              value={form.id_provincia}
              onValueChange={(valor) => cambiar('id_provincia', valor)}
              placeholder={cargandoProvincias ? 'Cargando provincias…' : 'Elegí una provincia libre'}
              error={errores.id_provincia}
              disabled={guardando || cargandoProvincias || provincias.length === 0}
            />
            {errorProvincias && (
              <Alert variant="danger">
                {errorProvincias} <Button type="button" size="sm" onClick={() => void cargarProvincias()}>Reintentar</Button>
              </Alert>
            )}
            {!cargandoProvincias && !errorProvincias && provincias.length === 0 && (
              <p className="m-0 text-sm text-muted-foreground">No hay provincias libres para asignar.</p>
            )}
          </fieldset>

          <div className="flex flex-wrap justify-end gap-3">
            <Button type="button" variant="ghost" onClick={() => navigate('/admin/bandeja')} disabled={guardando}>
              Cancelar
            </Button>
            <Button type="submit" variant="primary" size="lg" isLoading={guardando}
              disabled={cargandoProvincias || provincias.length === 0}>
              Crear transportista
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
