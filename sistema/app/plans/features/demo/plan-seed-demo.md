# Plan — Seed funcional de la demo (`cargar_demo`)

**Fase:** 14 (datos de demo, WBS t-3-14-1). Transversal.

**Objetivo:** una base local que muestre el circuito completo, del alta del Paciente al informe, con nombres realistas ficticios. Incluye:
- los escenarios relevantes de cada rol, excepciones incluidas;
- 12 meses de historia para que el tablero de la Dirección tenga volumen.

Instrucción del usuario del 2026-12-08. Decisiones del usuario:
- base local limpia;
- carga híbrida: historia escrita con fechas pasadas y pasos en vivo con los botones reales;
- stubs durante la carga;
- catálogo clínico de demostración rotulado como tal;
- historia con volumen suficiente para las estadísticas.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-08. Lo que se respeta:
- **Feriados:** hoy (8/12) es feriado nacional, así que el «día de la demo» es el próximo día hábil (O30, ESC-15, ESC-19, D-42).
- **Restricciones por escenario:** D-38 (saldo con cobertura parcial), D-40/D-43 (plazo y desistimiento), D-16 (más de 5 inasistencias), E19/D-08 (Pompe menor de 4 meses), P-14 (estado durante el remuestreo) y R-04 (lotes de 10).
- **No se precargan:**
  - Cupones asignados ni reclamos para presentar, porque los módulos externos guardan su propio estado;
  - el Tutor (P-29) y el reanálisis (P-05).
- **Datos ficticios:** DNIs propios y un dominio de correo inexistente. Los Centros no llevan nombres de instituciones reales y las obras sociales salen del catálogo del módulo.
- **Cuentas (instrucción del usuario del 2026-12-08):** todas usan la contraseña de prueba `demo1234`. Los Pacientes de los escenarios entran como `paciente1`, `paciente2`, … en el orden de carga. Es solo para la demo: el alta real de Paciente sigue usando el DNI como usuario.
- **Catálogo clínico de demostración:** es una excepción explícita al criterio de la feature 4 (el repositorio no trae Síntomas reales). Se registra en DECISIONES.

**Skills aplicadas:** `django-ninja-api` (servicios reutilizados) y `exoma-ux-ui` (textos del tablero).

**Estado:** aprobado (revisor-backend iteración 2, revisor-calidad iteración 3, 2026-12-08).

## Diseño
### App `demo`, sin modelos
- **`demo/datos.py`:**
  - personal y contraseña de la demo (valor de prueba);
  - las 24 Provincias, Especialidades y 9 Centros con coordenadas;
  - Genes del stub de Apigen y variantes con su formato;
  - obras sociales del catálogo del módulo.
- **`demo/constructor.py`:** primitivas con fechas coherentes. Reutiliza lo que ya tiene el core:
  - `_registrar_pago` y `_registrar_decision_autorizacion_interno` (RegistroFinanciero);
  - `solicitar_autorizacion_ministerio` (CSV y PDF reales del simulador);
  - el simulador de la Facility (datos crudos `.actg`);
  - `pdf_del_informe`;
  - `pacientes.familia` (Información familiar y Familiograma).
- **`demo/escenarios.py`:** los escenarios con nombres propios, en estas etapas:
  - **Económica:** creado, presupuesto vigente, plazo vencido, desistido, obra social pendiente, rechazada, cobertura parcial y pagado.
  - **Turnos:** turno futuro, remuestreo por menos de 2 ml, turno vencido, 5 inasistencias y turnos del día sin aviso.
  - **Logística:**
    - Muestras listas en la Orden del día;
    - lote de 9/10 y 2 Muestras en transporte;
    - lote Pompe urgente autorizado sin sellar;
    - lote sellado, lote con retiro programado y lote en viaje.
  - **Facility y resultados:**
    - lote en secuenciación con una Muestra inutilizable (D-46);
    - lote procesado con datos recibidos, en análisis e informados (PDF);
    - Estudio con hallazgos secundarios.
  - Órdenes del día para cada Transportista.
- **Armado de lotes coherente con el core (D-18, D-08; P-24 con su criterio provisorio):**
  - la historia registra las `ventanas` de sus lotes cerrados (primera y última llegada);
  - `Escenarios.hueco(n)` ubica cada lote de 10 de los escenarios en un momento sin lotes abiertos;
  - la Muestra Pompe urgente llega después del `resto` de la historia y cierra ese lote; el lote de 9/10 se forma después;
  - `momentos_pompe` y `momento_autorizacion` (en `constructor.py`) mantienen el orden de esas llegadas y la autorización del Ministerio siempre antes de la carga, aunque el `resto` sea de hace minutos.
