from flask import jsonify
from . import api_bp
from .comun import ag, cuerpo, requiere_jwt


@api_bp.get("/clientes")
@requiere_jwt()
def listar_clientes():
    return jsonify(ag().clientes.listar())


@api_bp.post("/clientes")
@requiere_jwt()
def registrar_cliente():
    return jsonify(ag().clientes.registrar(cuerpo())), 201


@api_bp.get("/clientes/<int:cid>")
@requiere_jwt()
def ficha_cliente(cid):
    return jsonify(ag().clientes.ficha(cid))


@api_bp.put("/clientes/<int:cid>/firma")
@requiere_jwt()
def firma_cliente(cid):
    return jsonify(ag().clientes.capturar_firma(cid, cuerpo().get("firma")))


@api_bp.get("/vehiculos/<placa>/historial")
@requiere_jwt()
def historial_placa(placa):
    v, c, ords = ag().ordenes.historial(placa)
    return jsonify(vehiculo=v.to_dict(), cliente=c.to_dict(), ordenes=[o.to_dict() for o in ords])
