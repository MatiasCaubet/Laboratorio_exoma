# Estructura del repositorio — Laboratorio Exoma

Actualizado: 21 de octubre de 2026; reubicado en `sistema/` el 7 de noviembre de 2026 (antes en `sistema/app/`). El 7 de noviembre de 2026 se fija la tecnología del frontend (instrucción del usuario).

Documento de organización técnica basado en la estructura conversada. Describe la estructura objetivo; no implica que todas las carpetas estén creadas ni modifica requisitos funcionales del laboratorio. La documentación y la API SNOMED ya están organizadas como muestra el árbol; los módulos del backend y `frontend/` son la organización objetivo.

## Arquitectura

Backend con Django + Django Ninja y ORM de Django, organizado como monolito modular: módulos funcionales con separación de responsabilidades interna. PostgreSQL es la base propuesta; el proyecto inicial utiliza SQLite hasta configurar la conexión definitiva.

Frontend separado en una carpeta hermana del backend. Tecnología del frontend: **React + Vite**, por instrucción del usuario del 7 de noviembre de 2026. Sigue la disposición, presentación y navegación de `Documentación de requerimientos/Prototipo/`.

## Árbol general

```text
En la raíz del repositorio: .claude/skills/  # Skills reutilizables del proyecto
sistema/
├── AGENTS.md                    # Documento padre: instrucciones de dominio, precedencia de fuentes y jerarquía
├── CLAUDE.md                    # Puntero para Claude Code hacia AGENTS.md
├── Estructura_Repositorio_Exoma.md   # Este documento
├── CONTEXTO_DOMINIO.md          # Mapa de dominio
├── DECISIONES.md                # Decisiones D-xx, pendientes P-xx y criterios CT-xx
├── .gitignore                   # Excluye la release RF2 de SNOMED
│
├── Documentación de requerimientos/
│   ├── Fuentes/                 # Audio de la entrevista, artículo de WBS y fuentes metodológicas (AGENTS §2)
│   ├── Productos de especificación de requerimientos/
│   │   ├── ESPECIFICACION_VIGENTE.md        # Índice de documentos vigentes y antecedentes
│   │   ├── ACLARACIONES_PO_2026-10-21.md
│   │   ├── LEL_Laboratorio_Exoma_Clinico_v3.2.md   (+ PDF v3.1 como antecedente)
│   │   ├── Escenarios_Leite_v1.1.md               (+ PDF anterior como antecedente)
│   │   ├── Analisis_Requerimientos_Laboratorio_Exoma_v1.1.md (+ PDF anterior)
│   │   ├── TRAZABILIDAD_CAMBIOS_2026-10-21.md
│   │   ├── Prototipo_Laboratorio_Exoma_v2.html    # Maqueta histórica
│   │   └── WBS.html                               # Copia estática; el WBS de trabajo es el compartido en claude.ai
│   └── Prototipo/               # Maquetas .dc.html por actor, canvas.json, README, guion y videos
│
├── historial/                   # Versiones anteriores de AGENTS, CONTEXTO, DECISIONES y WBS
│
├── app/                         # Backend Django + Ninja
│   ├── AGENTS.md                # Documento hijo: instrucciones técnicas del backend
│   ├── CLAUDE.md                # Puntero para Claude Code: importa app/AGENTS.md
│   ├── docs/guias/              # Guías de revisión y corrección del backend
│   ├── docs/integraciones/snomed/  # Contrato e instructivo de la API SNOMED externa, D-09. Código en tag archivo-api-snomed
│   ├── plans/                   # Planes de cambio (plantilla-fase.md, plantilla-feature.md)
│   ├── manage.py
│   ├── pyproject.toml
│   ├── poetry.lock
│   ├── .env                     # Configuración local; no se versiona
│   ├── .env.example             # Plantilla sin secretos; se versiona
│   ├── .gitignore
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── api.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   ├── usuarios/
│   ├── pacientes/
│   ├── estudios/
│   ├── gestion_economica/
│   ├── extracciones/
│   ├── logistica/
│   ├── resultados/
│   ├── notificaciones/
│   └── integraciones/
│       └── __init__.py
│
└── frontend/                    # Interfaz que consume la API
    ├── README.md
    └── ...archivos según la tecnología elegida
```

