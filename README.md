# AutoGestión

**Software para la gestión de talleres automotrices** · Proyecto académico
Héctor Julián Pulido Aldana · Profesor: Miguel Eduardo Posada Haddad

AutoGestión centraliza la operación y el inventario del taller en un MVP. Reemplaza los cuadernos y los archivos dispersos por una sola fuente de información: cada vehículo, orden y repuesto queda trazable por placa, y el cliente recibe el estado de su vehículo sin tener que llamar.

## Funcionalidades (requisitos principales)

| Código | Requisito | Dónde está en la app |
|---|---|---|
| RF-01 | Registro de clientes y vehículos: documento, contacto y placa | *Clientes y vehículos* → “Registrar cliente y vehículo” (incluye firma digital) |
| RF-02 | Órdenes de servicio: diagnóstico, tareas y repuestos por placa | *Órdenes de servicio* → “Crear orden de servicio” / “Gestionar” |
| RF-03 | Inventario con descuento automático: stock y alertas de mínimo | *Inventario* (entradas, salidas, alertas, CSV). Al asignar un repuesto a una orden el stock baja solo |
| RF-04 | Estado de la orden y aviso al cliente: diagnóstico → reparación → listo | Botones de estado en la orden, *Flujo rápido para patio* y *Notificaciones* |
| HU-04 | Historial de mantenimiento por placa | *Historial por placa* |
| HU-05 | Reportes | *Reportes*: órdenes por estado, inventario que requiere atención, y ganancias e inversión del mes (con reporte en PDF) |

Funciones agregadas para la operación diaria del taller:

| Función | Dónde está |
|---|---|
| Orden con cliente nuevo de una vez | *Nueva orden* → “Cliente nuevo”: se registran cliente, carro y orden en un solo paso |
| Mano de obra, cotización y factura en PDF | En la orden: servicios, “Cotización PDF” y “Generar factura” (F-0001, F-0002…) |
| Compras de stock | *Compras de stock*: proveedores guardados, factura de compra en PDF; el costo de compra queda separado del precio de venta |
| Reporte de inventario en PDF | *Inventario* → “Reporte PDF” |
| Avisos por WhatsApp, SMS y correo | Automáticos si se configuran las variables (ver abajo) y con un toque desde *Notificaciones* |
| Página de inicio para clientes | “Consultar orden” (solo con la placa), “Agendar cita” (con horarios libres) y “Crear cuenta” / “¿Olvidaste tu contraseña?” |
| Cuenta de cliente | Entra con su correo o la placa: ve el estado y el presupuesto de todos sus carros, descarga cotizaciones y facturas, agenda citas y pide cotizaciones |
| Citas y cotizaciones (taller) | *Citas*: confirmar, cancelar o convertir la cita en orden, y responder cotizaciones |
| Aprobación de la cotización | El cliente aprueba o rechaza con un botón en el correo (sin iniciar sesión) o desde su cuenta; el taller ve la respuesta en la orden y le llega un aviso |
| Fotos del vehículo | En la orden: fotos "al recibirlo", "daño encontrado" y "trabajo hecho" (se reducen en el celular antes de subir). El cliente las ve en su cuenta |
| Recordatorios automáticos | Correo un día antes de la cita y cuando le toca mantenimiento (cada `MESES_MANTENIMIENTO`, 6 por defecto). Se revisa solo cada hora; también hay botón "Enviar ahora" en *Citas* |
| Garantía y calificación | Al entregar, el correo trae la garantía (`GARANTIA_DIAS`, 30 por defecto) y estrellas para calificar; el cliente también califica desde su cuenta |
| Panel de mecánicos | *Mecánicos*: órdenes asignadas a cada uno, tiempo promedio hasta dejar el carro listo, calificación y órdenes sin asignar. Historial de estados en cada orden |

### Avisos automáticos al cliente (opcional)

Sin configurar nada, cada aviso queda en *Notificaciones* con botones de WhatsApp, correo y SMS que abren el mensaje listo para enviar.
Para que se envíen solos al cambiar el estado de una orden, agregue estas variables en Render (*Environment*):

