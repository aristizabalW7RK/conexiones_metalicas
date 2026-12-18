"""Pedidos de la tienda.

Mientras no haya pago en línea, un pedido queda "pendiente" y el pago se coordina con el cliente.
Los precios y el total siempre los calcula el servidor; el stock se descuenta al crear el pedido
y se devuelve si el pedido se cancela.
"""
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload

from backend.core.config import settings
from backend.core.database import get_db
from backend.core.deps import get_current_admin, get_current_user, get_usuario_verificado
from backend.models.models import Pedido, PedidoItem, Producto, Usuario
from backend.schemas.schemas import EstadoPedidoUpdate, PedidoCreate, PedidoOut
from backend.services.email_service import enviar_aviso_pedido_admin, enviar_confirmacion_pedido

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])

_CON_ITEMS = selectinload(Pedido.items)


def _devolver_stock(db: Session, pedido: Pedido) -> None:
    ids = [item.producto_id for item in pedido.items if item.producto_id]
    productos = {p.id: p for p in db.query(Producto).filter(Producto.id.in_(ids)).with_for_update()} if ids else {}
    for item in pedido.items:
        producto = productos.get(item.producto_id)
        if producto:
            producto.stock = (producto.stock or 0) + item.cantidad


@router.post("", response_model=PedidoOut, status_code=201)
def crear_pedido(
    datos: PedidoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_verificado),
):
    hace_un_dia = datetime.now(timezone.utc) - timedelta(days=1)
    recientes = db.query(Pedido).filter(Pedido.usuario_id == usuario.id, Pedido.created_at >= hace_un_dia).count()
    if recientes >= settings.MAX_PEDIDOS_POR_DIA:
        raise HTTPException(
            status_code=429,
            detail="Ya hiciste varios pedidos hoy. Si necesitas algo más, escríbenos por WhatsApp.",
        )

    # Junta cantidades si el mismo producto viene repetido, conservando el orden del carrito
    cantidades: OrderedDict[int, int] = OrderedDict()
    for item in datos.items:
        cantidades[item.producto_id] = cantidades.get(item.producto_id, 0) + item.cantidad

    # Bloquea las filas de los productos para que dos pedidos no vendan la misma unidad
    productos = {
        p.id: p for p in db.query(Producto).filter(Producto.id.in_(list(cantidades))).order_by(Producto.id).with_for_update()
    }

    pedido = Pedido(
        usuario_id=usuario.id,
        nombre_cliente=usuario.nombre,
        email=usuario.email,
        telefono=datos.telefono,
        entrega=datos.entrega,
        direccion=datos.direccion if datos.entrega == "domicilio" else None,
        notas=datos.notas,
        total=Decimal("0"),
    )
    total = Decimal("0")
    for producto_id, cantidad in cantidades.items():
        producto = productos.get(producto_id)
        if not producto or not producto.disponible:
            raise HTTPException(status_code=400, detail="Uno de los productos ya no está disponible. Revisa tu carrito.")
        stock = producto.stock or 0
        if cantidad > stock:
            detalle = (
                f"«{producto.nombre}» está agotado." if stock == 0
                else f"Solo quedan {stock} unidades de «{producto.nombre}»."
            )
            raise HTTPException(status_code=400, detail=f"{detalle} Ajusta la cantidad en tu carrito.")
        producto.stock = stock - cantidad
        total += producto.precio * cantidad
        pedido.items.append(PedidoItem(
            producto_id=producto.id,
            nombre=producto.nombre,
            referencia=producto.referencia,
            imagen_url=producto.imagen_url,
            precio_unitario=producto.precio,
            cantidad=cantidad,
        ))
    pedido.total = total

    db.add(pedido)
    db.commit()
    pedido = db.query(Pedido).options(_CON_ITEMS).filter(Pedido.id == pedido.id).one()

    # Los correos nunca hacen fallar el pedido: si no salen, el pedido ya quedó guardado.
    admins = [
        email for (email,) in db.query(Usuario.email).filter(Usuario.es_admin.is_(True)).all()
        if email.lower() != pedido.email.lower()
    ]
    enviar_aviso_pedido_admin(pedido, admins)
    enviar_confirmacion_pedido(pedido)
    return pedido


@router.get("/mios", response_model=list[PedidoOut])
def mis_pedidos(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    return (
        db.query(Pedido).options(_CON_ITEMS)
        .filter(Pedido.usuario_id == usuario.id)
        .order_by(Pedido.created_at.desc(), Pedido.id.desc())
        .all()
    )


@router.post("/{pedido_id}/cancelar", response_model=PedidoOut)
def cancelar_mi_pedido(pedido_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    """El cliente puede cancelar su pedido mientras siga pendiente."""
    pedido = db.query(Pedido).options(_CON_ITEMS).filter(
        Pedido.id == pedido_id, Pedido.usuario_id == usuario.id
    ).first()
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    if pedido.estado != "pendiente":
        raise HTTPException(
            status_code=400,
            detail="Este pedido ya no se puede cancelar desde la web. Escríbenos por WhatsApp.",
        )
    _devolver_stock(db, pedido)
    pedido.estado = "cancelado"
    db.commit()
    db.refresh(pedido)
    return pedido


@router.get("", response_model=list[PedidoOut])
def listar_pedidos(
    estado: str | None = None, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_admin)
):
    query = db.query(Pedido).options(_CON_ITEMS)
    if estado:
        query = query.filter(Pedido.estado == estado)
    return query.order_by(Pedido.created_at.desc(), Pedido.id.desc()).all()


@router.patch("/{pedido_id}/estado", response_model=PedidoOut)
def cambiar_estado_pedido(
    pedido_id: int,
    datos: EstadoPedidoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_admin),
):
    pedido = db.query(Pedido).options(_CON_ITEMS).filter(Pedido.id == pedido_id).first()
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    if pedido.estado == datos.estado:
        return pedido
    if pedido.estado == "cancelado":
        raise HTTPException(status_code=400, detail="Un pedido cancelado no se puede reabrir. Pídele al cliente que haga uno nuevo.")
    if datos.estado == "cancelado":
        _devolver_stock(db, pedido)
    pedido.estado = datos.estado
    db.commit()
    db.refresh(pedido)
    return pedido
