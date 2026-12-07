import { useState } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { LARGO as LARGO_CAMPO, sinEspacios } from '@/lib/validaciones';
import { Alert, Button, Input, PasswordInput } from '@/components/ui';
import logoGenomit from '@/assets/logo-genomit-blanco.png';
import { HeliceAdn } from '@/components/login/HeliceAdn';

const BASES = 'ACGT';
const COLUMNAS = 9;
const LARGO = 46;

/** Secuencias estables (generador lineal con semilla): el motivo no cambia entre renders ni entre visitas. */
function secuencias() {
  let semilla = 20261124;
  const azar = () => {
    semilla = (semilla * 1103515245 + 12345) % 2147483648;
    return semilla / 2147483648;
  };
  return Array.from({ length: COLUMNAS }, () => {
    const letras = Array.from({ length: LARGO }, () => BASES[Math.floor(azar() * 4)]);
    return { letras, variante: 6 + Math.floor(azar() * (LARGO - 12)) };
  });
}

const COLUMNAS_SECUENCIA = secuencias();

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
      const { requiere2fa } = await login(username, password);
      if (requiere2fa) {
        navigate('/login/2fa', { replace: true });
      } else {
        navigate(from, { replace: true });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Credenciales inválidas');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="login">
      <section className="login-visual" aria-hidden="true">
        <div className="login-secuencias">
          {COLUMNAS_SECUENCIA.map((col, c) => (
            <div key={c} className="login-columna" style={{ animationDuration: `${70 + (c % 4) * 14}s` }}>
              {[0, 1].map((copia) => (
                <span key={copia}>
                  {col.letras.map((letra, i) => (
                    <span key={i} className={i === col.variante ? 'login-variante' : undefined}>{letra}</span>
                  ))}
                </span>
              ))}
            </div>
          ))}
        </div>
        <HeliceAdn />
        <div className="login-texto">
          <img className="login-logo" src={logoGenomit} alt="GenomIT" width={124} height={60} />
          <p className="login-marca">Laboratorio central · La Plata</p>
          <h1>Soluciones científicas para desafíos médicos complejos</h1>
        </div>
      </section>

      <section className="login-panel">
        <div className="login-form">
          <div className="login-encabezado">
            <svg className="logo-icon" viewBox="0 0 24 24" fill="none" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M7 3c0 6 10 6 10 12s-10 0-10 6" />
              <path d="M17 3c0 6-10 6-10 12s10 0 10 6" />
              <path d="M9 7h6M9 17h6" />
            </svg>
            <p className="login-producto">GenomIT · Exoma clínico</p>
            <h2>Iniciar sesión</h2>
            <p className="text-muted">Ingresá con tu usuario del laboratorio</p>
          </div>

          <form onSubmit={handleSubmit} className="stack-lg" noValidate={false}>
            <Input
              label="Usuario"
              type="text"
              value={username}
              maxLength={LARGO_CAMPO.login}
              onChange={(e) => setUsername(sinEspacios(e.target.value, LARGO_CAMPO.login))}
              autoComplete="username"
              required
              disabled={submitting}
              autoFocus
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
            {error && <Alert variant="danger">{error}</Alert>}
            <Button type="submit" variant="primary" size="lg" block isLoading={submitting}>
              {submitting ? 'Ingresando' : 'Ingresar'}
            </Button>
          </form>

          <div className="login-pie text-sm">
            <p>¿Sos médico tratante y no tenés cuenta? <Link to="/registro/medico">Registrate</Link></p>
          </div>
        </div>
      </section>
    </div>
  );
}
