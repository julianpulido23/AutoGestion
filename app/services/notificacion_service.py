"""Avisos al cliente: quedan en el centro de notificaciones y salen por WhatsApp, SMS y correo.

El correo lleva diseño HTML (barra de avance del carro, datos de la orden, botón a su cuenta) y, cuando
aplica, la cotización o la factura en PDF como adjunto.
"""
import json
import logging
import os
import threading
from .reloj import ahora
from .correos import plantilla, texto_plano, url_publica, dinero, estrellas_html
from .documentos_pdf import documento_orden, documento_solicitud
from ..domain.modelos import EN_DIAGNOSTICO, EN_REPARACION, LISTO_ENTREGA, ENTREGADO
from ..domain.excepciones import DatoInvalidoError

log = logging.getLogger("autogestion")

PLANTILLAS = {
    "creada": ("Orden de servicio creada", "La orden {codigo} quedó registrada y el vehículo está en {fase}."),
    EN_DIAGNOSTICO: ("Vehículo en diagnóstico", "El vehículo {vehiculo} · placa {placa} está en diagnóstico."),
    EN_REPARACION: ("Vehículo en reparación", "El vehículo {vehiculo} · placa {placa} entró a reparación."),
    LISTO_ENTREGA: ("Vehículo listo para entrega", "El vehículo {vehiculo} · placa {placa} está listo para ser recogido."),
    ENTREGADO: ("Vehículo entregado", "El vehículo {vehiculo} · placa {placa} fue entregado. ¡Gracias por confiar en nosotros!"),
}
TIPOS = {"creada": "creada", EN_DIAGNOSTICO: "estado", EN_REPARACION: "estado", LISTO_ENTREGA: "listo", ENTREGADO: "entregado"}

# Lo que dice el correo en cada momento de la orden (además de la barra de avance).
PARRAFOS = {
    "creada": ["Recibimos su vehículo en el taller y abrimos la orden de servicio {codigo}.",
               "Le iremos avisando por este medio cada vez que su carro cambie de estado."],
    EN_DIAGNOSTICO: ["Su vehículo está en diagnóstico: nuestros mecánicos lo están revisando para saber exactamente qué necesita."],
    EN_REPARACION: ["Su vehículo ya está en reparación. Nuestros mecánicos están trabajando en él.",
                    "Le avisaremos apenas esté listo para recoger."],
    LISTO_ENTREGA: ["¡Buenas noticias! Su vehículo está listo y puede pasar a recogerlo.",
                    "Recuerde traer su documento de identidad."],
    ENTREGADO: ["Su vehículo fue entregado. ¡Gracias por confiar en nosotros!",
                "Si nota cualquier novedad en los próximos días, escríbanos y con gusto lo revisamos."],
}


