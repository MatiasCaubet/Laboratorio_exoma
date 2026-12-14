# GenomIT — Guía de estudio para la defensa

Versión 1.1, 14 de diciembre de 2026. Equipo de cuatro integrantes. Código de referencia `development` en `2537630`.

**Cambios de la versión 1.1.** Se actualizó la guía con lo integrado en `development` después de la versión 1.0 (`932f7ec`, 9/12):

- Corrección del profesor sobre Patologías (D-30, 12/12). Alta Paciente ya no consulta Apigen y suma un selector manual de las Patologías de D-01. Alta Estudio obtiene con Apigen los Genes de todas las Patologías.
- Errores de Alta Paciente por campo (`errores` en el `422`) y DNI de hasta 8 dígitos en la pantalla.
- Nombre de Gen único y reintento ante altas concurrentes.
- Cupones: filtro por estado, más nuevos primero, tope de 100 por lote y mapeo de rechazos del módulo.
- Consulta periódica automática de FedEx con APScheduler y su estado en Tareas del sistema.
- Tablero: jerarquías con roll-up y drill-down en gráficos, indicadores y tarjetas, nuevas dimensiones del almacén y la migración `almacen/0002`.
- Autocompletado del navegador en la tarjeta simulada.

El recorrido de la defensa sigue un Estudio desde el alta por el Médico tratante hasta la publicación del Informe. Después, la Dirección vuelve a mirar ese circuito en forma agregada en el tablero. Los capítulos técnicos sirven para estudiar qué hace cada rol, qué archivos intervienen, qué recibe y devuelve la API y cómo responde el sistema ante errores.

## 1. Exposición presencial de 20 a 30 minutos

| Tiempo base | Integrante | Qué muestra y qué explica |
|---|---|---|
| 0–5 min | 1 | Arquitectura y roles en 1 min. Alta de Paciente y Alta de Estudio en 4 min. Seguir un Síntoma desde SNOMED hasta la Patología del Alta Paciente y los Genes que Apigen devuelve al preparar el Estudio. |
| 5–10 min | 2 | Presupuesto, pago o cobertura y Turno. Mostrar un Estudio con cobertura parcial y cómo queda habilitada la reserva. Mencionar los avisos, el Tutor y la diferencia entre asignar y canjear un Cupón. |
| 10–15 min | 3 | Muestra, Orden del día, llegada, Sample set, Ministerio, FedEx y Facility. Hacer una acción en vivo y seguir las otras etapas con registros ya preparados. |
| 15–20 min | 4 | Tomar un Estudio y mostrar su Informe en 2 min. Usar 3 min para comparar un indicador de Estudios y una proyección del tablero, con fecha de carga y privacidad. |

Para 30 minutos, agreguen 2 min de Familiograma y Hallazgos secundarios, 2 min de vencimiento y reclamo, 2 min de remuestreo y revisión de una Orden, 2 min de personalización y navegación por niveles del tablero y 2 min de preguntas o margen para cambiar de cuenta. En 20 minutos, dejen las alternativas y los detalles de endpoints como material de consulta.

### Preparar el recorrido

- Cargar la demo el día del ensayo en una base local vacía con `DEBUG` y `cargar_demo --base-local`, desde `app/` y con las migraciones aplicadas. El comando genera escenarios ficticios y 12 meses de historia para el tablero, con 900 Estudios de historia por defecto. El resumen asigna los usuarios de Paciente a cada caso.
- Abrir sesiones separadas por rol mediante perfiles del navegador. Para la clínica usar `dra.benitez`, para la operación `admin.romero`, `transporte.ba` o `transporte.cba`, para resultados `bio.paredes` y para Dirección `direccion.vidal`. El catálogo clínico de demo es ficticio y sirve para ensayar el flujo.
- Tener precargados un Presupuesto de cobertura parcial, un Estudio habilitado para reservar, una llegada que completa un lote de nueve, un Estudio con datos recibidos y un Informe descargable. Son ejemplos de etapas sucesivas y pueden corresponder a distintos Pacientes de demo.
- Ensayar primero la recogida del día y el aviso del Centro que genera la siguiente Muestra lista. Armar después la Orden del próximo día hábil. Si se va a mostrar el registro de inasistencias, cargar antes los avisos de los Turnos que sí se atendieron.
- Verificar los adaptadores configurados para la demo. Los correos ficticios requieren Avisos en `stub` y 2FA desactivado. Las Solicitudes de obra social precargadas funcionan con el `stub`. Para mostrar una llamada real de Cupones u Obras sociales, usar una operación nueva preparada para ese entorno. Ante una falla externa, retomar con el registro ficticio ya preparado y explicar qué llamada falló.
- Tener en cuenta la consulta automática de FedEx. Con `DEBUG`, el planificador arranca la primera vez que se consulta su estado (al abrir Tareas del sistema) y revisa los retiros cada 5 minutos. Un lote con retiro programado puede pasar solo a En viaje durante el ensayo.
- Si la base de demo se cargó antes del 12/12, aplicar la migración `almacen/0002` y correr `actualizar_almacen`: la migración vacía el almacén y lo recrea con las jerarquías nuevas.

Fuentes para preparar el entorno. [Guía de la demo](demo/GUIA_DEMO.md) y [puesta en marcha local](SETUP_LOCAL.md).

### Qué tenemos que poder responder los cuatro

- **¿Quién cambia el estado?** El servicio de la operación valida rol, pertenencia y estado previo. Por ejemplo, la llegada del Transportista dispara el armado de lotes y el Bioinformático autorizado pasa su Estudio a Informado al emitir el PDF.
- **¿Dónde se decide qué devolver?** El controlador declara `response` de Ninja. El esquema fija la forma pública y el servicio decide el resultado de negocio. Los binarios salen con `HttpResponse` y el tipo de contenido apropiado.
- **¿Qué pasa si falla un tercero?** Depende de cuándo ocurre. Una consulta clínica necesaria puede impedir el alta: el CDSS en Alta Paciente y Apigen en la precarga y el Alta de Estudio. Un aviso posterior al commit puede fallar y dejar el alta o el Informe guardados. Una respuesta incierta de FedEx requiere conciliación antes de repetir el retiro.
- **¿Cómo llega la operación al tablero?** El ETL extrae hechos de la base operativa, calcula agregados y publica una carga. El tablero lee esa carga y muestra su fecha. Actualizar vuelve a ejecutar el ETL.

## 2. Arquitectura y contrato común

React, TypeScript y Vite sirven las pantallas. React Router organiza las entradas por rol y shadcn/ui con Tailwind compone los formularios. `frontend/src/routes/guards.tsx` decide qué puede abrirse en la interfaz. Las páginas llaman a `frontend/src/services/` y `api.ts` usa `fetch`, cookies de sesión y `X-CSRFToken`. `types/index.ts` describe los datos esperados por el cliente.

| Archivo o capa | Rol y comunicación |
|---|---|
| `app/config/urls.py` y `api.py` | Django monta `/api/`; `NinjaAPI.add_router()` monta un prefijo por módulo. La documentación OpenAPI permite ver rutas y validar los cuerpos del apéndice. |
| `controller.py` | Expone HTTP mediante `@router.get/post/put/patch/delete`. Toma `request.auth` o `request.user`, parámetros `Query` y un cuerpo tipado. Delega al servicio y declara el esquema de salida. |
| `schemas.py` | `Schema`, `Field`, tipos de Python y validadores de Pydantic comprueban forma, rangos y valores admitidos. Las interfaces TypeScript se escriben para el mismo contrato. |
| `services.py` y módulos de servicio específicos | Aplican reglas y permisos con `requiere_rol()`, consultan pertenencia y coordinan escrituras, archivos e integraciones. `@transaction.atomic`, `select_for_update()` y restricciones de base se combinan donde hay cambios que deben quedar consistentes. `transaction.on_commit()` difiere efectos como avisos hasta confirmar la operación. |
| `queries.py`, `models.py` y migraciones | Las consultas encapsulan lecturas y relaciones. Los modelos del ORM definen entidades, claves y restricciones en PostgreSQL. Las migraciones versionan la estructura. Los cambios de estados registran historia cuando intervienen los servicios de transición. |
| `app/integraciones/` | `obtener_cliente()` elige adaptador según configuración. `protocolo.py` fija la interfaz, `cliente_http.py` usa el contrato del proveedor y `stub.py` da una respuesta de prueba. `base.py` usa `httpx` para el transporte HTTP común. |

El flujo habitual es pantalla → servicio TypeScript → ruta Ninja → esquema de entrada → servicio Python → consultas, ORM o adaptador → esquema de salida → pantalla. `@paginate(PageNumberPagination)` envuelve listas cuando se aplica y varios listados tienen un esquema propio con `items` y `count`. Los importes `Decimal` viajan como texto en los contratos que los tipan así. Para descargar se usa la sesión y el navegador recibe el archivo como bytes, por ejemplo PDF, CSV, SVG o ACTG de demostración.

**Estados del Estudio.** El recorrido base avanza de Creado a Turno sacado y Listo para retirar. Sigue con En viaje a la Facility de secuenciación, Siendo procesado en la Facility de secuenciación, Datos crudos recibidos desde la Facility de secuenciación, En análisis de un bioinformático e Informado. Por pagar y Pendiente de autorización intervienen en vías y excepciones económicas. Un pago o una cobertura total habilita la reserva y el cambio a Turno sacado ocurre al reservar. Muestra, Sample set y Solicitud tienen sus propios estados o marcas de avance.

**Errores comunes.** `401` por sesión ausente o vencida en rutas autenticadas. `403` por rol, permiso o CSRF. Algunas lecturas de recursos ajenos responden `404`, igual que cuando el objeto no existe. `400` expresa una regla de negocio, `409` un conflicto o una transición inválida y `422` un dato inválido. `502` y `503` distinguen rechazo del proveedor e indisponibilidad en los adaptadores que aplican las excepciones comunes. `config/errores.py` y los handlers de `config/api.py` producen `detail`. Ninja también puede devolver una lista de errores de validación. `api.ts` la convierte en un mensaje con los campos afectados. Cuando el servicio levanta `DatosInvalidos` con `campos`, el `422` suma `errores`, un mapa de campo del payload a mensaje, además del `detail` en texto. Hoy lo usa Alta Paciente para mostrar cada error junto a su input. Algunos contratos tienen errores propios, como `codigo` y `segundos_restantes` en partes del flujo de 2FA.

**Ejemplo.** Un primer turno válido responde `201` con `TurnoOut`. Si otro Paciente ocupó esa misma franja, la reserva detecta el conflicto y la pantalla debe volver a consultar la disponibilidad.

[Montaje de la API](../config/api.py), [manejo de errores](../config/errores.py) y [cliente web](../../frontend/src/services/api.ts).

## 3. Identidad, acceso y perfiles

### Autoregistro, sesión y primer acceso

**Lógica.** El Médico tratante puede autorregistrarse con datos personales, matrícula y especialidades. El alta crea `Persona`, `Usuario` y relaciones de especialidad `Declara` con el ORM y abre la sesión. El login autentica con Django y carga el rol. En el primer acceso de una cuenta con contraseña inicial, el middleware limita las operaciones de API hasta que el usuario la cambie. `MiPerfil` presenta la identidad y accesos de cada rol. El Paciente puede actualizar correo y teléfono desde su perfil.

