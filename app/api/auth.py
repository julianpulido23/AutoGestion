import os
from flask import jsonify, g, request, redirect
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
    confirmacion = ag().auth.enviar_confirmacion(usuario["id"], request.host_url)
    return jsonify(token=token, tipo="Bearer", usuario=usuario, confirmacion=confirmacion), 201


@api_bp.get("/auth/confirmar")
def confirmar_correo():
    ok = ag().auth.confirmar(request.args.get("t"))
    return redirect("/#correo-confirmado" if ok else "/#correo-no-confirmado")


@api_bp.post("/auth/confirmacion")
@requiere_jwt(roles=[CLIENTE])
def reenviar_confirmacion():
    return jsonify(confirmacion=ag().auth.enviar_confirmacion(g.usuario["id"], request.host_url))


@api_bp.post("/auth/recuperar")
def recuperar_clave():
    return jsonify(ag().auth.recuperar_clave(cuerpo()))


@api_bp.post("/auth/olvido")
def olvido_clave():
    """Paso 1: el usuario escribe su correo (o cédula o placa) y le llega un enlace."""
    d = cuerpo()
    return jsonify(ag().auth.olvido_clave(d.get("correo") or d.get("ident"), request.host_url))


@api_bp.post("/auth/restablecer/revisar")
def revisar_enlace():
    return jsonify(ag().auth.revisar_enlace(cuerpo().get("token")))


@api_bp.post("/auth/restablecer")
def restablecer_clave():
    """Paso 2: desde el enlace del correo escribe la contraseña nueva y entra a su cuenta."""
    d = cuerpo()
    token, usuario = ag().auth.restablecer_clave(d.get("token"), d.get("clave"))
    return jsonify(token=token, tipo="Bearer", usuario=usuario)


@api_bp.get("/auth/me")
@requiere_jwt(roles=[PROPIETARIO, MECANICO, CLIENTE])
def yo():
    return jsonify(g.usuario)
