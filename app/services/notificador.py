"""Puerto de notificación (INotificadorService) y sus adaptadores.

El póster define la mensajería como asíncrona por SMS / WhatsApp. Cada cambio de estado:
  1. queda registrado en el centro de notificaciones (siempre), y
  2. se envía en un hilo aparte por WhatsApp, SMS y correo cuando hay credenciales configuradas.

Canales reales (variables de entorno, todas opcionales):
  - WhatsApp y SMS: Twilio  -> TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_SMS_FROM, TWILIO_WHATSAPP_FROM
  - Correo: Brevo (HTTP, funciona en Render gratis) -> BREVO_API_KEY, CORREO_REMITENTE
            o Gmail por SMTP (en un PC o servidor que permita SMTP) -> GMAIL_USUARIO, GMAIL_CLAVE_APP
Sin credenciales el canal queda "no configurado" y la app sigue funcionando igual.
"""
import base64
import json
import logging
import os
import re
import smtplib
import threading
import urllib.error
import urllib.parse
import urllib.request
from abc import ABC, abstractmethod
from email.message import EmailMessage

log = logging.getLogger("autogestion.notificador")
NOMBRE_TALLER = os.environ.get("NOMBRE_TALLER", "AutoGestión")


def telefono_internacional(telefono: str) -> str:
    """'300 555 0184' -> '+573005550184' (Colombia por defecto)."""
    dig = re.sub(r"\D", "", telefono or "")
    if len(dig) == 10:
        dig = "57" + dig
    return "+" + dig if dig else ""


def _post(url, datos, cabeceras, como_json=False):
    cuerpo = json.dumps(datos).encode() if como_json else urllib.parse.urlencode(datos).encode()
    req = urllib.request.Request(url, data=cuerpo, headers=cabeceras, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status
    except urllib.error.HTTPError as e:  # el detalle (p. ej. el código de error de Twilio) queda en el registro
        detalle = e.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"HTTP {e.code}: {detalle}") from None


class Canal(ABC):
    nombre = ""

    @abstractmethod
    def configurado(self) -> bool: ...

    @abstractmethod
    def enviar(self, cliente, titulo: str, mensaje: str) -> None: ...


class _Twilio(Canal):
    def __init__(self, env):
        self.sid = env.get("TWILIO_ACCOUNT_SID", "").strip()
        self.token = env.get("TWILIO_AUTH_TOKEN", "").strip()

    def _mandar(self, origen, destino, mensaje, contenido=None):
        auth = base64.b64encode(f"{self.sid}:{self.token}".encode()).decode()
        datos = {"From": origen, "To": destino}
        datos.update(contenido or {"Body": mensaje})
        _post(f"https://api.twilio.com/2010-04-01/Accounts/{self.sid}/Messages.json", datos,
              {"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"})


class CanalSms(_Twilio):
    nombre = "sms"

    def __init__(self, env=os.environ):
        super().__init__(env)
        self.origen = env.get("TWILIO_SMS_FROM", "")

    def configurado(self):
        return bool(self.sid and self.token and self.origen)

    def enviar(self, cliente, titulo, mensaje):
        self._mandar(self.origen, telefono_internacional(cliente.telefono), f"{NOMBRE_TALLER}: {mensaje}")


class CanalWhatsApp(_Twilio):
    nombre = "whatsapp"

    def __init__(self, env=os.environ):
        super().__init__(env)
        self.origen = env.get("TWILIO_WHATSAPP_FROM", "").replace(" ", "").strip()
        # WhatsApp exige plantillas aprobadas para los mensajes que inicia la empresa.
        # TWILIO_WHATSAPP_CONTENT_SID: la plantilla (HX...). En la cuenta de prueba es una de las de Twilio (texto fijo);
        # con una plantilla propia con {{1}} = título y {{2}} = mensaje, ponga TWILIO_WHATSAPP_VARIABLES=1.
        self.plantilla = env.get("TWILIO_WHATSAPP_CONTENT_SID", "").strip()
        self.variables = env.get("TWILIO_WHATSAPP_VARIABLES", "0").strip() == "1"
        # WHATSAPP_AUTOMATICO=0 apaga el envío automático por Twilio (el taller avisa con el botón "Abrir WhatsApp").
        self.activo = env.get("WHATSAPP_AUTOMATICO", "1").strip() != "0"

    def configurado(self):
        return bool(self.activo and self.sid and self.token and self.origen)

    def enviar(self, cliente, titulo, mensaje):
        origen = self.origen if self.origen.startswith("whatsapp:") else f"whatsapp:{self.origen}"
        contenido = None
        if self.plantilla:
            contenido = {"ContentSid": self.plantilla}
            if self.variables:
                contenido["ContentVariables"] = json.dumps({"1": f"{NOMBRE_TALLER} · {titulo}", "2": mensaje}, ensure_ascii=False)
        self._mandar(origen, f"whatsapp:{telefono_internacional(cliente.telefono)}",
                     f"*{NOMBRE_TALLER}* · {titulo}\n{mensaje}", contenido)


