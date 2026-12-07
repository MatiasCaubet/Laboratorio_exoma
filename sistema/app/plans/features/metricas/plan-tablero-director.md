# Plan — Feature Tablero de la Dirección (métricas, analítica y proyecciones)

**Fase:** 13 (nueva, fuera de las fases 00–12; decisión del proyecto D-41)

**Objetivo:** un rol de solo lectura, «Director/a del laboratorio», con un tablero de métricas agregadas. Se organiza en pestañas por tema: Estudios, Ingresos, Clínica, Extracciones, Logística, Bioinformática, Médicos y catálogo, Sistema y Proyecciones. La pestaña Inicio es configurable: el Director/a fija métricas de las demás pestañas. Todos los gráficos, tarjetas y componentes usan shadcn/ui y los charts de shadcn (Recharts).

**Origen:**
- Instrucción del usuario del 2026-12-05: la cátedra dio libertad creativa total; rol nuevo; pestañas; Inicio configurable; proyecciones de ingresos y datos proyectivos; shadcn charts obligatorios.
- Propuesta aprobada por `revisor-calidad` (iteración 3): `docs/tableros y visualizaciones/propuesta_tablero_direccion_v1.1.md`.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-05.
- **D-41:** el rol es un actor nuevo decidido por el proyecto. No resuelve P-15 ante el PO, no es S09 (P-11), y el alta de la cuenta sigue en P-09. El 2FA se aplica por extensión de P-44.
- **§3.1.1 de la propuesta, ajustada:**
  - Habilitación vigente según D-28: un Pago o una Autorización posteriores al último retorno a Por pagar (D-16).
  - Retorno D-16 de un estudio de obra social: queda «Sin determinar» (P-10).
  - Turno vencido sin Muestra ni inasistencia: «Esperando aviso del centro» (P-16/P-10).
  - Fila Informado, sin acción.
  - El reclamo del Paciente no habilita el turno por sí solo (ESC-40, P-25).
  - El lote incompleto espera «más Muestras», no una acción.
  - Las conciliaciones de FedEx y del Ministerio van separadas de la espera normal.
- **Proyecciones:** son estimaciones, no reglas. Tendencia lineal o promedio móvil sobre el histórico, en USD, con el neto de N4. El pipeline es el importe guardado en los Presupuestos sin Pago vigente, sin la vía obra social y rotulado «potencial, no comprometido». La capacidad de turnos es Firme (L–V 9–18, 15 min, sin feriados). La entrada de datos crudos hoy es simulada (P-03). No se proyectan obra social (P-06), hallazgos (P-04) ni reanálisis (P-05). Con pocos datos: «sin datos suficientes».
- **Privacidad:** el Director/a no accede a Informes, variantes por estudio, datos crudos ni Familiogramas (D-26). Solo ve agregados. Zonas 23 y 25 y P-43 siguen abiertas.

**Skills aplicadas:**
- `.claude/skills/django-ninja-api/`: router, schemas, servicios, roles y tests.
- `.claude/skills/exoma-ux-ui/`: shadcn, Nielsen y Mandel.
- `ninja-react-contract`: contratos TypeScript.

**Estado:** aprobado. La primera entrega fue aprobada el 2026-12-05. La ampliación del almacén de datos con esquema estrella (2026-12-06) la aprobó `revisor-backend` en la iteración 6 y `revisor-calidad` en la iteración 2.

## Ampliación 2026-12-06: almacén de datos con esquema estrella

Instrucción del usuario del 2026-12-06, decisión del proyecto anotada en D-41: las visualizaciones se arman sobre un almacén de datos que consume de la base original, con niveles de agregación por pestaña y por gráfico. Consulta a `analista-requerimientos` del mismo día:
- Ninguna fuente prohíbe ni autoriza las copias derivadas, así que se guardan sin datos identificatorios.
- Síntomas, diagnósticos presuntivos y variantes van sin clave de Paciente ni de Estudio.
- La zona 23 se amplía.
- La jerarquía médico → especialidad usa un puente.
- No se muestran tiempos por persona.
- La «próxima acción» se calcula a la fecha de la carga.
- Los reingresos quedan como cuentas.

