# Conexiones Metálicas

Plataforma web para **Conexiones Metálicas** (antes SoldArte Metal) — empresa de herrería de obra y artística ubicada en Armenia, Quindío, Colombia.

| Capa | Tecnología |
|------|------------|
| Frontend | Angular 22 (standalone components, Signals, Vitest) |
| API | Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2 |
| Base de datos | PostgreSQL — Docker en local, **Supabase** en producción |
| Imágenes | **Supabase Storage** en producción, disco local en desarrollo |
| Migraciones | Alembic |
| Autenticación | JWT en cookie httpOnly + bcrypt |
| Deploy | **Vercel**: frontend estático + API como función de Python, mismo dominio |

---

## Desarrollo local

Requisitos: Python 3.12+, Node.js 22+, Docker.

```bash
# Backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env              # y rellena SECRET_KEY, ADMIN_EMAIL, ADMIN_PASSWORD
docker compose up -d              # PostgreSQL local
alembic upgrade head              # crea las tablas
python -m backend.services.seed   # admin + categorías + obras de ejemplo
uvicorn main:app --reload         # API en http://localhost:8000 (docs: /api/docs)

# Frontend (otra terminal)
cd frontend
npm install
npm start                         # http://localhost:4200 — /api se redirige a :8000
```

El frontend siempre llama a `/api/...` en su mismo dominio: en local lo resuelve el
proxy de `ng serve` (`proxy.conf.json`) y en producción las rewrites de `vercel.json`.

---

## Base de datos

- **Esquema:** solo con Alembic. La API no crea ni modifica tablas al arrancar.
  ```bash
  alembic revision --autogenerate -m "descripcion"   # tras cambiar models.py
  alembic upgrade head                               # aplicar
  alembic check                                      # verificar que no falta ninguna migración
  ```
- **Datos iniciales:** `python -m backend.services.seed`. Es idempotente; crea el primer
  administrador (con `ADMIN_EMAIL` / `ADMIN_PASSWORD`) solo si no existe ninguno, y sube las
  fotos de ejemplo de `uploads_data/` al almacenamiento configurado.

Ambos comandos actúan sobre la base de `DATABASE_URL` del `.env`. Para producción se ejecutan
una vez desde tu equipo apuntando a Supabase (ver Deploy).

---

## Tests

```bash
python -m pytest backend/tests/ -v          # backend (SQLite en memoria, nunca toca otra base)
cd frontend && npx ng test --watch=false
```

El CI además aplica las migraciones en PostgreSQL y ejecuta `alembic check`.

---

## API — Endpoints principales

### Autenticación
| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| POST | `/api/auth/registro` | — | Registrar usuario |
| POST | `/api/auth/login` | — | Login → cookie de sesión (JWT httpOnly) |
| POST | `/api/auth/logout` | — | Cerrar sesión |
| GET | `/api/auth/me` | Sesión | Perfil del usuario |
| POST | `/api/auth/verificar-email` | — | Confirma el correo con el token del enlace e inicia sesión |
| POST | `/api/auth/reenviar-verificacion` | — | Reenvía el enlace de confirmación |

### Portafolio
| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| GET | `/api/portafolio/categorias` | — | Listar categorías |
| POST | `/api/portafolio/categorias` | Admin | Crear categoría |
| GET | `/api/portafolio/obras` | — | Listar obras (`?categoria_id=&destacado=`) |
| POST | `/api/portafolio/obras` | Admin | Crear obra |
| PUT | `/api/portafolio/obras/{id}` | Admin | Actualizar obra |
| DELETE | `/api/portafolio/obras/{id}` | Admin | Eliminar obra |
| POST | `/api/portafolio/obras/{id}/imagenes` | Admin | Subir imagen de obra |

### Productos
| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| GET | `/api/productos` | — | Listar productos (`?solo_disponibles=`) |
| POST | `/api/productos` | Admin | Crear producto |
| PUT | `/api/productos/{id}` | Admin | Actualizar producto |
| DELETE | `/api/productos/{id}` | Admin | Eliminar producto |
| POST | `/api/productos/{id}/imagenes` | Admin | Subir imagen de producto |

### Cotizaciones
| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| POST | `/api/cotizaciones` | Sesión con correo confirmado | Crear cotización (nombre y email salen de la cuenta) |
| GET | `/api/cotizaciones` | Admin | Listar (`?estado=`) |
| PATCH | `/api/cotizaciones/{id}/estado` | Admin | Cambiar estado |

### Favoritos
| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| POST | `/api/usuarios/{id}/favoritos/{id}` | Bearer | Agregar favorito |
| GET | `/api/usuarios/{id}/favoritos` | Bearer | Listar favoritos |
| DELETE | `/api/usuarios/{id}/favoritos/{id}` | Bearer | Eliminar favorito |

---

## Variables de entorno

| Variable | Dónde | Descripción |
|----------|-------|-------------|
| `DATABASE_URL` | local + Vercel | PostgreSQL. En Vercel: *Transaction pooler* de Supabase (puerto 6543) |
| `SECRET_KEY` | local + Vercel | Clave para firmar los JWT (64 caracteres hex) |
| `DEBUG` | local | `True` en local. En producción se omite (por defecto `False`) |
| `SUPABASE_URL` | Vercel (+ local para el seed) | URL del proyecto Supabase |
| `SUPABASE_SERVICE_KEY` | Vercel (+ local para el seed) | Clave secreta (service role) de Supabase. Nunca en el frontend |
| `SUPABASE_BUCKET` | opcional | Bucket público de imágenes (por defecto `imagenes`) |
| `MAX_UPLOAD_MB` | opcional | Tamaño máximo de imagen (por defecto 8) |
| `CORS_ORIGINS` | opcional | Orígenes extra separados por comas (por defecto `http://localhost:4200`) |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` | Vercel (+ local opcional) | Servidor de correo para confirmar cuentas (p. ej. Gmail con contraseña de aplicación). Sin `SMTP_HOST`, el enlace se escribe en el log |
| `EMAIL_FROM` | Vercel | Remitente, p. ej. `Conexiones Metálicas <correo@gmail.com>` |
| `FRONTEND_URL` | opcional | URL pública para los enlaces de los correos. En Vercel se deduce del dominio de producción |
| `MAX_COTIZACIONES_POR_DIA` | opcional | Límite de cotizaciones por cuenta en 24 h (por defecto 5) |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | solo local | Para que el seed cree el primer administrador |

---

## Deploy

1. **Supabase:** crear el proyecto y un bucket **público** `imagenes`.
2. **Esquema y datos**, desde tu equipo, con el `.env` apuntando al *Session pooler* de Supabase
   y con `SUPABASE_URL` / `SUPABASE_SERVICE_KEY` definidas:
   ```bash
   alembic upgrade head
   python -m backend.services.seed
   ```
3. **Vercel:** el proyecto usa la raíz del repo (*Root Directory* vacío). `vercel.json` compila
   Angular, publica `api/index.py` como función de Python y enruta `/api/*` hacia ella.
   Variables: `DATABASE_URL`, `SECRET_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`.
