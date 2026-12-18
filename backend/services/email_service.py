"""Envío de correos por SMTP.

Si SMTP_HOST no está configurado (desarrollo, tests), el correo no se envía:
se escribe en el log, incluido el enlace, para poder probar el flujo completo.
"""
import html
import logging
import smtplib
import ssl
from email.message import EmailMessage
from decimal import Decimal
from email.utils import formataddr, parseaddr
from urllib.parse import quote

from backend.core.config import settings
from backend.core.security import RESTABLECER_EXPIRA_MINUTOS, create_email_token, create_reset_token
from backend.models.models import Cotizacion, Pedido, Usuario

logger = logging.getLogger(__name__)

NOMBRE_MARCA = "Conexiones Metálicas"


def enviar_correo(
    destinatario: str, asunto: str, texto: str, html_cuerpo: str, responder_a: str | None = None
) -> bool:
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
    if responder_a:
        msg["Reply-To"] = responder_a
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


def _plantilla(
    titulo: str, parrafos: list[str], boton_texto: str, boton_url: str, nota: str, extra_html: str = ""
) -> str:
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
    {extra_html}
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



def enviar_restablecer_password(usuario: Usuario) -> bool:
    token = create_reset_token(usuario.id, usuario.password_hash)
    enlace = f"{settings.url_frontend}/restablecer-password?token={token}"
    nombre = _primer_nombre(usuario.nombre)
    minutos = RESTABLECER_EXPIRA_MINUTOS
    asunto = f"Crea una contraseña nueva — {NOMBRE_MARCA}"
    texto = (
        f"Hola {nombre},\n\n"
        "Recibimos una solicitud para cambiar la contraseña de tu cuenta. Crea una nueva con este enlace:\n\n"
        f"{enlace}\n\n"
        f"El enlace vence en {minutos} minutos y sirve una sola vez. "
        "Si no lo pediste, ignora este mensaje: tu contraseña no cambia."
    )
    cuerpo = _plantilla(
        titulo=f"Hola {html.escape(nombre)}",
        parrafos=[
            "Recibimos una solicitud para cambiar la contraseña de tu cuenta.",
            "Haz clic en el botón para crear una nueva.",
        ],
        boton_texto="Crear contraseña nueva",
        boton_url=enlace,
        nota=f"El enlace vence en {minutos} minutos y sirve una sola vez. "
             "Si no lo pediste, ignora este mensaje: tu contraseña no cambia.",
    )
    return enviar_correo(usuario.email, asunto, texto, cuerpo)

# --- Cotizaciones ---

def enlace_whatsapp(telefono: str, mensaje: str = "") -> str:
    """wa.me con el número en formato internacional sin '+' y un mensaje opcional."""
    numero = "".join(c for c in telefono if c.isdigit())
    return f"https://wa.me/{numero}" + (f"?text={quote(mensaje)}" if mensaje else "")


def _tabla_cotizacion(c: Cotizacion, incluir_contacto: bool) -> str:
    filas = []
    if incluir_contacto:
        filas += [("Cliente", c.nombre_cliente), ("Correo", c.email), ("Teléfono", c.telefono)]
    filas.append(("Trabajo", c.tipo_trabajo))
    if c.direccion:
        filas.append(("Dirección", c.direccion))
    filas.append(("Descripción", c.descripcion))
    celdas = "".join(
        f'<tr><td style="padding:8px 12px 8px 0;font-size:14px;color:#6b7485;vertical-align:top;white-space:nowrap;">{k}</td>'
        f'<td style="padding:8px 0;font-size:14px;color:#141a26;white-space:pre-line;">{html.escape(v)}</td></tr>'
        for k, v in filas
    )
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" width="100%" '
        'style="margin:0 0 8px;border-top:1px solid #e3e6eb;border-bottom:1px solid #e3e6eb;">'
        f"{celdas}</table>"
    )


def _texto_cotizacion(c: Cotizacion, incluir_contacto: bool) -> str:
    lineas = []
    if incluir_contacto:
        lineas += [f"Cliente: {c.nombre_cliente}", f"Correo: {c.email}", f"Teléfono: {c.telefono}"]
    lineas.append(f"Trabajo: {c.tipo_trabajo}")
    if c.direccion:
        lineas.append(f"Dirección: {c.direccion}")
    lineas.append(f"Descripción:\n{c.descripcion}")
    return "\n".join(lineas)


def _primer_nombre(nombre: str) -> str:
    return nombre.split()[0] if nombre and nombre.split() else ""


