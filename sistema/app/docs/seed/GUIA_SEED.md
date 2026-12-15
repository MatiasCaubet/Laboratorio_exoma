# Guía del seed del laboratorio (`cargar_seed`)

Carga los casos E01–E46 de `docs/seed-laboratorio-genetica.md` en una base local vacía, con las reglas reales del core y los módulos externos reales. Usuarios y contraseña: `docs/seed/CREDENCIALES.md`.

## Cómo cargarlo
```bash
cd sistema/app
poetry run python manage.py migrate
poetry run python manage.py cargar_seed --base-local
```
- Solo corre con `DEBUG`, con la bandera, sobre una base local y sin Pacientes. Para volver a cargarlo hay que recrear la base (borrar `db.sqlite3` y migrar). Tarda unos 3 minutos.
- Necesita las integraciones en modo HTTP (`.env`): SNOMED, Apigen, Obras sociales, Cupones, Recorridos y FedEx. Ministerio, Facility y bot de mensajería no tienen API: usan el simulador interno.
- Cada carga crea registros nuevos en los módulos de los grupos (Solicitudes de obra social, cupones, retiro de FedEx) y envía correos a alias de la casilla de prueba del grupo.
- **Cargalo el mismo día que lo uses:** el plazo de pago es de 2 días (D-40) y las Órdenes del día y los turnos se calculan a la fecha de la carga.

## Cómo está armado
1. **Fase 1** (una transacción): catálogos, Centros con las coordenadas de `docs/cordenadasCentros.txt`, cuentas y Estudios, con fechas pasadas coherentes.
2. **Fase 2** (después del commit, con los servicios del core y el usuario que corresponde): Solicitudes de obra social y su decisión, reclamo con PDF, cupones, Órdenes del día con la API de Recorridos, recogida de transp-bsas, retiro de FedEx y avisos.

El Paciente de cada caso es `paciente-NN` con NN = número del caso (E46 es el Paciente de E17). Los ids de Paciente usan un tramo propio por carga, porque el Módulo de cupones recuerda los ids de cargas anteriores.

## Casos → Estudios
Los Estudios se numeran en el orden de armado; la correspondencia exacta se imprime al final de la carga (`E27: EST-0029 · paciente-27`, etc.). Los casos E01–E26 son EST-0001 a EST-0026 y E33 no tiene Estudio: es la llegada de E30 que completa el lote.

## Adaptaciones del documento a las reglas del core
Donde el documento y el core difieren, el seed sigue el core:

| Tema | Documento | Seed (core) |
|---|---|---|
| Plazo de pago | 30 días + 15 de renovación | 2 días (D-40) y un plazo nuevo de 2 días, una sola vez (D-43) |
| Presupuesto | según Genes del caso | USD 500 hasta 5 Genes + USD 30 por Gen adicional. E16: 500 → obra social 75 % → 125 → cupón 10 % → **USD 112,50** |
| Remuestreo | menos de 3 ml | menos de **2 ml**: E39 = 1,50 ml; E40 = 2,00 ml exactos (no se remuestrea) |
| Pompe urgente | menor de 4 meses | estrictamente menor de 4 meses, medido a la fecha de llegada de la Muestra |
| Obra social | «obra idioma» | IOMA (100 %) del catálogo real; la del 75 % se toma del catálogo (la primera con ese porcentaje) |
| Diagnóstico del médico | paso propio | no existe: E45 = En análisis con variantes cargadas, E46 = Informado |
| Lotes incompletos | varios | un solo lote abierto (se llena el más antiguo primero): SS-0001 con 9 Muestras |
| Orden del día | «sin asignar» | se arma para el próximo día hábil con la API de Recorridos (D-49/D-51); una Orden abierta por Transportista (D-53) |
| Retiro de FedEx pasado | — | FedEx no programa fechas pasadas: los lotes ya retirados (E42, E43) llevan `retiro_fedex_simulado=True` |

## Lo que no existe más
El seed anterior (`cargar_demo`, `cargar_demo_metricas`, `metricas/demo_historia.py`, `cargar_usuarios_prueba` y el catálogo de demostración) se eliminó: ya no hay historia de cientos de Estudios para el tablero de la Dirección; muestra lo que generan estos casos. Los adaptadores `stub` de `integraciones/` se conservan: son infraestructura de los tests, no datos.

## Pendientes
- Las asociaciones Síntoma–Patología de `seed/catalogo_clinico.json` son propuesta de trabajo, a validar por el equipo médico (P-28, P-33).
- El Módulo de cupones admite un solo gerente por grupo (P-70): por eso `gerente-01` tiene el id 5.
