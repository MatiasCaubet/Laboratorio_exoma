/**
 * Prevalidación de contraseñas en el cliente.
 *
 * Replica solo las reglas locales de AUTH_PASSWORD_VALIDATORS del backend
 * (MinimumLengthValidator: 8 caracteres; NumericPasswordValidator: no solo números).
 * El backend es la fuente de verdad: también rechaza contraseñas comunes (y, donde el
 * validador de similitud encuentra atributos, parecidas a los datos del usuario); el motivo
 * llega en el `detail` del 422.
 * Criterio técnico derivado (app/AGENTS.md v1.5).
 */
export const AYUDA_CONTRASENA =
  'Mínimo 8 caracteres, no solo números. No uses contraseñas comunes.';

export function validarContrasenaCliente(password: string): string | null {
  if (password.length < 8) {
    return 'La contraseña debe tener al menos 8 caracteres';
  }
  if (/^\d+$/.test(password)) {
    return 'La contraseña no puede tener solo números';
  }
  return null;
}
