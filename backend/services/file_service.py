"""Subida y borrado de imágenes.

Toda imagen se valida (JPEG/PNG/WEBP reales), se redimensiona, se le quitan los
metadatos (EXIF/GPS) y se guarda como WEBP. El destino depende de la configuración:
- Supabase Storage, si SUPABASE_URL y SUPABASE_SERVICE_KEY están definidas (producción).
- Disco local en UPLOAD_DIR, servido en /uploads (desarrollo y tests).
"""
import io
import logging
import os
import uuid

import httpx
from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.core.config import settings

logger = logging.getLogger(__name__)

FORMATOS_PERMITIDOS = {"JPEG", "PNG", "WEBP"}
LADO_MAXIMO_PX = 2000
CALIDAD_WEBP = 85
PREFIJO_LOCAL = "/uploads/"


def _leer_con_limite(file: UploadFile, max_bytes: int) -> bytes:
    datos = file.file.read(max_bytes + 1)
    if len(datos) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"La imagen supera el tamaño máximo de {settings.MAX_UPLOAD_MB} MB",
        )
    if not datos:
        raise HTTPException(status_code=400, detail="El archivo está vacío")
    return datos


def procesar_imagen(datos: bytes) -> bytes:
    """Valida la imagen y la devuelve recodificada como WEBP."""
    try:
        with Image.open(io.BytesIO(datos)) as verificacion:
            formato = verificacion.format
            verificacion.verify()
        if formato not in FORMATOS_PERMITIDOS:
            raise HTTPException(status_code=400, detail="Formato no permitido. Usa JPG, PNG o WEBP")

        with Image.open(io.BytesIO(datos)) as imagen:
            imagen = ImageOps.exif_transpose(imagen)
            imagen.thumbnail((LADO_MAXIMO_PX, LADO_MAXIMO_PX))
            if imagen.mode not in ("RGB", "RGBA"):
                imagen = imagen.convert("RGBA" if "A" in imagen.getbands() else "RGB")
            salida = io.BytesIO()
            imagen.save(salida, "WEBP", quality=CALIDAD_WEBP)
            return salida.getvalue()
    except HTTPException:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError):
        raise HTTPException(status_code=400, detail="El archivo no es una imagen válida")


# --- Supabase Storage ---

def _supabase_headers() -> dict[str, str]:
    key = settings.SUPABASE_SERVICE_KEY
    return {"apikey": key, "Authorization": f"Bearer {key}"}


def _supabase_base() -> str:
    return f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1"


def _prefijo_publico_supabase() -> str:
    return f"{_supabase_base()}/object/public/{settings.SUPABASE_BUCKET}/"


def _subir_a_supabase(nombre: str, contenido: bytes) -> str:
    resp = httpx.post(
        f"{_supabase_base()}/object/{settings.SUPABASE_BUCKET}/{nombre}",
        content=contenido,
        headers={**_supabase_headers(), "Content-Type": "image/webp", "Cache-Control": "max-age=31536000"},
        timeout=30,
    )
    if resp.status_code >= 400:
        logger.error("Error subiendo a Supabase Storage (%s): %s", resp.status_code, resp.text[:300])
        raise HTTPException(status_code=502, detail="No se pudo guardar la imagen. Intenta de nuevo.")
    return _prefijo_publico_supabase() + nombre


def _borrar_de_supabase(nombre: str) -> None:
    resp = httpx.request(
        "DELETE",
        f"{_supabase_base()}/object/{settings.SUPABASE_BUCKET}",
        json={"prefixes": [nombre]},
        headers=_supabase_headers(),
        timeout=30,
    )
    if resp.status_code >= 400:
        logger.warning("No se pudo borrar %s de Supabase (%s): %s", nombre, resp.status_code, resp.text[:300])


# --- API pública del módulo ---

def guardar_imagen(contenido_webp: bytes) -> str:
    """Guarda una imagen ya procesada y devuelve su URL pública."""
    nombre = f"{uuid.uuid4()}.webp"
    if settings.usa_supabase_storage:
        return _subir_a_supabase(nombre, contenido_webp)
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    with open(os.path.join(settings.UPLOAD_DIR, nombre), "wb") as f:
        f.write(contenido_webp)
    return PREFIJO_LOCAL + nombre


def save_upload(file: UploadFile) -> str:
    datos = _leer_con_limite(file, settings.MAX_UPLOAD_MB * 1024 * 1024)
    return guardar_imagen(procesar_imagen(datos))


def delete_upload(url: str) -> None:
    """Borra el archivo de una imagen. Nunca lanza error: si falla, solo queda huérfano."""
    try:
        if settings.usa_supabase_storage and url.startswith(_prefijo_publico_supabase()):
            _borrar_de_supabase(url.removeprefix(_prefijo_publico_supabase()))
        elif url.startswith(PREFIJO_LOCAL):
            nombre = os.path.basename(url)
            ruta = os.path.join(settings.UPLOAD_DIR, nombre)
            if os.path.isfile(ruta):
                os.remove(ruta)
    except Exception as e:  # noqa: BLE001
        logger.warning("No se pudo borrar la imagen %s: %s", url, e)
