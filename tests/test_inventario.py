"""Pruebas del póster · Inventario: stock insuficiente (RF-03)."""
import pytest
from app.domain.excepciones import StockInsuficienteError


def test_descontarStock_cantidadInsuficiente(ag):
    """descontarStock_cantidadInsuficiente → excepción · sin saldos negativos."""
    filtro = ag.inventario.obtener(1)  # Filtro de aceite: 3 uds.
    with pytest.raises(StockInsuficienteError):
        ag.inventario.descontarStock(filtro.id, 10, "OS-1048")
    assert ag.inventario.obtener(1).stock == 3
    assert all(r.stock >= 0 for r in ag.inventario.listar())


def test_descontarStock_cantidadExacta_quedaEnCero(ag):
    ag.inventario.descontarStock(6, 1, "OS-1047")  # Refrigerante: 1 ud.
    assert ag.inventario.obtener(6).stock == 0


def test_resumen_coincideConElPoster(ag):
    """Valores de la demo mostrados en el póster: 7 repuestos · 51 unidades · 3 alertas · $1.495.300."""
    res = ag.inventario.resumen()
    assert res["referencias"] == 7
    assert res["unidades"] == 51
    assert res["bajo_minimo"] == 3
    assert res["valor"] == 1_495_300


def test_registrarEntrada_sumaExistenciasYMovimiento(client, auth, ag):
    r = client.post("/api/v1/inventario/1/entradas", headers=auth, json={"cantidad": 5})
    assert r.status_code == 201 and r.get_json()["stock"] == 8
    assert ag.inventario.movimientos(1)[0]["cantidad"] == 5


def test_crearRepuesto_mecanicoNoAutorizado_devuelve403(client):
    t = client.post("/api/v1/auth/login", json={"correo": "mecanico@autogestion.com", "clave": "Mecanico123*"}).get_json()["token"]
    r = client.post("/api/v1/inventario", headers={"Authorization": f"Bearer {t}"},
                    json={"codigo": "X-1", "nombre": "x", "categoria": "x", "ubicacion": "x", "stock": 1, "stock_minimo": 1, "precio": 1})
    assert r.status_code == 403


def test_exportarCsv(client, auth):
    r = client.get("/api/v1/inventario/export.csv", headers=auth)
    assert r.status_code == 200 and "Filtro de aceite" in r.get_data(as_text=True)
