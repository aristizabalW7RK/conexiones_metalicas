from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from backend.core.config import settings
from backend.core.database import get_db
from backend.core.deps import get_current_user, get_current_admin, get_usuario_verificado
from backend.models.models import Categoria, Cotizacion, Favorito, Producto, Usuario
from backend.schemas.schemas import CotizacionCreate, CotizacionOut, FavoritoOut
from backend.services.email_service import enviar_aviso_cotizacion_admin, enviar_confirmacion_cotizacion

router = APIRouter(tags=["Cotizaciones y Favoritos"])

# Cotizaciones
@router.post("/cotizaciones", response_model=CotizacionOut, status_code=201)
def crear_cotizacion(
    datos: CotizacionCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_verificado),
):
    categoria = db.query(Categoria).filter(
        func.lower(Categoria.nombre) == datos.tipo_trabajo.strip().lower()
    ).first()
    if not categoria:
        raise HTTPException(status_code=400, detail="Selecciona un tipo de trabajo de la lista")

    hace_un_dia = datetime.now(timezone.utc) - timedelta(days=1)
    recientes = db.query(Cotizacion).filter(
        Cotizacion.usuario_id == usuario.id, Cotizacion.created_at >= hace_un_dia
    ).count()
    if recientes >= settings.MAX_COTIZACIONES_POR_DIA:
        raise HTTPException(
            status_code=429,
            detail="Ya enviaste varias cotizaciones hoy. Te contactaremos pronto; si es urgente, escríbenos por WhatsApp.",
        )

    cotizacion = Cotizacion(
        usuario_id=usuario.id,
        nombre_cliente=usuario.nombre,
        email=usuario.email,
        telefono=datos.telefono,
        tipo_trabajo=categoria.nombre,
        descripcion=datos.descripcion.strip(),
        direccion=(datos.direccion or "").strip() or None,
    )
    db.add(cotizacion)
    db.commit()
    db.refresh(cotizacion)

    # Los correos nunca hacen fallar la solicitud: si no salen, la cotización ya quedó guardada.
    admins = [
        email for (email,) in db.query(Usuario.email).filter(Usuario.es_admin.is_(True)).all()
        if email.lower() != cotizacion.email.lower()
    ]
    enviar_aviso_cotizacion_admin(cotizacion, admins)
    enviar_confirmacion_cotizacion(cotizacion)
    return cotizacion

@router.get("/cotizaciones/mias", response_model=list[CotizacionOut])
def mis_cotizaciones(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    """Las cotizaciones del usuario con sesión iniciada, de la más reciente a la más antigua."""
    return (
        db.query(Cotizacion)
        .filter(Cotizacion.usuario_id == usuario.id)
        .order_by(Cotizacion.created_at.desc(), Cotizacion.id.desc())
        .all()
    )

@router.get("/cotizaciones", response_model=list[CotizacionOut])
def listar_cotizaciones(estado: str | None = None, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_admin)):
    query = db.query(Cotizacion)
    if estado:
        query = query.filter(Cotizacion.estado == estado)
    return query.order_by(Cotizacion.created_at.desc()).all()

@router.patch("/cotizaciones/{cotizacion_id}/estado")
def cambiar_estado(cotizacion_id: int, estado: str, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_admin)):
    estados_validos = ["nueva", "en_revision", "respondida", "cerrada"]
    if estado not in estados_validos:
        raise HTTPException(status_code=400, detail=f"Estado inválido. Opciones: {estados_validos}")
    cotizacion = db.query(Cotizacion).filter(Cotizacion.id == cotizacion_id).first()
    if not cotizacion:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")
    cotizacion.estado = estado
    db.commit()
    return {"mensaje": "Estado actualizado"}

# Favoritos ("Guardados para después") de la cuenta con sesión iniciada
@router.get("/favoritos", response_model=list[FavoritoOut])
def mis_favoritos(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    return (
        db.query(Favorito)
        .options(selectinload(Favorito.producto).selectinload(Producto.imagenes))
        .filter(Favorito.usuario_id == usuario.id)
        .order_by(Favorito.created_at.desc(), Favorito.id.desc())
        .all()
    )

@router.put("/favoritos/{producto_id}", response_model=FavoritoOut)
def guardar_favorito(producto_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    """Guarda un producto. Si ya estaba guardado, no pasa nada."""
    if not db.query(Producto.id).filter(Producto.id == producto_id).first():
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    favorito = db.query(Favorito).filter_by(usuario_id=usuario.id, producto_id=producto_id).first()
    if not favorito:
        favorito = Favorito(usuario_id=usuario.id, producto_id=producto_id)
        db.add(favorito)
        try:
            db.commit()
        except IntegrityError:  # dos clics seguidos
            db.rollback()
            favorito = db.query(Favorito).filter_by(usuario_id=usuario.id, producto_id=producto_id).one()
        db.refresh(favorito)
    return favorito

@router.delete("/favoritos/{producto_id}", status_code=204)
def quitar_favorito(producto_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    db.query(Favorito).filter_by(usuario_id=usuario.id, producto_id=producto_id).delete()
    db.commit()

# Favoritos por id de usuario (API anterior)
@router.post("/usuarios/{usuario_id}/favoritos/{producto_id}", response_model=FavoritoOut, status_code=201)
def agregar_favorito(usuario_id: int, producto_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    if usuario.id != usuario_id:
        raise HTTPException(status_code=403, detail="No puedes agregar favoritos para otro usuario")
    existente = db.query(Favorito).filter_by(usuario_id=usuario_id, producto_id=producto_id).first()
    if existente:
        raise HTTPException(status_code=400, detail="El producto ya está en favoritos")
    favorito = Favorito(usuario_id=usuario_id, producto_id=producto_id)
    db.add(favorito)
    db.commit()
    db.refresh(favorito)
    return favorito

@router.get("/usuarios/{usuario_id}/favoritos", response_model=list[FavoritoOut])
def listar_favoritos(usuario_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    if usuario.id != usuario_id:
        raise HTTPException(status_code=403, detail="No puedes ver favoritos de otro usuario")
    return db.query(Favorito).filter(Favorito.usuario_id == usuario_id).all()

@router.delete("/usuarios/{usuario_id}/favoritos/{producto_id}", status_code=204)
def eliminar_favorito(usuario_id: int, producto_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    if usuario.id != usuario_id:
        raise HTTPException(status_code=403, detail="No puedes eliminar favoritos de otro usuario")
    favorito = db.query(Favorito).filter_by(usuario_id=usuario_id, producto_id=producto_id).first()
    if not favorito:
        raise HTTPException(status_code=404, detail="Favorito no encontrado")
    db.delete(favorito)
    db.commit()
