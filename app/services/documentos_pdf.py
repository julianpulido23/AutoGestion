"""Cotizaciones y facturas en PDF generadas en el servidor (para adjuntarlas a los correos).

Usa fpdf2 (Python puro). El diseño sigue el de la vista previa de la app: logo, franja azul,
datos del cliente y del vehículo, tabla de servicios y repuestos, y totales.
"""
import os
from fpdf import FPDF
from .correos import dinero
from .reloj import ahora

LOGO = os.path.join(os.path.dirname(__file__), "..", "static", "img", "logo-autogestion.jpg")
FIRMA = os.path.join(os.path.dirname(__file__), "..", "static", "img", "firma-representante.png")


def representante():
    return os.environ.get("REPRESENTANTE_TALLER", "Héctor Julian Pulido")
AZUL = (15, 30, 51)  # navy-800 de la app
AZUL_CLARO = (37, 99, 235)
GRIS = (100, 116, 139)
LINEA = (226, 232, 240)
_CAMBIOS = {"—": "-", "–": "-", "“": '"', "”": '"', "‘": "'", "’": "'", "…": "...", "•": "-", "→": "->", "€": "EUR"}


def _t(texto):
    """Las fuentes base del PDF son latin-1: tildes y ñ sí, otros símbolos se cambian por equivalentes."""
    s = str(texto if texto is not None else "")
    for a, b in _CAMBIOS.items():
        s = s.replace(a, b)
    return s.encode("latin-1", "replace").decode("latin-1")


def _fecha(f):
    return (f or "")[:16].replace("T", " ")


