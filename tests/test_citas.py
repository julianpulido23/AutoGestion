"""Citas de revisión: agendar desde la página de inicio, entrar con la placa y convertir la cita en orden."""


def _franja(client):
    dias = client.get("/api/v1/citas/disponibilidad").get_json()
    assert dias and all(d["dia"] != "Domingo" for d in dias)
    return dias[0]["fecha"], dias[0]["horas"][0]["hora"]


NUEVO = {"documento": "1094000222", "nombre": "Valentina Gómez", "telefono": "3157778899", "correo": "vale@email.com",
         "placa": "MNO45E", "marca": "Renault", "modelo": "Sandero", "anio": 2022, "motivo": "Revisión de frenos",
         "clave": "Vale12345*"}


def test_agendarCita_clienteNuevo_creaPerfilYEntraConLaPlaca(client):
    fecha, hora = _franja(client)
    r = client.post("/api/v1/citas", json={**NUEVO, "fecha": fecha, "hora": hora})
    assert r.status_code == 201
    cita = r.get_json()
    assert cita["placa"] == "MNO-45E" and cita["estado"] == "Pendiente" and cita["token"]
    login = client.post("/api/v1/auth/login", json={"correo": "mno 45e", "clave": "Vale12345*"})
    assert login.status_code == 200
    h = {"Authorization": f"Bearer {login.get_json()['token']}"}
    assert client.get("/api/v1/mi-cuenta", headers=h).get_json()["citas"][0]["motivo"] == "Revisión de frenos"


def test_agendarCita_franjaLlena_devuelve409(client):
    fecha, hora = _franja(client)
    base = {"documento": "88214567", "placa": "JPT-519", "motivo": "x", "fecha": fecha, "hora": hora}
    assert client.post("/api/v1/citas", json=base).status_code == 201
    assert client.post("/api/v1/citas", json={**base, "documento": "1090456123", "placa": "KLM-284"}).status_code == 201
    r = client.post("/api/v1/citas", json={**base, "documento": "1005832491", "placa": "HQR-731"})
    assert r.status_code == 409


def test_agendarCita_placaDeOtroCliente_devuelve409(client):
    fecha, hora = _franja(client)
    r = client.post("/api/v1/citas", json={"documento": "88214567", "placa": "KLM-284", "motivo": "x", "fecha": fecha, "hora": hora})
    assert r.status_code == 409


def test_citaSeConvierteEnOrden(client, auth):
    citas = client.get("/api/v1/citas", headers=auth).get_json()
    assert len(citas) == 2
    r = client.post(f"/api/v1/citas/{citas[0]['id']}/orden", headers=auth, json={})
    assert r.status_code == 201
    c = r.get_json()
    assert c["estado"] == "Atendida" and c["orden"].startswith("OS-")
    assert client.post(f"/api/v1/citas/{citas[0]['id']}/orden", headers=auth, json={}).status_code == 409
