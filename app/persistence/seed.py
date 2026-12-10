"""Datos de demostración: exactamente los del prototipo mostrado en el póster."""
import bcrypt

USUARIOS = [
    ("Administrador", "admin@autogestion.com", "Admin123*", "Propietario del taller"),
    ("Mecánico de patio", "mecanico@autogestion.com", "Mecanico123*", "Mecánico de patio"),
]

CLIENTES = [
    ("1090456123", "Laura Méndez", "300 555 0184", "laura.mendez@email.com", True),
    ("88214567", "Carlos Ramírez", "311 440 2271", "carlos.r@email.com", True),
    ("1005832491", "Andrés Torres", "320 777 0932", "andres.t@email.com", False),
]

VEHICULOS = [
    ("KLM-284", "Chevrolet", "Spark GT", 2020, "Rojo", 1),
    ("JPT-519", "Renault", "Logan", 2018, "Gris", 2),
    ("HQR-731", "Mazda", "Mazda 3", 2019, "Blanco", 3),
]

REPUESTOS = [
    ("FO-101", "Filtro de aceite", "Filtros", "Estante A1", 3, 5, 28500),
    ("AC-205", "Aceite motor 20W50", "Lubricantes", "Estante B2", 14, 8, 32000),
    ("PF-220", "Pastillas de freno", "Frenos", "Estante C1", 2, 4, 68500),
    ("BJ-410", "Bujía estándar", "Encendido", "Estante A3", 18, 6, 12500),
    ("FA-110", "Filtro de aire", "Filtros", "Estante A2", 6, 4, 34000),
    ("RF-315", "Refrigerante 1 litro", "Fluidos", "Estante B1", 1, 3, 17800),
    ("CR-550", "Correa auxiliar", "Motor", "Estante D2", 7, 3, 54000),
]

ORDENES = [
    ("OS-1042", "2026-10-08", "HQR-731", "Mantenimiento preventivo", "Cambio de filtro de aire y revisión de niveles", "Listo para Entrega"),
    ("OS-1047", "2026-10-09", "JPT-519", "Ruido al frenar; revisar pastillas", "Inspección del sistema de frenos", "En Diagnóstico"),
    ("OS-1048", "2026-10-09", "KLM-284", "Cambio de aceite y revisión general", "Cambio de aceite, revisión de filtros y niveles", "En Diagnóstico"),
]

# (orden, código repuesto, cantidad, fecha)
CONSUMOS = [
    ("OS-1042", "FA-110", 1, "2026-10-08 16:35"),
    ("OS-1048", "AC-205", 1, "2026-10-09 10:42"),
]

MOVIMIENTOS = [
    ("FA-110", -1, "OS-1042", "2026-10-08 16:35"),
    ("BJ-410", 10, "Compra / lote", "2026-10-09 09:20"),
    ("AC-205", -1, "OS-1048", "2026-10-09 10:42"),
]

NOTIFICACIONES = [
    ("listo", "Vehículo listo para entrega", "El Mazda 3 · placa HQR-731 está listo para ser recogido.", 3, "OS-1042", "2026-10-08 16:41"),
    ("creada", "Orden de servicio creada", "La orden OS-1048 quedó registrada y el vehículo está en reparación.", 1, "OS-1048", "2026-10-09 10:40"),
    ("listo", "Vehículo listo para entrega", "El vehículo Chevrolet Spark GT 2020 · placa KLM-284 está listo para ser recogido.", 1, "OS-1048", "2026-10-09 21:01"),
]

# Precio al que se le vende cada repuesto al cliente (el "precio" de arriba es el costo de compra).
PRECIO_VENTA = {"FO-101": 39900, "AC-205": 44800, "PF-220": 95900, "BJ-410": 17500,
                "FA-110": 47600, "RF-315": 24900, "CR-550": 75600}

# Mano de obra de las órdenes de demostración (orden, descripción, valor, fecha)
SERVICIOS = [
    ("OS-1042", "Mano de obra: mantenimiento preventivo y revisión de niveles", 60000, "2026-10-08 16:30"),
    ("OS-1047", "Diagnóstico del sistema de frenos", 30000, "2026-10-09 09:50"),
    ("OS-1048", "Mano de obra: cambio de aceite y revisión general", 45000, "2026-10-09 10:45"),
]

FACTURAS = [("OS-1042", "F-0001", "2026-10-08 16:45")]

