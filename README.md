**GRUPO 4 - TTPS Opcion E: Taller de Desarrollo de Software Guiado por Requerimientos**

 Integrantes: 

- Hans Niggli

- Matías Caubet

- Joaquin Alejo Gimenez Ruiz 

- Luciano Varalli

## Estructura

Todo el proyecto está en `sistema/`:

- `AGENTS.md`, `CONTEXTO_DOMINIO.md` y `DECISIONES.md`: instrucciones de trabajo, mapa de dominio y registro de decisiones y pendientes. `AGENTS.md` es el documento **padre** de instrucciones; `app/AGENTS.md` es su **hijo** técnico (ver «Jerarquía de instrucciones» en `AGENTS.md`).
- `Documentación de requerimientos/`: `Fuentes/` (audio de la entrevista, su transcripción automática y artículo de WBS; ahí van las fuentes metodológicas que faltan), `Productos de especificación de requerimientos/` (LEL, escenarios de Leite, análisis, aclaraciones del PO y trazabilidad; el índice es `ESPECIFICACION_VIGENTE.md`) y `Prototipo/` (maquetas por actor).
- API SNOMED externa, desarrollada por nuestro equipo (decisión D-09). El código completo está en el tag git `archivo-api-snomed`. El contrato e instructivo se conservan en `sistema/app/docs/integraciones/snomed/`. La API sigue desplegada en Supabase. La release RF2 no se versiona (`sistema/.gitignore`): cada integrante la descarga por separado.
- Integración Mercado Pago + ARCA (Feature 5 Extensión): ver `sistema/app/docs/CONFIGURACION_MP_ARCA.md` para pasos de levantamiento, variables de `.env` y librerías usadas.
- `app/`: backend Django + Django Ninja. Su organización está en `Estructura_Repositorio_Exoma.md`.
- `frontend/`: interfaz; todavía vacía, con tecnología a definir.
- `historial/`: versiones anteriores de los documentos operativos y del WBS.

