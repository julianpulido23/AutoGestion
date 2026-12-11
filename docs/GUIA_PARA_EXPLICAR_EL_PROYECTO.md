# Guía para explicar AutoGestión en la sustentación

Lea esto una vez con el proyecto abierto en VS Code. Si sabe responder las preguntas de la sección 6, está preparado.

## 1. Mapa del proyecto (qué hay en cada carpeta)

```
AutoGestion/
├── run.py                 → arranca la app en su PC: python run.py → http://localhost:5000
├── wsgi.py                → arranca la app en Render (gunicorn wsgi:app)
├── requirements.txt       → librerías de Python
├── render.yaml            → cómo se despliega en Render
├── .env.example           → modelo del archivo .env (conexión a la base en su PC)
├── app/
│   ├── __init__.py        → crea la app Flask, seguridad HTTPS y manejo de errores
│   ├── config.py          → lee las variables (DATABASE_URL, SECRET_KEY…) del .env o de Render
│   ├── contenedor.py      → arma todo: conecta la base y le pasa los repositorios a los servicios
│   ├── api/               → las rutas (URL) que llama la pantalla: /api/v1/ordenes, /clientes…
│   ├── services/          → las reglas del taller (crear orden, descontar stock, enviar correos, PDF)
│   ├── persistence/       → la base de datos: db.py (conexión), repositorios.py (consultas SQL), seed.py (datos de demo)
│   ├── domain/            → modelos (Orden, Cliente, Repuesto), validaciones y errores
│   └── static/            → la página web: index.html, css/, js/app.js (pantallas), js/api.js (llamadas al servidor)
├── tests/                 → 95 pruebas automáticas (python -m pytest -q)
└── docs/
    ├── database/esquema_postgresql.sql   → el script de las 17 tablas
    ├── adr/                              → decisiones de arquitectura (ADR-0001 a 0005)
    ├── api/openapi.yaml                  → contrato de la API
    └── architecture/design_diagrams.md   → diagramas UML
```

Regla para explicarlo: **pantalla → api → services → persistence → base de datos**. Cada capa solo habla con la de abajo.

## 2. Cómo está conectada la base de datos (paso a paso)

**En producción (la página en internet):** la base es PostgreSQL en **Neon** (gratis). La app está en **Render**.

1. En Render → servicio *autogestion* → *Environment* está la variable `DATABASE_URL`. Su valor es la dirección de Neon
   (`postgresql://usuario:clave@servidor.neon.tech/neondb?sslmode=require`). **No muestre el valor real**, es secreto.
2. `app/config.py` lee esa variable:
   ```python
   DATABASE_URL = os.environ.get("DATABASE_URL") or None
   ```
3. `app/contenedor.py` crea la conexión:
   ```python
   self.db = Database(config["DATABASE"], config.get("DATABASE_URL"))
   ```
4. `app/persistence/db.py`, clase `Database`:
   - Si hay `DATABASE_URL`, se conecta a PostgreSQL con la librería **psycopg** (`_conectar_pg`).
   - Si no hay, usa **SQLite** en el archivo `instance/autogestion.db`, que sirve para probar en su PC sin instalar nada.
   - Los repositorios escriben SQL con `?` y `_sql()` lo cambia a `%s` cuando es PostgreSQL. Por eso el mismo código sirve para las dos bases.
   - `crear_esquema()` crea las tablas si no existen (`CREATE TABLE IF NOT EXISTS`) y agrega columnas nuevas (lista `MIGRACIONES`). Por eso no hay que correr el script a mano.
   - Si Neon cierra la conexión por inactividad, `_run()` se reconecta solo.
5. `app/persistence/repositorios.py` tiene las consultas. Ejemplo: `OrdenRepositorio.listar()` hace el `SELECT` de las órdenes.

**En su PC con PostgreSQL** (guía completa en `docs/GUIA_VSCODE_POSTGRESQL.md`):
1. Cree una base llamada `autogestion` en pgAdmin.
2. Copie `.env.example` con el nombre `.env` y ponga su usuario y contraseña de PostgreSQL:
   `DATABASE_URL=postgresql://postgres:SU_CONTRASEÑA@localhost:5432/autogestion`
3. `pip install -r requirements.txt` y luego `python run.py`.
4. Abra http://localhost:5000. Las tablas se crean solas. Si quiere mostrarlas, abra pgAdmin → autogestion → Schemas → public → Tables.

