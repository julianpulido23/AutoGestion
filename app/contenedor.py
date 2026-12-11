"""Composición de dependencias (inyección manual: cada servicio recibe sus colaboradores)."""
import logging
import os
from .persistence.db import Database
from .persistence.seed import sembrar, sembrar_complementos
from .persistence import repositorios as R
from .services.notificador import NotificadorMultiCanal, CanalCorreo
from .services.notificacion_service import NotificacionService
from .services.inventario_service import InventarioService
from .services.cliente_service import ClienteService
from .services.orden_service import OrdenService
from .services.auth_service import AuthService
from .services.reporte_service import ReporteService
from .services.compra_service import CompraService
from .services.cita_service import CitaService
from .services.portal_service import PortalService
from .services.seguimiento_service import SeguimientoService
from .services.recordatorio_service import RecordatorioService
from .services.mecanico_service import MecanicoService


class Contenedor:
    def __init__(self, config, notificador=None, correo=None):
        self.db = Database(config["DATABASE"], config.get("DATABASE_URL"))
        if not self.db.postgres and os.environ.get("RENDER"):
            logging.getLogger("autogestion").warning(
                "SIN POSTGRESQL: los datos están en SQLite temporal y se borran al reiniciar. Configure DATABASE_URL.")
        self.db.crear_esquema()
        if config.get("SEED_DEMO", True) and self.db.vacia():
            sembrar(self.db)
        if config.get("SEED_DEMO", True):
            sembrar_complementos(self.db)
        clientes, vehiculos = R.ClienteRepositorio(self.db), R.VehiculoRepositorio(self.db)
        repuestos, ordenes = R.RepuestoRepositorio(self.db), R.OrdenRepositorio(self.db)
        correo = correo if correo is not None else CanalCorreo()
        self.notificaciones = NotificacionService(R.NotificacionRepositorio(self.db), notificador or NotificadorMultiCanal(),
                                                  correo=correo)
        self.inventario = InventarioService(repuestos, self.db)
        self.notificaciones.nombres_repuestos = lambda: {r.id: (r.codigo, r.nombre) for r in self.inventario.listar()}
        self.clientes = ClienteService(clientes, vehiculos, ordenes, self.db)
        self.ordenes = OrdenService(ordenes, vehiculos, clientes, self.inventario, self.notificaciones, self.db,
                                    registro_clientes=self.clientes)
        self.compras = CompraService(R.ProveedorRepositorio(self.db), R.CompraRepositorio(self.db), self.inventario, self.db)
        self.auth = AuthService(R.UsuarioRepositorio(self.db), config["SECRET_KEY"], config.get("JWT_HORAS", 8), clientes, vehiculos)
        self.auth.registro_clientes = self.clientes
        self.auth.correo = correo
        self.citas = CitaService(self.db, clientes, vehiculos, self.clientes, self.ordenes, self.auth, self.notificaciones)
        self.portal = PortalService(self.db, clientes, vehiculos, ordenes, self.inventario, self.notificaciones)
        self.reportes = ReporteService(ordenes, self.inventario, self.compras)
        self.seguimiento = SeguimientoService(self.db, ordenes, vehiculos, clientes, self.notificaciones, config["SECRET_KEY"])
        self.notificaciones.enlaces = self.seguimiento
        self.recordatorios = RecordatorioService(self.db, clientes, vehiculos, self.notificaciones)
        self.mecanicos = MecanicoService(self.db, self.auth.usuarios, ordenes)
        self.repos = {"clientes": clientes, "vehiculos": vehiculos}