class _Doc(FPDF):
    def __init__(self, tipo, numero, fecha):
        super().__init__(format="letter")
        self.tipo, self.numero, self.fecha = tipo, numero, fecha
        self.set_margins(14, 14, 14)
        self.set_auto_page_break(True, 18)
        self.add_page()

    def header(self):
        if os.path.exists(LOGO):
            self.image(LOGO, 14, 10, h=16)
        else:
            self.set_font("Helvetica", "B", 16)
            self.set_text_color(*AZUL)
            self.text(14, 20, _t(os.environ.get("NOMBRE_TALLER", "AutoGestión")))
        self.set_xy(110, 10)
        self.set_font("Helvetica", "B", 15)
        self.set_text_color(*AZUL)
        self.cell(92, 7, _t(self.tipo.upper()), align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "B", 10)
        ancho = self.get_string_width(_t(self.numero)) + 6
        self.set_xy(202 - ancho, self.get_y() + 0.5)
        self.set_fill_color(*AZUL_CLARO)
        self.set_text_color(255, 255, 255)
        self.cell(ancho, 5.5, _t(self.numero), align="C", fill=True, new_x="LMARGIN", new_y="NEXT")
        self.set_x(110)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*GRIS)
        self.cell(92, 5, _t(_fecha(self.fecha)), align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_fill_color(*AZUL)
        self.rect(14, 30, 188, 1.6, "F")
        self.set_fill_color(245, 158, 11)  # franja naranja como en la vista previa
        self.rect(160.6, 30, 41.4, 1.6, "F")
        self.set_y(37)

    def footer(self):
        self.set_y(-13)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*GRIS)
        self.cell(0, 5, _t(f"{os.environ.get('NOMBRE_TALLER', 'AutoGestión')} · Taller automotriz · Control de servicio · "
                           f"Documento generado el {_fecha(ahora())} · Página {self.page_no()}"), align="C")

    def bloques(self, izq, der):
        """Dos recuadros lado a lado: (título, [(etiqueta, valor)])."""
        y = self.get_y()
        alto = 7 + 5.5 * max(len([f for f in izq[1] if f[1]]), len([f for f in der[1] if f[1]]))
        for x, (titulo, filas) in ((14, izq), (110, der)):
            self.set_draw_color(*LINEA)
            self.set_fill_color(248, 250, 252)
            self.rect(x, y, 92, alto + 3, "DF")
            self.set_xy(x + 4, y + 3)
            self.set_font("Helvetica", "B", 8)
            self.set_text_color(*AZUL_CLARO)
            self.cell(84, 4, _t(titulo.upper()), new_x="LMARGIN", new_y="NEXT")
            for k, v in filas:
                if not v:
                    continue
                self.set_x(x + 4)
                self.set_font("Helvetica", "", 9)
                self.set_text_color(*GRIS)
                self.cell(26, 5.5, _t(k))
                self.set_font("Helvetica", "B", 9)
                self.set_text_color(15, 23, 42)
                self.cell(58, 5.5, _t(str(v))[:48], new_x="LMARGIN", new_y="NEXT")
        self.set_y(y + alto + 8)

    def recuadro(self, titulo, texto):
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(*AZUL_CLARO)
        self.cell(0, 5, _t(titulo.upper()), new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 10)
        self.set_text_color(15, 23, 42)
        self.multi_cell(0, 5, _t(texto), new_x="LMARGIN", new_y="NEXT")
        self.ln(3)

    def _recortar(self, texto, ancho):
        if self.get_string_width(texto) <= ancho:
            return texto
        while texto and self.get_string_width(texto + "...") > ancho:
            texto = texto[:-1]
        return texto.rstrip() + "..."

    def tabla(self, filas):
        anchos = (86, 24, 16, 31, 31)
        self.set_fill_color(*AZUL)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 9)
        for w, h, a in zip(anchos, ("Descripción", "Tipo", "Cant.", "Valor unitario", "Valor total"), "LLRRR"):
            self.cell(w, 8, _t(h), fill=True, align=a)
        self.ln()
        self.set_text_color(15, 23, 42)
        if not filas:
            self.set_font("Helvetica", "I", 9)
            self.set_text_color(*GRIS)
            self.cell(sum(anchos), 9, _t("Aún no hay servicios ni repuestos en esta orden."), align="C",
                      new_x="LMARGIN", new_y="NEXT")
        for i, (desc, tipo, cant, unit, total) in enumerate(filas):
            self.set_fill_color(*((248, 250, 252) if i % 2 else (255, 255, 255)))
            self.set_font("Helvetica", "B", 9)
            self.cell(anchos[0], 7.5, self._recortar(_t(desc), anchos[0] - 2), fill=True)
            self.set_font("Helvetica", "", 9)
            self.cell(anchos[1], 7.5, _t(tipo), fill=True)
            self.cell(anchos[2], 7.5, str(cant), fill=True, align="R")
            self.cell(anchos[3], 7.5, _t(dinero(unit)), fill=True, align="R")
            self.cell(anchos[4], 7.5, _t(dinero(total)), fill=True, align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*LINEA)
        self.line(14, self.get_y(), 202, self.get_y())
        self.ln(4)

    def totales(self, filas):
        for k, v, fuerte in filas:
            self.set_x(110)
            if fuerte:
                self.set_fill_color(*AZUL)
                self.set_text_color(255, 255, 255)
                self.set_font("Helvetica", "B", 11)
                self.cell(52, 9, _t("  " + k), fill=True)
                self.cell(40, 9, _t(dinero(v)) + "  ", fill=True, align="R", new_x="LMARGIN", new_y="NEXT")
            else:
                self.set_text_color(*GRIS)
                self.set_font("Helvetica", "", 10)
                self.cell(52, 7, _t("  " + k))
                self.set_text_color(15, 23, 42)
                self.set_font("Helvetica", "B", 10)
                self.cell(40, 7, _t(dinero(v)) + "  ", align="R", new_x="LMARGIN", new_y="NEXT")
        self.ln(6)

    def nota(self, texto):
        self.set_fill_color(239, 246, 255)
        self.set_text_color(30, 41, 59)
        self.set_font("Helvetica", "", 9)
        self.multi_cell(0, 5, _t(texto), fill=True, new_x="LMARGIN", new_y="NEXT", padding=3)

    def firmas(self, der):
        """Firma y nombre del representante del taller a la izquierda; espacio para el cliente a la derecha."""
        if self.get_y() > 215:
            self.add_page()
        self.ln(22)
        y = self.get_y()
        if os.path.exists(FIRMA):
            self.image(FIRMA, 47, y - 17, h=16)
        self.set_draw_color(*GRIS)
        for x in (22, 118):
            self.line(x, y, x + 72, y)
        self.set_xy(22, y + 1)
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(15, 23, 42)
        self.cell(72, 5, _t(representante()), align="C")
        self.set_xy(22, y + 5.5)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*GRIS)
        self.cell(72, 4, _t("Representante del taller"), align="C")
        self.set_xy(118, y + 1)
        self.set_font("Helvetica", "", 9)
        self.cell(72, 5, _t(der), align="C")
        self.set_y(y + 12)

    def bytes(self):
        return bytes(self.output())


