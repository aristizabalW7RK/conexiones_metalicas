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

    # Correo (confirmación de cuentas). Cualquier servidor SMTP: Gmail con
    # "contraseña de aplicación", Brevo, etc. Sin SMTP_HOST los correos no se envían
    # y el enlace se escribe en el log de la API (útil en desarrollo).
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAIL_FROM: Optional[str] = None  # ej: "Conexiones Metálicas <correo@gmail.com>"
    EMAIL_TOKEN_EXPIRE_HOURS: int = 24

    # URL pública de la web, para los enlaces de los correos. En Vercel, si no se
    # define, se usa el dominio de producción que Vercel informa.
    FRONTEND_URL: Optional[str] = None
    VERCEL_PROJECT_PRODUCTION_URL: Optional[str] = None

    MAX_COTIZACIONES_POR_DIA: int = 5
    MAX_PEDIDOS_POR_DIA: int = 10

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
    def usa_smtp(self) -> bool:
        return bool(self.SMTP_HOST)

    @property
    def url_frontend(self) -> str:
        if self.FRONTEND_URL:
            return self.FRONTEND_URL.rstrip("/")
        if self.VERCEL_PROJECT_PRODUCTION_URL:
            return f"https://{self.VERCEL_PROJECT_PRODUCTION_URL}"
        return "http://localhost:4200"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
