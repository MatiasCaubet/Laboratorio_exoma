# GenomIT · Clinical exome laboratory management

GenomIT tracks a clinical exome study from a physician’s request to the delivery of a PDF report. Seven roles share the workflow, each with a different view of the same case. A patient can book an appointment, a courier can plan pickups, and a lab director can review turnaround times without opening patient records.

**Python · Django · Django Ninja · React · TypeScript · PostgreSQL · SQLite**

[My contributions](#my-contributions) · [Architecture](#architecture) · [Run locally](#run-locally) · [Guía técnica en español](./README.es.md)

## My contributions

I’m [Matías Caubet](https://github.com/MatiasCaubet). I worked on the backend, data warehouse and user interfaces as part of a four-person team at Universidad Nacional de La Plata.

| Area | What I worked on | Code |
| --- | --- | --- |
| Scheduling and transport | I integrated appointment booking and implemented a daily route for each courier. I also added a way for administrators to review the day’s pickups. | [Appointments](./sistema/app/extracciones/) · [Logistics](./sistema/app/logistica/) |
| Results | I implemented the bioinformatics module and fixed report downloads for cases where the PDF file was missing. | [Reports](./sistema/app/resultados/) |
| Analytics | I added the director role and dashboard, refined how users explore metrics, and fixed a warehouse migration so it could be rolled back on PostgreSQL. | [Warehouse](./sistema/app/almacen/) · [Metrics API](./sistema/app/metricas/) |
| Integration and testing | I built demo data for the team’s walkthrough and worked on notifications across the study lifecycle. | [Demo data](./sistema/app/seed/) · [Notifications](./sistema/app/notificaciones/) |

### Finding symptoms when the wording differs

A clinician might type *“me duele la cabeza”* while the catalog lists *“cefalea”*. I worked on a symptom search service that checks for exact matches, then prefixes, then spelling similarities using PostgreSQL trigrams. It uses embeddings only when those checks fall short. Every result must match an entry in the clinical catalog.

In development tests, quantization reduced the model from **118 MB to 35 MB**. Search time went from **5–8 seconds to about 0.5 seconds**. These measurements refer to the search component. This repository contains the [SNOMED integration](./sistema/app/integraciones/snomed/) and [API contract](./sistema/app/docs/integraciones/snomed/CONTRATO_API.md). The search service runs separately.

## How a case moves through the system

1. A physician registers a patient and requests a study. The patient reviews the quote and arranges payment or insurance coverage.
2. The patient selects an appointment. Laboratory staff register the sample, and a courier records pickup and arrival at the central lab.
3. Staff group samples for dispatch and track the shipment. Once results arrive, a bioinformatician reviews the case and issues a PDF report.
4. The physician and patient receive a notification. The next warehouse refresh includes the completed study in the director’s metrics.

**Why track studies, samples and batches separately?** A study may need a second sample after the first batch has shipped. The patient can book a new appointment without a second charge. The original batch stays sealed, and the study retains its history.

## Architecture

```mermaid
flowchart TD
    UI["React + TypeScript"] -->|Session and CSRF| API["Django Ninja API"]
    API --> Core["Django domain modules"]
    Core --> DB[(Operational tables)]
    Core --> Adapters["External services or local stubs"]
    DB --> ETL["Transactional ETL"]
    ETL --> DW[(Warehouse tables)]
    DW --> Metrics["Metrics API"]
    Metrics --> Dashboard["Director dashboard"]
```

The [backend](./sistema/app/) checks roles and state transitions. The [React client](./sistema/frontend/) presents the actions available to each role. [Integration adapters](./sistema/app/integraciones/) let tests substitute local responses for external services.

The [ETL job](./sistema/app/almacen/etl.py) refreshes a 32-table star schema in a single transaction. If a load fails, the previous snapshot remains available. The dashboard reads aggregates through the metrics API, which suppresses small counts. By default, operational and warehouse tables share a database. The warehouse can also use a separate connection.

## Run locally

Use Python 3.12+, Poetry 2.x, Git, npm and Node.js 20 (20.19+) or 22.12+. The commands below assume Git Bash or a Unix shell, a fresh clone and a local SQLite database. Use fictional data only.

### 1. Check the backend in isolation

From the repository root, install dependencies and run the test suite with in-memory SQLite and stub integrations.

```bash
cd sistema/app
poetry install
poetry run python manage.py test --settings=config.test_settings
```

### 2. Start the backend

In the same terminal, create a local configuration. Some integrations in the example use HTTP. The command below switches integration modes to local stubs and generates a development-only Django key. It stops if an existing configuration would be overwritten.

```bash
python - <<'PY'
from pathlib import Path
import re
import secrets

if Path(".env.local").exists():
    raise SystemExit("Review .env.local before using the local setup.")
template = Path(".env.example").read_text(encoding="utf-8")
template = re.sub(r"(?m)^(INTEGRACION_\w+_MODO)=.*$", r"\1=stub", template)
template = re.sub(r"(?m)^DJANGO_SECRET_KEY=.*$", "DJANGO_SECRET_KEY=" + secrets.token_urlsafe(48), template)
with Path(".env").open("x", encoding="utf-8") as output:
    output.write(template)
PY
```

Check that `DATABASE_URL` and `ALMACEN_DATABASE_URL` are empty in the local configuration and unset in your shell before running migrations.

```bash
poetry run python manage.py migrate
poetry run python manage.py cargar_datos_iniciales
poetry run python manage.py runserver
```

Open the [interactive API documentation](http://127.0.0.1:8000/api/docs). The initial data command loads roles and base conditions. The separate 46-case demo seed requires external services and can send emails. It is intentionally left out of this local setup.

### 3. Start the frontend

Open a second terminal at the repository root.

```bash
cd sistema/frontend
npm ci
cp -n .env.example .env
npm run dev
```

Open the local URL printed by Vite. Its development proxy forwards `/api` to Django. For frontend checks, run `npm run typecheck`, `npm run lint`, `npm run test` and `npm run build` from the same directory.

## Team and scope

Joaquín Alejo Giménez Ruiz, Luciano Varalli, Matías Caubet and Hans Nigli built GenomIT for **TTPS · Taller de Desarrollo de Software Guiado por Requerimientos**, Group 4, Facultad de Informática, Universidad Nacional de La Plata, Argentina.

This is an academic project for demonstration and testing. Use synthetic records and local credentials. See the [Spanish technical guide](./README.es.md) for the complete workflow, integration settings, data model and management commands.

[MIT license](./LICENSE) · [Matías Caubet’s portfolio](https://matiascaubet.github.io/)
