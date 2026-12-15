# Guía de la demo

Esta guía explica cómo armar la base de la demostración y qué mostrar con cada rol. Las personas son **ficticias**: nombres inventados, DNIs del rango 9902xxxx/9903xxxx y Centros con nombres genéricos. Los correos del personal, de los Pacientes de los escenarios y de sus Tutores son alias de la casilla de prueba del grupo (`notificacionesgrupo04+<usuario>@gmail.com`): ahí llegan todos los avisos de la demo. La historia del tablero usa correos de `demo.genomit.local` (no existe). El catálogo clínico es **de demostración**: no está validado por el equipo médico (ver `docs/catalogo_clinico/catalogo_clinico.demo.json`).

## 1. Armar la base

La demo se carga sobre una base **local vacía**. El comando se niega a correr si ya hay Pacientes, contra una base que no sea local o sin `DEBUG`. Por eso hay dos opciones:

- **Una base aparte en el contenedor Docker local**, sin tocar la de trabajo (recomendado):
  ```bash
  docker exec exoma-db psql -U exoma -d postgres -c "CREATE DATABASE exoma_demo OWNER exoma;"
  # En sistema/app, con DATABASE_URL apuntando a exoma_demo:
  poetry run python manage.py migrate
  poetry run python manage.py cargar_demo --base-local
  ```
- **Recrear la base de trabajo:** borra todo lo que tenga. Hacelo solo si no la necesitás.

Conviene correrlo **el mismo día de la demo**, antes de empezar:
- Los turnos «del día» y las Órdenes del día se arman para hoy o, si hoy no es día hábil, para el próximo día hábil; el comando lo avisa.
- Los plazos de pago (2 días) se cuentan desde la carga.

Tarda unos 2 o 3 minutos.

Opciones:

| Opción | Efecto |
|---|---|
| `--sin-historia` | Carga solo los escenarios, sin los 12 meses del tablero. |
| `--estudios-historia N` | Cambia la cantidad de Estudios de la historia (por defecto 900, unos 75 por mes). |
| `--semilla N` | Cambia los nombres de relleno. |

**Integraciones:**
- **Durante la carga:** el seed **no usa stubs** (desde el 2026-12-14): usa cada integración en el modo del `.env` y necesita red. Lee de Apigen Genes, Hallazgos secundarios y variantes; confirma los Síntomas en SNOMED; toma las obras sociales del módulo real; y después de guardar crea las solicitudes de obra social con su decisión, programa en FedEx el retiro a futuro, arma la Orden del día con Recorridos, genera el Familiograma y manda los avisos de los escenarios a la casilla de prueba. Si un módulo no responde, el comando lo avisa al final: conviene recrear la base y volver a cargar. Si FedEx rechazó el retiro de forma definitiva, también se puede programar a mano desde «Ministerio, FedEx y Facility».
- **Cada carga crea datos nuevos en los módulos externos** (solicitudes, retiros y correos): no se borran al recrear la base local.
- **Sin API, simulado:** Ministerio (CSV y PDF de autorización), Facility (datos crudos) y el aviso del Centro siguen con el simulador interno. Los pagos ya hechos de los escenarios (incluidos los de Mercado Pago) y los retiros de lotes que ya salieron del laboratorio son datos locales.
- **En la demo:** se usan las integraciones que diga el `.env`. Con las APIs reales activadas, conviene hacer **en vivo**:
  - **Alta de Paciente:** con SNOMED y CDSS reales; en el Alta de Estudio, además, Apigen.
  - **Cupones:** el Gerente genera un lote, el Médico asigna uno a un Paciente y el Paciente paga con descuento. El Módulo de cupones guarda su propio estado, por eso no se precargan cupones asignados. El módulo admite un solo gerente por grupo y lo identifica por nuestro id de usuario: el seed crea a `gerente.alonso` con el id que el módulo ya tiene registrado (`GERENTE_ID_CUPONES` en `demo/datos.py`, hoy 5; se cambia con `--gerente-id-cupones`). Si aparece «El grupo ya está administrado por otro gerente», ese id no coincide.
  - **Obra social con reclamo:** el Paciente crea la Solicitud, el Administrativo la rechaza, el Paciente carga el reclamo y el Administrativo lo presenta. El módulo de obras sociales guarda su propio estado.

