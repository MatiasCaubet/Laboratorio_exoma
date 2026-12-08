# Plan — Etapas de la Facility y Muestra inutilizable (D-44, D-46)

**Fases:** 10 (logística) y 11 (resultados), con impacto en 09 (remuestreo).

**Objetivo:** que el recorrido completo llegue a resultados sin editar la base. El Administrativo registra lo que informa la Facility de secuenciación, que no tiene usuarios en el core:
- por lote: «Muestra en viaje» y «Secuenciación»;
- por Estudio: «Datos recibidos» y «Muestra inutilizable».

Los nombres son los mismos que ve el Paciente en su línea de tiempo.

Lo pidió el usuario el 2026-12-08: botones para la demo «tal y como le figuran al paciente», y la muestra inutilizable informada por la Facility.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-08.
- **Estados:** los cuatro estados de la Facility siguen diferenciados (D-02, D-14, N-01). E13 y E14 son por lote; E15 es por Estudio y avisa a todos los Bioinformáticos (ESC-24 ep. 5).
- **Tensión 1:** en D-24 y E12 I1 el paso a «En viaje» lo confirma FedEx. El botón es un desvío para la demo y el comando con FedEx sigue funcionando.
- **Tensión 2:** el paso a «Siendo procesado» es una señal que no existe en las fuentes (P-03, ESC-23). Es un criterio provisorio y P-03 sigue abierto.
- **Muestra inutilizable:**
  - V19 manda avisar al Paciente y al Médico tratante y conservar la habilitación económica (ESC-50).
  - No hay un estado «inutilizable»: se registra como una marca.
  - En ESC-50 ep. 2 el Estudio pasa a Turno sacado al reservar. Ninguna fuente dice en qué estado queda antes (P-14).

**Skills aplicadas:** `.claude/skills/django-ninja-api/`, `ninja-react-contract`, `api-error-handling`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** aprobado (revisor-backend iteración 3, revisor-calidad iteración 2, 2026-12-08). WBS compartido sincronizado el 2026-12-08.

## Diseño

### Transiciones nuevas
| Dónde | Paso | Criterio |
|---|---|---|
| `estudios/services.py:_TRANSICIONES` | En viaje → Siendo procesado | D-44 |
| `estudios/services.py:_TRANSICIONES` | Siendo procesado → Turno sacado | D-46, solo al reservar el turno nuevo |
| `extracciones/integridad.py:_transicionar_muestra` | EN_VIAJE_FACILITY → PROCESANDO_FACILITY | — |

### Muestra
- `Muestra.fecha_inutilizable` (migración `extracciones/0006`). Es una marca, no un estado logístico.

### Servicios (`logistica/services.py`, todos con rol Administrativo)
- `marcar_lote_en_viaje`: exige un retiro de FedEx programado. No consulta a FedEx. Comparte `_pasar_lote_a_en_viaje` con `actualizar_retiro_fedex`.
- `marcar_lote_en_secuenciacion`: exige el lote en viaje. Mueve Muestras, Estudios y la localización del lote y registra el historial.
- `registrar_datos_recibidos`: exige que el Estudio esté en un lote en secuenciación y que su Muestra no sea inutilizable. Delega en `resultados.services.recibir_datos_crudos`, que guarda el archivo, transiciona y avisa a los Bioinformáticos.
- `registrar_muestra_inutilizable`:
  - exige el Estudio en «Siendo procesado» dentro de un lote en secuenciación;
  - marca la Muestra y avisa «Remuestreo» al Paciente y al Médico después del commit;
  - el Estudio sigue en «Siendo procesado» con el remuestreo habilitado (`remuestreo_habilitado`), como con la Muestra insuficiente;
  - al reservar, el Estudio pasa a Turno sacado;
  - el lote no se reabre;
  - `_mover_lote` no hace avanzar una Muestra marcada.

### Etapas de lote
- Se agrega `en_secuenciacion` (`FILTROS_ETAPA`, `EtapaLote` y el resumen).
- `retiro_programado` y `lotes_con_retiro_pendiente` excluyen los lotes que ya salieron del laboratorio.

### Endpoints
| Método y ruta | Respuesta | Errores |
|---|---|---|
| POST `/api/logistica/sample-sets/{id}/en-viaje` | `SampleSetOut` | 401, 403, 404, 409 |
| POST `/api/logistica/sample-sets/{id}/en-secuenciacion` | `SampleSetOut` | 401, 403, 404, 409 |
| GET `/api/logistica/sample-sets/{id}/estudios` | `EstudioDeLoteOut[]`: código, estado, Patologías y marca inutilizable, sin datos personales | — |
| POST `/api/logistica/estudios/{id}/datos-recibidos` | `EstudioDeLoteOut` | 401, 403, 404, 409 |
| POST `/api/logistica/estudios/{id}/muestra-inutilizable` | `EstudioDeLoteOut` | 401, 403, 404, 409 |

### Frontend (`pages/admin/Envios.tsx`)
- **Acciones por lote:** «Muestra en viaje» (con el retiro programado), «Secuenciación» (en viaje) y «Ver estudios» (en secuenciación). Este último abre un diálogo con «Datos recibidos» y «Muestra inutilizable» por Estudio.
- Todo se confirma con `useConfirmar`; «Muestra inutilizable» va con estilo de peligro. El resultado se avisa con un toast.
- **Contadores:** «En secuenciación en la Facility». La sección de seguimiento ya no dice «Sin actualización automática».
- `pages/admin/Muestras.tsx`: la etapa nueva en el filtro y en el resumen.

## Checklist
- [x] Consulta a `analista-requerimientos` (2026-12-08).
- [x] Transiciones, servicios, endpoints, schemas y contrato TypeScript (`ContratosNinjaTypeScriptTests` incluye `EstudioDeLoteOut`).
- [x] Checklist de endpoint para los cinco endpoints: `requiere_rol(ADMINISTRATIVO)`, 401/403/404/409 con tests, bloqueo del lote o del Estudio y efecto externo (aviso) después del commit.
- [x] Frontend, `tsc`, lint y build.
- [x] `revisor-backend` APROBADO (iteración 3; la 1 fue NO APROBADO por una carrera entre «Datos recibidos» y «Muestra inutilizable», corregida).
- [x] `revisor-calidad` APROBADO (iteración 2; la 1 pidió distinguir la causa del remuestreo para el Paciente y usar la etiqueta N-01 en Envíos).

## Cómo se verifica
`logistica/tests_facility.py` (14 tests) cubre:
- en viaje sin consultar a FedEx, con 409 sin retiro o si se repite;
- secuenciación con el historial de Muestra, Estudio y lote;
- datos recibidos con el archivo y el aviso a los Bioinformáticos;
- muestra inutilizable: aviso al Paciente y al Médico, remuestreo, reserva sin pago que pasa a Turno sacado y el resto del lote que sigue;
- los endpoints con 200, 401, 403, 404 y 409.

## Notas
- Los botones de la Facility **no** dependen del interruptor de simulaciones (`SIMULACIONES_DEMO`). Son el camino provisorio de D-44 mientras P-03 siga abierto, no una simulación.
- P-14: mientras espera el turno nuevo, el Paciente ve el Estudio en «Secuenciación», con el remuestreo habilitado en la pantalla del Turno.
- Migración `extracciones/0006` sin aplicar a la base compartida: avisar al equipo antes de correr `migrate`.
