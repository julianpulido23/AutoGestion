"""Autenticación: contraseñas con bcrypt y sesiones con JWT (RNF-03).

Personal del taller: Propietario y Mecánico. Clientes: crean su cuenta demostrando que son
dueños del vehículo (documento + placa registrados en el taller) y solo ven sus propias órdenes.
"""
from datetime import datetime, timedelta, timezone
from html import escape
import hashlib
import logging
import re
import threading
import bcrypt
import jwt
from ..domain.excepciones import NoAutorizadoError, DatoInvalidoError, DuplicadoError
from ..domain.validaciones import normalizar_documento, validar_correo
from .correos import plantilla, texto_plano

ROL_CLIENTE = "Cliente"
log = logging.getLogger("autogestion")


def _hash(clave):
    return bcrypt.hashpw(clave.encode(), bcrypt.gensalt(rounds=10)).decode()


class AuthService:
    def __init__(self, usuarios, secreto, horas=8, clientes=None, vehiculos=None):
        self.usuarios = usuarios
        self.secreto = secreto
        self.horas = horas
        self.clientes = clientes
        self.vehiculos = vehiculos
        self.registro_clientes = None  # ClienteService: permite crear la cuenta a un cliente nuevo
        self.correo = None  # CanalCorreo: correo de confirmación al registrarse

    def _token(self, u):
        ahora = datetime.now(timezone.utc)
        return jwt.encode({"sub": str(u["id"]), "rol": u["rol"], "nombre": u["nombre"],
                           "iat": ahora, "exp": ahora + timedelta(hours=self.horas)},
                          self.secreto, algorithm="HS256")

    def _buscar_cliente(self, ident):
        """Encuentra al cliente por placa o cédula (lo que la gente suele escribir en vez del correo)."""
        if not self.vehiculos:
            return None
        placa = re.sub(r"[\s\-]", "", ident).upper()
        if re.match(r"^[A-Z]{3}\d{2}[A-Z0-9]$", placa):
            v = self.vehiculos.por_placa(placa[:3] + "-" + placa[3:])
            return self.clientes.por_id(v.cliente_id) if v else None
        doc = normalizar_documento(ident)
        if doc.isdigit():
            return self.clientes.por_documento(doc)
        return None

    @staticmethod
    def _clave_ok(clave, u):
        h = u["password_hash"].encode()
        clave = clave or ""
        # El celular a veces agrega un espacio al final: se acepta la clave con y sin esos espacios.
        return any(bcrypt.checkpw(c.encode(), h) for c in dict.fromkeys([clave, clave.strip()]) if c)

    def login(self, correo, clave):
        """Se entra con el correo; los clientes también con la placa de su carro o su cédula."""
        ident = (correo or "").strip()
        if not ident or not clave:
            raise NoAutorizadoError("Escriba su correo (o placa) y su contraseña.")
        cliente = None
        if "@" in ident:
            u = self.usuarios.por_correo(ident)
            if not u and self.clientes:
                cliente = self.clientes.por_correo(ident)
        else:
            cliente = self._buscar_cliente(ident)
            u = self.usuarios.por_cliente(cliente.id) if cliente else None
        if not u:
            if cliente:
                raise NoAutorizadoError("Sus datos están registrados en el taller, pero todavía no ha creado su cuenta. "
                                        "Use “Crear cuenta” con su cédula y la placa de su carro.")
            raise NoAutorizadoError("No encontramos una cuenta con ese correo, placa o cédula. Revise que esté bien escrito.")
        if not self._clave_ok(clave, u):
            raise NoAutorizadoError("La contraseña no es correcta. Si no la recuerda, use “¿Olvidaste tu contraseña?”.")
        return self._token(u), self.publico(u)

    def _cliente_verificado(self, datos):
        """El cliente demuestra que es dueño: su documento y la placa de su vehículo deben coincidir."""
        doc = normalizar_documento(datos.get("documento", ""))
        placa = re.sub(r"[\s\-]", "", str(datos.get("placa", ""))).upper()
        if re.match(r"^[A-Z]{3}\d{2}[A-Z0-9]$", placa):
            placa = placa[:3] + "-" + placa[3:]
        if not doc or not placa:
            raise DatoInvalidoError("Escriba su cédula y la placa de su vehículo.")
        c = self.clientes.por_documento(doc)
        if not c:
            raise NoAutorizadoError("No encontramos un cliente con esa cédula. Si nunca ha venido al taller, use “Agendar cita”.")
        v = self.vehiculos.por_placa(placa)
        if not v or v.cliente_id != c.id:
            raise NoAutorizadoError(f"La placa {placa} no está registrada a nombre de esa cédula. "
                                    "Revise la placa o pregunte en recepción.")
        return c

    @staticmethod
    def _validar_clave(clave):
        clave = (clave or "").strip()
        if len(clave) < 8:
            raise DatoInvalidoError("La contraseña debe tener mínimo 8 caracteres.")
        return clave

    def registrar_cliente(self, datos):
        doc = normalizar_documento(datos.get("documento", ""))
        nuevo = self.registro_clientes and doc and self.clientes and not self.clientes.por_documento(doc)
        if nuevo:
            return self._registrar_cliente_nuevo(datos)
        c = self._cliente_verificado(datos)
        existente = self.usuarios.por_cliente(c.id)
        if existente:
            raise DuplicadoError(f"Usted ya tiene una cuenta con el correo {existente['correo']}. "
                                 "Inicie sesión con ese correo o su placa, o use “¿Olvidaste tu contraseña?”.")
        correo = validar_correo(datos.get("correo") or c.correo, verificar_dominio=True)
        if self.usuarios.por_correo(correo):
            raise DuplicadoError("Ese correo ya tiene una cuenta. Inicie sesión o use otro correo.")
        clave = self._validar_clave(datos.get("clave"))
        uid = self.usuarios.crear(c.nombre, correo, _hash(clave), ROL_CLIENTE, c.id)
        u = self.usuarios.por_id(uid)
        return self._token(u), self.publico(u)

    def _registrar_cliente_nuevo(self, datos):
        """Primera vez: se registra al cliente con su carro y se le crea la cuenta, todo junto."""
        faltan = [k for k, n in (("nombre", "nombre"), ("telefono", "celular"), ("marca", "marca"),
                                 ("modelo", "modelo"), ("anio", "año")) if not str(datos.get(k, "")).strip()]
        if faltan:
            raise DatoInvalidoError("Es su primera vez en el taller: complete también " + ", ".join(
                dict((("nombre", "su nombre"), ("telefono", "su celular"), ("marca", "la marca"),
                      ("modelo", "el modelo"), ("anio", "el año"))).get(k, k) for k in faltan) + ".")
        correo = validar_correo(datos.get("correo"), verificar_dominio=True)
        if self.usuarios.por_correo(correo):
            raise DuplicadoError("Ese correo ya tiene una cuenta. Inicie sesión o use otro correo.")
        clave = self._validar_clave(datos.get("clave"))
        with self.registro_clientes.db.transaccion():
            ficha = self.registro_clientes.registrar({**datos, "correo": correo})
            c = self.clientes.por_id(ficha["id"])
            uid = self.usuarios.crear(c.nombre, correo, _hash(clave), ROL_CLIENTE, c.id)
        u = self.usuarios.por_id(uid)
        return self._token(u), self.publico(u)

    # ---- Confirmación del correo ------------------------------------------------
    def token_confirmacion(self, u):
        ahora = datetime.now(timezone.utc)
        return jwt.encode({"sub": str(u["id"]), "fin": "confirmar", "correo": u["correo"],
                           "iat": ahora, "exp": ahora + timedelta(days=7)}, self.secreto, algorithm="HS256")

    def enviar_confirmacion(self, uid, url_base, asincrono=True):
        """Envía el correo con el enlace para confirmar. Devuelve 'enviando', 'confirmado' o 'no_configurado'."""
        u = self.usuarios.por_id(uid)
        if not u:
            raise NoAutorizadoError("Usuario no encontrado.")
        if u.get("correo_confirmado"):
            return "confirmado"
        if not (self.correo and self.correo.configurado()):
            return "no_configurado"
        enlace = url_base.rstrip("/") + "/api/v1/auth/confirmar?t=" + self.token_confirmacion(u)
        nombre = u["nombre"].split(" ")[0]
        texto = (f"Hola {nombre},\n\nGracias por registrarse en AutoGestión. Para confirmar su correo, abra este enlace:\n"
                 f"{enlace}\n\nEl enlace sirve durante 7 días. Si usted no creó esta cuenta, ignore este mensaje.")
        html = f"""<div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;color:#1e293b">
  <h2 style="color:#1e3a5f">¡Bienvenido a AutoGestión, {escape(nombre)}!</h2>
  <p>Gracias por registrarse. Solo falta confirmar que este correo es suyo.</p>
  <p style="text-align:center;margin:28px 0"><a href="{escape(enlace)}" style="background:#2563eb;color:#fff;padding:12px 26px;border-radius:8px;text-decoration:none;font-weight:bold">Confirmar mi correo</a></p>
  <p style="font-size:13px;color:#64748b">El enlace sirve durante 7 días. Si usted no creó esta cuenta, ignore este mensaje.</p>
</div>"""

        def _enviar():
            try:
                self.correo.enviar_correo(u["correo"], u["nombre"], "Confirme su correo · AutoGestión", texto, html)
            except Exception as e:  # el registro no falla si el correo no sale
                log.warning("No se pudo enviar la confirmación a %s: %s", u["correo"], e)
        if asincrono:
            threading.Thread(target=_enviar, daemon=True).start()
        else:
            _enviar()
        return "enviando"

    def confirmar(self, token):
        try:
            datos = jwt.decode(token or "", self.secreto, algorithms=["HS256"])
        except jwt.InvalidTokenError:
            return False
        if datos.get("fin") != "confirmar":
            return False
        u = self.usuarios.por_id(int(datos["sub"]))
        if not u or u["correo"] != datos.get("correo"):
            return False
        self.usuarios.confirmar_correo(u["id"])
        return True

    # ---- Olvidé mi contraseña: enlace al correo ---------------------------------
    MINUTOS_RECUPERAR = 60

    @staticmethod
    def _huella(u):
        """Huella de la contraseña actual: el enlace deja de servir apenas la contraseña cambia (un solo uso)."""
        return hashlib.sha256(u["password_hash"].encode()).hexdigest()[:16]

    def token_recuperar(self, u):
        ahora = datetime.now(timezone.utc)
        return jwt.encode({"sub": str(u["id"]), "fin": "recuperar", "h": self._huella(u), "iat": ahora,
                           "exp": ahora + timedelta(minutes=self.MINUTOS_RECUPERAR)}, self.secreto, algorithm="HS256")

    @staticmethod
    def ocultar_correo(correo):
        usuario, _, dominio = correo.partition("@")
        return (usuario[:2] + "•" * max(len(usuario) - 2, 3)) + "@" + dominio

    def _enviar(self, u, asunto, texto, html, asincrono):
        def _tarea():
            try:
                self.correo.enviar_correo(u["correo"], u["nombre"], asunto, texto, html)
            except Exception as e:
                log.warning("No se pudo enviar '%s' a %s: %s", asunto, u["correo"], e)
        if asincrono:
            threading.Thread(target=_tarea, daemon=True).start()
        else:
            _tarea()

    def olvido_clave(self, ident, url_base, asincrono=True):
        """Envía al correo de la cuenta un enlace para crear una contraseña nueva (sirve 1 hora y una sola vez).
        La respuesta es la misma exista o no la cuenta, para no revelar qué correos están registrados."""
        ident = (ident or "").strip()
        if not ident:
            raise DatoInvalidoError("Escriba el correo de su cuenta (o su cédula o placa).")
        if not (self.correo and self.correo.configurado()):
            raise DatoInvalidoError("El envío de correos no está disponible en este momento. "
                                    "Use la opción de cédula y placa.")
        if "@" in ident:
            u = self.usuarios.por_correo(ident)
        else:
            c = self._buscar_cliente(ident)
            u = self.usuarios.por_cliente(c.id) if c else None
        respuesta = {"ok": True, "mensaje": "Si hay una cuenta con esos datos, le enviamos un enlace a su correo para "
                                            "crear una contraseña nueva. Revise también la carpeta de spam."}
        if not u:
            return respuesta
        enlace = url_base.rstrip("/") + "/#restablecer=" + self.token_recuperar(u)
        titulo = "Cree una contraseña nueva"
        parrafos = ["Recibimos una solicitud para cambiar la contraseña de su cuenta en AutoGestión.",
                    "Toque el botón para crear una contraseña nueva. El enlace sirve durante 1 hora y una sola vez."]
        aviso = "Si usted no pidió este cambio, ignore este correo: su contraseña actual sigue funcionando."
        html = plantilla(titulo, u["nombre"], parrafos, boton=("Crear contraseña nueva", enlace), aviso=aviso)
        texto = texto_plano(titulo, u["nombre"], parrafos, boton=("Crear contraseña nueva", enlace), aviso=aviso)
        self._enviar(u, "Recupere su contraseña · AutoGestión", texto, html, asincrono)
        return respuesta

    def _usuario_de_recuperar(self, token):
        try:
            datos = jwt.decode(token or "", self.secreto, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            raise NoAutorizadoError("El enlace ya venció (sirve 1 hora). Pida uno nuevo en “¿Olvidó su contraseña?”.")
        except jwt.InvalidTokenError:
            raise NoAutorizadoError("El enlace no es válido. Pida uno nuevo en “¿Olvidó su contraseña?”.")
        u = self.usuarios.por_id(int(datos["sub"])) if datos.get("fin") == "recuperar" else None
        if not u:
            raise NoAutorizadoError("El enlace no es válido. Pida uno nuevo en “¿Olvidó su contraseña?”.")
        if datos.get("h") != self._huella(u):
            raise NoAutorizadoError("Este enlace ya se usó. Si necesita cambiar la contraseña otra vez, pida un enlace nuevo.")
        return u

    def revisar_enlace(self, token):
        u = self._usuario_de_recuperar(token)
        return {"valido": True, "nombre": u["nombre"].split(" ")[0], "correo": self.ocultar_correo(u["correo"])}

    def restablecer_clave(self, token, clave, asincrono=True):
        """Guarda la contraseña nueva, confirma el correo (lo abrió desde su bandeja) y entra a la cuenta."""
        u = self._usuario_de_recuperar(token)
        clave = self._validar_clave(clave)
        self.usuarios.cambiar_clave(u["id"], _hash(clave))
        if not u.get("correo_confirmado"):
            self.usuarios.confirmar_correo(u["id"])
        u = self.usuarios.por_id(u["id"])
        if self.correo and self.correo.configurado():
            titulo = "Su contraseña fue cambiada"
            parrafos = [f"La contraseña de su cuenta en AutoGestión se cambió el "
                        f"{datetime.now(timezone(timedelta(hours=-5))).strftime('%Y-%m-%d a las %H:%M')}."]
            aviso = "Si usted no hizo este cambio, comuníquese de inmediato con el taller."
            self._enviar(u, "Contraseña cambiada · AutoGestión", texto_plano(titulo, u["nombre"], parrafos, aviso=aviso),
                         plantilla(titulo, u["nombre"], parrafos, aviso=aviso), asincrono)
        return self._token(u), self.publico(u)

    def recuperar_clave(self, datos):
        """Restablece la contraseña verificando cédula + placa. Si aún no tenía cuenta, se la crea."""
        c = self._cliente_verificado(datos)
        clave = self._validar_clave(datos.get("clave"))
        u = self.usuarios.por_cliente(c.id)
        if not u:
            correo = validar_correo(c.correo)
            if self.usuarios.por_correo(correo):
                raise DuplicadoError("Su correo ya lo usa otra cuenta. Comuníquese con el taller.")
            uid = self.usuarios.crear(c.nombre, correo, _hash(clave), ROL_CLIENTE, c.id)
            return {"ok": True, "correo": self.usuarios.por_id(uid)["correo"], "creada": True}
        self.usuarios.cambiar_clave(u["id"], _hash(clave))
        return {"ok": True, "correo": u["correo"], "creada": False}

    def verificar(self, token):
        try:
            datos = jwt.decode(token, self.secreto, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            raise NoAutorizadoError("La sesión expiró. Inicie sesión de nuevo.")
        except jwt.InvalidTokenError:
            raise NoAutorizadoError("Token inválido.")
        u = self.usuarios.por_id(int(datos["sub"]))
        if not u:
            raise NoAutorizadoError("Usuario no encontrado.")
        return self.publico(u)

    @staticmethod
    def publico(u):
        return {"id": u["id"], "nombre": u["nombre"], "correo": u["correo"], "rol": u["rol"],
                "cliente_id": u.get("cliente_id"), "correo_confirmado": bool(u.get("correo_confirmado"))}