**Archivos y herramientas.** `RegistroMedico.tsx`, `Login.tsx`, `CambiarContrasena.tsx` y `paciente/Perfil.tsx` → `services/auth.ts` o `password.ts` → `usuarios/controller.py` y `schemas.py` → `usuarios/services.py`, `models.py` y `config/middleware.py`. Se usan la autenticación de Django, `set_password()`, validadores de contraseña y sesión por cookie. `GET /api/usuarios/csrf-token` prepara la cookie. `POST /api/usuarios/login`, `GET /api/usuarios/me` y `POST /api/usuarios/logout` cubren la sesión. `GET/PATCH /api/usuarios/perfil` usa el perfil de Paciente.

**Devuelve y errores.** Registro `201` con `UsuarioOut`. Login `200` con `UsuarioOut` o el desafío de 2FA. El cambio de contraseña devuelve confirmación. Un login inválido da `401`. Los datos duplicados, los campos obligatorios y la contraseña nueva inválida se informan según el contrato de la operación. Ejemplo de ensayo: ingresar con una cuenta interna recién creada y recorrer la pantalla de cambio antes de ir al inicio del rol.

### Segundo factor y dispositivos de confianza

**Lógica y archivos.** Con el segundo factor habilitado, una contraseña correcta en un dispositivo nuevo abre un desafío de correo. `usuarios/controller.py` mantiene la autenticación pendiente. `usuarios/services.py` crea y valida `Intento2FA`, registra `DispositivoConfianza` después del éxito y aplica expiración, límites de intentos y reenvíos. `notificaciones/services.py` usa el módulo de Avisos para el código. `Verificar2FA.tsx` permite validar, reenviar y mostrar el tiempo de espera. `MiPerfil` lista y permite revocar dispositivos.

**API, salida y errores.** `POST /api/usuarios/login/2fa/validar` abre sesión y devuelve `UsuarioOut` al acertar. `POST …/reenviar` informa el nuevo envío o el estado del desafío. `GET` y `DELETE …/dispositivos` leen o revocan dispositivos del propio usuario. Código inválido o vencido, bloqueo temporal, demasiados reenvíos y servicio de correo indisponible tienen respuestas explícitas. Ejemplo: iniciar desde un perfil nuevo del navegador y verificar que el segundo ingreso desde el mismo dispositivo pueda reconocerlo mientras siga vigente.

### Alta interna por el Administrativo

**Lógica y flujo.** `pages/admin/AltaUsuario.tsx` llama al router de `usuarios` y este delega en `registrar_usuario_interno()`. El Administrativo puede crear Gerente médico, Bioinformático, Director/a y Transportista (D-47). Para el Transportista valida una Provincia disponible y única. Se guarda el hash de la contraseña inicial, se fuerza su cambio y la entrega inicial se hace fuera del correo del sistema. Se crean Administrativos por superusuario o comando. El Tutor carece de cuenta propia en el criterio vigente.

**API, salida y errores.** `POST /api/usuarios/registro/usuario` devuelve `201` y `UsuarioOut`. `GET …/provincias/disponibles` alimenta el selector y la ruta específica `…/registro/transportista` sigue disponible. Rol fuera del conjunto permitido, colisión de identificación o Provincia ocupada impiden el alta. Ejemplo: crear un Director/a, ingresar con esa cuenta y llegar a `/director/tablero` tras el cambio de contraseña. Edición, baja y restablecimiento administrativo de cuentas siguen abiertos (P-69).

[Controlador de usuarios](../usuarios/controller.py), [servicios](../usuarios/services.py) y [decisiones D-33 y D-47](../../DECISIONES.md).

## 4. Alta de Paciente, catálogo clínico y Familiograma

### Síntomas, Patologías compatibles y Genes

**Lógica.** El Médico registra Síntomas normalizados. El backend evalúa V01 por Patología en el catálogo local, con un cardinal o dos secundarios distintos, cruza ese conjunto con las sugerencias del CDSS y conserva las coincidencias de D-01: Fabry, Pompe, Mucopolisacaridosis I, Gaucher y ASMD. Se autoincluyen todas las coincidencias. Con un selector, el Médico puede sumar a mano otras Patologías de D-01. El selector no repite las ya incluidas y el servidor une las sugeridas con las manuales sin duplicarlas. Desde la corrección del profesor del 12/12 (D-30), Alta Paciente no consulta Apigen: los Genes se obtienen recién en Alta Estudio. Lo guardado es una sospecha presuntiva vinculada al Paciente. El caso familiar asintomático tiene un camino explícito provisorio con historia familiar y sin Síntomas propios (P-01). El Gerente médico puede configurar el catálogo cardinal/secundario por Patología.

**Flujo y herramientas.** `pages/medico/AltaPaciente.tsx` y el buscador de Síntomas → `services/pacientes.ts` y `estudios.ts` → `estudios/controller.py` para el proxy SNOMED y `pacientes/controller.py` para vista previa y alta. `pacientes/services.py` combina `_patologias_que_cumplen_v01()` con CDSS y `_patologias_elegidas()` suma las manuales. `altaPacienteUtils.ts` filtra el selector y conserva las manuales cuando cambian los Síntomas. `SeCaracteriza` representa el catálogo local. `Presentar` y `DiagnosticoPresuntivo` guardan Síntomas y Patologías. `DiagnosticoPresuntivoGen` queda como dato histórico, sin escrituras nuevas. `pages/gerente/Catalogo.tsx` consume la lectura y escritura de `…/patologias/{id}/sintomas` y reutiliza SNOMED.

**API, salida y errores.** `GET /api/sintomas/?q=…` devuelve candidatos con `sctid` textual y metadatos. `POST /api/pacientes/patologias-sugeridas/` devuelve `estado`, `puede_continuar`, `patologias` (solo identificador y nombre, sin Genes), mensaje y marca de simulación. `GET /api/estudios/patologias/` alimenta el selector manual. Al guardar, `POST /api/pacientes/` recalcula la compatibilidad, suma las manuales y crea `Persona`, `Usuario` y `Paciente` en una transacción. Devuelve `201` con identificación básica. Un DNI que ya corresponde a un Paciente devuelve `200` con `existente`, sin sobrescribir datos. Un conflicto de identidad diferente devuelve `409`, con un mensaje único por privacidad. Los datos inválidos dan `422` con todos los errores juntos: `detail` los enumera y `errores` los asocia a `dni`, `email`, `fecha_nacimiento`, `sintomas`, `correo_tutor`, `familiares` u otro campo. La pantalla muestra cada mensaje junto a su input. El DNI admite de 6 a 8 dígitos en la pantalla. El backend exige solo dígitos y un máximo de 20 caracteres, porque el formato no está documentado. Una incompatibilidad clínica o una Patología manual fuera de D-01 dan `400` al guardar. Un módulo indisponible puede dar `503`. El tratamiento definitivo de cero coincidencias sigue en P-19.

**Ejemplo.** En el catálogo ficticio de la demo, buscar «dolor neuropático». Si V01, CDSS y el catálogo de alcance coinciden en Fabry, la vista previa muestra Fabry, todavía sin Genes. Sumar Pompe desde el selector y comprobar que Fabry ya no se ofrece. Si falta coincidencia, observar `puede_continuar` y leer el mensaje antes de intentar guardar. Para mostrar los errores por campo, guardar con el email vacío y un DNI con puntos.

### Credenciales, Tutor e información familiar

**Lógica.** Se envían por correo credenciales iniciales del Paciente después de guardar el alta. En el criterio P-29 se pide correo de Tutor si el Paciente es menor de 18 años y se usa para la copia. Si el correo inicial falló, el Médico que creó al Paciente puede regenerar y reenviar las credenciales antes de que el Paciente cambie la contraseña. La información familiar tiene datos propios y el Familiograma es su representación. Cambiar los familiares desactualiza el gráfico y la implementación intenta regenerarlo al guardar. Si el proveedor falla, se conserva la información familiar y se puede reintentar.

**Archivos y API.** `pages/medico/InformacionFamiliar.tsx` y `services/pacientes.ts` → `pacientes/controller.py` → `familia.py`, `credenciales.py` y `services.py` → `Familiar`, `Familiograma`, `Paciente` y el módulo de Avisos. `GET /api/pacientes/parentescos` consulta el catálogo del módulo Familiograma. `GET/PUT …/{id}/informacion-familiar` devuelven familiares y estado de generación. `POST …/{id}/familiograma` regenera. `GET …/{id}/familiograma` sirve un SVG con `X-Familiograma-Actual`, que la SPA muestra como imagen. `POST …/{id}/credenciales` devuelve `enviado` y `mensaje`, sin contraseña en la respuesta.

**Ejemplo y errores.** Editar un parentesco en la ficha de Valentina Ríos y volver a consultar el gráfico. Si la generación falla, se explica en su estado y se puede volver a pedir con los datos vigentes. Una ficha ajena o un SVG que todavía no existe puede dar `404`. Si el Paciente ya cambió la contraseña, el reenvío devuelve `409`. Si el proveedor no acepta un reenvío, puede devolver `enviado=false` y la contraseña nueva ya queda vigente.

### Dictado para el resumen de historia clínica

**Flujo y salida.** `frontend/src/hooks/useDictado.ts` usa la Web Speech API (`SpeechRecognition` o `webkitSpeechRecognition`) del navegador. `AltaPaciente.tsx` agrega lo transcripto al campo editable, que viaja como dato del alta por el mismo esquema. No hay una ruta de audio en el core. Ejemplo: dictar una frase, corregirla y recién entonces guardar. Si el navegador no admite el reconocimiento o deniega el micrófono, el texto se puede completar a mano.

[Alta y preconfiguración de Pacientes](../pacientes/services.py), [Familiograma](../pacientes/familia.py), [contrato SNOMED](integraciones/snomed/CONTRATO_API.md) y [catálogo de demostración](guias/catalogo_clinico.md).

## 5. Alta de Estudio y estudios del Médico

**Lógica.** Solo el Médico tratante da de alta el Estudio. Las búsquedas de Pacientes por nombre, apellido o nombre completo y por DNI son independientes. Editar una limpia la otra y elegir un Paciente completa ambas. Se muestran Pacientes dados de alta por ese Médico o con Estudios propios. La selección trae todas las Patologías del Alta Paciente y el sistema obtiene con Apigen sus Genes obligatorios (corrección D-30 del 12/12), sin repetir el CDSS. El Médico puede sumar otras Patologías de D-01, que también se consultan en Apigen; el selector no ofrece las ya incluidas. También puede agregar Genes adicionales y la solicitud global de Hallazgos secundarios. Los Genes requeridos se conservan mientras alguna Patología incluida los requiera. La consulta de Hallazgos secundarios aporta todos los Genes de su conjunto y retirar la solicitud solo retira los exclusivos de ella.

**Flujo y herramientas.** `pages/medico/AltaEstudio.tsx` → `services/pacientes.ts` y `estudios.ts` → `pacientes/controller.py` para precarga y `estudios/controller.py` para guardado → `estudios/services.py`. `preconfiguracion_estudio()` consulta Apigen con las Patologías del Paciente. `dar_alta_estudio()` comprueba la pertenencia y vuelve a consultar Apigen antes de abrir la transacción. La consulta cubre los Genes obligatorios de las Patologías presuntivas y nuevas, y también los adicionales y los Hallazgos cuando corresponde. No exige ni reutiliza la instantánea histórica. `Estudio`, `Investiga` e `Incluye` materializan el vínculo. `Gen.nombre` es único (migración `estudios/0012`). `_registrar_genes_en_catalogo()` reintenta dentro de un `atomic` anidado si dos altas crean el mismo símbolo a la vez. `CambioDeEstado` conserva la evolución. `CambioDeEstado` conserva la evolución. El listado «Estudios de mis pacientes» usa el alcance del Médico solicitante. `DetalleEstudio.tsx` muestra detalle, disponibilidad de informe y acciones admitidas.

