"""Autenticación: contraseñas con bcrypt y sesiones con JWT (RNF-03)."""
from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from ..domain.excepciones import NoAutorizadoError


class AuthService:
    def __init__(self, usuarios, secreto, horas=8):
        self.usuarios = usuarios
        self.secreto = secreto
        self.horas = horas

    def login(self, correo, clave):
        u = self.usuarios.por_correo(correo or "")
        if not u or not bcrypt.checkpw((clave or "").encode(), u["password_hash"].encode()):
            raise NoAutorizadoError("Correo o contraseña incorrectos.")
        ahora = datetime.now(timezone.utc)
        token = jwt.encode({"sub": str(u["id"]), "rol": u["rol"], "nombre": u["nombre"],
                            "iat": ahora, "exp": ahora + timedelta(hours=self.horas)},
                           self.secreto, algorithm="HS256")
        return token, self.publico(u)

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
        return {"id": u["id"], "nombre": u["nombre"], "correo": u["correo"], "rol": u["rol"]}
