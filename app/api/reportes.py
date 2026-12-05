from flask import jsonify, request
from . import api_bp
from .comun import ag, requiere_jwt


@api_bp.get("/reportes")
@requiere_jwt()
def reportes():
    return jsonify(ag().reportes.generar())


@api_bp.get("/reportes/mensual")
@requiere_jwt()
def reporte_mensual():
    return jsonify(ag().reportes.mensual(request.args.get("mes")))
