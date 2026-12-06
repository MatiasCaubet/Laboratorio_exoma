# Checklist D-30 — Endpoints y contrato React

Aplicación de `.claude/skills/django-ninja-api/recursos/checklist_endpoint.md` y `ninja-react-contract/recursos/checklist_contrato.md`.

## Endpoints revisados

| Endpoint | Cambio | Evidencia |
|---|---|---|
| `POST /api/pacientes/` | Registra Patologías y su instantánea de Genes obtenidos con Apigen | Altas existentes y `test_d30_alta_registra_genes_y_preconfiguracion_no_reconsulta_apigen`; rollback y roles cubiertos por la suite de Pacientes |
| `POST /api/pacientes/patologias-sugeridas/` | Devuelve cada sugerencia con `genes_obligatorios` | `test_esc03_una_coincidencia`, MPS1, cero/varias, errores 401/403/422/502/503 |
| `GET /api/pacientes/{id}/preconfiguracion-estudio` | Lee la instantánea sin reconsultar Apigen | `test_d30_endpoint_preconfiguracion_estudio` y prueba de no reconsulta |
| `GET /api/estudios/patologias/{id}/genes` | Devuelve símbolos obligatorios por Patología | `test_d30_genes_por_patologia`, 403 |
| `GET /api/estudios/genes/?q=&limite=` | Busca adicionales por símbolo | `test_d30_buscar_genes_adicionales`, 422 y 403 |
| `POST /api/estudios/` | Precarga, agrega Patologías/Genes y valida adicionales por símbolo | `test_d30_precarga_y_agrega_patologia_con_genes`, altas 201/403/422 y CT-02 de la suite de Estudios |

## Contrato y capas
- [x] Operaciones para Médico tratante, con `django_auth` y `requiere_rol` en servicios.
- [x] Acceso clínico limitado al médico del alta o a quien ya solicitó un Estudio del Paciente; acceso ajeno 404 sin datos clínicos.
- [x] Historial inicial `CambioDeEstado(Creado)` y rollback comprobados.
- [x] Asociación posterior aditiva, sin bypass de retiro; `simulado` de Apigen y CDSS propagado a las salidas.
- [x] Un Gen previamente adicional se reconcilia a `agregado_por_medico=False` si una nueva Patología lo hace obligatorio.
- [x] Símbolos inválidos devuelven 422 antes de cualquier consulta externa.
- [x] Rutas y campos usan el vocabulario del dominio; SCTID permanece fuera del alta del Estudio.
- [x] Entradas explícitas; `AltaEstudioIn.genes_adicionales` cambió a símbolos `list[str]`.
- [x] Controllers delgados; reglas e integraciones en servicios y `integraciones/`.
- [x] Consultas externas antes de abrir transacciones; instantánea y Estudio se escriben atómicamente.
- [x] Sin consultas CDSS/Apigen para el conjunto previo del Paciente.
- [x] Sin retiro de Patologías ni edición de Genes obligatorios; P-01/P-19/P-21 siguen visibles.
- [x] Errores de dominio/integración por handlers existentes, sin datos clínicos ni excepciones internas.
- [x] OpenAPI contiene los nuevos paths de Genes y preconfiguración.
- [x] TypeScript refleja `genes_obligatorios`, `PreconfiguracionEstudio` y `genes_adicionales: string[]`.
- [x] Los servicios React respetan métodos, rutas, slash y `api.ts` para sesión/CSRF/errores.
- [x] No se agregaron botones ni textos funcionales fuera del flujo pedido.

## Verificación real
- `poetry run python manage.py test --settings=config.test_settings` → **496 tests OK, 13 skipped**.
- `poetry run python manage.py makemigrations --check --dry-run --settings=config.test_settings` → **No changes detected**.
- `npm.cmd run typecheck` → éxito.
- `npm.cmd run lint` → éxito, 0 errores/warnings.
- `npm.cmd run build` → éxito, 132 módulos, built in 1.62s.
- `git diff --check` → sin errores; solo aviso de fin de línea LF/CRLF en `AltaEstudio.tsx`.

## Pendientes explícitos
- Apigen sigue con NXDOMAIN en su URL real: no se sustituyó por stub en ejecución normal. Los tests usan stubs/mocks aislados como exige `config/test_settings.py`.
- Las migraciones `0011_diagnosticopresuntivogen` y `0003_paciente_id_medico_alta` se aplicaron a la **SQLite local** para corregir el 500 por columna ausente; **no se ejecutaron contra PostgreSQL compartido**.
- Pacientes anteriores a D-30 sin instantánea de Genes requieren una decisión de actualización; no se rellenan por suposición.
