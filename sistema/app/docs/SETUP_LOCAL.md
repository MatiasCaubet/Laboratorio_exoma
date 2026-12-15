# Guía de Puesta a Punto Local — Proyecto Exoma

Guía paso a paso para levantar el proyecto **Exoma** desde cero en una nueva computadora.

---

## 📁 Estructura de Directorios

```
repo-root/
├── sistema/
│   ├── app/                 # Backend Django + Ninja
│   │   ├── config/          # Settings, URLs, WSGI/ASGI
│   │   ├── usuarios/        # App usuarios (auth, roles, perfiles)
│   │   ├── pacientes/       # App pacientes (Paciente, Familiar, Familiograma)
│   │   ├── estudios/        # ...
│   │   ├── ...              # Otras apps
│   │   ├── manage.py
│   │   ├── pyproject.toml
│   │   └── .env             # ⚠️ Crear localmente (no versionado)
│   ├── frontend/            # Frontend React + Vite + TS
│   │   ├── src/
│   │   ├── package.json
│   │   ├── vite.config.ts
│   │   └── .env.example
│   ├── app/docs/SETUP_LOCAL.md   ← Este archivo
│   └── ...
```

---

## 1️⃣ Prerrequisitos

| Herramienta | Versión mínima | Comando de verificación |
|-------------|----------------|-------------------------|
| Python      | 3.11+          | `python --version` |
| Poetry      | 1.7+           | `poetry --version` |
| Node.js     | 20+            | `node --version` |
| npm         | 10+            | `npm --version` |
| PostgreSQL  | 15+            | `psql --version` |

---

## 2️⃣ Base de Datos PostgreSQL

### 2.1 Crear base `exoma` y usuario

```bash
# En terminal (como superusuario postgres)
sudo -u postgres psql
```

```sql
CREATE DATABASE exoma;
CREATE USER exoma_user WITH PASSWORD 'exoma_pass';
GRANT ALL PRIVILEGES ON DATABASE exoma TO exoma_user;
ALTER USER exoma_user CREATEDB;  -- para tests
\q
```

### 2.2 Verificar conexión

```bash
psql -h localhost -U exoma_user -d exoma -c "SELECT version();"
```

---

## 3️⃣ Backend — Directorio `sistema/app`

> ⚠️ **Todos los comandos de backend se ejecutan desde `sistema/app`**

```bash
cd sistema/app
```

### 3.1 Variables de entorno (`.env`)

Crear `sistema/app/.env` (no versionado):

```ini
# Django
DJANGO_SETTINGS_MODULE=config.settings
SECRET_KEY=tu_clave_secreta_muy_larga_y_aleatoria
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0

# Base de datos
DATABASE_URL=postgresql://exoma_user:exoma_pass@localhost:5432/exoma

# CSRF / CORS (frontend en puerto 5173)
DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
CSRF_COOKIE_SAMESITE=Lax
CSRF_COOKIE_SECURE=False
CSRF_COOKIE_HTTPONLY=False
SESSION_COOKIE_SAMESITE=Lax
SESSION_COOKIE_SECURE=False
SESSION_COOKIE_HTTPONLY=True
```

> ⚠️ `SECRET_KEY` genera con: `python -c "import secrets; print(secrets.token_urlsafe(50))"`

### 3.2 Instalar dependencias y migraciones

```bash
# 1. Instalar dependencias Python
poetry install

# 2. Aplicar migraciones
poetry run python manage.py migrate

# 3. Cargar datos iniciales (roles, patologías, especialidades base)
poetry run python manage.py cargar_datos_iniciales

# 4. Cargar el seed (solo sobre una base local vacía; ver docs/seed/GUIA_SEED.md)
poetry run python manage.py cargar_seed --base-local
```

> ✅ `cargar_seed` crea las cuentas de todos los roles (`medico-01`, `admin-01`, `gerente-01`, `director-01`, `bioinf-01`, `transp-cba`, `transp-bsas` y `paciente-NN`) y los 46 casos del ciclo de un estudio. Usuarios y contraseña: `docs/seed/CREDENCIALES.md`.

### 3.3 Levantar backend

```bash
poetry run python manage.py runserver 0.0.0.0:8000
```

- API disponible en: `http://localhost:8000/api/`
- Endpoints clave:
  - `POST /api/usuarios/login` → login + session cookie
  - `GET /api/usuarios/me` → usuario autenticado
  - `POST /api/usuarios/logout` → cierra sesión
  - `GET /api/usuarios/csrf-token` → inicializa cookie CSRF

---

## 4️⃣ Frontend — Directorio `sistema/frontend`

> ⚠️ **Todos los comandos de frontend se ejecutan desde `sistema/frontend`**

```bash
cd sistema/frontend
```

### 4.1 Variables de entorno

Copiar `.env.example` a `.env` (o crear `.env`):

```ini
VITE_API_BASE=/api
```

### 4.2 Instalar dependencias y levantar

```bash
# 1. Instalar dependencias
npm install

# 2. Levantar servidor de desarrollo (proxy /api → http://localhost:8000)
npm run dev
```

- Frontend en: `http://localhost:5173/`
- Proxy Vite: `/api` → `http://localhost:8000` (cookies de sesión y CSRF funcionan cross-origin)

