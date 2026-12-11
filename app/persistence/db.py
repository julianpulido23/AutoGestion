"""Capa de persistencia: conexión SQLite, esquema y datos de demostración."""
import sqlite3
import threading
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    correo TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    rol TEXT NOT NULL,
    cliente_id INTEGER
);
CREATE TABLE IF NOT EXISTS clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    documento TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    telefono TEXT NOT NULL,
    correo TEXT NOT NULL,
    firma TEXT,
    firma_fecha TEXT,
    creado TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS vehiculos (
    placa TEXT PRIMARY KEY,
    marca TEXT NOT NULL,
    modelo TEXT NOT NULL,
    anio INTEGER NOT NULL,
    color TEXT NOT NULL DEFAULT '',
    cliente_id INTEGER NOT NULL REFERENCES clientes(id)
);
CREATE TABLE IF NOT EXISTS repuestos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    categoria TEXT NOT NULL,
    ubicacion TEXT NOT NULL,
    stock INTEGER NOT NULL CHECK (stock >= 0),
    stock_minimo INTEGER NOT NULL CHECK (stock_minimo >= 0),
    precio INTEGER NOT NULL CHECK (precio >= 0),
    precio_venta INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS ordenes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    fecha_ingreso TEXT NOT NULL,
    placa TEXT NOT NULL REFERENCES vehiculos(placa),
    diagnostico TEXT NOT NULL,
    tareas TEXT NOT NULL DEFAULT '',
    estado TEXT NOT NULL,
    firma_digital TEXT,
    numero_factura TEXT,
    fecha_factura TEXT
);
CREATE TABLE IF NOT EXISTS servicios_orden (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    orden_id INTEGER NOT NULL REFERENCES ordenes(id),
    descripcion TEXT NOT NULL,
    valor INTEGER NOT NULL CHECK (valor >= 0),
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS proveedores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    nit TEXT NOT NULL DEFAULT '',
    telefono TEXT NOT NULL DEFAULT '',
    correo TEXT NOT NULL DEFAULT '',
    direccion TEXT NOT NULL DEFAULT '',
    creado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS compras (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    numero TEXT NOT NULL UNIQUE,
    proveedor_id INTEGER NOT NULL REFERENCES proveedores(id),
    fecha TEXT NOT NULL,
    total INTEGER NOT NULL,
    notas TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS compra_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    compra_id INTEGER NOT NULL REFERENCES compras(id),
    repuesto_id INTEGER NOT NULL REFERENCES repuestos(id),
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    costo_unitario INTEGER NOT NULL CHECK (costo_unitario >= 0),
    subtotal INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS citas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER REFERENCES clientes(id),
    placa TEXT NOT NULL,
    motivo TEXT NOT NULL,
    fecha TEXT NOT NULL,
    hora TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'Pendiente',
    orden_id INTEGER REFERENCES ordenes(id),
    creado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS solicitudes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    placa TEXT NOT NULL DEFAULT '',
    descripcion TEXT NOT NULL,
    estimado INTEGER NOT NULL DEFAULT 0,
    estado TEXT NOT NULL DEFAULT 'Pendiente',
    respuesta TEXT NOT NULL DEFAULT '',
    valor INTEGER NOT NULL DEFAULT 0,
    creado TEXT NOT NULL,
    respondido TEXT
);
CREATE TABLE IF NOT EXISTS detalle_consumo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    orden_id INTEGER NOT NULL REFERENCES ordenes(id),
    repuesto_id INTEGER NOT NULL REFERENCES repuestos(id),
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    subtotal INTEGER NOT NULL,
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS movimientos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    repuesto_id INTEGER NOT NULL REFERENCES repuestos(id),
    cantidad INTEGER NOT NULL,
    referencia TEXT NOT NULL,
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fotos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    orden_id INTEGER NOT NULL REFERENCES ordenes(id),
    tipo TEXT NOT NULL DEFAULT 'Ingreso',
    nota TEXT NOT NULL DEFAULT '',
    imagen TEXT NOT NULL,
    creado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS historial_estados (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    orden_id INTEGER NOT NULL REFERENCES ordenes(id),
    estado TEXT NOT NULL,
    usuario TEXT NOT NULL DEFAULT '',
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS recordatorios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,
    referencia TEXT NOT NULL,
    cliente_id INTEGER REFERENCES clientes(id),
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notificaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,
    titulo TEXT NOT NULL,
    mensaje TEXT NOT NULL,
    cliente_id INTEGER REFERENCES clientes(id),
    orden_id INTEGER REFERENCES ordenes(id),
    canal TEXT NOT NULL DEFAULT 'pantalla',
    entregas TEXT NOT NULL DEFAULT '',
    leida INTEGER NOT NULL DEFAULT 0,
    fecha TEXT NOT NULL
);
"""


ESQUEMA_PG = (ESQUEMA
              .replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
              .replace(" DEFAULT (datetime('now','localtime'))", ""))

# Columnas agregadas después de la primera versión: se crean si la base ya existía.
MIGRACIONES = [
    ("usuarios", "cliente_id", "INTEGER"),
    ("repuestos", "precio_venta", "INTEGER NOT NULL DEFAULT 0"),
    ("ordenes", "numero_factura", "TEXT"),
    ("ordenes", "fecha_factura", "TEXT"),
    ("notificaciones", "entregas", "TEXT NOT NULL DEFAULT ''"),
    ("usuarios", "correo_confirmado", "INTEGER NOT NULL DEFAULT 0"),
    # Aprobación de la cotización, mecánico asignado, entrega, garantía y calificación
    ("ordenes", "aprobacion", "TEXT NOT NULL DEFAULT 'Pendiente'"),
    ("ordenes", "aprobacion_fecha", "TEXT"),
    ("ordenes", "aprobacion_nota", "TEXT NOT NULL DEFAULT ''"),
    ("ordenes", "mecanico_id", "INTEGER"),
    ("ordenes", "fecha_entrega", "TEXT"),
    ("ordenes", "calificacion", "INTEGER"),
    ("ordenes", "comentario", "TEXT NOT NULL DEFAULT ''"),
    ("ordenes", "calificado", "TEXT"),
    ("solicitudes", "decision", "TEXT NOT NULL DEFAULT ''"),
    ("solicitudes", "decidido", "TEXT"),
]

# Tablas cuya clave primaria no es "id" (no devuelven RETURNING id).
SIN_ID = ("vehiculos",)


class Database:
    """Envoltorio fino sobre la base de datos.

    - SQLite (por defecto, desarrollo y pruebas): DATABASE_PATH.
    - PostgreSQL (producción, base permanente): DATABASE_URL=postgres://...
    Los repositorios escriben SQL estándar con marcadores "?"; aquí se adapta al motor.
    """

    def __init__(self, ruta: str, url: str = None):
        self.lock = threading.RLock()
        self._en_tx = 0
        self.postgres = bool(url)
        self._url = url
        if self.postgres:
            self._conectar_pg()
        else:
            if ruta != ":memory:":
                Path(ruta).parent.mkdir(parents=True, exist_ok=True)
            self.conn = sqlite3.connect(ruta, check_same_thread=False, isolation_level=None)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON")

    def _conectar_pg(self):
        import psycopg
        from psycopg.rows import dict_row
        # keepalives: Neon y otros servicios cortan conexiones inactivas.
        self.conn = psycopg.connect(self._url, autocommit=True, row_factory=dict_row,
                                    keepalives=1, keepalives_idle=30, keepalives_interval=10, keepalives_count=3)

    def _run(self, sql, params=()):
        """Ejecuta una sentencia. En PostgreSQL, si la conexión se cerró (por ejemplo, la base
        gratuita se suspendió por inactividad) se reconecta y se intenta una vez más."""
        if not self.postgres:
            return self.conn.execute(sql, params)
        import psycopg
        if self.conn.closed and self._en_tx == 0:
            self._conectar_pg()
        try:
            return self.conn.execute(sql, params)
        except psycopg.OperationalError:
            if self._en_tx:
                raise
            try:
                self.conn.close()
            except Exception:
                pass
            self._conectar_pg()
            return self.conn.execute(sql, params)

    def _sql(self, sql):
        return sql.replace("?", "%s") if self.postgres else sql

    def crear_esquema(self):
        if self.postgres:
            with self.lock:
                for stmt in ESQUEMA_PG.split(";"):
                    if stmt.strip():
                        self._run(stmt)
        else:
            self.conn.executescript(ESQUEMA)
        for tabla, columna, tipo in MIGRACIONES:
            existe = self.one(
                "SELECT 1 AS si FROM information_schema.columns WHERE table_name=? AND column_name=?", (tabla, columna)
            ) if self.postgres else any(
                c["name"] == columna for c in self.query(f"PRAGMA table_info({tabla})"))
            if not existe:
                self.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {tipo}")

    def query(self, sql, params=()):
        with self.lock:
            return [dict(r) for r in self._run(self._sql(sql), params).fetchall()]

    def one(self, sql, params=()):
        filas = self.query(sql, params)
        return filas[0] if filas else None

    def execute(self, sql, params=()):
        with self.lock:
            if self.postgres:
                es_insert = sql.lstrip().upper().startswith("INSERT")
                con_id = es_insert and not any(f"INTO {t}" in sql for t in SIN_ID)
                cur = self._run(self._sql(sql) + (" RETURNING id" if con_id else ""), params)
                return cur.fetchone()["id"] if con_id else None
            cur = self.conn.execute(sql, params)
            return cur.lastrowid

    def transaccion(self):
        db = self

        class _Tx:
            def __enter__(self):
                db.lock.acquire()
                if db._en_tx == 0:
                    try:
                        db._run("BEGIN")
                    except Exception:
                        db.lock.release()
                        raise
                db._en_tx += 1
                return db

            def __exit__(self, exc_type, exc, tb):
                db._en_tx -= 1
                try:
                    if db._en_tx == 0:
                        db.conn.execute("ROLLBACK" if exc_type else "COMMIT")
                finally:
                    db.lock.release()
                return False

        return _Tx()

    def vacia(self):
        return self.one("SELECT COUNT(*) AS n FROM repuestos")["n"] == 0
