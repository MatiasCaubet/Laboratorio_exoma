╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌
 Plan — Implementación del Sistema core (backend Django+Ninja + frontend React)

 Context

 El backend sistema/app/ hoy tiene Django 6.1 + Ninja, config/api.py con NinjaAPI y router de logistica, y modelos en usuarios, pacientes y estudios. No hay frontend ni clientes de APIs externas. El usuario pide implementar el Sistema core (rama t-3 del WBS) con estas condiciones:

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

2. Plan en app/plans/fases/NN-<fase>.md, hecho con plantilla-fase.md y trazado a D-, P- y LEL/ESC. La implementación de cada módulo se detalla en plans/features/ y cada feature indica su fase.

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
  Las funciones que dependen de un stub muestran claramente que el dato es simulado. Las deseables de t-3-12 quedan fuera, salvo que el usuario las pida.
  Índice de fases

| Fase | Objetivo                                                                                     | Estado    | Archivo                             | Pantallas del prototipo                                                   | Escenarios clave                        |
| ---- | -------------------------------------------------------------------------------------------- | --------- | ----------------------------------- | ------------------------------------------------------------------------- | --------------------------------------- |
| 00   | Conciliación sin código: modelo v1.3 vs LEL/Escenarios, guías modelo_datos e integraciones   | aprobado  | plans/fases/00-conciliacion.md      |                                                                           |                                         |
| 01   | Base técnica: apps, NinjaAPI, settings, auth sesión+CSRF, httpx                              | en curso  | plans/fases/01-base-tecnica.md      |                                                                           |                                         |
| 02   | Modelo de dominio: Auditable, Rol, models por tabla v1.3, estados TextChoices, restricciones | en curso  | plans/fases/02-modelo-dominio.md    |                                                                           |                                         |
| 03   | Integraciones: protocolo stub/HTTP, fábrica, SNOMED real, simuladores                        | aprobado  | plans/fases/03-integraciones.md     |                                                                           |                                         |
| 04   | Frontend React+Vite, tokens, shell prototipo, menús por rol      | pendiente | plans/fases/04-frontend.md          |                                                                           |                                         |
| 05   | usuarios t-3-3                                                                               | pendiente | plans/fases/05-usuarios.md          | login, Paciente_Perfil, autorregistro Médico/Admin/Gerente                | ESC-01/02/05/07; P-09                   |
| 06   | pacientes t-3-4                                                                              | pendiente | plans/fases/06-pacientes.md         | Medico_AltaPaciente (SNOMED + CDSS + familiograma)                        | ESC-03/04/35–38/51/52/65/66             |
| 07   | estudios t-3-5                                                                               | pendiente | plans/fases/07-estudios.md          | Medico_AltaEstudio, Medico_MisEstudios, Gerente_Catalogo                  | ESC-06/08/09/29/53–56/67/68/73          |
| 08   | gestion_economica t-3-6                                                                      | pendiente | plans/fases/08-gestion-economica.md | Admin_Presupuestos, Paciente_Presupuesto, Gerente_Cupones, Medico_Cupones | ESC-10–14/30–33/39/40/46/49/57–60/63/74 |
| 09   | extracciones t-3-7                                                                           | pendiente | plans/fases/09-extracciones.md      | Paciente_Turno, Admin_Muestras (avisos)                                   | ESC-15–18/41–43/50/61/69; D-16          |
| 10   | logistica t-3-8                                                                              | en curso  | plans/fases/10-logistica.md         | Transportista_Ruta/Parada, Admin_Muestras (lotes), Admin_Envios           | ESC-19–23/44/45/71/72; D-08, D-18       |
| 11   | resultados t-3-9                                                                             | pendiente | plans/fases/11-resultados.md        | Bio_Bandeja, Bio_Variantes, Bio_Informados, Paciente_Historial            | ESC-24–28/47/62                         |
| 12   | notificaciones t-3-10 y bandeja t-3-12-1                                                     | pendiente | plans/fases/12-notificaciones.md    | Admin_Bandeja, avisos                                                     | ESC-70/48; D-17                         |

Notas fases en curso

- 01 Base técnica: falta autenticación login/logout/me/cambiar-contraseña, helper requiere_rol, httpx, apps gestion_economica/extracciones/resultados/notificaciones.

- 02 Modelo de dominio: falta base Auditable, TextChoices de estados, CambioDeEstado, restricciones, comando cargar_datos_iniciales.

- 10 Logistica: models sin campos definidos, services con NotImplementedError, sin endpoints funcionales.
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
  - app/plans/fases/NN-*.md, uno por fase.
  - Estructura_Repositorio_Exoma.md (nivel 0) dice «frontend pendiente». Se propone al usuario actualizarlo; no se cambia sin su consentimiento.
  
  Verificación
  
  - poetry run python manage.py check y makemigrations --check --dry-run, que no tocan la base.
  - poetry run python manage.py test con DATABASE_URL vacío, así usa SQLite temporal y no Postgres. Cubre las reglas de cada fase: genes obligatorios (D-12), más de 5 inasistencias (D-16), lote de 10 con Pompe urgente (D-08) y transiciones de estado.
  - Smoke test real de SNOMED con la clave del .env.
  - Frontend: npm run build y npm run lint. Recorrido manual con runserver (SQLite) + npm run dev, comparando cada pantalla con su .dc.html en Chrome (claude-in-chrome).
  - Por fase: revisor-backend y revisor-calidad en APROBADO.
