import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.deps import get_current_user
from backend.core.security import hash_password, verify_password, create_access_token, decode_email_token
from backend.core.config import settings
from backend.core.rate_limiter import rate_limit_login, rate_limit_registro, rate_limit_reenvio
from backend.models.models import Usuario
from backend.schemas.schemas import UsuarioCreate, UsuarioOut, LoginSchema, VerificarEmailSchema, ReenviarVerificacionSchema
from backend.services.email_service import enviar_confirmacion_email

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Autenticación"])


def _set_token_cookie(response: Response, token: str):
    response.set_cookie(
        key=settings.COOKIE_SESION,
        value=token,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",  # frontend y API comparten dominio en Vercel
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )


def _iniciar_sesion(response: Response, usuario: Usuario):
    token = create_access_token({
        "sub": str(usuario.id),
        "nombre": usuario.nombre,
        "email": usuario.email,
        "es_admin": usuario.es_admin,
    })
    _set_token_cookie(response, token)


@router.post("/registro", response_model=UsuarioOut, status_code=201)
def registrar_usuario(datos: UsuarioCreate, db: Session = Depends(get_db), _=Depends(rate_limit_registro)):
    email = datos.email.lower().strip()
    if db.query(Usuario).filter(func.lower(Usuario.email) == email).first():
        raise HTTPException(status_code=400, detail="El email ya está registrado")
    usuario = Usuario(
        nombre=datos.nombre,
        telefono=datos.telefono,
        email=email,
        password_hash=hash_password(datos.password),
        fecha_nacimiento=datos.fecha_nacimiento,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    enviar_confirmacion_email(usuario)  # si falla, el usuario puede pedir que se reenvíe
    return usuario


@router.post("/login", response_model=UsuarioOut)
def login(datos: LoginSchema, response: Response, db: Session = Depends(get_db), _=Depends(rate_limit_login)):
    usuario = db.query(Usuario).filter(func.lower(Usuario.email) == func.lower(datos.email)).first()
    if not usuario:
        logger.warning(f"Login fallido: email no registrado — {datos.email}")
        raise HTTPException(status_code=401, detail="Credenciales inválidas")
    if not verify_password(datos.password, usuario.password_hash):
        logger.warning(f"Login fallido: contraseña incorrecta — {datos.email}")
        raise HTTPException(status_code=401, detail="Credenciales inválidas")
    if not usuario.es_admin and not usuario.email_verificado:
        raise HTTPException(
            status_code=403,
            detail="Debes confirmar tu correo antes de ingresar. Revisa tu bandeja de entrada (y la carpeta de spam).",
        )
    logger.info(f"Login exitoso: {datos.email}")
    _iniciar_sesion(response, usuario)
    return usuario


@router.post("/verificar-email", response_model=UsuarioOut)
def verificar_email(datos: VerificarEmailSchema, response: Response, db: Session = Depends(get_db)):
    """Confirma el correo con el token del enlace enviado y deja la sesión iniciada."""
    payload = decode_email_token(datos.token)
    if payload is None:
        raise HTTPException(status_code=400, detail="El enlace no es válido o ya venció. Pide uno nuevo.")
    usuario = db.query(Usuario).filter(Usuario.id == int(payload["sub"])).first()
    if not usuario or usuario.email.lower() != str(payload.get("email", "")).lower():
        raise HTTPException(status_code=400, detail="El enlace no es válido o ya venció. Pide uno nuevo.")
    if not usuario.email_verificado:
        usuario.email_verificado = True
        usuario.email_verificado_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(usuario)
        logger.info("Correo confirmado: %s", usuario.email)
    _iniciar_sesion(response, usuario)
    return usuario


@router.post("/reenviar-verificacion")
def reenviar_verificacion(
    datos: ReenviarVerificacionSchema, db: Session = Depends(get_db), _=Depends(rate_limit_reenvio)
):
    # Siempre la misma respuesta, para no revelar qué correos están registrados.
    usuario = db.query(Usuario).filter(func.lower(Usuario.email) == datos.email.lower().strip()).first()
    if usuario and not usuario.email_verificado:
        enviar_confirmacion_email(usuario)
    return {"mensaje": "Si el correo está registrado y sin confirmar, te enviamos un nuevo enlace."}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(settings.COOKIE_SESION, path="/")
    return {"mensaje": "Sesión cerrada"}


@router.get("/me", response_model=UsuarioOut)
def obtener_perfil(usuario: Usuario = Depends(get_current_user)):
    return usuario
