Fase 2 — Modelo de dominio (WBS t-3-2-1 a t-3-2-5)

- Una base abstracta Auditable con fecha_creacion y fecha_actualizacion (D-21), y Rol como entidad (D-22).
- Un model por cada tabla del físico v1.3, con los ajustes de la Fase 0, ubicado en el módulo que le corresponde.
- Estados como TextChoices con las etiquetas de N-01 y LEL E01–E19. CambioDeEstado registra cada transición y se escribe desde un servicio único por entidad.
- Restricciones de base y transacciones para los recursos que compiten: turnos cada 15 minutos (CT-04/CT-05) y capacidad de los Sample sets.
- Correr solo makemigrations; nunca migrate contra Postgres. Agregar el comando cargar_datos_iniciales (roles, las 5 patologías de D-01, especialidades y provincias), escrito pero no ejecutado contra Postgres.