**API y salida.** `GET /api/pacientes/?buscar=…` devuelve identificación básica. `GET /api/pacientes/{id}/preconfiguracion-estudio` devuelve las Patologías y los Genes que respondió Apigen; sin Diagnóstico presuntivo devuelve una lista vacía y no consulta Apigen. `GET /api/estudios/patologias/`, `GET …/patologias/{id}/genes` y `GET …/genes/` alimentan las opciones. `POST /api/estudios/` devuelve `201` y `EstudioOut` con estado, Patologías, cantidad de Genes y solicitud global. Las rutas de modificaciones admitidas devuelven el mismo esquema. `GET /api/estudios/` lista y `GET …/{id_estudio}` recupera el detalle.

**Ejemplo y errores.** Después del Alta Paciente, elegirlo por nombre, verificar la precarga con los Genes de Apigen, agregar un Gen mediante el buscador y activar Hallazgos secundarios. La opción guarda la solicitud de análisis y su conjunto de Genes. Una Patología fuera del catálogo, un Gen inválido o una etapa que impide editar se rechazan. Un recurso ajeno queda fuera del alcance. Un error de Apigen impide la precarga o el alta, que no queda guardada a medias. D-30 con su corrección del 12/12, D-31 clínico y D-32 clínico gobiernan el flujo vigente. P-21 y P-22 conservan decisiones abiertas de retiro y catálogo.

[Servicios de Estudios](../estudios/services.py), [esquemas](../estudios/schemas.py), [plan de precarga D-30](../plans/features/estudios/plan-patologias-genes-paciente-estudio.md) y [plan de la corrección: selector y Apigen en Estudio](../plans/features/pacientes/plan-selector-patologias-y-apigen-estudio.md).

## 6. Presupuesto, plazos y pago particular

### Emisión del Presupuesto

**Lógica y flujo.** `pages/admin/Presupuestos.tsx` usa el listado paginado `GET /api/estudios/administrativo?con_presupuesto=false` para pendientes y el mismo filtro con `true` para emitidos. `estudios/services.py` calcula `R` (Genes requeridos efectivamente incluidos), `M` (agregados por el Médico) y `H` (Hallazgos secundarios). La UI muestra R, M fuera de R y H fuera de R∪M. Sugiere `max(0, cantidad de R∪M − 5)`. El Administrativo puede revisar la cantidad antes de emitir. `gestion_economica/services.py` toma la cantidad enviada, usa `Decimal`, bloquea la fila del Estudio y guarda o actualiza `Presupuesto`. La elección global de Hallazgos queda en el Estudio.

**API, salida y errores.** `POST /api/gestion-economica/presupuestos/emitir` recibe `id_estudio` y `cantidad_genes_adicionales`, devuelve `PresupuestoOut` y usa USD 500 base más USD 30 por cada adicional tarifado. `GET …/presupuestos/{id_estudio}` muestra monto, cobertura, saldo, vencimiento y estado de renovación. Estudio inexistente o presupuesto aún no emitido da `404`. Un estado que no admite emisión da `400`. La tarifa es criterio de la implementación, con P-04 abierto.

**Ejemplo.** Siete Genes distintos en R∪M sugieren dos adicionales. Al aceptar el precálculo, el total es USD 560. Con 70 % de cobertura se muestra un saldo de USD 168 antes del Cupón. Los Genes exclusivos de H se ven por separado.

### Plazo vencido y desistimiento del Estudio

**Lógica.** D-40 establece dos días calendario desde la emisión de referencia del Presupuesto. Una Solicitud en trámite detiene la posibilidad de pagar y al cerrarse se calcula desde la decisión correspondiente. D-43 habilita una renovación de dos días por única vez después del vencimiento, o desistir del Estudio. El desistimiento se registra en la gestión económica sin un nuevo estado del Estudio. El primer acceso al Presupuesto vencido o `avisar_plazos_vencidos` puede disparar el aviso. En el retorno a pago por inasistencias puede regir el presupuesto anterior y quedar vencido (P-65).

**Archivos, API y errores.** `pages/paciente/Presupuesto.tsx` → `services/gestionEconomica.ts` → `gestion_economica/controller.py` → `calcular_plazo_pago()`, `renovar_plazo_pago()` y `desistir_estudio()` en `services.py`. `POST …/presupuestos/{id_estudio}/plazo/renovacion` y `POST …/desistimiento` devuelven el `PresupuestoOut` actualizado. Ejemplo: abrir el caso vencido de Julieta, pedir el plazo nuevo y verificar la fecha. Un segundo pedido, un intento previo al vencimiento o el pago después de desistir devuelve `409` según el caso. Desistir del Estudio y desistir de una Solicitud de obra social son operaciones distintas.

### Pago simulado, Mercado Pago y comprobante

**Lógica.** La modalidad particular de la especificación es simulada. El formulario de tarjeta valida datos en la UI. Sus campos declaran `autocomplete` (`cc-number`, `cc-name`, `cc-exp`, `cc-csc`), así que el navegador puede completar una tarjeta de prueba guardada. El formulario envía Estudio, origen, cuotas simuladas y Cupón si corresponde. `registrar_pago_particular()` comprueba pertenencia, Presupuesto, plazo, estado, solicitud y duplicados. Calcula el neto sobre el saldo de la cobertura, si existe. Guarda `Pago` y `RegistroFinanciero`, realiza el canje cuando corresponde y habilita la reserva al completarse la obligación económica. Las cuotas son una representación del pago registrado en una operación.

**Extensiones configurables y archivos.** `services_mercadopago.py` crea `MPPreference`, entrega el enlace del checkout y en la confirmación o el webhook verifica el cobro consultando Mercado Pago. Verifica referencia, importe y estado antes de registrar el Pago. Repetir un aviso de una operación ya procesada conserva la unicidad. `services_facturacion.py` usa un proveedor simulado o ARCA según configuración y registra `ComprobanteARCA`; un fallo fiscal posterior deja el pago registrado y admite reintento. Facturación y pago pueden aparecer como estados diferentes en pantalla.

**API, salida y errores.** `POST /api/gestion-economica/pagos` devuelve `PagoOut` con importe, origen, cuotas y datos del descuento cuando corresponden. `GET …/pagos/mis-pagos`, `GET …/pagos/estudio/{id}` y `GET …/registros-financieros/{id}` recuperan el historial económico permitido. El checkout usa `POST …/pagos/mercadopago/preferencia` (`MPPreferenciaOut`), retorno y webhook, más `POST …/confirmar-retorno`. `GET …/pagos/{id}/comprobante-arca` recupera el comprobante. Un Presupuesto faltante da `404`, una Solicitud activa o un plazo vencido bloquean el pago y un Cupón inválido se informa antes de completarlo. En Mercado Pago, un canje que falla después del cobro se registra para gestión sin revertir el Pago.

**Ejemplo.** Con saldo de USD 168 y un Cupón válido de 10 %, el particular simulado registra USD 151,20 netos. Al completar el pago, abrir Turno de extracción. Para explicar la extensión, mostrar la salida del checkout y la confirmación de un caso configurado para demo.

[Servicios económicos](../gestion_economica/services.py), [contrato económico](../gestion_economica/schemas.py), [Mercado Pago](../gestion_economica/services_mercadopago.py) y [configuración de MP y ARCA](CONFIGURACION_MP_ARCA.md).

## 7. Obras sociales y Cupones

### Solicitud de cobertura, resolución y reclamo

**Lógica.** El Paciente consulta el catálogo paginado de obras sociales y abre una Solicitud para un Estudio propio con Presupuesto. El core guarda la relación con la Solicitud del proveedor y su estado. El Administrativo registra autorización o rechazo. Con cobertura del 100 % queda habilitado el Turno. Con una cobertura menor se paga el saldo (D-38). El rechazo registra motivo y permite pagar como particular o cargar un reclamo. Al cargar el PDF se bloquea el pago particular y la Solicitud pasa a En reclamo. El Administrativo presenta el reclamo al módulo y después registra la nueva decisión mediante las acciones de autorización o rechazo del proveedor. El Paciente puede desistir de una Solicitud pendiente o en reclamo. El registro de decisiones documenta esta implementación y su divergencia con la formulación de reclamo directo de PO-20261021 §11.

**Flujo y herramientas.** `pages/paciente/SolicitudObraSocial.tsx`, `ReclamoObraSocial.tsx` y `pages/admin/Presupuestos.tsx` → `services/gestionEconomica.ts` → `controller.py` y `services.py` → `ObraSocial`, `Solicitud` y `Autorizacion`. `integraciones/obras_sociales` lista el catálogo, crea la Solicitud y ejecuta operaciones del proveedor según el contrato de demo. La carga usa `FormData` y `UploadedFile`; el core guarda el PDF y controla su descarga. La decisión favorable usa el catálogo de notificaciones y se avisa tras el commit.

**API, salida y errores.** `GET /api/gestion-economica/obras-sociales` devuelve la página de coberturas. `POST …/solicitudes`, `GET …/solicitudes/estudio/{id}` y las acciones `autorizar`, `rechazar`, `desistir`, `reclamo` y `reclamo/presentar` devuelven la Solicitud según el rol. `GET …/reclamo/archivo` devuelve PDF. Una Solicitud duplicada en curso, un reclamo fuera de estado o una decisión repetida provocan conflicto. Un archivo distinto de PDF o mayor de 5 MB se rechaza. Un fallo del proveedor se informa sin presentar una resolución inexistente.

**Ejemplo.** En la demo, usar el caso con cobertura del 70 % para mostrar saldo. Para el reclamo, crear una Solicitud conocida por el proveedor, registrar el rechazo, subir un PDF de prueba y abrir el trámite en la bandeja administrativa. D-20 y P-60/P-61 anotan la procedencia y el alcance de los cambios del flujo.

### Generación, distribución, validación y canje de Cupones

**Lógica y flujo.** `pages/gerente/Cupones.tsx` genera un lote con cantidad y porcentaje y distribuye unidades a Médicos registrados. `pages/medico/Cupones.tsx` asigna una unidad al Paciente. `gestion_economica/services.py` verifica tenencia y disponibilidad y usa `integraciones/vouchers`. El proveedor mantiene el estado de los Cupones y `Cupon` refleja los datos relevantes en la base del core. Validar consulta si la unidad puede aplicarse. Canjear consume la unidad al confirmar el pago. Se mantiene el vínculo Gerente → Médico → Paciente para cada unidad. Para listar, el core trae del módulo todas las páginas (100 por pedido, hasta 20 pedidos) y sincroniza `Cupon`. Después ordena los más nuevos primero y pagina localmente. Las pantallas de Gerente y Médico filtran por estado (Disponible, Asignado a médico, Asignado a paciente, Usado), muestran la columna «Creado» y marcan con «Nuevo» los Cupones del lote recién generado.

