from flask import jsonify
from . import api_bp
from .comun import ag, cuerpo, requiere_jwt, PROPIETARIO


@api_bp.get("/proveedores")
@requiere_jwt()
def listar_proveedores():
    return jsonify(ag().compras.listar_proveedores())


@api_bp.post("/proveedores")
@requiere_jwt(roles=[PROPIETARIO])
def crear_proveedor():
    return jsonify(ag().compras.crear_proveedor(cuerpo()).to_dict()), 201


@api_bp.put("/proveedores/<int:pid>")
@requiere_jwt(roles=[PROPIETARIO])
def editar_proveedor(pid):
    return jsonify(ag().compras.editar_proveedor(pid, cuerpo()).to_dict())


@api_bp.get("/compras")
@requiere_jwt()
def listar_compras():
    return jsonify(ag().compras.listar())


@api_bp.get("/compras/resumen")
@requiere_jwt()
def resumen_compras():
    return jsonify(ag().compras.resumen())


@api_bp.post("/compras")
@requiere_jwt(roles=[PROPIETARIO])
def registrar_compra():
    return jsonify(ag().compras.registrar_compra(cuerpo())), 201


@api_bp.get("/compras/<int:cid>")
@requiere_jwt()
def ver_compra(cid):
    return jsonify(ag().compras.obtener(cid))
