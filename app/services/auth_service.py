"""Autenticación: contraseñas con bcrypt y sesiones con JWT (RNF-03).

Personal del taller: Propietario y Mecánico. Clientes: crean su cuenta demostrando que son
dueños del vehículo (documento + placa registrados en el taller) y solo ven sus propias órdenes.
"""
from datetime import datetime, timedelta, timezone
import re
import bcrypt
import jwt
from ..domain.excepciones import NoAutorizadoError, DatoInvalidoError, DuplicadoError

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

    def _token(self, u):
        ahora = datetime.now(timezone.utc)
        return jwt.encode({"sub": str(u["id"]), "rol": u["rol"], "nombre": u["nombre"],
                           "iat": ahora, "exp": ahora + timedelta(hours=self.horas)},
                          self.secreto, algorithm="HS256")

    def login(self, correo, clave):
        """Se entra con el correo, o (clientes) con la placa del carro y su contraseña."""
        ident = (correo or "").strip()
        if ident and "@" not in ident and self.vehiculos:
            placa = re.sub(r"\s", "", ident).upper()
            if re.match(r"^[A-Z]{3}\d{2}[A-Z0-9]$", placa):
                placa = placa[:3] + "-" + placa[3:]
            v = self.vehiculos.por_placa(placa)
            u = self.usuarios.por_cliente(v.cliente_id) if v else None
        else:
            u = self.usuarios.por_correo(ident)
        if not u or not bcrypt.checkpw((clave or "").encode(), u["password_hash"].encode()):
            raise NoAutorizadoError("Correo, placa o contraseña incorrectos.")
        return self._token(u), self.publico(u)

    def _cliente_verificado(self, datos):
        """El cliente demuestra que es dueño: su documento y la placa de su vehículo deben coincidir."""
        doc = str(datos.get("documento", "")).strip()
        placa = re.sub(r"\s", "", str(datos.get("placa", ""))).upper()
        if re.match(r"^[A-Z]{3}\d{2}[A-Z0-9]$", placa):
            placa = placa[:3] + "-" + placa[3:]
        if not doc or not placa:
            raise DatoInvalidoError("Escriba su documento y la placa de su vehículo.")
        c = self.clientes.por_documento(doc)
        v = self.vehiculos.por_placa(placa)
        if not c or not v or v.cliente_id != c.id:
            raise NoAutorizadoError("El documento y la placa no coinciden con un cliente del taller. "
                                    "Verifique los datos o pregunte en recepción.")
        return c

    @staticmethod
    def _validar_clave(clave):
        clave = clave or ""
        if len(clave) < 8:
            raise DatoInvalidoError("La contraseña debe tener mínimo 8 caracteres.")
        return clave

    def registrar_cliente(self, datos):
        c = self._cliente_verificado(datos)
        if self.usuarios.por_cliente(c.id):
            raise DuplicadoError("Usted ya tiene una cuenta. Inicie sesión o use “¿Olvidaste tu contraseña?”.")
        correo = str(datos.get("correo") or c.correo).strip().lower()
        if "@" not in correo:
            raise DatoInvalidoError("El correo electrónico no es válido.")
        if self.usuarios.por_correo(correo):
            raise DuplicadoError("Ese correo ya tiene una cuenta. Inicie sesión o use otro correo.")
        clave = self._validar_clave(datos.get("clave"))
        uid = self.usuarios.crear(c.nombre, correo, _hash(clave), ROL_CLIENTE, c.id)
        u = self.usuarios.por_id(uid)
        return self._token(u), self.publico(u)

    def recuperar_clave(self, datos):
        """Restablece la contraseña de un cliente verificando documento + placa."""
        c = self._cliente_verificado(datos)
        u = self.usuarios.por_cliente(c.id)
        if not u:
            raise DatoInvalidoError("Aún no tiene cuenta. Use “Crear cuenta”.")
        self.usuarios.cambiar_clave(u["id"], _hash(self._validar_clave(datos.get("clave"))))
        return {"ok": True, "correo": u["correo"]}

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
