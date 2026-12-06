import { useEffect, useId, useRef, useState } from 'react';
import { Chip } from '@/components/ui';
import { ApiError } from '@/services/api';
import { listarSintomas } from '@/services/estudios';

export interface SintomaElegido {
  sctid: string;
  termino_preferido: string;
}

interface Props {
  seleccionados: SintomaElegido[];
  onAgregar: (s: SintomaElegido) => void;
  onQuitar: (sctid: string) => void;
  label?: string;
  disabled?: boolean;
  mostrarAyuda?: boolean;
}

const MINIMO = 3;
const ESPERA_MS = 300;
const LIMITE = 8;

/**
 * Buscador de Síntomas en SNOMED (ESC-03 ep. 3, S13 I1, D-09) con sugerencias mientras se escribe.
 * Combobox accesible (patrón ARIA 1.2): flechas para recorrer, Enter para elegir, Esc para cerrar.
 * Espera 300 ms después del último tecleo y descarta respuestas viejas.
 */
export function BuscadorSintomas({ seleccionados, onAgregar, onQuitar, label = 'Síntomas', disabled, mostrarAyuda = true }: Props) {
  const [texto, setTexto] = useState('');
  const [candidatos, setCandidatos] = useState<SintomaElegido[]>([]);
  const [abierto, setAbierto] = useState(false);
  const [activo, setActivo] = useState(-1);
  const [buscando, setBuscando] = useState(false);
  const [simulado, setSimulado] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const ultimo = useRef(0);
  const entrada = useRef<HTMLInputElement>(null);
  const id = useId();
  const listaId = `${id}-lista`;
  const ayudaId = `${id}-ayuda`;

  const consulta = texto.trim();

  useEffect(() => {
    const pedido = ++ultimo.current;
    if (consulta.length < MINIMO) return undefined;   // invalida el pedido en curso; el estado se limpia en onChange
    const espera = window.setTimeout(() => {
      setBuscando(true);
      setError(null);
      listarSintomas(consulta, LIMITE)
        .then((r) => {
          if (pedido !== ultimo.current) return;
          setCandidatos(r.resultados.map((c) => ({ sctid: c.sctid, termino_preferido: c.termino_preferido })));
          setSimulado(r.simulado);
          setActivo(-1);
          setAbierto(true);
        })
        .catch((e) => {
          if (pedido !== ultimo.current) return;
          setCandidatos([]);
          setError(e instanceof ApiError ? e.detail : 'No se pudo consultar SNOMED.');
        })
        .finally(() => {
          if (pedido === ultimo.current) setBuscando(false);
        });
    }, ESPERA_MS);
    return () => window.clearTimeout(espera);
  }, [consulta]);

  const elegidos = new Set(seleccionados.map((s) => s.sctid));
  const visibles = candidatos.filter((c) => !elegidos.has(c.sctid));
  const mostrarLista = abierto && consulta.length >= MINIMO && !buscando && visibles.length > 0;
  const sinCoincidencias = abierto && consulta.length >= MINIMO && !buscando && !error && visibles.length === 0;

  const elegir = (c: SintomaElegido) => {
    onAgregar(c);
    setTexto('');
    setCandidatos([]);
    setAbierto(false);
    setActivo(-1);
    entrada.current?.focus();
  };

  const alTeclear = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setAbierto(true);
      setActivo((a) => (visibles.length ? (a + 1) % visibles.length : -1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActivo((a) => (visibles.length ? (a <= 0 ? visibles.length - 1 : a - 1) : -1));
    } else if (e.key === 'Enter') {
      // Es un buscador: Enter nunca envía el formulario que lo contiene (p. ej. el alta del paciente).
      e.preventDefault();
      if (mostrarLista && activo >= 0 && visibles[activo]) {
        elegir(visibles[activo]);
      } else if (mostrarLista && visibles.length === 1) {
        elegir(visibles[0]);
      }
    } else if (e.key === 'Escape') {
      setAbierto(false);
      setActivo(-1);
    }
  };

  const estado = consulta.length > 0 && consulta.length < MINIMO
    ? `Escribí al menos ${MINIMO} letras`
    : buscando ? 'Buscando en SNOMED…' : error ?? (sinCoincidencias ? 'Sin coincidencias en SNOMED.'
      : simulado ? 'Resultados de prueba' : null);
  const mensajeAyuda = estado ?? (mostrarAyuda ? 'Elegí de la lista con el mouse o con las flechas y Enter.' : null);

  return (
    <div className="buscador-sintomas">
      <label htmlFor={`${id}-entrada`} className="lbl">{label}</label>
      {seleccionados.length > 0 && (
        <ul className="buscador-elegidos" aria-label="Síntomas elegidos">
          {seleccionados.map((s) => (
            <li key={s.sctid}>
              <Chip removable etiquetaQuitar={`Quitar ${s.termino_preferido}`}
                onRemove={() => { onQuitar(s.sctid); entrada.current?.focus(); }}>
                {s.termino_preferido} <span className="codigo text-muted">{s.sctid}</span>
              </Chip>
            </li>
          ))}
        </ul>
      )}
      <div className="buscador-campo">
        <input
          ref={entrada}
          id={`${id}-entrada`}
          className="in"
          type="text"
          maxLength={100}
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={mostrarLista}
          aria-controls={listaId}
          aria-activedescendant={mostrarLista && activo >= 0 ? `${listaId}-${activo}` : undefined}
          aria-describedby={mensajeAyuda ? ayudaId : undefined}
          autoComplete="off"
          placeholder="Escribí un síntoma, p. ej. hepatomegalia"
          value={texto}
          disabled={disabled}
          onChange={(e) => {
            setTexto(e.target.value);
            setAbierto(true);
            if (e.target.value.trim().length < MINIMO) {
              setCandidatos([]);
              setBuscando(false);
              setError(null);
            }
          }}
          onKeyDown={alTeclear}
          onFocus={() => setAbierto(true)}
          onBlur={() => window.setTimeout(() => setAbierto(false), 150)}
        />
        {mostrarLista && (
          <ul id={listaId} role="listbox" className="menu-panel buscador-lista" aria-label="Síntomas de SNOMED">
            {visibles.map((c, i) => (
              <li
                key={c.sctid}
                id={`${listaId}-${i}`}
                role="option"
                aria-selected={i === activo}
                className={`menu-item buscador-opcion${i === activo ? ' activo' : ''}`}
                onMouseDown={(e) => { e.preventDefault(); elegir(c); }}
                onMouseEnter={() => setActivo(i)}
              >
                <span>{c.termino_preferido}</span>
                <span className="codigo text-muted">{c.sctid}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
      {mensajeAyuda && (
        <p id={ayudaId} className={`buscador-ayuda${error ? ' text-error' : ''}`} aria-live="polite">
          {mensajeAyuda}
        </p>
      )}
    </div>
  );
}
