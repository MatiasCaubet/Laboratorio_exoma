Fase 2 — Modelo de dominio (WBS t-3-2-1 a t-3-2-5)

- Una base abstracta Auditable con fecha_creacion y fecha_actualizacion (D-21), y Rol como entidad (D-22).
- Un model por cada tabla del físico v1.3, con los ajustes de la Fase 0, ubicado en el módulo que le corresponde.
- Estados como TextChoices con las etiquetas de N-01 y LEL E01–E19. CambioDeEstado registra cada transición y se escribe desde un servicio único por entidad.
- Restricciones de base y transacciones para los recursos que compiten: turnos cada 15 minutos (CT-04/CT-05) y capacidad de los Sample sets.
- Correr solo makemigrations; nunca migrate contra Postgres. Agregar el comando cargar_datos_iniciales (roles, las 5 patologías de D-01, especialidades y provincias), escrito pero no ejecutado contra Postgres.


**Estado histórico de la primera entrega: en curso.** Alcance implementado y verificaciones: plans/features/cierre-base-y-modelo-dominio.md. Matriz: docs/guias/matriz_modelos_fase02.md. Pendientes P-13/P-14/P-03/P-10/P-18/P-24 y calendarios no se resuelven por inferencia. Historial solo Estudio; semillas de especialidades/provincias por archivo.


## Cierre de los cinco entregables — 2026-11-15
Estado: completo y aprobado. Backend iteración 3 y calidad iteración 2, 2026-11-15. WBS observado 5/5 hecho.
- t-3-2-1: entidades iniciales, Rol y Auditable; columnas/PK conservadas.
- t-3-2-2: modelos económicos y O26 RegistroFinanciero con fuente única protegida, sin inventar importe de cobertura.
- t-3-2-3: extracción/logística/resultados, condiciones E18/E19 y dimensiones derivadas del lote.
- t-3-2-4: TextChoices por entidad; historia de Estudio/Muestra/lote y primitivas transaccionales; no nuevos estados/disparadores.
- t-3-2-5: migraciones incrementales verificadas desde0001 y carga idempotente con archivo opcional de catálogos.

El límite técnico histórico «historial solo Estudio» queda ampliado por el pedido de completar esta fase. La ejecución de flujos P-13/P-14/P-03/P-10/P-18/P-24 pertenece a fases funcionales posteriores; no impide entregar infraestructura de persistencia probada, ni se da por resuelta.
Evidencia y sincronización WBS: features/completar-modelo-dominio.md.
