"""Recordatorios automáticos por correo (y WhatsApp/SMS si están activos).

- Cita de mañana: un día antes de cada cita pendiente o confirmada.
- Mantenimiento: si el último servicio entregado de un carro fue hace 6 meses o más (y no tiene una orden abierta).

Cada recordatorio se envía una sola vez (tabla recordatorios). Se ejecutan solos como máximo una vez por hora
mientras la app recibe visitas, y el personal puede lanzarlos con el botón "Enviar recordatorios ahora".
"""
import logging
import os
import threading
import time
from datetime import datetime, timedelta
from .reloj import ahora, hoy

log = logging.getLogger("autogestion")


class RecordatorioService:
    def __init__(self, db, clientes, vehiculos, notificaciones):
        self.db = db
        self.clientes = clientes
        self.vehiculos = vehiculos
        self.notificaciones = notificaciones
        self.meses = int(os.environ.get("MESES_MANTENIMIENTO", "6"))
        self._ultima = 0.0
        self._lock = threading.Lock()

    def _ya_enviado(self, tipo, referencia, desde=None):
        sql, params = "SELECT 1 AS si FROM recordatorios WHERE tipo=? AND referencia=?", [tipo, referencia]
        if desde:
            sql += " AND fecha>=?"
            params.append(desde)
        return bool(self.db.one(sql, tuple(params)))

    def _marcar(self, tipo, referencia, cliente_id):
        self.db.execute("INSERT INTO recordatorios(tipo, referencia, cliente_id, fecha) VALUES (?,?,?,?)",
                        (tipo, referencia, cliente_id, ahora()))

    def pendientes(self):
        """Lo que se enviaría ahora (para mostrarlo en pantalla)."""
        manana = (datetime.strptime(hoy(), "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
        citas = [c for c in self.db.query(
            "SELECT * FROM citas WHERE fecha=? AND estado IN ('Pendiente','Confirmada') ORDER BY hora", (manana,))
            if not self._ya_enviado("cita", str(c["id"]))]
        limite = (datetime.strptime(hoy(), "%Y-%m-%d") - timedelta(days=30 * self.meses)).strftime("%Y-%m-%d")
        mantenimiento = []
        for f in self.db.query(
                "SELECT placa, MAX(COALESCE(fecha_entrega, fecha_ingreso)) AS ultima FROM ordenes GROUP BY placa"):
            if not f["ultima"] or f["ultima"][:10] > limite:
                continue
            abierta = self.db.one("SELECT 1 AS si FROM ordenes WHERE placa=? AND estado<>'Entregado'", (f["placa"],))
            if abierta or self._ya_enviado("mantenimiento", f["placa"], limite):
                continue
            mantenimiento.append(f)
        return citas, mantenimiento

    def ejecutar(self):
        enviados = {"citas": 0, "mantenimiento": 0}
        with self._lock:
            citas, mantenimiento = self.pendientes()
            for c in citas:
                cliente = self.clientes.por_id(c["cliente_id"]) if c["cliente_id"] else None
                if cliente:
                    self.notificaciones.recordatorio_cita(cliente, c)
                    self._marcar("cita", str(c["id"]), cliente.id)
                    enviados["citas"] += 1
            for f in mantenimiento:
                v = self.vehiculos.por_placa(f["placa"])
                cliente = self.clientes.por_id(v.cliente_id) if v else None
                if cliente:
                    self.notificaciones.recordatorio_mantenimiento(cliente, v, f["ultima"])
                    self._marcar("mantenimiento", f["placa"], cliente.id)
                    enviados["mantenimiento"] += 1
            self._ultima = time.time()
        return enviados

    def resumen(self):
        citas, mantenimiento = self.pendientes()
        enviados = self.db.query("SELECT r.tipo, r.referencia, r.fecha, c.nombre AS cliente FROM recordatorios r "
                                 "LEFT JOIN clientes c ON c.id=r.cliente_id ORDER BY r.id DESC LIMIT 15")
        return {"citas_manana": len(citas), "mantenimiento": len(mantenimiento), "meses": self.meses,
                "enviados": enviados}

    def tal_vez_en_segundo_plano(self):
        """Se llama en cada petición: como máximo una vez por hora lanza los recordatorios en un hilo."""
        if time.time() - self._ultima < 3600 or self._lock.locked():
            return
        self._ultima = time.time()

        def _tarea():
            try:
                r = self.ejecutar()
                if any(r.values()):
                    log.info("Recordatorios enviados: %s", r)
            except Exception as e:
                log.warning("No se pudieron enviar los recordatorios: %s", e)
        threading.Thread(target=_tarea, daemon=True).start()
