"""Autenticación: contraseñas con bcrypt y sesiones con JWT (RNF-03).

Personal del taller: Propietario y Mecánico. Clientes: crean su cuenta demostrando que son
dueños del vehículo (documento + placa registrados en el taller) y solo ven sus propias órdenes.
"""
from datetime import datetime, timedelta, timezone
import re
import bcrypt
import jwt
from ..domain.excepciones import NoAutorizadoError, DatoInvalidoError, DuplicadoError
from ..domain.validaciones import normalizar_documento, validar_correo

ROL_CLIENTE = "Cliente"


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
        correo = validar_correo(datos.get("correo") or c.correo)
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
        correo = validar_correo(datos.get("correo"))
        if self.usuarios.por_correo(correo):
            raise DuplicadoError("Ese correo ya tiene una cuenta. Inicie sesión o use otro correo.")
        clave = self._validar_clave(datos.get("clave"))
        with self.registro_clientes.db.transaccion():
            ficha = self.registro_clientes.registrar({**datos, "correo": correo})
            c = self.clientes.por_id(ficha["id"])
            uid = self.usuarios.crear(c.nombre, correo, _hash(clave), ROL_CLIENTE, c.id)
        u = self.usuarios.por_id(uid)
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
                "cliente_id": u.get("cliente_id")}
