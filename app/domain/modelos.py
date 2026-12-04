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
    precio: int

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
class OrdenDeServicio(Serializable):
    id: Optional[int]
    codigo: str
    fecha_ingreso: str
    placa: str
    diagnostico: str
    tareas: str = ""
    estado: str = EN_DIAGNOSTICO
    firma_digital: Optional[str] = None
    detalles: list = field(default_factory=list)

    @property
    def activa(self) -> bool:
        return self.estado in ESTADOS_ACTIVOS
