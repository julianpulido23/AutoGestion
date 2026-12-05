from flask import jsonify
from . import api_bp
from .comun import ag, requiere_jwt


@api_bp.get("/notificaciones")
@requiere_jwt()
def listar_notificaciones():
    return jsonify(ag().notificaciones.listar())


@api_bp.patch("/notificaciones/<int:nid>/leida")
@requiere_jwt()
def leer_notificacion(nid):
    ag().notificaciones.marcar_leida(nid)
    return jsonify(ok=True)


@api_bp.post("/notificaciones/marcar-todas")
@requiere_jwt()
def leer_todas():
    ag().notificaciones.marcar_todas()
    return jsonify(ok=True)


@api_bp.get("/notificaciones/canales")
@requiere_jwt()
def canales_notificacion():
    return jsonify(ag().notificaciones.canales())
