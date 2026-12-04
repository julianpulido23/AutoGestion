"""Configuración de AutoGestión (12-factor: todo sale de variables de entorno)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "cambia-esta-clave-en-produccion-minimo-32-caracteres")
    DATABASE = os.environ.get("DATABASE_PATH", str(BASE_DIR / "instance" / "autogestion.db"))
    # Si existe DATABASE_URL (PostgreSQL de Render), se usa como base de datos permanente.
    DATABASE_URL = os.environ.get("DATABASE_URL") or None
    JWT_HORAS = int(os.environ.get("JWT_HORAS", "8"))
    # En producción (Render/Railway) se activa para forzar HTTPS/TLS 1.2+ detrás del proxy.
    FORCE_HTTPS = os.environ.get("FORCE_HTTPS", "0") == "1"
    SEED_DEMO = os.environ.get("SEED_DEMO", "1") == "1"
    TESTING = False


class TestConfig(Config):
    TESTING = True
    DATABASE = ":memory:"
    DATABASE_URL = os.environ.get("TEST_DATABASE_URL") or None
    SECRET_KEY = "clave-de-pruebas-autogestion-32-bytes-min"
