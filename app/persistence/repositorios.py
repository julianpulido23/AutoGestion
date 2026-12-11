import re
"""Repositorios: única capa que conoce SQL. Los servicios dependen de ellos, no de sqlite (DIP)."""
from ..services.reloj import ahora
from ..domain.modelos import Cliente, Vehiculo, Repuesto, OrdenDeServicio, DetalleConsumo, ServicioOrden, Proveedor


class ClienteRepositorio:
    def __init__(self, db):
        self.db = db

    def listar(self):
        return [Cliente(**r) for r in self.db.query("SELECT * FROM clientes ORDER BY id")]

    def por_id(self, cid):
        r = self.db.one("SELECT * FROM clientes WHERE id=?", (cid,))
        return Cliente(**r) if r else None

    def por_documento(self, doc):
        """Busca sin importar puntos, espacios o guiones en el documento guardado o escrito."""
        from ..domain.validaciones import normalizar_documento
        r = self.db.one("SELECT * FROM clientes WHERE REPLACE(REPLACE(REPLACE(documento,'.',''),' ',''),'-','')=?",
                        (normalizar_documento(doc),))
        return Cliente(**r) if r else None

    def por_correo(self, correo):
        from ..domain.validaciones import normalizar_correo
        r = self.db.one("SELECT * FROM clientes WHERE LOWER(TRIM(correo))=? ORDER BY id LIMIT 1", (normalizar_correo(correo),))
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
            "INSERT INTO repuestos(codigo, nombre, categoria, ubicacion, stock, stock_minimo, precio, precio_venta) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (r.codigo, r.nombre, r.categoria, r.ubicacion, r.stock, r.stock_minimo, r.precio, r.precio_venta))

    def actualizar(self, r: Repuesto):
        self.db.execute(
            "UPDATE repuestos SET codigo=?, nombre=?, categoria=?, ubicacion=?, stock=?, stock_minimo=?, precio=?, precio_venta=? "
            "WHERE id=?",
            (r.codigo, r.nombre, r.categoria, r.ubicacion, r.stock, r.stock_minimo, r.precio, r.precio_venta, r.id))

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
        o.servicios = [ServicioOrden(**s) for s in
                       self.db.query("SELECT * FROM servicios_orden WHERE orden_id=? ORDER BY id", (o.id,))]
        o.num_fotos = (self.db.one("SELECT COUNT(*) AS n FROM fotos WHERE orden_id=?", (o.id,)) or {}).get("n", 0)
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

    def actualizar_estado(self, oid, estado, fecha=None, usuario=""):
        self.db.execute("UPDATE ordenes SET estado=? WHERE id=?", (estado, oid))
        if fecha:
            self.db.execute("INSERT INTO historial_estados(orden_id, estado, usuario, fecha) VALUES (?,?,?,?)",
                            (oid, estado, usuario, fecha))
            if estado == "Entregado":
                self.db.execute("UPDATE ordenes SET fecha_entrega=? WHERE id=?", (fecha, oid))

    def historial_estados(self, oid):
        return self.db.query("SELECT estado, usuario, fecha FROM historial_estados WHERE orden_id=? ORDER BY id", (oid,))

    # Columnas que se pueden actualizar sueltas. Lista blanca: el nombre de la columna nunca viene del usuario.
    COLUMNAS_EDITABLES = frozenset({"aprobacion", "aprobacion_fecha", "aprobacion_nota", "mecanico_id",
                                    "calificacion", "comentario", "calificado"})

    def actualizar(self, oid, **campos):
        """Actualiza columnas sueltas de la orden (aprobación, mecánico, calificación)."""
        desconocidas = set(campos) - self.COLUMNAS_EDITABLES
        if desconocidas:
            raise ValueError(f"Columnas no permitidas: {sorted(desconocidas)}")
        if campos:
            cols = ", ".join(f"{k}=?" for k in campos)
            self.db.execute(f"UPDATE ordenes SET {cols} WHERE id=?", (*campos.values(), oid))

    def agregar_servicio(self, s: ServicioOrden):
        return self.db.execute("INSERT INTO servicios_orden(orden_id, descripcion, valor, fecha) VALUES (?,?,?,?)",
                               (s.orden_id, s.descripcion, s.valor, s.fecha))

    def siguiente_factura(self):
        r = self.db.one("SELECT MAX(CAST(SUBSTR(numero_factura,3) AS INTEGER)) AS n FROM ordenes WHERE numero_factura IS NOT NULL")
        return f"F-{(r['n'] or 0) + 1:04d}"

    def facturar(self, oid, numero, fecha):
        self.db.execute("UPDATE ordenes SET numero_factura=?, fecha_factura=? WHERE id=?", (numero, fecha, oid))

    def quitar_detalle(self, oid, did):
        fila = self.db.one("SELECT * FROM detalle_consumo WHERE id=? AND orden_id=?", (did, oid))
        if fila:
            self.db.execute("DELETE FROM detalle_consumo WHERE id=?", (did,))
        return fila

    def quitar_servicio(self, oid, sid):
        fila = self.db.one("SELECT * FROM servicios_orden WHERE id=? AND orden_id=?", (sid, oid))
        if fila:
            self.db.execute("DELETE FROM servicios_orden WHERE id=?", (sid,))
        return fila

    def agregar_detalle(self, d: DetalleConsumo):
        return self.db.execute(
            "INSERT INTO detalle_consumo(orden_id, repuesto_id, cantidad, subtotal, fecha) VALUES (?,?,?,?,?)",
            (d.orden_id, d.repuesto_id, d.cantidad, d.subtotal, d.fecha))


