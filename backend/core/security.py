import hashlib
import hmac
from datetime import datetime, timedelta, timezone
import bcrypt as _bcrypt
import jwt
from backend.core.config import settings


def hash_password(password: str) -> str:
    return _bcrypt.hashpw(password.encode(), _bcrypt.gensalt()).decode()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return _bcrypt.checkpw(plain_password.encode(), hashed_password.encode())

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.InvalidTokenError:
        return None


# --- Tokens de confirmación de correo ---
# Firmados con la misma clave pero con un "proposito" distinto: un token de sesión
# no sirve para confirmar un correo, ni al revés (ver deps.get_current_user).
PROPOSITO_VERIFICAR_EMAIL = "verificar_email"


def create_email_token(usuario_id: int, email: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.EMAIL_TOKEN_EXPIRE_HOURS)
    return jwt.encode(
        {"sub": str(usuario_id), "email": email, "proposito": PROPOSITO_VERIFICAR_EMAIL, "exp": expire},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def decode_email_token(token: str) -> dict | None:
    payload = decode_token(token)
    if not payload or payload.get("proposito") != PROPOSITO_VERIFICAR_EMAIL:
        return None
    return payload



# --- Huella de la contraseña ---
# Va dentro de los tokens de sesión y de restablecimiento. Si la contraseña cambia,
# la huella cambia: las sesiones viejas dejan de valer y el enlace de recuperación
# solo sirve una vez. No revela nada del hash (HMAC con la clave del servidor).
def huella_password(password_hash: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), password_hash.encode(), hashlib.sha256).hexdigest()[:16]


PROPOSITO_RESTABLECER = "restablecer_password"
RESTABLECER_EXPIRA_MINUTOS = 60


def create_reset_token(usuario_id: int, password_hash: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=RESTABLECER_EXPIRA_MINUTOS)
    return jwt.encode(
        {"sub": str(usuario_id), "pv": huella_password(password_hash), "proposito": PROPOSITO_RESTABLECER, "exp": expire},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def decode_reset_token(token: str) -> dict | None:
    payload = decode_token(token)
    if not payload or payload.get("proposito") != PROPOSITO_RESTABLECER:
        return None
    return payload
