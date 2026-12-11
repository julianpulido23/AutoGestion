# ADR-0003 · Monolito modular en capas frente a microservicios

- **Estado:** Aceptado (FPI-19)
- **Contexto:** un solo taller, un desarrollador, presupuesto cero (Render y Neon gratis), drivers de usabilidad, fiabilidad y mantenibilidad.
- **Decisión:** un solo servicio Flask desplegado en Render con PostgreSQL en Neon.
- **Alternativas:** microservicios (órdenes, inventario, notificaciones) — descartado por costo, latencia de red y fallos distribuidos.
- **Consecuencias:** + un despliegue (~47 s), transacciones locales entre orden e inventario. − sin escalado ni aislamiento de fallos por módulo; si el taller pasa a varias sedes se revisa con un ADR nuevo.
- **Qué cambiaría la decisión:** varias sedes con datos separados, más de 5 desarrolladores trabajando en paralelo, o un módulo con carga muy distinta (p. ej. notificaciones masivas).
