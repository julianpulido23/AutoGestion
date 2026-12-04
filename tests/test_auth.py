"""Pruebas del póster · Autenticación y HTTPS (bcrypt + JWT)."""
from app import create_app
from app.config import TestConfig


def test_contrasenas_guardadasConBcrypt(ag):
    u = ag.db.one("SELECT password_hash FROM usuarios WHERE correo='admin@autogestion.com'")
    assert u["password_hash"].startswith("$2b$")
    assert "Admin123*" not in u["password_hash"]


def test_login_valido_entregaJWT(client):
    r = client.post("/api/v1/auth/login", json={"correo": "admin@autogestion.com", "clave": "Admin123*"})
    assert r.status_code == 200
    assert r.get_json()["token"].count(".") == 2


def test_login_claveIncorrecta_devuelve401(client):
    r = client.post("/api/v1/auth/login", json={"correo": "admin@autogestion.com", "clave": "mal"})
    assert r.status_code == 401


def test_endpointProtegido_sinToken_devuelve401(client):
    assert client.get("/api/v1/ordenes").status_code == 401
    assert client.get("/api/v1/inventario", headers={"Authorization": "Bearer token.falso.x"}).status_code == 401


def test_endpointProtegido_conToken_devuelve200(client, auth):
    assert client.get("/api/v1/inventario", headers=auth).status_code == 200


def test_https_forzado_redirigeYAgregaHSTS(app):
    class Prod(TestConfig):
        FORCE_HTTPS = True
    c = create_app(Prod).test_client()
    r = c.get("/api/v1/inventario")
    assert r.status_code == 301 and r.headers["Location"].startswith("https://")
    assert c.get("/api/v1/health").status_code == 200  # chequeo de salud interno de Render
    r = c.get("/api/v1/health", headers={"X-Forwarded-Proto": "https"})
    assert r.status_code == 200
    assert "max-age" in r.headers["Strict-Transport-Security"]
