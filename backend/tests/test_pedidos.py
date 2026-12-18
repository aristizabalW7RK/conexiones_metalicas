import pytest

from backend.tests.conftest import _crear_sesion


def _producto(client, headers, nombre="Bisagra", precio=15000, stock=10, **extra):
    datos = {"nombre": nombre, "precio": precio, "stock": stock, **extra}
    return client.post("/api/productos", json=datos, headers=headers).json()


def _pedido(*items, **extra):
    datos = {
        "items": [{"producto_id": pid, "cantidad": cant} for pid, cant in items],
        "telefono": "3001234567",
        "entrega": "recoger",
    }
    datos.update(extra)
    return datos


@pytest.fixture
def correos(monkeypatch):
    enviados = []

    def capturar(destinatario, asunto, texto, html, responder_a=None):
        enviados.append({"para": destinatario, "asunto": asunto, "texto": texto, "html": html, "responder_a": responder_a})
        return True

    monkeypatch.setattr("backend.services.email_service.enviar_correo", capturar)
    return enviados


def _stock(client, producto_id):
    return client.get(f"/api/productos/{producto_id}").json()["stock"]


class TestCrearPedido:
    def test_el_servidor_calcula_precios_total_y_descuenta_stock(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"], "Bisagra", 15000, 10, referencia="BIS-01")
        b = _producto(client, admin_data["headers"], "Candado", 42500.50, 3)
        resp = client.post("/api/pedidos", json=_pedido((a["id"], 2), (b["id"], 1), (a["id"], 1)),
                           headers=auth_data["headers"])
        assert resp.status_code == 201, resp.text
        pedido = resp.json()
        assert pedido["estado"] == "pendiente"
        assert pedido["nombre_cliente"] == "Normal User" and pedido["email"] == "normal@test.com"
        assert pedido["telefono"] == "+573001234567"
        assert [(i["nombre"], i["cantidad"]) for i in pedido["items"]] == [("Bisagra", 3), ("Candado", 1)]
        assert pedido["items"][0]["referencia"] == "BIS-01"
        assert float(pedido["total"]) == 3 * 15000 + 42500.50
        assert _stock(client, a["id"]) == 7
        assert _stock(client, b["id"]) == 2

    def test_ignora_precios_y_datos_que_mande_el_cliente(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"], precio=15000)
        datos = _pedido((a["id"], 1), total=1, nombre_cliente="Otro", email="x@x.com")
        datos["items"][0]["precio_unitario"] = 1
        pedido = client.post("/api/pedidos", json=datos, headers=auth_data["headers"]).json()
        assert float(pedido["total"]) == 15000
        assert float(pedido["items"][0]["precio_unitario"]) == 15000
        assert pedido["email"] == "normal@test.com"

    def test_no_vende_mas_de_lo_que_hay(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"], "Candado", stock=2)
        resp = client.post("/api/pedidos", json=_pedido((a["id"], 3)), headers=auth_data["headers"])
        assert resp.status_code == 400
        assert "Solo quedan 2 unidades de «Candado»" in resp.json()["detail"]
        assert _stock(client, a["id"]) == 2

    def test_producto_agotado_o_no_disponible(self, client, admin_data, auth_data):
        agotado = _producto(client, admin_data["headers"], "Agotado", stock=0)
        oculto = _producto(client, admin_data["headers"], "Oculto", disponible=False)
        resp = client.post("/api/pedidos", json=_pedido((agotado["id"], 1)), headers=auth_data["headers"])
        assert resp.status_code == 400 and "agotado" in resp.json()["detail"]
        resp = client.post("/api/pedidos", json=_pedido((oculto["id"], 1)), headers=auth_data["headers"])
        assert resp.status_code == 400
        resp = client.post("/api/pedidos", json=_pedido((99999, 1)), headers=auth_data["headers"])
        assert resp.status_code == 400

    def test_si_falla_un_producto_no_descuenta_ninguno(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"], "A", stock=5)
        b = _producto(client, admin_data["headers"], "B", stock=1)
        client.post("/api/pedidos", json=_pedido((a["id"], 2), (b["id"], 5)), headers=auth_data["headers"])
        assert _stock(client, a["id"]) == 5

    def test_domicilio_requiere_direccion(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"])
        resp = client.post("/api/pedidos", json=_pedido((a["id"], 1), entrega="domicilio"), headers=auth_data["headers"])
        assert resp.status_code == 422
        resp = client.post("/api/pedidos", json=_pedido((a["id"], 1), entrega="domicilio", direccion="Calle 1 # 2-3, Armenia"),
                           headers=auth_data["headers"])
        assert resp.status_code == 201
        assert resp.json()["direccion"] == "Calle 1 # 2-3, Armenia"

    def test_recoger_no_guarda_direccion(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"])
        resp = client.post("/api/pedidos", json=_pedido((a["id"], 1), direccion="No debería quedar"),
                           headers=auth_data["headers"])
        assert resp.json()["direccion"] is None

    def test_validaciones_de_items(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"])
        for datos in (_pedido(), _pedido((a["id"], 0)), _pedido((a["id"], 1), entrega="dron"),
                      _pedido((a["id"], 1), telefono="123")):
            assert client.post("/api/pedidos", json=datos, headers=auth_data["headers"]).status_code == 422

    def test_requiere_sesion_y_correo_confirmado(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"])
        client.cookies.clear()
        assert client.post("/api/pedidos", json=_pedido((a["id"], 1))).status_code == 401
        sin_confirmar = client.post("/api/auth/registro", json={
            "nombre": "Sin Confirmar", "email": "sc@test.com", "password": "Clave123!"}).json()
        from backend.core.security import create_access_token
        token = create_access_token({"sub": str(sin_confirmar["id"])})
        resp = client.post("/api/pedidos", json=_pedido((a["id"], 1)), headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 403

    def test_limite_diario(self, client, admin_data, auth_data, monkeypatch):
        from backend.core.config import settings
        monkeypatch.setattr(settings, "MAX_PEDIDOS_POR_DIA", 1)
        a = _producto(client, admin_data["headers"])
        assert client.post("/api/pedidos", json=_pedido((a["id"], 1)), headers=auth_data["headers"]).status_code == 201
        assert client.post("/api/pedidos", json=_pedido((a["id"], 1)), headers=auth_data["headers"]).status_code == 429

    def test_el_pedido_no_cambia_si_luego_cambia_el_producto(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"], "Bisagra", 15000)
        client.post("/api/pedidos", json=_pedido((a["id"], 1)), headers=auth_data["headers"])
        client.put(f"/api/productos/{a['id']}", json={"nombre": "Bisagra nueva", "precio": 99000, "stock": 5},
                   headers=admin_data["headers"])
        client.delete(f"/api/productos/{a['id']}", headers=admin_data["headers"])
        item = client.get("/api/pedidos/mios", headers=auth_data["headers"]).json()[0]["items"][0]
        assert item["nombre"] == "Bisagra" and float(item["precio_unitario"]) == 15000


class TestCorreosDePedido:
    def test_avisa_al_admin_y_confirma_al_cliente(self, client, admin_data, auth_data, correos):
        a = _producto(client, admin_data["headers"], "Bisagra <b>", 1250000)
        pedido = client.post("/api/pedidos", json=_pedido((a["id"], 2), entrega="domicilio", direccion="Calle 10"),
                             headers=auth_data["headers"]).json()
        aviso = next(c for c in correos if c["para"] == "admin@test.com")
        assert f"#{pedido['id']}" in aviso["asunto"] and "$2.500.000" in aviso["asunto"]
        assert aviso["responder_a"] == "normal@test.com"
        assert "https://wa.me/573001234567?text=" in aviso["texto"]
        assert "/admin/pedidos" in aviso["texto"]
        assert "Bisagra &lt;b&gt;" in aviso["html"]
        confirmacion = next(c for c in correos if c["para"] == "normal@test.com")
        assert "/mis-pedidos" in confirmacion["texto"]
        assert "Envío a domicilio" in confirmacion["texto"] and "Calle 10" in confirmacion["texto"]
        assert "Bisagra &lt;b&gt;" in confirmacion["html"]


class TestMisPedidosYCancelar:
    def test_solo_ve_los_propios(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"])
        otro = _crear_sesion(client, "Otra", "otra@test.com")
        mio = client.post("/api/pedidos", json=_pedido((a["id"], 1)), headers=auth_data["headers"]).json()
        client.post("/api/pedidos", json=_pedido((a["id"], 1)), headers=otro["headers"])
        resp = client.get("/api/pedidos/mios", headers=auth_data["headers"])
        assert [p["id"] for p in resp.json()] == [mio["id"]]

    def test_cancelar_pendiente_devuelve_stock(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"], stock=5)
        pedido = client.post("/api/pedidos", json=_pedido((a["id"], 2)), headers=auth_data["headers"]).json()
        resp = client.post(f"/api/pedidos/{pedido['id']}/cancelar", headers=auth_data["headers"])
        assert resp.status_code == 200 and resp.json()["estado"] == "cancelado"
        assert _stock(client, a["id"]) == 5

    def test_no_cancela_si_ya_avanzo_o_si_es_de_otro(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"])
        otro = _crear_sesion(client, "Otra", "otra@test.com")
        pedido = client.post("/api/pedidos", json=_pedido((a["id"], 1)), headers=auth_data["headers"]).json()
        assert client.post(f"/api/pedidos/{pedido['id']}/cancelar", headers=otro["headers"]).status_code == 404
        client.patch(f"/api/pedidos/{pedido['id']}/estado", json={"estado": "confirmado"}, headers=admin_data["headers"])
        assert client.post(f"/api/pedidos/{pedido['id']}/cancelar", headers=auth_data["headers"]).status_code == 400


class TestAdminPedidos:
    def test_listar_filtrar_y_solo_admin(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"])
        p1 = client.post("/api/pedidos", json=_pedido((a["id"], 1)), headers=auth_data["headers"]).json()
        client.post("/api/pedidos", json=_pedido((a["id"], 1)), headers=auth_data["headers"])
        client.patch(f"/api/pedidos/{p1['id']}/estado", json={"estado": "pagado"}, headers=admin_data["headers"])
        assert len(client.get("/api/pedidos", headers=admin_data["headers"]).json()) == 2
        pagados = client.get("/api/pedidos", params={"estado": "pagado"}, headers=admin_data["headers"]).json()
        assert [p["id"] for p in pagados] == [p1["id"]]
        assert client.get("/api/pedidos", headers=auth_data["headers"]).status_code == 403

    def test_cancelar_desde_el_panel_devuelve_stock_y_no_se_reabre(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"], stock=4)
        pedido = client.post("/api/pedidos", json=_pedido((a["id"], 3)), headers=auth_data["headers"]).json()
        url = f"/api/pedidos/{pedido['id']}/estado"
        client.patch(url, json={"estado": "confirmado"}, headers=admin_data["headers"])
        assert _stock(client, a["id"]) == 1
        assert client.patch(url, json={"estado": "cancelado"}, headers=admin_data["headers"]).status_code == 200
        assert _stock(client, a["id"]) == 4
        assert client.patch(url, json={"estado": "cancelado"}, headers=admin_data["headers"]).status_code == 200
        assert _stock(client, a["id"]) == 4
        assert client.patch(url, json={"estado": "pendiente"}, headers=admin_data["headers"]).status_code == 400

    def test_estado_invalido(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"])
        pedido = client.post("/api/pedidos", json=_pedido((a["id"], 1)), headers=auth_data["headers"]).json()
        resp = client.patch(f"/api/pedidos/{pedido['id']}/estado", json={"estado": "perdido"}, headers=admin_data["headers"])
        assert resp.status_code == 422


class TestGuardados:
    def test_guardar_listar_y_quitar(self, client, admin_data, auth_data):
        a = _producto(client, admin_data["headers"], "Bisagra")
        assert client.put(f"/api/favoritos/{a['id']}", headers=auth_data["headers"]).status_code == 200
        assert client.put(f"/api/favoritos/{a['id']}", headers=auth_data["headers"]).status_code == 200  # idempotente
        guardados = client.get("/api/favoritos", headers=auth_data["headers"]).json()
        assert [g["producto"]["nombre"] for g in guardados] == ["Bisagra"]
        assert client.delete(f"/api/favoritos/{a['id']}", headers=auth_data["headers"]).status_code == 204
        assert client.get("/api/favoritos", headers=auth_data["headers"]).json() == []

    def test_producto_inexistente_y_sin_sesion(self, client, auth_data):
        assert client.put("/api/favoritos/9999", headers=auth_data["headers"]).status_code == 404
        client.cookies.clear()
        assert client.get("/api/favoritos").status_code == 401