No se agrega otro nivel `backend/` ni `src/` dentro de `app/`. Ejemplo de ruta: `sistema/app/estudios/controller.py`.

## Estructura interna de un módulo

Ejemplo aplicable a las apps de Django:

```text
estudios/
├── __init__.py
├── apps.py
├── models.py
├── controller.py
├── schemas.py
├── services.py
├── queries.py                   # Opcional; cuando existan consultas reutilizables
├── admin.py
├── tests.py
└── migrations/
    └── __init__.py
```

| Archivo | Responsabilidad |
| --- | --- |
| `apps.py` | Configuración y registro de la app en Django. |
| `models.py` | Entidades persistentes, relaciones y restricciones de datos del ORM. |
| `controller.py` | Router de Ninja, rutas HTTP y funciones que atienden peticiones. Llama a servicios y prepara la respuesta. |
| `schemas.py` | Contratos de entrada y salida: tipos, campos y validaciones estructurales. Equivalente aproximado a DTO. |
| `services.py` | Operaciones del negocio, permisos ligados a la operación, reglas, transiciones y coordinación transaccional. |
| `queries.py` | Consultas complejas o reutilizables. No es obligatorio para consultas simples. |
| `admin.py` | Configuración de modelos en el administrador interno de Django, cuando corresponda. |
| `tests.py` | Pruebas de reglas, permisos y comportamiento del módulo. Puede convertirse en `tests/` cuando crezca. |
| `migrations/` | Historial de cambios del esquema de base de datos. Se versiona en Git. |

Las reglas intrínsecas de una entidad también pueden expresarse en métodos del modelo y restricciones de base de datos. Los schemas no reemplazan las reglas de negocio ni la autorización.

Se comienza con archivos simples. Si un archivo crece, puede convertirse en un paquete del mismo nombre, evitando mantener simultáneamente `services.py` y `services/`. Si se divide `models.py`, los modelos deben exponerse desde `models/__init__.py` para que Django los descubra.

## Distribución funcional propuesta

| Módulo | Responsabilidad general |
| --- | --- |
| `usuarios` | Cuentas, autenticación, perfiles y permisos. |
| `pacientes` | Información personal y clínica del paciente y vínculos con tutores. |
| `estudios` | Solicitud y seguimiento del estudio; asociaciones clínicas y genes seleccionados. |
| `gestion_economica` | Presupuestos, pagos simulados y autorizaciones de obra social. |
| `extracciones` | Turnos, órdenes de extracción y gestión de muestras. |
| `logistica` | Traslados, agrupación de muestras en lotes y retiros. |
| `resultados` | Recepción y asociación de datos crudos, registro de variantes e informes. El pipeline bioinformático sigue siendo externo. |
| `notificaciones` | Preparación y envío de los avisos definidos por los requisitos. |
| `integraciones` | Clientes y adaptación de respuestas de servicios externos. |

Estos límites son una propuesta técnica, no una app por entidad ni por actor del LEL. Varias entidades relacionadas pueden convivir en el mismo módulo. Las reglas exactas deben seguir las especificaciones vigentes del equipo.

`integraciones/` puede ser un paquete Python común sin registro en `INSTALLED_APPS`, mientras solo contenga clientes externos. Los demás módulos se crean como apps Django y se registran en `INSTALLED_APPS`.

## Conexión de Django Ninja

| Archivo | Función |
| --- | --- |
| `config/urls.py` | Monta la API en `/api/` y conserva otras rutas Django necesarias, como el administrador. |
| `config/api.py` | Crea la instancia `NinjaAPI` y registra los routers de cada módulo. |
| `<modulo>/controller.py` | Declara el `Router` y sus endpoints con decoradores. |

Las rutas y las funciones HTTP se mantienen juntas en `controller.py`. No hace falta agregar `urls.py` y `views.py` a cada módulo únicamente para esos endpoints.