- **App `almacen`:**
  - `models.py`: dimensiones, hechos, puentes, agregados diarios y `Carga`.
  - `etl.py`: carga completa en una transacción.
  - `extraccion.py`: lecturas de la base operativa.
  - `proxima_accion.py`, que se movió desde `metricas`.
  - `consultas.py`: rangos, cubetas y series por nivel.
  - `router.py`: base aparte opcional.
  - Comando `actualizar_almacen` y migración `almacen/0001`.
- **`metricas`:**
  - `pestanas.py` se reescribió para leer solo el almacén, con un registro `GRAFICOS` que declara qué niveles admite cada gráfico.
  - Endpoints nuevos: `?nivel=` en las pestañas, `PUT /graficos/{clave}/nivel` y `POST /almacen/actualizar`.
  - `PreferenciaTablero.niveles`.
  - El PUT de Inicio conserva los valores que no se envían.
- **Frontend:**
  - «Agrupar la pestaña por» (SegmentedControl).
  - Selectores «Agrupar por» y «Ver por» en cada gráfico que los admite.
  - «Datos al …», aviso de desactualizado y botón «Actualizar datos».
- **Diseño final y diagramas:** `docs/tableros y visualizaciones/almacen_de_datos.md`.

## Diseño

**Backend:** app `metricas`.
- `models.py`: `PreferenciaTablero` (Auditable). Una por Director/a: lista ordenada de claves de Inicio, período por defecto y umbrales de las alertas (estancados, lote demorado, inasistencia). Es la única tabla nueva y tiene su migración `metricas/0001`.
- `catalogo.py`: claves estables de métricas por pestaña, el conjunto inicial de 14 tarjetas y el límite de 16.
- `privacidad.py`: supresión de valores chicos (menos de 5) y supresión complementaria, aplicadas en el servidor.
- Consultas: desde el 2026-12-06 las métricas leen el almacén (`almacen/consultas.py` y `metricas/pestanas.py`); las lecturas de la base operativa están solo en el ETL (`almacen/extraccion.py`, `almacen/etl.py`).
- `proyecciones.py`: regresión lineal por mínimos cuadrados con banda de ±1 desvío de los residuos, y promedio móvil. Si hay menos de 4 períodos con datos, devuelve «sin datos suficientes».
- `services.py`: un servicio por pestaña con `requiere_rol(DIRECTOR)`.
- `controller.py`:
  - `GET /api/metricas/pestanas/{pestana}?desde&hasta&umbral_dias`;
  - `GET /api/metricas/resumen`;
  - `GET/PUT /api/metricas/inicio`.

  Las respuestas son genéricas: indicadores y gráficos con su tipo, series y datos ya agregados.
- **Rol:** `usuarios.roles.DIRECTOR = "Director/a del laboratorio"` se suma a `ROLES`, se siembra con `cargar_datos_iniciales` y queda mapeado al slug `director`. El usuario de prueba es `director_test`, en `cargar_usuarios_prueba`.
- **Datos de demostración:** comando `cargar_demo_metricas --base-local`, solo para la base local. Se rechaza sin `DEBUG`, sin la bandera o si la base no es SQLite o un PostgreSQL en esta máquina, y crea un historial de 12 meses. **Excepción explícita a la regla de la fase 02:** escribe directo y retrocede fechas con `update()` de QuerySet. Por eso solo corre en la base local; los Pagos quedan sin RegistroFinanciero y los Informes sin PDF.

**Frontend:**
- `components/ui/shadcn/chart.tsx` generado con la CLI. Ajustes: import de `cn` y selector oscuro `[data-theme=dark]`.
- Paleta `--chart-1..6` en `shadcn-theme.css`, para los temas claro, oscuro y de contraste alto.
- `components/metricas/`: `TarjetaIndicador` (Card), `TarjetaGrafico` (Card + ChartContainer con barras, barras apiladas, barras horizontales, líneas, áreas con banda, dona, radar y radial), `TablaMetrica` y el botón «Fijar en Inicio».
- `pages/director/Tablero.tsx`:
  - Pestañas de shadcn (`Tabs`), con la pestaña elegida en la URL.
  - Filtro de período (Select y DatePicker).
  - Resumen y alertas.
  - Exportación de cada tarjeta a CSV y del reporte a PDF (impresión).
  - Inicio con «Quitar», «Subir», «Bajar» y «Restablecer».