**API, salida y errores.** `POST …/cupones/gerencia` devuelve `CuponLoteOut`. Asignación a Médico o Paciente, validación y canje operan sobre `…/cupones/{codigo}/…` y devuelven `CuponValidarOut`. Los listados para Gerente y Médico son paginados y aceptan `?estado=disponible|medico|paciente|usado`; otro valor da `400`. El del Paciente devuelve el Cupón aplicable o `null`. Un lote admite de 1 a 100 Cupones con un porcentaje de 1 a 100; fuera de esos rangos el esquema responde `422`, y la pantalla también impide repartir más de lo creado. Vencimiento, falta de stock, titularidad y Cupón ya usado tienen respuestas de dominio. Un rechazo del módulo que no es de negocio (por ejemplo HTTP 405, 413 o 415) se traduce en `502` con el código HTTP en el mensaje. `P-70` documenta que el proveedor admite un Gerente por grupo aunque el core permita altas de varios. Ejemplo: generar cinco Cupones de 10 %, asignar dos al Médico y uno al Paciente, revisar el stock y mostrar el consumo en el pago.

[API económica](../gestion_economica/controller.py), [adaptador de obras sociales](../integraciones/obras_sociales/protocolo.py), [adaptador de cupones](../integraciones/vouchers/protocolo.py) y [decisiones y reclamaciones](../../DECISIONES.md).

## 8. Turnos, Centros de extracción y Muestras

### Reserva, documentos e inasistencia

**Lógica.** El Paciente puede reservar después de cumplir la habilitación económica o al quedar autorizado un remuestreo. Se ofrecen Centros activos y franjas de 15 minutos de lunes a viernes de 9 a 18, excluyendo los feriados nacionales que bloquean (D-42). `calendario.py` consulta la publicación oficial y conserva copia local. Una cancelación libera la franja. El comando de inasistencias marca Turnos vencidos sin Muestra según el criterio vigente. En la sexta inasistencia el Estudio vuelve a Por pagar, conservando las operaciones anteriores (D-16). El consentimiento se descarga y se firma en papel.

**Flujo y herramientas.** `pages/paciente/Turno.tsx` → `services/extracciones.ts` → `extracciones/controller.py`, `schemas.py` y `services.py` → `Turno`, `CentroDeExtraccion`, `CalendarioFeriados` y reglas de `gestion_economica`. Leaflet muestra Centros con coordenadas. El servicio usa transacción y control de concurrencia para la misma franja. `GET /api/extracciones/mis-estudios`, `…/centros`, `…/feriados` y `…/centros/{id}/disponibilidad` alimentan la reserva. `POST …/estudios/{id}/turnos` devuelve `201` con `TurnoOut`. Cancelar devuelve el Turno actualizado. `orden.pdf` y `consentimiento.pdf` salen en `application/pdf`.

**Ejemplo y errores.** Reservar un día hábil a las 9:15 con la cobertura completa y descargar los documentos. Franja ocupada y Turno ya activo generan conflicto. Un feriado, Centro inactivo o fecha inválida impiden reservar. El comando `registrar_inasistencias` y el botón de demo cambian estados, por eso en el ensayo se prueban con casos preparados.

### Gestión de Centros y aviso de Muestra

**Lógica.** El Administrativo da de alta y edita Centros con Provincia, nombre, dirección y coordenadas obligatorias (D-45; obligatorias desde D-51): se marcan en el mapa o se escriben, sin geocodificar. D-48 permite desactivar o reactivar. Un Centro inactivo deja de ofrecerse para Turnos nuevos y conserva Turnos ya reservados e historial. La pantalla muestra si la Provincia tiene Transportista. El aviso de extracción crea una `Muestra` ligada al Turno y la deja lista para retirar. El Aviso del Centro se simula en esta versión. Si el aviso informa menos de 2 ml, el servicio habilita remuestreo sin nuevo pago y programa el aviso al Paciente y al Médico. Cuando la Muestra llega al laboratorio queda fuera del lote.

**API, salida y errores.** `pages/admin/Centros.tsx` y `Muestras.tsx` → `services/extracciones.ts` → `extracciones/services.py` y `queries.py` → `CentroDeExtraccion`, `Provincia`, `Muestra`, `CambioEstadoMuestra`. `GET /api/extracciones/admin/centros` lista y `POST`, `PUT` y las acciones `desactivar` o `reactivar` devuelven `CentroAdminOut`. Las coordenadas fuera de rango, el nombre duplicado en su alcance o la Provincia inexistente se informan según validación. `POST …/simulacion/turnos/{id}/aviso-centro` devuelve `201` con `AvisoMuestraOut`; la ruta está acotada al Administrativo y a la demo. Un Turno ya avisado o en un estado incompatible provoca conflicto.

**Ejemplo.** En la pantalla de Centros, desactivar uno con un Turno futuro y revisar que la reserva previa se conserva. Para remuestreo, mostrar el caso de una Muestra de 1,40 ml después de la llegada. La política de coordinación de Turnos existentes en Centros desactivados sigue abierta (P-72).

[Controlador de extracción](../extracciones/controller.py), [calendario](../extracciones/calendario.py), [servicios](../extracciones/services.py) y [decisiones D-42, D-45 y D-48](../../DECISIONES.md).

## 9. Órdenes del día, recogida y lotes

### Armado y revisión de la Orden del día

**Lógica.** El sistema arma una Orden por Provincia con Transportista, para el próximo día hábil, a partir de Centros con Muestras listas. Desde D-51 el orden lo calcula la API de Recorridos (módulo 9), con el laboratorio central como origen y destino. Si la API no responde, esa Provincia queda sin Orden y el Administrativo reintenta: no hay orden de respaldo. Un Centro sin coordenadas no entra, se informa al Administrativo y el Transportista no lo ve. La Orden ya creada no se pisa. Hasta el día anterior, el Administrativo puede agregar, quitar o reordenar paradas con motivo registrado; debe quedar al menos una. La Orden queda fija a las 00:00 de su día y se muestra entonces al Transportista. El mapa ubica el laboratorio como origen y destino. El comando `armar_ordenes_del_dia` y el botón «Armar órdenes» llaman al mismo servicio.

**Flujo, API y salida.** `pages/admin/OrdenesDelDia.tsx` y `pages/transportista/Recorrido.tsx` → `services/logistica.ts` → `logistica/controller.py` y `services.py` → `OrdenDelDia`, `Recorre`, `CambioOrdenDelDia` y consultas de Centros con Muestras. `GET /api/logistica/admin/ordenes-del-dia` devuelve revisión por Provincia y auditoría. `POST …/armar` devuelve fecha y resultado por Provincia. `PUT …/{id_orden}` devuelve la vista actualizada y persiste usuario, fecha, motivo y paradas anteriores y posteriores. `GET …/orden-del-dia` devuelve el recorrido del Transportista y `GET …/historial` sus recorridos previos. Leaflet dibuja las paradas persistidas.

**Ejemplo y errores.** Armar la Orden siguiente, agregar un Centro elegible y registrar por qué. Verificar «Cambios registrados». Una Orden fija devuelve `409` al intentar editarla. Motivo menor de diez caracteres, paradas repetidas o ningún cambio dan `422`. Un Centro fuera de la Provincia o desactivado sin Muestras pendientes da `400`. Una Provincia sin Muestras se informa como resultado de armado. P-26 y P-73 documentan el criterio provisorio y casos de Órdenes que cambian o quedan con paradas sin Muestras.

### Recogida, llegada y armado automático

**Lógica.** El Transportista registra la recogida en una parada propia y el traslado de cada Muestra al laboratorio. La llegada mueve sus Muestras que estaban en transporte y activa el armado de Sample sets. Se completan lotes abiertos con Muestras de distintos Transportistas, preservando el origen, con una capacidad normal de diez. La implementación usa primero el lote abierto más antiguo. Excluye del lote a Muestras de menos de 2 ml y trata como aptas las que carecen de volumen cargado en el criterio técnico vigente. En Pompe urgente (Paciente menor de cuatro meses) el lote se habilita incompleto cuando contiene la Muestra urgente, con el circuito normal de cobro y retiro.

**Flujo, API y salida.** `pages/transportista/Parada.tsx` y `Recorrido.tsx` → `services/logistica.ts` → `registrar_recogida()`, `registrar_llegada()` y `_armar_sample_sets()` → `Muestra`, `SampleSet` y sus historiales. `POST /api/logistica/recogidas` devuelve `201` con las Muestras trasladadas y `POST …/llegadas` devuelve `201` con `LlegadaOut`. El Administrativo consulta `…/muestras-recibidas`, `…/sample-sets` y su resumen. El armado utiliza transacciones y controles para que una Muestra no se asigne dos veces al lote.

**Ejemplo y errores.** Una llegada con dos Muestras aptas completa un lote de nueve y abre otro con la restante. Un registro de recogida fuera de la parada, sin permiso o con una Muestra que ya cambió de estado se rechaza. El caso de pérdida de Muestra durante el transporte está fuera de alcance (D-18). `P-02` conserva la definición del dato de volumen y `P-24` la política de lotes abiertos.

[Controlador de logística](../logistica/controller.py), [servicios de logística](../logistica/services.py) y [revisión de Órdenes D-49](../plans/features/logistica/plan-revision-ordenes-del-dia.md).

## 10. Ministerio, FedEx, Facility y remuestreo

### Autorización, sellado y retiro

**Lógica y flujo.** Cuando el lote queda listo el sistema solicita la autorización del Ministerio con un CSV y guarda el PDF que devuelve el simulador del Ministerio. El Administrativo consulta los archivos, sella el lote autorizado y programa el retiro con FedEx. `logistica/services.py` valida lote, franja y lugar y usa `integraciones/fedex` para registrar la solicitud y conservar la URL de estado. La consulta de ese estado puede mover el lote a En viaje. Esa consulta corre por comando, por el botón de demo o en forma automática: `logistica/scheduler/scheduler.py` usa un `BackgroundScheduler` de APScheduler dentro del proceso de Django y ejecuta cada 5 minutos la misma `actualizar_retiro_fedex()` para cada lote pendiente. El job usa `max_instances=1` y `coalesce`. Un lote con error se registra en el log y no corta a los demás. El planificador arranca solo con `DEBUG` y fuera de los tests, al importarse el módulo; hoy eso ocurre en la primera consulta de su estado. El sellado cierra el conjunto de Muestras. El core conserva marcas de solicitudes y conciliación ante respuestas externas inciertas para evitar duplicados.

**API, salida y errores.** `pages/admin/Envios.tsx` → `services/logistica.ts` → `GET /api/logistica/sample-sets/{id}/csv`, `GET …/autorizacion.pdf`, `POST …/sellado` y `POST …/retiro`. Los dos primeros devuelven archivos, sellar devuelve `SampleSetOut` y programar un retiro devuelve `201` con el lote actualizado. Sin autorización o con una transición fuera de estado se rechaza. Un error confirmado del proveedor puede requerir reintento, mientras que una respuesta incierta requiere conciliación. Ejemplo: consultar el CSV de un lote preparado, descargar el PDF y sellar antes de elegir fecha y hora de retiro.

### Etapas de la Facility y Muestra inutilizable

**Lógica.** D-44 habilita registro administrativo de En viaje y Siendo procesado en la Facility de secuenciación por lote. Datos crudos recibidos desde la Facility de secuenciación se registra por Estudio. `registrar_datos_recibidos()` delega en `resultados/services.py`; en esta versión el origen es el simulador, que guarda datos crudos de demostración por Estudio. El siguiente estado es En análisis de un bioinformático. Si la Facility informa una Muestra inutilizable durante el procesamiento, D-46 registra esa excepción por Estudio, habilita remuestreo sin cargo y dispara avisos a Paciente y Médico. El nuevo Turno permite retomar el circuito.

