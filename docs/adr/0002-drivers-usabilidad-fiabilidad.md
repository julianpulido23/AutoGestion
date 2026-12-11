# ADR-0002 · Usabilidad, fiabilidad y mantenibilidad como drivers principales

- **Estado:** Aceptado (FPI-18). El escenario de fiabilidad "caché local y sincronización" fue corregido por el ADR-0005.
- **Contexto:** el éxito depende de que el personal de patio use la app desde el celular y de que el inventario y las órdenes cuadren; no hay carga masiva.
- **Decisión:** priorizar componentes livianos para móvil (sin frameworks ni CDN) y persistencia segura.
- **Alternativas:** priorizar desempeño/escalabilidad (no corresponde al tamaño del taller).
- **Consecuencias:** + adopción en patio, menos descuadres. − se descartan microservicios y SPA con frameworks pesados.