Flujo habitual: frontend → endpoint Ninja → servicio → ORM de Django → base de datos. La respuesta se serializa con el schema de salida. El dominio está representado por los modelos y sus reglas; no es una etapa posterior a la base de datos.

La lógica de negocio no debe depender del objeto HTTP `request`. El controlador entrega al servicio los datos y el actor necesarios. Los módulos colaboran mediante operaciones explícitas; no se llaman entre controladores.

## Frontend

La aplicación React + Vite adopta esta organización orientativa:

```text
frontend/
├── package.json
├── ...archivo lock del gestor elegido
├── .gitignore
├── .env.example                # Solo configuración pública de ejemplo
├── public/
└── src/
    ├── components/             # Componentes reutilizables
    ├── pages/                  # Pantallas
    ├── services/               # Cliente HTTP y llamadas a la API
    ├── assets/                 # Recursos usados por la interfaz
    └── ...punto de entrada y navegación según framework
```

El frontend ya está inicializado con React + Vite + TypeScript y sigue esta estructura de `components/`, `pages/`, `services/` y `assets/`. La clave secreta de Django y las credenciales de base de datos pertenecen exclusivamente al backend: nunca al frontend.

## Entorno y configuración

- Poetry administra las dependencias del backend mediante `pyproject.toml` y `poetry.lock`.
- El entorno virtual es local a cada desarrollador. No se comparte su carpeta ni una ruta absoluta de Windows.
- `app/.env` contiene configuración local; `python-dotenv` la carga desde `settings.py` usando una ruta basada en `BASE_DIR`.
- `app/.env.example` documenta las variables necesarias sin secretos reales.
- `config/settings.py` concentra la configuración de Django, base de datos, apps y middleware.
- La base de datos no es una carpeta de código. `db.sqlite3`, si existe durante el arranque, es un archivo local que no se versiona.
- El frontend tiene dependencias y configuración propias (`package.json`, lock, Vite y TypeScript).

## Versionado y trabajo del equipo

Se versionan código, migraciones, archivos de dependencias y lock, documentación y plantillas `.env.example`. Se excluyen `.env`, entornos virtuales, cachés, base SQLite local, archivos subidos por usuarios, logs y dependencias instaladas del frontend.

El `.gitignore` de `app/` cubre únicamente el backend. El `.gitignore` de `sistema/` hoy excluye la release RF2 de SNOMED y puede sumar archivos generales como `.idea/`; el frontend debe excluir también `node_modules/` y su salida de compilación.

Agregar un archivo a `.gitignore` no deja de rastrearlo si ya fue incorporado a Git. Si se publicó un secreto real, retirarlo del seguimiento no invalida la copia publicada: corresponde reemplazar ese secreto.

Abrir `sistema/` en PyCharm permite trabajar con documentación y código. Los comandos de Django y Poetry se ejecutan desde `app/`. Las configuraciones compartidas deben evitar rutas específicas del equipo de un integrante.

## Criterios para mantener la estructura

1. Mantener controladores pequeños y operaciones de negocio explícitas en servicios.
2. Separar el estado de cada entidad y sus condiciones de prioridad o aptitud según los requisitos vigentes.
3. Usar transacciones y restricciones para operaciones que compiten por recursos, como reservas o asignaciones.
4. Aislar las APIs externas en clientes de integración; no implementar dentro del core procesos que están fuera de alcance.
5. Agregar carpetas auxiliares solo cuando exista código que las justifique. No se requiere una capa Repository que replique el ORM.
6. Resolver los requisitos pendientes con el equipo; este documento no define políticas funcionales nuevas.

Estado verificado el 21/10/2026: `app/config/` tiene `__init__.py`, `asgi.py`, `settings.py`, `urls.py` y `wsgi.py`, y existe la app `usuarios/`. Todavía no existen `config/api.py`, los demás módulos ni contenido en `frontend/`: son la organización objetivo.

Actualización 2026-12-02: el backend ya incorpora los módulos y `config/api.py`; el frontend está inicializado con React + Vite + TypeScript, páginas, componentes UI propios, servicios, hooks, tipos compartidos, tokens y rutas por rol.
