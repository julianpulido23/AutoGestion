"""Composición de dependencias (inyección manual: cada servicio recibe sus colaboradores)."""
from .persistence.db import Database
from .persistence.seed import sembrar
from .persistence import repositorios as R
from .services.notificador import NotificadorPantalla
from .services.notificacion_service import NotificacionService
from .services.inventario_service import InventarioService
from .services.cliente_service import ClienteService
from .services.orden_service import OrdenService
from .services.auth_service import AuthService
from .services.reporte_service import ReporteService


class Contenedor:
    def __init__(self, config, notificador=None):
        self.db = Database(config["DATABASE"], config.get("DATABASE_URL"))
        self.db.crear_esquema()
        if config.get("SEED_DEMO", True) and self.db.vacia():
            sembrar(self.db)
        clientes, vehiculos = R.ClienteRepositorio(self.db), R.VehiculoRepositorio(self.db)
        repuestos, ordenes = R.RepuestoRepositorio(self.db), R.OrdenRepositorio(self.db)
        self.notificaciones = NotificacionService(R.NotificacionRepositorio(self.db), notificador or NotificadorPantalla())
        self.inventario = InventarioService(repuestos, self.db)
        self.clientes = ClienteService(clientes, vehiculos, ordenes, self.db)
        self.ordenes = OrdenService(ordenes, vehiculos, clientes, self.inventario, self.notificaciones, self.db)
        self.auth = AuthService(R.UsuarioRepositorio(self.db), config["SECRET_KEY"], config.get("JWT_HORAS", 8))
        self.reportes = ReporteService(ordenes, self.inventario)
        self.repos = {"clientes": clientes, "vehiculos": vehiculos}