---

## 5️⃣ Levantar Todo (Orden Resumido)

| Paso | Directorio | Comando |
|------|------------|---------|
| 1 | `sistema/app` | `poetry install` |
| 2 | `sistema/app` | `poetry run python manage.py migrate` |
| 3 | `sistema/app` | `poetry run python manage.py cargar_datos_iniciales` |
| 4 | `sistema/app` | `poetry run python manage.py cargar_seed --base-local` |
| 5 | `sistema/app` | `poetry run python manage.py runserver 0.0.0.0:8000` |
| 6 | `sistema/frontend` (nueva terminal) | `npm install` |
| 7 | `sistema/frontend` | `npm run dev` |

Luego abrir: `http://localhost:5173/` → redirige a `/login`

---

## 6️⃣ Credenciales de Prueba

| Usuario | Login | Contraseña | Rol | `rol` (técnico) | `rol_nombre` (UI) | Pantalla inicial tras login |
|---------|-------|------------|-----|-----------------|-------------------|-----------------------------|
| Médico | `medico_test` | `medico1234` | Médico tratante | `medico` | **Médico tratante** | `/medico/estudios` |
| Paciente | `paciente_test` | `paciente1234` | Paciente | `paciente` | **Paciente** | `/paciente/presupuesto` |
| Administrativo | `admin_test` | `admin1234` | Administrativo | `administrativo` | **Administrativo** | `/admin/bandeja` |

> ⚠️ Todos tienen `debe_cambiar_contrasena = False` y `Persona` asociada. El paciente tiene ficha `Paciente` vinculada.

---

## 7️⃣ Verificación Rápida (Checklist)

| ✅ | Acción | Comando / Acción |
|----|--------|------------------|
| 1 | Backend migra OK | `poetry run python manage.py migrate` → sin errores |
| 2 | Datos iniciales | `poetry run python manage.py cargar_datos_iniciales` → "Carga completada" |
| 5 | Backend arriba | `curl http://localhost:8000/api/usuarios/csrf-token` → `{"detail": "csrf cookie set"}` |
| 6 | Frontend arriba | `npm run dev` → abre `http://localhost:5173/` → redirige a `/login` |
| 7 | Login médico | `medico_test` / `medico1234` → header muestra "Rol: Médico tratante" |
| 8 | Header muestra rol | Header → "Rol: Médico tratante" + "Médico Test" + botón "Cerrar sesión" |
| 9 | Navegación médico | Menú lateral: Alta de paciente, Alta de estudio, Estudios de mis pacientes, Cupones |
| 9b | Paciente | Login `paciente_test` / `paciente1234` → "Rol: Paciente", menú: Presupuesto, Turno, Historial, Mi perfil |
| 9c | Admin | Login `admin_test` / `admin1234` → "Rol: Administrativo", menú: Bandeja, Presupuestos, Muestras, Envios |

---

## 8️⃣ Comandos Útiles Diarios

```bash
# Backend
cd sistema/app
poetry run python manage.py runserver 0.0.0.0:8000        # Levantar backend
poetry run python manage.py shell                          # Django shell
poetry run python manage.py test                           # Tests (si existen)
poetry run python manage.py makemigrations                 # Nueva migración
poetry run python manage.py migrate                        # Aplicar migraciones

# Frontend
cd sistema/frontend
npm run dev              # Dev server con HMR
npm run build            # Build producción
npm run lint             # ESLint (0 warnings)
npm run typecheck        # tsc --noEmit
npm run preview          # Preview build producción
```

---

## 🔧 Troubleshooting Común

| Problema | Solución |
|----------|----------|
| `ECONNREFUSED` en proxy `/api` | Backend no está en puerto 8000 → `poetry run python manage.py runserver 0.0.0.0:8000` |
| 403 CSRF en login | Verificar `CSRF_TRUSTED_ORIGINS` en `.env` y `CSRF_COOKIE_SAMESITE=Lax` |
| 403 CSRF en logout | Verificar que `logout()` en frontend usa `skipAuthRedirect: true` |
| Bucle 401 `/me` | Ya corregido: `me()` usa `skipAuthRedirect: true` + flag `authChecked` en `useAuth` |
| Rol `undefined` en header | Backend debe devolver `rol` y `rol_nombre` en `UsuarioOut` (ya corregido en `schemas.py` + properties en `models.py`) |
| Frontend no ve cambios | `npm run build` → limpia cache; `npm run dev` reinicia HMR |

---

## 📌 Notas Finales

- **Base de datos**: La base `exoma` se crea una vez; migraciones y seeds son idempotentes.
- **Seed**: `cargar_seed` solo corre sobre una base local vacía (no es idempotente: para volver a cargarlo, recreá la base y corré `migrate`).
- **Cookies CSRF/Session**: El proxy Vite (`/api` → `localhost:8000`) mantiene cookies `SameSite=Lax` cross-origin (5173 ↔ 8000).
- **Roles en frontend**: El guard `RequireAuth` usa `user.rol` (valor técnico: `medico`, `paciente`, `administrativo`, etc.) para validar permisos.

---

> **Última actualización**: 17/11/2026 — Proyecto Exoma, Fase 4 completada (frontend base + auth + logout).