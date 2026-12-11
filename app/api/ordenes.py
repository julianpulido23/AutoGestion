from flask import jsonify, g
from . import api_bp
from .comun import ag, cuerpo, requiere_jwt


@api_bp.get("/ordenes")
@requiere_jwt()
def listar_ordenes():
    return jsonify([o.to_dict() for o in ag().ordenes.listar()])


@api_bp.post("/ordenes")
@requiere_jwt()
def crear_orden():
    d = {k: v for k, v in cuerpo().items() if not k.startswith("_")}
    d["_usuario"] = g.usuario["nombre"]
    if g.usuario["rol"] == "Mecánico de patio":
        d["_mecanico_id"] = g.usuario["id"]
    return jsonify(ag().ordenes.crearOrden(d).to_dict()), 201


@api_bp.get("/ordenes/<int:oid>")
@requiere_jwt()
def ver_orden(oid):
    return jsonify(ag().ordenes.obtener(oid).to_dict())


@api_bp.patch("/ordenes/<int:oid>/estado")
@requiere_jwt()
def estado_orden(oid):
    d = cuerpo()
    return jsonify(ag().ordenes.cambiar_estado(oid, d.get("estado"), bool(d.get("confirmar_sin_consumos")), g.usuario).to_dict())


@api_bp.post("/ordenes/<int:oid>/repuestos")
@requiere_jwt()
def repuesto_orden(oid):
    d = cuerpo()
    return jsonify(ag().ordenes.agregar_repuesto(oid, d.get("repuesto_id"), d.get("cantidad", 1)).to_dict()), 201


@api_bp.post("/ordenes/<int:oid>/servicios")
@requiere_jwt()
def servicio_orden(oid):
    d = cuerpo()
    return jsonify(ag().ordenes.agregar_servicio(oid, d.get("descripcion"), d.get("valor")).to_dict()), 201


@api_bp.post("/ordenes/<int:oid>/factura")
@requiere_jwt()
def factura_orden(oid):
    return jsonify(ag().ordenes.facturar(oid).to_dict())


@api_bp.post("/ordenes/<int:oid>/enviar")
@requiere_jwt()
def enviar_documento_orden(oid):
    """Envía la cotización o la factura en PDF al correo del cliente."""
    return jsonify(ag().ordenes.enviar_documento(oid, cuerpo().get("tipo", "cotizacion")))


@api_bp.delete("/ordenes/<int:oid>/servicios/<int:sid>")
@requiere_jwt()
def quitar_servicio_orden(oid, sid):
    return jsonify(ag().ordenes.quitar_servicio(oid, sid).to_dict())


@api_bp.delete("/ordenes/<int:oid>/repuestos/<int:did>")
@requiere_jwt()
def quitar_repuesto_orden(oid, did):
    """Quita un repuesto puesto por error; las unidades vuelven al inventario."""
    return jsonify(ag().ordenes.quitar_repuesto(oid, did).to_dict())
