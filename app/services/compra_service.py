"""Compras de stock del taller: proveedores guardados, facturas de compra y entrada al inventario.

El costo de compra (lo que paga el taller) se guarda aparte del precio de venta al cliente.
"""
import re
from .reloj import ahora
from ..domain.modelos import Proveedor
from ..domain.excepciones import DatoInvalidoError, DuplicadoError, NoEncontradoError


class CompraService:
    def __init__(self, proveedores, compras, inventario, db):
        self.proveedores = proveedores
        self.compras = compras
        self.inventario = inventario
        self.db = db

    # ---- Proveedores -------------------------------------------------
    def _proveedor_desde(self, d, actual=None):
        nombre = str(d.get("nombre", actual.nombre if actual else "")).strip()
        if not nombre:
            raise DatoInvalidoError("El nombre del proveedor es obligatorio.")
        correo = str(d.get("correo", actual.correo if actual else "")).strip()
        if correo and "@" not in correo:
            raise DatoInvalidoError("El correo del proveedor no es válido.")
        tel = re.sub(r"\D", "", str(d.get("telefono", actual.telefono if actual else "")))
        if tel and len(tel) == 10:
            tel = f"{tel[:3]} {tel[3:6]} {tel[6:]}"
        return Proveedor(actual.id if actual else None, nombre, str(d.get("nit", actual.nit if actual else "")).strip(),
                         tel, correo, str(d.get("direccion", actual.direccion if actual else "")).strip())

    def listar_proveedores(self):
        salida = []
        compras = self.compras.listar()
        for p in self.proveedores.listar():
            d = p.to_dict()
            suyas = [c for c in compras if c["proveedor_id"] == p.id]
            d["compras"] = len(suyas)
            d["total_comprado"] = sum(c["total"] for c in suyas)
            d["ultima_compra"] = suyas[0]["fecha"] if suyas else None
            salida.append(d)
        return salida

    def crear_proveedor(self, datos):
        p = self._proveedor_desde(datos)
        if self.proveedores.por_nombre(p.nombre):
            raise DuplicadoError(f"El proveedor {p.nombre} ya está guardado.")
        p.id = self.proveedores.crear(p)
        return p

    def editar_proveedor(self, pid, datos):
        actual = self.proveedores.por_id(pid)
        if not actual:
            raise NoEncontradoError("Proveedor no encontrado.")
        p = self._proveedor_desde(datos, actual)
        otro = self.proveedores.por_nombre(p.nombre)
        if otro and otro.id != pid:
            raise DuplicadoError(f"El proveedor {p.nombre} ya está guardado.")
        self.proveedores.actualizar(p)
        return p

    # ---- Compras -----------------------------------------------------
    def listar(self):
        return self.compras.listar()

    def obtener(self, cid):
        c = self.compras.por_id(cid)
        if not c:
            raise NoEncontradoError("Compra no encontrada.")
        return c

    def registrar_compra(self, datos):
        """Registra la compra: guarda el proveedor (si es nuevo), suma el stock y actualiza el costo."""
        items = datos.get("items") or []
        if not items:
            raise DatoInvalidoError("Agregue al menos un producto a la compra.")
        limpios = []
        for it in items:
            try:
                cantidad, costo = int(it.get("cantidad")), int(it.get("costo_unitario"))
            except (TypeError, ValueError):
                raise DatoInvalidoError("Cantidad y costo deben ser números.")
            if cantidad <= 0:
                raise DatoInvalidoError("La cantidad debe ser mayor que cero.")
            if costo < 0:
                raise DatoInvalidoError("El costo no puede ser negativo.")
            limpios.append((self.inventario.obtener(it.get("repuesto_id")), cantidad, costo, it.get("precio_venta")))
        with self.db.transaccion():
            pid = datos.get("proveedor_id")
            if datos.get("proveedor_nuevo"):
                nuevo = datos["proveedor_nuevo"]
                existente = self.proveedores.por_nombre(str(nuevo.get("nombre", "")))
                pid = existente.id if existente else self.crear_proveedor(nuevo).id
            if not pid or not self.proveedores.por_id(pid):
                raise DatoInvalidoError("Seleccione un proveedor o registre uno nuevo.")
            numero = self.compras.siguiente_numero()
            fecha = datos.get("fecha") or ahora()
            total = sum(c * k for _, c, k, _ in limpios)
            cid = self.compras.crear(numero, pid, fecha, total, str(datos.get("notas", "")).strip())
            for rep, cantidad, costo, venta in limpios:
                self.compras.agregar_item(cid, rep.id, cantidad, costo, cantidad * costo)
                self.inventario.registrar_entrada(rep.id, cantidad, f"Compra {numero}", costo=costo)
                if venta:
                    self.inventario.editar(rep.id, {"precio_venta": int(venta)})
        return self.obtener(cid)

    def resumen(self):
        compras = self.compras.listar()
        return {"compras": len(compras), "total": sum(c["total"] for c in compras),
                "proveedores": len(self.proveedores.listar())}
