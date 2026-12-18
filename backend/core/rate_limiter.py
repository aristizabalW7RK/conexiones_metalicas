import time
from collections import defaultdict
from fastapi import HTTPException, Request
from backend.core.config import settings


def obtener_ip_cliente(request: Request) -> str:
    """IP real del cliente detrás del proxy de Railway.

    Se usa la última entrada de X-Forwarded-For porque es la que añade el proxy;
    las anteriores las puede inventar el propio cliente."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        ip = forwarded.split(",")[-1].strip()
        if ip:
            return ip
    return request.client.host if request.client else "unknown"


class RateLimiter:
    def __init__(self, max_requests: int = 5, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._attempts: dict[str, list[float]] = defaultdict(list)

    def __call__(self, request: Request):
        if settings.DEBUG:
            return
        key = obtener_ip_cliente(request)
        now = time.time()
        window_start = now - self.window_seconds
        self._attempts[key] = [t for t in self._attempts[key] if t > window_start]
        if len(self._attempts[key]) >= self.max_requests:
            raise HTTPException(
                status_code=429,
                detail=f"Demasiados intentos. Intenta de nuevo en {max(1, self.window_seconds // 60)} minuto(s).",
            )
        self._attempts[key].append(now)


rate_limit_login = RateLimiter(max_requests=5, window_seconds=60)
# Registro y reenvío mandan correos: se limitan para que nadie use la web para
# llenar de correos la bandeja de otra persona.
rate_limit_registro = RateLimiter(max_requests=5, window_seconds=3600)
rate_limit_reenvio = RateLimiter(max_requests=3, window_seconds=600)
rate_limit_olvide = RateLimiter(max_requests=3, window_seconds=600)
# Cambiar la contraseña pide la actual: se limita para que no sirva para adivinarla
rate_limit_cambio_password = RateLimiter(max_requests=5, window_seconds=600)
