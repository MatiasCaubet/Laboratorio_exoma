// Validaciones de campos de texto libre en el cliente (instrucción del usuario del 2026-12-05). Prevalidan y explican el
// error junto al campo (Nielsen N5, N9); el backend repite sus propias reglas y es la fuente de verdad. Los largos
// máximos coinciden con los modelos (`usuarios/models.py`: nombre y apellido 150, teléfono 30, matrícula 50,
// login 150; email 254 según RFC 5321), salvo el DNI del alta de Paciente, que en el frontend admite hasta 8
// dígitos (instrucción del usuario del 2026-12-12).
//
// Cada `validarX` devuelve el mensaje de error o null. `requerido` decide si el vacío es un error.

export const LARGO = {
  email: 254,
  nombre: 150,
  telefono: 30,
  dni: 8,
  matricula: 50,
  login: 150,
  textoCorto: 150,
  textoLargo: 2000,
  busqueda: 100,
} as const;

type Resultado = string | null;

const vacio = (v: string) => v.trim() === '';

/** Email con usuario, @ y dominio con extensión (nombre@ejemplo.com). Sin espacios. */
const EMAIL = /^[^\s@]+@[^\s@.]+(\.[^\s@.]+)*\.[A-Za-z]{2,}$/;

export function validarEmail(valor: string, requerido = true): Resultado {
  const v = valor.trim();
  if (!v) return requerido ? 'Ingresá un email.' : null;
  if (v.length > LARGO.email) return `El email no puede tener más de ${LARGO.email} caracteres.`;
  if (/\s/.test(v)) return 'El email no puede tener espacios.';
  if (!EMAIL.test(v)) return 'Ingresá un email válido, por ejemplo nombre@ejemplo.com.';
  return null;
}

