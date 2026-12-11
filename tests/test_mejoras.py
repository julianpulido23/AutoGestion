"""Aprobación de cotizaciones, fotos, calificación, recordatorios y panel de mecánicos."""
import re
import pytest
from app.services.notificador import NotificadorMultiCanal
from tests.test_correos import _Correo

FOTO = "data:image/jpeg;base64," + "A" * 400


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


def test_aprobar_cotizacion_desde_el_correo(client, auth, ag, correo):
    client.patch("/api/v1/ordenes/3/estado", headers=auth, json={"estado": "En Reparación"})
    html = correo.enviados[-1]["html"]
    assert "Aprobar cotización" in html and "Rechazar" in html
    enlace = re.search(r'href="[^"]*(/api/v1/responder\?t=[^"]+)"[^>]*>✓ Aprobar', html).group(1)
    r = client.get(enlace.replace("&amp;", "&"))
    assert r.status_code == 302 and r.headers["Location"].endswith("#cotizacion-aprobada")
    o = client.get("/api/v1/ordenes/3", headers=auth).get_json()
    assert o["aprobacion"] == "Aprobada" and o["aprobacion_fecha"]
    assert client.get("/api/v1/notificaciones", headers=auth).get_json()[0]["tipo"] == "aprobacion"
    assert client.get("/api/v1/responder?t=basura").headers["Location"].endswith("#cotizacion-error")


def test_cliente_aprueba_o_rechaza_desde_su_cuenta(client, auth):
    cli = _cliente(client)
    r = client.post("/api/v1/mi-cuenta/ordenes/3/aprobacion", headers=cli, json={"decision": "Rechazada", "nota": "Muy caro"})
    assert r.status_code == 200 and r.get_json()["aprobacion"] == "Rechazada" and r.get_json()["aprobacion_nota"] == "Muy caro"
    assert client.post("/api/v1/mi-cuenta/ordenes/2/aprobacion", headers=cli, json={"decision": "Aprobada"}).status_code == 404
    assert client.post("/api/v1/mi-cuenta/ordenes/3/aprobacion", headers=cli, json={"decision": "Tal vez"}).status_code == 400
    # Solicitud de cotización: solo cuando el taller ya respondió
    s = client.post("/api/v1/mi-cuenta/solicitudes", headers=cli, json={"descripcion": "Frenos", "placa": "KLM-284"}).get_json()
    assert client.post(f"/api/v1/mi-cuenta/solicitudes/{s['id']}/aprobacion", headers=cli, json={"decision": "Aprobada"}).status_code == 400
    client.post(f"/api/v1/solicitudes/{s['id']}/respuesta", headers=auth, json={"respuesta": "Ok", "valor": 90000})
    r = client.post(f"/api/v1/mi-cuenta/solicitudes/{s['id']}/aprobacion", headers=cli, json={"decision": "Aprobada"})
    assert r.status_code == 200 and r.get_json()["decision"] == "Aprobada"


def test_fotos_del_vehiculo(client, auth):
    r = client.post("/api/v1/ordenes/3/fotos", headers=auth, json={"imagen": FOTO, "tipo": "Daño", "nota": "Golpe puerta"})
    assert r.status_code == 201 and "imagen" not in r.get_json()
    fid = r.get_json()["id"]
    assert client.post("/api/v1/ordenes/3/fotos", headers=auth, json={"imagen": "hola"}).status_code == 400
    assert client.get("/api/v1/ordenes/3", headers=auth).get_json()["num_fotos"] == 1
    cli = _cliente(client)
    fotos = client.get("/api/v1/mi-cuenta/ordenes/3/fotos", headers=cli).get_json()
    assert fotos[0]["imagen"] == FOTO and fotos[0]["tipo"] == "Daño"
    assert client.get("/api/v1/mi-cuenta/ordenes/2/fotos", headers=cli).status_code == 404
    assert client.delete(f"/api/v1/ordenes/3/fotos/{fid}", headers=auth).status_code == 200
    assert client.get("/api/v1/ordenes/3/fotos", headers=auth).get_json() == []


