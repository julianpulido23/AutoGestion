from functools import wraps
from flask import current_app, g, request
from ..domain.excepciones import NoAutorizadoError, ProhibidoError, DatoInvalidoError


def ag():
    return current_app.extensions["ag"]


def requiere_jwt(roles=None):
    def deco(fn):
        @wraps(fn)
        def envoltura(*a, **kw):
            cab = request.headers.get("Authorization", "")
            if not cab.startswith("Bearer "):
                raise NoAutorizadoError("Falta el token de acceso (Authorization: Bearer).")
            g.usuario = ag().auth.verificar(cab[7:])
            # Sin roles explícitos el endpoint es del personal del taller: los clientes no entran.
            if (roles and g.usuario["rol"] not in roles) or (not roles and g.usuario["rol"] == CLIENTE):
                raise ProhibidoError("Su rol no tiene permiso para esta acción.")
            return fn(*a, **kw)
        return envoltura
    return deco


def cuerpo():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise DatoInvalidoError("El cuerpo de la solicitud debe ser JSON.")
    return datos


PROPIETARIO = "Propietario del taller"
CLIENTE = "Cliente"
MECANICO = "Mecánico de patio"
