/* Backend de demostración en el navegador.
   Replica las mismas reglas de negocio de la API Flask (RF-01..RF-04) sobre localStorage,
   para que la vista previa pública funcione sin servidor. "Datos de demostración guardados en este navegador." */
(function () {
  const KEY = 'autogestion-demo-v1';
  const ESTADOS = ['En Diagnóstico', 'En Reparación', 'Listo para Entrega', 'Entregado'];
  const ACTIVOS = ['En Diagnóstico', 'En Reparación'];
  const FIRMA_DEMO = "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 100'><path d='M20 70 C60 10 80 90 120 50 S170 20 190 60 S250 80 280 30' fill='none' stroke='%23111' stroke-width='3'/></svg>";

  function semilla() {
    return {
      seq: { cliente: 3, repuesto: 7, orden: 3, detalle: 2, mov: 3, notif: 3 },
      clientes: [
        { id: 1, documento: '1090456123', nombre: 'Laura Méndez', telefono: '300 555 0184', correo: 'laura.mendez@email.com', firma: FIRMA_DEMO, firma_fecha: '2026-10-09 10:30', creado: '2026-10-01 08:00' },
        { id: 2, documento: '88214567', nombre: 'Carlos Ramírez', telefono: '311 440 2271', correo: 'carlos.r@email.com', firma: FIRMA_DEMO, firma_fecha: '2026-10-09 10:30', creado: '2026-10-01 08:00' },
        { id: 3, documento: '1005832491', nombre: 'Andrés Torres', telefono: '320 777 0932', correo: 'andres.t@email.com', firma: null, firma_fecha: null, creado: '2026-10-01 08:00' },
      ],
      vehiculos: [
        { placa: 'KLM-284', marca: 'Chevrolet', modelo: 'Spark GT', anio: 2020, color: 'Rojo', cliente_id: 1 },
        { placa: 'JPT-519', marca: 'Renault', modelo: 'Logan', anio: 2018, color: 'Gris', cliente_id: 2 },
        { placa: 'HQR-731', marca: 'Mazda', modelo: 'Mazda 3', anio: 2019, color: 'Blanco', cliente_id: 3 },
      ],
      repuestos: [
        { id: 1, codigo: 'FO-101', nombre: 'Filtro de aceite', categoria: 'Filtros', ubicacion: 'Estante A1', stock: 3, stock_minimo: 5, precio: 28500 },
        { id: 2, codigo: 'AC-205', nombre: 'Aceite motor 20W50', categoria: 'Lubricantes', ubicacion: 'Estante B2', stock: 14, stock_minimo: 8, precio: 32000 },
        { id: 3, codigo: 'PF-220', nombre: 'Pastillas de freno', categoria: 'Frenos', ubicacion: 'Estante C1', stock: 2, stock_minimo: 4, precio: 68500 },
        { id: 4, codigo: 'BJ-410', nombre: 'Bujía estándar', categoria: 'Encendido', ubicacion: 'Estante A3', stock: 18, stock_minimo: 6, precio: 12500 },
        { id: 5, codigo: 'FA-110', nombre: 'Filtro de aire', categoria: 'Filtros', ubicacion: 'Estante A2', stock: 6, stock_minimo: 4, precio: 34000 },
        { id: 6, codigo: 'RF-315', nombre: 'Refrigerante 1 litro', categoria: 'Fluidos', ubicacion: 'Estante B1', stock: 1, stock_minimo: 3, precio: 17800 },
        { id: 7, codigo: 'CR-550', nombre: 'Correa auxiliar', categoria: 'Motor', ubicacion: 'Estante D2', stock: 7, stock_minimo: 3, precio: 54000 },
      ],
      ordenes: [
        { id: 1, codigo: 'OS-1042', fecha_ingreso: '2026-10-08', placa: 'HQR-731', diagnostico: 'Mantenimiento preventivo', tareas: 'Cambio de filtro de aire y revisión de niveles', estado: 'Listo para Entrega', firma_digital: null },
        { id: 2, codigo: 'OS-1047', fecha_ingreso: '2026-10-09', placa: 'JPT-519', diagnostico: 'Ruido al frenar; revisar pastillas', tareas: 'Inspección del sistema de frenos', estado: 'En Diagnóstico', firma_digital: null },
        { id: 3, codigo: 'OS-1048', fecha_ingreso: '2026-10-09', placa: 'KLM-284', diagnostico: 'Cambio de aceite y revisión general', tareas: 'Cambio de aceite, revisión de filtros y niveles', estado: 'En Diagnóstico', firma_digital: null },
      ],
      detalles: [
        { id: 1, orden_id: 1, repuesto_id: 5, cantidad: 1, subtotal: 34000, fecha: '2026-10-08 16:35' },
        { id: 2, orden_id: 3, repuesto_id: 2, cantidad: 1, subtotal: 32000, fecha: '2026-10-09 10:42' },
      ],
      movimientos: [
        { id: 1, repuesto_id: 5, cantidad: -1, referencia: 'OS-1042', fecha: '2026-10-08 16:35' },
        { id: 2, repuesto_id: 4, cantidad: 10, referencia: 'Compra / lote', fecha: '2026-10-09 09:20' },
        { id: 3, repuesto_id: 2, cantidad: -1, referencia: 'OS-1048', fecha: '2026-10-09 10:42' },
      ],
      notificaciones: [
        { id: 1, tipo: 'listo', titulo: 'Vehículo listo para entrega', mensaje: 'El Mazda 3 · placa HQR-731 está listo para ser recogido.', cliente_id: 3, orden_id: 1, canal: 'pantalla', leida: 0, fecha: '2026-10-08 16:41' },
        { id: 2, tipo: 'creada', titulo: 'Orden de servicio creada', mensaje: 'La orden OS-1048 quedó registrada y el vehículo está en reparación.', cliente_id: 1, orden_id: 3, canal: 'pantalla', leida: 0, fecha: '2026-10-09 10:40' },
        { id: 3, tipo: 'listo', titulo: 'Vehículo listo para entrega', mensaje: 'El vehículo Chevrolet Spark GT 2020 · placa KLM-284 está listo para ser recogido.', cliente_id: 1, orden_id: 3, canal: 'pantalla', leida: 0, fecha: '2026-10-09 21:01' },
      ],
    };
  }

  let db;
  function cargar() {
    try { db = JSON.parse(localStorage.getItem(KEY)); } catch (e) { db = null; }
    if (!db || !db.repuestos) { db = semilla(); guardar(); }
  }
  function guardar() { try { localStorage.setItem(KEY, JSON.stringify(db)); } catch (e) { /* almacenamiento lleno o bloqueado */ } }

  class ApiError extends Error { constructor(status, codigo, mensaje) { super(mensaje); this.status = status; this.codigo = codigo; } }
  const err = (s, c, m) => { throw new ApiError(s, c, m); };

  const pad = (n) => String(n).padStart(2, '0');
  function ahora() { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`; }
  function hoy() { return ahora().slice(0, 10); }
  const clone = (o) => JSON.parse(JSON.stringify(o));

  function normalizarPlaca(p) {
    p = String(p || '').toUpperCase().replace(/\s/g, '').trim();
    if (/^[A-Z]{3}\d{2}[A-Z0-9]$/.test(p)) p = p.slice(0, 3) + '-' + p.slice(3);
    return p;
  }
  const repuestoDto = (r) => ({ ...r, bajo_minimo: r.stock < r.stock_minimo });
  const ordenDto = (o) => ({ ...o, detalles: db.detalles.filter((d) => d.orden_id === o.id) });
  const clienteDto = (c) => ({ ...c, vehiculos: db.vehiculos.filter((v) => v.cliente_id === c.id) });
  const ordenesOrdenadas = (lista) => lista.slice().sort((a, b) => (b.fecha_ingreso.localeCompare(a.fecha_ingreso)) || (b.id - a.id));

  function repuesto(id) { const r = db.repuestos.find((x) => x.id === Number(id)); if (!r) err(404, 'no_encontrado', 'Repuesto no encontrado.'); return r; }
  function orden(id) { const o = db.ordenes.find((x) => x.id === Number(id)); if (!o) err(404, 'no_encontrado', 'Orden no encontrada.'); return o; }
  function cantidad(c) { c = Number(c); if (!Number.isInteger(c)) err(400, 'dato_invalido', 'La cantidad debe ser un número entero.'); if (c <= 0) err(400, 'dato_invalido', 'La cantidad debe ser mayor que cero.'); return c; }

  function movimiento(rid, cant, ref) { db.movimientos.push({ id: ++db.seq.mov, repuesto_id: rid, cantidad: cant, referencia: ref, fecha: ahora() }); }

  /* InventarioService.descontarStock: excepción y sin saldos negativos */
  function descontarStock(rid, cant, ref) {
    const r = repuesto(rid); cant = cantidad(cant);
    if (cant > r.stock) err(409, 'stock_insuficiente', `Stock insuficiente de repuesto ${r.nombre}: disponible ${r.stock}, solicitado ${cant}.`);
    r.stock -= cant; movimiento(r.id, -cant, ref); return r;
  }

  const PLANTILLAS = {
    creada: ['Orden de servicio creada', (o, v) => `La orden ${o.codigo} quedó registrada y el vehículo está en ${o.estado === 'En Reparación' ? 'reparación' : 'diagnóstico'}.`],
    'En Diagnóstico': ['Vehículo en diagnóstico', (o, v) => `El vehículo ${v.marca} ${v.modelo} ${v.anio} · placa ${v.placa} está en diagnóstico.`],
    'En Reparación': ['Vehículo en reparación', (o, v) => `El vehículo ${v.marca} ${v.modelo} ${v.anio} · placa ${v.placa} entró a reparación.`],
    'Listo para Entrega': ['Vehículo listo para entrega', (o, v) => `El vehículo ${v.marca} ${v.modelo} ${v.anio} · placa ${v.placa} está listo para ser recogido.`],
    Entregado: ['Vehículo entregado', (o, v) => `El vehículo ${v.marca} ${v.modelo} ${v.anio} · placa ${v.placa} fue entregado. ¡Gracias por confiar en nosotros!`],
  };
  const TIPOS = { creada: 'creada', 'En Diagnóstico': 'estado', 'En Reparación': 'estado', 'Listo para Entrega': 'listo', Entregado: 'entregado' };
  function notificar(clave, o) {
    const v = db.vehiculos.find((x) => x.placa === o.placa);
    const [titulo, fn] = PLANTILLAS[clave];
    db.notificaciones.push({ id: ++db.seq.notif, tipo: TIPOS[clave], titulo, mensaje: fn(o, v), cliente_id: v.cliente_id, orden_id: o.id, canal: 'pantalla', leida: 0, fecha: ahora() });
  }

  /* Transacción: si algo falla se restaura el estado previo (como el ROLLBACK de SQLite). */
  function tx(fn) { const copia = clone(db); try { const r = fn(); guardar(); return r; } catch (e) { db = copia; throw e; } }

  const rutas = [
    ['GET', /^\/health$/, () => ({ estado: 'ok', servicio: 'AutoGestión demo', version: '1.0.0' })],
    ['GET', /^\/clientes$/, () => db.clientes.map(clienteDto)],
    ['POST', /^\/clientes$/, (m, d) => tx(() => {
      const req = ['documento', 'nombre', 'telefono', 'correo', 'placa', 'marca', 'modelo', 'anio'];
      const faltan = req.filter((k) => !String(d[k] ?? '').trim());
      if (faltan.length) err(400, 'dato_invalido', 'Campos obligatorios vacíos: ' + faltan.join(', '));
      const tel = String(d.telefono).replace(/\D/g, '');
      if (tel.length !== 10) err(400, 'dato_invalido', 'El teléfono debe tener exactamente 10 dígitos.');
      if (!String(d.correo).includes('@')) err(400, 'dato_invalido', 'El correo electrónico no es válido.');
      const placa = normalizarPlaca(d.placa);
      if (!/^[A-Z]{3}-?\d{2}[A-Z0-9]$/.test(placa)) err(400, 'dato_invalido', 'La placa debe tener el formato ABC-123.');
      const anio = Number(d.anio);
      if (!Number.isInteger(anio) || anio < 1950 || anio > 2030) err(400, 'dato_invalido', 'El año del vehículo no es válido.');
      if (db.clientes.some((c) => c.documento === String(d.documento).trim())) err(409, 'duplicado', 'Error: El documento ya corresponde a un cliente activo');
      if (db.vehiculos.some((v) => v.placa === placa)) err(409, 'duplicado', `La placa ${placa} ya está registrada.`);
      const c = { id: ++db.seq.cliente, documento: String(d.documento).trim(), nombre: d.nombre.trim(), telefono: `${tel.slice(0, 3)} ${tel.slice(3, 6)} ${tel.slice(6)}`, correo: d.correo.trim(), firma: d.firma || null, firma_fecha: d.firma ? ahora() : null, creado: ahora() };
      db.clientes.push(c);
      db.vehiculos.push({ placa, marca: d.marca.trim(), modelo: d.modelo.trim(), anio, color: (d.color || '').trim(), cliente_id: c.id });
      return [201, clienteDto(c)];
    })],
    ['PUT', /^\/clientes\/(\d+)\/firma$/, (m, d) => tx(() => {
      if (!d.firma || !String(d.firma).startsWith('data:image')) err(400, 'dato_invalido', 'La firma digital no es válida.');
      const c = db.clientes.find((x) => x.id === Number(m[1])); if (!c) err(404, 'no_encontrado', 'Cliente no encontrado.');
      c.firma = d.firma; c.firma_fecha = ahora(); return clienteDto(c);
    })],
    ['GET', /^\/vehiculos\/([^/]+)\/historial$/, (m) => {
      const placa = normalizarPlaca(decodeURIComponent(m[1]));
      const v = db.vehiculos.find((x) => x.placa === placa);
      if (!v) err(404, 'no_encontrado', `No hay vehículos registrados con la placa ${placa}.`);
      return { vehiculo: v, cliente: db.clientes.find((c) => c.id === v.cliente_id), ordenes: ordenesOrdenadas(db.ordenes.filter((o) => o.placa === placa)).map(ordenDto) };
    }],
    ['GET', /^\/ordenes$/, () => ordenesOrdenadas(db.ordenes).map(ordenDto)],
    ['POST', /^\/ordenes$/, (m, d) => tx(() => {
      const placa = normalizarPlaca(d.placa);
      if (!placa) err(400, 'dato_invalido', 'La placa es obligatoria.');
      if (!db.vehiculos.some((v) => v.placa === placa)) err(404, 'no_encontrado', `La placa ${placa} no está registrada. Registre primero el cliente y su vehículo.`);
      const diag = String(d.diagnostico || '').trim(); if (!diag) err(400, 'dato_invalido', 'El diagnóstico inicial es obligatorio.');
      const estado = d.estado || 'En Diagnóstico';
      if (!ACTIVOS.includes(estado)) err(400, 'dato_invalido', 'Una orden nueva inicia En Diagnóstico o En Reparación.');
      const max = Math.max(1000, ...db.ordenes.map((o) => Number(o.codigo.slice(3))));
      const o = { id: ++db.seq.orden, codigo: `OS-${max + 1}`, fecha_ingreso: hoy(), placa, diagnostico: diag, tareas: String(d.tareas || '').trim(), estado, firma_digital: d.firma_digital || null };
      db.ordenes.push(o);
      (d.repuestos || []).forEach((it) => consumir(o, it.repuesto_id, it.cantidad ?? 1));
      notificar('creada', o);
      return [201, ordenDto(o)];
    })],
    ['GET', /^\/ordenes\/(\d+)$/, (m) => ordenDto(orden(m[1]))],
    ['PATCH', /^\/ordenes\/(\d+)\/estado$/, (m, d) => tx(() => {
      if (!ESTADOS.includes(d.estado)) err(400, 'dato_invalido', 'Estado no válido.');
      const o = orden(m[1]);
      if (o.estado === d.estado) return ordenDto(o);
      const tieneConsumos = db.detalles.some((x) => x.orden_id === o.id);
      if (d.estado === 'Listo para Entrega' && !tieneConsumos && !d.confirmar_sin_consumos) err(409, 'requiere_confirmacion', '¿Desea cerrar la orden sin consumos de repuestos?');
      o.estado = d.estado; notificar(d.estado, o); return ordenDto(o);
    })],
    ['POST', /^\/ordenes\/(\d+)\/repuestos$/, (m, d) => tx(() => {
      const o = orden(m[1]);
      if (!ACTIVOS.includes(o.estado)) err(400, 'dato_invalido', 'Solo se pueden asignar repuestos a una orden activa.');
      consumir(o, d.repuesto_id, d.cantidad ?? 1); return [201, ordenDto(o)];
    })],
    ['GET', /^\/inventario$/, () => db.repuestos.map(repuestoDto)],
    ['POST', /^\/inventario$/, (m, d) => tx(() => {
      const r = validarRepuesto(d);
      if (db.repuestos.some((x) => x.codigo === r.codigo)) err(409, 'duplicado', `Ya existe un repuesto con el código ${r.codigo}.`);
      r.id = ++db.seq.repuesto; db.repuestos.push(r);
      if (r.stock) movimiento(r.id, r.stock, 'Inventario inicial');
      return [201, repuestoDto(r)];
    })],
    ['PUT', /^\/inventario\/(\d+)$/, (m, d) => tx(() => {
      const actual = repuesto(m[1]);
      const { stock, ...resto } = d;
      const r = validarRepuesto({ ...actual, ...resto });
      if (db.repuestos.some((x) => x.codigo === r.codigo && x.id !== actual.id)) err(409, 'duplicado', `Ya existe un repuesto con el código ${r.codigo}.`);
      Object.assign(actual, r, { id: actual.id, stock: actual.stock }); return repuestoDto(actual);
    })],
    ['POST', /^\/inventario\/(\d+)\/entradas$/, (m, d) => tx(() => {
      const r = repuesto(m[1]); const c = cantidad(d.cantidad); r.stock += c; movimiento(r.id, c, d.referencia || 'Compra / lote'); return [201, repuestoDto(r)];
    })],
    ['POST', /^\/inventario\/(\d+)\/salidas$/, (m, d) => tx(() => [201, repuestoDto(descontarStock(m[1], d.cantidad, d.referencia || 'Ajuste manual'))])],
    ['GET', /^\/inventario\/movimientos$/, () => db.movimientos.slice().sort((a, b) => b.fecha.localeCompare(a.fecha) || b.id - a.id).slice(0, 50)
      .map((x) => { const r = db.repuestos.find((y) => y.id === x.repuesto_id) || {}; return { ...x, repuesto: r.nombre, codigo: r.codigo }; })],
    ['GET', /^\/notificaciones$/, () => db.notificaciones.slice().sort((a, b) => b.fecha.localeCompare(a.fecha) || b.id - a.id)
      .map((n) => ({ ...n, cliente: (db.clientes.find((c) => c.id === n.cliente_id) || {}).nombre, orden: (db.ordenes.find((o) => o.id === n.orden_id) || {}).codigo }))],
    ['PATCH', /^\/notificaciones\/(\d+)\/leida$/, (m) => tx(() => { const n = db.notificaciones.find((x) => x.id === Number(m[1])); if (n) n.leida = 1; return { ok: true }; })],
    ['POST', /^\/notificaciones\/marcar-todas$/, () => tx(() => { db.notificaciones.forEach((n) => { n.leida = 1; }); return { ok: true }; })],
  ];

  function consumir(o, rid, cant) {
    const r = descontarStock(rid, cant, o.codigo);
    cant = Number(cant);
    db.detalles.push({ id: ++db.seq.detalle, orden_id: o.id, repuesto_id: r.id, cantidad: cant, subtotal: cant * r.precio, fecha: ahora() });
  }

  function validarRepuesto(d) {
    ['codigo', 'nombre', 'categoria', 'ubicacion'].forEach((k) => { if (!String(d[k] ?? '').trim()) err(400, 'dato_invalido', `El campo ${k} es obligatorio.`); });
    const stock = Number(d.stock ?? 0), minimo = Number(d.stock_minimo ?? 0), precio = Number(d.precio ?? 0);
    if ([stock, minimo, precio].some((n) => !Number.isFinite(n))) err(400, 'dato_invalido', 'Existencias, mínimo y costo deben ser números.');
    if (stock < 0 || minimo < 0 || precio < 0) err(400, 'dato_invalido', 'Los valores no pueden ser negativos.');
    return { id: d.id, codigo: String(d.codigo).trim().toUpperCase(), nombre: String(d.nombre).trim(), categoria: String(d.categoria).trim(), ubicacion: String(d.ubicacion).trim(), stock: Math.trunc(stock), stock_minimo: Math.trunc(minimo), precio: Math.trunc(precio) };
  }

  window.DemoBackend = {
    ApiError,
    reiniciar() { db = semilla(); guardar(); },
    async request(method, path, body) {
      if (!db) cargar();
      for (const [m, re, fn] of rutas) {
        const match = method === m && path.match(re);
        if (match) {
          const res = fn(match, body || {});
          const data = Array.isArray(res) && typeof res[0] === 'number' ? res[1] : res;
          return clone(data);
        }
      }
      throw new ApiError(404, 'no_encontrado', 'Recurso no encontrado.');
    },
    csv() {
      if (!db) cargar();
      const filas = ['codigo,repuesto,categoria,ubicacion,existencias,stock_minimo,costo_unitario,estado'];
      db.repuestos.forEach((r) => filas.push(`${r.codigo},"${r.nombre}",${r.categoria},${r.ubicacion},${r.stock},${r.stock_minimo},${r.precio},${r.stock < r.stock_minimo ? 'Stock bajo' : 'Disponible'}`));
      return '﻿' + filas.join('\n') + '\n';
    },
  };
})();
