import { useEffect, useId, useRef, useState } from 'react';
import { Button, useConfirmar } from '@/components/ui';
import { ApiError } from '@/services/api';
import { notificacionesService } from '@/services/notificaciones';

const LARGO_MAXIMO = 1000;

interface Mensaje {
  autor: 'paciente' | 'asistente';
  texto: string;
}

function IconoChat() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 4v-4H6.5A2.5 2.5 0 0 1 4 13.5z" />
      <path d="M8.5 8.5h7M8.5 11.5h4" />
    </svg>
  );
}

function IconoCerrar() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6"
      strokeLinecap="round" aria-hidden="true">
      <path d="M6 6l12 12M18 6L6 18" />
    </svg>
  );
}

/**
 * Chatbot de pacientes (ESC-34; LEL S20, S01 I15) como burbuja flotante abajo a la derecha.
 * Vive en el Shell: la ventana y la conversación se conservan al navegar entre páginas. No es modal.
 * La conversación no se guarda en el core (zona 23); el servicio la olvida a los 30 minutos.
 * Sin derivación a una persona (zona 29): ante «derivar_medico» se muestra la respuesta, sin ofrecer contacto.
 */
export function ChatbotFlotante() {
  const [abierto, setAbierto] = useState(false);
  const [mensajes, setMensajes] = useState<Mensaje[]>([]);
  const [texto, setTexto] = useState('');
  const [conversacionId, setConversacionId] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [simulado, setSimulado] = useState(false);
  const [sinLeer, setSinLeer] = useState(false);
  const abiertoRef = useRef(abierto);
  const burbuja = useRef<HTMLButtonElement>(null);
  const entrada = useRef<HTMLTextAreaElement>(null);
  const fin = useRef<HTMLDivElement>(null);
  const panelId = useId();
  const tituloId = useId();

  useEffect(() => {
    abiertoRef.current = abierto;
    if (abierto) entrada.current?.focus();
  }, [abierto]);

  useEffect(() => {
    if (abierto) fin.current?.scrollIntoView?.({ block: 'end' });
  }, [mensajes, enviando, abierto]);

  const abrir = () => {
    setSinLeer(false);
    setAbierto(true);
  };

  const cerrar = () => {
    setAbierto(false);
    burbuja.current?.focus();
  };

  const pregunta = texto.trim();
  const invalido = !pregunta || texto.length > LARGO_MAXIMO;

  const enviar = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (invalido || enviando) return;
    setError(null);
    setEnviando(true);
    setMensajes((m) => [...m, { autor: 'paciente', texto: pregunta }]);
    setTexto('');
    try {
      const r = await notificacionesService.consultarChatbot(pregunta, conversacionId);
      setConversacionId(r.conversacion_id);
      setSimulado(r.simulado);
      setMensajes((m) => [...m, { autor: 'asistente', texto: r.respuesta }]);
      if (!abiertoRef.current) setSinLeer(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'No se pudo consultar al asistente. Probá de nuevo más tarde.');
    } finally {
      setEnviando(false);
    }
  };

  const confirmar = useConfirmar();
  const nuevaConversacion = async () => {
    // Empezar de nuevo borra lo conversado (no se guarda en el sistema): se confirma si ya hay mensajes.
    if (mensajes.length > 0) {
      const ok = await confirmar({
        titulo: '¿Empezar una conversación nueva?',
        descripcion: 'Se borra la conversación actual. El asistente no la guarda.',
        confirmar: 'Empezar de nuevo',
      });
      if (!ok) return;
    }
    setMensajes([]);
    setConversacionId(null);
    setError(null);
    entrada.current?.focus();
  };

  return (
    <div className="chatbot">
      {abierto && (
        <section id={panelId} className="chatbot-panel" role="dialog" aria-modal="false" aria-labelledby={tituloId}
          onKeyDown={(e) => { if (e.key === 'Escape') cerrar(); }}>
          <header className="chatbot-encabezado">
            <div>
              <h2 id={tituloId} className="chatbot-titulo">Asistente</h2>
              <p className="chatbot-subtitulo">Chatbot de pacientes · automático</p>
            </div>
            <div className="chatbot-acciones">
              {mensajes.length > 0 && (
                <button type="button" className="chatbot-boton-texto" onClick={() => void nuevaConversacion()} disabled={enviando}
                  aria-label="Empezar una nueva conversación">
                  Nueva
                </button>
              )}
              <button type="button" className="chatbot-icono" onClick={cerrar} aria-label="Cerrar el asistente">
                <IconoCerrar />
              </button>
            </div>
          </header>

          <div className="chatbot-mensajes" aria-live="polite" aria-busy={enviando}>
            {mensajes.length === 0 && !enviando && (
              <div className="chatbot-bienvenida">
                <p>
                  Preguntá sobre estudios genéticos y las patologías que estudia el laboratorio: Fabry, Pompe,
                  Mucopolisacaridosis I, Gaucher y ASMD.
                </p>
                <p className="text-muted">
                  Es un asistente automático: no da diagnósticos, no interpreta resultados y no reemplaza la consulta
                  con tu médico. No escribas datos personales como tu nombre, DNI, correo o resultados.
                </p>
              </div>
            )}
            {mensajes.map((m, i) => (
              <div key={i} className={`chat-mensaje chat-${m.autor}`}>
                <span className="chat-autor">{m.autor === 'paciente' ? 'Vos' : 'Asistente'}</span>
                <p>{m.texto}</p>
              </div>
            ))}
            {enviando && (
              <div className="chat-mensaje chat-asistente">
                <span className="chat-autor">Asistente</span>
                <p className="text-muted">Escribiendo…</p>
              </div>
            )}
            <div ref={fin} />
          </div>

          {error && <p className="chatbot-error" role="alert">{error}</p>}
          {simulado && <p className="chatbot-nota">Respuestas de prueba: el asistente no está conectado.</p>}

          <form onSubmit={enviar} className="chatbot-form">
            <p className="chatbot-aviso">Asistente automático: no reemplaza a tu médico. No escribas datos personales.</p>
            <label htmlFor={`${panelId}-pregunta`} className="sr-only">Tu pregunta</label>
            <textarea
              ref={entrada}
              id={`${panelId}-pregunta`}
              className="in chatbot-entrada"
              rows={2}
              value={texto}
              maxLength={LARGO_MAXIMO}
              placeholder="Escribí tu pregunta"
              aria-describedby={`${panelId}-ayuda`}
              onChange={(e) => setTexto(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  void enviar();
                }
              }}
            />
            <div className="chatbot-pie">
              <span id={`${panelId}-ayuda`} className="chatbot-contador">
                {texto.length}/{LARGO_MAXIMO} · Enter envía
              </span>
              <Button variant="primary" size="sm" type="submit" disabled={invalido} isLoading={enviando}>Enviar</Button>
            </div>
          </form>
        </section>
      )}

      <button
        ref={burbuja}
        type="button"
        className="chatbot-burbuja"
        aria-expanded={abierto}
        aria-controls={abierto ? panelId : undefined}
        aria-label={abierto ? 'Cerrar el asistente' : sinLeer ? 'Abrir el asistente (respuesta nueva)' : 'Abrir el asistente'}
        onClick={() => (abierto ? cerrar() : abrir())}
      >
        {abierto ? <IconoCerrar /> : <IconoChat />}
        {sinLeer && !abierto && <span className="chatbot-punto" aria-hidden="true" />}
      </button>
    </div>
  );
}
