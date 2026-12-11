"""Servicios para el cliente: consulta rápida por placa, más carros en su cuenta y solicitudes de cotización."""
from .reloj import ahora
from .cliente_service import normalizar_placa, PLACA_RE
from ..domain.modelos import Vehiculo
from ..domain.excepciones import DatoInvalidoError, DuplicadoError, NoEncontradoError

MENSAJES = {
    "En Diagnóstico": "En espera: estamos revisando el vehículo para saber qué necesita.",
    "En Reparación": "En reparación: ya estamos trabajando en el vehículo.",
    "Listo para Entrega": "¡Listo para entregar! Puede pasar a recogerlo.",
    "Entregado": "Entregado. Gracias por confiar en nosotros.",
}


class PortalService:
    def __init__(self, db, clientes, vehiculos, ordenes, inventario, notificaciones):
        self.db = db
        self.clientes = clientes
        self.vehiculos = vehiculos
        self.ordenes = ordenes
        self.inventario = inventario
        self.notificaciones = notificaciones

    def consultar_placa(self, placa):
        """Consulta pública: solo el estado (sin nombres, teléfonos ni valores; eso se ve con la cuenta)."""
        placa = normalizar_placa(placa)
        v = self.vehiculos.por_placa(placa)
        if not v:
            raise NoEncontradoError(f"No encontramos un vehículo con la placa {placa}.")
        ords = self.ordenes.por_placa(placa)
        return {"placa": placa, "vehiculo": f"{v.marca} {v.modelo} {v.anio}",
                "ordenes": [{"codigo": o.codigo, "fecha_ingreso": o.fecha_ingreso, "estado": o.estado,
                             "mensaje": MENSAJES.get(o.estado, ""), "diagnostico": o.diagnostico} for o in ords[:3]]}

    def agregar_vehiculo(self, cliente_id, d):
        placa = normalizar_placa(d.get("placa", ""))
        if not PLACA_RE.match(placa):
            raise DatoInvalidoError("La placa debe tener el formato ABC-123.")
        if self.vehiculos.por_placa(placa):
            raise DuplicadoError(f"La placa {placa} ya está registrada. Si es suya, comuníquese con el taller.")
        faltan = [k for k in ("marca", "modelo", "anio") if not str(d.get(k, "")).strip()]
        if faltan:
            raise DatoInvalidoError("Complete los datos del vehículo: " + ", ".join(faltan))
        try:
            anio = int(d["anio"])
        except (TypeError, ValueError):
            raise DatoInvalidoError("El año del vehículo no es válido.")
        if not 1950 <= anio <= 2030:
            raise DatoInvalidoError("El año del vehículo no es válido.")
        self.vehiculos.crear(Vehiculo(placa, str(d["marca"]).strip(), str(d["modelo"]).strip(), anio, cliente_id,
                                      str(d.get("color", "")).strip()))
        return self.vehiculos.por_placa(placa).to_dict()

    def catalogo(self):
        return [{"id": r.id, "codigo": r.codigo, "nombre": r.nombre, "categoria": r.categoria,
                 "precio": r.precio_cliente, "disponible": r.stock > 0} for r in self.inventario.listar()]

    # ---- Solicitudes de cotización ------------------------------------
    _SQL = ("SELECT s.*, c.nombre AS cliente, c.telefono, c.correo FROM solicitudes s "
            "JOIN clientes c ON c.id=s.cliente_id ")

    def solicitar(self, cliente_id, d):
        """El cliente pide una cotización (repuestos del catálogo y/o un trabajo descrito con sus palabras)."""
        texto = str(d.get("descripcion", "")).strip()
        items = d.get("items") or []
        precios = {r["id"]: r for r in self.catalogo()}
        lineas, estimado = [], 0
        for it in items:
            r = precios.get(int(it.get("repuesto_id", 0) or 0))
            cant = int(it.get("cantidad") or 1)
            if r and cant > 0:
                lineas.append(f"{r['nombre']} ({r['codigo']}) × {cant}")
                estimado += r["precio"] * cant
        if not texto and not lineas:
            raise DatoInvalidoError("Cuéntenos qué necesita cotizar o elija repuestos del catálogo.")
        placa = normalizar_placa(d.get("placa", ""))
        if placa:
            v = self.vehiculos.por_placa(placa)
            if not v or v.cliente_id != cliente_id:
                raise DatoInvalidoError("Elija uno de sus vehículos.")
        descripcion = "\n".join(filter(None, [texto, ("Repuestos: " + "; ".join(lineas)) if lineas else ""]))
        sid = self.db.execute("INSERT INTO solicitudes(cliente_id, placa, descripcion, estimado, creado) VALUES (?,?,?,?,?)",
                              (cliente_id, placa, descripcion, estimado, ahora()))
        s = self.obtener(sid)
        self.notificaciones.aviso_taller("Nueva solicitud de cotización", [f"{s['cliente']} pidió una cotización desde su cuenta."],
                                         [("Cliente", s["cliente"]), ("Celular", s["telefono"]), ("Placa", placa),
                                          ("Qué necesita", descripcion)])
        return s

    def obtener(self, sid):
        s = self.db.one(self._SQL + "WHERE s.id=?", (sid,))
        if not s:
            raise NoEncontradoError("Solicitud no encontrada.")
        return s

    def listar(self, cliente_id=None):
        if cliente_id:
            return self.db.query(self._SQL + "WHERE s.cliente_id=? ORDER BY s.creado DESC, s.id DESC", (cliente_id,))
        return self.db.query(self._SQL + "ORDER BY CASE WHEN s.estado='Pendiente' THEN 0 ELSE 1 END, s.creado DESC, s.id DESC")

    def responder(self, sid, d):
        s = self.obtener(sid)
        respuesta = str(d.get("respuesta", "")).strip()
        try:
            valor = int(d.get("valor") or 0)
        except (TypeError, ValueError):
            raise DatoInvalidoError("El valor debe ser un número.")
        if not respuesta:
            raise DatoInvalidoError("Escriba la respuesta para el cliente.")
        with self.db.transaccion():
            self.db.execute("UPDATE solicitudes SET estado='Respondida', respuesta=?, valor=?, respondido=? WHERE id=?",
                            (respuesta, valor, ahora(), sid))
            v = self.vehiculos.por_placa(s["placa"]) if s.get("placa") else None
            self.notificaciones.cotizacion_respondida(self.clientes.por_id(s["cliente_id"]), valor, respuesta, s, v)
        return self.obtener(sid)
