import { Link } from 'react-router-dom';
import { Button, Card, SectionHeader, SegmentedControl, Switch } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { usePreferencias, type Densidad, type Escala, type Tema } from '@/hooks/usePreferencias';

const TEMAS: { value: Tema; label: string }[] = [
  { value: 'claro', label: 'Claro' },
  { value: 'oscuro', label: 'Oscuro' },
  { value: 'sistema', label: 'Según el sistema' },
];

const ESCALAS: { value: Escala; label: string }[] = [
  { value: 'sm', label: 'Chico' },
  { value: 'md', label: 'Normal' },
  { value: 'lg', label: 'Grande' },
  { value: 'xl', label: 'Muy grande' },
];

const DENSIDADES: { value: Densidad; label: string }[] = [
  { value: 'comoda', label: 'Cómoda' },
  { value: 'compacta', label: 'Compacta' },
];

function Dato({ etiqueta, children }: { etiqueta: string; children: React.ReactNode }) {
  return (
    <div className="stack-sm" style={{ gap: 2 }}>
      <span className="text-muted text-sm">{etiqueta}</span>
      <span>{children}</span>
    </div>
  );
}

/** Mi perfil: datos de la cuenta, apariencia y seguridad. Las preferencias son de este navegador. */
export function MiPerfil() {
  const { user } = useAuth();
  const { preferencias, cambiar, restablecer } = usePreferencias();
  if (!user) return null;

  return (
    <div style={{ maxWidth: 760 }}>
      <div className="page-header">
        <h1 className="page-title">Mi perfil</h1>
        <p className="page-subtitle">Tu cuenta y cómo se ve el sistema en este dispositivo</p>
      </div>

      <Card>
        <SectionHeader title="Cuenta" />
        <div className="grid-2">
          <Dato etiqueta="Nombre">{user.nombre_completo}</Dato>
          <Dato etiqueta="Rol">{user.rol_nombre}</Dato>
          <Dato etiqueta="Usuario"><span className="mono">{user.login}</span></Dato>
          <Dato etiqueta="Correo electrónico">{user.email || '—'}</Dato>
        </div>
        {user.rol === 'paciente' && (
          <p className="nota">
            Para cambiar tu teléfono o correo, entrá en <Link to="/paciente/perfil">Mis datos de contacto</Link>.
          </p>
        )}
      </Card>

      <Card>
        <SectionHeader title="Apariencia" subtitle="Se guarda en este navegador y se aplica al instante" />
        <div className="stack-lg">
          <div className="stack-sm">
            <span className="lbl" id="pref-tema">Tema</span>
            <SegmentedControl ariaLabel="Tema" value={preferencias.tema} options={TEMAS}
              onChange={(v) => cambiar('tema', v)} />
          </div>

          <div className="stack-sm">
            <span className="lbl">Tamaño del texto</span>
            <SegmentedControl ariaLabel="Tamaño del texto" value={preferencias.escala} options={ESCALAS}
              onChange={(v) => cambiar('escala', v)} />
            <p className="card-tono" style={{ margin: 0, padding: '12px 16px', borderRadius: 'var(--radius-md)' }}>
              Estudio <span className="codigo">EST-0042</span> · Datos crudos recibidos desde la Facility de secuenciación
            </p>
          </div>

          <div className="stack-sm">
            <span className="lbl">Densidad de tablas y tarjetas</span>
            <SegmentedControl ariaLabel="Densidad" value={preferencias.densidad} options={DENSIDADES}
              onChange={(v) => cambiar('densidad', v)} />
          </div>

          <div className="stack">
            <Switch
              checked={preferencias.contrasteAlto}
              onChange={(v) => cambiar('contrasteAlto', v)}
              label="Contraste alto"
              description="Bordes y textos secundarios más marcados"
            />
            <Switch
              checked={preferencias.reducirMovimiento}
              onChange={(v) => cambiar('reducirMovimiento', v)}
              label="Reducir animaciones"
              description="Quita las transiciones y la animación del inicio de sesión"
            />
          </div>

          <div>
            <Button variant="ghost" size="sm" type="button" onClick={restablecer}>Restablecer apariencia</Button>
          </div>
        </div>
      </Card>

      <Card>
        <SectionHeader title="Seguridad" />
        <div className="cluster-md" style={{ justifyContent: 'space-between' }}>
          <span className="text-muted">Cambiá tu contraseña cuando quieras. Se pide la actual.</span>
          <Link className="btn btn-sm" to="/cambiar-contrasena">Cambiar contraseña</Link>
        </div>
      </Card>
    </div>
  );
}
