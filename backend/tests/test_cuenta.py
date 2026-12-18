from urllib.parse import parse_qs, urlparse

import pytest

from backend.core.security import create_access_token

from backend.tests.conftest import _TEST_PASSWORD as PASSWORD
NUEVA = "Nueva456#"


@pytest.fixture
def correos(monkeypatch):
    enviados = []

    def capturar(destinatario, asunto, texto, html, responder_a=None):
        enviados.append({"para": destinatario, "asunto": asunto, "texto": texto, "html": html})
        return True

    monkeypatch.setattr("backend.services.email_service.enviar_correo", capturar)
    return enviados


def _token_restablecer(correo) -> str:
    enlace = next(l for l in correo["texto"].splitlines() if "/restablecer-password?token=" in l)
    return parse_qs(urlparse(enlace.strip()).query)["token"][0]


def _login(client, email, password):
    client.cookies.clear()
    return client.post("/api/auth/login", json={"email": email, "password": password})


class TestEditarPerfil:
    def test_cambia_nombre_y_telefono(self, client, auth_data):
        resp = client.put("/api/auth/me", json={"nombre": "  Ana   Gómez ", "telefono": "300 111 2222"},
                          headers=auth_data["headers"])
        assert resp.status_code == 200
        assert resp.json()["nombre"] == "Ana Gómez"
        assert resp.json()["telefono"] == "+573001112222"
        assert client.get("/api/auth/me", headers=auth_data["headers"]).json()["nombre"] == "Ana Gómez"

    def test_telefono_vacio_lo_borra_y_valida(self, client, auth_data):
        client.put("/api/auth/me", json={"nombre": "Ana", "telefono": "3001112222"}, headers=auth_data["headers"])
        assert client.put("/api/auth/me", json={"nombre": "Ana", "telefono": ""},
                          headers=auth_data["headers"]).json()["telefono"] is None
        assert client.put("/api/auth/me", json={"nombre": "Ana", "telefono": "123"},
                          headers=auth_data["headers"]).status_code == 422
        assert client.put("/api/auth/me", json={"nombre": " ", "telefono": None},
                          headers=auth_data["headers"]).status_code == 422

    def test_no_cambia_email_ni_rol(self, client, auth_data):
        resp = client.put("/api/auth/me", json={"nombre": "Ana", "email": "otro@x.com", "es_admin": True},
                          headers=auth_data["headers"])
        assert resp.json()["email"] == "normal@test.com"
        assert resp.json()["es_admin"] is False

    def test_sin_sesion(self, client):
        client.cookies.clear()
        assert client.put("/api/auth/me", json={"nombre": "Ana"}).status_code == 401


class TestCambiarPassword:
    def test_cambia_y_la_sesion_actual_sigue(self, client, auth_data):
        client.cookies.clear()
        resp = client.post("/api/auth/cambiar-password", json={"password_actual": PASSWORD, "password_nueva": NUEVA},
                           headers=auth_data["headers"])
        assert resp.status_code == 200
        # la respuesta trae una sesión nueva que sí vale
        assert client.get("/api/auth/me").status_code == 200
        assert _login(client, "normal@test.com", PASSWORD).status_code == 401
        assert _login(client, "normal@test.com", NUEVA).status_code == 200

    def test_cierra_las_otras_sesiones(self, client, auth_data):
        vieja = auth_data["headers"]
        client.cookies.clear()
        client.post("/api/auth/cambiar-password", json={"password_actual": PASSWORD, "password_nueva": NUEVA}, headers=vieja)
        client.cookies.clear()
        resp = client.get("/api/auth/me", headers=vieja)
        assert resp.status_code == 401
        assert "cambió la contraseña" in resp.json()["detail"]

    def test_password_actual_incorrecta_o_igual(self, client, auth_data):
        h = auth_data["headers"]
        resp = client.post("/api/auth/cambiar-password", json={"password_actual": "Mala123!", "password_nueva": NUEVA},
                           headers=h)
        assert resp.status_code == 400 and "actual no es correcta" in resp.json()["detail"]
        resp = client.post("/api/auth/cambiar-password", json={"password_actual": PASSWORD, "password_nueva": PASSWORD},
                           headers=h)
        assert resp.status_code == 400 and "distinta" in resp.json()["detail"]
        assert client.post("/api/auth/cambiar-password", json={"password_actual": PASSWORD, "password_nueva": "debil"},
                           headers=h).status_code == 422

    def test_sesiones_viejas_sin_huella_siguen_validas(self, client, auth_data):
        """Las sesiones creadas antes de este cambio no traen huella: no se cierran a la fuerza."""
        token = create_access_token({"sub": str(auth_data["user_id"])})
        client.cookies.clear()
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200


class TestRecuperarPassword:
    def test_flujo_completo(self, client, auth_data, correos):
        client.cookies.clear()
        resp = client.post("/api/auth/olvide-password", json={"email": "NORMAL@test.com"})
        assert resp.status_code == 200
        assert len(correos) == 1 and correos[0]["para"] == "normal@test.com"
        token = _token_restablecer(correos[0])

        resp = client.post("/api/auth/restablecer-password", json={"token": token, "password": NUEVA})
        assert resp.status_code == 200
        assert client.get("/api/auth/me").json()["email"] == "normal@test.com"  # queda con sesión
        assert _login(client, "normal@test.com", NUEVA).status_code == 200

    def test_el_enlace_sirve_una_sola_vez(self, client, auth_data, correos):
        client.post("/api/auth/olvide-password", json={"email": "normal@test.com"})
        token = _token_restablecer(correos[0])
        assert client.post("/api/auth/restablecer-password", json={"token": token, "password": NUEVA}).status_code == 200
        resp = client.post("/api/auth/restablecer-password", json={"token": token, "password": "Otra789$"})
        assert resp.status_code == 400

    def test_correo_no_registrado_responde_igual_y_no_envia(self, client, correos):
        resp = client.post("/api/auth/olvide-password", json={"email": "nadie@test.com"})
        assert resp.status_code == 200
        assert "Si el correo está registrado" in resp.json()["mensaje"]
        assert correos == []

    def test_tokens_que_no_sirven(self, client, auth_data, correos):
        sesion = create_access_token({"sub": str(auth_data["user_id"])})
        for token in ("basura", sesion):
            assert client.post("/api/auth/restablecer-password",
                               json={"token": token, "password": NUEVA}).status_code == 400

    def test_el_token_no_sirve_como_sesion(self, client, auth_data, correos):
        client.post("/api/auth/olvide-password", json={"email": "normal@test.com"})
        token = _token_restablecer(correos[0])
        client.cookies.clear()
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401

    def test_password_debil(self, client, auth_data, correos):
        client.post("/api/auth/olvide-password", json={"email": "normal@test.com"})
        token = _token_restablecer(correos[0])
        assert client.post("/api/auth/restablecer-password", json={"token": token, "password": "abc"}).status_code == 422

    def test_confirma_el_correo_si_no_estaba_confirmado(self, client, correos):
        client.post("/api/auth/registro", json={"nombre": "Sin Confirmar", "email": "sc@test.com", "password": PASSWORD})
        correos.clear()
        client.post("/api/auth/olvide-password", json={"email": "sc@test.com"})
        token = _token_restablecer(correos[0])
        resp = client.post("/api/auth/restablecer-password", json={"token": token, "password": NUEVA})
        assert resp.json()["email_verificado"] is True
        assert _login(client, "sc@test.com", NUEVA).status_code == 200
