"""Compras de stock, cotización/factura, orden con cliente nuevo, reporte mensual y avisos multicanal."""
from app.services.notificador import NotificadorMultiCanal, Canal, telefono_internacional


def test_compra_conProveedorNuevo_sumaStockYGuardaProveedor(client, auth, ag):
    antes = ag.inventario.obtener(1).stock  # Filtro de aceite: 3
    r = client.post("/api/v1/compras", headers=auth, json={
        "proveedor_nuevo": {"nombre": "Repuestos El Gato", "telefono": "3104445566", "nit": "123"},
        "items": [{"repuesto_id": 1, "cantidad": 6, "costo_unitario": 27000}]})
    assert r.status_code == 201
    compra = r.get_json()
    assert compra["numero"] == "C-0002" and compra["total"] == 6 * 27000
    assert compra["proveedor"] == "Repuestos El Gato"
    filtro = ag.inventario.obtener(1)
    assert filtro.stock == antes + 6
    assert filtro.precio == 27000 and filtro.precio_cliente == 39900  # costo y venta son distintos
    nombres = [p["nombre"] for p in client.get("/api/v1/proveedores", headers=auth).get_json()]
    assert "Repuestos El Gato" in nombres
    # La siguiente compra reutiliza el proveedor guardado
    pid = next(p["id"] for p in client.get("/api/v1/proveedores", headers=auth).get_json() if p["nombre"] == "Repuestos El Gato")
    r2 = client.post("/api/v1/compras", headers=auth,
                     json={"proveedor_id": pid, "items": [{"repuesto_id": 6, "cantidad": 2, "costo_unitario": 16000}]})
    assert r2.status_code == 201 and r2.get_json()["numero"] == "C-0003"


def test_compra_sinProductos_devuelve400(client, auth):
    r = client.post("/api/v1/compras", headers=auth, json={"proveedor_id": 1, "items": []})
    assert r.status_code == 400


def test_orden_conClienteNuevo_registraTodoDeUnaVez(client, auth, ag):
    r = client.post("/api/v1/ordenes", headers=auth, json={
        "cliente_nuevo": {"documento": "1094000111", "nombre": "Sofía Rojas", "telefono": "3015550000",
                          "correo": "sofia@email.com", "placa": "abc123", "marca": "Kia", "modelo": "Picanto", "anio": 2021},
        "diagnostico": "Revisión general", "servicios": [{"descripcion": "Revisión", "valor": 40000}]})
    assert r.status_code == 201
    orden = r.get_json()
    assert orden["placa"] == "ABC-123" and orden["total_servicios"] == 40000
    clientes = client.get("/api/v1/clientes", headers=auth).get_json()
    sofia = next(c for c in clientes if c["nombre"] == "Sofía Rojas")
    assert sofia["ordenes"][0]["codigo"] == orden["codigo"]


def test_orden_conClienteNuevoInvalido_noGuardaNada(client, auth, ag):
    antes = len(ag.clientes.listar())
    r = client.post("/api/v1/ordenes", headers=auth, json={
        "cliente_nuevo": {"documento": "1", "nombre": "X", "telefono": "3015550000", "correo": "x@x.co",
                          "placa": "XYZ-987", "marca": "Kia", "modelo": "Rio", "anio": 2020},
        "diagnostico": ""})
    assert r.status_code == 400
    assert len(ag.clientes.listar()) == antes


def test_factura_seGeneraUnaSolaVez(client, auth):
    r = client.post("/api/v1/ordenes/3/factura", headers=auth)  # OS-1048
    assert r.status_code == 200
    num = r.get_json()["numero_factura"]
    assert num == "F-0002"
    assert client.post("/api/v1/ordenes/3/factura", headers=auth).get_json()["numero_factura"] == num
    assert client.post("/api/v1/ordenes/3/servicios", headers=auth, json={"descripcion": "x", "valor": 1}).status_code == 400


def test_reporteMensual_gananciaEInversion(client, auth):
    rep = client.get("/api/v1/reportes/mensual?mes=2026-10", headers=auth).get_json()
    assert rep["nombre_mes"] == "Octubre 2026"
    assert rep["ingresos"] == 47600 + 60000      # factura F-0001 (OS-1042)
    assert rep["invertido"] == 10 * 12500        # compra C-0001
    assert rep["ganancia"] == rep["ingresos"] - rep["invertido"]


