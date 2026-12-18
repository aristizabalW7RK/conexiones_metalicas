from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload
from backend.core.database import get_db
from backend.core.deps import get_current_admin
from backend.models.models import Producto, ImagenProducto, Usuario
from backend.schemas.schemas import ProductoCreate, ProductoOut, ImagenProductoOut
from backend.services.file_service import save_upload, delete_upload

router = APIRouter(prefix="/productos", tags=["Productos"])

@router.get("", response_model=list[ProductoOut])
def listar_productos(solo_disponibles: bool = True, db: Session = Depends(get_db)):
    query = db.query(Producto).options(selectinload(Producto.imagenes))
    if solo_disponibles:
        query = query.filter(Producto.disponible == True)
    return query.order_by(Producto.nombre).all()

@router.get("/{producto_id}", response_model=ProductoOut)
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    producto = db.query(Producto).options(selectinload(Producto.imagenes)).filter(Producto.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto

@router.post("", response_model=ProductoOut, status_code=201)
def crear_producto(datos: ProductoCreate, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_admin)):
    producto = Producto(**datos.model_dump())
    db.add(producto)
    db.commit()
    db.refresh(producto)
    return producto

@router.put("/{producto_id}", response_model=ProductoOut)
def actualizar_producto(producto_id: int, datos: ProductoCreate, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_admin)):
    producto = db.query(Producto).filter(Producto.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    for campo, valor in datos.model_dump().items():
        setattr(producto, campo, valor)
    db.commit()
    db.refresh(producto)
    return producto

@router.delete("/{producto_id}", status_code=204)
def eliminar_producto(producto_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_admin)):
    producto = db.query(Producto).filter(Producto.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    urls = [img.url for img in producto.imagenes]
    db.delete(producto)
    db.commit()
    for url in urls:
        delete_upload(url)

def _poner_portada(db: Session, producto: Producto, imagen: ImagenProducto | None):
    """Deja una sola portada por producto y sincroniza producto.imagen_url."""
    db.query(ImagenProducto).filter(
        ImagenProducto.producto_id == producto.id, ImagenProducto.es_portada.is_(True)
    ).update({"es_portada": False})
    if imagen is not None:
        imagen.es_portada = True
    producto.imagen_url = imagen.url if imagen is not None else None


def _producto_o_404(db: Session, producto_id: int) -> Producto:
    producto = db.query(Producto).filter(Producto.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto


def _imagen_o_404(db: Session, producto_id: int, imagen_id: int) -> ImagenProducto:
    imagen = db.query(ImagenProducto).filter(
        ImagenProducto.id == imagen_id, ImagenProducto.producto_id == producto_id
    ).first()
    if not imagen:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    return imagen


@router.post("/{producto_id}/imagenes", response_model=ImagenProductoOut, status_code=201)
def subir_imagen_producto(
    producto_id: int,
    file: UploadFile = File(...),
    es_portada: bool = False,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_admin),
):
    """Agrega una imagen al final. La primera imagen de un producto queda como portada."""
    producto = _producto_o_404(db, producto_id)
    url = save_upload(file)
    ultimo_orden = db.query(func.max(ImagenProducto.orden)).filter(
        ImagenProducto.producto_id == producto_id
    ).scalar()
    tiene_portada = db.query(ImagenProducto.id).filter(
        ImagenProducto.producto_id == producto_id, ImagenProducto.es_portada.is_(True)
    ).first() is not None
    imagen = ImagenProducto(
        producto_id=producto_id, url=url, es_portada=False,
        orden=0 if ultimo_orden is None else ultimo_orden + 1,
    )
    db.add(imagen)
    db.flush()
    if es_portada or not tiene_portada:
        _poner_portada(db, producto, imagen)
    db.commit()
    db.refresh(imagen)
    return imagen


@router.put("/{producto_id}/imagenes/{imagen_id}/portada", response_model=ImagenProductoOut)
def marcar_portada(
    producto_id: int,
    imagen_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_admin),
):
    producto = _producto_o_404(db, producto_id)
    imagen = _imagen_o_404(db, producto_id, imagen_id)
    _poner_portada(db, producto, imagen)
    db.commit()
    db.refresh(imagen)
    return imagen


@router.delete("/{producto_id}/imagenes/{imagen_id}", status_code=204)
def eliminar_imagen_producto(
    producto_id: int,
    imagen_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_admin),
):
    producto = _producto_o_404(db, producto_id)
    imagen = _imagen_o_404(db, producto_id, imagen_id)
    url_borrada = imagen.url
    era_portada = imagen.es_portada or producto.imagen_url == url_borrada
    db.delete(imagen)
    db.flush()  # sin esto, la consulta siguiente aún vería la imagen borrada (autoflush=False)
    if era_portada:
        siguiente = db.query(ImagenProducto).filter(
            ImagenProducto.producto_id == producto_id
        ).order_by(ImagenProducto.orden, ImagenProducto.id).first()
        _poner_portada(db, producto, siguiente)
    db.commit()
    delete_upload(url_borrada)