- Ruta `/director/tablero` (carga diferida), `INICIO_POR_ROL.director`, diálogo «Configurar tablero» (período por defecto y umbrales), ítem de la Sidebar y `services/metricas.ts` con sus tipos.

## Checklist de pasos
- [x] D-41 en DECISIONES.md y nota en CONTEXTO_DOMINIO. ESPECIFICACION_VIGENTE, LEL, Análisis y Modelo quedan señalados en D-41 para revisión: `Documentación de requerimientos/` es de solo lectura para esta tarea.
- [x] App `metricas`: modelo, migración, catálogo, privacidad, consultas, proyecciones, servicios, controller y registro en `config/api.py` y `INSTALLED_APPS`.
- [x] Rol DIRECTOR: roles, slug, semilla y usuario de prueba.
- [x] Comando de datos de demostración.
- [x] Tests: permisos (403 para el resto de los roles), supresión, proyecciones, preferencias (validación de claves y límite) y forma de cada pestaña.
- [x] Frontend: chart de shadcn, componentes, página, rutas, tipos y servicio.
- [x] Lint, `tsc` y build del frontend; suite del backend.
- [x] `revisor-backend` APROBADO en la iteración 2, y de nuevo en la iteración 3 tras las correcciones de `revisor-calidad`.
- [x] `revisor-calidad` APROBADO en la iteración 3 (2026-12-05). En la iteración 1 no aprobó: se ocultaron las tasas clínicas con numerador o complemento chicos y se implementó la configuración de umbrales y período. En la iteración 2 faltaba la revisión técnica de esos cambios.
- [x] app/AGENTS.md (criterio técnico) y skill `exoma-ux-ui` §2.6 bis.
- [x] WBS compartido: nodo t-3-12-9 (2026-12-05).

## Archivos que toca
- `sistema/app/metricas/**` (nuevo)
- `sistema/app/config/api.py`, `config/settings.py`
- `sistema/app/usuarios/roles.py`, `usuarios/models.py` (slug), `usuarios/management/commands/cargar_usuarios_prueba.py`
- `sistema/frontend/src/components/ui/shadcn/chart.tsx`, `components/metricas/**`, `pages/director/**`, `routes/**`, `layout/Sidebar.tsx`, `services/metricas.ts`, `types/metricas.ts`, `styles/shadcn-theme.css`
- `sistema/DECISIONES.md`, `CONTEXTO_DOMINIO.md`, `app/AGENTS.md`

## Cómo se verifica
- Tests: `poetry run python manage.py test metricas --settings=config.test_settings` y la suite completa.
- Checklist: `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` para cada endpoint nuevo.
- Revisión: `revisor-backend` (iteraciones hasta APROBADO) y después `revisor-calidad`.
- Manual: `director_test` en Chrome. Revisar cada pestaña, fijar y quitar tarjetas, temas claro, oscuro y de contraste alto, 375 px, exportar CSV e imprimir.

## Ampliación 2026-12-06: tipos de gráfico, visibilidad y tarjetas propias

