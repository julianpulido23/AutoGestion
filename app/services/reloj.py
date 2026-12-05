"""Hora del taller (Colombia por defecto), sin depender de la zona horaria del servidor."""
import os
from datetime import datetime
from zoneinfo import ZoneInfo

ZONA = ZoneInfo(os.environ.get("ZONA_HORARIA", "America/Bogota"))


def ahora() -> str:
    return datetime.now(ZONA).strftime("%Y-%m-%d %H:%M")


def hoy() -> str:
    return datetime.now(ZONA).strftime("%Y-%m-%d")
