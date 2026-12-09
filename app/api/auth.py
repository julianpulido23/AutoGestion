import os
from flask import jsonify, g
from . import api_bp
from .comun import ag, cuerpo, requiere_jwt, PROPIETARIO, MECANICO, CLIENTE


@api_bp.get("/health")
def health():
    postgres = ag().db.postgres
    datos = dict(estado="ok", servicio="AutoGestión API", version="1.1.0", base_datos="postgresql" if postgres else "sqlite")
    if not postgres and os.environ.get("RENDER"):
        datos["aviso"] = ("Base temporal: en Render los datos se borran al reiniciar. "
                          "Conecte PostgreSQL con la variable DATABASE_URL.")
    return jsonify(datos)


@api_bp.post("/auth/login")
def login():
    d = cuerpo()
    token, usuario = ag().auth.login(d.get("correo"), d.get("clave"))
    return jsonify(token=token, tipo="Bearer", usuario=usuario)


@api_bp.post("/auth/registro")
def registro_cliente():
    token, usuario = ag().auth.registrar_cliente(cuerpo())
    return jsonify(token=token, tipo="Bearer", usuario=usuario), 201


@api_bp.post("/auth/recuperar")
def recuperar_clave():
    return jsonify(ag().auth.recuperar_clave(cuerpo()))


@api_bp.get("/auth/me")
@requiere_jwt(roles=[PROPIETARIO, MECANICO, CLIENTE])
def yo():
    return jsonify(g.usuario)
