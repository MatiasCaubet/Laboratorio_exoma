import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { Card, SectionHeader, Input, Button, Alert } from '@/components/ui';

const CODIGO_LONGITUD = 6;

/**
 * Valida que el código sea exactamente 6 dígitos ASCII (0-9).
 * Rechaza Unicode, espacios, newlines y cualquier carácter no numérico.
 */
function esCodigoValido(codigo: string): boolean {
  return /^[0-9]{6}$/.test(codigo);
}

function formatearMMSS(msRestantes: number): string {
  const totalSegundos = Math.max(0, Math.floor(msRestantes / 1000));
  const minutos = Math.floor(totalSegundos / 60);
  const segundos = totalSegundos % 60;
  return `${minutos}:${segundos.toString().padStart(2, '0')}`;
}

export function Verificar2FA() {
  const {
    user,
    requiere2fa,
    validarCodigo2FA,
    reenviarCodigo2FA,
    vencimiento2fa,
    reenvioDisponible2fa,
  } = useAuth();
  const navigate = useNavigate();

  const [codigo, setCodigo] = useState('');
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [reenvioExitoso, setReenvioExitoso] = useState(false);
  // Único reloj de un segundo del que se derivan expiración y reenvío.
  const [ahora, setAhora] = useState<number>(() => Date.now());

  // Si no hay sesión pendiente de 2FA, redirigir al login o al home del usuario
  useEffect(() => {
    if (!requiere2fa && !user) {
      navigate('/login', { replace: true });
    }
    if (user) {
      const roleHome: Record<string, string> = {
        medico: '/medico/estudios',
        paciente: '/paciente/presupuesto',
        administrativo: '/admin/bandeja',
        transportista: '/transportista/recorrido',
        bioinformatico: '/bioinformatico/bandeja',
        gerente: '/gerente/catalogo',
      };
      navigate(roleHome[user.rol] || '/', { replace: true });
    }
  }, [user, requiere2fa, navigate]);

  // Avanza el reloj un tick por segundo.
  useEffect(() => {
    const timer = setInterval(() => setAhora(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);

  // Expiración del código: se deriva de `ahora` y el vencimiento absoluto del backend.
  let textoExpiracion: string | null = null;
  if (vencimiento2fa !== null) {
    const restante = vencimiento2fa - ahora;
    if (restante <= 0) {
      textoExpiracion = 'El código venció. Pedí uno nuevo.';
    } else {
      const minutos = Math.floor(restante / 60000);
      const segundos = Math.floor((restante % 60000) / 1000);
      textoExpiracion = `Código válido por ${minutos} min ${segundos} s`;
    }
  }

  // Botón de reenvío: se deriva de `ahora` y el instante de disponibilidad del backend.
  let textoReenvio = 'Reenviar código';
  let reenvioHabilitado = true;
  if (reenvioDisponible2fa !== null) {
    const restante = reenvioDisponible2fa - ahora;
    if (restante > 0) {
      textoReenvio = `Reenviar en ${formatearMMSS(restante)}`;
      reenvioHabilitado = false;
    }
  }

  const manejarCambioCodigo = (e: React.ChangeEvent<HTMLInputElement>) => {
    const valor = e.target.value.replace(/\D/g, ''); // solo dígitos
    setCodigo(valor.slice(0, CODIGO_LONGITUD));
    setError('');
    setReenvioExitoso(false);
  };

  const manejarEnvio = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!esCodigoValido(codigo)) {
      setError('El código debe tener exactamente 6 dígitos numéricos.');
      return;
    }

    setIsSubmitting(true);
    try {
      await validarCodigo2FA(codigo);
      // validarCodigo2FA ya establece la sesión y limpia requiere2fa
      // El useEffect de arriba redirigirá al home del usuario
    } catch (err) {
      const mensaje = err instanceof Error ? err.message : 'Error validando el código';
      setError(mensaje);
    } finally {
      setIsSubmitting(false);
    }
  };

  const manejarReenviar = async () => {
    if (!reenvioHabilitado) return;
    setError('');
    try {
      await reenviarCodigo2FA();
      setReenvioExitoso(true);
      // useAuth actualiza reenvioDisponible2fa con la respuesta del backend
    } catch (err) {
      const mensaje = err instanceof Error ? err.message : 'Error reenviando el código';
      setError(mensaje);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px' }}>
      <Card style={{ width: '100%', maxWidth: '500px' }}>
        <SectionHeader
          title="Verificación en dos pasos"
          subtitle="GenomIT · Exoma clínico"
        />
        <p style={{
          marginBottom: '24px',
          color: 'var(--color-text-muted)',
          fontSize: 'var(--text-base)',
        }}>
          Te enviamos un código de 6 dígitos a tu correo electrónico.
          Ingresalo aquí para completar el inicio de sesión.
        </p>
        <form onSubmit={manejarEnvio}>
          <Input
            label="Código de verificación"
            value={codigo}
            onChange={manejarCambioCodigo}
            maxLength={CODIGO_LONGITUD}
            required
            disabled={isSubmitting}
            autoFocus
            helperText="Solo dígitos (0-9)."
          />
          <Alert variant="info">
            El código puede tardar unos minutos en llegar. Revisá también la
            carpeta de spam.
          </Alert>
          {reenvioExitoso && (
            <Alert variant="info">
              Enviamos un código nuevo. Usá el último que recibas: los
              anteriores dejan de valer.
            </Alert>
          )}
          {error && <Alert variant="danger">{error}</Alert>}
          <Button
            variant="primary"
            type="submit"
            isLoading={isSubmitting}
            style={{ width: '100%', marginTop: 'var(--space-lg)' }}
            disabled={!esCodigoValido(codigo)}
          >
            {isSubmitting ? 'Validando...' : 'Validar código'}
          </Button>
        </form>
        <div style={{ marginTop: 'var(--space-lg)', paddingTop: 'var(--space-md)', borderTop: '1px solid var(--color-divider)', display: 'flex', flexDirection: 'column', gap: 'var(--space-sm)' }}>
          <Button
            variant="ghost"
            size="sm"
            onClick={manejarReenviar}
            disabled={!reenvioHabilitado || isSubmitting}
          >
            {textoReenvio}
          </Button>
          {textoExpiracion !== null && (
            <p style={{
              margin: 0,
              color: 'var(--color-text-muted)',
              fontSize: 'var(--text-sm)',
            }}>
              {textoExpiracion}
            </p>
          )}
          <p style={{
            margin: 0,
            color: 'var(--color-text-muted)',
            fontSize: 'var(--text-xs)',
          }}>
            Si no recibís el código, revisá tu bandeja de spam o reenvialo cuando esté disponible.
          </p>
        </div>
      </Card>
    </div>
  );
}
