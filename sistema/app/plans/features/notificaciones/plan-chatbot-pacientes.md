# Plan — Feature chatbot de pacientes (módulo 8, Grupo 5)

**Fase:** 12 (notificaciones y chatbot, §3.6); integración de la fase 03.

**Objetivo:** pedido del usuario del 2026-11-25. Conectar el Chatbot de pacientes que provee el Grupo 5, con las credenciales de su archivo de conexión, para que el Paciente haga preguntas desde la app.

**Análisis** (consulta a `analista-requerimientos` del 2026-11-25):
- **Actor Firme: el Paciente** (Análisis v1.1 §2.9; ESC-34; LEL S20 I1, S01 I15). Ningún documento da acceso a otros roles ni al Tutor.
- **Episodios de ESC-34:** el Paciente escribe la pregunta, El sistema la envía al Chatbot, el Chatbot responde y El sistema muestra la respuesta. No está atado a un estado del Estudio.
- **Derivación a una persona:** pendiente (zona gris 29). No se implementa. Ante `tipo = derivar_medico` se muestra la respuesta y no se ofrece contacto con el laboratorio (contrato §3).
- **Sin historial en el core:** ninguna fuente pide guardarlo y la retención está sin definir (zona 23). Solo se conserva el `conversacion_id` en la pantalla.
- **Límites del core:** el desarrollo del chatbot está fuera de alcance (S20). Si el servicio no está disponible, se trata como error de integración.

**Criterios técnicos derivados (no son del PO):**
- Se exige sesión de Paciente. ESC-34 no lo dice.
- Solo se envía el texto que escribe el Paciente y el `conversacion_id`, sin datos del Paciente ni del Estudio (contrato §7.2). La pantalla avisa que no hay que escribir datos personales y que es un asistente automático que no reemplaza al médico (contrato §7.5).
- 429: un único reintento después de `Retry-After`, como máximo 10 s. Si vuelve el 429, el Paciente recibe un 429 con un mensaje propio.
- 503: el `detail` del servicio se muestra tal cual (contrato §5). 401, 500 y timeout dan un error de integración genérico. Timeout de 20 s.

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `react-feature-ui`, `exoma-ux-ui`.

**Estado:** implementado y probado contra el servicio real (dos preguntas encadenadas desde la pantalla del Paciente); aprobado.

## Checklist de pasos
- [x] `.env`: `INTEGRACION_CHATBOT_MODO=http`, URL, clave publishable y token, cargados con un script que no muestra los valores. El archivo de conexión del Grupo 5 queda en `.gitignore`.
- [x] Prueba del adaptador contra el servicio real: respuesta, seguimiento de la conversación, `fuera_de_alcance` y `derivar_medico`.
- [x] Cliente: reintento único ante 429 y `detail` del 503.
- [x] `POST /api/chatbot/`, solo para el Paciente, con schemas de entrada y salida.
- [x] Pantalla «Asistente» del Paciente: conversación, aviso de asistente automático y de datos personales, límite de 1000 caracteres, estados de carga y error.
- [x] Pedido del usuario (2026-11-25, misma jornada): el chatbot pasa de un ítem del menú a una burbuja flotante abajo a la derecha, que se abre como ventana no modal y conserva la conversación al navegar. Se quitaron la página, la ruta y el ítem del menú.
- [x] Tests: cliente (429 con reintento, 503 con detail), servicio y endpoint (403 para otros roles, 422 de validación).
- [x] `revisor-backend` APROBADO (iteración 2) y `revisor-calidad` APROBADO (iteración 3).
- [ ] Sincronizar el WBS compartido (pendiente).

## Archivos que toca
- `sistema/app/integraciones/chatbot/` (cliente_http.py, protocolo.py) e `integraciones/tests.py`
- `sistema/app/notificaciones/` (services.py, schemas.py, controller.py, tests.py) y `config/api.py`
- `sistema/frontend/src/`: servicio, `components/chatbot/ChatbotFlotante.tsx` montado en `layout/Shell.tsx`, estilos `.chatbot*`
- `sistema/app/AGENTS.md` (criterio técnico) y `docs/guias/integraciones.md`

## Notas
- El token del Grupo 5 también figura en `explicaciones-APIs/explicaciones-individual/CHATBOT-API.md`, versionado por otro integrante el 2026-11-17 (commit 45fc593, ya publicado en origin). El usuario decidió dejarlo así (2026-11-25). Si se filtra, el contrato §1 prevé pedir un token nuevo al Grupo 5.
- Peor caso de una consulta: unos 50 s (20 s de timeout, hasta 10 s de espera por un 429 y un reintento de 20 s).
