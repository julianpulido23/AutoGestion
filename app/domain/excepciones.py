class DominioError(Exception):
    status = 400
    codigo = "error_dominio"


class DatoInvalidoError(DominioError):
    status = 400
    codigo = "dato_invalido"


class NoEncontradoError(DominioError):
    status = 404
    codigo = "no_encontrado"


class DuplicadoError(DominioError):
    status = 409
    codigo = "duplicado"


class StockInsuficienteError(DominioError):
    status = 409
    codigo = "stock_insuficiente"


class ConfirmacionRequeridaError(DominioError):
    status = 409
    codigo = "requiere_confirmacion"


class NoAutorizadoError(DominioError):
    status = 401
    codigo = "no_autorizado"


class ProhibidoError(DominioError):
    status = 403
    codigo = "prohibido"
