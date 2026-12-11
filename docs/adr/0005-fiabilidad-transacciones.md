# ADR-0005 · Fiabilidad con transacciones en el servidor, sin caché fuera de línea

- **Estado:** Aceptado — reemplaza el escenario de fiabilidad del ADR-0002 (FPI-18)
- **Contexto:** la FPI-18 proponía guardar en caché local y sincronizar al volver la red. Al revisar el código se comprobó que eso nunca se implementó; la fiabilidad real viene de transacciones (`Database.transaccion()`), de que el stock nunca queda negativo (`StockInsuficienteError`) y de la reconexión automática con Neon.
- **Decisión:** el escenario verificable de fiabilidad pasa a ser: "si falla cualquier paso al crear una orden con repuestos, no queda ni la orden ni el descuento de stock" (todo o nada). El modo fuera de línea queda como posible mejora futura, no como meta actual.
- **Alternativas:** implementar Service Worker + IndexedDB con sincronización (más complejo: conflictos de stock entre dos celulares).
- **Consecuencias:** + el escenario se puede probar con pytest. − sin internet en el taller no se pueden registrar órdenes.
