"""Validación de correo, cédula y celular, y mensajes claros al iniciar sesión."""
import pytest
from app.domain.validaciones import validar_correo, validar_cedula, validar_celular
from app.domain.excepciones import DatoInvalidoError


@pytest.mark.parametrize("correo", ["Laura.Mendez@Gmail.com ", "ana_23@hotmail.com", "pepe@uni.edu.co"])
def test_correosValidos(correo):
    assert validar_correo(correo) == correo.strip().lower()


@pytest.mark.parametrize("correo", ["laura", "laura@", "laura@gmail", "laura@@gmail.com", "laura@gmial.com", "a@b..com"])
def test_correosInvalidos(correo):
    with pytest.raises(DatoInvalidoError):
        validar_correo(correo)


def test_cedula_normalizaPuntosYEspacios():
    assert validar_cedula("1.090.456.123") == "1090456123"
    assert validar_cedula(" 88214567 ") == "88214567"


@pytest.mark.parametrize("doc", ["12345", "12345678901", "0123456789", "1111111111", "10904A6123"])
def test_cedulasInvalidas(doc):
    with pytest.raises(DatoInvalidoError):
        validar_cedula(doc)


def test_celular_aceptaPrefijo57():
    assert validar_celular("+57 300-555-0184") == "300 555 0184"
    assert validar_celular("3005550184") == "300 555 0184"


@pytest.mark.parametrize("tel", ["300555018", "6075682210", "30055501845", "abc"])
def test_celularesInvalidos(tel):
    with pytest.raises(DatoInvalidoError):
        validar_celular(tel)


def test_registroCliente_conCorreoMalo_devuelve400(client, auth):
    r = client.post("/api/v1/clientes", headers=auth, json={
        "documento": "1094000333", "nombre": "Pedro Ruiz", "telefono": "3001112233", "correo": "pedro@gmial.com",
        "placa": "ZXC-123", "marca": "Kia", "modelo": "Rio", "anio": 2020})
    assert r.status_code == 400 and "gmail.com" in r.get_json()["mensaje"]


def test_login_conCedula_yMensajesClaros(client):
    # Laura tiene cuenta de demostración: entra con su cédula escrita con puntos
    assert client.post("/api/v1/auth/login", json={"correo": "1.090.456.123", "clave": "Cliente123*"}).status_code == 200
    # Carlos está registrado en el taller, pero no ha creado cuenta
    r = client.post("/api/v1/auth/login", json={"correo": "JPT-519", "clave": "loquesea1"})
    assert r.status_code == 401 and "Crear cuenta" in r.get_json()["mensaje"]
    r = client.post("/api/v1/auth/login", json={"correo": "laura.mendez@email.com", "clave": "mala12345"})
    assert "contraseña no es correcta" in r.get_json()["mensaje"]
    r = client.post("/api/v1/auth/login", json={"correo": "nadie@email.com", "clave": "mala12345"})
    assert "No encontramos" in r.get_json()["mensaje"]


def test_login_toleraEspaciosYMayusculas(client):
    r = client.post("/api/v1/auth/login", json={"correo": "  Laura.Mendez@Email.COM ", "clave": "Cliente123* "})
    assert r.status_code == 200


def test_recuperar_sinCuenta_laCrea(client):
    r = client.post("/api/v1/auth/recuperar", json={"documento": "88.214.567", "placa": "jpt 519", "clave": "Carlos2026"})
    assert r.status_code == 200 and r.get_json()["creada"]
    assert client.post("/api/v1/auth/login", json={"correo": "jpt519", "clave": "Carlos2026"}).status_code == 200


def test_postgres_se_reconecta_si_la_conexion_se_cierra():
    import os
    import pytest
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Sin PostgreSQL de prueba")
    from app.persistence.db import Database
    db = Database(":memory:", url)
    assert db.one("SELECT 1 AS n")["n"] == 1
    otra = Database(":memory:", url)
    pid = db.one("SELECT pg_backend_pid() AS p")["p"]
    otra.one("SELECT pg_terminate_backend(?) AS ok", (pid,))
    assert db.one("SELECT 2 AS n")["n"] == 2
    db.conn.close()
    assert db.one("SELECT 3 AS n")["n"] == 3


