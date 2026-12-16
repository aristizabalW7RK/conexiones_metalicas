import pytest

from backend.models.models import Usuario
from backend.tests.conftest import TestSessionLocal, _crear_sesion


def _crear_categoria(client, admin_headers, nombre="Rejas"):
    return client.post("/api/portafolio/categorias", json={"nombre": nombre}, headers=admin_headers).json()


def _cotizacion(**extra):
    datos = {
        "telefono": "3001234567",
        "tipo_trabajo": "Rejas",
        "descripcion": "Reja para ventana de 1.20 x 1.50 metros",
    }
    datos.update(extra)
    return datos


class TestCotizaciones:
    def test_crear_cotizacion_toma_nombre_y_email_de_la_cuenta(self, client, admin_data, auth_data):
        _crear_categoria(client, admin_data["headers"])
        response = client.post("/api/cotizaciones", json=_cotizacion(direccion="Armenia"), headers=auth_data["headers"])
        assert response.status_code == 201
        data = response.json()
        assert data["nombre_cliente"] == "Normal User"
        assert data["email"] == "normal@test.com"
        assert data["usuario_id"] == auth_data["user_id"]
        assert data["telefono"] == "+573001234567"
        assert data["estado"] == "nueva"

    def test_ignora_usuario_id_nombre_y_email_enviados(self, client, admin_data, auth_data):
        _crear_categoria(client, admin_data["headers"])
        response = client.post("/api/cotizaciones", json=_cotizacion(
            usuario_id=admin_data["user_id"], nombre_cliente="Otro", email="falso@x.com"
        ), headers=auth_data["headers"])
        assert response.status_code == 201
        assert response.json()["usuario_id"] == auth_data["user_id"]
        assert response.json()["email"] == "normal@test.com"

    def test_sin_sesion_no_se_puede_cotizar(self, client, admin_data):
        _crear_categoria(client, admin_data["headers"])
        client.cookies.clear()
        assert client.post("/api/cotizaciones", json=_cotizacion()).status_code == 401

    def test_correo_sin_confirmar_no_puede_cotizar(self, client, admin_data, auth_data):
        _crear_categoria(client, admin_data["headers"])
        db = TestSessionLocal()
        db.query(Usuario).filter(Usuario.id == auth_data["user_id"]).update({"email_verificado": False})
        db.commit(); db.close()
        response = client.post("/api/cotizaciones", json=_cotizacion(), headers=auth_data["headers"])
        assert response.status_code == 403

    def test_tipo_de_trabajo_debe_ser_una_categoria(self, client, admin_data, auth_data):
        _crear_categoria(client, admin_data["headers"])
        response = client.post("/api/cotizaciones", json=_cotizacion(tipo_trabajo="Inventado"), headers=auth_data["headers"])
        assert response.status_code == 400

    def test_categoria_nueva_se_puede_cotizar(self, client, admin_data, auth_data):
        _crear_categoria(client, admin_data["headers"], "Ampliaciones")
        response = client.post("/api/cotizaciones", json=_cotizacion(tipo_trabajo="ampliaciones"), headers=auth_data["headers"])
        assert response.status_code == 201
        assert response.json()["tipo_trabajo"] == "Ampliaciones"

    def test_descripcion_muy_corta_o_muy_larga(self, client, admin_data, auth_data):
        _crear_categoria(client, admin_data["headers"])
        h = auth_data["headers"]
        assert client.post("/api/cotizaciones", json=_cotizacion(descripcion="corta"), headers=h).status_code == 422
        assert client.post("/api/cotizaciones", json=_cotizacion(descripcion="x" * 2001), headers=h).status_code == 422

    def test_limite_diario_de_cotizaciones(self, client, admin_data, auth_data, monkeypatch):
        from backend.core.config import settings
        monkeypatch.setattr(settings, "MAX_COTIZACIONES_POR_DIA", 2)
        _crear_categoria(client, admin_data["headers"])
        h = auth_data["headers"]
        assert client.post("/api/cotizaciones", json=_cotizacion(), headers=h).status_code == 201
        assert client.post("/api/cotizaciones", json=_cotizacion(), headers=h).status_code == 201
        assert client.post("/api/cotizaciones", json=_cotizacion(), headers=h).status_code == 429

    def test_listar_y_filtrar_cotizaciones(self, client, admin_data, auth_data):
        _crear_categoria(client, admin_data["headers"])
        client.post("/api/cotizaciones", json=_cotizacion(), headers=auth_data["headers"])
        client.post("/api/cotizaciones", json=_cotizacion(), headers=auth_data["headers"])
        assert len(client.get("/api/cotizaciones", headers=admin_data["headers"]).json()) == 2
        assert len(client.get("/api/cotizaciones?estado=nueva", headers=admin_data["headers"]).json()) == 2
        assert client.get("/api/cotizaciones", headers=auth_data["headers"]).status_code == 403

    def test_cambiar_estado_cotizacion(self, client, admin_data, auth_data):
        _crear_categoria(client, admin_data["headers"])
        cot = client.post("/api/cotizaciones", json=_cotizacion(), headers=auth_data["headers"]).json()
        response = client.patch(f"/api/cotizaciones/{cot['id']}/estado?estado=en_revision", headers=admin_data["headers"])
        assert response.status_code == 200
        assert response.json()["mensaje"] == "Estado actualizado"

    def test_cambiar_estado_invalido(self, client, admin_data, auth_data):
        _crear_categoria(client, admin_data["headers"])
        cot = client.post("/api/cotizaciones", json=_cotizacion(), headers=auth_data["headers"]).json()
        response = client.patch(f"/api/cotizaciones/{cot['id']}/estado?estado=inexistente", headers=admin_data["headers"])
        assert response.status_code == 400

    def test_cotizacion_no_encontrada(self, client, auth_headers):
        response = client.patch("/api/cotizaciones/9999/estado?estado=cerrada", headers=auth_headers)
        assert response.status_code == 404


