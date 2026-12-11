"""OrdenDeServicio: creación por placa, consumo de repuestos y flujo de estados."""
from .reloj import ahora, hoy
from .cliente_service import normalizar_placa
from ..domain.modelos import OrdenDeServicio, DetalleConsumo, ServicioOrden, ESTADOS, EN_DIAGNOSTICO, EN_REPARACION, LISTO_ENTREGA
from ..domain.excepciones import DatoInvalidoError, NoEncontradoError, ConfirmacionRequeridaError


class OrdenService:
    def __init__(self, ordenes, vehiculos, clientes, inventario, notificaciones, db, registro_clientes=None):
        self.registro_clientes = registro_clientes  # ClienteService: para registrar un cliente nuevo al crear la orden
        self.ordenes = ordenes
        self.vehiculos = vehiculos
        self.clientes = clientes
        self.inventario = inventario
        self.notificaciones = notificaciones
        self.db = db

    def crearOrden(self, datos: dict) -> OrdenDeServicio:
        """Crea la orden por placa. Si llega "cliente_nuevo", registra cliente y vehículo en la misma operación."""
        nuevo = datos.get("cliente_nuevo")
        if nuevo:
            with self.db.transaccion():
                ficha = self.registro_clientes.registrar(nuevo)
                return self.crearOrden({**datos, "cliente_nuevo": None, "placa": ficha["vehiculos"][0]["placa"]})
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
            self.ordenes.actualizar_estado(orden.id, estado, ahora(), datos.get("_usuario", ""))
            if datos.get("_mecanico_id"):
                self.ordenes.actualizar(orden.id, mecanico_id=datos["_mecanico_id"])
            for item in datos.get("repuestos") or []:
                self._consumir(orden, item.get("repuesto_id"), item.get("cantidad", 1))
            for srv in datos.get("servicios") or []:
                if str(srv.get("descripcion", "")).strip():
                    self._servicio(orden, srv.get("descripcion"), srv.get("valor"))
            cliente = self.clientes.por_id(vehiculo.cliente_id)
            self.notificaciones.orden_creada(cliente, self.obtener(orden.id), vehiculo)
        return self.obtener(orden.id)

    def _consumir(self, orden, repuesto_id, cantidad):
        r = self.inventario.descontarStock(repuesto_id, cantidad, orden.codigo)
        cantidad = int(cantidad)
        # Al cliente se le cobra el precio de venta, no el costo de compra.
        self.ordenes.agregar_detalle(DetalleConsumo(None, orden.id, r.id, cantidad, cantidad * r.precio_cliente, ahora()))

    def _servicio(self, orden, descripcion, valor):
        descripcion = str(descripcion or "").strip()
        if not descripcion:
            raise DatoInvalidoError("Describa el trabajo o servicio.")
        try:
            valor = int(valor)
        except (TypeError, ValueError):
            raise DatoInvalidoError("El valor del servicio debe ser un número.")
        if valor < 0:
            raise DatoInvalidoError("El valor del servicio no puede ser negativo.")
        self.ordenes.agregar_servicio(ServicioOrden(None, orden.id, descripcion, valor, ahora()))

    def agregar_servicio(self, oid, descripcion, valor):
        orden = self.obtener(oid)
        if orden.numero_factura:
            raise DatoInvalidoError("La orden ya fue facturada; no se pueden agregar más servicios.")
        with self.db.transaccion():
            self._servicio(orden, descripcion, valor)
        return self.obtener(oid)

    def facturar(self, oid):
        """Genera la factura de la orden (una sola vez; volver a pedirla devuelve la misma)."""
        orden = self.obtener(oid)
        if orden.numero_factura:
            return orden
        if orden.total <= 0:
            raise DatoInvalidoError("La orden no tiene repuestos ni servicios para facturar.")
        with self.db.transaccion():
            self.ordenes.facturar(oid, self.ordenes.siguiente_factura(), ahora())
            orden = self.obtener(oid)
            vehiculo, cliente = self._dueno(orden)
            self.notificaciones.factura_generada(cliente, orden, vehiculo)
        return orden

    def _dueno(self, orden):
        vehiculo = self.vehiculos.por_placa(orden.placa)
        return vehiculo, self.clientes.por_id(vehiculo.cliente_id)

    def enviar_documento(self, oid, tipo, cliente_id=None):
        """Manda la cotización o la factura en PDF al correo del cliente. Un cliente solo puede pedir las suyas."""
        orden = self.obtener(oid)
        vehiculo, cliente = self._dueno(orden)
        if cliente_id is not None and cliente.id != cliente_id:
            raise NoEncontradoError("Orden no encontrada.")
        return self.notificaciones.enviar_documento(cliente, orden, vehiculo, tipo)

    def agregar_repuesto(self, oid, repuesto_id, cantidad):
        orden = self.obtener(oid)
        if not orden.activa:
            raise DatoInvalidoError("Solo se pueden asignar repuestos a una orden activa.")
        if orden.numero_factura:
            raise DatoInvalidoError("La orden ya fue facturada.")
        with self.db.transaccion():
            self._consumir(orden, repuesto_id, cantidad)
        return self.obtener(oid)

    def _editable(self, oid):
        orden = self.obtener(oid)
        if orden.numero_factura:
            raise DatoInvalidoError("La orden ya fue facturada; ya no se pueden quitar servicios ni repuestos.")
        return orden

    def quitar_servicio(self, oid, sid):
        """Corrige un error: borra un servicio o mano de obra de la orden."""
        self._editable(oid)
        with self.db.transaccion():
            if not self.ordenes.quitar_servicio(oid, sid):
                raise NoEncontradoError("Ese servicio no está en la orden.")
        return self.obtener(oid)

    def quitar_repuesto(self, oid, did):
        """Corrige un error: quita el repuesto de la orden y las unidades vuelven al inventario."""
        orden = self._editable(oid)
        with self.db.transaccion():
            fila = self.ordenes.quitar_detalle(oid, did)
            if not fila:
                raise NoEncontradoError("Ese repuesto no está en la orden.")
            self.inventario.registrar_entrada(fila["repuesto_id"], fila["cantidad"], f"Devolución {orden.codigo}")
        return self.obtener(oid)

    def cambiar_estado(self, oid, estado, confirmar_sin_consumos=False, usuario=None):
        if estado not in ESTADOS:
            raise DatoInvalidoError("Estado no válido.")
        orden = self.obtener(oid)
        if orden.estado == estado:
            return orden
        if estado == LISTO_ENTREGA and not orden.detalles and not confirmar_sin_consumos:
            raise ConfirmacionRequeridaError("¿Desea cerrar la orden sin consumos de repuestos?")
        with self.db.transaccion():
            self.ordenes.actualizar_estado(oid, estado, ahora(), (usuario or {}).get("nombre", ""))
            if usuario and usuario.get("rol") == "Mecánico de patio" and not orden.mecanico_id:
                self.ordenes.actualizar(oid, mecanico_id=usuario["id"])  # el mecánico que la mueve queda asignado
            orden = self.obtener(oid)
            vehiculo, cliente = self._dueno(orden)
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
