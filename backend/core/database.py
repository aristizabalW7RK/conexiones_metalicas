import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import NullPool

from backend.core.config import settings


def normalizar_url(url: str) -> str:
    # SQLAlchemy 2 no acepta el esquema "postgres://" que algunos proveedores entregan.
    if url.startswith("postgres://"):
        return "postgresql://" + url.removeprefix("postgres://")
    return url


_engine_kwargs: dict = {"pool_pre_ping": True}
if os.getenv("VERCEL"):
    # En funciones serverless cada instancia vive poco: sin pool propio, y el pooler
    # de Supabase (modo transacción) se encarga de reutilizar conexiones.
    _engine_kwargs = {"poolclass": NullPool}

engine = create_engine(normalizar_url(settings.DATABASE_URL), **_engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