**API, salida y errores.** `POST /api/logistica/sample-sets/{id}/en-viaje` y `…/en-secuenciacion` devuelven `SampleSetOut`. `GET …/{id}/estudios` devuelve los Estudios del lote. `POST /api/logistica/estudios/{id}/datos-recibidos` y `…/muestra-inutilizable` devuelven `EstudioDeLoteOut`. La etapa equivocada, la falta de Muestra elegible o repetir una transición impiden el cambio. Ejemplo: abrir un lote en secuenciación y mostrar dos Estudios, uno disponible para recibir los datos y otro de demo para registrar inutilización. P-03 y P-17 siguen abiertos ante el PO.

[Logística y Facility](../logistica/services.py), [recepción de resultados](../resultados/services.py) y [simuladores](../integraciones/simuladores.py).

## 11. Bioinformática, Informe e historial

### Bandeja, toma del Estudio y Variantes

**Lógica.** El Bioinformático ve Estudios disponibles con Datos crudos recibidos. Pompe urgente se prioriza. Al tomar un Estudio, el servicio verifica el estado bajo bloqueo y lo asigna a ese Bioinformático. El análisis se realiza fuera del core. Dentro del sistema se consultan los Genes incluidos, se descarga el archivo ACTG de demo y se registran Variantes elegidas. Apigen devuelve candidatas por Gen. Al registrar, el servicio vuelve a consultar el identificador y su clasificación y guarda `Variante` y la relación `SeRegistran` con el Estudio.

**Flujo, API y salida.** `pages/bioinformatico/Bandeja.tsx` y `Variantes.tsx` → `services/resultados.ts` → `resultados/controller.py`, `services.py` y `queries.py` → `Estudio`, `Incluye`, `Variante`, `SeRegistran` y `integraciones/apigen`. `GET /api/resultados/bandeja` es paginado y `GET …/en-analisis` lista los Estudios asignados. `POST …/estudios/{id}/tomar` devuelve `EstudioBandejaOut`. `GET …/{id}` devuelve `DetalleEstudioOut`, `GET …/datos-crudos` descarga texto ACTG y `GET …/genes/{gen}/variantes` devuelve `VariantesDisponiblesOut`. `POST …/variantes` guarda la selección y devuelve `201` con `VarianteRegistradaOut`.

**Ejemplo y errores.** Tomar un Estudio con datos recibidos y registrar una Variante de un Gen incluido. Si otro Bioinformático lo tomó primero se rechaza la transición. Un Gen ajeno al Estudio, una Variante que Apigen no reconoce o una clasificación ausente impiden registrar. El proyecto conserva pendientes el catálogo de clasificación y los criterios clínicos definitivos (P-08 y P-35).

### Emisión, avisos y descarga del Informe

**Lógica.** El Bioinformático asignado fija `Positivo` o `Negativo` y puede emitir con o sin Variantes registradas. `resultados/pdf.py` usa `config/pdf.py` para producir el PDF con resultado, Genes y Variantes. `emitir_informe()` guarda `Informe` y cambia el Estudio a Informado en el mismo flujo transaccional. Después del commit, emite avisos separados para Paciente y Médico. El historial del Paciente y del Médico solicitante se arma con estados y fechas. El listado de informados del Bioinformático muestra lo que él informó.

**API, salida y errores.** `POST /api/resultados/estudios/{id}/informe` devuelve `201` con `InformeOut`. `GET …/informados` y `GET …/historial` devuelven páginas y `GET …/historial/{id}` devuelve detalle. `GET …/estudios/{id}/informe.pdf` entrega PDF al Paciente titular, Médico solicitante o Bioinformático asignado. Una segunda emisión o estado incompatible da `409`. Resultado inválido da `422`. Si falta el archivo en el almacenamiento, la descarga devuelve `404` y queda un registro técnico para revisión. Ejemplo: emitir un Informe negativo de demo, entrar al historial del Paciente y abrir su PDF.

**Alcance.** El reanálisis sin una nueva extracción aparece en los requerimientos y en el modelo `Reanalisis`. Falta un flujo operativo de API y pantalla. Inicio y costo siguen pendientes.

[API de resultados](../resultados/controller.py), [lógica de emisión](../resultados/services.py) y [generador del Informe](../resultados/pdf.py).

## 12. Bandeja administrativa, avisos, Chatbot y tareas

### Bandeja administrativa

**Lógica y flujo.** `pages/admin/Bandeja.tsx` → `services/notificaciones.ts` → `notificaciones/controller.py` → `services.py` y `queries.py`. Los grupos calculan pendientes a partir de los estados y relaciones de `Estudio`, `Presupuesto`, `Autorizacion` y `SampleSet`. `Count`, `Exists` y `OuterRef` ayudan a contar y filtrar sin crear tareas separadas. Comprende emisión de Presupuesto, decisión de obra social, sellado, retiro y espera del Ministerio en solo lectura. La bandeja compartida es un criterio provisorio de P-23.

**API, salida y ejemplo.** `GET /api/notificaciones/bandeja` devuelve grupo, cantidad, tipo, ruta y condición de solo lectura. `GET …/bandeja/{grupo}` pagina sus elementos. Ejemplo: abrir «Generación de presupuesto» y completar la operación en su pantalla. Al actualizar el listado, el elemento sale del grupo. Rol incorrecto da `403` y clave desconocida del grupo da `404`.

### Avisos internos, correo y Tutor

**Lógica.** `notificaciones/catalogo.py` prepara los textos de credenciales, autorización favorable, remuestreo, plazo vencido e Informe. La operación que cambia el dominio registra el aviso después del commit cuando corresponde. `notificaciones/services.py:avisar()` comunica con `integraciones/avisos`, usa una clave de idempotencia y guarda un `Aviso` por usuario con estado e intentos. «Enviado» indica aceptación del proveedor. En «Mis avisos», los fallidos pueden verse como «Correo no enviado». Al reintentar se conserva la clave y el contenido registrado. Las credenciales se regeneran con la acción médica específica, porque el cuerpo del correo con la contraseña no queda guardado.

**Tutor y flujo.** D-50 agrega copia por correo al Tutor de un Paciente que todavía es menor, salvo el código 2FA. Los avisos al Médico se envían por separado. El Tutor no tiene bandeja propia. `copias_tutor()` verifica la edad cuando se crea el aviso. Un reintento conserva la copia original. P-74 mantiene abierto el criterio de corte de edad ante el PO.

**API, salida y ejemplo.** `pages/Avisos.tsx` consume `GET /api/notificaciones/mis-avisos`, que devuelve una página de `AvisoOut` del usuario de sesión. El comando `reintentar_avisos` y el botón de demo devuelven recuentos de envíos, fallas y casos agotados o no reintentables. El límite técnico es cinco intentos. Ejemplo: autorizar la cobertura de un Paciente de demo, abrir «Mis avisos» y explicar que un correo fallido conserva la autorización aplicada. El rechazo de la Solicitud se consulta con su motivo en el trámite.

### Chatbot de pacientes

**Flujo.** `layout/Shell.tsx` monta `ChatbotFlotante.tsx` para el Paciente. `services/notificaciones.ts` envía `mensaje` y `conversacion_id` a `POST /api/chatbot/`. El controlador y `consultar_chatbot()` validan rol y texto y llaman a `integraciones/chatbot`. `RespuestaChatbotOut` trae respuesta, identificador de conversación y marca de simulación. La ventana conserva contexto durante la navegación y el core no guarda un historial persistente. Ejemplo: preguntar cómo descargar la orden del Turno y hacer una segunda pregunta en la misma conversación. Texto vacío, exceso de solicitudes o indisponibilidad se manejan con mensaje de validación o error del proveedor.

### Tareas del sistema y herramientas de ensayo

**Flujo y retornos.** `pages/admin/TareasSistema.tsx` → `services/simulaciones.ts` → `simulaciones/controller.py`, `schemas.py` y `services.py`. Cada acción llama al mismo servicio de dominio que su comando. `GET /api/simulaciones/estado` informa disponibilidad y los `POST` de inasistencias, retiros FedEx, autorizaciones Ministerio, plazos vencidos, avisos y feriados devuelven `ResultadoOut` con un mensaje de resumen. Sin `SIMULACIONES_DEMO` o sin el rol autorizado, las acciones no quedan habilitadas. Ejemplo: «Consultar retiros de FedEx» muestra cuántos se registraron y cuántos fallaron. El armado de Órdenes pertenece a Logística y tiene pantalla propia. La misma pantalla muestra la tarjeta «Polling automático de FedEx (D-24)», con el planificador activo o inactivo, la próxima consulta y los jobs. Los datos salen de `GET /api/logistica/scheduler/estado` (`SchedulerEstadoOut`), que exige sesión pero no un rol específico. La consulta de FedEx es el único proceso con ejecución periódica. Los demás siguen por comando o botón, y P-68 conserva abierta la programación periódica como decisión del proyecto.

[Consultas de bandeja](../notificaciones/queries.py), [catálogo de avisos](../notificaciones/catalogo.py), [servicios](../notificaciones/services.py) y [tareas de demo](../simulaciones/controller.py).

## 13. Dirección y tablero de métricas

### Acceso y presentación del tablero

**Lógica.** «Directivo» se presenta en el sistema como Director/a del laboratorio. Es el rol técnico `director`, incorporado por D-41 y creado por el Administrativo según D-47. Su vista principal es `/director/tablero`. `routes.tsx` aplica `RequireAuth` y carga el tablero de forma diferida. `app/metricas/controller.py` exige sesión y `services.py` exige `DIRECTOR`. Las lecturas son agregadas. Las escrituras del módulo corresponden a configuraciones del usuario o a la recarga analítica.

**Qué se ve.** Inicio reúne métricas fijadas, tarjetas propias, un resumen textual con reglas y alertas por umbrales. Las otras pestañas consultan el mismo período con vistas distintas. Al presentar un número, indiquen primero el período y la fecha de carga, después la unidad y finalmente qué decisión permite discutir.

| Pestaña | Qué permite explicar en la defensa |
|---|---|
| Estudios | Altas e Informes, etapas, próxima acción pendiente y mediana de tiempos por tramo. El volumen del período y la foto del estado actual responden preguntas diferentes. |
| Ingresos | Recaudación en USD, serie de cobros y vía de habilitación. Relacionar el agregado con lo efectivamente cobrado y con la gestión de cobertura. |
| Clínica | Patologías presuntivas e investigadas, resultados y variantes a nivel agregado, con supresión de conteos pequeños. |
| Extracciones | Turnos, ausentismo, centros y remuestreos. Vincular el dato con la operación diaria. |
| Logística | Órdenes, situación de Muestras y lotes, demoras y despachos. Señalar qué representa una foto de la última carga. |
| Bioinformática | Cola, tiempos de procesamiento e Informes. Vincular la cola con la toma del Estudio por un Bioinformático. |
| Médicos | Actividad de alta y distribución por Médico o especialidad según los gráficos que ofrece la pestaña, con protección de grupos pequeños. |
| Sistema | Actividad interna e integraciones observadas mediante los datos disponibles, por ejemplo avisos y su estado. |
| Proyecciones | Tendencias de demanda, ingresos y carga a partir de series históricas. Explicar el horizonte y la banda de variación. |

### De la operación al almacén de datos

