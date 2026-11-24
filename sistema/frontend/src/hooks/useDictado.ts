// Dictado por voz (WBS t-3-12-4, Deseable). No reemplaza la escritura: el texto dictado queda editable.
// CT: el motor es el reconocimiento de voz del navegador (Web Speech API). En Chrome y Edge el audio lo
// procesan servidores del proveedor del navegador; la pantalla lo informa antes de dictar.
import { useCallback, useEffect, useRef, useState } from 'react';

interface ResultadoReconocimiento {
  isFinal: boolean;
  0: { transcript: string };
}

interface EventoReconocimiento {
  resultIndex: number;
  results: ArrayLike<ResultadoReconocimiento>;
}

interface EventoErrorReconocimiento {
  error: string;
}

interface Reconocedor {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((evento: EventoReconocimiento) => void) | null;
  onerror: ((evento: EventoErrorReconocimiento) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
}

type ConstructorReconocedor = new () => Reconocedor;

function constructorDelNavegador(): ConstructorReconocedor | null {
  if (typeof window === 'undefined') return null;
  const w = window as unknown as {
    SpeechRecognition?: ConstructorReconocedor;
    webkitSpeechRecognition?: ConstructorReconocedor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

const MENSAJES_ERROR: Record<string, string> = {
  'not-allowed': 'El navegador no tiene permiso para usar el micrófono.',
  'service-not-allowed': 'El navegador no permite el reconocimiento de voz.',
  'no-speech': 'No se detectó voz. Probá de nuevo.',
  'audio-capture': 'No se encontró un micrófono.',
  network: 'No se pudo conectar con el servicio de reconocimiento del navegador.',
};

/**
 * Agrega al texto actual lo que se dicta. `alAgregar` recibe cada fragmento final reconocido.
 * Si el navegador no tiene reconocimiento de voz, `soportado` es false y no se ofrece el botón.
 */
export function useDictado(alAgregar: (fragmento: string) => void) {
  const [soportado] = useState(() => constructorDelNavegador() !== null);
  const [dictando, setDictando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const reconocedor = useRef<Reconocedor | null>(null);
  const alAgregarRef = useRef(alAgregar);

  useEffect(() => {
    alAgregarRef.current = alAgregar;
  }, [alAgregar]);

  useEffect(() => () => reconocedor.current?.abort(), []);

  const iniciar = useCallback(() => {
    const Constructor = constructorDelNavegador();
    if (!Constructor || reconocedor.current) return;
    const r = new Constructor();
    r.lang = 'es-AR';
    r.continuous = true;
    r.interimResults = false;
    r.onresult = (evento) => {
      for (let i = evento.resultIndex; i < evento.results.length; i += 1) {
        const resultado = evento.results[i];
        const texto = resultado[0].transcript.trim();
        if (resultado.isFinal && texto) alAgregarRef.current(texto);
      }
    };
    r.onerror = (evento) => setError(MENSAJES_ERROR[evento.error] ?? 'No se pudo completar el dictado.');
    r.onend = () => {
      reconocedor.current = null;
      setDictando(false);
    };
    reconocedor.current = r;
    setError(null);
    setDictando(true);
    try {
      r.start();
    } catch {
      reconocedor.current = null;
      setDictando(false);
      setError('No se pudo iniciar el dictado.');
    }
  }, []);

  const detener = useCallback(() => reconocedor.current?.stop(), []);

  return { soportado, dictando, error, iniciar, detener };
}