def documento_orden(orden, cliente, vehiculo, repuestos, tipo="cotizacion"):
    """Cotización o factura de una orden de servicio. repuestos: {id: (codigo, nombre)}."""
    factura = tipo == "factura"
    numero = orden.numero_factura if factura else f"COT-{orden.codigo[3:]}"
    d = _Doc("Factura de venta" if factura else "Cotización", numero, orden.fecha_factura if factura else ahora())
    d.bloques(("Cliente", [("Nombre", cliente.nombre), ("Documento", cliente.documento),
                           ("Teléfono", cliente.telefono), ("Correo", cliente.correo)]),
              ("Vehículo", [("Placa", orden.placa), ("Vehículo", f"{vehiculo.marca} {vehiculo.modelo} {vehiculo.anio}"),
                            ("Color", getattr(vehiculo, "color", "")), ("Orden", f"{orden.codigo} · {orden.fecha_ingreso[:10]}")]))
    d.recuadro("Diagnóstico", orden.diagnostico)
    if orden.tareas:
        d.recuadro("Trabajo a realizar", orden.tareas)
    filas = [(s.descripcion, "Servicio", 1, s.valor, s.valor) for s in orden.servicios]
    for x in orden.detalles:
        codigo, nombre = repuestos.get(x.repuesto_id, ("", "Repuesto"))
        filas.append((f"{nombre} ({codigo})" if codigo else nombre, "Repuesto", x.cantidad,
                      round(x.subtotal / x.cantidad) if x.cantidad else x.subtotal, x.subtotal))
    d.tabla(filas)
    d.totales([("Mano de obra y servicios", orden.total_servicios, False), ("Repuestos", orden.total_repuestos, False),
               ("Total a pagar" if factura else "Total estimado", orden.total, True)])
    dias = int(os.environ.get("GARANTIA_DIAS", "30"))
    d.nota(f"Estado de la orden: {orden.estado}. Garantía de {dias} días sobre el trabajo realizado y los repuestos "
           "instalados, contados desde la entrega. Gracias por confiar en nosotros."
           if factura else
           "Esta cotización es un estimado del trabajo y los repuestos. Los valores pueden cambiar si durante la reparación "
           "se encuentran daños adicionales; cualquier cambio se consulta antes con el cliente. Válida por 15 días.")
    d.firmas("Recibido por el cliente" if factura else "Aprobación del cliente")
    return d.bytes()


def documento_solicitud(s, vehiculo=None):
    """Cotización que el taller responde a una solicitud del cliente (s: fila de la tabla solicitudes)."""
    d = _Doc("Cotización", f"SOL-{int(s['id']):04d}", s.get("respondido") or ahora())
    d.bloques(("Cliente", [("Nombre", s.get("cliente")), ("Teléfono", s.get("telefono")), ("Correo", s.get("correo"))]),
              ("Vehículo", [("Placa", s.get("placa") or "Sin especificar"),
                            ("Vehículo", f"{vehiculo.marca} {vehiculo.modelo} {vehiculo.anio}" if vehiculo else ""),
                            ("Solicitada", _fecha(s.get("creado")))]))
    d.recuadro("Lo que usted pidió cotizar", s.get("descripcion") or "")
    d.recuadro("Respuesta del taller", s.get("respuesta") or "")
    if s.get("estimado"):
        d.totales([("Repuestos del catálogo", s["estimado"], False), ("Valor cotizado", s.get("valor") or 0, True)])
    else:
        d.totales([("Valor cotizado", s.get("valor") or 0, True)])
    d.nota("Esta cotización es un estimado. Los valores pueden cambiar si al revisar el vehículo se encuentran daños "
           "adicionales; cualquier cambio se consulta antes con usted. Válida por 15 días. Para aprobarla, agende una "
           "cita desde su cuenta o comuníquese con el taller.")
    d.firmas("Aprobación del cliente")
    return d.bytes()
