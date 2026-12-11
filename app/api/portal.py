"""Portal del cliente: cada cliente ve solo sus vehículos, sus órdenes y sus avisos."""
from flask import jsonify, g
from . import api_bp
from .comun import ag, cuerpo, requiere_jwt, CLIENTE


@api_bp.get("/mi-cuenta")
@requiere_jwt(roles=[CLIENTE])
def mi_cuenta():
    a = ag()
    ficha = a.clientes.ficha(g.usuario["cliente_id"])
    nombres = {r.id: (r.codigo, r.nombre) for r in a.inventario.listar()}
    for o in ficha["ordenes"]:
        for d in o["detalles"]:
            d["codigo"], d["repuesto"] = nombres.get(d["repuesto_id"], ("", "Repuesto"))
    ficha.pop("firma", None)
    ficha["solicitudes"] = a.portal.listar(g.usuario["cliente_id"])
    ficha["citas"] = a.citas.listar(g.usuario["cliente_id"])
    ficha["notificaciones"] = a.notificaciones.repo.de_cliente(g.usuario["cliente_id"])
    from ..services.seguimiento_service import dias_garantia
    ficha["garantia_dias"] = dias_garantia()
    return jsonify(ficha)


@api_bp.get("/consulta/<placa>")
def consulta_publica(placa):
    """Consultar orden desde la página de inicio, solo con la placa."""
    return jsonify(ag().portal.consultar_placa(placa))


@api_bp.post("/mi-cuenta/vehiculos")
@requiere_jwt(roles=[CLIENTE])
def agregar_mi_vehiculo():
    return jsonify(ag().portal.agregar_vehiculo(g.usuario["cliente_id"], cuerpo())), 201


@api_bp.get("/mi-cuenta/catalogo")
@requiere_jwt(roles=[CLIENTE])
def catalogo_cliente():
    return jsonify(ag().portal.catalogo())


@api_bp.post("/mi-cuenta/solicitudes")
@requiere_jwt(roles=[CLIENTE])
def solicitar_cotizacion():
    return jsonify(ag().portal.solicitar(g.usuario["cliente_id"], cuerpo())), 201


@api_bp.get("/solicitudes")
@requiere_jwt()
def listar_solicitudes():
    return jsonify(ag().portal.listar())


@api_bp.post("/solicitudes/<int:sid>/respuesta")
@requiere_jwt()
def responder_solicitud(sid):
    return jsonify(ag().portal.responder(sid, cuerpo()))


@api_bp.post("/mi-cuenta/ordenes/<int:oid>/enviar")
@requiere_jwt(roles=[CLIENTE])
def enviarme_documento(oid):
    """El cliente se manda a su correo la cotización o la factura de una de sus órdenes."""
    return jsonify(ag().ordenes.enviar_documento(oid, cuerpo().get("tipo", "cotizacion"), g.usuario["cliente_id"]))
