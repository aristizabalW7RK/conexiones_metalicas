import pytest
from pydantic import ValidationError
from decimal import Decimal
from datetime import date

from backend.schemas.schemas import (
    UsuarioCreate,
    LoginSchema,
    CategoriaCreate,
    ObraCreate,
    ProductoCreate,
    CotizacionCreate,
)


class TestUsuarioCreate:
    def test_valid(self):
        data = UsuarioCreate(
            nombre="Juan Pérez",
            email="juan@example.com",
            password="Secret123!",
            telefono="3001234567",
        )
        assert data.nombre == "Juan Pérez"
        assert data.telefono == "+573001234567"

    def test_missing_email(self):
        with pytest.raises(ValidationError):
            UsuarioCreate(nombre="Juan", password="Pass123!")

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            UsuarioCreate(
                nombre="Juan",
                email="no-es-un-email",
                password="Pass123!",
            )

    def test_telefono_invalido(self):
        with pytest.raises(ValidationError):
            UsuarioCreate(
                nombre="Juan",
                email="juan@example.com",
                password="Secret123!",
                telefono="12345",
            )

    def test_telefono_con_codigo_pais(self):
        data = UsuarioCreate(
            nombre="Juan",
            email="juan@example.com",
            password="Secret123!",
            telefono="+573001234567",
        )
        assert data.telefono == "+573001234567"


class TestLoginSchema:
    def test_valid(self):
        data = LoginSchema(email="test@test.com", password="Pass123!")
        assert data.email == "test@test.com"

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            LoginSchema(email="invalido", password="Pass123!")


class TestCategoriaCreate:
    def test_valid_without_descripcion(self):
        data = CategoriaCreate(nombre="Puertas")
        assert data.nombre == "Puertas"
        assert data.descripcion is None

    def test_valid_with_descripcion(self):
        data = CategoriaCreate(nombre="Puertas", descripcion="Puertas metálicas")
        assert data.descripcion == "Puertas metálicas"

    def test_missing_nombre(self):
        with pytest.raises(ValidationError):
            CategoriaCreate()


class TestObraCreate:
    def test_valid(self):
        data = ObraCreate(
            categoria_id=1,
            titulo="Puerta principal",
            destacado=True,
        )
        assert data.titulo == "Puerta principal"
        assert data.destacado is True

    def test_default_destacado(self):
        data = ObraCreate(categoria_id=1, titulo="Obra simple")
        assert data.destacado is False


class TestProductoCreate:
    def test_valid(self):
        data = ProductoCreate(
            nombre="Tornillo M8",
            precio=Decimal("12.50"),
        )
        assert data.nombre == "Tornillo M8"
        assert data.stock == 0
        assert data.disponible is True

    def test_invalid_precio(self):
        with pytest.raises(ValidationError):
            ProductoCreate(nombre="Test", precio="no es número")


class TestCotizacionCreate:
    def test_valid(self):
        data = CotizacionCreate(
            telefono="3001234567",
            tipo_trabajo="Barandas",
            descripcion="Baranda para balcón de 3 metros",
        )
        assert data.telefono == "+573001234567"
        assert data.direccion is None

    def test_campos_de_identidad_se_ignoran(self):
        # nombre, email y usuario los pone el servidor a partir de la sesión
        data = CotizacionCreate(
            telefono="3001234567", tipo_trabajo="Barandas", descripcion="Baranda para balcón",
            usuario_id=5, email="otro@x.com", nombre_cliente="Otro",
        )
        assert not hasattr(data, "usuario_id")
        assert "email" not in data.model_dump()
