"""Correos de la aplicación: recuperar contraseña, avisos del carro, cotización y factura en PDF."""
import re
import time
import pytest
from app.services.notificador import NotificadorMultiCanal, Canal
from app.services.documentos_pdf import documento_orden, documento_solicitud


class _Correo(Canal):
    """Canal de correo falso: guarda lo que se habría enviado."""
    nombre = "correo"
    acepta_html = True
    remitente = "taller@gmail.com"

    def __init__(self):
        self.enviados = []

    def configurado(self):
        return True

    def enviar(self, cliente, titulo, mensaje, html=None, adjuntos=None, texto=None):
        self.enviados.append({"destino": cliente.correo, "asunto": titulo, "texto": texto or mensaje,
                              "html": html, "adjuntos": adjuntos or []})

    def enviar_correo(self, destino, nombre, asunto, texto, html=None, adjuntos=None):
        self.enviados.append({"destino": destino, "asunto": asunto, "texto": texto, "html": html, "adjuntos": adjuntos or []})


def _esperar(lista, n=1):
    for _ in range(60):
        if len(lista) >= n:
            return lista
        time.sleep(0.05)
    return lista


@pytest.fixture
def correo(app, monkeypatch):
    monkeypatch.delenv("CORREO_TALLER", raising=False)
    c = _Correo()
    ag = app.extensions["ag"]
    ag.auth.correo = c
    ag.notificaciones.correo = c
    ag.notificaciones.notificador = NotificadorMultiCanal([c], asincrono=False)
    return c


def _cliente(client):
    r = client.post("/api/v1/auth/login", json={"correo": "laura.mendez@email.com", "clave": "Cliente123*"})
    return {"Authorization": "Bearer " + r.get_json()["token"]}


# ---- PDF ----------------------------------------------------------------------
def test_pdf_de_cotizacion_factura_y_solicitud(ag):
    o = ag.ordenes.obtener(1)
    v = ag.repos["vehiculos"].por_placa(o.placa)
    c = ag.repos["clientes"].por_id(v.cliente_id)
    nombres = ag.notificaciones.nombres_repuestos()
    for tipo in ("cotizacion", "factura"):
        pdf = documento_orden(o, c, v, nombres, tipo)
        assert pdf.startswith(b"%PDF") and len(pdf) > 2000
    sol = {"id": 7, "cliente": "Laura Méndez", "telefono": "300", "correo": "l@x.com", "placa": "KLM-284",
           "descripcion": "Cambio de pastillas — delanteras “urgente”", "respuesta": "Incluye mano de obra.",
           "valor": 180000, "estimado": 95000, "creado": "2026-12-10T10:00"}
    assert documento_solicitud(sol, v).startswith(b"%PDF")


# ---- Olvidé mi contraseña ---------------------------------------------------------
def test_olvido_clave_envia_enlace_y_permite_cambiarla_una_sola_vez(client, correo):
    r = client.post("/api/v1/auth/olvido", json={"correo": "Laura.Mendez@email.com"})
    assert r.status_code == 200 and "enlace" in r.get_json()["mensaje"]
    envio = _esperar(correo.enviados)[0]
    assert envio["destino"] == "laura.mendez@email.com" and "Crear contraseña nueva" in envio["html"]
    token = re.search(r"#restablecer=(\S+)", envio["texto"]).group(1)

    r = client.post("/api/v1/auth/restablecer/revisar", json={"token": token})
    assert r.get_json()["valido"] and r.get_json()["correo"].startswith("la") and "@email.com" in r.get_json()["correo"]
    assert client.post("/api/v1/auth/restablecer", json={"token": token, "clave": "corta"}).status_code == 400

    r = client.post("/api/v1/auth/restablecer", json={"token": token, "clave": "NuevaClave2026"})
    assert r.status_code == 200 and r.get_json()["usuario"]["correo"] == "laura.mendez@email.com"
    assert client.post("/api/v1/auth/login", json={"correo": "laura.mendez@email.com", "clave": "NuevaClave2026"}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"correo": "laura.mendez@email.com", "clave": "Cliente123*"}).status_code == 401
    # Aviso de seguridad y el enlace ya no sirve otra vez
    assert any("cambiada" in e["asunto"] for e in _esperar(correo.enviados, 2))
    r = client.post("/api/v1/auth/restablecer", json={"token": token, "clave": "OtraClave2026"})
    assert r.status_code == 401 and "ya se usó" in r.get_json()["mensaje"]


def test_olvido_clave_con_placa_y_sin_cuenta_responde_igual(client, correo):
    r = client.post("/api/v1/auth/olvido", json={"correo": "KLM 284"})
    assert r.status_code == 200
    assert _esperar(correo.enviados)[0]["destino"] == "laura.mendez@email.com"
    otra = client.post("/api/v1/auth/olvido", json={"correo": "nadie@gmail.com"})
    assert otra.status_code == 200 and otra.get_json()["mensaje"] == r.get_json()["mensaje"]
    assert client.post("/api/v1/auth/restablecer", json={"token": "basura", "clave": "Clave12345"}).status_code == 401


