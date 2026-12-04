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
                       (ords[oc], ids[rc], cant, cant * precios[rc], fecha))
        for rc, cant, ref, fecha in MOVIMIENTOS:
            db.execute("INSERT INTO movimientos(repuesto_id, cantidad, referencia, fecha) VALUES (?,?,?,?)",
                       (ids[rc], cant, ref, fecha))
        for tipo, titulo, msg, cid, oc, fecha in NOTIFICACIONES:
            db.execute("INSERT INTO notificaciones(tipo, titulo, mensaje, cliente_id, orden_id, fecha) VALUES (?,?,?,?,?,?)",
                       (tipo, titulo, msg, cid, ords[oc], fecha))