class _CanalFalso(Canal):
    nombre = "whatsapp"

    def __init__(self):
        self.enviados = []

    def configurado(self):
        return True

    def enviar(self, cliente, titulo, mensaje):
        self.enviados.append((cliente.telefono, mensaje))


def test_cambioDeEstado_notificaAlClientePorLosCanales(app, client, auth):
    falso = _CanalFalso()
    app.extensions["ag"].notificaciones.notificador = NotificadorMultiCanal([falso], asincrono=False)
    r = client.patch("/api/v1/ordenes/3/estado", headers=auth, json={"estado": "En Reparación"})
    assert r.status_code == 200
    assert falso.enviados and "reparación" in falso.enviados[0][1]
    ultima = client.get("/api/v1/notificaciones", headers=auth).get_json()[0]
    assert ultima["entregas"] == {"whatsapp": "enviado"}


def test_telefono_internacional():
    assert telefono_internacional("300 555 0184") == "+573005550184"


def test_quitar_repuesto_y_servicio_de_la_orden_por_error(client, auth, ag):
    o = client.get("/api/v1/ordenes/3", headers=auth).get_json()
    det, srv = o["detalles"][0], o["servicios"][0]
    stock_antes = ag.inventario.obtener(det["repuesto_id"]).stock
    r = client.delete(f"/api/v1/ordenes/3/repuestos/{det['id']}", headers=auth)
    assert r.status_code == 200 and not any(d["id"] == det["id"] for d in r.get_json()["detalles"])
    assert ag.inventario.obtener(det["repuesto_id"]).stock == stock_antes + det["cantidad"]   # vuelve al inventario
    r = client.delete(f"/api/v1/ordenes/3/servicios/{srv['id']}", headers=auth)
    assert r.status_code == 200 and r.get_json()["total"] == o["total"] - det["subtotal"] - srv["valor"]
    assert client.delete(f"/api/v1/ordenes/3/servicios/{srv['id']}", headers=auth).status_code == 404


def test_no_se_quita_nada_de_una_orden_facturada(client, auth):
    o = client.get("/api/v1/ordenes/1", headers=auth).get_json()
    r = client.delete(f"/api/v1/ordenes/1/servicios/{o['servicios'][0]['id']}", headers=auth)
    assert r.status_code == 400 and "facturada" in r.get_json()["mensaje"]


def test_whatsapp_con_plantilla_de_twilio(monkeypatch):
    from app.services import notificador as N
    enviados = []
    monkeypatch.setattr(N, "_post", lambda url, datos, cab, como_json=False: enviados.append(datos))
    env = {"TWILIO_ACCOUNT_SID": "AC1", "TWILIO_AUTH_TOKEN": "t", "TWILIO_WHATSAPP_FROM": "+1 737 250 8034",
           "TWILIO_WHATSAPP_CONTENT_SID": "HX123"}
    cliente = type("C", (), {"telefono": "313 364 0737", "nombre": "H"})()
    N.CanalWhatsApp(env).enviar(cliente, "Listo", "Su carro está listo")
    assert enviados[-1] == {"From": "whatsapp:+17372508034", "To": "whatsapp:+573133640737", "ContentSid": "HX123"}
    N.CanalWhatsApp({**env, "TWILIO_WHATSAPP_VARIABLES": "1"}).enviar(cliente, "Listo", "Su carro está listo")
    assert "Su carro está listo" in enviados[-1]["ContentVariables"]
    N.CanalWhatsApp({**env, "TWILIO_WHATSAPP_CONTENT_SID": ""}).enviar(cliente, "Listo", "Su carro está listo")
    assert "Su carro está listo" in enviados[-1]["Body"]


def test_whatsapp_automatico_se_puede_apagar():
    from app.services.notificador import CanalWhatsApp
    env = {"TWILIO_ACCOUNT_SID": "AC1", "TWILIO_AUTH_TOKEN": "t", "TWILIO_WHATSAPP_FROM": "+17372508034"}
    assert CanalWhatsApp(env).configurado()
    assert not CanalWhatsApp({**env, "WHATSAPP_AUTOMATICO": "0"}).configurado()
