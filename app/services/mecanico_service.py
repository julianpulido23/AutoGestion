"""Panel de mecánicos: quién tiene cada orden, cuánto se demora en promedio y cómo lo califican los clientes."""
from datetime import datetime
import bcrypt
from ..domain.excepciones import DatoInvalidoError, NoEncontradoError, DuplicadoError
from ..domain.modelos import ESTADOS_ACTIVOS, LISTO_ENTREGA, ENTREGADO
from ..domain.validaciones import validar_correo

ROL_MECANICO = "Mecánico de patio"


def _fecha(t):
    t = (t or "").replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(t[:16] if len(t) > 10 else t[:10], fmt)
        except ValueError:
            continue
    return None


class MecanicoService:
    def __init__(self, db, usuarios, ordenes):
        self.db = db
        self.usuarios = usuarios
        self.ordenes = ordenes

    def listar(self):
        return self.db.query("SELECT id, nombre, correo FROM usuarios WHERE rol=? ORDER BY nombre", (ROL_MECANICO,))

    def crear(self, d):
        nombre = str(d.get("nombre", "")).strip()
        if len(nombre) < 3:
            raise DatoInvalidoError("Escriba el nombre del mecánico.")
        correo = validar_correo(d.get("correo"))
        if self.usuarios.por_correo(correo):
            raise DuplicadoError("Ya existe un usuario con ese correo.")
        clave = str(d.get("clave", "")).strip()
        if len(clave) < 8:
            raise DatoInvalidoError("La contraseña debe tener mínimo 8 caracteres.")
        uid = self.usuarios.crear(nombre, correo, bcrypt.hashpw(clave.encode(), bcrypt.gensalt(rounds=10)).decode(), ROL_MECANICO)
        return {"id": uid, "nombre": nombre, "correo": correo}

    def asignar(self, oid, mecanico_id):
        if not self.ordenes.por_id(oid):
            raise NoEncontradoError("Orden no encontrada.")
        if mecanico_id in (None, "", 0, "0"):
            self.ordenes.actualizar(oid, mecanico_id=None)
        else:
            if not any(m["id"] == int(mecanico_id) for m in self.listar()):
                raise DatoInvalidoError("Elija un mecánico del taller.")
            self.ordenes.actualizar(oid, mecanico_id=int(mecanico_id))
        return self.ordenes.por_id(oid)

    def _horas_hasta_listo(self, o):
        """Tiempo desde que entró el carro hasta que quedó listo (según el historial de estados)."""
        hist = self.ordenes.historial_estados(o.id)
        inicio = _fecha(hist[0]["fecha"]) if hist else _fecha(o.fecha_ingreso)
        fin = next((_fecha(h["fecha"]) for h in hist if h["estado"] in (LISTO_ENTREGA, ENTREGADO)), None)
        if not (inicio and fin) or fin < inicio:
            return None
        return (fin - inicio).total_seconds() / 3600

    def panel(self):
        ordenes = self.ordenes.listar()
        filas = []
        for m in self.listar():
            suyas = [o for o in ordenes if o.mecanico_id == m["id"]]
            horas = [h for h in (self._horas_hasta_listo(o) for o in suyas) if h is not None]
            notas = [o.calificacion for o in suyas if o.calificacion]
            filas.append({
                **m,
                "activas": [{"id": o.id, "codigo": o.codigo, "placa": o.placa, "estado": o.estado} for o in suyas if o.estado in ESTADOS_ACTIVOS],
                "terminadas": sum(1 for o in suyas if o.estado in (LISTO_ENTREGA, ENTREGADO)),
                "horas_promedio": round(sum(horas) / len(horas), 1) if horas else None,
                "calificacion": round(sum(notas) / len(notas), 1) if notas else None,
                "calificaciones": len(notas),
            })
        sin_asignar = [{"id": o.id, "codigo": o.codigo, "placa": o.placa, "estado": o.estado}
                       for o in ordenes if not o.mecanico_id and o.estado in ESTADOS_ACTIVOS]
        notas = [o for o in ordenes if o.calificacion]
        resenas = [{"codigo": o.codigo, "placa": o.placa, "estrellas": o.calificacion, "comentario": o.comentario,
                    "fecha": o.calificado} for o in sorted(notas, key=lambda x: x.calificado or "", reverse=True)[:8]]
        return {"mecanicos": filas, "sin_asignar": sin_asignar, "resenas": resenas,
                "calificacion_taller": round(sum(o.calificacion for o in notas) / len(notas), 1) if notas else None}