| Canal | Variables | De dónde salen |
|---|---|---|
| WhatsApp y SMS | `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_SMS_FROM`, `TWILIO_WHATSAPP_FROM` | Cuenta de [Twilio](https://www.twilio.com) (la prueba gratis solo envía a números verificados; WhatsApp usa el *sandbox* de Twilio) |
| Correo | `BREVO_API_KEY`, `CORREO_REMITENTE` | Cuenta gratis de [Brevo](https://www.brevo.com) con su Gmail verificado como remitente. Se usa API HTTP porque Render gratis bloquea el envío por SMTP |
| Correo (en un PC o servidor propio) | `GMAIL_USUARIO`, `GMAIL_CLAVE_APP` | Contraseña de aplicación de Google |
| Avisos al taller (opcional) | `CORREO_TALLER` | Correo donde el taller recibe las citas y solicitudes de cotización nuevas (si no se pone, se usa `CORREO_REMITENTE`) |

Correos que envía la app cuando el correo está configurado:

| Momento | Correo | Adjunto |
|---|---|---|
| Registro | Bienvenida con botón para confirmar el correo | |
| ¿Olvidó su contraseña? | Enlace para crear una contraseña nueva (sirve 1 hora y una sola vez) y aviso de "contraseña cambiada" | |
| Orden creada y cada cambio de estado | Barra de avance (Diagnóstico → Reparación → Listo → Entregado) con los datos de la orden, botones Aprobar / Rechazar cuando hay valor y, al entregar, garantía y estrellas | Cotización PDF al crear la orden y al entrar a reparación; factura o cotización al estar listo; factura al entregar |
| Factura generada | Número y total de la factura | Factura PDF |
| Cotización respondida | Respuesta y valor del taller | Cotización PDF |
| Cita agendada, confirmada o cancelada | Fecha, hora y placa | |
| Botón "Enviar al correo" en la cotización o la factura | El documento pedido | Cotización o factura PDF |
| Cita o solicitud de cotización nueva | Aviso interno para el taller | |
| Cliente aprueba o rechaza una cotización, o califica con 3 estrellas o menos | Aviso interno para el taller | |
| Día antes de la cita / mantenimiento pendiente | Recordatorio al cliente | |

Requisitos no funcionales:

- **RNF-01 · Carga ≤ 1,5 s en móvil:** frontend sin frameworks, sin dependencias de CDN y con fuentes locales.
- **RNF-02 · Estado en ≤ 3 toques:** el *Flujo rápido para patio* cambia el estado en 2 toques (vehículo y nuevo estado), o en 3 si hay que confirmar.
- **RNF-03 · bcrypt + TLS:** las contraseñas se guardan con bcrypt, las sesiones usan JWT y en producción se fuerza HTTPS con HSTS.

## Arquitectura del software

La app usa un diseño por capas, aplica SOLID y mantiene bajo acoplamiento:

```
1. Presentación web        app/static/        Panel del taller · vista de patio móvil · firma digital
2. API REST/controladores  app/api/           Recibe solicitudes HTTPS/JSON y valida los datos (JWT)
3. Servicios de negocio    app/services/      OrdenService · InventarioService · NotificacionService
4. Persistencia y dominio  app/persistence/   Cliente · Vehículo · Orden · Repuesto · DetalleConsumo
                           app/domain/
Transversal:  Seguridad (bcrypt · HTTPS/TLS 1.2+)  ·  Mensajería asíncrona (INotificadorService · SMS / WhatsApp)
```

- **Stack:** Python 3.11 + Flask (backend), PostgreSQL en producción y SQLite en desarrollo (base de datos), y HTML5 + CSS + JavaScript (frontend web y móvil).
- **Inyección de dependencias:** `app/contenedor.py` arma los servicios. Los servicios dependen de repositorios, no de SQL (DIP).
- **Puerto de notificación:** `INotificadorService` tiene dos adaptadores: `NotificadorPantalla` (solo registra el aviso) y `NotificadorMultiCanal`, que es asíncrono y envía por WhatsApp y SMS (Twilio) y correo (Brevo o Gmail).
- **Validación de datos:** `app/domain/validaciones.py` (y `app/static/js/validaciones.js` en los formularios) revisa correo, cédula colombiana (6 a 10 dígitos) y celular (10 dígitos que empiezan por 3, acepta +57).
- **Contrato de la API:** [`docs/api/openapi.yaml`](docs/api/openapi.yaml) (OpenAPI 3.0, Nivel 2 de Richardson, JWT).
- **Diagramas UML:** [`docs/architecture/design_diagrams.md`](docs/architecture/design_diagrams.md).

## Cómo ejecutarlo en su computador

**Paso a paso para Windows con Visual Studio Code y PostgreSQL:** [`docs/GUIA_VSCODE_POSTGRESQL.md`](docs/GUIA_VSCODE_POSTGRESQL.md).
La conexión se configura en un archivo `.env` (copie `.env.example`). El script de las tablas está en
[`docs/database/esquema_postgresql.sql`](docs/database/esquema_postgresql.sql), aunque la app las crea sola.

Versión corta (requisito: Python 3.11 o superior):

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Iniciar el servidor
python run.py

# 3. Abrir en el navegador
#    http://localhost:5000
```

Cuentas de demostración:

| Rol | Correo | Contraseña |
|---|---|---|
| Propietario del taller | admin@autogestion.com | Admin123* |
| Mecánico de patio | mecanico@autogestion.com | Mecanico123* |
| Cliente (Laura Méndez) | laura.mendez@email.com o placa KLM-284 | Cliente123* |

La primera vez se crea la base `instance/autogestion.db` (SQLite) con los datos de demostración del póster: 7 repuestos, 51 unidades, 2 órdenes activas y 3 alertas. Para volver a empezar, borre ese archivo. Las bases que ya existían se actualizan solas (columnas y tablas nuevas) al arrancar.

### Base de datos

| Entorno | Motor | Cómo se elige |
|---|---|---|
| Desarrollo y pruebas | SQLite | Por defecto (`DATABASE_PATH`) |
| Producción (Render) y Docker | PostgreSQL 16, permanente | Variable `DATABASE_URL=postgresql://...` |

Las tablas se crean solas al arrancar: `usuarios`, `clientes`, `vehiculos`, `repuestos`, `ordenes`, `detalle_consumo`, `movimientos` y `notificaciones`. El esquema está en `app/persistence/db.py`. Para correr las pruebas contra PostgreSQL use `TEST_DATABASE_URL=postgresql://... pytest`.

**Modo demostración sin servidor:** si abre la app con `?demo=1` (o la publica como página estática), funciona solo en el navegador con las mismas reglas de negocio y guarda los datos en `localStorage`.

### Con Docker

```bash
docker compose up -d --build
# http://localhost:8000
```

## Pruebas y validación

```bash
pytest -v
```

Las 73 pruebas automatizadas incluyen las tres del póster:

| Prueba del póster | Archivo | Resultado esperado |
|---|---|---|
| Creación de órdenes: `crearOrden_conPlacaValida` | `tests/test_ordenes.py` | **201** y la orden queda vinculada a la placa |
| Inventario, stock insuficiente: `descontarStock_cantidadInsuficiente` | `tests/test_inventario.py` | Lanza una **excepción** y no deja saldos negativos |
| Autenticación y HTTPS (bcrypt + JWT) | `tests/test_auth.py` | Hash bcrypt, JWT válido, 401 sin token, redirección a HTTPS con HSTS |

Las demás pruebas cubren compras, facturas, reporte mensual, avisos por canal, portal del cliente, citas y validación de correo, cédula y celular.

Además, el pipeline de GitHub Actions (`.github/workflows/ci.yml`) ejecuta **linter → pruebas → build de Docker** en cada push.

## Despliegue en Render (gratis)

1. Entre a [render.com](https://render.com) con su cuenta de GitHub.
2. Haga clic en **New → Blueprint** y elija el repositorio `AutoGestion`.
3. Render lee `render.yaml`: crea la base **PostgreSQL** `autogestion-db`, instala, arranca con gunicorn, genera la `SECRET_KEY` y conecta la base mediante `DATABASE_URL`. Después haga clic en **Apply**.
4. En 2 o 3 minutos queda publicado en `https://autogestion-XXXX.onrender.com`.

Tenga en cuenta dos cosas del plan gratuito:

- El servicio web se “duerme” tras 15 minutos sin uso, y la primera visita después de eso tarda unos 30 a 50 segundos.
- La base PostgreSQL gratuita de Render vence a los 30 días. Para conservarla después, cámbiela a un plan pago desde el panel de Render.

## Estructura del proyecto

```
app/
  __init__.py          create_app(): rutas, HTTPS forzado, cabeceras de seguridad y errores
  config.py            Configuración por variables de entorno
  contenedor.py        Composición de dependencias
  domain/              Modelos (Cliente, Vehiculo, OrdenDeServicio, Repuesto, DetalleConsumo) y excepciones
  persistence/         SQLite: esquema, repositorios y datos de demostración
  services/            Reglas de negocio: órdenes, inventario, clientes, notificaciones, auth y reportes
  api/                 Controladores REST /api/v1 (protegidos con JWT)
  static/              Interfaz web: index.html, css/, js/, fuentes y logo
tests/                 Pruebas con pytest
docs/api/openapi.yaml  Contrato de la API
Dockerfile, docker-compose.yml, render.yaml, .github/workflows/ci.yml
```

## Referencias

- IEEE Computer Society. *SWEBOK Guide*, versión 4.0.
- ISO/IEC/IEEE 12207. *Software Life Cycle Processes*.
- ISO/IEC/IEEE 29148:2018. *Requirements Engineering*.
- Brooks, F. *The Mythical Man-Month* · Scrum Guide 2020.
- Martin, R. C. *Clean Code* · Fowler, M. *Refactoring*.
