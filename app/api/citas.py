"""Citas: agendar es público (página de inicio); el taller las gestiona; el cliente ve las suyas."""
from flask import jsonify, g
from . import api_bp
from .comun import ag, cuerpo, requiere_jwt, CLIENTE


@api_bp.get("/citas/disponibilidad")
def disponibilidad_citas():
    return jsonify(ag().citas.disponibilidad())


@api_bp.post("/citas")
def agendar_cita():
    return jsonify(ag().citas.agendar(cuerpo())), 201


@api_bp.get("/citas")
@requiere_jwt()
def listar_citas():
    return jsonify(ag().citas.listar())


@api_bp.patch("/citas/<int:cid>/estado")
@requiere_jwt()
def estado_cita(cid):
    return jsonify(ag().citas.cambiar_estado(cid, cuerpo().get("estado")))


@api_bp.post("/citas/<int:cid>/orden")
@requiere_jwt()
def cita_a_orden(cid):
    return jsonify(ag().citas.convertir_en_orden(cid, cuerpo())), 201


@api_bp.get("/mi-cuenta/citas")
@requiere_jwt(roles=[CLIENTE])
def mis_citas():
    return jsonify(ag().citas.listar(g.usuario["cliente_id"]))


@api_bp.post("/mi-cuenta/citas")
@requiere_jwt(roles=[CLIENTE])
def agendar_mi_cita():
    return jsonify(ag().citas.agendar_cliente(g.usuario["cliente_id"], cuerpo())), 201
