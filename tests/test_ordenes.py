"""Pruebas del póster · Creación de órdenes (RF-02)."""


def test_crearOrden_conPlacaValida(client, auth, ag):
    """crearOrden_conPlacaValida → 201 · orden vinculada a la placa."""
    r = client.post("/api/v1/ordenes", headers=auth,
                    json={"placa": "KLM-284", "diagnostico": "Vibración en el volante", "tareas": "Balanceo"})
    assert r.status_code == 201
    orden = r.get_json()
    assert orden["placa"] == "KLM-284"
    assert orden["estado"] == "En Diagnóstico"
    assert orden["codigo"] == "OS-1049"
    assert orden["codigo"] in [o.codigo for o in ag.ordenes.ordenes.por_placa("KLM-284")]


def test_crearOrden_conPlacaNoRegistrada_devuelve404(client, auth):
    r = client.post("/api/v1/ordenes", headers=auth, json={"placa": "ZZZ-999", "diagnostico": "x"})
    assert r.status_code == 404


def test_crearOrden_sinDiagnostico_devuelve400(client, auth):
    r = client.post("/api/v1/ordenes", headers=auth, json={"placa": "KLM-284", "diagnostico": " "})
    assert r.status_code == 400


def test_crearOrden_conRepuestos_descuentaInventario(client, auth, ag):
    antes = ag.inventario.obtener(4).stock  # Bujía estándar: 18
    r = client.post("/api/v1/ordenes", headers=auth,
                    json={"placa": "JPT-519", "diagnostico": "Falla de encendido",
                          "repuestos": [{"repuesto_id": 4, "cantidad": 4}]})
    assert r.status_code == 201
    assert ag.inventario.obtener(4).stock == antes - 4
    assert r.get_json()["detalles"][0]["subtotal"] == 4 * 17500  # precio de venta al cliente


def test_crearOrden_conStockInsuficiente_noGuardaNada(client, auth, ag):
    ordenes_antes = len(ag.ordenes.listar())
    r = client.post("/api/v1/ordenes", headers=auth,
                    json={"placa": "JPT-519", "diagnostico": "Frenos",
                          "repuestos": [{"repuesto_id": 3, "cantidad": 5}]})  # Pastillas: 2 uds.
    assert r.status_code == 409
    assert "Stock insuficiente de repuesto Pastillas de freno" in r.get_json()["mensaje"]
    assert len(ag.ordenes.listar()) == ordenes_antes
    assert ag.inventario.obtener(3).stock == 2


def test_cambiarEstado_notificaAlCliente(client, auth, ag):
    total = len(ag.notificaciones.listar())
    r = client.patch("/api/v1/ordenes/3/estado", headers=auth, json={"estado": "En Reparación"})
    assert r.status_code == 200 and r.get_json()["estado"] == "En Reparación"
    notifs = ag.notificaciones.listar()
    assert len(notifs) == total + 1
    assert "KLM-284" in notifs[0]["mensaje"] and notifs[0]["leida"] == 0


def test_listoParaEntrega_sinConsumos_pideConfirmacion(client, auth):
    r = client.patch("/api/v1/ordenes/2/estado", headers=auth, json={"estado": "Listo para Entrega"})
    assert r.status_code == 409 and r.get_json()["error"] == "requiere_confirmacion"
    r = client.patch("/api/v1/ordenes/2/estado", headers=auth,
                     json={"estado": "Listo para Entrega", "confirmar_sin_consumos": True})
    assert r.status_code == 200


def test_historialPorPlaca(client, auth):
    r = client.get("/api/v1/vehiculos/hqr731/historial", headers=auth)
    assert r.status_code == 200
    assert r.get_json()["ordenes"][0]["codigo"] == "OS-1042"


import pytest as _pytest
from app.domain.excepciones import DominioError as _DominioError

def test_crear_orden_es_todo_o_nada(ag):
    """Escenario de fiabilidad (ADR-0005): si un repuesto no alcanza, no queda la orden ni el descuento."""
    reps = ag.inventario.listar()
    con_stock = next(r for r in reps if r.stock > 0)
    escaso = next(r for r in reps if r.id != con_stock.id)
    antes_ordenes = len(ag.ordenes.listar())
    antes_stock = con_stock.stock
    with _pytest.raises(_DominioError):
        ag.ordenes.crearOrden({"placa": "KLM-284", "diagnostico": "Prueba", "repuestos": [
            {"repuesto_id": con_stock.id, "cantidad": 1},
            {"repuesto_id": escaso.id, "cantidad": escaso.stock + 999}]})
    assert len(ag.ordenes.listar()) == antes_ordenes
    assert ag.inventario.obtener(con_stock.id).stock == antes_stock
