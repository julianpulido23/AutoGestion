from flask import Blueprint

api_bp = Blueprint("api", __name__)

from . import auth, clientes, ordenes, inventario, notificaciones, reportes, compras, portal, citas, seguimiento  # noqa: E402,F401