**Datos y archivos.** `almacen/etl.py` lee los modelos operativos y escribe el esquema estrella de `almacen/models.py`. `extraccion.py` aporta cálculos de historial y duraciones. Las dimensiones dan contexto (fecha, Patología, Centro, personal y estado). Los hechos expresan eventos o situaciones (Estudio, tramo, Pago, Turno, Muestra, lote, Aviso). Los puentes permiten relaciones de varios a varios, como Estudio–Patología. También se escriben agregados diarios. Desde la migración `almacen/0002_jerarquias_rollup`, cada dimensión lleva su jerarquía desnormalizada: fecha hasta semestre y año, con claves de mes, trimestre y semestre que no mezclan años; Centro → Provincia → región INDEC; Patología → grupo → familia; estado → etapa → fase. Se agregan dos tablas nuevas, `DimEdad` (rango → grupo) y `DimRol` (rol → tipo). Un atributo que usa un solo hecho queda como columna degenerada con sus niveles, por ejemplo `medio` → `via` del Pago. Las clasificaciones de referencia (INDEC, grupos bioquímicos, fases, rangos etarios, ACMG) están en `almacen/jerarquias.py` y son criterio técnico, no del PO. La edad se guarda como rango y nunca la fecha de nacimiento. La «provincia del Paciente» es la del Centro de su primer Turno no cancelado, porque el core no guarda domicilio. La migración vacía el almacén: después hay que correr `actualizar_almacen`. `proxima_accion.py` deriva qué actividad espera cada Estudio a partir de acciones y marcas vigentes. `RouterAlmacen` admite una base aparte mediante `ALMACEN_DATABASE_URL`; sin ella las tablas `dw_*` viven en la base por defecto.

**Herramientas y consistencia.** `etl.cargar()` reconstruye el contenido en una transacción con cargas serializadas. Usa bloqueo de transacción en PostgreSQL y conserva la última carga exitosa si una reconstrucción falla. `almacen/consultas.py` organiza ventanas y niveles de tiempo y agrega medidas con el ORM. Las lecturas pueden iniciar una primera carga cuando el almacén está vacío. `Carga` registra el resultado y la fecha de refresco. El indicador de desactualización usa `ALMACEN_VIGENCIA_MINUTOS`, con 60 minutos por defecto.

**API y retorno.** `POST /api/metricas/almacen/actualizar` o el comando `actualizar_almacen` ejecutan el ETL. La API devuelve `CargaOut` con fecha y marca de desactualización. El botón invalida la caché de pantalla para recalcular con la nueva carga. Si falla el primer armado y no hay carga previa disponible, devuelve `503`. Si existe una carga previa, sigue disponible tras el fallo de la recarga. Ejemplo: mostrar la fecha de carga de la demo, actualizar y comprobar que la pantalla toma la nueva referencia.

### Períodos, gráficos y preferencias

**Flujo y API.** `frontend/src/pages/director/Tablero.tsx`, `services/metricas.ts` y los componentes de gráficos con shadcn/ui y Recharts → `metricas/controller.py` y `schemas.py` → `metricas/services.py`, `catalogo.py`, `pestanas.py` y `armado.py` → consultas del almacén. `GET /api/metricas/resumen` devuelve frases y alertas. `GET …/pestanas/{pestana}` devuelve rango, nivel, indicadores, gráficos y fecha de carga. Compara períodos anterior y actual cuando el indicador lo admite. Inicio usa 90 días por defecto y admite hasta 730 días de consulta. Se puede agregar por día, semana, mes, trimestre o año según la vista y el rango. La forma del gráfico depende de los datos y, para ciertas distribuciones, de una preferencia del usuario.

**Preferencias y retornos.** `GET/PUT …/inicio` lee o guarda hasta 16 métricas fijadas y los umbrales personales. `PreferenciaTablero` conserva también qué métricas se ocultan en cada pestaña y el nivel elegido. `PUT …/preferencias/visibilidad` y `…/nivel-pestana` devuelven esas preferencias. `PUT …/graficos/{clave}/nivel` recalcula un solo gráfico y guarda `jerarquia` y `nivel_cat`, que reemplazan al antiguo `dimension`. Una métrica fijada puede seguir en Inicio aunque esté oculta en su pestaña. Los umbrales iniciales son 15 días de estancamiento, 14 días de lote incompleto y 20 % de inasistencia. Cambiarlos altera las alertas del tablero.

**Jerarquías, roll-up y drill-down.** Esta mejora responde a las observaciones del profesor. Cada gráfico, indicador y tarjeta propia se puede subir o bajar de nivel. `ControlJerarquia.tsx` muestra una miga de pan con los botones ▲/▼ y el menú «Ver por». Un clic en una categoría, una serie o un período baja dentro de ese miembro, y «Ver el detalle» abre el desglose de una tarjeta. `metricas/jerarquias.py` define niveles y selección; `DefGrafico.ejes` en `pestanas.py` fija qué jerarquías admite cada gráfico y `desglose.py` reparte un indicador. `GET /api/metricas/graficos/{clave}` y `GET …/indicadores/{clave}/desglose` navegan sin guardar, con `jerarquia`, `nivel_cat`, `tiempo` y `filtro`. Para las tarjetas propias, `GET …/tarjetas/{id}` cambia el nivel de tiempo y `GET …/tarjetas/{id}/desglose` reparte su valor. Solo se guarda la elección de nivel sin un miembro elegido ni un período acotado. Un nivel superior se recalcula desde el hecho: medianas y porcentajes no se promedian. La supresión de menos de 5 casos se aplica después de agregar y sobre la jerarquía completa y sus períodos (`privacidad.proteger_jerarquia`, `pestanas.mascara`), no vista por vista. Así no se puede deducir una celda chica comparando dos niveles del mismo período. Una tarjeta filtrada por Patología no se desglosa, y una filtrada por Centro o Provincia no se abre por Patología. La comparación entre rangos de fechas o niveles de tiempo distintos sigue como límite conocido.

**Ejemplo y errores.** Cambiar Estudios a agregación mensual, fijar el gráfico en Inicio y ocultarlo de su pestaña. Recargar para mostrar la persistencia. Después, en «Muestras tomadas por centro» de Extracciones, subir a Provincia y a región con ▲ y hacer clic en una Provincia para volver a bajar dentro de ella. Rango invertido, período excesivo, nivel o jerarquía incompatibles y filtros inválidos dan `422`. Clave inexistente da `404`. Un rol distinto de Dirección recibe `403` en el servicio.

### Tarjetas propias, privacidad y proyecciones

**Tarjetas.** `metricas/tarjetas.py` mantiene un catálogo de medidas habilitadas. Permite un filtro compatible, período del tablero o fijo y visual de número o línea. Para un filtro por Patología, aplica la supresión vigente y usa el período del tablero. Las series con ese filtro admiten nivel mensual, trimestral o anual. `TarjetaPersonalizada` guarda hasta ocho por Director/a. `GET …/tarjetas/opciones` ofrece medidas, filtros y períodos. `GET/POST …/tarjetas` lista o crea (la creación devuelve `201`), `PUT …/{id}` edita, `PUT …/orden` reordena y `DELETE …/{id}` elimina. Ordenar o eliminar devuelve `204`. Ejemplo: crear «Turnos en mi provincia» eligiendo una Provincia del desplegable. El backend rechaza un filtro incompatible (`422`), un orden incompleto o una tarjeta ajena (`404` para una tarjeta individual fuera del alcance).

**Privacidad.** `metricas/privacidad.py` suprime del lado servidor conteos sensibles de 1 a 4 y aplica supresión complementaria en desgloses para dificultar reconstruir una celda por diferencia. Limita también ciertos porcentajes con bases pequeñas. El cliente recibe `null` en valores protegidos. Ejemplo: ante un desglose clínico con una categoría de tres casos, la interfaz muestra supresión y el servidor puede ocultar otra categoría para proteger la primera. Retención y uso secundario de datos siguen como pendientes de dominio.

**Proyección.** `metricas/proyecciones.py` ajusta una tendencia lineal por mínimos cuadrados y calcula una banda de un desvío de los residuos. La vista usa un horizonte de tres meses o cuatro semanas según el nivel. Requiere al menos cuatro períodos con valores distintos de cero. Si falta historia, muestra datos insuficientes. Ejemplo: abrir Proyecciones sobre la historia de demo, distinguir puntos observados y estimados y leer la banda antes de hablar de capacidad.

**Alcance de la versión.** Los filtros globales por Provincia, Patología y modalidad y la exportación CSV/PDF del tablero figuran como propuestas. En la interfaz revisada están disponibles el filtro temporal, los niveles de agregación con roll-up y drill-down y los filtros de tarjetas propias. D-41 mantiene abierto P-15. El guion de Dirección toma como fuentes la propuesta, la guía de demo y el tablero implementado. En el repositorio revisado, el material específico del tablero está en Markdown y en la aplicación.

[Propuesta de Dirección](<tableros y visualizaciones/propuesta_tablero_direccion_v1.1.md>), [informe del tablero y el almacén](<tableros y visualizaciones/INFORME_TABLERO_ALMACEN.md>), [almacén explicado](<tableros y visualizaciones/almacen_explicado.html>), [plan de jerarquías](../plans/features/metricas/plan-jerarquias-rollup-drilldown.md), [controlador](../metricas/controller.py) y [pantalla](../../frontend/src/pages/director/Tablero.tsx).

## 14. Mapa de APIs externas y simulaciones

| Integración | Qué envía el core y qué utiliza de la respuesta |
|---|---|
| SNOMED | Envía texto de búsqueda o verifica conceptos. Recibe términos, SCTID y metadatos. Lo usa el Médico y el catálogo del Gerente. El equipo desarrolla este servicio separado (D-09). |
| CDSS | Recibe SCTID de Síntomas y devuelve Patologías sugeridas o incompatibilidad. `pacientes/services.py` cruza con V01 local y D-01. |
| Apigen | Recibe Patologías o consultas de Genes. Devuelve Genes requeridos, coincidencias de búsqueda, conjunto de Hallazgos secundarios y Variantes candidatas por Gen. Se consulta en la precarga y el Alta de Estudio, ya no en Alta Paciente (D-30, corrección del 12/12). El Bioinformático consigna el resultado final. |
| Familiograma | Recibe la lista de familiares y parentescos y devuelve el gráfico (SVG en el adaptador vigente). El core conserva origen, representación y actualidad. |
| Cupones | Recibe operaciones de lote, asignación, validación y canje, y listados filtrables por estado. Devuelve el estado y datos que se reflejan en `Cupon`. |
| Obras sociales | Entrega catálogo y coberturas, registra Solicitudes y admite operaciones de resolución y reclamo según la integración vigente. El core sincroniza estado local, saldo y avisos. |
| Avisos | Recibe asunto, mensaje, destinatarios y clave de idempotencia. Su aceptación se guarda; el fallo deja un registro para seguimiento según el tipo de aviso. |
| Chatbot | Recibe mensaje e identificador de conversación. Devuelve texto de respuesta y referencia para continuar. |
| Optimización de recorridos | El armado de Órdenes (D-49) usa la API real desde D-51, con el laboratorio como origen y destino y sin respaldo local. La edición del Administrativo no la vuelve a consultar. |
| FedEx | Recibe programación de retiro. Devuelve una URL que el core vuelve a consultar para verificar el estado del retiro, por comando, botón o el planificador automático cada 5 minutos. |
| Feriados nacionales | Lee el calendario oficial y actualiza una copia local. Turnos, Órdenes y el almacén usan ese calendario para sus cálculos. |
| Bot, Ministerio y Facility | Simuladores de aviso de Muestra, autorización en PDF desde CSV y entrega de datos crudos por Estudio. Las operaciones internas de los actores externos quedan fuera del core. |
| Mercado Pago y ARCA | Extensiones configurables para checkout/confirmación y comprobante fiscal. Los servicios tienen modos apropiados para desarrollo y demo. |

