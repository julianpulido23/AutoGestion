import os
os.environ.setdefault("VERIFICAR_DOMINIO_CORREO", "0")  # las pruebas no consultan el DNS
import pytest
from app import create_app
from app.config import TestConfig
from app.services.notificador import NotificadorPantalla


def _limpiar_postgres():
    """Con TEST_DATABASE_URL las pruebas corren sobre PostgreSQL: cada prueba parte de una base limpia."""
    if TestConfig.DATABASE_URL:
        import psycopg
        with psycopg.connect(TestConfig.DATABASE_URL, autocommit=True) as c:
            c.execute("DROP TABLE IF EXISTS fotos, historial_estados, recordatorios, solicitudes, citas, compra_items, compras, proveedores, servicios_orden, notificaciones, "
                      "movimientos, detalle_consumo, ordenes, repuestos, vehiculos, clientes, usuarios CASCADE")


@pytest.fixture
def app():
    _limpiar_postgres()
    return create_app(TestConfig, NotificadorPantalla())


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def ag(app):
    return app.extensions["ag"]


@pytest.fixture
def token(client):
    r = client.post("/api/v1/auth/login", json={"correo": "admin@autogestion.com", "clave": "Admin123*"})
    return r.get_json()["token"]


@pytest.fixture
def auth(token):
    return {"Authorization": f"Bearer {token}"}