class TestFavoritos:
    def test_agregar_favorito(self, client, auth_data, admin_data):
        prod = client.post("/api/productos", json={
            "nombre": "Producto favorito",
            "precio": 100,
        }, headers=admin_data["headers"]).json()
        response = client.post(
            f"/api/usuarios/{auth_data['user_id']}/favoritos/{prod['id']}",
            headers=auth_data["headers"],
        )
        assert response.status_code == 201
        assert response.json()["producto"]["id"] == prod["id"]

    def test_agregar_favorito_duplicado(self, client, auth_data, admin_data):
        prod = client.post("/api/productos", json={
            "nombre": "Producto",
            "precio": 50,
        }, headers=admin_data["headers"]).json()
        client.post(
            f"/api/usuarios/{auth_data['user_id']}/favoritos/{prod['id']}",
            headers=auth_data["headers"],
        )
        response = client.post(
            f"/api/usuarios/{auth_data['user_id']}/favoritos/{prod['id']}",
            headers=auth_data["headers"],
        )
        assert response.status_code == 400

    def test_listar_favoritos(self, client, auth_data, admin_data):
        prod1 = client.post("/api/productos", json={"nombre": "P1", "precio": 10}, headers=admin_data["headers"]).json()
        prod2 = client.post("/api/productos", json={"nombre": "P2", "precio": 20}, headers=admin_data["headers"]).json()
        client.post(f"/api/usuarios/{auth_data['user_id']}/favoritos/{prod1['id']}", headers=auth_data["headers"])
        client.post(f"/api/usuarios/{auth_data['user_id']}/favoritos/{prod2['id']}", headers=auth_data["headers"])
        response = client.get(f"/api/usuarios/{auth_data['user_id']}/favoritos", headers=auth_data["headers"])
        assert response.status_code == 200
        assert len(response.json()) == 2

    def test_eliminar_favorito(self, client, auth_data, admin_data):
        prod = client.post("/api/productos", json={"nombre": "P", "precio": 5}, headers=admin_data["headers"]).json()
        client.post(f"/api/usuarios/{auth_data['user_id']}/favoritos/{prod['id']}", headers=auth_data["headers"])
        response = client.delete(
            f"/api/usuarios/{auth_data['user_id']}/favoritos/{prod['id']}",
            headers=auth_data["headers"],
        )
        assert response.status_code == 204

    def test_eliminar_favorito_no_existe(self, client, auth_headers):
        response = client.delete("/api/usuarios/1/favoritos/999", headers=auth_headers)
        assert response.status_code == 404