def test_crear_cuenta_cliente_nuevo_sin_haber_venido_al_taller(client):
    base = {"documento": "1.098.765.432", "placa": "xyz 987", "correo": "Nueva.Clienta@Gmail.com",
            "clave": "Clave1234"}
    r = client.post("/api/v1/auth/registro", json=base)
    assert r.status_code == 400 and "primera vez" in r.get_json()["mensaje"]
    r = client.post("/api/v1/auth/registro", json={**base, "nombre": "Salomé Prueba", "telefono": "3015550000",
                                                   "marca": "Mazda", "modelo": "2", "anio": "2019"})
    assert r.status_code == 201, r.get_json()
    assert r.get_json()["usuario"]["rol"] == "Cliente"
    for ident in ("nueva.clienta@gmail.com", "XYZ-987", "1098765432"):
        r = client.post("/api/v1/auth/login", json={"correo": ident, "clave": "Clave1234"})
        assert r.status_code == 200, (ident, r.get_json())


def test_correo_debe_terminar_en_dominio_real():
    import pytest
    from app.domain.validaciones import validar_correo
    from app.domain.excepciones import DatoInvalidoError
    for malo in ("laura@gmail", "laura@gmail.comx", "laura@algo.zzzz", ".laura@gmail.com", "laura.@gmail.com", "laura@-gmail.com"):
        with pytest.raises(DatoInvalidoError):
            validar_correo(malo)
    for bueno in ("laura@gmail.com", "laura@empresa.com.co", "l.m+taller@uni.edu.co", "yo@correo.online"):
        assert validar_correo(bueno) == bueno


def test_dominio_inexistente_se_rechaza_si_el_dns_lo_confirma(monkeypatch):
    import pytest
    from app.domain import validaciones as V
    monkeypatch.setenv("VERIFICAR_DOMINIO_CORREO", "1")
    monkeypatch.setattr(V, "dominio_recibe_correo", lambda d: d != "noexiste-taller.com")
    with pytest.raises(V.DatoInvalidoError):
        V.validar_correo("ana@noexiste-taller.com", verificar_dominio=True)
    assert V.validar_correo("ana@gmail.com", verificar_dominio=True) == "ana@gmail.com"


class _CorreoFalso:
    def __init__(self):
        self.enviados = []

    def configurado(self):
        return True

    def enviar_correo(self, destino, nombre, asunto, texto, html=None):
        self.enviados.append((destino, asunto, texto, html))


def test_registro_envia_correo_de_confirmacion_y_el_enlace_confirma(client, ag):
    import re
    correo = _CorreoFalso()
    ag.auth.correo = correo
    r = client.post("/api/v1/auth/registro", json={
        "documento": "1076543210", "placa": "QWE-321", "correo": "ana.ruiz@gmail.com", "clave": "Clave1234",
        "nombre": "Ana Ruiz", "telefono": "3104445566", "marca": "Kia", "modelo": "Picanto", "anio": "2021"})
    assert r.status_code == 201
    assert r.get_json()["confirmacion"] == "enviando"
    assert r.get_json()["usuario"]["correo_confirmado"] is False
    import time
    for _ in range(50):
        if correo.enviados:
            break
        time.sleep(0.05)
    destino, asunto, texto, html = correo.enviados[0]
    assert destino == "ana.ruiz@gmail.com" and "Confirmar mi correo" in html
    enlace = re.search(r"(/api/v1/auth/confirmar\?t=\S+)", texto).group(1)
    r = client.get(enlace)
    assert r.status_code == 302 and r.headers["Location"].endswith("#correo-confirmado")
    tok = client.post("/api/v1/auth/login", json={"correo": "ana.ruiz@gmail.com", "clave": "Clave1234"}).get_json()
    assert tok["usuario"]["correo_confirmado"] is True
    r = client.get("/api/v1/auth/confirmar?t=basura")
    assert r.headers["Location"].endswith("#correo-no-confirmado")


def test_registro_sin_correo_configurado_no_falla(client):
    r = client.post("/api/v1/auth/registro", json={
        "documento": "1076543211", "placa": "QWE-322", "correo": "beto@gmail.com", "clave": "Clave1234",
        "nombre": "Beto Gil", "telefono": "3104445567", "marca": "Kia", "modelo": "Rio", "anio": "2020"})
    assert r.status_code == 201 and r.get_json()["confirmacion"] == "no_configurado"
