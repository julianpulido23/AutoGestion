"""Seguimiento con el cliente: aprobación de cotizaciones, fotos del vehículo, garantía y calificación.

Los botones de los correos (Aprobar / Rechazar, estrellas) llevan un enlace firmado (JWT) que sirve sin iniciar sesión,
solo para esa orden y esa acción.
"""
import os
import re
from datetime import datetime, timedelta, timezone
import jwt
from .reloj import ahora
from .correos import url_publica
from ..domain.modelos import ENTREGADO
from ..domain.excepciones import DatoInvalidoError, NoEncontradoError, NoAutorizadoError

DECISIONES = ("Aprobada", "Rechazada")
TIPOS_FOTO = ("Ingreso", "Daño", "Trabajo")
MAX_FOTO = 1_600_000  # caracteres del data URL (~1,2 MB); el navegador la comprime antes de subirla
FOTO_RE = re.compile(r"^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$")


def dias_garantia():
    return int(os.environ.get("GARANTIA_DIAS", "30"))


def garantia_hasta(fecha_entrega):
    if not fecha_entrega:
        return None
    return (datetime.strptime(fecha_entrega[:10], "%Y-%m-%d") + timedelta(days=dias_garantia())).strftime("%Y-%m-%d")


class SeguimientoService:
    def __init__(self, db, ordenes, vehiculos, clientes, notificaciones, secreto):
        self.db = db
        self.ordenes = ordenes
        self.vehiculos = vehiculos
        self.clientes = clientes
        self.notificaciones = notificaciones
        self.secreto = secreto

    # ---- Enlaces firmados para los botones del correo -----------------------------
    def _token(self, **datos):
        ahora_utc = datetime.now(timezone.utc)
        return jwt.encode({**datos, "iat": ahora_utc, "exp": ahora_utc + timedelta(days=45)}, self.secreto, algorithm="HS256")

    def _leer(self, token):
        try:
            return jwt.decode(token or "", self.secreto, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            raise NoAutorizadoError("El enlace ya venció. Entre a su cuenta para responder.")
        except jwt.InvalidTokenError:
            raise NoAutorizadoError("El enlace no es válido.")

    def enlaces_orden(self, orden):
        base = url_publica() + "/api/v1/responder?t="
        return {d: base + self._token(fin="cotizacion", tipo="orden", id=orden.id, decision=d) for d in DECISIONES}

    def enlaces_solicitud(self, sid):
        base = url_publica() + "/api/v1/responder?t="
        return {d: base + self._token(fin="cotizacion", tipo="solicitud", id=int(sid), decision=d) for d in DECISIONES}

    def enlaces_calificar(self, orden):
        base = url_publica() + "/api/v1/calificar?t="
        return [base + self._token(fin="calificar", id=orden.id, estrellas=i) for i in range(1, 6)]

    # ---- Dueño de la orden -------------------------------------------------------
    def _orden_de(self, oid, cliente_id=None):
        o = self.ordenes.por_id(oid)
        if not o:
            raise NoEncontradoError("Orden no encontrada.")
        v = self.vehiculos.por_placa(o.placa)
        if cliente_id is not None and v.cliente_id != cliente_id:
            raise NoEncontradoError("Orden no encontrada.")
        return o, v, self.clientes.por_id(v.cliente_id)

    # ---- Aprobación de la cotización --------------------------------------------
    def responder_orden(self, oid, decision, nota="", cliente_id=None):
        if decision not in DECISIONES:
            raise DatoInvalidoError("Elija aprobar o rechazar la cotización.")
        o, v, c = self._orden_de(oid, cliente_id)
        if o.estado == ENTREGADO or o.numero_factura:
            raise DatoInvalidoError("Esta orden ya fue facturada o entregada; ya no se puede cambiar la respuesta.")
        nota = str(nota or "").strip()[:500]
        self.ordenes.actualizar(oid, aprobacion=decision, aprobacion_fecha=ahora(), aprobacion_nota=nota)
        o = self.ordenes.por_id(oid)
        self.notificaciones.respuesta_cotizacion(c, f"orden {o.codigo}", decision, nota, o.total, o.id,
                                                 [("Orden", o.codigo), ("Placa", o.placa)])
        return o

    def responder_solicitud(self, sid, decision, cliente_id=None):
        if decision not in DECISIONES:
            raise DatoInvalidoError("Elija aprobar o rechazar la cotización.")
        s = self.db.one("SELECT * FROM solicitudes WHERE id=?", (sid,))
        if not s or (cliente_id is not None and s["cliente_id"] != cliente_id):
            raise NoEncontradoError("Cotización no encontrada.")
        if s["estado"] != "Respondida":
            raise DatoInvalidoError("El taller todavía no ha respondido esta solicitud.")
        self.db.execute("UPDATE solicitudes SET decision=?, decidido=? WHERE id=?", (decision, ahora(), sid))
        c = self.clientes.por_id(s["cliente_id"])
        self.notificaciones.respuesta_cotizacion(c, f"solicitud SOL-{int(sid):04d}", decision, "", s["valor"], None,
                                                 [("Solicitud", f"SOL-{int(sid):04d}"), ("Placa", s["placa"])])
        return self.db.one("SELECT * FROM solicitudes WHERE id=?", (sid,))

    def responder_por_enlace(self, token):
        d = self._leer(token)
        if d.get("fin") != "cotizacion":
            raise NoAutorizadoError("El enlace no es válido.")
        if d["tipo"] == "orden":
            self.responder_orden(int(d["id"]), d["decision"])
        else:
            self.responder_solicitud(int(d["id"]), d["decision"])
        return d["decision"]

    # ---- Garantía y calificación -------------------------------------------------
    def calificar(self, oid, estrellas, comentario="", cliente_id=None):
        try:
            estrellas = int(estrellas)
        except (TypeError, ValueError):
            raise DatoInvalidoError("Elija de 1 a 5 estrellas.")
        if not 1 <= estrellas <= 5:
            raise DatoInvalidoError("Elija de 1 a 5 estrellas.")
        o, v, c = self._orden_de(oid, cliente_id)
        if o.estado != ENTREGADO:
            raise DatoInvalidoError("Podrá calificar el servicio cuando le entreguemos el vehículo.")
        campos = {"calificacion": estrellas, "calificado": ahora()}
        if comentario is not None and str(comentario).strip():
            campos["comentario"] = str(comentario).strip()[:600]
        self.ordenes.actualizar(oid, **campos)
        if estrellas <= 3 or campos.get("comentario"):
            self.notificaciones.aviso_taller(
                f"Calificación de {estrellas} estrella{'s' if estrellas > 1 else ''}",
                [f"{c.nombre} calificó la orden {o.codigo}."],
                [("Estrellas", "★" * estrellas + "☆" * (5 - estrellas)), ("Comentario", campos.get("comentario")),
                 ("Placa", o.placa), ("Celular", c.telefono)])
        return self.ordenes.por_id(oid)

    def calificar_por_enlace(self, token):
        d = self._leer(token)
        if d.get("fin") != "calificar":
            raise NoAutorizadoError("El enlace no es válido.")
        self.calificar(int(d["id"]), d["estrellas"], None)
        return int(d["estrellas"])

    # ---- Fotos del vehículo ------------------------------------------------------
    def agregar_foto(self, oid, imagen, tipo="Ingreso", nota=""):
        self._orden_de(oid)
        imagen = str(imagen or "")
        if not FOTO_RE.match(imagen):
            raise DatoInvalidoError("La foto debe ser una imagen JPG, PNG o WEBP.")
        if len(imagen) > MAX_FOTO:
            raise DatoInvalidoError("La foto es muy pesada. Tómela de nuevo o use una más pequeña.")
        if tipo not in TIPOS_FOTO:
            raise DatoInvalidoError("Tipo de foto no válido.")
        fid = self.db.execute("INSERT INTO fotos(orden_id, tipo, nota, imagen, creado) VALUES (?,?,?,?,?)",
                              (oid, tipo, str(nota or "").strip()[:200], imagen, ahora()))
        return self.db.one("SELECT id, orden_id, tipo, nota, creado FROM fotos WHERE id=?", (fid,))

    def fotos(self, oid, cliente_id=None):
        self._orden_de(oid, cliente_id)
        return self.db.query("SELECT id, orden_id, tipo, nota, imagen, creado FROM fotos WHERE orden_id=? ORDER BY id", (oid,))

    def borrar_foto(self, oid, fid):
        if not self.db.one("SELECT id FROM fotos WHERE id=? AND orden_id=?", (fid, oid)):
            raise NoEncontradoError("Foto no encontrada.")
        self.db.execute("DELETE FROM fotos WHERE id=?", (fid,))
        return {"ok": True}
