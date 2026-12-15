from typing import Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    COOKIE_SESION: str = "sesion_token"
    DEBUG: bool = False

    # Orígenes extra permitidos por CORS, separados por comas. En producción el frontend
    # y la API comparten dominio en Vercel, así que normalmente no hace falta ninguno.
    CORS_ORIGINS: str = "http://localhost:4200"

    # Imágenes: si SUPABASE_URL y SUPABASE_SERVICE_KEY están definidas se guardan en
    # Supabase Storage; si no, en disco local (UPLOAD_DIR), útil para desarrollo y tests.
    SUPABASE_URL: Optional[str] = None
    SUPABASE_SERVICE_KEY: Optional[str] = None
    SUPABASE_BUCKET: str = "imagenes"
    UPLOAD_DIR: str = "uploads_local"
    MAX_UPLOAD_MB: int = 8

    # Solo los usa el seed (python -m backend.services.seed), nunca la API.
    ADMIN_EMAIL: Optional[str] = None
    ADMIN_PASSWORD: Optional[str] = None

    model_config = {"env_file": ".env", "extra": "ignore"}

    @field_validator("SUPABASE_URL")
    @classmethod
    def solo_dominio_supabase(cls, v: Optional[str]) -> Optional[str]:
        # Supabase muestra la URL como https://xxx.supabase.co/rest/v1/ en "Data API";
        # nos quedamos solo con el dominio para construir las rutas de Storage.
        if not v:
            return v
        v = v.strip().rstrip("/")
        for sufijo in ("/rest/v1", "/storage/v1"):
            if v.endswith(sufijo):
                v = v[: -len(sufijo)]
        return v

    @property
    def usa_supabase_storage(self) -> bool:
        return bool(self.SUPABASE_URL and self.SUPABASE_SERVICE_KEY)

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
