# ADR-0004 · Aviso por WhatsApp con enlace wa.me en lugar de la API de Twilio

- **Estado:** Aceptado (11 dic. 2026)
- **Contexto:** se quería avisar al cliente por WhatsApp en cada cambio de estado. Con la cuenta de prueba de Twilio, el envío libre fue rechazado (error 21654, "ContentSid Required") y las plantillas disponibles solo estaban en inglés con textos genéricos, sin sentido para el cliente del taller.
- **Decisión:** después de cada cambio de estado se abre una ventana con el mensaje en español ya escrito y el botón "Abrir WhatsApp" (`https://wa.me/57…?text=…`); el envío por Twilio queda apagado con `WHATSAPP_AUTOMATICO=0`, sin borrar el código.
- **Alternativas:** (1) Twilio con plantillas aprobadas por Meta en español (requiere cuenta pagada y aprobación); (2) WhatsApp Cloud API de Meta (requiere empresa verificada).
- **Consecuencias:** + gratis, en español y desde el número del taller. − no es automático: alguien debe tocar "Enviar". Se revisa si el taller paga Twilio o verifica su empresa en Meta.