La elección `stub`/`http` depende del entorno y servicio. El cliente web se comunica con el core. El backend administra credenciales, transforma el payload y traduce los errores del proveedor. La guía de integraciones reúne contratos e historial. Para estudiar el flujo más reciente, cotejar sus secciones históricas con el código de los adaptadores y las decisiones posteriores.

[Guía de integraciones](guias/integraciones.md) y [capa de adaptadores](../integraciones/).

## 15. Ejemplos de peticiones para el ensayo

Los IDs ilustran el formato. Para probarlos en Swagger, reemplazarlos con registros de la base de demo, iniciar sesión con el rol indicado y mantener la cookie y el CSRF correspondientes.

**Alta de Estudio, como Médico.** Después de consultar la precarga, enviar los IDs de Paciente y Patologías y los símbolos opcionales seleccionados. La respuesta esperada es `201` con `EstudioOut`.

```http
POST /api/estudios/
{"id_paciente":17,"patologias":[1],"genes_adicionales":[],"solicita_hallazgos_secundarios":true}
```

**Presupuesto, como Administrativo.** Con dos adicionales tarifados se espera `200` y `total_usd` por USD 560. La lectura posterior como Paciente incorpora saldo y vigencia.

```http
POST /api/gestion-economica/presupuestos/emitir
{"id_estudio":42,"cantidad_genes_adicionales":2}
```

**Reserva, como Paciente.** Reemplazar la fecha del ejemplo con una franja futura ofrecida por la disponibilidad del Centro. Devuelve `201` con `TurnoOut` cuando el Estudio está habilitado y el horario sigue libre.

```http
POST /api/extracciones/estudios/42/turnos
{"id_centro":3,"fecha_hora":"2026-12-10T09:15:00-03:00"}
```

**Orden editable, como Administrativo.** Enviar el orden completo de Centros y el motivo. Devuelve la revisión actualizada o `409` si la Orden ya es del día.

```http
PUT /api/logistica/admin/ordenes-del-dia/7
{"centros":[3,2],"motivo":"Incorporar el Centro que recibió una muestra después del armado"}
```

**Informe, como Bioinformático asignado.** En un Estudio tomado y en análisis, devuelve `201` con `InformeOut`. Luego está disponible el endpoint binario del PDF para usuarios habilitados.

```http
POST /api/resultados/estudios/42/informe
{"resultado":"Negativo"}
```

**Pestaña y tarjeta, como Director/a.** La primera petición devuelve `PestanaOut` con período, serie e indicadores. La segunda crea `TarjetaOut` con `201` y calcula su valor para el período aplicable.

```http
GET /api/metricas/pestanas/estudios?desde=2026-09-01&hasta=2026-11-30&nivel=mes

POST /api/metricas/tarjetas
{"titulo":"Informes de los últimos 30 días","medida":"estudios_informados","periodo_dias":30,"visual":"numero"}
```

## 16. Fuentes y criterios que conviene mencionar

- **Firme y aclaraciones del PO.** Las aclaraciones del 21/10 sostienen Genes requeridos, Hallazgos secundarios globales, estados separados de la Facility, flujo automático de lotes, sexta inasistencia y asignación digital de Cupones. El registro vigente amplía o precisa estas reglas. [Aclaraciones del PO](<../../Documentación de requerimientos/Productos de especificación de requerimientos/ACLARACIONES_PO_2026-10-21.md>) y [Decisiones](../../DECISIONES.md).
- **Aclaraciones del proyecto y criterios técnicos.** D-30/D-31/D-32 clínicos describen el alta y la precarga; la corrección del profesor del 12/12 reubica Apigen en Alta Estudio sin crear un ID nuevo (DECISIONES v1.39). D-41 agrega Dirección, con jerarquías y roll-up/drill-down como criterio técnico, D-42 feriados, D-43 vencimientos, D-44/D-46 Facility y remuestreo, D-45/D-48 Centros, D-47 altas internas, D-49 Órdenes y D-50 avisos con Tutor. El registro reutiliza los IDs D-31/D-32/D-33 en dos bloques históricos. Para citarlos, acompañar el número con el tema de la decisión. [Criterios del backend](../AGENTS.md) y [contexto de dominio](../../CONTEXTO_DOMINIO.md).
- **Pendientes y divergencias.** Las reglas provisorias de sospecha familiar, datos incompatibles, reanálisis, retención y métricas, archivo SVG del Familiograma y circuito de reclamo tienen límites documentados. La guía describe la implementación del 14/12 (`2537630`). La trazabilidad funcional se apoya en el código, el LEL vigente, los escenarios, el análisis y los planes. El índice lista seis fuentes metodológicas e históricas ausentes, incluidos el artículo de Leite, la gramática EBNF y la entrevista etiquetada. Queda fuera de esta guía la certificación metodológica de LEL y escenarios. [Índice vigente](<../../Documentación de requerimientos/Productos de especificación de requerimientos/ESPECIFICACION_VIGENTE.md>) y [planes](../plans/README.md).

## 17. Índice de rutas de la API del core

Cada ruta se lee como `/api/` + prefijo + ruta de la tabla. Las llaves identifican parámetros. La salida de éxito se toma del controlador. Los capítulos 3 a 13 explican los estados, permisos y errores de cada operación.

### Usuarios

