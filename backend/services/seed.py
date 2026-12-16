"""Datos iniciales. Se ejecuta a mano, una vez, contra la base que indique DATABASE_URL:

    python -m backend.services.seed

Es idempotente: si algo ya existe, no lo duplica.
- Crea el administrador con ADMIN_EMAIL / ADMIN_PASSWORD si no existe ningún admin.
- Crea las categorías y las obras de ejemplo, subiendo sus fotos (desde uploads_data/)
  al almacenamiento configurado (Supabase Storage o disco local).
"""
import os
import sys

from pydantic import ValidationError
from sqlalchemy import func

from backend.core.config import settings
from backend.core.database import SessionLocal
from backend.core.security import hash_password
from backend.models.models import Categoria, ImagenObra, Obra, Usuario
from backend.schemas.schemas import LoginSchema
from backend.services.file_service import guardar_imagen, procesar_imagen

CARPETA_IMAGENES = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads_data")

CATEGORIAS = [
    {"nombre": "Barandas", "descripcion": "Barandas metálicas para interiores y exteriores"},
    {"nombre": "Rejas", "descripcion": "Rejas de seguridad para hogar y negocio"},
    {"nombre": "Puertas", "descripcion": "Puertas metálicas a medida"},
    {"nombre": "Estructuras", "descripcion": "Estructuras metálicas para construcción"},
    {"nombre": "Otros", "descripcion": "Diseños artísticos personalizados"},
]

OBRAS = [
    {"categoria": "Barandas", "titulo": "Baranda Moderna", "descripcion": "Baranda en acero con pasamanos de madera para interior residencial.", "imagen": "barandas1.jpg"},
    {"categoria": "Rejas", "titulo": "Reja de Seguridad", "descripcion": "Reja para ventana con diseño de líneas rectas, acabado en pintura electrostática.", "imagen": "rejas1.jpg"},
    {"categoria": "Puertas", "titulo": "Puerta Principal", "descripcion": "Puerta de acceso principal con detalles decorativos y cerradura de seguridad.", "imagen": "puertas1.jpg"},
    {"categoria": "Puertas", "titulo": "Puerta de Garaje", "descripcion": "Puerta corrediza para garaje con estructura reforzada.", "imagen": "puertas2.jpg"},
    {"categoria": "Estructuras", "titulo": "Estructura Metálica", "descripcion": "Estructura para cubierta de área social con vigas de acero.", "imagen": "estructura1.jpg"},
]


def seed_admin(db) -> None:
    if db.query(Usuario).filter(Usuario.es_admin.is_(True)).first():
        print("  = Ya existe un administrador, no se modifica")
        return
    if not settings.ADMIN_EMAIL or not settings.ADMIN_PASSWORD:
        print("  ! Falta ADMIN_EMAIL o ADMIN_PASSWORD en el .env: no se creó el administrador")
        return
    email = settings.ADMIN_EMAIL.lower().strip()
    try:
        # Mismo validador que el login: si no pasa aquí, el admin nunca podría entrar.
        LoginSchema(email=email, password=settings.ADMIN_PASSWORD)
    except ValidationError:
        print(f"  ! ADMIN_EMAIL no es un email válido ({email}): no se creó el administrador")
        return
    existente = db.query(Usuario).filter(func.lower(Usuario.email) == email).first()
    if existente:
        existente.es_admin = True
        existente.email_verificado = True
        print(f"  ✓ Usuario existente promovido a administrador: {email}")
    else:
        db.add(Usuario(
            nombre="Administrador",
            email=email,
            password_hash=hash_password(settings.ADMIN_PASSWORD),
            es_admin=True,
            email_verificado=True,
        ))
        print(f"  ✓ Administrador creado: {email}")
    db.commit()


def seed_categorias(db) -> dict[str, Categoria]:
    categorias = {}
    for datos in CATEGORIAS:
        cat = db.query(Categoria).filter(Categoria.nombre == datos["nombre"]).first()
        if not cat:
            cat = Categoria(**datos)
            db.add(cat)
            print(f"  + Categoría: {datos['nombre']}")
        categorias[datos["nombre"]] = cat
    db.commit()
    return categorias


def seed_obras(db, categorias: dict[str, Categoria]) -> None:
    for datos in OBRAS:
        if db.query(Obra).filter(Obra.titulo == datos["titulo"]).first():
            continue
        ruta = os.path.join(CARPETA_IMAGENES, datos["imagen"])
        if not os.path.isfile(ruta):
            print(f"  ! No se encontró {ruta}, se omite la obra {datos['titulo']}")
            continue
        with open(ruta, "rb") as f:
            url = guardar_imagen(procesar_imagen(f.read()))
        obra = Obra(
            categoria_id=categorias[datos["categoria"]].id,
            titulo=datos["titulo"],
            descripcion=datos["descripcion"],
            ubicacion="Armenia, Quindío",
        )
        db.add(obra)
        db.flush()
        db.add(ImagenObra(obra_id=obra.id, url=url, es_portada=True, orden=0))
        db.commit()
        print(f"  + Obra: {datos['titulo']}")


def run_all() -> None:
    destino = "Supabase Storage" if settings.usa_supabase_storage else f"disco local ({settings.UPLOAD_DIR})"
    print(f"Imágenes → {destino}")
    db = SessionLocal()
    try:
        seed_admin(db)
        categorias = seed_categorias(db)
        seed_obras(db, categorias)
    finally:
        db.close()


if __name__ == "__main__":
    print("Ejecutando seed...")
    try:
        run_all()
    except Exception as e:  # noqa: BLE001
        print(f"✗ El seed falló: {e}")
        sys.exit(1)
    print("¡Seed completado!")
