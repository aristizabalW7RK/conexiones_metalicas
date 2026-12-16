import os
import tempfile
import warnings

# Forzar configuración de test ANTES de importar la app: las variables de entorno
# tienen prioridad sobre el .env, así los tests nunca tocan la base de producción.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["DEBUG"] = "true"
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="test-uploads-")
os.environ["SUPABASE_URL"] = ""  # nunca subir a Supabase real desde los tests
os.environ["SUPABASE_SERVICE_KEY"] = ""

from starlette.exceptions import StarletteDeprecationWarning

warnings.filterwarnings("ignore", category=StarletteDeprecationWarning)

import pytest
from starlette.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import Base, get_db
from main import app

TEST_DATABASE_URL = "sqlite://"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    database = TestSessionLocal()
    try:
        yield database
    finally:
        database.close()


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _get_token(resp):
    return resp.cookies.get("sesion_token")


_TEST_PASSWORD = "TestPass1!"


def _crear_sesion(client, nombre, email, es_admin=False):
    user_resp = client.post("/api/auth/registro", json={
        "nombre": nombre,
        "email": email,
        "password": _TEST_PASSWORD,
    }).json()
    db = TestSessionLocal()
    from backend.models.models import Usuario as UsuarioModel
    usuario = db.query(UsuarioModel).filter(UsuarioModel.id == user_resp["id"]).first()
    usuario.email_verificado = True  # en los tests se da por confirmado el correo
    usuario.es_admin = es_admin
    db.commit()
    db.close()
    resp = client.post("/api/auth/login", json={
        "email": email,
        "password": _TEST_PASSWORD,
    })
    token = _get_token(resp)
    return {
        "headers": {"Authorization": f"Bearer {token}"},
        "user_id": user_resp["id"],
    }


@pytest.fixture
def auth_headers(client):
    result = _crear_sesion(client, "Admin", "admin@test.com", es_admin=True)
    return result["headers"]


@pytest.fixture
def auth_data(client):
    return _crear_sesion(client, "Normal User", "normal@test.com")


@pytest.fixture
def admin_data(client):
    return _crear_sesion(client, "Admin", "admin@test.com", es_admin=True)