PROVEEDORES = [
    ("Distribuidora Autopartes del Norte", "900456789-1", "607 568 2210", "ventas@autopartesnorte.co", "Av. 0 # 12-45, Cúcuta"),
    ("Lubricantes y Filtros La 10", "901223344-5", "315 220 4410", "pedidos@lubrifiltros10.co", "Calle 10 # 4-18, Pamplona"),
    ("Frenos y Repuestos Oriente", "900887766-2", "318 990 1203", "frenosoriente@gmail.com", "Cra. 7 # 9-30, Pamplona"),
]

# (número, proveedor, fecha, [(código, cantidad, costo unitario)])  -> coincide con el movimiento "Compra / lote"
COMPRAS = [("C-0001", "Distribuidora Autopartes del Norte", "2026-10-09 09:20", [("BJ-410", 10, 12500)])]

# Cuenta de cliente de demostración (portal "¿En qué va mi carro?")
CLIENTE_DEMO = ("1090456123", "laura.mendez@email.com", "Cliente123*")

CITAS_DEMO = [
    ("88214567", "JPT-519", "Revisión de la suspensión: suena al pasar por huecos"),
    ("1005832491", "HQR-731", "Alineación y balanceo"),
]

FIRMA_DEMO = "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 100'><path d='M20 70 C60 10 80 90 120 50 S170 20 190 60 S250 80 280 30' fill='none' stroke='%23111' stroke-width='3'/></svg>"


def hash_password(clave: str) -> str:
    return bcrypt.hashpw(clave.encode(), bcrypt.gensalt(rounds=10)).decode()


def sembrar(db):
    with db.transaccion():
        for nombre, correo, clave, rol in USUARIOS:
            db.execute("INSERT INTO usuarios(nombre, correo, password_hash, rol) VALUES (?,?,?,?)",
                       (nombre, correo, hash_password(clave), rol))
        for doc, nombre, tel, correo, firma in CLIENTES:
            db.execute("INSERT INTO clientes(documento, nombre, telefono, correo, firma, firma_fecha, creado) VALUES (?,?,?,?,?,?,?)",
                       (doc, nombre, tel, correo, FIRMA_DEMO if firma else None,
                        "2026-10-09 10:30" if firma else None, "2026-10-01 08:00"))
        for placa, marca, modelo, anio, color, cid in VEHICULOS:
            db.execute("INSERT INTO vehiculos VALUES (?,?,?,?,?,?)", (placa, marca, modelo, anio, color, cid))
        ids = {}
        for cod, nombre, cat, ubi, stock, minimo, precio in REPUESTOS:
            ids[cod] = db.execute(
                "INSERT INTO repuestos(codigo, nombre, categoria, ubicacion, stock, stock_minimo, precio) VALUES (?,?,?,?,?,?,?)",
                (cod, nombre, cat, ubi, stock, minimo, precio))
        ords = {}
        for cod, fecha, placa, diag, tareas, estado in ORDENES:
            ords[cod] = db.execute(
                "INSERT INTO ordenes(codigo, fecha_ingreso, placa, diagnostico, tareas, estado) VALUES (?,?,?,?,?,?)",
                (cod, fecha, placa, diag, tareas, estado))
        precios = {r[0]: r[6] for r in REPUESTOS}
        for oc, rc, cant, fecha in CONSUMOS:
            db.execute("INSERT INTO detalle_consumo(orden_id, repuesto_id, cantidad, subtotal, fecha) VALUES (?,?,?,?,?)",
                       (ords[oc], ids[rc], cant, cant * PRECIO_VENTA.get(rc, precios[rc]), fecha))
        for rc, cant, ref, fecha in MOVIMIENTOS:
            db.execute("INSERT INTO movimientos(repuesto_id, cantidad, referencia, fecha) VALUES (?,?,?,?)",
                       (ids[rc], cant, ref, fecha))
        for tipo, titulo, msg, cid, oc, fecha in NOTIFICACIONES:
            db.execute("INSERT INTO notificaciones(tipo, titulo, mensaje, cliente_id, orden_id, fecha) VALUES (?,?,?,?,?,?)",
                       (tipo, titulo, msg, cid, ords[oc], fecha))


