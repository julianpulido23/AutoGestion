"""Repositorios: única capa que conoce SQL. Los servicios dependen de ellos, no de sqlite (DIP)."""
from ..services.reloj import ahora
from ..domain.modelos import Cliente, Vehiculo, Repuesto, OrdenDeServicio, DetalleConsumo


class ClienteRepositorio:
    def __init__(self, db):
        self.db = db

    def listar(self):
        return [Cliente(**r) for r in self.db.query("SELECT * FROM clientes ORDER BY id")]

    def por_id(self, cid):
        r = self.db.one("SELECT * FROM clientes WHERE id=?", (cid,))
        return Cliente(**r) if r else None

    def por_documento(self, doc):
        r = self.db.one("SELECT * FROM clientes WHERE documento=?", (doc,))
        return Cliente(**r) if r else None

    def crear(self, c: Cliente) -> int:
        return self.db.execute(
            "INSERT INTO clientes(documento, nombre, telefono, correo, firma, firma_fecha, creado) VALUES (?,?,?,?,?,?,?)",
            (c.documento, c.nombre, c.telefono, c.correo, c.firma, c.firma_fecha, c.creado or ahora()))

    def guardar_firma(self, cid, firma, fecha):
        self.db.execute("UPDATE clientes SET firma=?, firma_fecha=? WHERE id=?", (firma, fecha, cid))


class VehiculoRepositorio:
    def __init__(self, db):
        self.db = db

    def listar(self):
        return [Vehiculo(**r) for r in self.db.query("SELECT * FROM vehiculos")]

    def por_placa(self, placa):
        r = self.db.one("SELECT * FROM vehiculos WHERE placa=?", (placa,))
        return Vehiculo(**r) if r else None

    def crear(self, v: Vehiculo):
        self.db.execute("INSERT INTO vehiculos(placa, marca, modelo, anio, color, cliente_id) VALUES (?,?,?,?,?,?)",
                        (v.placa, v.marca, v.modelo, v.anio, v.color, v.cliente_id))


class RepuestoRepositorio:
    def __init__(self, db):
        self.db = db

    def listar(self):
        return [Repuesto(**r) for r in self.db.query("SELECT * FROM repuestos ORDER BY id")]

    def por_id(self, rid):
        r = self.db.one("SELECT * FROM repuestos WHERE id=?", (rid,))
        return Repuesto(**r) if r else None

    def por_codigo(self, codigo):
        r = self.db.one("SELECT * FROM repuestos WHERE codigo=?", (codigo,))
        return Repuesto(**r) if r else None

    def crear(self, r: Repuesto) -> int:
        return self.db.execute(
            "INSERT INTO repuestos(codigo, nombre, categoria, ubicacion, stock, stock_minimo, precio) VALUES (?,?,?,?,?,?,?)",
            (r.codigo, r.nombre, r.categoria, r.ubicacion, r.stock, r.stock_minimo, r.precio))

    def actualizar(self, r: Repuesto):
        self.db.execute(
            "UPDATE repuestos SET codigo=?, nombre=?, categoria=?, ubicacion=?, stock=?, stock_minimo=?, precio=? WHERE id=?",
            (r.codigo, r.nombre, r.categoria, r.ubicacion, r.stock, r.stock_minimo, r.precio, r.id))

    def registrar_movimiento(self, rid, cantidad, referencia, fecha):
        self.db.execute("INSERT INTO movimientos(repuesto_id, cantidad, referencia, fecha) VALUES (?,?,?,?)",
                        (rid, cantidad, referencia, fecha))

    def movimientos(self, limite=50):
        return self.db.query(
            "SELECT m.*, r.nombre AS repuesto, r.codigo FROM movimientos m JOIN repuestos r ON r.id=m.repuesto_id "
            "ORDER BY m.fecha DESC, m.id DESC LIMIT ?", (limite,))


class OrdenRepositorio:
    def __init__(self, db):
        self.db = db

    def _armar(self, fila):
        o = OrdenDeServicio(**fila)
        o.detalles = [DetalleConsumo(**d) for d in
                      self.db.query("SELECT * FROM detalle_consumo WHERE orden_id=? ORDER BY id", (o.id,))]
        return o

    def listar(self):
        return [self._armar(r) for r in self.db.query("SELECT * FROM ordenes ORDER BY fecha_ingreso DESC, id DESC")]

    def por_id(self, oid):
        r = self.db.one("SELECT * FROM ordenes WHERE id=?", (oid,))
        return self._armar(r) if r else None

    def por_placa(self, placa):
        return [self._armar(r) for r in
                self.db.query("SELECT * FROM ordenes WHERE placa=? ORDER BY fecha_ingreso DESC, id DESC", (placa,))]

    def siguiente_codigo(self):
        r = self.db.one("SELECT MAX(CAST(SUBSTR(codigo,4) AS INTEGER)) AS n FROM ordenes")
        return f"OS-{(r['n'] or 1000) + 1}"

    def crear(self, o: OrdenDeServicio) -> int:
        return self.db.execute(
            "INSERT INTO ordenes(codigo, fecha_ingreso, placa, diagnostico, tareas, estado, firma_digital) VALUES (?,?,?,?,?,?,?)",
            (o.codigo, o.fecha_ingreso, o.placa, o.diagnostico, o.tareas, o.estado, o.firma_digital))

    def actualizar_estado(self, oid, estado):
        self.db.execute("UPDATE ordenes SET estado=? WHERE id=?", (estado, oid))

    def agregar_detalle(self, d: DetalleConsumo):
        return self.db.execute(
            "INSERT INTO detalle_consumo(orden_id, repuesto_id, cantidad, subtotal, fecha) VALUES (?,?,?,?,?)",
            (d.orden_id, d.repuesto_id, d.cantidad, d.subtotal, d.fecha))


class NotificacionRepositorio:
    def __init__(self, db):
        self.db = db

    def listar(self):
        return self.db.query(
            "SELECT n.*, c.nombre AS cliente, o.codigo AS orden FROM notificaciones n "
            "LEFT JOIN clientes c ON c.id=n.cliente_id LEFT JOIN ordenes o ON o.id=n.orden_id "
            "ORDER BY n.fecha DESC, n.id DESC")

    def crear(self, tipo, titulo, mensaje, cliente_id, orden_id, canal, fecha):
        return self.db.execute(
            "INSERT INTO notificaciones(tipo, titulo, mensaje, cliente_id, orden_id, canal, fecha) VALUES (?,?,?,?,?,?,?)",
            (tipo, titulo, mensaje, cliente_id, orden_id, canal, fecha))

    def marcar_leida(self, nid):
        self.db.execute("UPDATE notificaciones SET leida=1 WHERE id=?", (nid,))

    def marcar_todas(self):
        self.db.execute("UPDATE notificaciones SET leida=1")


class UsuarioRepositorio:
    def __init__(self, db):
        self.db = db

    def por_correo(self, correo):
        return self.db.one("SELECT * FROM usuarios WHERE correo=?", (correo.lower().strip(),))

    def por_id(self, uid):
        return self.db.one("SELECT * FROM usuarios WHERE id=?", (uid,))
