from flask import jsonify
from . import api_bp
from .comun import ag, requiere_jwt


@api_bp.get("/reportes")
@requiere_jwt()
def reportes():
    return jsonify(ag().reportes.generar())
