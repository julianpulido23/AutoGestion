"""RF-01 · Registro de clientes y vehículos."""

NUEVO = {"documento": "1020304050", "nombre": "Sofía Rojas", "telefono": "3104567890", "correo": "sofia@email.com",
         "placa": "abc123", "marca": "Kia", "modelo": "Picanto", "anio": 2021}


def test_registrarCliente_conVehiculo(client, auth):
    r = client.post("/api/v1/clientes", headers=auth, json=NUEVO)
    assert r.status_code == 201
    d = r.get_json()
    assert d["vehiculos"][0]["placa"] == "ABC-123"
    assert d["telefono"] == "310 456 7890"


def test_registrarCliente_documentoDuplicado(client, auth):
    r = client.post("/api/v1/clientes", headers=auth, json={**NUEVO, "documento": "1090456123"})
    assert r.status_code == 409
    assert r.get_json()["mensaje"] == "Error: El documento ya corresponde a un cliente activo"


def test_registrarCliente_telefonoInvalido(client, auth):
    r = client.post("/api/v1/clientes", headers=auth, json={**NUEVO, "telefono": "12345"})
    assert r.status_code == 400


def test_capturarFirma(client, auth):
    r = client.put("/api/v1/clientes/3/firma", headers=auth, json={"firma": "data:image/png;base64,AAAA"})
    assert r.status_code == 200 and r.get_json()["firma_fecha"]
