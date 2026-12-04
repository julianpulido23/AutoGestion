from datetime import datetime


def ahora() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def hoy() -> str:
    return datetime.now().strftime("%Y-%m-%d")
