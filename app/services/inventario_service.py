from .reloj import ahora
from ..domain.modelos import Repuesto
from ..domain.excepciones import DatoInvalidoError, DuplicadoError, NoEncontradoError


class InventarioService:
    def __init__(self, repo, db):
        self.repo = repo
        self.db = db

    def listar(self):
        return self.repo.listar()

    def obtener(self, rid) -> Repuesto:
        r = self.repo.por_id(rid)
        if not r:
            raise NoEncontradoError("Repuesto no encontrado.")
        return r

    def _validar(self, d, parcial=None):
        base = parcial.to_dict() if parcial else {}
        base.update({k: v for k, v in d.items() if v is not None})
        for k in ["codigo", "nombre", "categoria", "ubicacion"]:
            if not str(base.get(k, "")).strip():
                raise DatoInvalidoError(f"El campo {k} es obligatorio.")
        try:
            stock, minimo, precio = int(base.get("stock", 0)), int(base.get("stock_minimo", 0)), int(base.get("precio", 0))
            venta = int(base.get("precio_venta") or round(precio * 1.4))
        except (TypeError, ValueError):
            raise DatoInvalidoError("Existencias, mínimo, costo y precio de venta deben ser números.")
        if stock < 0 or minimo < 0 or precio < 0 or venta < 0:
            raise DatoInvalidoError("Los valores no pueden ser negativos.")
        return Repuesto(parcial.id if parcial else None, base["codigo"].strip().upper(), base["nombre"].strip(),
                        base["categoria"].strip(), base["ubicacion"].strip(), stock, minimo, precio, venta)

    def crear(self, datos):
        r = self._validar(datos)
        if self.repo.por_codigo(r.codigo):
            raise DuplicadoError(f"Ya existe un repuesto con el código {r.codigo}.")
        with self.db.transaccion():
            r.id = self.repo.crear(r)
            if r.stock:
                self.repo.registrar_movimiento(r.id, r.stock, "Inventario inicial", ahora())
        return r

    def editar(self, rid, datos):
        actual = self.obtener(rid)
        datos = {k: v for k, v in datos.items() if k != "stock"}  # el stock solo cambia por movimientos
        r = self._validar(datos, actual)
        otro = self.repo.por_codigo(r.codigo)
        if otro and otro.id != rid:
            raise DuplicadoError(f"Ya existe un repuesto con el código {r.codigo}.")
        self.repo.actualizar(r)
        return r

    def registrar_entrada(self, rid, cantidad, referencia="Compra / lote", costo=None):
        """Suma existencias. Si viene de una compra, el costo del repuesto pasa a ser el de esa compra."""
        cantidad = self._cantidad(cantidad)
        with self.db.transaccion():
            r = self.obtener(rid)
            r.stock += cantidad
            if costo is not None:
                r.precio = int(costo)
            self.repo.actualizar(r)
            self.repo.registrar_movimiento(r.id, cantidad, referencia or "Compra / lote", ahora())
        return r

    def descontarStock(self, rid, cantidad, referencia):
        """Descuenta existencias. Lanza StockInsuficienteError y no deja saldos negativos."""
        cantidad = self._cantidad(cantidad)
        with self.db.transaccion():
            r = self.obtener(rid)
            r.descontar(cantidad)
            self.repo.actualizar(r)
            self.repo.registrar_movimiento(r.id, -cantidad, referencia, ahora())
        return r

    @staticmethod
    def _cantidad(c):
        try:
            c = int(c)
        except (TypeError, ValueError):
            raise DatoInvalidoError("La cantidad debe ser un número entero.")
        if c <= 0:
            raise DatoInvalidoError("La cantidad debe ser mayor que cero.")
        return c

    def movimientos(self, limite=50):
        return self.repo.movimientos(limite)

    def resumen(self):
        reps = self.repo.listar()
        bajos = [r for r in reps if r.bajo_minimo]
        return {
            "referencias": len(reps),
            "unidades": sum(r.stock for r in reps),
            "bajo_minimo": len(bajos),
            "valor": sum(r.stock * r.precio for r in reps),
            "valor_venta": sum(r.stock * r.precio_cliente for r in reps),
            "unidades_faltantes": sum(r.stock_minimo - r.stock for r in bajos),
            "alertas": [r.to_dict() for r in bajos],
        }

    def csv(self):
        filas = ["codigo,repuesto,categoria,ubicacion,existencias,stock_minimo,costo_unitario,precio_venta,estado"]
        for r in self.repo.listar():
            estado = "Stock bajo" if r.bajo_minimo else "Disponible"
            filas.append(f'{r.codigo},"{r.nombre}",{r.categoria},{r.ubicacion},{r.stock},{r.stock_minimo},'
                         f'{r.precio},{r.precio_cliente},{estado}')
        return "﻿" + "\n".join(filas) + "\n"
