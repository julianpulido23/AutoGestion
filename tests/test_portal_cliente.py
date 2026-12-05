"""Portal del cliente: crear cuenta, recuperar contraseña y ver solo sus propias órdenes."""


def _registro(client, **extra):
    datos = {"documento": "88214567", "placa": "jpt519", "correo": "carlos.r@email.com", "clave": "Carlos123*"}
    datos.update(extra)
    return client.post("/api/v1/auth/registro", json=datos)


def test_crearCuenta_conDocumentoYPlaca_entraYVeSoloSusOrdenes(client):
    r = _registro(client)
    assert r.status_code == 201
    token = r.get_json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    cuenta = client.get("/api/v1/mi-cuenta", headers=h).get_json()
    assert cuenta["nombre"] == "Carlos Ramírez"
    assert [o["codigo"] for o in cuenta["ordenes"]] == ["OS-1047"]
    assert cuenta["ordenes"][0]["servicios"]
    # Un cliente no puede ver datos del taller
    assert client.get("/api/v1/ordenes", headers=h).status_code == 403
    assert client.get("/api/v1/clientes", headers=h).status_code == 403


def test_crearCuenta_placaDeOtroCliente_devuelve401(client):
    assert _registro(client, placa="KLM-284").status_code == 401


def test_crearCuenta_dosVeces_devuelve409(client):
    assert _registro(client).status_code == 201
    assert _registro(client, correo="otro@email.com").status_code == 409


def test_recuperarContrasena_permiteEntrarConLaNueva(client):
    _registro(client)
    r = client.post("/api/v1/auth/recuperar", json={"documento": "88214567", "placa": "JPT-519", "clave": "Nueva12345"})
    assert r.status_code == 200
    assert client.post("/api/v1/auth/login", json={"correo": "carlos.r@email.com", "clave": "Nueva12345"}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"correo": "carlos.r@email.com", "clave": "Carlos123*"}).status_code == 401


def test_clienteDemo_puedeEntrar(client):
    r = client.post("/api/v1/auth/login", json={"correo": "laura.mendez@email.com", "clave": "Cliente123*"})
    assert r.status_code == 200 and r.get_json()["usuario"]["rol"] == "Cliente"


def _laura(client):
    t = client.post("/api/v1/auth/login", json={"correo": "laura.mendez@email.com", "clave": "Cliente123*"}).get_json()["token"]
    return {"Authorization": f"Bearer {t}"}


def test_consultaPublicaPorPlaca_muestraSoloElEstado(client):
    r = client.get("/api/v1/consulta/klm284")
    assert r.status_code == 200
    d = r.get_json()
    assert d["ordenes"][0]["estado"] == "En Diagnóstico"
    assert "Laura" not in str(d) and "total" not in str(d)
    assert client.get("/api/v1/consulta/ZZZ-999").status_code == 404


def test_clienteAgregaOtroCarroYSolicitaCotizacion(client, auth):
    h = _laura(client)
    r = client.post("/api/v1/mi-cuenta/vehiculos", headers=h, json={"placa": "RTY-321", "marca": "Kia", "modelo": "Rio", "anio": 2019})
    assert r.status_code == 201
    assert len(client.get("/api/v1/mi-cuenta", headers=h).get_json()["vehiculos"]) == 2
    s = client.post("/api/v1/mi-cuenta/solicitudes", headers=h,
                    json={"placa": "RTY-321", "descripcion": "Cambio de frenos", "items": [{"repuesto_id": 3, "cantidad": 1}]})
    assert s.status_code == 201 and s.get_json()["estimado"] == 95900
    sid = s.get_json()["id"]
    resp = client.post(f"/api/v1/solicitudes/{sid}/respuesta", headers=auth,
                       json={"respuesta": "Pastillas y mano de obra.", "valor": 150000})
    assert resp.get_json()["estado"] == "Respondida"
    assert client.get("/api/v1/mi-cuenta", headers=h).get_json()["solicitudes"][0]["valor"] == 150000