def enviar_aviso_cotizacion_admin(c: Cotizacion, destinatarios: list[str]) -> None:
    """Avisa a los administradores que llegó una cotización. Responder al correo le escribe al cliente."""
    panel = f"{settings.url_frontend}/admin/cotizaciones"
    whatsapp = enlace_whatsapp(
        c.telefono,
        f"Hola {_primer_nombre(c.nombre_cliente)}, te escribimos de {NOMBRE_MARCA} "
        f"por tu solicitud de cotización de {c.tipo_trabajo}.",
    )
    asunto = f"Nueva cotización #{c.id}: {c.tipo_trabajo} — {c.nombre_cliente}"
    texto = (
        f"Llegó una nueva solicitud de cotización (#{c.id}).\n\n"
        f"{_texto_cotizacion(c, incluir_contacto=True)}\n\n"
        f"Escribirle por WhatsApp: {whatsapp}\n"
        f"Ver en el panel: {panel}\n\n"
        "Si respondes este correo, la respuesta le llega al cliente."
    )
    extra = (
        _tabla_cotizacion(c, incluir_contacto=True)
        + f'<p style="margin:16px 0 0;font-size:15px;"><a href="{whatsapp}" '
        'style="color:#1f8a4c;font-weight:bold;text-decoration:none;">Escribirle por WhatsApp →</a></p>'
    )
    cuerpo = _plantilla(
        titulo=f"Nueva cotización #{c.id}",
        parrafos=[f"<strong>{html.escape(c.nombre_cliente)}</strong> solicitó una cotización de "
                  f"<strong>{html.escape(c.tipo_trabajo)}</strong>."],
        boton_texto="Ver en el panel",
        boton_url=panel,
        nota="Si respondes este correo, la respuesta le llega directamente al cliente.",
        extra_html=extra,
    )
    for destinatario in destinatarios:
        enviar_correo(destinatario, asunto, texto, cuerpo, responder_a=c.email)


def enviar_confirmacion_cotizacion(c: Cotizacion) -> bool:
    """Le confirma al cliente que recibimos su solicitud."""
    enlace = f"{settings.url_frontend}/mis-cotizaciones"
    nombre = html.escape(_primer_nombre(c.nombre_cliente))
    asunto = f"Recibimos tu solicitud #{c.id} — {NOMBRE_MARCA}"
    texto = (
        f"Hola {_primer_nombre(c.nombre_cliente)},\n\n"
        f"Recibimos tu solicitud de cotización #{c.id}. Te contactaremos pronto al {c.telefono} o a este correo.\n\n"
        f"{_texto_cotizacion(c, incluir_contacto=False)}\n\n"
        f"Puedes ver el estado de tus solicitudes aquí: {enlace}"
    )
    cuerpo = _plantilla(
        titulo=f"¡Gracias, {nombre}!",
        parrafos=[
            f"Recibimos tu solicitud de cotización <strong>#{c.id}</strong>.",
            f"Te contactaremos pronto al <strong>{html.escape(c.telefono)}</strong> o a este correo.",
        ],
        boton_texto="Ver mis cotizaciones",
        boton_url=enlace,
        nota="Si no hiciste esta solicitud, ignora este mensaje o respóndelo para avisarnos.",
        extra_html=_tabla_cotizacion(c, incluir_contacto=False),
    )
    return enviar_correo(c.email, asunto, texto, cuerpo)


# --- Pedidos ---

ENTREGAS = {"domicilio": "Envío a domicilio", "recoger": "Recoger en el taller"}


def formatear_pesos(valor: Decimal) -> str:
    """1250000 -> $1.250.000 (pesos colombianos, sin decimales)."""
    return "$" + f"{int(round(valor)):,}".replace(",", ".")


def _tabla_items(p: Pedido) -> str:
    filas = "".join(
        f'<tr><td style="padding:8px 8px 8px 0;font-size:14px;color:#141a26;">{html.escape(i.nombre)}'
        + (f'<br><span style="font-size:12px;color:#6b7485;">Ref: {html.escape(i.referencia)}</span>' if i.referencia else "")
        + f'</td><td style="padding:8px;font-size:14px;color:#3d4555;text-align:center;white-space:nowrap;">× {i.cantidad}</td>'
        f'<td style="padding:8px 0 8px 8px;font-size:14px;color:#141a26;text-align:right;white-space:nowrap;">'
        f"{formatear_pesos(i.precio_unitario * i.cantidad)}</td></tr>"
        for i in p.items
    )
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" width="100%" '
        'style="margin:0 0 8px;border-top:1px solid #e3e6eb;">'
        f"{filas}"
        '<tr><td colspan="2" style="padding:12px 0;border-top:1px solid #e3e6eb;font-size:15px;font-weight:bold;color:#141a26;">Total</td>'
        f'<td style="padding:12px 0;border-top:1px solid #e3e6eb;font-size:15px;font-weight:bold;color:#141a26;text-align:right;white-space:nowrap;">{formatear_pesos(p.total)}</td></tr>'
        "</table>"
    )


