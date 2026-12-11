"""Citas de revisión: el cliente agenda desde la página de inicio y el taller la convierte en orden.

Horario de atención: lunes a viernes 8:00–17:00 y sábados 8:00–12:00 (sin la hora de almuerzo),
con CUPOS_POR_HORA vehículos por franja.
"""
from datetime import datetime, timedelta
from .reloj import ahora
from .cliente_service import normalizar_placa, PLACA_RE
from ..domain.modelos import Vehiculo
from ..domain.excepciones import DatoInvalidoError, DuplicadoError, NoEncontradoError
from ..domain.validaciones import validar_cedula

CUPOS_POR_HORA = 2
DIAS_A_MOSTRAR = 14
HORAS_SEMANA = ["08:00", "09:00", "10:00", "11:00", "14:00", "15:00", "16:00", "17:00"]
HORAS_SABADO = ["08:00", "09:00", "10:00", "11:00"]
ESTADOS_CITA = ["Pendiente", "Confirmada", "Atendida", "Cancelada"]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


class CitaService:
    def __init__(self, db, clientes, vehiculos, registro_clientes, ordenes, auth, notificaciones):
        self.db = db
        self.clientes = clientes
        self.vehiculos = vehiculos
        self.registro_clientes = registro_clientes
        self.ordenes = ordenes
        self.auth = auth
        self.notificaciones = notificaciones

    # ---- Disponibilidad ----------------------------------------------
    def _ocupadas(self):
        filas = self.db.query("SELECT fecha, hora, COUNT(*) AS n FROM citas WHERE estado IN ('Pendiente','Confirmada') "
                              "GROUP BY fecha, hora")
        return {(f["fecha"], f["hora"]): f["n"] for f in filas}

    def disponibilidad(self):
        ocupadas = self._ocupadas()
        ahora_dt = datetime.strptime(ahora(), "%Y-%m-%d %H:%M")
        dias = []
        for i in range(DIAS_A_MOSTRAR + 3):
            d = ahora_dt.date() + timedelta(days=i)
            if d.weekday() == 6:
                continue
            horas = []
            for h in (HORAS_SABADO if d.weekday() == 5 else HORAS_SEMANA):
                cuando = datetime.strptime(f"{d.isoformat()} {h}", "%Y-%m-%d %H:%M")
                if cuando <= ahora_dt + timedelta(hours=1):
                    continue
                horas.append({"hora": h, "libres": max(0, CUPOS_POR_HORA - ocupadas.get((d.isoformat(), h), 0))})
            if horas:
                dias.append({"fecha": d.isoformat(), "dia": DIAS[d.weekday()], "horas": horas})
            if len(dias) >= DIAS_A_MOSTRAR:
                break
        return dias

    def _validar_franja(self, fecha, hora):
        for d in self.disponibilidad():
            if d["fecha"] == fecha:
                for h in d["horas"]:
                    if h["hora"] == hora:
                        if h["libres"] <= 0:
                            raise DuplicadoError("Ese horario ya se llenó. Por favor elija otro.")
                        return
        raise DatoInvalidoError("Elija una fecha y hora disponibles del calendario.")

    # ---- Agendar -----------------------------------------------------
    def agendar(self, datos):
        """Cita pública: registra (o reconoce) al cliente y su carro, y opcionalmente le crea su cuenta."""
        motivo = str(datos.get("motivo", "")).strip()
        if not motivo:
            raise DatoInvalidoError("Cuéntenos qué necesita su vehículo.")
        fecha, hora = str(datos.get("fecha", "")), str(datos.get("hora", ""))
        self._validar_franja(fecha, hora)
        clave = (datos.get("clave") or "").strip()
        if clave and len(clave) < 8:
            raise DatoInvalidoError("La contraseña debe tener mínimo 8 caracteres.")
        placa = normalizar_placa(datos.get("placa", ""))
        if not PLACA_RE.match(placa):
            raise DatoInvalidoError("La placa debe tener el formato ABC-123.")
        with self.db.transaccion():
            cliente = self.clientes.por_documento(validar_cedula(datos.get("documento", "")))
            if cliente:
                v = self.vehiculos.por_placa(placa)
                if v and v.cliente_id != cliente.id:
                    raise DuplicadoError(f"La placa {placa} está registrada a nombre de otro cliente. Comuníquese con el taller.")
                if not v:
                    self._agregar_vehiculo(cliente.id, placa, datos)
            else:
                if self.vehiculos.por_placa(placa):
                    raise DuplicadoError(f"La placa {placa} ya está registrada con otro documento. Comuníquese con el taller.")
                ficha = self.registro_clientes.registrar({**datos, "placa": placa})
                cliente = self.clientes.por_id(ficha["id"])
            cid = self.db.execute("INSERT INTO citas(cliente_id, placa, motivo, fecha, hora, estado, creado) VALUES (?,?,?,?,?,?,?)",
                                  (cliente.id, placa, motivo, fecha, hora, "Pendiente", ahora()))
            sesion, aviso = None, None
            cuenta = self.auth.usuarios.por_cliente(cliente.id)
            if clave and cuenta:
                aviso = (f"Usted ya tenía cuenta con el correo {cuenta['correo']}; su contraseña no cambió. "
                         "Si no la recuerda, use “¿Olvidaste tu contraseña?”.")
            elif clave:
                sesion = self.auth.registrar_cliente({"documento": cliente.documento, "placa": placa,
                                                      "correo": datos.get("correo") or cliente.correo, "clave": clave})
            self.notificaciones.cita_agendada(cliente, placa, fecha, hora, motivo)
        cita = self.obtener(cid)
        if sesion:
            cita["token"], cita["usuario"] = sesion
        if aviso:
            cita["aviso"] = aviso
        return cita

    def agendar_cliente(self, cliente_id, datos):
        """Cita desde el portal: el cliente ya está registrado; elige uno de sus vehículos."""
        cliente = self.clientes.por_id(cliente_id)
        placa = normalizar_placa(datos.get("placa", ""))
        v = self.vehiculos.por_placa(placa)
        if not v or v.cliente_id != cliente_id:
            raise DatoInvalidoError("Elija uno de sus vehículos.")
        return self.agendar({"documento": cliente.documento, "placa": placa, "motivo": datos.get("motivo"),
                             "fecha": datos.get("fecha"), "hora": datos.get("hora")})

    def _agregar_vehiculo(self, cliente_id, placa, d):
        faltan = [k for k in ("marca", "modelo", "anio") if not str(d.get(k, "")).strip()]
        if faltan:
            raise DatoInvalidoError("Complete los datos del vehículo: " + ", ".join(faltan))
        try:
            anio = int(d["anio"])
        except (TypeError, ValueError):
            raise DatoInvalidoError("El año del vehículo no es válido.")
        self.vehiculos.crear(Vehiculo(placa, str(d["marca"]).strip(), str(d["modelo"]).strip(), anio, cliente_id,
                                      str(d.get("color", "")).strip()))

    # ---- Taller -------------------------------------------------------
    _SQL = ("SELECT ci.*, c.nombre AS cliente, c.telefono, c.correo, c.documento, o.codigo AS orden, "
            "v.marca, v.modelo, v.anio FROM citas ci LEFT JOIN clientes c ON c.id=ci.cliente_id "
            "LEFT JOIN ordenes o ON o.id=ci.orden_id LEFT JOIN vehiculos v ON v.placa=ci.placa ")

    def listar(self, cliente_id=None):
        if cliente_id:
            return self.db.query(self._SQL + "WHERE ci.cliente_id=? ORDER BY ci.fecha DESC, ci.hora DESC", (cliente_id,))
        return self.db.query(self._SQL + "ORDER BY ci.fecha, ci.hora, ci.id")

    def obtener(self, cid):
        c = self.db.one(self._SQL + "WHERE ci.id=?", (cid,))
        if not c:
            raise NoEncontradoError("Cita no encontrada.")
        return c

    def cambiar_estado(self, cid, estado):
        if estado not in ESTADOS_CITA:
            raise DatoInvalidoError("Estado de cita no válido.")
        antes = self.obtener(cid)
        self.db.execute("UPDATE citas SET estado=? WHERE id=?", (estado, cid))
        cita = self.obtener(cid)
        if antes["estado"] != estado:
            self.notificaciones.cita_estado(self.clientes.por_id(cita["cliente_id"]), cita)
        return cita

    def convertir_en_orden(self, cid, datos=None):
        """El vehículo llegó: se crea la orden con el motivo de la cita como diagnóstico inicial."""
        cita = self.obtener(cid)
        if cita["orden_id"]:
            raise DuplicadoError(f"Esta cita ya tiene la orden {cita['orden']}.")
        if cita["estado"] == "Cancelada":
            raise DatoInvalidoError("La cita está cancelada.")
        datos = datos or {}
        with self.db.transaccion():
            orden = self.ordenes.crearOrden({"placa": cita["placa"],
                                             "diagnostico": str(datos.get("diagnostico") or cita["motivo"]),
                                             "tareas": datos.get("tareas", "")})
            self.db.execute("UPDATE citas SET estado='Atendida', orden_id=? WHERE id=?", (orden.id, cid))
        return self.obtener(cid)
