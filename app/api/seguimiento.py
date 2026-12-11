"""Aprobación de cotizaciones, fotos, calificación, recordatorios y panel de mecánicos."""
from flask import jsonify, g, request, redirect
from . import api_bp
from .comun import ag, cuerpo, requiere_jwt, PROPIETARIO, CLIENTE
from ..domain.excepciones import DominioError


# ---- Botones del correo (sin iniciar sesión, con enlace firmado) ------------------
@api_bp.get("/responder")
def responder_desde_correo():
    try:
        decision = ag().seguimiento.responder_por_enlace(request.args.get("t"))
        return redirect("/#cotizacion-" + ("aprobada" if decision == "Aprobada" else "rechazada"))
    except DominioError:
        return redirect("/#cotizacion-error")


@api_bp.get("/calificar")
def calificar_desde_correo():
    try:
        estrellas = ag().seguimiento.calificar_por_enlace(request.args.get("t"))
        return redirect(f"/#calificacion-{estrellas}")
    except DominioError:
        return redirect("/#calificacion-error")


# ---- Cliente, desde su cuenta -----------------------------------------------------
@api_bp.post("/mi-cuenta/ordenes/<int:oid>/aprobacion")
@requiere_jwt(roles=[CLIENTE])
def aprobar_orden(oid):
    d = cuerpo()
    return jsonify(ag().seguimiento.responder_orden(oid, d.get("decision"), d.get("nota", ""), g.usuario["cliente_id"]).to_dict())


@api_bp.post("/mi-cuenta/solicitudes/<int:sid>/aprobacion")
@requiere_jwt(roles=[CLIENTE])
def aprobar_solicitud(sid):
    return jsonify(ag().seguimiento.responder_solicitud(sid, cuerpo().get("decision"), g.usuario["cliente_id"]))


@api_bp.post("/mi-cuenta/ordenes/<int:oid>/calificacion")
@requiere_jwt(roles=[CLIENTE])
def calificar_orden(oid):
    d = cuerpo()
    return jsonify(ag().seguimiento.calificar(oid, d.get("estrellas"), d.get("comentario", ""), g.usuario["cliente_id"]).to_dict())


@api_bp.get("/mi-cuenta/ordenes/<int:oid>/fotos")
@requiere_jwt(roles=[CLIENTE])
def mis_fotos(oid):
    return jsonify(ag().seguimiento.fotos(oid, g.usuario["cliente_id"]))


# ---- Personal del taller ----------------------------------------------------------
@api_bp.get("/ordenes/<int:oid>/fotos")
@requiere_jwt()
def fotos_orden(oid):
    return jsonify(ag().seguimiento.fotos(oid))


@api_bp.post("/ordenes/<int:oid>/fotos")
@requiere_jwt()
def subir_foto(oid):
    d = cuerpo()
    return jsonify(ag().seguimiento.agregar_foto(oid, d.get("imagen"), d.get("tipo", "Ingreso"), d.get("nota", ""))), 201


@api_bp.delete("/ordenes/<int:oid>/fotos/<int:fid>")
@requiere_jwt()
def borrar_foto(oid, fid):
    return jsonify(ag().seguimiento.borrar_foto(oid, fid))


@api_bp.get("/ordenes/<int:oid>/historial")
@requiere_jwt()
def historial_orden(oid):
    return jsonify(ag().ordenes.ordenes.historial_estados(oid))


@api_bp.patch("/ordenes/<int:oid>/mecanico")
@requiere_jwt()
def asignar_mecanico(oid):
    return jsonify(ag().mecanicos.asignar(oid, cuerpo().get("mecanico_id")).to_dict())


@api_bp.get("/mecanicos")
@requiere_jwt()
def listar_mecanicos():
    return jsonify(ag().mecanicos.listar())


@api_bp.get("/mecanicos/panel")
@requiere_jwt()
def panel_mecanicos():
    return jsonify(ag().mecanicos.panel())


@api_bp.post("/mecanicos")
@requiere_jwt(roles=[PROPIETARIO])
def crear_mecanico():
    return jsonify(ag().mecanicos.crear(cuerpo())), 201


@api_bp.get("/recordatorios")
@requiere_jwt()
def resumen_recordatorios():
    return jsonify(ag().recordatorios.resumen())


@api_bp.post("/recordatorios/enviar")
@requiere_jwt()
def enviar_recordatorios():
    return jsonify(ag().recordatorios.ejecutar())
