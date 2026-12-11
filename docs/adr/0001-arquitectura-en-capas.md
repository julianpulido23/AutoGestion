# ADR-0001 · Arquitectura en capas modular para evolucionar el MVP

- **Estado:** Aceptado (FPI-17)
- **Contexto:** el MVP heredado mezclaba rutas web y reglas del taller; había que crecer sin romper la operación.
- **Decisión:** capas `api` (rutas Flask) → `services` (reglas del taller) → `persistence` (repositorios SQL) → `domain` (modelos, validaciones, excepciones). Las dependencias se arman a mano en `app/contenedor.py` (inversión de dependencias).
- **Alternativas:** dejar la lógica en las rutas (más rápido hoy, imposible de probar aislado).
- **Consecuencias:** + pruebas por servicio con SQLite en memoria y PostgreSQL; + cambiar de SQLite a PostgreSQL no tocó los servicios. − más archivos y clases.
