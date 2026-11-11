╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌
 Plan — Implementación del Sistema core (backend Django+Ninja + frontend React)

 Context

 El backend sistema/app/ es hoy un esqueleto: Django 6.1 + Ninja, una NinjaAPI vacía en config/urls.py y la app usuarios/ sin contenido. No hay modelos, frontend ni clientes de APIs externas. El usuario pide implementar el Sistema core (rama t-3 del WBS) con estas condiciones:
 - Seguir la disposición, presentación y navegación del prototipo (Documentación de requerimientos/Prototipo/*.dc.html).
 - Consumir las 10 APIs de TTPS 2026 – Módulos adicionales.pdf. La SNOMED (grupo 4) ya es real; las demás quedan con stubs hasta tener las claves.
 - Seguir el modelo de datos v1.3 (las imágenes conceptual/lógico/físico en app/). Ante inconsistencias prevalece el nivel 0.
 - Llevar el seguimiento en el WBS compartido (el WBS se ajusta al nivel 0) y actualizar la documentación de nivel 1 a medida que se implementa.

 Decisiones del usuario en esta sesión (2026-11-07):
 - Frontend en React + Vite.
 - Alcance: todo el core, por fases, sin cambiar a los responsables del WBS.
 - Stubs: cliente intercambiable stub/HTTP elegido por variable de entorno.
 - Base de datos: no crear tablas en esta sesión. El equipo está armando la base Postgres, así que no se ejecuta migrate contra Postgres.

 Restricciones de proceso (nivel 0 §10 y app/AGENTS.md)

 Cada fase sigue este ciclo:
 1. Consulta a analista-requerimientos.
 2. Plan en app/plans/NN-<fase>.md, hecho con plantilla.md y trazado a D-, P- y LEL/ESC.
 3. Implementación.
 4. revisor-backend, con correcciones hasta APROBADO.
 5. revisor-calidad, hasta APROBADO.
 6. Plan marcado como aprobado.
 7. Actualización del WBS y de la documentación de nivel 1.

 Además:
 - Commits solo si el usuario los pide, y sin coautor (memoria del usuario).
 - Las decisiones técnicas van como Criterio técnico derivado en app/AGENTS.md. Los vacíos de dominio van como P-xx en DECISIONES.md.

 Divergencias ya detectadas (se registran y no se resuelven en silencio)

 Módulos externos (PDF) frente al nivel 0:
 - CDSS (API 4): valida solo «al menos un síntoma cardinal». El nivel 0 pide «cardinal o dos secundarios», con P-01 abierto. El core conserva su propia validación (V01) y toma la API solo como fuente de la Patología sospechada (D-10, P-19). La estrategia de la CDSS se configura desde el core.
 - Vouchers (API 3): tiene obtener, validar (fecha y no uso) y marcar como usado. Según D-19, el Gerente crea los Cupones y estos se asignan médico → paciente dentro del core. La vigencia es P-07. Propuesta: el core gestiona creación y asignación, y usa la API para validar y marcar el uso al aplicar al Pago. Se registra como pendiente.
 - Obras sociales (API 6): expone el % de cobertura y una web para autorizar o rechazar. El nivel 0 dice que no se inventa cobertura parcial (P-06) y que el Administrativo registra autorizado o rechazado (ESC-14). Se guarda el catálogo, pero el % no se aplica. El alta del estudio en la API conserva el registro de la decisión por parte del Administrativo.
 - FedEx (API 10): el core envía día, hora y lugar, y FedEx devuelve una URL de estado. ESC-21 dice que el Administrativo entrega a FedEx la URL del Sample set. Se adopta el contrato de la API y la diferencia se señala para revisar ESC-21.
 - Recorridos (API 9): es deseable (P-11). La Orden del día sigue siendo fija para el Transportista.
 - Sin API entre las 10: Ministerio, Facility de secuenciación y Bot de mensajería. Se implementan como simuladores internos (WBS t-3-11-7/9/10).

 Modelo físico v1.3 frente al nivel 0:
 - obra_social.porcentaje_cobertura y pago.porcentaje_cobertura chocan con P-06.
 - autorización.pdf_decisión_judicial choca con D-20 y P-25: el reclamo es directo del Paciente.
 - cupón no tiene cantidad ni grupo (D-19).
 - Faltan el estado del Sample set (E19, Pompe urgente) y el origen por Transportista (D-18).
 - El contador de inasistencias (D-16) se deriva de turno.inasistencia, pero su alcance es P-10.

 Antes de escribir los modelos, analista-requerimientos completa este listado.

 Fases

 Fase 0 — Conciliación (sin código)

 - Consultar a analista-requerimientos: modelo v1.3 contra LEL v3.2, Escenarios v1.1 y Modelo_Conceptual_Core_v1.1.md, más las divergencias de las APIs.
 - Escribir app/docs/guias/modelo_datos.md: la tabla v1.3 → model Django con cada ajuste y su referencia D/P/LEL.
 - Escribir app/docs/guias/integraciones.md: las 10 APIs con su contrato conocido, el modo stub/HTTP y las variables de entorno.

 Fase 1 — Base técnica (WBS t-3-1-2, t-3-1-3, t-3-1-6)

 - Crear las apps de Estructura_Repositorio_Exoma.md: pacientes, estudios, gestion_economica, extracciones, logistica, resultados y notificaciones, más el paquete integraciones/ sin app. Seguir la estructura interna models/schemas/services/controller/tests.
 - Crear config/api.py con la NinjaAPI y el registro de routers; config/urls.py lo importa.
 - Ajustar settings: AUTH_USER_MODEL = "usuarios.Usuario", que se define antes de la primera migración. Además es-ar, America/Argentina/Buenos_Aires, las apps y las variables de integraciones en .env.example.
 - Autenticación con sesión de Django + CSRF, usando django_auth de Ninja. Endpoints login, logout, me y cambiar-contraseña (ESC-05). Un helper requiere_rol(...) en usuarios/services.py; los servicios reciben el actor, no el request.
 - Agregar httpx en pyproject.toml para los clientes.

 Fase 2 — Modelo de dominio (WBS t-3-2-1 a t-3-2-5)

 - Una base abstracta Auditable con fecha_creacion y fecha_actualizacion (D-21), y Rol como entidad (D-22).
 - Un model por cada tabla del físico v1.3, con los ajustes de la Fase 0, ubicado en el módulo que le corresponde.
 - Estados como TextChoices con las etiquetas de N-01 y LEL E01–E19. CambioDeEstado registra cada transición y se escribe desde un servicio único por entidad.
 - Restricciones de base y transacciones para los recursos que compiten: turnos cada 15 minutos (CT-04/CT-05) y capacidad de los Sample sets.
 - Correr solo makemigrations; nunca migrate contra Postgres. Agregar el comando cargar_datos_iniciales (roles, las 5 patologías de D-01, especialidades y provincias), escrito pero no ejecutado contra Postgres.

 Fase 3 — Integraciones (WBS t-3-11)

 - integraciones/<api>/: un protocolo, más cliente_http.py y stub.py.
 - La fábrica obtener_cliente("cdss") elige la implementación con INTEGRACION_<API>_MODO=stub|http, _URL y _KEY.
 - SNOMED queda en HTTP real según sistema/app/docs/integraciones/snomed/INSTRUCTIVO_GRUPOS.md: X-API-Key, x-region y timeout de 15 s. La clave va en SNOMED_API_KEY dentro de .env.
 - Hay un proxy /api/sintomas en el backend para que la clave nunca llegue al frontend.
 - Los stubs devuelven datos plausibles y deterministas: genes reales de las 5 patologías y variantes ficticias marcadas como tales.
 - Simuladores internos para Ministerio (CSV → PDF), Facility (estados y datos ACTG) y Bot de mensajería.

 Fase 4 — Frontend (WBS t-3-1-5, t-3-1-7)

 - Proyecto sistema/frontend/ con Vite, React y TypeScript, react-router, src/{components,pages,services,assets} y proxy de Vite a :8000.
 - Llevar los tokens del prototipo a src/styles/tokens.css:
   - Colores: #12313A, #0F5F63, #F4F6F5, #1B2430 y #D9DEDC.
   - Fuentes: IBM Plex Sans y Mono.
   - Componentes: .card, .sec, tablas, .btn/.btnp, .in/.lbl y la píldora de estado .st.
 - Shell igual al prototipo: barra superior oscura (logo ADN, «Laboratorio Central · Exoma Clínico», «Rol: …», nombre del usuario) y menú lateral por rol.
 - Se omiten el aside «Flujo de datos» y el badge «MAQUETA», porque son documentación de la maqueta.
 - La Transportista tiene un layout móvil con la barra «Recorrido | Historial | Perfil».
 - Menús exactos según el prototipo. Médico: Alta de paciente, Alta de estudio, Estudios de mis pacientes (D-15), Cupones. Paciente, Administrativo (la bandeja como inicio, D-17), Bioinformático y Gerente siguen igual el prototipo.
 - La pantalla de login no existe en el prototipo: se hace con el mismo estilo de card y se documenta.

 Fases 5–12 — Módulos, en el orden del flujo del estudio

 Cada uno tiene schemas, services, controller, tests y pantallas.

 ┌──────┬─────────────────────────────────────────────┬───────────────────────────────────────────────────────────────────────────┬─────────────────────────────────────────┐
 │ Fase │                Módulo (WBS)                 │                          Pantallas del prototipo                          │            Escenarios clave             │
 ├──────┼─────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────┤
 │ 5    │ usuarios t-3-3                              │ login, Paciente_Perfil, autorregistro Médico/Admin/Gerente                │ ESC-01/02/05/07; P-09                   │
 ├──────┼─────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────┤
 │ 6    │ pacientes t-3-4                             │ Medico_AltaPaciente (SNOMED + CDSS + familiograma)                        │ ESC-03/04/35–38/51/52/65/66             │
 ├──────┼─────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────┤
 │ 7    │ estudios t-3-5                              │ Medico_AltaEstudio, Medico_MisEstudios, Gerente_Catalogo                  │ ESC-06/08/09/29/53–56/67/68/73          │
 ├──────┼─────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────┤
 │ 8    │ gestion_economica t-3-6                     │ Admin_Presupuestos, Paciente_Presupuesto, Gerente_Cupones, Medico_Cupones │ ESC-10–14/30–33/39/40/46/49/57–60/63/74 │
 ├──────┼─────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────┤
 │ 9    │ extracciones t-3-7                          │ Paciente_Turno, Admin_Muestras (avisos)                                   │ ESC-15–18/41–43/50/61/69; D-16          │
 ├──────┼─────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────┤
 │ 10   │ logistica t-3-8                             │ Transportista_Ruta/Parada, Admin_Muestras (lotes), Admin_Envios           │ ESC-19–23/44/45/71/72; D-08, D-18       │
 ├──────┼─────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────┤
 │ 11   │ resultados t-3-9                            │ Bio_Bandeja, Bio_Variantes, Bio_Informados, Paciente_Historial            │ ESC-24–28/47/62                         │
 ├──────┼─────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────┤
 │ 12   │ notificaciones t-3-10 y la bandeja t-3-12-1 │ Admin_Bandeja, avisos                                                     │ ESC-70/48; D-17                         │
 └──────┴─────────────────────────────────────────────┴───────────────────────────────────────────────────────────────────────────┴─────────────────────────────────────────┘

 Las funciones que dependen de un stub muestran claramente que el dato es simulado. Las deseables de t-3-12 quedan fuera, salvo que el usuario las pida.

 Seguimiento del WBS (ArtifactData, colección nodes, con if_version)

 - Al aprobar el plan:
   - t-3-1-5: anotar «React + Vite», decidido el 2026-11-07.
   - t-3-11: reescribir sus hojas para que coincidan con las 10 APIs del PDF (agregar los clientes de Avisos, Chatbot y Recorridos) y marcar Ministerio, Facility y Bot como simuladores internos.
   - Agregar en d las divergencias de arriba, con la nota de que prevalece el nivel 0.
 - Por fase: poner s: "curso" al empezar y s: "hecho" con h: <fecha> al quedar APROBADO por revisor-calidad.
 - Los responsables (r) y los plazos no se tocan.

 Documentación de nivel 1 a actualizar

 - app/AGENTS.md:
   - Cómo correr el frontend.
   - Cómo testear: poetry run python manage.py test con SQLite, sin DATABASE_URL.
   - Variables de integraciones.
   - Criterios técnicos derivados: React+Vite, sesión+CSRF y la fábrica stub/HTTP.
 - app/README.md, app/docs/README.md y las guías nuevas de la Fase 0.
 - app/plans/NN-*.md, uno por fase.
 - Estructura_Repositorio_Exoma.md (nivel 0) dice «frontend pendiente». Se propone al usuario actualizarlo; no se cambia sin su consentimiento.

 Verificación

 - poetry run python manage.py check y makemigrations --check --dry-run, que no tocan la base.
 - poetry run python manage.py test con DATABASE_URL vacío, así usa SQLite temporal y no Postgres. Cubre las reglas de cada fase: genes obligatorios (D-12), más de 5 inasistencias (D-16), lote de 10 con Pompe urgente (D-08) y transiciones de estado.
 - Smoke test real de SNOMED con la clave del .env.
 - Frontend: npm run build y npm run lint. Recorrido manual con runserver (SQLite) + npm run dev, comparando cada pantalla con su .dc.html en Chrome (claude-in-chrome).
 - Por fase: revisor-backend y revisor-calidad en APROBADO.