/** Nombres y apellidos: letras (con tildes y ñ), espacios, apóstrofo, guion y punto. */
const NOMBRE = /^[A-Za-zÁÉÍÓÚÜÑáéíóúüñÀ-ÿ' .-]+$/;

export function validarNombre(valor: string, campo = 'el nombre', requerido = true): Resultado {
  const v = valor.trim();
  if (!v) return requerido ? `Ingresá ${campo}.` : null;
  if (v.length < 2) return `${mayuscula(campo)} es demasiado corto.`;
  if (v.length > LARGO.nombre) return `${mayuscula(campo)} no puede tener más de ${LARGO.nombre} caracteres.`;
  if (!NOMBRE.test(v)) return `${mayuscula(campo)} solo puede tener letras, espacios, apóstrofos y guiones.`;
  return null;
}

/** Teléfono: dígitos con espacios, guiones, paréntesis y un + inicial; entre 6 y 15 dígitos. */
export function validarTelefono(valor: string, requerido = true): Resultado {
  const v = valor.trim();
  if (!v) return requerido ? 'Ingresá un teléfono.' : null;
  if (v.length > LARGO.telefono) return `El teléfono no puede tener más de ${LARGO.telefono} caracteres.`;
  if (!/^\+?[\d\s()-]+$/.test(v)) return 'Usá solo números, espacios, guiones, paréntesis y un + al principio.';
  const digitos = v.replace(/\D/g, '').length;
  if (digitos < 6 || digitos > 15) return 'El teléfono tiene que tener entre 6 y 15 números.';
  return null;
}

/** DNI: solo dígitos, sin puntos; entre 6 y 8 dígitos (tope de tecleo del alta, instrucción del usuario del 2026-12-12). */
export function validarDni(valor: string, requerido = true): Resultado {
  const v = valor.trim();
  if (!v) return requerido ? 'Ingresá el DNI.' : null;
  if (!/^\d+$/.test(v)) return 'Solo números, sin puntos ni espacios.';
  if (v.length < 6 || v.length > LARGO.dni) return `El DNI tiene que tener entre 6 y ${LARGO.dni} números.`;
  return null;
}

/** Matrícula: letras, números, espacios, punto, guion y barra. */
export function validarMatricula(valor: string, requerido = true): Resultado {
  const v = valor.trim();
  if (!v) return requerido ? 'Ingresá tu matrícula.' : null;
  if (v.length > LARGO.matricula) return `La matrícula no puede tener más de ${LARGO.matricula} caracteres.`;
  if (!/^[A-Za-z0-9ÁÉÍÓÚÑáéíóúñ .\-/]+$/.test(v)) return 'La matrícula solo puede tener letras, números, espacios, puntos, guiones y barras.';
  return null;
}

/** Nombre de usuario: mismas reglas que Django (letras, números y @ . + - _), de 3 a 150 caracteres. */
export function validarLogin(valor: string, requerido = true): Resultado {
  const v = valor.trim();
  if (!v) return requerido ? 'Elegí un nombre de usuario.' : null;
  if (v.length < 3) return 'El nombre de usuario tiene que tener al menos 3 caracteres.';
  if (v.length > LARGO.login) return `El nombre de usuario no puede tener más de ${LARGO.login} caracteres.`;
  if (!/^[\w.@+-]+$/.test(v)) return 'Usá solo letras, números y los signos @ . + - _ (sin espacios).';
  return null;
}

/** Texto libre (resumen, lugar, etc.): no vacío si es requerido, sin superar el largo. */
export function validarTexto(valor: string, campo: string, maximo: number = LARGO.textoLargo, requerido = true): Resultado {
  if (vacio(valor)) return requerido ? `Completá ${campo}.` : null;
  if (valor.trim().length > maximo) return `${mayuscula(campo)} no puede tener más de ${maximo} caracteres.`;
  return null;
}

/** Entero dentro de un rango (cantidades, porcentajes). */
export function validarEntero(valor: string | number, campo: string, minimo: number, maximo?: number): Resultado {
  const texto = String(valor).trim();
  if (!texto) return `Completá ${campo}.`;
  if (!/^\d+$/.test(texto)) return `${mayuscula(campo)} tiene que ser un número entero.`;
  const n = Number(texto);
  if (n < minimo) return `${mayuscula(campo)} tiene que ser ${minimo} o más.`;
  if (maximo !== undefined && n > maximo) return `${mayuscula(campo)} no puede superar ${maximo}.`;
  return null;
}

// --- Mayoría de edad (fase 06, feature 10; S04, Análisis v1.1 §2.2, P-29 provisorio). ---

/**
 * Espejo de `EDAD_MAYORIA` de `sistema/app/pacientes/tutor.py`. Si el PO fija otro umbral (P-29), se cambian los dos.
 */
export const EDAD_MAYORIA = 18;

/**
 * Años cumplidos a la fecha `hoy` para una fecha ISO yyyy-mm-dd, o null si el texto no es una fecha. Se leen los
 * componentes del texto, sin `new Date(iso)`, para no correr el día por la zona horaria. El día del cumpleaños ya
 * cuenta; quien nació un 29 de febrero cumple el 1 de marzo en los años no bisiestos (igual que el backend).
 */
export function edadEnAnios(isoNacimiento: string, hoy: Date = new Date()): number | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoNacimiento);
  if (!m) return null;
  const anio = Number(m[1]);
  const mes = Number(m[2]);
  const dia = Number(m[3]);
  const mesHoy = hoy.getMonth() + 1;
  const diaHoy = hoy.getDate();
  const antesDelCumpleanos = mesHoy < mes || (mesHoy === mes && diaHoy < dia);
  return hoy.getFullYear() - anio - (antesDelCumpleanos ? 1 : 0);
}

/** True si la persona todavía no cumplió `EDAD_MAYORIA` años. Sin fecha válida, false: el backend decide. */
export function esMenorDeEdad(isoNacimiento: string, hoy: Date = new Date()): boolean {
  const edad = edadEnAnios(isoNacimiento, hoy);
  return edad !== null && edad < EDAD_MAYORIA;
}

// --- Filtros de tecleo: impiden escribir caracteres que el campo nunca acepta (restricción en el propio campo). ---

/** Deja solo dígitos (DNI, código de verificación, número de estudio). */
export const soloDigitos = (v: string, maximo?: number) => {
  const limpio = v.replace(/\D/g, '');
  return maximo ? limpio.slice(0, maximo) : limpio;
};

/** Deja los caracteres válidos de un teléfono. */
export const soloTelefono = (v: string) => v.replace(/[^\d\s()+-]/g, '').slice(0, LARGO.telefono);

/** Quita los espacios (email, nombre de usuario). */
export const sinEspacios = (v: string, maximo?: number) => {
  const limpio = v.replace(/\s/g, '');
  return maximo ? limpio.slice(0, maximo) : limpio;
};

/** Deja los caracteres válidos de un nombre o apellido. */
export const soloNombre = (v: string) => v.replace(/[^A-Za-zÁÉÍÓÚÜÑáéíóúüñÀ-ÿ' .-]/g, '').slice(0, LARGO.nombre);

function mayuscula(texto: string) {
  const t = texto.replace(/^(el|la|los|las) /, '');
  return t.charAt(0).toUpperCase() + t.slice(1);
}