class CanalCorreo(Canal):
    nombre = "correo"

    def __init__(self, env=os.environ):
        self.brevo = env.get("BREVO_API_KEY", "")
        self.gmail = env.get("GMAIL_USUARIO", "")
        self.clave = env.get("GMAIL_CLAVE_APP", "")
        self.remitente = env.get("CORREO_REMITENTE", "") or self.gmail

    def configurado(self):
        return bool((self.brevo and self.remitente) or (self.gmail and self.clave))

    acepta_html = True  # el correo lleva diseño HTML y puede llevar PDF adjuntos

    def enviar(self, cliente, titulo, mensaje, html=None, adjuntos=None, texto=None):
        if not cliente.correo:
            raise ValueError("El cliente no tiene correo registrado.")
        self.enviar_correo(cliente.correo, cliente.nombre, f"{titulo} · {NOMBRE_TALLER}",
                           texto or f"Hola {cliente.nombre},\n\n{mensaje}\n\n{NOMBRE_TALLER}", html, adjuntos)

    def enviar_correo(self, destino, nombre, asunto, texto, html=None, adjuntos=None):
        """adjuntos: lista de (nombre_archivo, bytes), por ejemplo [("cotizacion_OS-1042.pdf", b"%PDF...")]."""
        adjuntos = adjuntos or []
        if self.brevo:
            datos = {"sender": {"name": NOMBRE_TALLER, "email": self.remitente}, "replyTo": {"email": self.remitente},
                     "to": [{"email": destino, "name": nombre}], "subject": asunto, "textContent": texto}
            if html:
                datos["htmlContent"] = html
            if adjuntos:
                datos["attachment"] = [{"name": n, "content": base64.b64encode(b).decode()} for n, b in adjuntos]
            _post("https://api.brevo.com/v3/smtp/email", datos,
                  {"api-key": self.brevo, "Content-Type": "application/json", "Accept": "application/json"},
                  como_json=True)
            return
        m = EmailMessage()
        m["Subject"], m["From"], m["To"] = asunto, self.remitente, destino
        m.set_content(texto)
        if html:
            m.add_alternative(html, subtype="html")
        for n, b in adjuntos:
            m.add_attachment(b, maintype="application", subtype="pdf", filename=n)
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s:
            s.login(self.gmail, self.clave)
            s.send_message(m)


def _armar_adjuntos(adjuntos):
    if callable(adjuntos):
        try:
            return adjuntos() or []
        except Exception as e:  # si el PDF falla, el correo sale igual sin adjunto
            log.warning("No se pudo generar el PDF adjunto: %s", e)
            return []
    return adjuntos or []


class INotificadorService(ABC):
    canal = "pantalla"

    @abstractmethod
    def enviar(self, cliente, titulo: str, mensaje: str, al_terminar=None, html=None, adjuntos=None, texto=None) -> None: ...

    def canales(self) -> dict:
        return {}


class NotificadorPantalla(INotificadorService):
    """El aviso solo queda en el centro de notificaciones (se usa en las pruebas)."""
    canal = "pantalla"

    def enviar(self, cliente, titulo, mensaje, al_terminar=None, html=None, adjuntos=None, texto=None):
        log.info("Aviso en pantalla para %s: %s", cliente.nombre, mensaje)


class NotificadorMultiCanal(INotificadorService):
    """Adaptador asíncrono: envía por WhatsApp, SMS y correo en un hilo aparte para no bloquear la petición."""
    canal = "pantalla"

    def __init__(self, canales=None, asincrono=True):
        self.lista = canales if canales is not None else [CanalWhatsApp(), CanalSms(), CanalCorreo()]
        self.asincrono = asincrono

    def canales(self):
        return {c.nombre: c.configurado() for c in self.lista}

    def enviar(self, cliente, titulo, mensaje, al_terminar=None, html=None, adjuntos=None, texto=None):
        """html/texto/adjuntos solo los usa el correo; WhatsApp y SMS reciben el mensaje corto.
        adjuntos puede ser una función: así el PDF se arma en el hilo y no demora la respuesta."""
        def _tarea():
            archivos = None
            resultado = {}
            for c in self.lista:
                if not c.configurado():
                    resultado[c.nombre] = "no configurado"
                    continue
                try:
                    if getattr(c, "acepta_html", False):
                        if archivos is None:
                            archivos = _armar_adjuntos(adjuntos)
                        c.enviar(cliente, titulo, mensaje, html=html, adjuntos=archivos, texto=texto)
                    else:
                        c.enviar(cliente, titulo, mensaje)
                    resultado[c.nombre] = "enviado"
                except Exception as e:  # el aviso en pantalla nunca se pierde por un fallo externo
                    log.warning("Fallo enviando %s a %s: %s", c.nombre, cliente.nombre, e)
                    resultado[c.nombre] = "error"
            if al_terminar:
                al_terminar(resultado)
        if self.asincrono:
            threading.Thread(target=_tarea, daemon=True).start()
        else:
            _tarea()
