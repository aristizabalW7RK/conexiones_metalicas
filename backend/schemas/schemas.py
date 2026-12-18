import re
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Optional

# --- Usuario ---
class UsuarioCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    telefono: Optional[str] = None
    email: EmailStr
    password: str = Field(max_length=128)
    fecha_nacimiento: Optional[date] = None

    @field_validator("nombre")
    @classmethod
    def nombre_limpio(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("El nombre es obligatorio")
        return v

    @field_validator("password")
    @classmethod
    def password_segura(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")
        if not re.search(r"[A-Z]", v):
            raise ValueError("La contraseña debe contener al menos una mayúscula")
        if not re.search(r"[a-z]", v):
            raise ValueError("La contraseña debe contener al menos una minúscula")
        if not re.search(r"\d", v):
            raise ValueError("La contraseña debe contener al menos un número")
        if not re.search(r"[!@#$%^&*()_\-+=\[\]{}|;:'\",.<>?/\\~`]", v):
            raise ValueError("La contraseña debe contener al menos un símbolo especial")
        return v

    @field_validator("telefono")
    @classmethod
    def telefono_colombiano(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        limpio = v.replace(" ", "").replace("-", "")
        if re.match(r"^3\d{9}$", limpio):
            return f"+57{limpio}"
        if re.match(r"^\+57\d{10}$", limpio):
            return limpio
        raise ValueError("Debe ser un celular colombiano (ej: 3001111111)")

class UsuarioOut(BaseModel):
    id: int
    nombre: str
    email: str
    telefono: Optional[str]
    es_admin: bool
    email_verificado: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class LoginSchema(BaseModel):
    email: EmailStr
    password: str

class VerificarEmailSchema(BaseModel):
    token: str = Field(max_length=2000)

class ReenviarVerificacionSchema(BaseModel):
    email: EmailStr

class OlvidePasswordSchema(BaseModel):
    email: EmailStr

class RestablecerPasswordSchema(BaseModel):
    token: str = Field(max_length=2000)
    password: str = Field(max_length=128)

    _password = field_validator("password")(UsuarioCreate.password_segura.__func__)

class CambiarPasswordSchema(BaseModel):
    password_actual: str = Field(max_length=128)
    password_nueva: str = Field(max_length=128)

    _password = field_validator("password_nueva")(UsuarioCreate.password_segura.__func__)

class PerfilUpdate(BaseModel):
    """Datos que el usuario puede cambiar de su cuenta. Teléfono vacío lo borra."""
    nombre: str = Field(min_length=2, max_length=100)
    telefono: Optional[str] = None

    _nombre = field_validator("nombre")(UsuarioCreate.nombre_limpio.__func__)

    @field_validator("telefono", mode="before")
    @classmethod
    def vacio_es_none(cls, v):
        return None if v is None or (isinstance(v, str) and not v.strip()) else v

    _telefono = field_validator("telefono")(UsuarioCreate.telefono_colombiano.__func__)

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

# --- Categoria ---
class CategoriaCreate(BaseModel):
    nombre: str
    descripcion: Optional[str] = None

class CategoriaOut(CategoriaCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)

# --- Imagen Obra ---
class ImagenObraOut(BaseModel):
    id: int
    url: str
    es_portada: bool
    orden: int
    model_config = ConfigDict(from_attributes=True)

# --- Obra ---
class ObraCreate(BaseModel):
    categoria_id: int
    titulo: str
    descripcion: Optional[str] = None
    ubicacion: Optional[str] = None
    fecha_realizacion: Optional[date] = None
    destacado: bool = False

class ObraOut(ObraCreate):
    id: int
    created_at: datetime
    imagenes: list[ImagenObraOut] = []
    categoria: CategoriaOut
    model_config = ConfigDict(from_attributes=True)

# --- Imagen Producto ---
class ImagenProductoOut(BaseModel):
    id: int
    url: str
    es_portada: bool
    orden: int
    model_config = ConfigDict(from_attributes=True)

# --- Producto ---
class ProductoCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    descripcion: Optional[str] = Field(default=None, max_length=5000)
    referencia: Optional[str] = Field(default=None, max_length=100)
    precio: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    stock: int = Field(default=0, ge=0, le=1_000_000)
    disponible: bool = True

    @field_validator("nombre")
    @classmethod
    def nombre_no_vacio(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("El nombre es obligatorio")
        return v

class ProductoOut(ProductoCreate):
    id: int
    imagen_url: Optional[str]
    imagenes: list[ImagenProductoOut] = []
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Cotizacion ---
class CotizacionCreate(BaseModel):
    """Lo que envía el cliente. Nombre, email y usuario se toman de su cuenta."""
    telefono: str
    tipo_trabajo: str = Field(min_length=1, max_length=100)
    descripcion: str = Field(min_length=10, max_length=2000)
    direccion: Optional[str] = Field(default=None, max_length=300)

    @field_validator("telefono")
    @classmethod
    def telefono_colombiano(cls, v: str) -> str:
        limpio = v.replace(" ", "").replace("-", "")
        if re.match(r"^3\d{9}$", limpio):
            return f"+57{limpio}"
        if re.match(r"^\+57\d{10}$", limpio):
            return limpio
        raise ValueError("Debe ser un celular colombiano (ej: 3001111111)")

class CotizacionOut(BaseModel):
    id: int
    nombre_cliente: str
    telefono: str
    email: str
    tipo_trabajo: str
    descripcion: str
    direccion: Optional[str] = None
    usuario_id: Optional[int] = None
    estado: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Favorito ---
class FavoritoOut(BaseModel):
    id: int
    producto: ProductoOut
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# --- Pedido ---
EntregaPedido = Literal["domicilio", "recoger"]
EstadoPedido = Literal["pendiente", "confirmado", "pagado", "enviado", "entregado", "cancelado"]


class PedidoItemIn(BaseModel):
    producto_id: int
    cantidad: int = Field(ge=1, le=999)


class PedidoCreate(BaseModel):
    """Lo que envía el cliente. Precios, nombre y email los pone el servidor."""
    items: list[PedidoItemIn] = Field(min_length=1, max_length=50)
    telefono: str
    entrega: EntregaPedido
    direccion: Optional[str] = Field(default=None, max_length=300)
    notas: Optional[str] = Field(default=None, max_length=1000)

    _telefono = field_validator("telefono")(CotizacionCreate.telefono_colombiano.__func__)

    @field_validator("direccion", "notas")
    @classmethod
    def limpiar(cls, v: Optional[str]) -> Optional[str]:
        return (v or "").strip() or None

    @model_validator(mode="after")
    def direccion_si_es_domicilio(self):
        if self.entrega == "domicilio" and not self.direccion:
            raise ValueError("Escribe la dirección de entrega")
        return self


class PedidoItemOut(BaseModel):
    id: int
    producto_id: Optional[int] = None
    nombre: str
    referencia: Optional[str] = None
    imagen_url: Optional[str] = None
    precio_unitario: Decimal
    cantidad: int
    model_config = ConfigDict(from_attributes=True)


class PedidoOut(BaseModel):
    id: int
    usuario_id: Optional[int] = None
    nombre_cliente: str
    email: str
    telefono: str
    entrega: str
    direccion: Optional[str] = None
    notas: Optional[str] = None
    total: Decimal
    estado: str
    created_at: datetime
    items: list[PedidoItemOut]
    model_config = ConfigDict(from_attributes=True)


class EstadoPedidoUpdate(BaseModel):
    estado: EstadoPedido
