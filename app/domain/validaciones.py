"""Validación y normalización de los datos que escribe la gente (correo, cédula y celular colombianos).

Se normaliza igual al registrar y al buscar, para que "1.090.456.123", "1090456123 " y "1090456123"
sean el mismo documento, y "Laura@Email.com " sea el mismo correo que "laura@email.com".
"""
import os
import re
from functools import lru_cache
from .excepciones import DatoInvalidoError

CORREO_RE = re.compile(r"^[a-z0-9](?:[a-z0-9._%+\-]*[a-z0-9])?@(?:[a-z0-9](?:[a-z0-9\-]*[a-z0-9])?\.)+[a-z]{2,}$")
# Terminaciones válidas: cualquier país de 2 letras (.co, .es, .mx…) o una de las genéricas más usadas.
TLD_GENERICOS = {
    "com", "net", "org", "edu", "gov", "mil", "int", "info", "biz", "pro", "name", "mobi", "app", "dev", "io",
    "online", "store", "shop", "tech", "site", "website", "xyz", "email", "cloud", "live", "blog", "club",
    "digital", "agency", "company", "solutions", "services", "group", "work", "page", "art", "design",
}
# Errores de escritura frecuentes en el dominio del correo
DOMINIOS_TIPICOS = {
    "gmial.com": "gmail.com", "gmal.com": "gmail.com", "gmai.com": "gmail.com", "gamil.com": "gmail.com",
    "gmail.co": "gmail.com", "gmail.con": "gmail.com", "gmail.cm": "gmail.com", "gmail.es": "gmail.com",
    "hotmial.com": "hotmail.com", "hotmai.com": "hotmail.com", "hotmail.co": "hotmail.com", "hotmail.con": "hotmail.com",
    "outlok.com": "outlook.com", "outlook.co": "outlook.com", "yaho.com": "yahoo.com", "yahoo.co": "yahoo.com",
}


def normalizar_correo(correo) -> str:
    return re.sub(r"\s", "", str(correo or "")).lower()


def validar_correo(correo, verificar_dominio=False) -> str:
    c = normalizar_correo(correo)
    if not c:
        raise DatoInvalidoError("Escriba el correo electrónico.")
    if not CORREO_RE.match(c) or ".." in c:
        raise DatoInvalidoError("El correo electrónico no es válido. Ejemplo: nombre@gmail.com")
    dominio = c.split("@")[1]
    if dominio in DOMINIOS_TIPICOS:
        raise DatoInvalidoError(f"Revise el correo: ¿quiso decir @{DOMINIOS_TIPICOS[dominio]}?")
    tld = dominio.rsplit(".", 1)[1]
    if len(tld) != 2 and tld not in TLD_GENERICOS:
        raise DatoInvalidoError(f"El correo debe terminar en un dominio real, como .com o .co (escribió .{tld}).")
    if verificar_dominio and os.environ.get("VERIFICAR_DOMINIO_CORREO", "1") != "0" and not dominio_recibe_correo(dominio):
        raise DatoInvalidoError(f"El dominio @{dominio} no existe o no recibe correos. Revise que esté bien escrito.")
    return c


@lru_cache(maxsize=512)
def dominio_recibe_correo(dominio: str) -> bool:
    """Pregunta al DNS si el dominio existe y tiene servidor de correo. Si el DNS no responde, se acepta."""
    try:
        import dns.resolver
        import dns.exception
    except ImportError:
        return True
    r = dns.resolver.Resolver()
    r.lifetime = 4
    for tipo in ("MX", "A"):
        try:
            r.resolve(dominio, tipo)
            return True
        except dns.resolver.NXDOMAIN:
            return False
        except dns.resolver.NoAnswer:
            continue
        except dns.exception.DNSException:
            return True  # sin red o DNS lento: no bloqueamos el registro
    return False


def normalizar_documento(doc) -> str:
    """Quita puntos, espacios y guiones: '1.090.456.123' -> '1090456123'."""
    return re.sub(r"[\s.\-,]", "", str(doc or ""))


def validar_cedula(doc) -> str:
    d = normalizar_documento(doc)
    if not d:
        raise DatoInvalidoError("Escriba el número de cédula.")
    if not d.isdigit():
        raise DatoInvalidoError("La cédula solo puede tener números.")
    if not 6 <= len(d) <= 10 or d[0] == "0" or len(set(d)) == 1:
        raise DatoInvalidoError("La cédula no es válida: debe tener entre 6 y 10 dígitos y no empezar por 0.")
    return d


def normalizar_celular(tel) -> str:
    """Deja solo los 10 dígitos: '+57 300-555-0184' -> '3005550184'."""
    d = re.sub(r"\D", "", str(tel or ""))
    if len(d) == 12 and d.startswith("57"):
        d = d[2:]
    return d


def validar_celular(tel) -> str:
    """Celular colombiano: 10 dígitos que empiezan por 3. Se guarda como '300 555 0184'."""
    d = normalizar_celular(tel)
    if not d:
        raise DatoInvalidoError("Escriba el número de celular.")
    if len(d) != 10 or d[0] != "3":
        raise DatoInvalidoError("El celular no es válido: debe tener 10 dígitos y empezar por 3. Ejemplo: 300 555 0184")
    return f"{d[:3]} {d[3:6]} {d[6:]}"
