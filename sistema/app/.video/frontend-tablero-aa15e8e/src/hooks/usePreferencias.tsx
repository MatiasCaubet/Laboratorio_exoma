// Preferencias de apariencia del dispositivo (no del usuario): se guardan en localStorage y se aplican como
// atributos data-* en <html>, que leen los tokens de styles/tokens.css. index.html las aplica antes del
// primer render para que no haya parpadeo. No hay backend involucrado.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

export type Tema = 'claro' | 'oscuro' | 'sistema';
export type Escala = 'sm' | 'md' | 'lg' | 'xl';
export type Densidad = 'comoda' | 'compacta';

export interface Preferencias {
  tema: Tema;
  escala: Escala;
  contrasteAlto: boolean;
  reducirMovimiento: boolean;
  densidad: Densidad;
}

const CLAVE = 'exoma.preferencias.v1';
const PREFERENCIAS_INICIALES: Preferencias = {
  tema: 'sistema',
  escala: 'md',
  contrasteAlto: false,
  reducirMovimiento: false,
  densidad: 'comoda',
};

function leer(): Preferencias {
  try {
    const guardadas = JSON.parse(localStorage.getItem(CLAVE) || '{}') as Partial<Preferencias>;
    return { ...PREFERENCIAS_INICIALES, ...guardadas };
  } catch {
    return PREFERENCIAS_INICIALES;
  }
}

const consultaOscuro = () => window.matchMedia('(prefers-color-scheme: dark)');

function aplicar(p: Preferencias) {
  const raiz = document.documentElement;
  const oscuro = p.tema === 'oscuro' || (p.tema === 'sistema' && consultaOscuro().matches);
  raiz.setAttribute('data-theme', oscuro ? 'dark' : 'light');
  const poner = (nombre: string, valor: string | null) => {
    if (valor) raiz.setAttribute(nombre, valor);
    else raiz.removeAttribute(nombre);
  };
  poner('data-escala', p.escala === 'md' ? null : p.escala);
  poner('data-contraste', p.contrasteAlto ? 'alto' : null);
  poner('data-movimiento', p.reducirMovimiento ? 'reducido' : null);
  poner('data-densidad', p.densidad === 'compacta' ? 'compacta' : null);
}

interface PreferenciasContexto {
  preferencias: Preferencias;
  cambiar: <K extends keyof Preferencias>(clave: K, valor: Preferencias[K]) => void;
  restablecer: () => void;
}

const Contexto = createContext<PreferenciasContexto | null>(null);

export function PreferenciasProvider({ children }: { children: ReactNode }) {
  const [preferencias, setPreferencias] = useState<Preferencias>(leer);

  useEffect(() => {
    aplicar(preferencias);
    try {
      localStorage.setItem(CLAVE, JSON.stringify(preferencias));
    } catch {
      // Almacenamiento no disponible (modo privado): la preferencia vale solo para esta sesión.
    }
  }, [preferencias]);

  // En modo «Sistema» se sigue el cambio de tema del sistema operativo sin recargar.
  useEffect(() => {
    if (preferencias.tema !== 'sistema') return undefined;
    const consulta = consultaOscuro();
    const alCambiar = () => aplicar(preferencias);
    consulta.addEventListener('change', alCambiar);
    return () => consulta.removeEventListener('change', alCambiar);
  }, [preferencias]);

  const cambiar = useCallback(<K extends keyof Preferencias>(clave: K, valor: Preferencias[K]) => {
    setPreferencias((actual) => ({ ...actual, [clave]: valor }));
  }, []);

  const restablecer = useCallback(() => setPreferencias(PREFERENCIAS_INICIALES), []);

  const valor = useMemo(() => ({ preferencias, cambiar, restablecer }), [preferencias, cambiar, restablecer]);
  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function usePreferencias() {
  const contexto = useContext(Contexto);
  if (!contexto) throw new Error('usePreferencias debe usarse dentro de PreferenciasProvider');
  return contexto;
}
