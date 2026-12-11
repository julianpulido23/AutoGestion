"""Plantillas HTML de los correos de AutoGestión (todas con el mismo diseño del taller).

Los correos usan tablas y estilos en línea porque Gmail, Outlook y los celulares ignoran el CSS externo.
"""
import os
from html import escape

AZUL = "#0f1e33"
AZUL_CLARO = "#2563eb"
GRIS = "#64748b"
PASOS_ORDEN = ["En Diagnóstico", "En Reparación", "Listo para Entrega", "Entregado"]
NOMBRES_PASOS = {"En Diagnóstico": "Diagnóstico", "En Reparación": "Reparación",
                 "Listo para Entrega": "Listo", "Entregado": "Entregado"}


def url_publica():
    """Dirección pública de la app (Render la da en RENDER_EXTERNAL_URL)."""
    return (os.environ.get("URL_PUBLICA") or os.environ.get("RENDER_EXTERNAL_URL")
            or "https://autogestion-r26k.onrender.com").rstrip("/")


def dinero(valor):
    return "$" + f"{int(valor or 0):,}".replace(",", ".")


def _pasos(estado):
    """Barra de avance: Diagnóstico → Reparación → Listo → Entregado."""
    actual = PASOS_ORDEN.index(estado) if estado in PASOS_ORDEN else -1
    celdas = []
    for i, p in enumerate(PASOS_ORDEN):
        hecho = i <= actual
        color = "#16a34a" if hecho and i < actual else (AZUL_CLARO if i == actual else "#cbd5e1")
        marca = "&#10003;" if i < actual else str(i + 1)
        celdas.append(
            f'<td align="center" style="width:25%;padding:0 2px">'
            f'<div style="width:30px;height:30px;line-height:30px;border-radius:15px;background:{color};color:#fff;'
            f'font-weight:bold;font-size:14px;margin:0 auto">{marca}</div>'
            f'<div style="font-size:12px;margin-top:6px;color:{"#0f172a" if hecho else GRIS};'
            f'font-weight:{"bold" if i == actual else "normal"}">{NOMBRES_PASOS[p]}</div></td>')
    return f'<table role="presentation" width="100%" style="margin:18px 0 6px"><tr>{"".join(celdas)}</tr></table>'