## 2. Cuentas

Todas las cuentas de personal y de Pacientes usan la misma contraseña de demostración, definida en `sistema/app/demo/datos.py` (`CONTRASENA_DEMO`). No se envía por correo y no pide cambiarla. Los correos de la demo llegan a la casilla de prueba del grupo, así que con el segundo factor encendido (`SEGUNDO_FACTOR_HABILITADO=True`) el código se lee ahí.

| Rol | Usuarios |
|---|---|
| Médico tratante | `dra.benitez`, `dr.quiroga`, `dra.ledesma` |
| Administrativo | `admin.romero`, `admin.paz` |
| Bioinformático | `bio.paredes`, `bio.castillo` |
| Gerente médico | `gerente.alonso` |
| Director/a del laboratorio | `direccion.vidal` |
| Transportista | `transporte.ba` (Buenos Aires), `transporte.cba` (Córdoba), `transporte.sf` (Santa Fe) |
| Paciente | `paciente1`, `paciente2`, … en el orden de carga. Al terminar, el comando imprime cada escenario con su Paciente y su usuario. |

## 3. Guion por escenario

Antes de empezar, dos aclaraciones del circuito:
- El Transportista lleva **Muestras** de los Centros de su Provincia al laboratorio. Los Sample sets se arman en el laboratorio y los lleva FedEx.
- Pompe urgente cambia el lote (sale incompleto) y la lista del Bioinformático, no la recogida.

El número de Estudio y el usuario de cada Paciente salen en el resumen que imprime `cargar_demo`.