**El script de la base:** `docs/database/esquema_postgresql.sql` (17 tablas). Se puede ejecutar en pgAdmin (Query Tool) o con
`psql -U postgres -d autogestion -f docs/database/esquema_postgresql.sql`.

Tablas principales: `clientes`, `vehiculos` (por placa), `ordenes`, `servicios_orden`, `detalle_consumo` (repuestos usados en cada orden),
`repuestos`, `movimientos` (entradas y salidas de stock), `usuarios`, `citas`, `solicitudes` (cotizaciones), `proveedores`, `compras`,
`compra_items`, `notificaciones`, `fotos`, `historial_estados`, `recordatorios`.

## 3. Lo que pasa cuando se toca un botón (ejemplo para explicar)

Botón **"Pasar a En Reparación"** en una orden:

1. `app/static/js/app.js` → función `cambiarEstado()` llama a `Api.patch('/ordenes/5/estado', {estado: 'En Reparación'})`.
2. `app/static/js/api.js` hace el `fetch` al servidor con el token JWT de la sesión.
3. `app/api/ordenes.py` → ruta `PATCH /ordenes/<id>/estado` revisa el token y llama al servicio.
4. `app/services/orden_service.py` → `cambiar_estado()` valida que el estado sea correcto, lo guarda y registra quién lo movió.
5. `app/persistence/repositorios.py` → `actualizar_estado()` hace el `UPDATE ordenes …` y el `INSERT INTO historial_estados …`.
6. `app/services/notificacion_service.py` arma el correo con la barra de avance y la cotización en PDF (`documentos_pdf.py`).
   `notificador.py` lo envía por la API de Brevo.
7. La pantalla muestra la ventana para avisar por WhatsApp con el mensaje en español.

Otro ejemplo: al asignar un repuesto, `InventarioService.descontarStock()` resta el stock dentro de una transacción. Si no alcanza, lanza `StockInsuficienteError` y no se guarda nada.

## 4. Cómo mostrarlo (guion de 5 minutos)

1. **La página en vivo** (1 min): entre como admin, muestre el panel, abra una orden y cámbiele el estado. Muestre el correo que llega.
2. **El código** (2 min): en VS Code, abra en este orden `contenedor.py` → `api/ordenes.py` → `services/orden_service.py` → `persistence/db.py`. Siga el ejemplo de la sección 3.
3. **La base** (1 min): muestre `docs/database/esquema_postgresql.sql` y, si tiene pgAdmin, las tablas con datos.
4. **Las pruebas** (1 min): en la terminal, `python -m pytest -q`. Deben salir unas 95 pruebas que pasan.

Cuentas de demostración: admin@autogestion.com / Admin123* · cliente laura.mendez@email.com / Cliente123*.

## 5. Si algo falla en vivo

- La página tarda en abrir: el plan gratis de Render se duerme. Espere unos 50 segundos y explique por qué (está en la pregunta 7 del PDF).
- No tiene internet: corra `python run.py` en su PC sin `.env`. Usa SQLite con los datos de demostración.

## 6. Preguntas sobre el código que debe saber responder

- **¿Dónde se conecta la base?** En `app/persistence/db.py`, clase `Database`. La dirección sale de `DATABASE_URL` (`config.py`).
- **¿Por qué funciona con SQLite y con PostgreSQL?** Porque los repositorios usan SQL estándar con `?` y `Database._sql()` lo adapta.
- **¿Quién crea las tablas?** `Database.crear_esquema()` al arrancar. El mismo modelo está en el script `.sql`.
- **¿Dónde están las reglas del taller?** En `app/services/`. Por ejemplo, "el stock no puede quedar negativo" está en `inventario_service.py` y en el modelo `Repuesto`.
- **¿Cómo se protege el acceso?** Login con bcrypt (`auth_service.py`), token JWT de 8 horas y el decorador `requiere_jwt` en cada ruta (`api/comun.py`).
- **¿Qué es `contenedor.py`?** El lugar donde se crean los objetos y se pasan unos a otros (inyección de dependencias).
- **¿Cómo se envía el correo?** `services/notificador.py` → clase `CanalCorreo` → API de Brevo. Render gratis bloquea SMTP, por eso no se usa Gmail directo.
- **¿Cómo se generan los PDF?** `services/documentos_pdf.py` con la librería fpdf2.
- **¿Usó IA?** Sí, como asistente. Cada cambio se probó con las pruebas automáticas y en la app, y hubo recomendaciones que se rechazaron (pregunta 10 del PDF).
