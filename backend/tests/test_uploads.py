import io
import os

from PIL import Image
from starlette.requests import Request

from backend.core.config import settings
from backend.core.rate_limiter import obtener_ip_cliente


def _imagen_bytes(formato="PNG", tamano=(50, 40)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", tamano, (200, 100, 50)).save(buffer, formato)
    return buffer.getvalue()


def _crear_producto(client, headers):
    resp = client.post("/api/productos", json={"nombre": "Reja", "precio": 100}, headers=headers)
    return resp.json()["id"]


class TestSubidaImagenes:
    def test_sube_imagen_valida_y_la_guarda_como_webp(self, client, auth_headers):
        producto_id = _crear_producto(client, auth_headers)
        resp = client.post(
            f"/api/productos/{producto_id}/imagenes",
            files={"file": ("foto.png", _imagen_bytes("PNG"), "image/png")},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        url = resp.json()["url"]
        assert url.endswith(".webp")
        ruta = os.path.join(settings.UPLOAD_DIR, os.path.basename(url))
        with Image.open(ruta) as guardada:
            assert guardada.format == "WEBP"

    def test_redimensiona_imagenes_grandes(self, client, auth_headers):
        producto_id = _crear_producto(client, auth_headers)
        resp = client.post(
            f"/api/productos/{producto_id}/imagenes",
            files={"file": ("grande.jpg", _imagen_bytes("JPEG", (3000, 1500)), "image/jpeg")},
            headers=auth_headers,
        )
        ruta = os.path.join(settings.UPLOAD_DIR, os.path.basename(resp.json()["url"]))
        with Image.open(ruta) as guardada:
            assert max(guardada.size) == 2000

    def test_rechaza_html_disfrazado(self, client, auth_headers):
        producto_id = _crear_producto(client, auth_headers)
        resp = client.post(
            f"/api/productos/{producto_id}/imagenes",
            files={"file": ("foto.jpg", b"<script>alert(1)</script>", "image/jpeg")},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    def test_rechaza_formato_no_permitido(self, client, auth_headers):
        producto_id = _crear_producto(client, auth_headers)
        resp = client.post(
            f"/api/productos/{producto_id}/imagenes",
            files={"file": ("anim.gif", _imagen_bytes("GIF"), "image/gif")},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    def test_rechaza_archivo_vacio(self, client, auth_headers):
        producto_id = _crear_producto(client, auth_headers)
        resp = client.post(
            f"/api/productos/{producto_id}/imagenes",
            files={"file": ("vacio.png", b"", "image/png")},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    def test_rechaza_archivo_demasiado_grande(self, client, auth_headers, monkeypatch):
        monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 0)
        producto_id = _crear_producto(client, auth_headers)
        resp = client.post(
            f"/api/productos/{producto_id}/imagenes",
            files={"file": ("foto.png", _imagen_bytes("PNG"), "image/png")},
            headers=auth_headers,
        )
        assert resp.status_code == 413

    def test_obra_tambien_valida(self, client, auth_headers):
        cat = client.post("/api/portafolio/categorias", json={"nombre": "Rejas"}, headers=auth_headers).json()
        obra = client.post(
            "/api/portafolio/obras", json={"categoria_id": cat["id"], "titulo": "Reja"}, headers=auth_headers
        ).json()
        resp = client.post(
            f"/api/portafolio/obras/{obra['id']}/imagenes",
            files={"file": ("x.html", b"<html></html>", "text/html")},
            headers=auth_headers,
        )
        assert resp.status_code == 400


def _request(headers: dict, client_host="10.0.0.1") -> Request:
    return Request({
        "type": "http",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
        "client": (client_host, 1234),
    })


class TestIpCliente:
    def test_sin_proxy_usa_ip_de_conexion(self):
        assert obtener_ip_cliente(_request({})) == "10.0.0.1"

    def test_usa_la_ultima_ip_de_x_forwarded_for(self):
        req = _request({"X-Forwarded-For": "1.2.3.4, 181.50.60.70"})
        assert obtener_ip_cliente(req) == "181.50.60.70"


class TestBorradoDeArchivos:
    def test_borrar_ultima_imagen_limpia_imagen_url_y_archivo(self, client, auth_headers):
        producto_id = _crear_producto(client, auth_headers)
        img = client.post(
            f"/api/productos/{producto_id}/imagenes",
            files={"file": ("a.png", _imagen_bytes(), "image/png")},
            headers=auth_headers,
        ).json()
        ruta = os.path.join(settings.UPLOAD_DIR, os.path.basename(img["url"]))
        assert os.path.isfile(ruta)

        resp = client.delete(f"/api/productos/{producto_id}/imagenes/{img['id']}", headers=auth_headers)
        assert resp.status_code == 204
        assert client.get(f"/api/productos/{producto_id}").json()["imagen_url"] is None
        assert not os.path.exists(ruta)

    def test_borrar_imagen_deja_la_siguiente_como_principal(self, client, auth_headers):
        producto_id = _crear_producto(client, auth_headers)
        subir = lambda: client.post(  # noqa: E731
            f"/api/productos/{producto_id}/imagenes",
            files={"file": ("a.png", _imagen_bytes(), "image/png")},
            headers=auth_headers,
        ).json()
        primera, segunda = subir(), subir()
        client.delete(f"/api/productos/{producto_id}/imagenes/{segunda['id']}", headers=auth_headers)
        assert client.get(f"/api/productos/{producto_id}").json()["imagen_url"] == primera["url"]

    def test_borrar_obra_borra_sus_archivos(self, client, auth_headers):
        cat = client.post("/api/portafolio/categorias", json={"nombre": "Rejas"}, headers=auth_headers).json()
        obra = client.post(
            "/api/portafolio/obras", json={"categoria_id": cat["id"], "titulo": "Reja"}, headers=auth_headers
        ).json()
        img = client.post(
            f"/api/portafolio/obras/{obra['id']}/imagenes",
            files={"file": ("a.png", _imagen_bytes(), "image/png")},
            headers=auth_headers,
        ).json()
        ruta = os.path.join(settings.UPLOAD_DIR, os.path.basename(img["url"]))
        client.delete(f"/api/portafolio/obras/{obra['id']}", headers=auth_headers)
        assert not os.path.exists(ruta)


class _RespuestaFalsa:
    def __init__(self, status_code=200):
        self.status_code = status_code
        self.text = ""


class TestSupabaseStorage:
    def _configurar(self, monkeypatch):
        monkeypatch.setattr(settings, "SUPABASE_URL", "https://proyecto.supabase.co")
        monkeypatch.setattr(settings, "SUPABASE_SERVICE_KEY", "clave-falsa")

    def test_sube_a_supabase_y_devuelve_url_publica(self, client, auth_headers, monkeypatch):
        self._configurar(monkeypatch)
        llamadas = []
        monkeypatch.setattr(
            "backend.services.file_service.httpx.post",
            lambda url, **kw: llamadas.append((url, kw)) or _RespuestaFalsa(200),
        )
        producto_id = _crear_producto(client, auth_headers)
        resp = client.post(
            f"/api/productos/{producto_id}/imagenes",
            files={"file": ("a.png", _imagen_bytes(), "image/png")},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        assert resp.json()["url"].startswith(
            "https://proyecto.supabase.co/storage/v1/object/public/imagenes/"
        )
        url_llamada, kw = llamadas[0]
        assert url_llamada.startswith("https://proyecto.supabase.co/storage/v1/object/imagenes/")
        assert kw["headers"]["Authorization"] == "Bearer clave-falsa"
        assert kw["headers"]["Content-Type"] == "image/webp"

    def test_error_de_supabase_devuelve_502(self, client, auth_headers, monkeypatch):
        self._configurar(monkeypatch)
        monkeypatch.setattr("backend.services.file_service.httpx.post", lambda url, **kw: _RespuestaFalsa(403))
        producto_id = _crear_producto(client, auth_headers)
        resp = client.post(
            f"/api/productos/{producto_id}/imagenes",
            files={"file": ("a.png", _imagen_bytes(), "image/png")},
            headers=auth_headers,
        )
        assert resp.status_code == 502

    def test_borrar_llama_a_supabase(self, monkeypatch):
        self._configurar(monkeypatch)
        from backend.services import file_service
        llamadas = []
        monkeypatch.setattr(
            file_service.httpx, "request",
            lambda metodo, url, **kw: llamadas.append((metodo, url, kw)) or _RespuestaFalsa(200),
        )
        file_service.delete_upload("https://proyecto.supabase.co/storage/v1/object/public/imagenes/abc.webp")
        metodo, url, kw = llamadas[0]
        assert metodo == "DELETE"
        assert url == "https://proyecto.supabase.co/storage/v1/object/imagenes"
        assert kw["json"] == {"prefixes": ["abc.webp"]}


class TestPortadaProducto:
    def _subir(self, client, headers, producto_id, **params):
        return client.post(
            f"/api/productos/{producto_id}/imagenes", params=params,
            files={"file": ("a.png", _imagen_bytes(), "image/png")}, headers=headers,
        ).json()

    def test_la_primera_imagen_es_portada_y_las_demas_van_en_orden(self, client, auth_headers):
        producto_id = _crear_producto(client, auth_headers)
        primera = self._subir(client, auth_headers, producto_id)
        segunda = self._subir(client, auth_headers, producto_id)
        tercera = self._subir(client, auth_headers, producto_id)
        producto = client.get(f"/api/productos/{producto_id}").json()
        assert producto["imagen_url"] == primera["url"]
        assert [i["id"] for i in producto["imagenes"]] == [primera["id"], segunda["id"], tercera["id"]]
        assert [i["orden"] for i in producto["imagenes"]] == [0, 1, 2]
        assert [i["es_portada"] for i in producto["imagenes"]] == [True, False, False]

    def test_cambiar_portada(self, client, auth_headers):
        producto_id = _crear_producto(client, auth_headers)
        self._subir(client, auth_headers, producto_id)
        segunda = self._subir(client, auth_headers, producto_id)
        resp = client.put(f"/api/productos/{producto_id}/imagenes/{segunda['id']}/portada", headers=auth_headers)
        assert resp.status_code == 200
        producto = client.get(f"/api/productos/{producto_id}").json()
        assert producto["imagen_url"] == segunda["url"]
        assert sum(i["es_portada"] for i in producto["imagenes"]) == 1

    def test_borrar_la_portada_pasa_a_la_siguiente(self, client, auth_headers):
        producto_id = _crear_producto(client, auth_headers)
        primera = self._subir(client, auth_headers, producto_id)
        segunda = self._subir(client, auth_headers, producto_id)
        client.delete(f"/api/productos/{producto_id}/imagenes/{primera['id']}", headers=auth_headers)
        producto = client.get(f"/api/productos/{producto_id}").json()
        assert producto["imagen_url"] == segunda["url"]
        assert producto["imagenes"][0]["es_portada"] is True

    def test_portada_requiere_admin_y_imagen_del_producto(self, client, auth_headers, auth_data):
        producto_id = _crear_producto(client, auth_headers)
        imagen = self._subir(client, auth_headers, producto_id)
        otro = _crear_producto(client, auth_headers)
        assert client.put(f"/api/productos/{producto_id}/imagenes/{imagen['id']}/portada",
                          headers=auth_data["headers"]).status_code == 403
        assert client.put(f"/api/productos/{otro}/imagenes/{imagen['id']}/portada",
                          headers=auth_headers).status_code == 404