| Escenario | Quién entra | Qué se muestra |
|---|---|---|
| Alta de Paciente en vivo | `dra.benitez` | Alta de Paciente con Fabry: Síntoma «dolor neuropático». La Patología se autocompleta. Después, el Alta de Estudio, donde aparecen sus Genes. |
| Información familiar y Familiograma | `dra.benitez` | Valentina Ríos: tres familiares cargados y el Familiograma. |
| Estudios de mis pacientes | cualquier Médico | Estudios en todas las etapas; Joaquín Silva tiene un Estudio con hallazgos secundarios. |
| Generar presupuesto | `admin.romero` | En la bandeja aparecen sin presupuesto el Estudio de Valentina Ríos y el de hallazgos secundarios de Joaquín Silva. |
| Pagar | Tomás Herrera | Presupuesto vigente: pagar con tarjeta o Mercado Pago. |
| Plazo vencido | Julieta Acosta | Pedir 2 días más o desistir. También tiene el aviso en «Mis avisos». |
| Desistido | Ramiro Gutiérrez | El Estudio desistido, con el pago bloqueado. |
| Obra social pendiente | `admin.romero` | Autorizar o rechazar la Solicitud de Micaela Torres, creada en el módulo real de Obras sociales al cargar la demo. Si se autoriza, Micaela (`paciente5`) recibe el aviso con el próximo paso en «Mis avisos»; el rechazo no se avisa. |
| Obra social rechazada | Agustín Molina | Rechazo con motivo; puede pagar como particular. El reclamo completo (cargarlo y presentarlo) se hace en vivo sobre una Solicitud nueva, porque el módulo de obras sociales tiene que conocerla. |
| Cobertura parcial | Lautaro Giménez | La obra social cubre el 70 %: pagar el saldo para habilitar el turno. |
| Reservar turno | Florencia Sosa | Pagado y sin turno: mapa de Centros, calendario sin feriados y reserva. |
| Turno futuro | Emiliano Vega | Descargar la orden y el consentimiento, o cancelar. |
| Remuestreo por menos de 2 ml | Antonella Ponce | Su Muestra (1,40 ml) llegó al laboratorio y no entró en ningún lote: turno nuevo sin pagar otra vez; aviso de remuestreo. |
| Remuestreo por muestra inutilizable | Gonzalo Aguirre | La Facility informó la muestra inutilizable: turno nuevo sin costo. |
| Aviso del Centro | `admin.romero` | En «Muestras y sample sets», pestaña «Turnos sin aviso»: registrar los avisos del día de Rocío Martínez y Facundo Romero (turnos de las 17:30). Probar con menos de 2 ml. |
| Avisos fallidos | `admin.romero` | En «Tareas del sistema (demo)», «Reintentar avisos fallidos»: reenvía los correos que no se pudieron enviar. En «Mis avisos» un aviso sin enviar aparece como «Correo no enviado»; no se reenvía solo: hace falta este botón o el comando `reintentar_avisos`. Las credenciales que fallaron las reenvía el médico desde el detalle del estudio del paciente. |
| Inasistencias | `admin.romero` | **Después del aviso del Centro.** En «Tareas del sistema (demo)», «Registrar inasistencias»: Bruno Díaz llega a la sexta inasistencia y vuelve a Por pagar, y Paula Cabrera suma su primera. El botón marca todo turno ya pasado sin aviso: si la demo sigue después de las 17:30, registrá antes los avisos del día. |
| Órdenes del día | `admin.romero` | «Órdenes del día» (después de la recogida y del aviso del Centro de Rocío Martínez, que deja una muestra lista en La Plata): «Armar órdenes» del próximo día hábil. Buenos Aires queda con La Plata Centro; agregarle otro Centro o reordenar y guardar: el diálogo pide el motivo y avisa que queda registrado. Ver «Cambios registrados». Sin ajustes, la orden queda como se armó. Si se arma antes de la recogida, entran los 3 Centros con muestras de hoy. |
| Recogida | `transporte.ba` | Orden del día con los 3 Centros de Buenos Aires que tienen muestras listas, en el orden que calcula el servicio de recorridos saliendo del laboratorio y volviendo a él (el mapa muestra el laboratorio como inicio y fin; si el servicio no respondió durante la carga, el comando lo avisa y no hay Orden): recoger las 3 Muestras. Una muestra avisada después en el día no entra en la Orden ya fija. |
| Llegada y armado del lote | `transporte.cba` | No tiene Orden del día (no hay muestras para retirar en Córdoba). Registrar la llegada de las 2 Muestras en transporte: completa el lote de 9/10 y abre otro. |
| Pompe urgente | `admin.romero` | En «Ministerio, FedEx y Facility», el lote de Isabella Correa (lactante) salió incompleto, con las Muestras que ya esperaban: sellarlo. El resumen del comando dice cuántas tiene. |
| Retiro de FedEx | `admin.romero` | Programar el retiro del lote sellado. Otro lote ya tiene el retiro programado en FedEx real: «Muestra en viaje». Los lotes que ya salieron del laboratorio conservan un retiro local simulado (FedEx no programa fechas pasadas). |
| Facility | `admin.romero` | Lote en viaje: «Secuenciación». Lote en secuenciación: «Ver estudios», «Datos recibidos» o «Muestra inutilizable». |
| Bioinformática | `bio.paredes` | Tomar un Estudio con datos recibidos. En análisis: registrar variantes y emitir el informe. |
| Informe | Joaquín Silva o Camila Fernández | Línea de tiempo completa y descarga del informe en PDF. |
| Cupones | `gerente.alonso` → `dra.benitez` → Paciente | Generar un lote, asignarlo y pagar con descuento (en vivo). |
| Centros | `admin.romero` | «Centros de extracción»: alta con el punto en el mapa. |
| Alta de usuario | `admin.romero` | Alta de un Bioinformático o un Transportista. |
| Tablero | `direccion.vidal` | 12 meses de historia en todas las pestañas: Estudios, Ingresos, Clínica, Extracciones, Logística, Bioinformática y Proyecciones. |

## 4. Volver a empezar

Borrá la base de la demo y repetí el punto 1:

```bash
docker exec exoma-db psql -U exoma -d postgres -c "DROP DATABASE exoma_demo;" -c "CREATE DATABASE exoma_demo OWNER exoma;"
```