class NotificacionRepositorio:
    def __init__(self, db):
        self.db = db

    def listar(self):
        return self.db.query(
            "SELECT n.*, c.nombre AS cliente, c.telefono, c.correo, o.codigo AS orden FROM notificaciones n "
            "LEFT JOIN clientes c ON c.id=n.cliente_id LEFT JOIN ordenes o ON o.id=n.orden_id "
            "ORDER BY n.fecha DESC, n.id DESC")

    def crear(self, tipo, titulo, mensaje, cliente_id, orden_id, canal, fecha):
        return self.db.execute(
            "INSERT INTO notificaciones(tipo, titulo, mensaje, cliente_id, orden_id, canal, fecha) VALUES (?,?,?,?,?,?,?)",
            (tipo, titulo, mensaje, cliente_id, orden_id, canal, fecha))

    def de_cliente(self, cid):
        return self.db.query(
            "SELECT n.id, n.tipo, n.titulo, n.mensaje, n.fecha, o.codigo AS orden FROM notificaciones n "
            "LEFT JOIN ordenes o ON o.id=n.orden_id WHERE n.cliente_id=? ORDER BY n.fecha DESC, n.id DESC", (cid,))

    def guardar_entregas(self, nid, entregas):
        self.db.execute("UPDATE notificaciones SET entregas=? WHERE id=?", (entregas, nid))

    def marcar_leida(self, nid):
        self.db.execute("UPDATE notificaciones SET leida=1 WHERE id=?", (nid,))

    def marcar_todas(self):
        self.db.execute("UPDATE notificaciones SET leida=1")


class ProveedorRepositorio:
    def __init__(self, db):
        self.db = db

    def listar(self):
        return [Proveedor(**r) for r in self.db.query("SELECT * FROM proveedores ORDER BY nombre")]

    def por_id(self, pid):
        r = self.db.one("SELECT * FROM proveedores WHERE id=?", (pid,))
        return Proveedor(**r) if r else None

    def por_nombre(self, nombre):
        r = self.db.one("SELECT * FROM proveedores WHERE LOWER(nombre)=LOWER(?)", (nombre.strip(),))
        return Proveedor(**r) if r else None

    def crear(self, p: Proveedor) -> int:
        return self.db.execute(
            "INSERT INTO proveedores(nombre, nit, telefono, correo, direccion, creado) VALUES (?,?,?,?,?,?)",
            (p.nombre, p.nit, p.telefono, p.correo, p.direccion, p.creado or ahora()))

    def actualizar(self, p: Proveedor):
        self.db.execute("UPDATE proveedores SET nombre=?, nit=?, telefono=?, correo=?, direccion=? WHERE id=?",
                        (p.nombre, p.nit, p.telefono, p.correo, p.direccion, p.id))


class CompraRepositorio:
    def __init__(self, db):
        self.db = db

    def _items(self, cid):
        return self.db.query(
            "SELECT i.*, r.codigo, r.nombre AS repuesto FROM compra_items i JOIN repuestos r ON r.id=i.repuesto_id "
            "WHERE i.compra_id=? ORDER BY i.id", (cid,))

    def listar(self):
        filas = self.db.query(
            "SELECT c.*, p.nombre AS proveedor FROM compras c JOIN proveedores p ON p.id=c.proveedor_id "
            "ORDER BY c.fecha DESC, c.id DESC")
        for f in filas:
            f["items"] = self._items(f["id"])
        return filas

    def por_id(self, cid):
        f = self.db.one(
            "SELECT c.*, p.nombre AS proveedor, p.nit, p.telefono, p.correo, p.direccion FROM compras c "
            "JOIN proveedores p ON p.id=c.proveedor_id WHERE c.id=?", (cid,))
        if f:
            f["items"] = self._items(cid)
        return f

    def siguiente_numero(self):
        r = self.db.one("SELECT MAX(CAST(SUBSTR(numero,3) AS INTEGER)) AS n FROM compras")
        return f"C-{(r['n'] or 0) + 1:04d}"

    def crear(self, numero, proveedor_id, fecha, total, notas):
        return self.db.execute("INSERT INTO compras(numero, proveedor_id, fecha, total, notas) VALUES (?,?,?,?,?)",
                               (numero, proveedor_id, fecha, total, notas))

    def agregar_item(self, compra_id, repuesto_id, cantidad, costo, subtotal):
        self.db.execute(
            "INSERT INTO compra_items(compra_id, repuesto_id, cantidad, costo_unitario, subtotal) VALUES (?,?,?,?,?)",
            (compra_id, repuesto_id, cantidad, costo, subtotal))


class UsuarioRepositorio:
    def __init__(self, db):
        self.db = db

    def por_correo(self, correo):
        from ..domain.validaciones import normalizar_correo
        return self.db.one("SELECT * FROM usuarios WHERE LOWER(TRIM(correo))=?", (normalizar_correo(correo),))

    def por_id(self, uid):
        return self.db.one("SELECT * FROM usuarios WHERE id=?", (uid,))

    def por_cliente(self, cid):
        return self.db.one("SELECT * FROM usuarios WHERE cliente_id=?", (cid,))

    def crear(self, nombre, correo, password_hash, rol, cliente_id=None):
        return self.db.execute("INSERT INTO usuarios(nombre, correo, password_hash, rol, cliente_id) VALUES (?,?,?,?,?)",
                               (nombre, re.sub(r"\s", "", correo).lower(), password_hash, rol, cliente_id))

    def confirmar_correo(self, uid):
        self.db.execute("UPDATE usuarios SET correo_confirmado=1 WHERE id=?", (uid,))

    def cambiar_clave(self, uid, password_hash):
        self.db.execute("UPDATE usuarios SET password_hash=? WHERE id=?", (password_hash, uid))
