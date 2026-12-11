# Registro de decisiones arquitectónicas (ADR)

Formato de Michael Nygard: título, estado, contexto, decisión, alternativas y consecuencias.
Un ADR aceptado no se reescribe: si una decisión cambia, se crea un ADR nuevo con estado
"Aceptado — reemplaza al ADR-N" y el anterior pasa a "Reemplazado por ADR-M".

| N.° | Título | Estado | Ficha |
|---|---|---|---|
| [0001](0001-arquitectura-en-capas.md) | Arquitectura en capas modular | Aceptado | FPI-17 |
| [0002](0002-drivers-usabilidad-fiabilidad.md) | Usabilidad, fiabilidad y mantenibilidad como drivers | Aceptado (escenario de fiabilidad corregido en ADR-0005) | FPI-18 |
| [0003](0003-monolito-modular-vs-microservicios.md) | Monolito modular frente a microservicios | Aceptado | FPI-19 |
| [0004](0004-whatsapp-enlace-wa-me.md) | Aviso por WhatsApp con enlace wa.me en lugar de la API de Twilio | Aceptado | Evolución dic. 2026 |
| [0005](0005-fiabilidad-transacciones.md) | Fiabilidad con transacciones en el servidor, sin caché fuera de línea | Aceptado — reemplaza el escenario de fiabilidad del ADR-0002 | Evolución dic. 2026 |
