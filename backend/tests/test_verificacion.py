from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

import jwt
import pytest

from backend.core.config import settings
from backend.core.security import create_access_token, create_email_token

PASSWORD = "Clave123!"


@pytest.fixture
def correos(monkeypatch):
    """Captura los correos en lugar de enviarlos."""
    enviados = []
    monkeypatch.setattr(
        "backend.services.email_service.enviar_correo",
        lambda destinatario, asunto, texto, html: enviados.append(
            {"para": destinatario, "asunto": asunto, "texto": texto, "html": html}
        ) or True,
    )
    return enviados


def _token_del_correo(correo) -> str:
    enlace = next(linea for linea in correo["texto"].splitlines() if "/verificar-email?token=" in linea)
    return parse_qs(urlparse(enlace.strip()).query)["token"][0]


def _registrar(client, email="cliente@example.com"):
    return client.post("/api/auth/registro", json={"nombre": "Ana María", "email": email, "password": PASSWORD})


class TestConfirmacionDeCorreo:
    def test_registro_envia_correo_con_enlace(self, client, correos):
        resp = _registrar(client)
        assert resp.status_code == 201
        assert resp.json()["email_verificado"] is False
        assert len(correos) == 1
        assert correos[0]["para"] == "cliente@example.com"
        assert f"{settings.url_frontend}/verificar-email?token=" in correos[0]["texto"]
        assert "Ana" in correos[0]["html"]

    def test_sin_confirmar_no_puede_ingresar(self, client, correos):
        _registrar(client)
        resp = client.post("/api/auth/login", json={"email": "cliente@example.com", "password": PASSWORD})
        assert resp.status_code == 403
        assert "confirmar tu correo" in resp.json()["detail"]

    def test_confirmar_activa_la_cuenta_e_inicia_sesion(self, client, correos):
        _registrar(client)
        client.cookies.clear()
        resp = client.post("/api/auth/verificar-email", json={"token": _token_del_correo(correos[0])})
        assert resp.status_code == 200
        assert resp.json()["email_verificado"] is True
        assert settings.COOKIE_SESION in resp.cookies
        assert client.get("/api/auth/me").json()["email"] == "cliente@example.com"
        login = client.post("/api/auth/login", json={"email": "cliente@example.com", "password": PASSWORD})
        assert login.status_code == 200

    def test_confirmar_dos_veces_no_falla(self, client, correos):
        _registrar(client)
        token = _token_del_correo(correos[0])
        assert client.post("/api/auth/verificar-email", json={"token": token}).status_code == 200
        assert client.post("/api/auth/verificar-email", json={"token": token}).status_code == 200

    def test_enlace_invalido_o_vencido(self, client, correos):
        user = _registrar(client).json()
        vencido = jwt.encode(
            {"sub": str(user["id"]), "email": user["email"], "proposito": "verificar_email",
             "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
            settings.SECRET_KEY, algorithm=settings.ALGORITHM,
        )
        assert client.post("/api/auth/verificar-email", json={"token": vencido}).status_code == 400
        assert client.post("/api/auth/verificar-email", json={"token": "basura"}).status_code == 400

    def test_token_de_sesion_no_sirve_para_confirmar(self, client, correos):
        user = _registrar(client).json()
        sesion = create_access_token({"sub": str(user["id"])})
        assert client.post("/api/auth/verificar-email", json={"token": sesion}).status_code == 400

    def test_token_de_correo_no_sirve_como_sesion(self, client, correos):
        user = _registrar(client).json()
        client.cookies.clear()
        token = create_email_token(user["id"], user["email"])
        resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 401

    def test_reenviar_manda_nuevo_correo(self, client, correos):
        _registrar(client)
        resp = client.post("/api/auth/reenviar-verificacion", json={"email": "CLIENTE@example.com"})
        assert resp.status_code == 200
        assert len(correos) == 2

    def test_reenviar_no_revela_si_el_correo_existe(self, client, correos):
        _registrar(client)
        existe = client.post("/api/auth/reenviar-verificacion", json={"email": "cliente@example.com"})
        no_existe = client.post("/api/auth/reenviar-verificacion", json={"email": "nadie@example.com"})
        assert existe.json() == no_existe.json()
        assert len(correos) == 2  # registro + reenvío; nada para el que no existe

    def test_reenviar_a_cuenta_ya_confirmada_no_envia(self, client, correos):
        _registrar(client)
        client.post("/api/auth/verificar-email", json={"token": _token_del_correo(correos[0])})
        client.post("/api/auth/reenviar-verificacion", json={"email": "cliente@example.com"})
        assert len(correos) == 1


class TestEnvioSmtp:
    def test_sin_smtp_no_envia_y_no_falla(self, client, monkeypatch, caplog):
        monkeypatch.setattr(settings, "SMTP_HOST", None)
        resp = _registrar(client, "sinsmtp@example.com")
        assert resp.status_code == 201
        assert "verificar-email?token=" in caplog.text

    def test_error_de_smtp_no_impide_el_registro(self, client, monkeypatch):
        monkeypatch.setattr(settings, "SMTP_HOST", "smtp.invalido.local")
        monkeypatch.setattr(settings, "SMTP_PORT", 587)

        def falla(*a, **k):
            raise OSError("sin conexión")
        monkeypatch.setattr("backend.services.email_service.smtplib.SMTP", falla)
        assert _registrar(client, "falla@example.com").status_code == 201