def test_entrega_con_garantia_y_calificacion_por_estrellas(client, auth, correo):
    client.patch("/api/v1/ordenes/1/estado", headers=auth, json={"estado": "Entregado"})
    e = correo.enviados[-1]
    assert "Garantía" in e["html"] and "&#9733;" in e["html"]
    enlaces = re.findall(r'href="[^"]*(/api/v1/calificar\?t=[^"]+)"', e["html"])
    assert len(enlaces) == 5
    r = client.get(enlaces[4])
    assert r.headers["Location"].endswith("#calificacion-5")
    o = client.get("/api/v1/ordenes/1", headers=auth).get_json()
    assert o["calificacion"] == 5 and o["fecha_entrega"]


def test_no_se_califica_antes_de_entregar(client):
    cli = _cliente(client)
    r = client.post("/api/v1/mi-cuenta/ordenes/3/calificacion", headers=cli, json={"estrellas": 4})
    assert r.status_code == 400


def test_recordatorios_de_cita_y_mantenimiento(client, auth, ag, correo):
    from app.services import recordatorio_service as RS
    from datetime import datetime, timedelta
    manana = (datetime.strptime(RS.hoy(), "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
    ag.db.execute("INSERT INTO citas(cliente_id, placa, motivo, fecha, hora, estado, creado) VALUES (1,'KLM-284','Frenos',?,'09:00','Pendiente','x')", (manana,))
    # Un carro con su último servicio entregado hace un año
    ag.db.execute("UPDATE ordenes SET estado='Entregado', fecha_entrega='2025-10-01 10:00' WHERE id=1")
    res = client.get("/api/v1/recordatorios", headers=auth).get_json()
    assert res["citas_manana"] == 1 and res["mantenimiento"] == 1
    r = client.post("/api/v1/recordatorios/enviar", headers=auth).get_json()
    assert r == {"citas": 1, "mantenimiento": 1}
    asuntos = [x["asunto"] for x in correo.enviados]
    assert any("mañana" in a for a in asuntos) and any("mantenimiento" in a for a in asuntos)
    # No se repiten
    assert client.post("/api/v1/recordatorios/enviar", headers=auth).get_json() == {"citas": 0, "mantenimiento": 0}


def test_panel_de_mecanicos(client, auth, ag):
    r = client.post("/api/v1/mecanicos", headers=auth, json={"nombre": "Pedro Gómez", "correo": "pedro@gmail.com", "clave": "Pedro1234"})
    assert r.status_code == 201
    pid = r.get_json()["id"]
    assert client.patch("/api/v1/ordenes/3/mecanico", headers=auth, json={"mecanico_id": pid}).get_json()["mecanico_id"] == pid
    client.patch("/api/v1/ordenes/3/estado", headers=auth, json={"estado": "En Reparación"})
    client.patch("/api/v1/ordenes/3/estado", headers=auth, json={"estado": "Listo para Entrega", "confirmar_sin_consumos": True})
    hist = client.get("/api/v1/ordenes/3/historial", headers=auth).get_json()
    assert [h["estado"] for h in hist][-2:] == ["En Reparación", "Listo para Entrega"] and hist[-1]["usuario"]
    panel = client.get("/api/v1/mecanicos/panel", headers=auth).get_json()
    pedro = next(m for m in panel["mecanicos"] if m["id"] == pid)
    assert pedro["terminadas"] == 1 and pedro["horas_promedio"] is not None
    # El mecánico que mueve una orden sin asignar queda asignado
    mec = client.post("/api/v1/auth/login", json={"correo": "pedro@gmail.com", "clave": "Pedro1234"}).get_json()["token"]
    client.patch("/api/v1/ordenes/2/estado", headers={"Authorization": "Bearer " + mec}, json={"estado": "En Reparación"})
    assert client.get("/api/v1/ordenes/2", headers=auth).get_json()["mecanico_id"] == pid
    # Solo el propietario crea mecánicos
    assert client.post("/api/v1/mecanicos", headers={"Authorization": "Bearer " + mec},
                       json={"nombre": "X Y", "correo": "x@gmail.com", "clave": "12345678"}).status_code == 403


def test_actualizar_orden_solo_acepta_columnas_permitidas(ag):
    """Hallazgo B608 de bandit: el nombre de columna no puede venir de afuera (lista blanca)."""
    repo = ag.ordenes.ordenes
    repo.actualizar(3, mecanico_id=None)
    with pytest.raises(ValueError):
        repo.actualizar(3, **{"estado='Entregado' --": 1})
    assert repo.por_id(3).estado != "Entregado"
