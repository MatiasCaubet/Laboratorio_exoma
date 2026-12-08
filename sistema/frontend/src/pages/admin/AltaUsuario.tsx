// Alta de usuario (Administrativo): Gerente médico, Transportista, Bioinformático o Director/a del laboratorio.
// Primero se elige el rol; la provincia aparece solo para el Transportista. Validación al salir de cada campo, foco
// en el primer error y resultado visible (Nielsen N1, N5, N9; Mandel 1 y 3).
import { useEffect, useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Button, Card, Input, PageHeader, PasswordInput, Select, useConfirmar } from '@/components/ui';
import { avisarExito } from '@/lib/toast';
import { ApiError } from '@/services/api';
import { altaUsuario, obtenerProvinciasDisponibles } from '@/services/auth';
import { validarContrasenaCliente, AYUDA_CONTRASENA } from '@/services/password';
import {
  LARGO, sinEspacios, soloNombre, soloTelefono, validarEmail, validarLogin, validarNombre, validarTelefono,
} from '@/lib/validaciones';
import type { ProvinciaOut, RolAltaUsuario } from '@/types';

const TRANSPORTISTA: RolAltaUsuario = 'Transportista';

const ROLES: { value: RolAltaUsuario; label: string; detalle: string }[] = [
  { value: 'Bioinformático', label: 'Bioinformático', detalle: 'Toma los estudios con datos recibidos, registra las variantes encontradas y termina el análisis para que se publique el informe.' },
  { value: 'Gerente médico', label: 'Gerente médico', detalle: 'Configura el catálogo de patologías y síntomas y genera los cupones para los médicos. El módulo de cupones admite un solo gerente: si ya hay uno que generó cupones, el nuevo no va a poder generarlos.' },
  { value: 'Transportista', label: 'Transportista', detalle: 'Recorre los centros de extracción de su provincia. Cada provincia tiene un solo transportista.' },
  { value: 'Director/a del laboratorio', label: 'Director/a del laboratorio', detalle: 'Consulta el tablero de métricas del laboratorio, sin datos de pacientes.' },
];

const FORMULARIO_VACIO = {
  rol: '' as RolAltaUsuario | '', login: '', nombre: '', apellido: '', telefono: '', email: '', password: '', confirmar: '',
  id_provincia: '',
};
type Formulario = typeof FORMULARIO_VACIO;
type Campo = keyof Formulario;
type Errores = Partial<Record<Campo, string>>;