def sembrar_complementos(db):
    """Datos de compras, precios de venta, servicios y facturas de demostración.

    Se ejecuta una sola vez (cuando aún no hay proveedores) y solo completa lo que exista,
    así también sirve para una base que ya estaba en uso antes de esta versión.
    """
    # Las cuentas de demostración no necesitan confirmar el correo.
    db.execute("UPDATE usuarios SET correo_confirmado=1 WHERE correo_confirmado=0 AND (correo LIKE ? OR correo=?)",
               ("%@autogestion.com", CLIENTE_DEMO[1]))
    if db.one("SELECT COUNT(*) AS n FROM proveedores")["n"]:
        return
    with db.transaccion():
        reps = {r["codigo"]: r for r in db.query("SELECT id, codigo, precio, precio_venta FROM repuestos")}
        for cod, venta in PRECIO_VENTA.items():
            if cod in reps and not reps[cod]["precio_venta"]:
                db.execute("UPDATE repuestos SET precio_venta=? WHERE id=?", (venta, reps[cod]["id"]))
        db.execute("UPDATE repuestos SET precio_venta = precio * 14 / 10 WHERE precio_venta = 0")
        provs = {}
        for nombre, nit, tel, correo, dirc in PROVEEDORES:
            provs[nombre] = db.execute(
                "INSERT INTO proveedores(nombre, nit, telefono, correo, direccion, creado) VALUES (?,?,?,?,?,?)",
                (nombre, nit, tel, correo, dirc, "2026-10-01 08:00"))
        if not db.one("SELECT COUNT(*) AS n FROM compras")["n"]:
            for numero, prov, fecha, items in COMPRAS:
                if not all(c in reps for c, _, _ in items):
                    continue
                cid = db.execute("INSERT INTO compras(numero, proveedor_id, fecha, total, notas) VALUES (?,?,?,?,?)",
                                 (numero, provs[prov], fecha, sum(q * k for _, q, k in items), "Lote de bujías"))
                for cod, q, k in items:
                    db.execute("INSERT INTO compra_items(compra_id, repuesto_id, cantidad, costo_unitario, subtotal) "
                               "VALUES (?,?,?,?,?)", (cid, reps[cod]["id"], q, k, q * k))
        laura = db.one("SELECT id, nombre FROM clientes WHERE documento=?", (CLIENTE_DEMO[0],))
        if laura and not db.one("SELECT 1 AS si FROM usuarios WHERE correo=?", (CLIENTE_DEMO[1],)):
            db.execute("INSERT INTO usuarios(nombre, correo, password_hash, rol, cliente_id) VALUES (?,?,?,?,?)",
                       (laura["nombre"], CLIENTE_DEMO[1], hash_password(CLIENTE_DEMO[2]), "Cliente", laura["id"]))
        if not db.one("SELECT COUNT(*) AS n FROM citas")["n"]:
            _sembrar_citas(db)
        ords = {o["codigo"]: o["id"] for o in db.query("SELECT id, codigo FROM ordenes")}
        if not db.one("SELECT COUNT(*) AS n FROM servicios_orden")["n"]:
            for oc, desc, valor, fecha in SERVICIOS:
                if oc in ords:
                    db.execute("INSERT INTO servicios_orden(orden_id, descripcion, valor, fecha) VALUES (?,?,?,?)",
                               (ords[oc], desc, valor, fecha))
        if not db.one("SELECT COUNT(*) AS n FROM ordenes WHERE numero_factura IS NOT NULL")["n"]:
            for oc, numero, fecha in FACTURAS:
                if oc in ords:
                    db.execute("UPDATE ordenes SET numero_factura=?, fecha_factura=? WHERE id=?", (numero, fecha, ords[oc]))


def _sembrar_citas(db):
    """Dos citas próximas de demostración (días hábiles a partir de mañana)."""
    from datetime import datetime, timedelta
    from ..services.reloj import hoy
    dias, d = [], datetime.strptime(hoy(), "%Y-%m-%d").date()
    while len(dias) < 2:
        d += timedelta(days=1)
        if d.weekday() < 5:
            dias.append(d.isoformat())
    for (doc, placa, motivo), fecha, hora in zip(CITAS_DEMO, dias, ["09:00", "15:00"]):
        c = db.one("SELECT id FROM clientes WHERE documento=?", (doc,))
        if c and db.one("SELECT 1 AS si FROM vehiculos WHERE placa=?", (placa,)):
            db.execute("INSERT INTO citas(cliente_id, placa, motivo, fecha, hora, estado, creado) VALUES (?,?,?,?,?,?,?)",
                       (c["id"], placa, motivo, fecha, hora, "Pendiente", "2026-10-09 18:00"))
