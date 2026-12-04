from flask import jsonify, g
from . import api_bp
from .comun import ag, cuerpo, requiere_jwt


@api_bp.get("/health")
def health():
    return jsonify(estado="ok", servicio="AutoGestión API", version="1.0.0",
                   base_datos="postgresql" if ag().db.postgres else "sqlite")


@api_bp.post("/auth/login")
def login():
    d = cuerpo()
    token, usuario = ag().auth.login(d.get("correo"), d.get("clave"))
    return jsonify(token=token, tipo="Bearer", usuario=usuario)


@api_bp.get("/auth/me")
@requiere_jwt()
def yo():
    return jsonify(g.usuario)
