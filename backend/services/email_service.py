"""Envío de correos por SMTP.

Si SMTP_HOST no está configurado (desarrollo, tests), el correo no se envía:
se escribe en el log, incluido el enlace, para poder probar el flujo completo.
"""
import html
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, parseaddr

from backend.core.config import settings
from backend.core.security import create_email_token
from backend.models.models import Usuario

logger = logging.getLogger(__name__)

NOMBRE_MARCA = "Conexiones Metálicas"


def enviar_correo(destinatario: str, asunto: str, texto: str, html_cuerpo: str) -> bool:
    """Envía un correo. Devuelve False si no se pudo (nunca lanza excepción)."""
    if not settings.usa_smtp:
        logger.warning("SMTP no configurado. Correo NO enviado a %s | %s\n%s", destinatario, asunto, texto)
        return False

    remitente = settings.EMAIL_FROM or settings.SMTP_USER
    nombre, direccion = parseaddr(remitente)
    msg = EmailMessage()
    msg["Subject"] = asunto
    msg["From"] = formataddr((nombre or NOMBRE_MARCA, direccion))
    msg["To"] = destinatario
    msg.set_content(texto)
    msg.add_alternative(html_cuerpo, subtype="html")

    try:
        contexto = ssl.create_default_context()
        if settings.SMTP_PORT == 465:
            servidor = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, context=contexto, timeout=15)
        else:
            servidor = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15)
            servidor.starttls(context=contexto)
        with servidor:
            if settings.SMTP_USER:
                servidor.login(settings.SMTP_USER, settings.SMTP_PASSWORD or "")
            servidor.send_message(msg)
        logger.info("Correo enviado a %s: %s", destinatario, asunto)
        return True
    except Exception as e:  # noqa: BLE001
        logger.error("No se pudo enviar el correo a %s: %s", destinatario, e)
        return False


def _plantilla(titulo: str, parrafos: list[str], boton_texto: str, boton_url: str, nota: str) -> str:
    logo = f"{settings.url_frontend}/logos/logo-email.png"
    cuerpo = "".join(
        f'<p style="margin:0 0 16px;font-size:16px;line-height:1.5;color:#3d4555;">{p}</p>' for p in parrafos
    )
    return f"""<!DOCTYPE html>
<html lang="es"><body style="margin:0;padding:0;background:#f3f5f8;font-family:Arial,Helvetica,sans-serif;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f5f8;padding:24px 12px;">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border-radius:8px;overflow:hidden;">
  <tr><td style="background:#141a26;padding:20px 24px;" align="center">
    <img src="{logo}" alt="{NOMBRE_MARCA}" width="240" style="display:block;border:0;max-width:240px;height:auto;">
  </td></tr>
  <tr><td style="height:4px;background:#2f649c;font-size:0;line-height:0;">&nbsp;</td></tr>
  <tr><td style="padding:32px 28px 8px;">
    <h1 style="margin:0 0 16px;font-size:22px;color:#141a26;">{titulo}</h1>
    {cuerpo}
    <table role="presentation" cellpadding="0" cellspacing="0" style="margin:24px 0;"><tr><td style="background:#b71a1e;border-radius:4px;">
      <a href="{boton_url}" style="display:inline-block;padding:14px 28px;font-size:16px;font-weight:bold;color:#ffffff;text-decoration:none;">{boton_texto}</a>
    </td></tr></table>
    <p style="margin:0 0 8px;font-size:13px;color:#6b7485;">Si el botón no funciona, copia este enlace en tu navegador:</p>
    <p style="margin:0 0 24px;font-size:13px;word-break:break-all;"><a href="{boton_url}" style="color:#2f649c;">{boton_url}</a></p>
    <p style="margin:0 0 24px;font-size:13px;color:#6b7485;">{nota}</p>
  </td></tr>
  <tr><td style="background:#f3f5f8;padding:16px 28px;font-size:12px;color:#6b7485;" align="center">
    {NOMBRE_MARCA} · Soldaduras, construcciones y ampliaciones metálicas
  </td></tr>
</table>
</td></tr></table>
</body></html>"""


def enviar_confirmacion_email(usuario: Usuario) -> bool:
    token = create_email_token(usuario.id, usuario.email)
    enlace = f"{settings.url_frontend}/verificar-email?token={token}"
    nombre = html.escape(usuario.nombre.split()[0] if usuario.nombre else "")
    horas = settings.EMAIL_TOKEN_EXPIRE_HOURS
    asunto = f"Confirma tu correo — {NOMBRE_MARCA}"
    texto = (
        f"Hola {nombre},\n\n"
        f"Gracias por registrarte en {NOMBRE_MARCA}. Confirma tu correo abriendo este enlace:\n\n"
        f"{enlace}\n\n"
        f"El enlace vence en {horas} horas. Si no creaste esta cuenta, ignora este mensaje."
    )
    cuerpo = _plantilla(
        titulo=f"¡Hola {nombre}!",
        parrafos=[
            f"Gracias por registrarte en <strong>{NOMBRE_MARCA}</strong>.",
            "Confirma tu correo para activar tu cuenta y poder solicitar cotizaciones.",
        ],
        boton_texto="Confirmar mi correo",
        boton_url=enlace,
        nota=f"El enlace vence en {horas} horas. Si no creaste esta cuenta, ignora este mensaje.",
    )
    return enviar_correo(usuario.email, asunto, texto, cuerpo)
