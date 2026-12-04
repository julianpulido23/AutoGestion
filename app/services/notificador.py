"""Puerto de notificación (INotificadorService) y sus adaptadores.

El póster define la mensajería como asíncrona por SMS / WhatsApp. El MVP registra el aviso
en pantalla; el adaptador SMS/WhatsApp queda listo para conectarse a un proveedor real.
"""
import logging
import threading
from abc import ABC, abstractmethod

log = logging.getLogger("autogestion.notificador")


class INotificadorService(ABC):
    canal = "pantalla"

    @abstractmethod
    def enviar(self, destino: str, mensaje: str) -> None: ...


class NotificadorPantalla(INotificadorService):
    """El aviso queda en el centro de notificaciones. No envía SMS reales."""
    canal = "pantalla"

    def enviar(self, destino, mensaje):
        log.info("Aviso en pantalla para %s: %s", destino, mensaje)


class NotificadorSmsWhatsApp(INotificadorService):
    """Adaptador asíncrono: entrega en un hilo aparte para no bloquear la petición HTTP."""
    canal = "sms"

    def __init__(self, cliente_proveedor=None):
        self.proveedor = cliente_proveedor

    def enviar(self, destino, mensaje):
        def _tarea():
            if self.proveedor is None:
                log.info("[SMS simulado] %s -> %s", destino, mensaje)
            else:
                self.proveedor.send(to=destino, body=mensaje)
        threading.Thread(target=_tarea, daemon=True).start()