def test_olvido_clave_sin_correo_configurado(client):
    r = client.post("/api/v1/auth/olvido", json={"correo": "laura.mendez@email.com"})
    assert r.status_code == 400 and "cédula y placa" in r.get_json()["mensaje"]


# ---- Avisos del carro ---------------------------------------------------------------
def test_cambio_de_estado_envia_correo_con_barra_de_avance_y_cotizacion(client, auth, correo):
    r = client.patch("/api/v1/ordenes/3/estado", headers=auth, json={"estado": "En Reparación"})
    assert r.status_code == 200
    e = correo.enviados[-1]
    assert e["destino"] == "laura.mendez@email.com" and "reparación" in e["asunto"].lower()
    assert "OS-1048" in e["html"] and "Reparación" in e["html"] and "Ver mi carro" in e["html"]
    assert e["adjuntos"][0][0] == "cotizacion_OS-1048.pdf" and e["adjuntos"][0][1].startswith(b"%PDF")

    client.patch("/api/v1/ordenes/3/estado", headers=auth, json={"estado": "Listo para Entrega"})
    e = correo.enviados[-1]
    assert "listo" in e["asunto"].lower() and "Total a pagar" in e["html"] and e["adjuntos"]


def test_factura_se_envia_en_pdf_al_generarla(client, auth, correo):
    r = client.post("/api/v1/ordenes/3/factura", headers=auth)
    assert r.status_code == 200
    num = r.get_json()["numero_factura"]
    e = correo.enviados[-1]
    assert num in e["asunto"] and e["adjuntos"][0][0].startswith(f"factura_{num}")
    tipos = [n["tipo"] for n in client.get("/api/v1/notificaciones", headers=auth).get_json()]
    assert "factura" in tipos


def test_enviar_cotizacion_y_factura_por_correo_a_pedido(client, auth, correo):
    r = client.post("/api/v1/ordenes/2/enviar", headers=auth, json={"tipo": "cotizacion"})
    assert r.status_code == 200 and r.get_json()["correo"] == "carlos.r@email.com"
    assert correo.enviados[-1]["adjuntos"][0][0] == "cotizacion_OS-1047.pdf"
    assert client.post("/api/v1/ordenes/2/enviar", headers=auth, json={"tipo": "factura"}).status_code == 400
    assert client.post("/api/v1/ordenes/1/enviar", headers=auth, json={"tipo": "factura"}).status_code == 200
    # El cliente se manda las suyas, pero no las de otros
    cli = _cliente(client)
    assert client.post("/api/v1/mi-cuenta/ordenes/3/enviar", headers=cli, json={"tipo": "cotizacion"}).status_code == 200
    assert client.post("/api/v1/mi-cuenta/ordenes/2/enviar", headers=cli, json={"tipo": "cotizacion"}).status_code == 404


def test_enviar_documento_sin_correo_configurado(client, auth):
    r = client.post("/api/v1/ordenes/2/enviar", headers=auth, json={"tipo": "cotizacion"})
    assert r.status_code == 400 and "configurado" in r.get_json()["mensaje"]


def test_cotizacion_respondida_llega_con_pdf(client, auth, correo):
    cli = _cliente(client)
    s = client.post("/api/v1/mi-cuenta/solicitudes", headers=cli,
                    json={"descripcion": "Cambio de aceite", "placa": "KLM-284"}).get_json()
    r = client.post(f"/api/v1/solicitudes/{s['id']}/respuesta", headers=auth,
                    json={"respuesta": "Incluye filtro y mano de obra.", "valor": 150000})
    assert r.status_code == 200
    e = correo.enviados[-1]
    assert "cotización" in e["asunto"].lower() and "$150.000" in e["html"]
    assert e["adjuntos"][0][0] == f"cotizacion_SOL-{s['id']:04d}.pdf" and e["adjuntos"][0][1].startswith(b"%PDF")


def test_cambio_de_estado_de_cita_avisa_al_cliente(client, auth, ag, correo):
    cli = _cliente(client)
    disp = client.get("/api/v1/citas/disponibilidad").get_json()
    dia = disp[0] if isinstance(disp, list) else disp["dias"][0]
    cita = client.post("/api/v1/mi-cuenta/citas", headers=cli,
                       json={"placa": "KLM-284", "motivo": "Ruido en frenos", "fecha": dia["fecha"], "hora": dia["horas"][0]["hora"]})
    assert cita.status_code == 201, cita.get_json()
    assert "agendada" in correo.enviados[-1]["asunto"].lower() and "Ruido en frenos" in correo.enviados[-1]["html"]
    cid = cita.get_json()["id"]
    r = client.patch(f"/api/v1/citas/{cid}/estado", headers=auth, json={"estado": "Confirmada"})
    assert r.status_code == 200
    assert "confirmada" in correo.enviados[-1]["asunto"].lower()
