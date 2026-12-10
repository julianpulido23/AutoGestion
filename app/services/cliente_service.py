import re
from .reloj import ahora
from ..domain.modelos import Cliente, Vehiculo
from ..domain.excepciones import DatoInvalidoError, DuplicadoError, NoEncontradoError
from ..domain.validaciones import validar_correo, validar_cedula, validar_celular

PLACA_RE = re.compile(r"^[A-Z]{3}-?\d{2}[A-Z0-9]$")


def normalizar_placa(placa: str) -> str:
    p = (placa or "").upper().replace(" ", "").strip()
    if re.match(r"^[A-Z]{3}\d{2}[A-Z0-9]$", p):
        p = p[:3] + "-" + p[3:]
    return p


class ClienteService:
    def __init__(self, clientes, vehiculos, ordenes, db):
        self.clientes = clientes
        self.vehiculos = vehiculos
        self.ordenes = ordenes
        self.db = db

    def registrar(self, datos: dict):
        req = ["documento", "nombre", "telefono", "correo", "placa", "marca", "modelo", "anio"]
        faltan = [k for k in req if not str(datos.get(k, "")).strip()]
        if faltan:
            raise DatoInvalidoError("Campos obligatorios vacíos: " + ", ".join(faltan))
        documento = validar_cedula(datos["documento"])
        telefono = validar_celular(datos["telefono"])
        correo = validar_correo(datos["correo"], verificar_dominio=True)
        nombre = " ".join(str(datos["nombre"]).split())
        if len(nombre) < 3 or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]{2,}", nombre) or re.search(r"\d", nombre):
            raise DatoInvalidoError("Escriba el nombre completo (solo letras).")
        placa = normalizar_placa(datos["placa"])
        if not PLACA_RE.match(placa):
            raise DatoInvalidoError("La placa debe tener el formato ABC-123.")
        try:
            anio = int(datos["anio"])
        except (TypeError, ValueError):
            raise DatoInvalidoError("El año del vehículo no es válido.")
        if not 1950 <= anio <= 2030:
            raise DatoInvalidoError("El año del vehículo no es válido.")
        if self.clientes.por_documento(documento):
            raise DuplicadoError("Error: El documento ya corresponde a un cliente activo")
        if self.vehiculos.por_placa(placa):
            raise DuplicadoError(f"La placa {placa} ya está registrada.")
        firma = datos.get("firma") or None
        with self.db.transaccion():
            cid = self.clientes.crear(Cliente(None, documento, nombre, telefono, correo,
                                              firma, ahora() if firma else None))
            self.vehiculos.crear(Vehiculo(placa, datos["marca"].strip(), datos["modelo"].strip(), anio, cid,
                                          datos.get("color", "").strip()))
        return self.ficha(cid)

    def listar(self):
        vehs = self.vehiculos.listar()
        salida = []
        for c in self.clientes.listar():
            d = c.to_dict()
            d["vehiculos"] = [v.to_dict() for v in vehs if v.cliente_id == c.id]
            ords = sorted((o for v in d["vehiculos"] for o in self.ordenes.por_placa(v["placa"])),
                          key=lambda o: (o.fecha_ingreso, o.id), reverse=True)
            d["ordenes"] = [{"id": o.id, "codigo": o.codigo, "estado": o.estado, "placa": o.placa,
                             "fecha_ingreso": o.fecha_ingreso, "total": o.total} for o in ords]
            salida.append(d)
        return salida

    def ficha(self, cid):
        c = self.clientes.por_id(cid)
        if not c:
            raise NoEncontradoError("Cliente no encontrado.")
        d = c.to_dict()
        d["vehiculos"] = [v.to_dict() for v in self.vehiculos.listar() if v.cliente_id == cid]
        d["ordenes"] = [o.to_dict() for v in d["vehiculos"] for o in self.ordenes.por_placa(v["placa"])]
        return d

    def capturar_firma(self, cid, firma):
        if not firma or not str(firma).startswith("data:image"):
            raise DatoInvalidoError("La firma digital no es válida.")
        if not self.clientes.por_id(cid):
            raise NoEncontradoError("Cliente no encontrado.")
        self.clientes.guardar_firma(cid, firma, ahora())
        return self.ficha(cid)
