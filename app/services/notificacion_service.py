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
        self.notificador.enviar(cliente.telefono, mensaje)
        return nid

    def orden_creada(self, cliente, orden, vehiculo):
        return self._emitir("creada", cliente, orden, vehiculo)

    def estado_cambiado(self, cliente, orden, vehiculo):
        return self._emitir(orden.estado, cliente, orden, vehiculo)

    def listar(self):
        return self.repo.listar()

    def marcar_leida(self, nid):
        self.repo.marcar_leida(nid)

    def marcar_todas(self):
        self.repo.marcar_todas()