- **Día de la demo:** con `dia_demo`, la historia pasa al día hábil siguiente los turnos que caerían entre la carga y el fin del día de la demo, así «Turnos sin aviso» muestra solo los de los escenarios.
- **Plazos:** el Presupuesto vigente se fecha horas antes de la carga, así vale PLAZO_PAGO_DIAS días (default 15) sea el día que sea (D-40).
- **`demo/management/commands/cargar_demo.py`:**
  - **Resguardos:** DEBUG, `--base-local`, base local y base sin Pacientes.
  - **Integraciones:** fuerza stubs (SNOMED, CDSS, Apigen, Familiograma, Vouchers, Obras sociales, Avisos, Chatbot, Recorridos, FedEx). Lee el calendario oficial de feriados antes de la transacción.
  - **Orden de la carga:**
    1. catálogos, personal, historia (primero, sin dejar Muestras en camino) y escenarios, en una sola transacción;
    2. después, los PDF de la historia, el Familiograma y `actualizar_almacen`.
  - Imprime un resumen con cuentas, escenarios (Estudio, Paciente y usuario) y Estudios por estado. Nunca imprime la contraseña.
- **Guía:** `docs/demo/GUIA_DEMO.md`, con el armado, las cuentas, el guion por escenario y lo que conviene hacer en vivo con las APIs reales.

### Historia del tablero (`metricas/demo_historia.py`)
- El generador de `cargar_demo_metricas` pasa a un módulo compartido (`GeneradorHistoria`). Recibe el personal, los Centros y los Transportistas, en lugar de crear los suyos. El comando `cargar_demo_metricas` sigue funcionando igual.
- **Huecos que se completan:**
  - Incluye (Genes y hallazgos secundarios);
  - la obra social del Estudio, con el saldo pagado cuando la cobertura es parcial (D-38);
  - `CambioDeEstado` de Pendiente de autorización y de Siendo procesado;
  - lotes procesados con su localización;
  - el pago dentro del plazo de D-40.
- **Corrección:** `calendario.preparar` recibía solo los años de los extremos y salteaba el año en curso. Ahora se pasan todos los años del rango (en los dos comandos).
- Por defecto se cargan 900 Estudios (unos 75 por mes). Con 400, los cruces por Patología quedaban debajo de la supresión (menos de 5).

### Ajustes en el tablero encontrados al probar
- `almacen/etl.py`: la dimensión Centro usa el nombre del Centro (D-45) y no su dirección.
- `components/metricas/formato.ts`: en las proyecciones, un período sin estimación se lee como «sin dato» y no como «< 5 u oculto» (tabla accesible).

## Checklist
- [x] Consulta a `analista-requerimientos`.
- [x] Catálogo clínico de demostración con SCTID verificados contra la API SNOMED del equipo (búsqueda exacta).
- [x] Comando, constructor, escenarios, generador compartido y guía.
- [x] Tests `demo/tests.py`.
- [x] Suite completa, `makemigrations --check` y build.
- [x] `revisor-backend` (APROBADO en la iteración 2).
- [x] `revisor-calidad` (APROBADO en la iteración 3).

## Cómo se verifica
- **`demo/tests.py`** (sobre SQLite y sin red; cualquier llamada HTTP hace fallar el test):
  - todas las etapas del circuito están presentes;
  - existen las claves de los escenarios en el resumen;
  - la contraseña no aparece en la salida;
  - las cuentas inician sesión;
  - los catálogos, las Órdenes del día y la Muestra inutilizable están cargados;
  - existen los PDF, los CSV y los datos crudos;
  - el almacén quedó cargado;
  - los plazos de pago de los escenarios (D-40/D-43) y los Pagos dentro de las 48 h;
  - la logística en curso: un solo lote abierto con 9 y 2 Muestras en transporte de Córdoba;
  - los lotes de toda la base coinciden con una simulación del armado del core;
  - el día de la demo solo tiene turnos de los escenarios;
  - ninguna fecha que debería ser pasada (autorización, llegada, recogida, informe, aviso) supera la carga;
  - `momentos_pompe` y `momento_autorizacion` con un `resto` de llegadas recientes (sin base);
  - el comando se niega con la base cargada o sin los resguardos.
- **En PostgreSQL local**, en una base aparte `exoma_demo`:
  - 900 de historia: unos 1000 Estudios (alrededor de 620 informados) en un minuto y medio a dos minutos;
  - cada escenario se verificó con los servicios reales de cada rol: presupuesto, situación de reserva, bandeja, lotes, Orden del día, bandeja del Bioinformático, informe y tablero;
  - el tablero quedó con datos en todas las pestañas y sin valores ocultos en Clínica.
