"""Modelo de dominio de AutoGestión (FPI-09): Cliente, Vehículo, Orden, Repuesto, DetalleConsumo."""
from dataclasses import dataclass, field, asdict
from typing import Optional

EN_DIAGNOSTICO = "En Diagnóstico"
EN_REPARACION = "En Reparación"
LISTO_ENTREGA = "Listo para Entrega"
ENTREGADO = "Entregado"

# Flujo del póster: diagnóstico → reparación → listo (y entrega final al cliente).
ESTADOS = [EN_DIAGNOSTICO, EN_REPARACION, LISTO_ENTREGA, ENTREGADO]
ESTADOS_ACTIVOS = {EN_DIAGNOSTICO, EN_REPARACION}


class Serializable:
    def to_dict(self):
        return asdict(self)


@dataclass
class Cliente(Serializable):
    id: Optional[int]
    documento: str
    nombre: str
    telefono: str
    correo: str
    firma: Optional[str] = None
    firma_fecha: Optional[str] = None
    creado: Optional[str] = None


@dataclass
class Vehiculo(Serializable):
    placa: str
    marca: str
    modelo: str
    anio: int
    cliente_id: int
    color: str = ""


@dataclass
class Repuesto(Serializable):
    id: Optional[int]
    codigo: str
    nombre: str
    categoria: str
    ubicacion: str
    stock: int
    stock_minimo: int
    precio: int              # costo: lo que le cuesta al taller (última compra)
    precio_venta: int = 0    # lo que se le cobra al cliente

    @property
    def precio_cliente(self) -> int:
        return self.precio_venta or round(self.precio * 1.4)

    @property
    def bajo_minimo(self) -> bool:
        return self.stock < self.stock_minimo

    def descontar(self, cantidad: int) -> None:
        """Regla RF-03: nunca se permiten saldos negativos."""
        from .excepciones import StockInsuficienteError, DatoInvalidoError
        if cantidad <= 0:
            raise DatoInvalidoError("La cantidad debe ser mayor que cero.")
        if cantidad > self.stock:
            raise StockInsuficienteError(
                f"Stock insuficiente de repuesto {self.nombre}: disponible {self.stock}, solicitado {cantidad}."
            )
        self.stock -= cantidad

    def to_dict(self):
        d = asdict(self)
        d["bajo_minimo"] = self.bajo_minimo
        d["precio_venta"] = self.precio_cliente
        return d


@dataclass
class DetalleConsumo(Serializable):
    id: Optional[int]
    orden_id: int
    repuesto_id: int
    cantidad: int
    subtotal: int
    fecha: Optional[str] = None


@dataclass
class ServicioOrden(Serializable):
    """Mano de obra / trabajo que se le cobra al cliente (va en la cotización y la factura)."""
    id: Optional[int]
    orden_id: int
    descripcion: str
    valor: int
    fecha: Optional[str] = None


@dataclass
class Proveedor(Serializable):
    id: Optional[int]
    nombre: str
    nit: str = ""
    telefono: str = ""
    correo: str = ""
    direccion: str = ""
    creado: Optional[str] = None


@dataclass
class OrdenDeServicio(Serializable):
    id: Optional[int]
    codigo: str
    fecha_ingreso: str
    placa: str
    diagnostico: str
    tareas: str = ""
    estado: str = EN_DIAGNOSTICO
    firma_digital: Optional[str] = None
    numero_factura: Optional[str] = None
    fecha_factura: Optional[str] = None
    aprobacion: str = "Pendiente"            # cotización: Pendiente / Aprobada / Rechazada (la responde el cliente)
    aprobacion_fecha: Optional[str] = None
    aprobacion_nota: str = ""
    mecanico_id: Optional[int] = None
    fecha_entrega: Optional[str] = None
    calificacion: Optional[int] = None       # 1 a 5 estrellas, después de entregar
    comentario: str = ""
    calificado: Optional[str] = None
    num_fotos: int = 0
    detalles: list = field(default_factory=list)
    servicios: list = field(default_factory=list)

    @property
    def total_repuestos(self) -> int:
        return sum(d.subtotal for d in self.detalles)

    @property
    def total_servicios(self) -> int:
        return sum(s.valor for s in self.servicios)

    @property
    def total(self) -> int:
        return self.total_repuestos + self.total_servicios

    def to_dict(self):
        d = asdict(self)
        d.update(total_repuestos=self.total_repuestos, total_servicios=self.total_servicios, total=self.total)
        return d

    @property
    def activa(self) -> bool:
        return self.estado in ESTADOS_ACTIVOS