Prefijo `/api/usuarios`. [Controlador](../usuarios/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `GET /especialidades` | `listar_especialidades` | 200, lista de EspecialidadOut |
| `GET /medicos` | `listar_medicos` | 200, lista de UsuarioOut |
| `POST /registro/medico` | `registrar_medico` | 201, UsuarioOut |
| `GET /provincias/disponibles` | `listar_provincias_disponibles` | 200, lista de ProvinciaOut |
| `POST /registro/transportista` | `registrar_transportista` | 201, UsuarioOut |
| `POST /registro/usuario` | `registrar_usuario` | 201, UsuarioOut |
| `POST /login` | `login` | 200, Union[UsuarioOut, Requiere2FAOut] |
| `POST /login/2fa/validar` | `validar_codigo_2fa` | 200, UsuarioOut |
| `POST /login/2fa/reenviar` | `reenviar_codigo_2fa` | 200, Codigo2FAOut |
| `POST /logout` | `logout` | 200, dict |
| `GET /me` | `me` | 200, UsuarioOut |
| `POST /cambiar-contrasena` | `cambiar_contrasena` | 200, dict |
| `GET /csrf-token` | `csrf_token` | 200, cookie CSRF |
| `GET /perfil` | `obtener_perfil` | 200, PerfilPacienteOut |
| `PATCH /perfil` | `actualizar_perfil` | 200, PerfilPacienteOut |
| `GET /login/2fa/dispositivos` | `listar_dispositivos_confianza` | 200, list[DispositivoConfianzaOut] |
| `DELETE /login/2fa/dispositivos/{id_dispositivo}` | `revocar_dispositivo_confianza` | 200, dict |

### Pacientes

Prefijo `/api/pacientes`. [Controlador](../pacientes/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `POST /` | `dar_alta_paciente` | 200, AltaPacienteOut / 201, AltaPacienteOut |
| `POST /patologias-sugeridas/` | `sugerir_patologias` | 200, PatologiasSugeridasOut |
| `GET /parentescos` | `listar_parentescos` | 200, ParentescosOut |
| `GET /` | `listar_pacientes` | 200, lista de PacienteListOut |
| `GET /{paciente_id}` | `obtener_paciente_detalle` | 200, PacienteOut |
| `GET /{paciente_id}/preconfiguracion-estudio` | `preconfiguracion_estudio` | 200, PreconfiguracionEstudioOut |
| `GET /{paciente_id}/informacion-familiar` | `obtener_informacion_familiar` | 200, InformacionFamiliarOut |
| `PUT /{paciente_id}/informacion-familiar` | `guardar_informacion_familiar` | 200, InformacionFamiliarOut |
| `POST /{paciente_id}/familiograma` | `regenerar_familiograma` | 200, InformacionFamiliarOut |
| `GET /{paciente_id}/familiograma` | `descargar_familiograma` | 200, SVG |
| `POST /{paciente_id}/credenciales` | `reenviar_credenciales` | 200, ReenvioCredencialesOut |

### Estudios

Prefijo `/api/estudios`. [Controlador](../estudios/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `GET /administrativo` | `listar_estudios_administrativo` | 200, EstudioPageOut |
| `POST /` | `dar_alta_estudio` | 201, EstudioOut |
| `GET /` | `listar_estudios` | 200, página de EstudioListOut |
| `GET /genes/` | `buscar_genes` | 200, BusquedaGenesOut |
| `GET /patologias/{id_patologia}/genes` | `genes_de_patologia` | 200, GenesPatologiaOut |
| `GET /{id_estudio}` | `detalle_estudio` | 200, EstudioOut |
| `POST /{id_estudio}/patologias` | `asociar_patologias` | 200, EstudioOut |
| `POST /{id_estudio}/genes-adicionales` | `agregar_genes_adicionales` | 200, EstudioOut |
| `PATCH /{id_estudio}/hallazgos-secundarios` | `set_hallazgos_secundarios` | 200, EstudioOut |
| `GET /patologias/{id_patologia}/sintomas` | `listar_sintomas_patologia` | 200, lista de SintomaPatologiaOut |
| `POST /patologias/{id_patologia}/sintomas` | `configurar_sintomas_patologia_endpoint` | 200, lista de SintomaPatologiaOut |
| `POST /cdss/sintomas` | `consultar_cdss` | 200, CDSSConsultaOut |
| `GET /patologias/` | `listar_patologias` | 200, lista de PatologiaOut |

### Gestión económica

Prefijo `/api/gestion-economica`. [Controlador](../gestion_economica/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `POST /cupones/gerencia` | `crear_cupones_gerencia` | 200, CuponLoteOut |
| `POST /cupones/{codigo}/asignar-medico` | `asignar_cupon_a_medico` | 200, CuponValidarOut |
| `POST /cupones/{codigo}/asignar-paciente` | `asignar_cupon_a_paciente` | 200, CuponValidarOut |
| `POST /cupones/{codigo}/validar` | `validar_cupon` | 200, CuponValidarOut |
| `POST /cupones/{codigo}/canjear` | `canjear_cupon` | 200, CuponValidarOut |
| `GET /cupones/medico?estado=` | `listar_cupones_medico` | 200, CuponPageOut |
| `GET /cupones/gerente?estado=` | `listar_cupones_gerente` | 200, CuponPageOut |
| `GET /cupones/paciente` | `obtener_cupon_paciente` | 200, CuponAsignadoOut o null |
| `POST /presupuestos/emitir` | `emitir_presupuesto` | 200, PresupuestoOut |
| `GET /presupuestos/{id_estudio}` | `obtener_presupuesto` | 200, PresupuestoOut |
| `POST /presupuestos/{id_estudio}/plazo/renovacion` | `renovar_plazo_pago` | 200, PresupuestoOut |
| `POST /presupuestos/{id_estudio}/desistimiento` | `desistir_estudio` | 200, PresupuestoOut |
| `GET /obras-sociales` | `listar_obras_sociales` | 200, ObraSocialPageOut |
| `POST /solicitudes` | `crear_solicitud_endpoint` | 200, SolicitudOutPaciente |
| `POST /solicitudes/{id_solicitud}/desistir` | `desistir_solicitud_endpoint` | 200, SolicitudOutPaciente |
| `POST /solicitudes/{id_solicitud}/autorizar` | `autorizar_solicitud_endpoint` | 200, SolicitudOut |
| `POST /solicitudes/{id_solicitud}/rechazar` | `rechazar_solicitud_endpoint` | 200, SolicitudOut |
| `POST /solicitudes/{id_solicitud}/reclamo` | `cargar_reclamo_endpoint` | 200, SolicitudOutPaciente |
| `GET /solicitudes/{id_solicitud}/reclamo/archivo` | `descargar_reclamo_endpoint` | 200, PDF |
| `POST /solicitudes/{id_solicitud}/reclamo/presentar` | `presentar_reclamo_endpoint` | 200, SolicitudOut |
| `GET /solicitudes` | `listar_solicitudes_endpoint` | 200, lista de SolicitudOut |
| `GET /solicitudes/estudio/{id_estudio}` | `obtener_solicitud_estudio_endpoint` | 200, SolicitudOutPaciente o SolicitudOut |
| `POST /autorizaciones` | `registrar_decision_autorizacion` | 200, AutorizacionOut |
| `GET /autorizaciones` | `listar_autorizaciones` | 200, lista de AutorizacionOut |
| `GET /autorizaciones/estudios` | `listar_estudios_con_decisiones_endpoint` | 200, página de EstudioConDecisionesOut |
| `POST /pagos` | `registrar_pago_particular` | 200, PagoOut |
| `POST /pagos/{pago_id}/aplicar-cupon` | `aplicar_cupon_a_pago` | 200, PagoOut |
| `GET /pagos/estudio/{estudio_id}` | `obtener_pagos_estudio` | 200, lista de PagoOut |
| `GET /pagos/mis-pagos` | `obtener_pagos_paciente` | 200, lista de PagoOut |
| `GET /pagos/{id_pago}/comprobante-arca` | `obtener_comprobante_arca` | 200, ComprobanteARCAOut |
| `POST /pagos/{id_pago}/comprobante-arca/reintentar` | `reintentar_comprobante_arca` | 200, dict |
| `GET /registros-financieros/{estudio_id}` | `obtener_registro_financiero` | 200, RegistroFinancieroOut |
| `POST /pagos/mercadopago/preferencia` | `crear_preferencia_mp` | 200, MPPreferenciaOut |
| `POST /pagos/mercadopago/confirmar-retorno` | `confirmar_retorno_mp` | 200, dict |
| `POST /pagos/mercadopago/webhook` | `webhook_mp` | 200, acuse JSON |
| `GET /pagos/mercadopago/retorno` | `retorno_mp` | 302, redirección |

### Extracciones

Prefijo `/api/extracciones`. [Controlador](../extracciones/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `GET /mis-estudios` | `mis_estudios` | 200, lista de EstudioTurnoOut |
| `GET /centros` | `centros` | 200, lista de CentroOut |
| `GET /feriados` | `feriados` | 200, lista de FeriadoOut |
| `GET /centros/{id_centro}/disponibilidad` | `disponibilidad` | 200, lista de str |
| `POST /estudios/{id_estudio}/turnos` | `reservar_turno` | 201, TurnoOut |
| `POST /turnos/{id_turno}/cancelacion` | `cancelar_turno` | 200, TurnoOut |
| `GET /turnos/{id_turno}/orden.pdf` | `orden_extraccion` | 200, PDF |
| `GET /turnos/{id_turno}/consentimiento.pdf` | `consentimiento` | 200, PDF |
| `GET /avisos` | `avisos` | 200, página de AvisoMuestraOut |
| `GET /simulacion/turnos-sin-aviso` | `turnos_sin_aviso` | 200, página de TurnoSinAvisoOut |
| `POST /simulacion/turnos/{id_turno}/aviso-centro` | `simular_aviso_centro` | 201, AvisoMuestraOut |
| `GET /admin/provincias` | `provincias` | 200, lista de ProvinciaOut |
| `GET /admin/centros` | `centros_admin` | 200, página de CentroAdminOut |
| `POST /admin/centros` | `crear_centro` | 201, CentroAdminOut |
| `PUT /admin/centros/{id_centro}` | `editar_centro` | 200, CentroAdminOut |
| `POST /admin/centros/{id_centro}/desactivar` | `desactivar_centro` | 200, CentroAdminOut |
| `POST /admin/centros/{id_centro}/reactivar` | `reactivar_centro` | 200, CentroAdminOut |

### Logística

Prefijo `/api/logistica`. [Controlador](../logistica/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `GET /orden-del-dia` | `orden_del_dia` | 200, OrdenDelDiaOut |
| `GET /admin/ordenes-del-dia` | `ordenes_para_revisar` | 200, OrdenesRevisionOut |
| `POST /admin/ordenes-del-dia/armar` | `armar_ordenes_del_dia` | 200, ArmadoOrdenesOut |
| `PUT /admin/ordenes-del-dia/{id_orden}` | `editar_orden_del_dia` | 200, OrdenesRevisionOut |
| `GET /historial` | `historial_recorridos` | 200, página de RecorridoHistorialOut |
| `POST /recogidas` | `registrar_recogida` | 201, list[MuestraTransporteOut] |
| `POST /llegadas` | `registrar_llegada` | 201, LlegadaOut |
| `GET /muestras-recibidas` | `muestras_recibidas` | 200, página de MuestraRecibidaOut |
| `GET /sample-sets` | `sample_sets` | 200, página de SampleSetOut |
| `GET /sample-sets/resumen` | `resumen_sample_sets` | 200, ResumenSampleSetsOut |
| `GET /sample-sets/{id_lote}/csv` | `descargar_csv` | 200, CSV |
| `GET /sample-sets/{id_lote}/autorizacion.pdf` | `descargar_autorizacion` | 200, PDF |
| `POST /sample-sets/{id_lote}/sellado` | `registrar_sellado` | 200, SampleSetOut |
| `POST /sample-sets/{id_lote}/retiro` | `programar_retiro` | 201, SampleSetOut |
| `POST /sample-sets/{id_lote}/en-viaje` | `marcar_en_viaje` | 200, SampleSetOut |
| `POST /sample-sets/{id_lote}/en-secuenciacion` | `marcar_en_secuenciacion` | 200, SampleSetOut |
| `GET /sample-sets/{id_lote}/estudios` | `estudios_de_lote` | 200, lista de EstudioDeLoteOut |
| `POST /estudios/{id_estudio}/datos-recibidos` | `registrar_datos_recibidos` | 200, EstudioDeLoteOut |
| `POST /estudios/{id_estudio}/muestra-inutilizable` | `registrar_muestra_inutilizable` | 200, EstudioDeLoteOut |
| `GET /scheduler/estado` | `estado_scheduler` | 200, SchedulerEstadoOut |

### Resultados

Prefijo `/api/resultados`. [Controlador](../resultados/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `GET /bandeja` | `bandeja` | 200, página de EstudioBandejaOut |
| `GET /en-analisis` | `estudios_en_analisis` | 200, lista de EstudioBandejaOut |
| `POST /estudios/{id_estudio}/tomar` | `tomar_estudio` | 200, EstudioBandejaOut |
| `GET /estudios/{id_estudio}` | `detalle_estudio` | 200, DetalleEstudioOut |
| `GET /estudios/{id_estudio}/datos-crudos` | `descargar_datos_crudos` | 200, ACTG |
| `GET /estudios/{id_estudio}/genes/{gen}/variantes` | `variantes_disponibles` | 200, VariantesDisponiblesOut |
| `POST /estudios/{id_estudio}/variantes` | `registrar_variante` | 201, VarianteRegistradaOut |
| `POST /estudios/{id_estudio}/informe` | `emitir_informe` | 201, InformeOut |
| `GET /informados` | `informados` | 200, página de InformadoOut |
| `GET /historial` | `historial` | 200, página de HistorialOut |
| `GET /historial/{id_estudio}` | `historial_detalle` | 200, HistorialOut |
| `GET /estudios/{id_estudio}/informe.pdf` | `descargar_informe` | 200, PDF |

### Notificaciones

Prefijo `/api/notificaciones`. [Controlador](../notificaciones/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `GET /bandeja` | `bandeja` | 200, lista de GrupoBandejaOut |
| `GET /bandeja/{grupo}` | `bandeja_grupo` | 200, página de ElementoBandejaOut |
| `GET /mis-avisos` | `mis_avisos` | 200, página de AvisoOut |

### Síntomas (controlador de Estudios)

Prefijo `/api/sintomas`. [Controlador](../estudios/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `GET /` | `buscar_sintomas` | 200, BusquedaSintomasOut |

### Chatbot (controlador de Notificaciones)

Prefijo `/api/chatbot`. [Controlador](../notificaciones/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `POST /` | `consultar_chatbot` | 200, RespuestaChatbotOut |

### Métricas de Dirección

Prefijo `/api/metricas`. [Controlador](../metricas/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `GET /resumen` | `resumen` | 200, ResumenOut |
| `GET /inicio` | `inicio` | 200, InicioOut |
| `PUT /inicio` | `guardar_inicio` | 200, InicioOut |
| `GET /pestanas/{pestana}` | `pestana` | 200, PestanaOut |
| `GET /graficos/{clave}` | `grafico` | 200, GraficoOut |
| `GET /indicadores/{clave}/desglose` | `desglose` | 200, DesgloseOut |
| `PUT /graficos/{clave}/nivel` | `nivel_grafico` | 200, GraficoOut |
| `PUT /preferencias/visibilidad` | `visibilidad` | 200, PreferenciasVistaOut |
| `PUT /preferencias/nivel-pestana` | `nivel_pestana` | 200, PreferenciasVistaOut |
| `GET /tarjetas/opciones` | `opciones_tarjetas` | 200, OpcionesTarjetaOut |
| `GET /tarjetas` | `listar_tarjetas` | 200, lista de TarjetaOut |
| `POST /tarjetas` | `crear_tarjeta` | 201, TarjetaOut |
| `PUT /tarjetas/orden` | `ordenar_tarjetas` | 204, sin cuerpo |
| `PUT /tarjetas/{id_tarjeta}` | `editar_tarjeta` | 200, TarjetaOut |
| `GET /tarjetas/{id_tarjeta}` | `tarjeta` | 200, TarjetaOut |
| `GET /tarjetas/{id_tarjeta}/desglose` | `desglose_tarjeta` | 200, DesgloseOut |
| `DELETE /tarjetas/{id_tarjeta}` | `eliminar_tarjeta` | 204, sin cuerpo |
| `POST /almacen/actualizar` | `actualizar_almacen` | 200, CargaOut |

### Tareas del sistema

Prefijo `/api/simulaciones`. [Controlador](../simulaciones/controller.py).

| Método y ruta | Función del controlador | Respuesta de éxito |
|---|---|---|
| `GET /estado` | `estado` | 200, EstadoSimulacionesOut |
| `POST /inasistencias` | `inasistencias` | 200, ResultadoOut |
| `POST /retiros-fedex` | `retiros_fedex` | 200, ResultadoOut |
| `POST /autorizaciones-ministerio` | `autorizaciones_ministerio` | 200, ResultadoOut |
| `POST /plazos-vencidos` | `plazos_vencidos` | 200, ResultadoOut |
| `POST /avisos` | `avisos` | 200, ResultadoOut |
| `POST /feriados` | `feriados` | 200, ResultadoOut |
