from ..domain.modelos import ESTADOS, ESTADOS_ACTIVOS


class ReporteService:
    def __init__(self, ordenes, inventario):
        self.ordenes = ordenes
        self.inventario = inventario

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
