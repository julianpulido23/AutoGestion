import json
from .reloj import ahora
from ..domain.modelos import EN_DIAGNOSTICO, EN_REPARACION, LISTO_ENTREGA, ENTREGADO

PLANTILLAS = {
    "creada": ("Orden de servicio creada", "La orden {codigo} quedó registrada y el vehículo está en {fase}."),
    EN_DIAGNOSTICO: ("Vehículo en diagnóstico", "El vehículo {vehiculo} · placa {placa} está en diagnóstico."),
    EN_REPARACION: ("Vehículo en reparación", "El vehículo {vehiculo} · placa {placa} entró a reparación."),
    LISTO_ENTREGA: ("Vehículo listo para entrega", "El vehículo {vehiculo} · placa {placa} está listo para ser recogido."),
    ENTREGADO: ("Vehículo entregado", "El vehículo {vehiculo} · placa {placa} fue entregado. ¡Gracias por confiar en nosotros!"),
}
TIPOS = {"creada": "creada", EN_DIAGNOSTICO: "estado", EN_REPARACION: "estado", LISTO_ENTREGA: "listo", ENTREGADO: "entregado"}


class NotificacionService:
    def __init__(self, repo, notificador):
        self.repo = repo
        self.notificador = notificador

    def _emitir(self, clave, cliente, orden, vehiculo):
        titulo, plantilla = PLANTILLAS[clave]
        fase = "reparación" if orden.estado == EN_REPARACION else "diagnóstico"
        mensaje = plantilla.format(codigo=orden.codigo, fase=fase, placa=vehiculo.placa,
                                   vehiculo=f"{vehiculo.marca} {vehiculo.modelo} {vehiculo.anio}")
        nid = self.repo.crear(TIPOS[clave], titulo, mensaje, cliente.id, orden.id, self.notificador.canal, ahora())
        self.notificador.enviar(cliente, titulo, mensaje,
                                al_terminar=lambda res: self.repo.guardar_entregas(nid, json.dumps(res)))
        return nid

    def cita_agendada(self, cliente, placa, fecha, hora):
        titulo = "Cita de revisión agendada"
        mensaje = f"Su cita para el vehículo de placa {placa} quedó agendada el {fecha} a las {hora}. Lo esperamos."
        nid = self.repo.crear("cita", titulo, mensaje, cliente.id, None, self.notificador.canal, ahora())
        self.notificador.enviar(cliente, titulo, mensaje,
                                al_terminar=lambda res: self.repo.guardar_entregas(nid, json.dumps(res)))
        return nid

    def cotizacion_respondida(self, cliente, valor, respuesta):
        titulo = "Su cotización está lista"
        valor_txt = f"${valor:,.0f}".replace(",", ".")
        mensaje = f"Respondimos su solicitud de cotización: {respuesta} Valor: {valor_txt}. Véala en su cuenta de cliente."
        nid = self.repo.crear("cotizacion", titulo, mensaje, cliente.id, None, self.notificador.canal, ahora())
        self.notificador.enviar(cliente, titulo, mensaje,
                                al_terminar=lambda res: self.repo.guardar_entregas(nid, json.dumps(res)))
        return nid

    def orden_creada(self, cliente, orden, vehiculo):
        return self._emitir("creada", cliente, orden, vehiculo)

    def estado_cambiado(self, cliente, orden, vehiculo):
        return self._emitir(orden.estado, cliente, orden, vehiculo)

    def listar(self):
        filas = self.repo.listar()
        for f in filas:
            try:
                f["entregas"] = json.loads(f.get("entregas") or "{}")
            except ValueError:
                f["entregas"] = {}
        return filas

    def canales(self):
        return self.notificador.canales()

    def marcar_leida(self, nid):
        self.repo.marcar_leida(nid)

    def marcar_todas(self):
        self.repo.marcar_todas()