def plantilla(titulo, nombre, parrafos, detalles=None, boton=None, aviso=None, estado=None, pie=None, botones=None, extra_html=""):
    """Arma el correo. parrafos: lista de textos (se escapan); detalles: [(etiqueta, valor)];
    boton: (texto, url); aviso: texto resaltado; estado: dibuja la barra de avance de la orden."""
    taller = os.environ.get("NOMBRE_TALLER", "AutoGestión")
    saludo = f"Hola {escape(nombre.split(' ')[0])}," if nombre else "Hola,"
    cuerpo = "".join(f'<p style="margin:0 0 12px;line-height:1.55">{escape(p)}</p>' for p in parrafos)
    if estado:
        cuerpo += _pasos(estado)
    if aviso:
        cuerpo += (f'<div style="background:#eff6ff;border-left:4px solid {AZUL_CLARO};padding:12px 14px;'
                   f'border-radius:6px;margin:16px 0;line-height:1.5">{escape(aviso)}</div>')
    if detalles:
        filas = "".join(
            f'<tr><td style="padding:8px 12px;color:{GRIS};border-bottom:1px solid #e2e8f0;white-space:nowrap">{escape(str(k))}</td>'
            f'<td style="padding:8px 12px;font-weight:bold;border-bottom:1px solid #e2e8f0">{escape(str(v))}</td></tr>'
            for k, v in detalles if v not in (None, ""))
        cuerpo += (f'<table role="presentation" width="100%" style="border:1px solid #e2e8f0;border-radius:8px;'
                   f'border-collapse:separate;border-spacing:0;margin:16px 0;font-size:14px">{filas}</table>')
    if botones:  # varios botones lado a lado: [(texto, url, color)]
        celdas = "".join(
            f'<a href="{escape(u)}" style="background:{c};color:#fff;padding:12px 22px;border-radius:8px;text-decoration:none;'
            f'font-weight:bold;display:inline-block;margin:4px 6px">{escape(t)}</a>' for t, u, c in botones)
        cuerpo += f'<p style="text-align:center;margin:22px 0 8px">{celdas}</p>'
    cuerpo += extra_html
    if boton:
        cuerpo += (f'<p style="text-align:center;margin:26px 0"><a href="{escape(boton[1])}" style="background:{AZUL_CLARO};'
                   f'color:#fff;padding:13px 28px;border-radius:8px;text-decoration:none;font-weight:bold;display:inline-block">'
                   f'{escape(boton[0])}</a></p>')
    firma = os.environ.get("REPRESENTANTE_TALLER", "Héctor Julian Pulido")
    cuerpo += (f'<p style="margin:22px 0 4px;line-height:1.4">Atentamente,<br><b>{escape(firma)}</b><br>'
               f'<span style="color:{GRIS};font-size:13px">Representante de {escape(taller)}</span></p>')
    pie = pie or "Este es un mensaje automático del taller. Si tiene preguntas, responda este correo o comuníquese con recepción."
    return f"""<!DOCTYPE html><html><body style="margin:0;background:#f1f5f9;padding:24px 10px;font-family:Arial,Helvetica,sans-serif;color:#1e293b">
<table role="presentation" width="100%" style="max-width:560px;margin:auto;background:#fff;border-radius:12px;overflow:hidden;border-collapse:collapse">
<tr><td style="background:{AZUL};padding:18px 24px;color:#fff;font-size:20px;font-weight:bold">{escape(taller)}
<div style="font-size:12px;font-weight:normal;opacity:.8;margin-top:2px">Taller automotriz · Control de servicio</div></td></tr>
<tr><td style="padding:26px 24px 8px">
<h2 style="margin:0 0 14px;color:{AZUL};font-size:21px">{escape(titulo)}</h2>
<p style="margin:0 0 12px">{saludo}</p>
{cuerpo}
</td></tr>
<tr><td style="padding:14px 24px 22px;font-size:12px;color:{GRIS};border-top:1px solid #e2e8f0;line-height:1.5">{escape(pie)}</td></tr>
</table></body></html>"""


def texto_plano(titulo, nombre, parrafos, detalles=None, boton=None, aviso=None, botones=None, extra_html=""):
    """Versión en texto del mismo correo (para programas que no muestran HTML)."""
    lineas = [f"Hola {nombre.split(' ')[0]}," if nombre else "Hola,", "", titulo, ""] + list(parrafos)
    if aviso:
        lineas += ["", aviso]
    if detalles:
        lineas += [""] + [f"{k}: {v}" for k, v in detalles if v not in (None, "")]
    for t, u, _ in botones or []:
        lineas += [f"{t}: {u}"]
    if boton:
        lineas += ["", f"{boton[0]}: {boton[1]}"]
    lineas += ["", "Atentamente,", os.environ.get("REPRESENTANTE_TALLER", "Héctor Julian Pulido"),
               "Representante de " + os.environ.get("NOMBRE_TALLER", "AutoGestión")]
    return "\n".join(lineas)


def estrellas_html(enlaces):
    """Cinco estrellas para calificar desde el correo: cada una es un enlace."""
    celdas = "".join(
        f'<a href="{escape(u)}" title="{i} estrella{"s" if i > 1 else ""}" style="text-decoration:none;font-size:34px;'
        f'color:#f59e0b;padding:0 4px">&#9733;</a>' for i, u in enumerate(enlaces, 1))
    return (f'<p style="text-align:center;margin:18px 0 4px">{celdas}</p>'
            f'<p style="text-align:center;margin:0 0 14px;font-size:12px;color:{GRIS}">Toque una estrella: 1 = mal, 5 = excelente</p>')