def _datos_entrega(p: Pedido, incluir_contacto: bool) -> list[tuple[str, str]]:
    filas = []
    if incluir_contacto:
        filas += [("Cliente", p.nombre_cliente), ("Correo", p.email), ("Teléfono", p.telefono)]
    filas.append(("Entrega", ENTREGAS.get(p.entrega, p.entrega)))
    if p.direccion:
        filas.append(("Dirección", p.direccion))
    if p.notas:
        filas.append(("Notas", p.notas))
    return filas


def _tabla_datos(filas: list[tuple[str, str]]) -> str:
    celdas = "".join(
        f'<tr><td style="padding:6px 12px 6px 0;font-size:14px;color:#6b7485;vertical-align:top;white-space:nowrap;">{k}</td>'
        f'<td style="padding:6px 0;font-size:14px;color:#141a26;white-space:pre-line;">{html.escape(v)}</td></tr>'
        for k, v in filas
    )
    return f'<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="margin:16px 0 8px;">{celdas}</table>'


def _texto_pedido(p: Pedido, incluir_contacto: bool) -> str:
    lineas = [f"- {i.nombre} × {i.cantidad}: {formatear_pesos(i.precio_unitario * i.cantidad)}" for i in p.items]
    lineas.append(f"Total: {formatear_pesos(p.total)}")
    lineas.append("")
    lineas += [f"{k}: {v}" for k, v in _datos_entrega(p, incluir_contacto)]
    return "\n".join(lineas)


def enviar_aviso_pedido_admin(p: Pedido, destinatarios: list[str]) -> None:
    panel = f"{settings.url_frontend}/admin/pedidos"
    whatsapp = enlace_whatsapp(
        p.telefono,
        f"Hola {_primer_nombre(p.nombre_cliente)}, te escribimos de {NOMBRE_MARCA} por tu pedido #{p.id} "
        f"de {formatear_pesos(p.total)}.",
    )
    asunto = f"Nuevo pedido #{p.id}: {formatear_pesos(p.total)} — {p.nombre_cliente}"
    texto = (
        f"Llegó un nuevo pedido (#{p.id}).\n\n{_texto_pedido(p, incluir_contacto=True)}\n\n"
        f"Escribirle por WhatsApp: {whatsapp}\nVer en el panel: {panel}\n\n"
        "Si respondes este correo, la respuesta le llega al cliente."
    )
    extra = (
        _tabla_items(p) + _tabla_datos(_datos_entrega(p, incluir_contacto=True))
        + f'<p style="margin:16px 0 0;font-size:15px;"><a href="{whatsapp}" '
        'style="color:#1f8a4c;font-weight:bold;text-decoration:none;">Escribirle por WhatsApp →</a></p>'
    )
    cuerpo = _plantilla(
        titulo=f"Nuevo pedido #{p.id}",
        parrafos=[f"<strong>{html.escape(p.nombre_cliente)}</strong> hizo un pedido por "
                  f"<strong>{formatear_pesos(p.total)}</strong>. Escríbele para coordinar el pago y la entrega."],
        boton_texto="Ver en el panel",
        boton_url=panel,
        nota="Si respondes este correo, la respuesta le llega directamente al cliente.",
        extra_html=extra,
    )
    for destinatario in destinatarios:
        enviar_correo(destinatario, asunto, texto, cuerpo, responder_a=p.email)


def enviar_confirmacion_pedido(p: Pedido) -> bool:
    enlace = f"{settings.url_frontend}/mis-pedidos"
    nombre = _primer_nombre(p.nombre_cliente)
    asunto = f"Recibimos tu pedido #{p.id} — {NOMBRE_MARCA}"
    texto = (
        f"Hola {nombre},\n\nRecibimos tu pedido #{p.id}. Te escribiremos pronto al {p.telefono} "
        "para coordinar el pago y la entrega.\n\n"
        f"{_texto_pedido(p, incluir_contacto=False)}\n\nPuedes ver tus pedidos aquí: {enlace}"
    )
    cuerpo = _plantilla(
        titulo=f"¡Gracias por tu pedido, {html.escape(nombre)}!",
        parrafos=[
            f"Recibimos tu pedido <strong>#{p.id}</strong>.",
            f"Te escribiremos pronto al <strong>{html.escape(p.telefono)}</strong> para coordinar el pago y la entrega.",
        ],
        boton_texto="Ver mis pedidos",
        boton_url=enlace,
        nota="Si no hiciste este pedido, respóndenos este correo para avisarnos.",
        extra_html=_tabla_items(p) + _tabla_datos(_datos_entrega(p, incluir_contacto=False)),
    )
    return enviar_correo(p.email, asunto, texto, cuerpo)
