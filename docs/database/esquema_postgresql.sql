-- AutoGestión · Script para crear las tablas en PostgreSQL
-- No es obligatorio ejecutarlo: la aplicación crea (y actualiza) las tablas sola la primera vez que arranca.
-- Sirve para revisar el modelo de datos o crear la base a mano desde pgAdmin (Query Tool) o psql:
--   psql -U postgres -d autogestion -f docs/database/esquema_postgresql.sql
CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    nombre TEXT NOT NULL,
    correo TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    rol TEXT NOT NULL,
    cliente_id INTEGER
);
CREATE TABLE IF NOT EXISTS clientes (
    id SERIAL PRIMARY KEY,
    documento TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    telefono TEXT NOT NULL,
    correo TEXT NOT NULL,
    firma TEXT,
    firma_fecha TEXT,
    creado TEXT NOT NULL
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
    id SERIAL PRIMARY KEY,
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
    id SERIAL PRIMARY KEY,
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
    id SERIAL PRIMARY KEY,
    orden_id INTEGER NOT NULL REFERENCES ordenes(id),
    descripcion TEXT NOT NULL,
    valor INTEGER NOT NULL CHECK (valor >= 0),
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS proveedores (
    id SERIAL PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE,
    nit TEXT NOT NULL DEFAULT '',
    telefono TEXT NOT NULL DEFAULT '',
    correo TEXT NOT NULL DEFAULT '',
    direccion TEXT NOT NULL DEFAULT '',
    creado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS compras (
    id SERIAL PRIMARY KEY,
    numero TEXT NOT NULL UNIQUE,
    proveedor_id INTEGER NOT NULL REFERENCES proveedores(id),
    fecha TEXT NOT NULL,
    total INTEGER NOT NULL,
    notas TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS compra_items (
    id SERIAL PRIMARY KEY,
    compra_id INTEGER NOT NULL REFERENCES compras(id),
    repuesto_id INTEGER NOT NULL REFERENCES repuestos(id),
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    costo_unitario INTEGER NOT NULL CHECK (costo_unitario >= 0),
    subtotal INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS citas (
    id SERIAL PRIMARY KEY,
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
    id SERIAL PRIMARY KEY,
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
    id SERIAL PRIMARY KEY,
    orden_id INTEGER NOT NULL REFERENCES ordenes(id),
    repuesto_id INTEGER NOT NULL REFERENCES repuestos(id),
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    subtotal INTEGER NOT NULL,
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS movimientos (
    id SERIAL PRIMARY KEY,
    repuesto_id INTEGER NOT NULL REFERENCES repuestos(id),
    cantidad INTEGER NOT NULL,
    referencia TEXT NOT NULL,
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fotos (
    id SERIAL PRIMARY KEY,
    orden_id INTEGER NOT NULL REFERENCES ordenes(id),
    tipo TEXT NOT NULL DEFAULT 'Ingreso',
    nota TEXT NOT NULL DEFAULT '',
    imagen TEXT NOT NULL,
    creado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS historial_estados (
    id SERIAL PRIMARY KEY,
    orden_id INTEGER NOT NULL REFERENCES ordenes(id),
    estado TEXT NOT NULL,
    usuario TEXT NOT NULL DEFAULT '',
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS recordatorios (
    id SERIAL PRIMARY KEY,
    tipo TEXT NOT NULL,
    referencia TEXT NOT NULL,
    cliente_id INTEGER REFERENCES clientes(id),
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notificaciones (
    id SERIAL PRIMARY KEY,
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

-- Columnas agregadas en versiones posteriores (la app las agrega sola si faltan)
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS cliente_id INTEGER;
ALTER TABLE repuestos ADD COLUMN IF NOT EXISTS precio_venta INTEGER NOT NULL DEFAULT 0;
ALTER TABLE ordenes ADD COLUMN IF NOT EXISTS numero_factura TEXT;
ALTER TABLE ordenes ADD COLUMN IF NOT EXISTS fecha_factura TEXT;
ALTER TABLE notificaciones ADD COLUMN IF NOT EXISTS entregas TEXT NOT NULL DEFAULT '';
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS correo_confirmado INTEGER NOT NULL DEFAULT 0;
ALTER TABLE ordenes ADD COLUMN IF NOT EXISTS aprobacion TEXT NOT NULL DEFAULT 'Pendiente';
ALTER TABLE ordenes ADD COLUMN IF NOT EXISTS aprobacion_fecha TEXT;
ALTER TABLE ordenes ADD COLUMN IF NOT EXISTS aprobacion_nota TEXT NOT NULL DEFAULT '';
ALTER TABLE ordenes ADD COLUMN IF NOT EXISTS mecanico_id INTEGER;
ALTER TABLE ordenes ADD COLUMN IF NOT EXISTS fecha_entrega TEXT;
ALTER TABLE ordenes ADD COLUMN IF NOT EXISTS calificacion INTEGER;
ALTER TABLE ordenes ADD COLUMN IF NOT EXISTS comentario TEXT NOT NULL DEFAULT '';
ALTER TABLE ordenes ADD COLUMN IF NOT EXISTS calificado TEXT;
ALTER TABLE solicitudes ADD COLUMN IF NOT EXISTS decision TEXT NOT NULL DEFAULT '';
ALTER TABLE solicitudes ADD COLUMN IF NOT EXISTS decidido TEXT;
