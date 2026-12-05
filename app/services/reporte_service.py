from .reloj import hoy
from ..domain.modelos import ESTADOS, ESTADOS_ACTIVOS

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def nombre_mes(mes: str) -> str:
    anio, m = mes.split("-")
    return f"{MESES[int(m) - 1].capitalize()} {anio}"


class ReporteService:
    def __init__(self, ordenes, inventario, compras=None):
        self.ordenes = ordenes
        self.inventario = inventario
        self.compras = compras

    def generar(self):
        ords = self.ordenes.listar()
        inv = self.inventario.resumen()
        return {
            "valor_inventario": inv["valor"],
            "ordenes_registradas": len(ords),
            "ordenes_activas": sum(1 for o in ords if o.estado in ESTADOS_ACTIVOS),
            "repuestos_bajo_minimo": inv["bajo_minimo"],
            "unidades_faltantes": inv["unidades_faltantes"],
            "ordenes_por_estado": {e: sum(1 for o in ords if o.estado == e) for e in ESTADOS},
            "inventario_atencion": inv["alertas"],
        }

    def mensual(self, mes=None):
        """Cuánto se ganó (facturas) y cuánto se invirtió (compras de stock) en un mes AAAA-MM."""
        ords = self.ordenes.listar()
        compras = self.compras.listar() if self.compras else []
        facturadas = [o for o in ords if o.numero_factura]
        meses = sorted({o.fecha_factura[:7] for o in facturadas} | {c["fecha"][:7] for c in compras}
                       | {o.fecha_ingreso[:7] for o in ords} | {hoy()[:7]}, reverse=True)
        if not mes or mes not in meses:
            con_movimiento = [m for m in meses if any(o.fecha_factura[:7] == m for o in facturadas)
                              or any(c["fecha"][:7] == m for c in compras)]
            mes = mes if mes and len(mes) == 7 else (con_movimiento[0] if con_movimiento else hoy()[:7])
        f_mes = sorted((o for o in facturadas if o.fecha_factura[:7] == mes), key=lambda o: o.fecha_factura)
        c_mes = sorted((c for c in compras if c["fecha"][:7] == mes), key=lambda c: c["fecha"])
        ingresos = sum(o.total for o in f_mes)
        invertido = sum(c["total"] for c in c_mes)
        return {
            "mes": mes,
            "nombre_mes": nombre_mes(mes),
            "meses": [{"valor": m, "nombre": nombre_mes(m)} for m in meses],
            "ingresos": ingresos,
            "ingresos_repuestos": sum(o.total_repuestos for o in f_mes),
            "ingresos_servicios": sum(o.total_servicios for o in f_mes),
            "invertido": invertido,
            "ganancia": ingresos - invertido,
            "ordenes_mes": sum(1 for o in ords if o.fecha_ingreso[:7] == mes),
            "facturas": [{"id": o.id, "numero": o.numero_factura, "fecha": o.fecha_factura, "orden": o.codigo,
                          "placa": o.placa, "total": o.total} for o in f_mes],
            "compras": [{"id": c["id"], "numero": c["numero"], "fecha": c["fecha"], "proveedor": c["proveedor"],
                         "total": c["total"]} for c in c_mes],
        }