- Pedido del usuario: lo temporal en línea de tiempo; distribuciones de hasta 5 categorías en dona o torta (a elección); de más de 5, en treemap; tarjetas propias en Inicio; activar y desactivar gráficos por pestaña; preferencias persistentes; accesible y responsive.
- Análisis: consulta a `analista-requerimientos`. Las tarjetas se anotan en D-41 y la presentación es criterio técnico.
- Backend: `pestanas._forma_visual`, `DefGrafico.distribucion`, `PreferenciaTablero.ocultos/niveles_pestana`, modelo `TarjetaPersonalizada` (migración `metricas/0001` regenerada, sin versionar todavía) y `metricas/tarjetas.py`, con sus endpoints.
- Frontend: `Circular` (dona y torta) y `TreemapMetrica` en `GraficoMetrica.tsx`; selector «Forma» y acción «Ocultar» en `TarjetaMetrica.tsx`; `TarjetasPersonales.tsx` (diálogo de shadcn); menú «Personalizar pestaña» (`DropdownMenuCheckboxItem`) en `Tablero.tsx`.
- Evidencia:
  - `metricas`: 58 tests OK (2 skips en SQLite); en PostgreSQL local, 58 OK sin skips, con la prueba de altas simultáneas de tarjetas.
  - Corrección de la iteración 1 de `revisor-backend`: las tarjetas con filtro por patología toman sus valores del desglose de todas las patologías (número) y de la tabla períodos × patologías con `suprimir_tabla` (línea), igual que la pestaña Clínica. El alta bloquea la preferencia del actor y cuenta sin `FOR UPDATE`. El límite y el orden inválido devuelven 400. La forma dona o torta se conserva cuando no se envía.
  - Frontend: tsc, lint y build OK.
  - Chrome, en ancho de escritorio: se creó una tarjeta con línea de tiempo y se ocultó y volvió a mostrar una métrica.
  - No se pudo probar el ancho de celular porque la ventana estaba maximizada.

## Evidencia (2026-12-06, almacén)
- Suite del backend: `Ran 735 tests — OK (skipped=15)`; `metricas` y almacén: 48 tests OK (en PostgreSQL local, sin skips, incluida la concurrencia de cargas).
- Niveles en todas las pestañas: Clínica, Logística y Sistema suman series de tiempo; Proyecciones se ve por semana o por mes.
- `retornos_a_pago` cuenta los cambios a Por pagar posteriores a un Turno sacado.
- Frontend: tsc, lint y build OK.
- Con los datos de demo, el ETL carga unas 5.000 filas en 29 tablas en 0,4 s; las pestañas responden en 15 a 55 ms.
- Chrome: niveles de pestaña y de gráfico, «Datos al …» y «Actualizar datos».

## Evidencia (2026-12-05)
- Suite del backend: `Ran 718 tests — OK (skipped=14)`; `metricas`: 31 tests OK.
- `revisor-backend`: NO APROBADO en la iteración 1 (seis hallazgos corregidos) y APROBADO en la iteración 2.
- Frontend: `npx tsc -b` y `npm run lint` sin errores; `npm run build` OK. El tablero se carga aparte (chunk propio con Recharts).
- Recorrido en Chrome con `director_test` sobre la base local con `cargar_demo_metricas`:
  - Inicio con resumen y alertas, y pestañas Estudios, Clínica y Proyecciones verificadas.
  - Una sola consulta por pestaña y período (se corrigió un bucle del resumen).
  - Valores protegidos rotulados.

## Notas
- La migración `metricas/0001` se regeneró antes de versionarse. Si alguien aplicó la versión anterior en su base local, tiene que correr `migrate metricas zero` y después `migrate`. Nunca contra la base compartida.
- **Pendientes técnicos fuera de esta feature** (revisor-backend, iteración 1; no se corrigen acá):
  - (a) Un Estudio en Creado con Pago o Autorización no puede reservar turno: `situacion_reserva` lo rechaza, y ni `registrar_pago_particular` ni `registrar_autorizacion` hacen la transición Creado → Por pagar. El tablero lo muestra como «Sin determinar».
  - (b) `Pago.origen` del pago particular es texto libre (`gestion_economica/schemas.py`): conviene restringirlo, porque el neto de N4 y los medios de pago dependen de él.
- Los umbrales (por ejemplo, días de «estancado») son configurables por parámetro y no son reglas de dominio (P-15).
- Lo no medible queda rotulado en la interfaz:
  - tramos administrativos y Sankey: historial incompleto;
  - En viaje → Siendo procesado: P-03;
  - tasa por obra social: los rechazos no guardan la obra social;
  - fallos de integración: no hay registro persistente.

## Cierre de seguimiento
- [x] Documentación e índice global actualizados con evidencia (fila 13 de `plans/plan-global-implementacion.md`).
- [x] WBS compartido sincronizado (nodo t-3-12-9).
