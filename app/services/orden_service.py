"""OrdenDeServicio: creación por placa, consumo de repuestos y flujo de estados."""
from .reloj import ahora, hoy
from .cliente_service import normalizar_placa
from ..domain.modelos import OrdenDeServicio, DetalleConsumo, ESTADOS, EN_DIAGNOSTICO, EN_REPARACION, LISTO_ENTREGA
from ..domain.excepciones import DatoInvalidoError, NoEncontradoError, ConfirmacionRequeridaError


class OrdenService:
    def __init__(self, ordenes, vehiculos, clientes, inventario, notificaciones, db):
        self.ordenes = ordenes
        self.vehiculos = vehiculos
        self.clientes = clientes
        self.inventario = inventario
        self.notificaciones = notificaciones
        self.db = db

    def crearOrden(self, datos: dict) -> OrdenDeServicio:
        placa = normalizar_placa(datos.get("placa", ""))
        if not placa:
            raise DatoInvalidoError("La placa es obligatoria.")
        vehiculo = self.vehiculos.por_placa(placa)
        if not vehiculo:
            raise NoEncontradoError(f"La placa {placa} no está registrada. Registre primero el cliente y su vehículo.")
        diagnostico = str(datos.get("diagnostico", "")).strip()
        if not diagnostico:
            raise DatoInvalidoError("El diagnóstico inicial es obligatorio.")
        estado = datos.get("estado") or EN_DIAGNOSTICO
        if estado not in (EN_DIAGNOSTICO, EN_REPARACION):
            raise DatoInvalidoError("Una orden nueva inicia En Diagnóstico o En Reparación.")
        with self.db.transaccion():
            orden = OrdenDeServicio(None, self.ordenes.siguiente_codigo(), hoy(), placa, diagnostico,
                                    str(datos.get("tareas", "")).strip(), estado, datos.get("firma_digital"))
            orden.id = self.ordenes.crear(orden)
            for item in datos.get("repuestos") or []:
                self._consumir(orden, item.get("repuesto_id"), item.get("cantidad", 1))
            cliente = self.clientes.por_id(vehiculo.cliente_id)
            self.notificaciones.orden_creada(cliente, orden, vehiculo)
        return self.obtener(orden.id)

    def _consumir(self, orden, repuesto_id, cantidad):
        r = self.inventario.descontarStock(repuesto_id, cantidad, orden.codigo)
        cantidad = int(cantidad)
        self.ordenes.agregar_detalle(DetalleConsumo(None, orden.id, r.id, cantidad, cantidad * r.precio, ahora()))

    def agregar_repuesto(self, oid, repuesto_id, cantidad):
        orden = self.obtener(oid)
        if not orden.activa:
            raise DatoInvalidoError("Solo se pueden asignar repuestos a una orden activa.")
        with self.db.transaccion():
            self._consumir(orden, repuesto_id, cantidad)
        return self.obtener(oid)

    def cambiar_estado(self, oid, estado, confirmar_sin_consumos=False):
        if estado not in ESTADOS:
            raise DatoInvalidoError("Estado no válido.")
        orden = self.obtener(oid)
        if orden.estado == estado:
            return orden
        if estado == LISTO_ENTREGA and not orden.detalles and not confirmar_sin_consumos:
            raise ConfirmacionRequeridaError("¿Desea cerrar la orden sin consumos de repuestos?")
        with self.db.transaccion():
            self.ordenes.actualizar_estado(oid, estado)
            orden.estado = estado
            vehiculo = self.vehiculos.por_placa(orden.placa)
            cliente = self.clientes.por_id(vehiculo.cliente_id)
            self.notificaciones.estado_cambiado(cliente, orden, vehiculo)
        return self.obtener(oid)

    def obtener(self, oid) -> OrdenDeServicio:
        o = self.ordenes.por_id(oid)
        if not o:
            raise NoEncontradoError("Orden no encontrada.")
        return o

    def listar(self):
        return self.ordenes.listar()

    def historial(self, placa):
        placa = normalizar_placa(placa)
        v = self.vehiculos.por_placa(placa)
        if not v:
            raise NoEncontradoError(f"No hay vehículos registrados con la placa {placa}.")
        return v, self.clientes.por_id(v.cliente_id), self.ordenes.por_placa(placa)
