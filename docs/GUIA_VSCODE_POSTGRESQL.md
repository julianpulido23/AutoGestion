# Guía: correr AutoGestión en Visual Studio Code con PostgreSQL (Windows)

Con esta guía el proyecto queda corriendo en su computador y todos los datos (clientes, órdenes, inventario,
compras, citas y cuentas) quedan guardados en PostgreSQL.

Tiempo aproximado: 20 minutos.

---

## 1. Instalar lo necesario (una sola vez)

### 1.1 Python
1. Descárguelo de <https://www.python.org/downloads/> (versión 3.11 o más nueva).
2. Al instalar, **marque la casilla “Add python.exe to PATH”** y luego *Install Now*.
3. Para comprobar, abra *PowerShell* y escriba `python --version`. Debe salir algo como `Python 3.13.x`.

### 1.2 Visual Studio Code
1. Descárguelo de <https://code.visualstudio.com/> e instálelo.
2. Ábralo, vaya a **Extensiones** (Ctrl+Shift+X) e instale **Python** (de Microsoft).
   Al abrir el proyecto, VS Code también le sugiere las extensiones recomendadas.

### 1.3 PostgreSQL
1. Entre a <https://www.postgresql.org/download/windows/> y haga clic en *Download the installer* (instalador de EDB).
   Descargue la versión más reciente para Windows x86-64.
2. Durante la instalación:
   - Deje marcados **PostgreSQL Server**, **pgAdmin 4** y **Command Line Tools**.
   - Le pide una **contraseña para el usuario `postgres`**. Escríbala y **guárdela bien**, porque la va a necesitar.
   - Puerto: deje **5432**.
   - Al final puede desmarcar *Stack Builder*, no hace falta.

---

## 2. Crear la base de datos

1. Abra **pgAdmin 4** (búsquelo en el menú Inicio).
2. A la izquierda haga clic en **Servers → PostgreSQL**. Le pide la contraseña del usuario `postgres`.
3. Clic derecho en **Databases → Create → Database…**
4. En *Database* escriba `autogestion` y haga clic en **Save**.

No tiene que crear las tablas: la aplicación las crea sola la primera vez que arranca.
Si quiere verlas o crearlas a mano, el script está en `docs/database/esquema_postgresql.sql`
(en pgAdmin: clic derecho en `autogestion` → *Query Tool* → abrir el archivo → ejecutar ▶).

---

## 3. Abrir el proyecto en VS Code

1. Descomprima `AutoGestion-codigo-fuente.zip`, o clone el repositorio:
   `git clone https://github.com/julianpulido23/autogestion.git`
2. En VS Code: **File → Open Folder…** y elija la carpeta `AutoGestion` (la que tiene `run.py`).
3. Abra la terminal de VS Code: **Terminal → New Terminal**.

### 3.1 Crear el entorno e instalar las librerías
Copie estos comandos en la terminal, uno por uno:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Si al activar le sale un error rojo de “ejecución de scripts deshabilitada”, ejecute esto una vez y repita el `activate`:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Cuando el entorno está activo, la terminal muestra `(.venv)` al principio de la línea.
Si VS Code pregunta *“We noticed a new environment… select it?”*, responda **Yes**.

### 3.2 Conectar con PostgreSQL (archivo .env)
1. En la carpeta del proyecto, copie el archivo `.env.example` y péguelo con el nombre **`.env`**.
2. Abra `.env` y cambie `SU_CONTRASEÑA` por la contraseña que le puso al usuario `postgres`:

```
DATABASE_URL=postgresql://postgres:MiClave123@localhost:5432/autogestion
SECRET_KEY=escriba-aqui-un-texto-largo-y-secreto-de-32-o-mas-letras
```

Si la contraseña tiene símbolos, cámbielos así dentro de la dirección: `@` → `%40`, `#` → `%23`, `/` → `%2F`, `:` → `%3A`.

El archivo `.env` no se sube a GitHub (está en `.gitignore`), así su contraseña queda solo en su computador.

---

## 4. Ejecutar la aplicación

Tiene dos opciones:

- **Con el botón:** presione **F5** (o *Run → Start Debugging*) y elija **“AutoGestión (servidor local)”**.
- **Con la terminal:** `python run.py`

Después abra en el navegador: <http://localhost:5000>

Para comprobar que está usando PostgreSQL, abra <http://localhost:5000/api/v1/health>. Debe decir `"base_datos":"postgresql"`.

Cuentas de demostración:

| Rol | Usuario | Contraseña |
|---|---|---|
| Propietario | admin@autogestion.com | Admin123* |
| Mecánico | mecanico@autogestion.com | Mecanico123* |
| Cliente | placa KLM-284 (o laura.mendez@email.com) | Cliente123* |

Para empezar con la base vacía, sin datos de demostración, ponga `SEED_DEMO=0` en `.env` **antes** del primer arranque.

---

## 5. Ver los datos guardados

En pgAdmin: **autogestion → Schemas → public → Tables**. Clic derecho en una tabla (por ejemplo `clientes`)
→ **View/Edit Data → All Rows**.

Tablas principales: `usuarios`, `clientes`, `vehiculos`, `ordenes`, `servicios_orden`, `detalle_consumo`,
`repuestos`, `movimientos`, `proveedores`, `compras`, `compra_items`, `citas`, `solicitudes`, `notificaciones`.

---

## 6. Correr las pruebas

Con el entorno activo:

```powershell
pytest -v
```

Las pruebas usan una base en memoria, así que no tocan sus datos.
También puede usar el ícono del matraz (*Testing*) en la barra izquierda de VS Code.

---

## 7. Problemas comunes

| Mensaje | Qué hacer |
|---|---|
| `password authentication failed for user "postgres"` | La contraseña en `.env` no es la correcta. Revísela (y los símbolos especiales del paso 3.2). |
| `connection refused` / `could not connect to server` | PostgreSQL no está encendido. Abra *Servicios* de Windows (`services.msc`) e inicie **postgresql-x64-…** |
| `database "autogestion" does not exist` | Cree la base en pgAdmin (paso 2). |
| `No module named flask` (u otro módulo) | Active el entorno (`.venv\Scripts\activate`) y repita `pip install -r requirements.txt`. |
| `Address already in use` en el puerto 5000 | Ya hay otra copia corriendo. Ciérrela, o use otro puerto: `$env:PORT=5001; python run.py` |

---

## 8. En Render (la página publicada)

En Render la conexión no se hace con `.env`, sino con la variable **`DATABASE_URL`** del servicio web
(*Environment*), con la **Internal Database URL** de la base PostgreSQL de Render.
Si no está configurada, la app funciona con una base temporal que **se borra cada vez que Render reinicia el servicio**.
En ese caso, en el panel del taller sale un aviso en rojo.