class NotificacionService:
    def __init__(self, repo, notificador, correo=None, nombres_repuestos=None):
        self.repo = repo
        self.notificador = notificador
        self.correo = correo                       # CanalCorreo para envíos directos (documentos a pedido)
        self.nombres_repuestos = nombres_repuestos or (lambda: {})  # {id: (codigo, nombre)} para los PDF
        self.enlaces = None  # SeguimientoService: botones Aprobar / Rechazar y estrellas en los correos

    # ---- Envío común ---------------------------------------------------------
    def _avisar(self, tipo, cliente, titulo, mensaje, orden_id=None, html=None, texto=None, adjuntos=None):
        nid = self.repo.crear(tipo, titulo, mensaje, cliente.id, orden_id, self.notificador.canal, ahora())
        self.notificador.enviar(cliente, titulo, mensaje, html=html, texto=texto, adjuntos=adjuntos,
                                al_terminar=lambda res: self.repo.guardar_entregas(nid, json.dumps(res)))
        return nid

    @staticmethod
    def _correo(titulo, nombre, parrafos, **kw):
        html = plantilla(titulo, nombre, parrafos, **kw)
        kw.pop("estado", None)
        kw.pop("pie", None)
        return html, texto_plano(titulo, nombre, parrafos, **kw)

    def _pdf_orden(self, orden, cliente, vehiculo, tipo):
        """Devuelve una función que arma el PDF (se ejecuta en el hilo del envío)."""
        nombre = (f"factura_{orden.numero_factura}_{orden.codigo}.pdf" if tipo == "factura"
                  else f"cotizacion_{orden.codigo}.pdf")
        return lambda: [(nombre, documento_orden(orden, cliente, vehiculo, self.nombres_repuestos(), tipo))]

    @staticmethod
    def _detalles_orden(orden, vehiculo):
        return [("Orden", orden.codigo), ("Vehículo", f"{vehiculo.marca} {vehiculo.modelo} {vehiculo.anio}"),
                ("Placa", vehiculo.placa), ("Estado", orden.estado), ("Diagnóstico", orden.diagnostico)]

    # ---- Órdenes de servicio -------------------------------------------------
    def _emitir(self, clave, cliente, orden, vehiculo):
        titulo, corto = PLANTILLAS[clave]
        fase = "reparación" if orden.estado == EN_REPARACION else "diagnóstico"
        veh = f"{vehiculo.marca} {vehiculo.modelo} {vehiculo.anio}"
        mensaje = corto.format(codigo=orden.codigo, fase=fase, placa=vehiculo.placa, vehiculo=veh)
        detalles = self._detalles_orden(orden, vehiculo)
        aviso, adjuntos = None, None
        if orden.total and clave in ("creada", EN_REPARACION):
            detalles.append(("Presupuesto", dinero(orden.total)))
            aviso = "Le adjuntamos la cotización en PDF con el detalle de servicios y repuestos."
            adjuntos = self._pdf_orden(orden, cliente, vehiculo, "cotizacion")
        if clave == LISTO_ENTREGA and orden.total:
            detalles.append(("Total a pagar", dinero(orden.total)))
            tipo = "factura" if orden.numero_factura else "cotizacion"
            aviso = f"Le adjuntamos la {'factura' if orden.numero_factura else 'cotización'} en PDF con el detalle del trabajo."
            adjuntos = self._pdf_orden(orden, cliente, vehiculo, tipo)
        if clave == ENTREGADO and orden.numero_factura:
            aviso = f"Le adjuntamos su factura {orden.numero_factura} en PDF."
            adjuntos = self._pdf_orden(orden, cliente, vehiculo, "factura")
        parrafos = [p.format(codigo=orden.codigo) for p in PARRAFOS[clave]]
        botones, extra = None, ""
        if self.enlaces and clave in ("creada", EN_REPARACION) and orden.total and orden.aprobacion == "Pendiente":
            e = self.enlaces.enlaces_orden(orden)
            parrafos.append("Revise la cotización adjunta y díganos si la aprueba:")
            botones = [("✓ Aprobar cotización", e["Aprobada"], "#16a34a"), ("✗ Rechazar", e["Rechazada"], "#dc2626")]
        if clave == ENTREGADO:
            from .seguimiento_service import garantia_hasta, dias_garantia
            hasta = garantia_hasta(orden.fecha_entrega or ahora())
            detalles.append(("Garantía", f"{dias_garantia()} días, hasta el {hasta}"))
            if self.enlaces:
                parrafos.append("¿Cómo le pareció nuestro servicio? Su opinión nos ayuda a mejorar:")
                extra = estrellas_html(self.enlaces.enlaces_calificar(orden))
        html, texto = self._correo(titulo, cliente.nombre, parrafos, detalles=detalles, aviso=aviso,
                                   estado=orden.estado, boton=("Ver mi carro en AutoGestión", url_publica()),
                                   botones=botones, extra_html=extra)
        return self._avisar(TIPOS[clave], cliente, titulo, mensaje, orden.id, html, texto, adjuntos)

    def orden_creada(self, cliente, orden, vehiculo):
        return self._emitir("creada", cliente, orden, vehiculo)

    def estado_cambiado(self, cliente, orden, vehiculo):
        return self._emitir(orden.estado, cliente, orden, vehiculo)

    def factura_generada(self, cliente, orden, vehiculo):
        titulo = f"Factura {orden.numero_factura}"
        mensaje = f"Generamos la factura {orden.numero_factura} de la orden {orden.codigo} por {dinero(orden.total)}."
        html, texto = self._correo(titulo, cliente.nombre, [mensaje, "Le adjuntamos la factura en PDF."],
                                   detalles=[("Factura", orden.numero_factura), ("Orden", orden.codigo),
                                             ("Placa", vehiculo.placa), ("Total", dinero(orden.total))],
                                   boton=("Ver mis facturas", url_publica()))
        return self._avisar("factura", cliente, titulo, mensaje, orden.id, html, texto,
                            self._pdf_orden(orden, cliente, vehiculo, "factura"))

    def enviar_documento(self, cliente, orden, vehiculo, tipo):
        """Envía ya mismo la cotización o la factura en PDF al correo del cliente (botón “Enviar al correo”)."""
        if tipo not in ("cotizacion", "factura"):
            raise DatoInvalidoError("Documento no válido.")
        if tipo == "factura" and not orden.numero_factura:
            raise DatoInvalidoError("La orden todavía no tiene factura.")
        if not cliente.correo:
            raise DatoInvalidoError("El cliente no tiene correo registrado.")
        if not (self.correo and self.correo.configurado()):
            raise DatoInvalidoError("El envío de correos no está configurado en el servidor.")
        nombre_doc = f"factura {orden.numero_factura}" if tipo == "factura" else f"cotización de la orden {orden.codigo}"
        titulo = f"Su {nombre_doc}"
        html, texto = self._correo(titulo[0].upper() + titulo[1:], cliente.nombre,
                                   [f"Le enviamos la {nombre_doc} en PDF, adjunta a este correo."],
                                   detalles=[("Orden", orden.codigo), ("Placa", vehiculo.placa),
                                             ("Total", dinero(orden.total))],
                                   boton=("Ver mi cuenta", url_publica()))
        try:
            self.correo.enviar(cliente, titulo[0].upper() + titulo[1:], texto, html=html, texto=texto,
                               adjuntos=self._pdf_orden(orden, cliente, vehiculo, tipo)())
        except Exception as e:
            log.warning("No se pudo enviar el documento a %s: %s", cliente.correo, e)
            raise DatoInvalidoError("No se pudo enviar el correo en este momento. Intente de nuevo en unos minutos.")
        return {"enviado": True, "correo": cliente.correo}

    # ---- Citas ---------------------------------------------------------------
    def cita_agendada(self, cliente, placa, fecha, hora, motivo=None):
        titulo = "Cita de revisión agendada"
        mensaje = f"Su cita para el vehículo de placa {placa} quedó agendada el {fecha} a las {hora}. Lo esperamos."
        html, texto = self._correo(titulo, cliente.nombre,
                                   ["Su cita en el taller quedó agendada. Estos son los datos:"],
                                   detalles=[("Fecha", fecha), ("Hora", hora), ("Placa", placa), ("Motivo", motivo)],
                                   aviso="Si no puede asistir, cancele o cambie la cita desde su cuenta para darle el espacio a otro cliente.",
                                   boton=("Ver mis citas", url_publica()))
        nid = self._avisar("cita", cliente, titulo, mensaje, None, html, texto)
        self.aviso_taller("Nueva cita agendada", [f"{cliente.nombre} agendó una cita desde la página."],
                          [("Cliente", cliente.nombre), ("Celular", cliente.telefono), ("Placa", placa),
                           ("Fecha", fecha), ("Hora", hora), ("Motivo", motivo)])
        return nid

    def cita_estado(self, cliente, cita):
        textos = {"Confirmada": ("Cita confirmada", "El taller confirmó su cita. Lo esperamos a la hora acordada."),
                  "Cancelada": ("Cita cancelada", "Su cita fue cancelada. Si quiere, puede agendar otra desde su cuenta.")}
        if cita["estado"] not in textos:
            return None
        titulo, parrafo = textos[cita["estado"]]
        mensaje = f"{titulo}: placa {cita['placa']}, {cita['fecha']} a las {cita['hora']}."
        html, texto = self._correo(titulo, cliente.nombre, [parrafo],
                                   detalles=[("Fecha", cita["fecha"]), ("Hora", cita["hora"]), ("Placa", cita["placa"])],
                                   boton=("Ver mis citas", url_publica()))
        return self._avisar("cita", cliente, titulo, mensaje, None, html, texto)

    # ---- Cotizaciones que pide el cliente -----------------------------------
    def cotizacion_respondida(self, cliente, valor, respuesta, solicitud=None, vehiculo=None):
        titulo = "Su cotización está lista"
        mensaje = f"Respondimos su solicitud de cotización: {respuesta} Valor: {dinero(valor)}. Véala en su cuenta de cliente."
        adjuntos = None
        if solicitud:
            sol = dict(solicitud, respuesta=respuesta, valor=valor, respondido=solicitud.get("respondido") or ahora())
            adjuntos = lambda: [(f"cotizacion_SOL-{int(sol['id']):04d}.pdf", documento_solicitud(sol, vehiculo))]
        botones = None
        if solicitud and self.enlaces:
            e = self.enlaces.enlaces_solicitud(solicitud["id"])
            botones = [("✓ Aprobar cotización", e["Aprobada"], "#16a34a"), ("✗ Rechazar", e["Rechazada"], "#dc2626")]
        html, texto = self._correo(titulo, cliente.nombre,
                                   ["El taller respondió su solicitud de cotización.", respuesta],
                                   botones=botones,
                                   detalles=[("Valor cotizado", dinero(valor)),
                                             ("Placa", (solicitud or {}).get("placa"))],
                                   aviso="Le adjuntamos la cotización en PDF. Para aprobarla, agende una cita desde su cuenta." if solicitud else None,
                                   boton=("Ver mis cotizaciones", url_publica()))
        return self._avisar("cotizacion", cliente, titulo, mensaje, None, html, texto, adjuntos)

    def respuesta_cotizacion(self, cliente, que, decision, nota, valor, orden_id, detalles):
        """El cliente aprobó o rechazó: queda en el centro de notificaciones y le llega un correo al taller."""
        titulo = f"Cotización {decision.lower()} por el cliente"
        mensaje = f"{cliente.nombre} {'aprobó' if decision == 'Aprobada' else 'rechazó'} la cotización de la {que} ({dinero(valor)})." + (f" Nota: {nota}" if nota else "")
        self.repo.crear("aprobacion", titulo, mensaje, cliente.id, orden_id, "pantalla", ahora())
        self.aviso_taller(titulo, [mensaje], detalles + [("Cliente", cliente.nombre), ("Celular", cliente.telefono),
                                                         ("Valor", dinero(valor))])

    # ---- Recordatorios automáticos --------------------------------------------
    def recordatorio_cita(self, cliente, cita):
        titulo = "Recordatorio: su cita es mañana"
        mensaje = f"Le recordamos su cita mañana {cita['fecha']} a las {cita['hora']} para el vehículo de placa {cita['placa']}."
        html, texto = self._correo(titulo, cliente.nombre, [mensaje, "Si no puede asistir, cancele o cambie la cita desde su cuenta."],
                                   detalles=[("Fecha", cita["fecha"]), ("Hora", cita["hora"]), ("Placa", cita["placa"]),
                                             ("Motivo", cita.get("motivo"))],
                                   boton=("Ver mis citas", url_publica()))
        return self._avisar("recordatorio", cliente, titulo, mensaje, None, html, texto)

    def recordatorio_mantenimiento(self, cliente, vehiculo, ultima):
        titulo = "Es hora del mantenimiento de su carro"
        veh = f"{vehiculo.marca} {vehiculo.modelo}"
        mensaje = (f"Su {veh} de placa {vehiculo.placa} tuvo su último servicio el {ultima[:10]}. "
                   "Le recomendamos el mantenimiento preventivo (cambio de aceite y revisión general) cada 6 meses o 5.000 km.")
        html, texto = self._correo(titulo, cliente.nombre, [mensaje, "Agende su cita en línea y lo atendemos sin filas."],
                                   detalles=[("Vehículo", veh), ("Placa", vehiculo.placa), ("Último servicio", ultima[:10])],
                                   boton=("Agendar mi cita", url_publica()))
        return self._avisar("recordatorio", cliente, titulo, mensaje, None, html, texto)

    # ---- Correos al taller ---------------------------------------------------
    def aviso_taller(self, titulo, parrafos, detalles=None):
        """Le avisa al taller (CORREO_TALLER o el remitente) de una cita o una solicitud nueva."""
        destino = os.environ.get("CORREO_TALLER") or (self.correo.remitente if self.correo else "")
        if not (destino and self.correo and self.correo.configurado()):
            return
        html, texto = self._correo(titulo, "", parrafos, detalles=detalles,
                                   boton=("Abrir AutoGestión", url_publica()),
                                   pie="Aviso interno de AutoGestión para el personal del taller.")
        def _enviar():
            try:
                self.correo.enviar_correo(destino, "Taller", f"{titulo} · AutoGestión", texto, html)
            except Exception as e:
                log.warning("No se pudo avisar al taller: %s", e)
        threading.Thread(target=_enviar, daemon=True).start()

    # ---- Centro de notificaciones -------------------------------------------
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