## Estructura del proyecto en forma de arbol 
├── .claude/
│   ├── agents/
│   └── skills/
│       ├── analista-requerimientos.md
│       ├── corrector-backend.md
│       ├── revisor-backend.md
│       └── revisor-calidad.md
├── .opencode/
│   ├── config.jsonc
│   └── agents/                  # copias sincronizadas de .claude/agents/
├── CLAUDE.md
├── README.md
└── sistema/
    ├── .idea/
    │   ├── inspectionProfiles/
    │   │   └── profiles_settings.xml
    │   ├── .gitignore
    │   ├── .name
    │   ├── misc.xml
    │   ├── modules.xml
    │   ├── sistema.iml
    │   └── vcs.xml
    ├── .gitignore
    ├── AGENTS.md
    ├── CLAUDE.md
    ├── CONTEXTO_DOMINIO.md
    ├── DECISIONES.md
    ├── Estructura_Repositorio_Exoma.md
    │
    ├── historial/
    │   ├── AGENTS_v1.0_2026-10-08.md
    │   ├── AGENTS_v1.1_2026-10-21.md
    │   ├── app_AGENTS_v1.0_2026-11-04.md
    │   ├── CONTEXTO_DOMINIO_v1.2_2026-10-20.md
    │   ├── CONTEXTO_DOMINIO_v1.3_2026-10-21.md
    │   ├── CONTEXTO_DOMINIO_v1.4_2026-10-28.md
    │   ├── DECISIONES_v1.1_2026-10-20.md
    │   ├── DECISIONES_v1.2_2026-10-21.md
    │   ├── DECISIONES_v1.3_2026-10-28.md
    │   └── WBS_v1.0_2026-10-21.html
    │
    ├── [API SNOMED externa – código en tag archivo-api-snomed, contrato en sistema/app/docs/integraciones/snomed/]
    ├── app/
    │   ├── .env.example
    │   ├── .gitignore
    │   ├── AGENTS.md            # documento hijo (técnico) de sistema/AGENTS.md
    │   ├── CLAUDE.md
    │   ├── README.md
    │   ├── docs/
    │   │   ├── README.md
    │   │   └── guias/
    │   │       ├── correccion.md
    │   │       └── revision.md
    │   ├── plans/
    │   │   ├── README.md
    │   │   ├── plantilla-fase.md
    │   │   └── plantilla-feature.md
    │   ├── manage.py
    │   ├── poetry.lock
    │   ├── pyproject.toml
    │   ├── config/
    │   │   ├── __init__.py
    │   │   ├── asgi.py
    │   │   ├── settings.py
    │   │   ├── urls.py
    │   │   └── wsgi.py
    │   └── usuarios/
    │       └── __init__.py
    │
    └── Documentación de requerimientos/
        ├── Fuentes/
        │   ├── Transcripcion_entrevista/
        │   │   ├── correccion nombres.py
        │   │   ├── Entrevista_Product Owner_roles.txt
        │   │   ├── Entrevista_Product Owner_roles.vtt
        │   │   ├── Entrevista_Product Owner.json
        │   │   ├── Entrevista_Product Owner.srt
        │   │   ├── Entrevista_Product Owner.tsv
        │   │   ├── Entrevista_Product Owner.txt
        │   │   └── Entrevista_Product Owner.vtt
        │   ├── Entrevista_Product Owner.m4a
        │   └── Uso_de_Work_Breakdown_Structure_pa….pdf
        │
        ├── Productos de especificación de requerimientos/
        │   ├── ACLARACIONES_PO_2026-10-21.md
        │   ├── Analisis_Requerimientos_Laboratorio_Exoma (1).pdf
        │   ├── Analisis_Requerimientos_Laboratorio_Exoma_v1….md
        │   ├── Escenarios_Leite_v1.1.md
        │   ├── Escenarios_Leite.pdf
        │   ├── ESPECIFICACION_VIGENTE.md
        │   ├── LEL_Laboratorio_Exoma_Clinico_v3.1.pdf
        │   ├── LEL_Laboratorio_Exoma_Clinico_v3.2.md
        │   ├── Prototipo_Laboratorio_Exoma_v2.html
        │   ├── TRAZABILIDAD_CAMBIOS_2026-10-21.md
        │   └── WBS.html
        │
        └── Prototipo/
            ├── canvas.json
            ├── README.md
            ├── GUION_VIDEO_BIOINFORMATICO_GER….md
            ├── Main.dc.html
            ├── Admin_Bandeja.dc.html
            ├── Admin_Envios.dc.html
            ├── Admin_Muestras.dc.html
            ├── Admin_Presupuestos.dc.html
            ├── Bio_Bandeja.dc.html
            ├── Bio_Informados.dc.html
            ├── Bio_Variantes.dc.html
            ├── Gerente_Catalogo.dc.html
            ├── Gerente_Cupones.dc.html
            ├── Medico_AltaEstudio.dc.html
            ├── Medico_AltaPaciente.dc.html
            ├── Medico_Cupones.dc.html
            ├── Medico_MisEstudios.dc.html
            ├── Paciente_Historial.dc.html
            ├── Paciente_Perfil.dc.html
            ├── Paciente_Presupuesto.dc.html
            ├── Paciente_Turno.dc.html
            ├── Transportista_Parada.dc.html
            ├── Transportista_Ruta.dc.html
            ├── 2026-10-11 20-39-35.mp4
            ├── 2026-10-11 20-42-37.mp4
            ├── 2026-10-11 20-46-57.mp4
            ├── 2026-10-11 20-49-38.mp4
            ├── 2026-10-11 20-50-54.mp4
            ├── Video Bioinformatico Gerente Medico….mp4
            ├── Video Grupo 4 - prototipo de solución….mp4
            ├── Video_Administrativo_Transportista_Wi….mp4
            ├── Video_Medico_Tratante_Unificado_Win….mp4
            └── Video_Paciente_Hans_Unificado_Windo….mp4

WBS de trabajo, compartido y editable en vivo: https://claude.ai/artifact/88rDUvbdJ2Wj6KfiVuyd1R


