import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api.routes import auth, cotizaciones, pedidos, portafolio, productos
from backend.core.config import settings

# El esquema lo gestiona Alembic (alembic upgrade head) y los datos iniciales el seed
# (python -m backend.services.seed). La API no modifica la base al arrancar.

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Conexiones Metálicas API",
    description="Backend para la plataforma web de Conexiones Metálicas — herrería de obra y artística",
    version="1.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

if os.getenv("VERCEL") and not settings.usa_supabase_storage:
    raise RuntimeError("En Vercel hay que definir SUPABASE_URL y SUPABASE_SERVICE_KEY (el disco es de solo lectura)")

if not settings.usa_supabase_storage:
    # Solo en desarrollo/tests: las imágenes se sirven desde disco local.
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth.router, prefix="/api")
app.include_router(portafolio.router, prefix="/api")
app.include_router(productos.router, prefix="/api")
app.include_router(cotizaciones.router, prefix="/api")
app.include_router(pedidos.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"estado": "ok"}