export function AltaUsuario() {
  const navigate = useNavigate();
  const confirmar = useConfirmar();
  const [form, setForm] = useState<Formulario>(FORMULARIO_VACIO);
  const [provincias, setProvincias] = useState<ProvinciaOut[]>([]);
  const [cargandoProvincias, setCargandoProvincias] = useState(false);
  const [provinciasCargadas, setProvinciasCargadas] = useState(false);
  const [errorProvincias, setErrorProvincias] = useState<string | null>(null);
  const [errores, setErrores] = useState<Errores>({});
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);
  const esTransportista = form.rol === TRANSPORTISTA;

  const cargarProvincias = () => {
    setCargandoProvincias(true);
    setErrorProvincias(null);
    return obtenerProvinciasDisponibles()
      .then((p) => { setProvincias(p); setProvinciasCargadas(true); })
      .catch((e) => setErrorProvincias(e instanceof ApiError ? e.detail : 'No se pudieron cargar las provincias.'))
      .finally(() => setCargandoProvincias(false));
  };

  useEffect(() => {
    if (!esTransportista) return;
    let vigente = true;
    obtenerProvinciasDisponibles()
      .then((p) => { if (vigente) { setProvincias(p); setProvinciasCargadas(true); } })
      .catch((e) => { if (vigente) setErrorProvincias(e instanceof ApiError ? e.detail : 'No se pudieron cargar las provincias.'); });
    return () => { vigente = false; };
  }, [esTransportista]);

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
      ['rol', form.rol ? null : 'Elegí el rol del usuario.'],
      ['login', validarLogin(form.login)],
      ['nombre', validarNombre(form.nombre, 'el nombre')],
      ['apellido', validarNombre(form.apellido, 'el apellido')],
      ['telefono', validarTelefono(form.telefono)],
      ['email', validarEmail(form.email)],
      ['password', validarContrasenaCliente(form.password)],
      ['confirmar', form.password !== form.confirmar ? 'Las contraseñas no coinciden.' : null],
      ['id_provincia', esTransportista && !form.id_provincia ? 'Elegí una provincia.' : null],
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
    if (Object.keys(nuevos).length || !form.rol) {
      window.setTimeout(() => document.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus(), 0);
      return;
    }
    // Por ahora una cuenta no se puede editar ni dar de baja desde la aplicación: se confirma el rol antes de crearla.
    const ok = await confirmar({
      titulo: `¿Crear la cuenta de ${form.nombre.trim()} ${form.apellido.trim()} como ${form.rol}?`,
      descripcion: `Usuario «${form.login.trim()}». Revisá el rol: después no se puede cambiar desde la aplicación.`,
      confirmar: 'Crear usuario',
    });
    if (!ok) return;
    setGuardando(true);
    try {
      const usuario = await altaUsuario({
        rol: form.rol,
        login: form.login.trim(),
        password: form.password,
        nombre: form.nombre.trim(),
        apellido: form.apellido.trim(),
        telefono: form.telefono.trim(),
        email: form.email.trim(),
        id_provincia: esTransportista ? Number(form.id_provincia) : null,
      });
      const provincia = provincias.find((p) => String(p.id_provincia) === form.id_provincia);
      avisarExito(`Cuenta de ${usuario.nombre_completo} creada.`);
      setExito(`${usuario.nombre_completo} quedó dado de alta como ${form.rol}${esTransportista && provincia ? ` en ${provincia.nombre}` : ''}. `
        + 'Entregale el usuario y la contraseña inicial por un medio fuera del sistema (no se envían por correo). Le va a pedir cambiar la contraseña en el primer acceso.');
      setForm(FORMULARIO_VACIO);
      setErrores({});
      if (esTransportista) await cargarProvincias();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'No se pudo dar de alta al usuario.');
    } finally {
      setGuardando(false);
    }
  };

  const detalleRol = ROLES.find((r) => r.value === form.rol)?.detalle;
  const esperandoProvincias = esTransportista && (cargandoProvincias || (!provinciasCargadas && !errorProvincias));
  const sinProvincias = esTransportista && provinciasCargadas && !cargandoProvincias && provincias.length === 0;

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title="Alta de usuario"
        description="Creá la cuenta de un bioinformático, gerente médico, transportista o director/a. Deberá cambiar la contraseña inicial en su primer acceso."
        breadcrumbs={[{ label: 'Bandeja de actividades pendientes', to: '/admin/bandeja' }, { label: 'Alta de usuario' }]}
      />

      {error && <Alert variant="danger">{error}</Alert>}
      {exito && <Alert variant="success">{exito}</Alert>}

      <Card>
        <form onSubmit={guardar} className="flex flex-col gap-6" noValidate>
          <fieldset className="m-0 flex flex-col gap-3 border-0 p-0">
            <legend className="mb-3 text-sm font-semibold">Rol</legend>
            <Select
              label="Rol del usuario"
              required
              options={ROLES.map(({ value, label }) => ({ value, label }))}
              value={form.rol}
              onValueChange={(valor) => cambiar('rol', valor)}
              placeholder="Elegí el rol"
              error={errores.rol}
              disabled={guardando}
            />
            {detalleRol && <p className="m-0 text-sm text-muted-foreground">{detalleRol}</p>}
          </fieldset>

          <fieldset className="m-0 flex flex-col gap-4 border-0 p-0">
            <legend className="mb-3 text-sm font-semibold">Datos personales</legend>
            <div className="grid gap-4 sm:grid-cols-2">
              <Input label="Nombre" required maxLength={LARGO.nombre} value={form.nombre} autoComplete="off"
                onChange={(e) => cambiar('nombre', soloNombre(e.target.value))} onBlur={alSalir('nombre', (v) => validarNombre(v, 'el nombre'))}
                error={errores.nombre} disabled={guardando} />
              <Input label="Apellido" required maxLength={LARGO.nombre} value={form.apellido} autoComplete="off"
                onChange={(e) => cambiar('apellido', soloNombre(e.target.value))} onBlur={alSalir('apellido', (v) => validarNombre(v, 'el apellido'))}
                error={errores.apellido} disabled={guardando} />
              <Input label="Teléfono" required type="tel" maxLength={LARGO.telefono} value={form.telefono} autoComplete="off"
                placeholder="221 456-7890" onChange={(e) => cambiar('telefono', soloTelefono(e.target.value))}
                onBlur={alSalir('telefono', validarTelefono)} error={errores.telefono} disabled={guardando} />
              <Input label="Email" required type="email" maxLength={LARGO.email} value={form.email} autoComplete="off"
                placeholder="nombre@ejemplo.com" onChange={(e) => cambiar('email', sinEspacios(e.target.value, LARGO.email))}
                onBlur={alSalir('email', validarEmail)} error={errores.email} disabled={guardando} />
            </div>
          </fieldset>

          <fieldset className="m-0 flex flex-col gap-4 border-0 p-0">
            <legend className="mb-3 text-sm font-semibold">Acceso al sistema</legend>
            <Input label="Nombre de usuario" required maxLength={LARGO.login} value={form.login} autoComplete="off"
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

          {esTransportista && (
            <fieldset className="m-0 flex flex-col gap-4 border-0 p-0">
              <legend className="mb-3 text-sm font-semibold">Cobertura</legend>
              <Select
                label="Provincia"
                required
                options={provincias.map((p) => ({ value: String(p.id_provincia), label: p.nombre }))}
                value={form.id_provincia}
                onValueChange={(valor) => cambiar('id_provincia', valor)}
                placeholder={esperandoProvincias ? 'Cargando provincias…' : 'Elegí una provincia libre'}
                error={errores.id_provincia}
                disabled={guardando || esperandoProvincias || provincias.length === 0}
              />
              {errorProvincias && (
                <Alert variant="danger">
                  {errorProvincias} <Button type="button" size="sm" onClick={() => void cargarProvincias()}>Reintentar</Button>
                </Alert>
              )}
              {sinProvincias && (
                <p className="m-0 text-sm text-muted-foreground">No hay provincias libres: todas tienen un transportista.</p>
              )}
            </fieldset>
          )}

          <div className="flex flex-wrap justify-end gap-3">
            <Button type="button" variant="ghost" onClick={() => navigate('/admin/bandeja')} disabled={guardando}>
              Cancelar
            </Button>
            <Button type="submit" variant="primary" size="lg" isLoading={guardando} disabled={sinProvincias}>
              Crear usuario
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
