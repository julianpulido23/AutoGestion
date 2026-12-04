from flask import jsonify, Response
from . import api_bp
from .comun import ag, cuerpo, requiere_jwt, PROPIETARIO


@api_bp.get("/inventario")
@requiere_jwt()
def listar_inventario():
    return jsonify([r.to_dict() for r in ag().inventario.listar()])


@api_bp.post("/inventario")
@requiere_jwt(roles=[PROPIETARIO])
def crear_repuesto():
    return jsonify(ag().inventario.crear(cuerpo()).to_dict()), 201


@api_bp.put("/inventario/<int:rid>")
@requiere_jwt(roles=[PROPIETARIO])
def editar_repuesto(rid):
    return jsonify(ag().inventario.editar(rid, cuerpo()).to_dict())


@api_bp.post("/inventario/<int:rid>/entradas")
@requiere_jwt()
def entrada_repuesto(rid):
    d = cuerpo()
    return jsonify(ag().inventario.registrar_entrada(rid, d.get("cantidad"), d.get("referencia")).to_dict()), 201


@api_bp.post("/inventario/<int:rid>/salidas")
@requiere_jwt()
def salida_repuesto(rid):
    d = cuerpo()
    return jsonify(ag().inventario.descontarStock(rid, d.get("cantidad"), d.get("referencia") or "Ajuste manual").to_dict()), 201


@api_bp.get("/inventario/movimientos")
@requiere_jwt()
def movimientos():
    return jsonify(ag().inventario.movimientos())


@api_bp.get("/inventario/resumen")
@requiere_jwt()
def resumen_inventario():
    return jsonify(ag().inventario.resumen())


@api_bp.get("/inventario/export.csv")
@requiere_jwt()
def exportar_csv():
    return Response(ag().inventario.csv(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=inventario_autogestion.csv"})
