# Plan — Botones de simulación para la demo

**Fases:** transversal (09, 10 y 08).

**Objetivo:** que las simulaciones que hoy solo corren por consola se puedan disparar con un botón durante la demo. Instrucción del usuario del 2026-12-08: «solo botones para la demo», sin programar tareas periódicas.

Es un criterio técnico y no agrega reglas de dominio.

**Análisis:** consulta a `analista-requerimientos` del 2026-12-08.
- Ningún botón arma ni completa Sample sets, así que no hay conflicto con D-18 ni con «no dispara el armado con un botón».
- **Tensiones a rotular:**
  - el aviso del Centro llega por el Bot (P-16) y el actor que carga los ml está pendiente (P-02);
  - quién arma la Orden del día está pendiente (P-26); desde el 2026-12-09 tiene el criterio provisorio de D-49;
  - inasistencias (P-10), plazos vencidos (P-68) y feriados (D-42).
- La interfaz no muestra P-xx ni D-xx.

**Skills aplicadas:** `django-ninja-api`, `ninja-react-contract`, `react-feature-ui` y `exoma-ux-ui`.

**Estado:** aprobado (revisor-backend iteración 3, revisor-calidad iteración 2, 2026-12-08). WBS compartido sincronizado el 2026-12-08.

## Diseño
### Interruptor de la demo
- `settings.SIMULACIONES_DEMO`, que sale de `DJANGO_SIMULACIONES_DEMO` y por defecto toma el valor de `DEBUG`.
- Con el interruptor apagado, los endpoints responden 404 (`config/simulaciones.requiere_simulaciones`).
- `GET /api/simulaciones/estado` le dice a la SPA si mostrar los botones.

### Módulo `simulaciones` (router, servicios y tests, sin modelos)
Endpoints `POST /api/simulaciones/...`, todos con rol Administrativo; devuelven `{mensaje}` con el mismo resumen que imprime el comando.

| Endpoint | Llama a |
|---|---|
| `inasistencias` | `extracciones.services.registrar_inasistencias` |
| `retiros-fedex` | `logistica.services.consultar_retiros_fedex` |
| `autorizaciones-ministerio` | `logistica.services.reintentar_autorizaciones_ministerio`, que también usa el comando |
| ~~`orden-del-dia` `{id_provincia, fecha}`~~ | ~~`generar_orden_del_dia_de_provincia`~~ (quitado el 2026-12-09, D-49) |
| `plazos-vencidos` | `gestion_economica.services.avisar_plazos_vencidos`, que también usa el comando |
| `feriados` | `calendario.actualizar_anio` del año actual y el siguiente |

Detalle de `orden-del-dia` (**histórico: quitado el 2026-12-09 por D-49**; las Órdenes se arman y revisan en «Órdenes del día», ver `plans/features/logistica/plan-revision-ordenes-del-dia.md`):
- arma la Orden con el Transportista de la Provincia y todos sus Centros, por nombre;
- solo de lunes a viernes y sin feriados;
- una sola Orden por día;
- `_persistir_orden_del_dia` lo comparte con el comando `cargar_orden_del_dia`.

### Aviso del Centro (extracciones)
- `GET /api/extracciones/simulacion/turnos-sin-aviso`: turnos de hoy o anteriores, activos, sin Muestra, con el Estudio en Turno sacado.
- `POST /api/extracciones/simulacion/turnos/{id}/aviso-centro` `{volumen_ml?}`: lo mismo que `simular_aviso_bot`.

### Frontend
- `pages/admin/TareasSistema.tsx` («Tareas del sistema (demo)»): aparece en el menú solo con las simulaciones activas.
- Pestaña «Turnos sin aviso» en `pages/admin/Muestras.tsx` (`components/simulaciones/AvisoCentroDemo.tsx`).
- `hooks/useSimulaciones.ts` consulta el estado una sola vez.

## Checklist
- [x] Consulta a `analista-requerimientos`.
- [x] Servicios compartidos con los comandos, endpoints, interruptor y contrato TypeScript (`TurnoSinAvisoOut`).
- [x] Frontend, `tsc`, lint y build.
- [x] `revisor-backend` APROBADO (iteración 3; la 1 fue NO APROBADO por una carrera entre «Datos recibidos» y «Muestra inutilizable», corregida).
- [x] `revisor-calidad` APROBADO (iteración 2; la 1 pidió distinguir la causa del remuestreo para el Paciente y usar la etiqueta N-01 en Envíos).

## Cómo se verifica
`simulaciones/tests.py` cubre:
- el estado y los permisos;
- 404 con el interruptor apagado;
- cada botón devuelve un resumen;
- inasistencias;
- Orden del día: crea, 409 si se repite, en fin de semana, en una Provincia sin Transportista o sin muestras listas para retirar (desde el 2026-12-09, P-26 provisorio). **Quitado el 2026-12-09 (D-49):** las Órdenes se arman y revisan en la pantalla «Órdenes del día» del Administrativo (`plans/features/logistica/plan-revision-ordenes-del-dia.md`);
- el aviso del Centro con ml insuficientes y 409 si se repite.

## Notas
- Antes de una presentación en un entorno sin `DEBUG`, hay que poner `DJANGO_SIMULACIONES_DEMO=True`.
- Los comandos siguen existiendo y comparten la lógica con los botones.
