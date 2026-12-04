/* AutoGestión · Interfaz web (panel del taller, vista de patio móvil y firma digital). */
(() => {
  'use strict';

  /* ───────────── Utilidades ───────────── */
  const $ = (sel, el = document) => el.querySelector(sel);
  const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const money = (n) => '$ ' + Math.round(Number(n) || 0).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
  const DIAS = ['Domingo', 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado'];
  function fecha(f, conHora = true) {
    if (!f) return '';
    const [d, h] = String(f).split(' ');
    const [y, m, dd] = d.split('-');
    return `${dd} ${MESES[Number(m) - 1]} ${y}` + (conHora && h ? ` · ${h}` : '');
  }
  const plural = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;
  const iniciales = (n) => String(n || '').split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0]).join('').toUpperCase();

  const ESTADOS = ['En Diagnóstico', 'En Reparación', 'Listo para Entrega', 'Entregado'];
  const ACTIVOS = ['En Diagnóstico', 'En Reparación'];
  const BADGE_ESTADO = { 'En Diagnóstico': 'b-orange', 'En Reparación': 'b-blue', 'Listo para Entrega': 'b-green', Entregado: 'b-gray' };
  const COLOR_BARRA = { 'En Diagnóstico': 'var(--orange)', 'En Reparación': 'var(--blue)', 'Listo para Entrega': 'var(--teal)' };
  const badgeEstado = (e) => `<span class="badge ${BADGE_ESTADO[e] || 'b-gray'}">${esc(e)}</span>`;
  const ICONO_CATEGORIA = { Filtros: 'disc', Lubricantes: 'filter', Frenos: 'ring', Encendido: 'plug', Fluidos: 'fluid', Motor: 'belt' };
  const iconoRepuesto = (r) => r.categoria === 'Fluidos'
    ? `<span class="item-ico" style="color:var(--purple)">${icon('fluid')}</span>`
    : `<span class="item-ico">${icon(ICONO_CATEGORIA[r.categoria] || 'box')}</span>`;

  function toast(msg, tipo = 'ok') {
    const el = document.createElement('div');
    el.className = 'toast' + (tipo === 'err' ? ' err' : '');
    el.innerHTML = icon(tipo === 'err' ? 'warn' : 'check') + `<span>${esc(msg)}</span>`;
    $('#toasts').appendChild(el);
    setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity .3s'; }, 3200);
    setTimeout(() => el.remove(), 3600);
  }

  /* ───────────── Estado ───────────── */
  const S = { usuario: null, clientes: [], ordenes: [], repuestos: [], movimientos: [], notificaciones: [], filtros: {} };
  const vehiculos = () => S.clientes.flatMap((c) => c.vehiculos.map((v) => ({ ...v, cliente: c })));
  const vehiculo = (placa) => vehiculos().find((v) => v.placa === placa);
  const repuesto = (id) => S.repuestos.find((r) => r.id === id);
  const bajos = () => S.repuestos.filter((r) => r.stock < r.stock_minimo);

  async function cargar() {
    const [clientes, ordenes, repuestos, movimientos, notificaciones] = await Promise.all([
      Api.get('/clientes'), Api.get('/ordenes'), Api.get('/inventario'), Api.get('/inventario/movimientos'), Api.get('/notificaciones'),
    ]);
    Object.assign(S, { clientes, ordenes, repuestos, movimientos, notificaciones });
  }
  async function refrescar() { await cargar(); render(); }

  async function accion(fn, okMsg) {
    try { const r = await fn(); if (okMsg) toast(okMsg); await refrescar(); return r; }
    catch (e) { toast(e.message || 'Ocurrió un error.', 'err'); throw e; }
  }

  /* ───────────── Rutas ───────────── */
  const RUTAS = [
    { id: 'panel', label: 'Panel principal', icon: 'grid', title: 'Resumen del taller', view: vistaPanel },
    { id: 'inventario', label: 'Inventario', icon: 'list', title: 'Inventario', view: vistaInventario },
    { id: 'ordenes', label: 'Órdenes de servicio', icon: 'wrench', title: 'Órdenes de servicio', view: vistaOrdenes },
    { id: 'clientes', label: 'Clientes y vehículos', icon: 'user', title: 'Clientes y vehículos', view: vistaClientes },
    { id: 'notificaciones', label: 'Notificaciones', icon: 'bell', title: 'Notificaciones', view: vistaNotificaciones },
    { id: 'reportes', label: 'Reportes', icon: 'bars', title: 'Reportes', view: vistaReportes },
    { id: 'historial', label: 'Historial por placa', icon: 'clock', title: 'Historial por placa', view: vistaHistorial },
  ];
  const rutaActual = () => {
    const [id, param] = location.hash.replace(/^#\/?/, '').split('/');
    return { ruta: RUTAS.find((r) => r.id === id) || RUTAS[0], param: param ? decodeURIComponent(param) : '' };
  };
  const ir = (id) => { location.hash = '#/' + id; };

  /* ───────────── Layout ───────────── */
  function shell(ruta, contenido) {
    const pendientes = S.notificaciones.filter((n) => !n.leida).length;
    const u = S.usuario || {};
    const nombre = u.nombre || 'Administrador';
    return `
      <aside class="sidebar" id="sidebar">
        <div class="brand">
          <div class="brand-tile">A</div>
          <div><div class="brand-name">AutoGestión</div><div class="brand-sub">CONTROL DE TALLER</div></div>
        </div>
        <div class="menu-label">MENÚ PRINCIPAL</div>
        <nav class="nav">
          ${RUTAS.map((r) => `<a href="#/${r.id}" class="${r.id === ruta.id ? 'active' : ''}">${icon(r.icon)}<span>${r.label}</span></a>`).join('')}
        </nav>
        <div class="sidebar-spacer"></div>
        <div class="guide-card">
          <h4>¿Necesitas una guía rápida?</h4>
          <p>Consulta los pasos básicos para registrar repuestos y gestionar una reparación.</p>
          <button data-act="guia">Ver guía rápida ${icon('arrowUpRight', 9)}</button>
        </div>
        <div class="sidebar-user">
          <div class="avatar">${iniciales(nombre === 'Administrador' ? 'A D' : nombre)}</div>
          <div><b>${esc(nombre)}</b><span>Gestión del taller</span></div>
          ${u.demo ? `<button class="logout" data-act="reiniciar-demo" title="Restaurar datos de demostración">${icon('history', 13)}</button>`
                   : `<button class="logout" data-act="logout" title="Cerrar sesión">${icon('logout', 13)}</button>`}
        </div>
      </aside>
      <div class="main">
        <header class="topbar">
          <button class="icon-btn menu-toggle" data-act="menu" aria-label="Menú">${icon('menu')}</button>
          <div>
            <div class="crumb">AutoGestión / ${esc(ruta.label)}</div>
            <div class="top-title">${esc(ruta.title)}</div>
          </div>
          <div class="top-actions">
            <button class="icon-btn" data-go="notificaciones" title="Notificaciones" aria-label="Notificaciones">${icon('bell')}${pendientes ? '<span class="dot"></span>' : ''}</button>
            <button class="btn btn-primary" data-act="nueva-orden">${icon('plus')}<span class="btn-label">Nueva orden</span></button>
            <div class="top-user">
              <div class="avatar">${iniciales(nombre === 'Administrador' ? 'A D' : nombre)}</div>
              <div><b>${esc(nombre)}</b><span>${esc(u.rol || 'Propietario del taller')}</span></div>
            </div>
          </div>
        </header>
        <main class="content">${contenido}</main>
        <div class="footer-note">AutoGestión · Prototipo académico interactivo · ${Api.modo === 'demo' ? 'Datos de demostración guardados en este navegador.' : 'Datos guardados en el servidor del taller.'}</div>
      </div>`;
  }

  const encabezado = (eyebrow, titulo, sub, acciones = '') => `
    <div class="page-head">
      <div><div class="eyebrow">${eyebrow}</div><h1 class="page-title">${titulo}</h1><p class="page-sub">${sub}</p></div>
      <div class="page-actions">${acciones}</div>
    </div>`;

  const stat = (label, valor, pie, ic, color) => `
    <div class="card stat${ic ? '' : ' compact'}">
      <div class="stat-label">${label}</div>
      ${ic ? `<div class="stat-icon ic-${color}">${icon(ic)}</div>` : ''}
      <div class="stat-value">${valor}</div>
      <div class="stat-foot">${pie}</div>
    </div>`;

  function barras(minimo) {
    const estados = ESTADOS.slice(0, 3);
    const cuenta = estados.map((e) => S.ordenes.filter((o) => o.estado === e).length);
    const max = Math.max(1, ...cuenta);
    return estados.map((e, i) => {
      const w = cuenta[i] ? (cuenta[i] / max) * 100 : minimo;
      return `<div class="bar-row"><div class="bar-top"><b>${e}</b><span>${plural(cuenta[i], 'orden', 'órdenes')}</span></div>
        <div class="bar"><span style="width:${w}%;background:${COLOR_BARRA[e]}"></span></div></div>`;
    }).join('');
  }

  function filaAlerta(r) {
    return `<div class="alert-row">
      <div class="warn-tile">${icon('warn')}</div>
      <div><div class="row-title">${esc(r.nombre)}</div><div class="row-sub">${esc(r.codigo)} · Mínimo ${r.stock_minimo} unidades</div></div>
      <div class="row-qty t-red">${r.stock} uds.</div>
    </div>`;
  }

  function filaMovimiento(m) {
    const entrada = m.cantidad > 0;
    return `<div class="alert-row">
      <div class="mov-tile ${entrada ? 'mov-in' : 'mov-out'}">${icon(entrada ? 'check' : 'arrowUpRight')}</div>
      <div><div class="row-title">${esc(m.repuesto)}</div><div class="row-sub">${esc(m.referencia)} · ${fecha(m.fecha)}</div></div>
      <div class="row-qty ${entrada ? 't-green' : 't-blue'}">${entrada ? '+' : '−'}${Math.abs(m.cantidad)}</div>
    </div>`;
  }

  /* ───────────── Vistas ───────────── */
  function vistaPanel() {
    const activas = S.ordenes.filter((o) => ACTIVOS.includes(o.estado));
    const alertas = bajos();
    const unidades = S.repuestos.reduce((a, r) => a + r.stock, 0);
    return `
      ${encabezado(`${DIAS[new Date().getDay()].toUpperCase()} · CONTROL OPERATIVO`, '¡Hola! Este es tu taller.', 'Este es el resumen de lo que sucede hoy en AutoGestión.',
        `<button class="btn btn-light" data-go="inventario">${icon('db')}Ver inventario</button>
         <button class="btn btn-primary" data-act="registrar-cliente">${icon('plus')}Registrar cliente</button>`)}
      <div class="grid grid-4 mb">
        ${stat('Repuestos registrados', S.repuestos.length, '<b class="t-green">Catálogo</b> activo', 'list', 'blue')}
        ${stat('Unidades en inventario', unidades, 'Existencias de repuestos', 'calc', 'green')}
        ${stat('Órdenes activas', activas.length, 'Vehículos en proceso', 'wrench', 'orange')}
        ${stat('Alertas de stock', alertas.length, alertas.length ? '<b class="t-red">Requieren atención</b>' : 'Todo en orden', 'warn', 'red')}
      </div>
      <div class="grid grid-main mb">
        <div class="card card-pad">
          <div class="card-head">
            <div><h3 class="card-title">Órdenes en seguimiento</h3><p class="card-sub">Vehículos que requieren atención del equipo</p></div>
            <div class="right"><button class="link" data-go="ordenes">Ver todas →</button></div>
          </div>
          ${activas.length ? activas.slice(0, 4).map((o) => {
            const v = vehiculo(o.placa);
            return `<div class="order-item">
              <div class="car-tile">${icon('car')}</div>
              <div style="min-width:0"><div class="order-code">${esc(o.codigo)} <span class="plate">${esc(o.placa)}</span></div>
                <div class="order-meta">${esc(v?.cliente.nombre)} · ${esc(o.diagnostico)}</div></div>
              <div class="order-side">${badgeEstado(o.estado)}<button class="link" data-orden="${o.id}">Ver orden →</button></div>
            </div>`;
          }).join('') : '<div class="empty">No hay órdenes activas en este momento.</div>'}
        </div>
        <div class="card card-pad">
          <div class="card-head">
            <div><h3 class="card-title">Alertas de inventario</h3><p class="card-sub">Repuestos que necesitan revisión</p></div>
            <div class="right"><span class="badge b-red">${plural(alertas.length, 'alerta', 'alertas')}</span></div>
          </div>
          ${alertas.length ? alertas.slice(0, 4).map(filaAlerta).join('') : '<div class="empty">Todas las existencias están sobre el mínimo.</div>'}
          <div class="divider"></div>
          <button class="wide-soft" data-act="revisar-existencias">Revisar existencias →</button>
        </div>
      </div>
      <div class="grid grid-main-2">
        <div class="card card-pad">
          <div class="card-head">
            <div><h3 class="card-title">Actividad del taller</h3><p class="card-sub">Distribución actual de las órdenes</p></div>
            <div class="right"><span class="live">EN VIVO · ${Api.modo === 'demo' ? 'DEMO' : 'TALLER'}</span></div>
          </div>
          ${barras(2)}
        </div>
        <div class="card card-pad">
          <div class="card-head">
            <div><h3 class="card-title">Movimientos recientes</h3><p class="card-sub">Últimos cambios del inventario</p></div>
            <div class="right"><button class="link" data-act="movimientos">Ver movimientos →</button></div>
          </div>
          ${S.movimientos.slice(0, 3).map(filaMovimiento).join('') || '<div class="empty">Sin movimientos registrados.</div>'}
        </div>
      </div>`;
  }

  function vistaInventario() {
    const f = S.filtros.inv || { q: '', estado: '' };
    const q = f.q.toLowerCase();
    const lista = S.repuestos.filter((r) => (!q || `${r.nombre} ${r.codigo} ${r.categoria}`.toLowerCase().includes(q))
      && (!f.estado || (f.estado === 'bajo' ? r.stock < r.stock_minimo : r.stock >= r.stock_minimo)));
    const al = bajos();
    return `
      ${encabezado('CONTROL DE REPUESTOS', 'Inventario', 'Consulta existencias, registra entradas y relaciona cada salida con una orden activa.',
        `<button class="btn btn-light" data-act="entrada">${icon('plus')}Registrar entrada</button>
         <button class="btn btn-primary" data-act="nuevo-repuesto">${icon('plus')}Nuevo repuesto</button>`)}
      <div class="grid grid-4 mb">
        ${stat('Referencias activas', S.repuestos.length, 'Repuestos catalogados', 'list', 'blue')}
        ${stat('Unidades disponibles', S.repuestos.reduce((a, r) => a + r.stock, 0), 'Unidades totales', 'calc', 'green')}
        ${stat('Referencias bajo mínimo', al.length, al.length ? '<b class="t-red">Revisar compras</b>' : 'Sin pendientes', 'warn', 'red')}
        ${stat('Valor estimado', money(S.repuestos.reduce((a, r) => a + r.stock * r.precio, 0)), 'Costo de existencias', 'dollar', 'orange')}
      </div>
      <div class="card card-pad">
        <div class="card-head">
          <div><h3 class="card-title">Catálogo de repuestos</h3><p class="card-sub">Las salidas ligadas a órdenes actualizan el stock automáticamente.</p></div>
          <div class="right"><span class="pill-tag">${icon('bars')}Inventario central</span></div>
        </div>
        <div class="toolbar">
          <label class="search">${icon('search')}<input id="inv-q" placeholder="Buscar por nombre, código o categoría..." value="${esc(f.q)}"></label>
          <select class="select" id="inv-estado">
            <option value="">Todos los estados</option>
            <option value="ok" ${f.estado === 'ok' ? 'selected' : ''}>Disponible</option>
            <option value="bajo" ${f.estado === 'bajo' ? 'selected' : ''}>Stock bajo</option>
          </select>
          <button class="btn btn-light" data-act="csv" style="height:34px">${icon('download')}Exportar CSV</button>
        </div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr><th>Repuesto</th><th>Categoría</th><th>Existencias</th><th>Stock mínimo</th><th>Costo unitario</th><th>Estado</th><th>Acciones</th></tr></thead>
          <tbody>${lista.map((r) => `<tr>
            <td><div class="item-cell">${iconoRepuesto(r)}<div><div class="td-strong">${esc(r.nombre)}</div><div class="td-sub">${esc(r.codigo)} · ${esc(r.ubicacion)}</div></div></div></td>
            <td>${esc(r.categoria)}</td>
            <td class="qty ${r.stock < r.stock_minimo ? 'low' : ''}"><b>${r.stock}</b> uds.</td>
            <td>${r.stock_minimo} uds.</td>
            <td>${money(r.precio)}</td>
            <td>${r.stock < r.stock_minimo ? '<span class="badge b-red">Stock bajo</span>' : '<span class="badge b-green">Disponible</span>'}</td>
            <td><div class="act-group">
              <button class="act plus" title="Registrar entrada" data-entrada="${r.id}">+</button>
              <button class="act" title="Registrar salida" data-salida="${r.id}">−</button>
              <button class="act" title="Ver y editar" data-editar="${r.id}">…</button>
            </div></td></tr>`).join('') || '<tr><td colspan="7"><div class="empty">No hay repuestos que coincidan con la búsqueda.</div></td></tr>'}
          </tbody></table></div>
      </div>`;
  }

  function vistaOrdenes() {
    const f = S.filtros.ord || { q: '', estado: '' };
    const q = f.q.toLowerCase();
    const lista = S.ordenes.filter((o) => {
      const v = vehiculo(o.placa);
      return (!f.estado || o.estado === f.estado)
        && (!q || `${o.codigo} ${o.placa} ${v?.cliente.nombre} ${v?.marca} ${v?.modelo}`.toLowerCase().includes(q));
    });
    return `
      ${encabezado('RECEPCIÓN · DIAGNÓSTICO · REPARACIÓN', 'Órdenes de servicio', 'Registra el diagnóstico, asigna repuestos y actualiza el avance del vehículo.',
        `<button class="btn btn-primary" data-act="nueva-orden">${icon('plus')}Crear orden de servicio</button>`)}
      <div class="toolbar">
        <label class="search">${icon('search')}<input id="ord-q" placeholder="Buscar por placa, cliente u orden..." value="${esc(f.q)}"></label>
        <select class="select" id="ord-estado" style="min-width:155px">
          <option value="">Todos los estados</option>
          ${ESTADOS.map((e) => `<option ${f.estado === e ? 'selected' : ''}>${e}</option>`).join('')}
        </select>
      </div>
      <div class="card card-pad">
        <div class="card-head">
          <div><h3 class="card-title">Seguimiento de vehículos</h3><p class="card-sub">Cada orden está asociada con un cliente y una placa registrada.</p></div>
          <div class="right"><button class="pill-tag" data-act="patio" style="cursor:pointer"><span style="color:#f97316">${icon('bolt')}</span>Flujo rápido para patio</button></div>
        </div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr><th>Orden</th><th>Vehículo / Placa</th><th>Cliente</th><th>Diagnóstico</th><th>Repuestos</th><th>Estado</th><th>Acción</th></tr></thead>
          <tbody>${lista.map((o) => {
            const v = vehiculo(o.placa);
            const reps = o.detalles.map((d) => `${repuesto(d.repuesto_id)?.nombre} × ${d.cantidad}`).join(', ');
            return `<tr>
              <td><div class="td-strong">${esc(o.codigo)}</div><div class="td-sub">${esc(o.fecha_ingreso)}</div></td>
              <td><span class="td-strong">${esc(v ? `${v.marca} ${v.modelo} ${v.anio}` : '')}</span> <span class="plate">${esc(o.placa)}</span></td>
              <td><div>${esc(v?.cliente.nombre)}</div><div class="td-sub">${esc(v?.cliente.telefono)}</div></td>
              <td>${esc(o.diagnostico)}</td>
              <td>${reps ? esc(reps) : '<span style="color:var(--muted)">Sin asignar</span>'}</td>
              <td>${badgeEstado(o.estado)}</td>
              <td><button class="btn btn-soft btn-sm" data-orden="${o.id}">Gestionar →</button></td></tr>`;
          }).join('') || '<tr><td colspan="7"><div class="empty">No hay órdenes que coincidan con la búsqueda.</div></td></tr>'}
          </tbody></table></div>
      </div>`;
  }

  function vistaClientes() {
    const q = (S.filtros.cli || '').toLowerCase();
    const lista = S.clientes.filter((c) => !q || `${c.nombre} ${c.documento} ${c.vehiculos.map((v) => v.placa).join(' ')}`.toLowerCase().includes(q));
    const nVeh = S.clientes.reduce((a, c) => a + c.vehiculos.length, 0);
    const firmas = S.clientes.filter((c) => c.firma).length;
    return `
      ${encabezado('BASE DE CLIENTES', 'Clientes y vehículos', 'Centraliza los datos de contacto, la placa y la autorización del diagnóstico.',
        `<button class="btn btn-primary" data-act="registrar-cliente">${icon('plus')}Registrar cliente y vehículo</button>`)}
      <div class="toolbar mb">
        <label class="search">${icon('search')}<input id="cli-q" placeholder="Buscar por nombre, documento o placa..." value="${esc(S.filtros.cli || '')}"></label>
        <span class="pill-tag">${icon('user')}Datos centralizados</span>
      </div>
      <div class="grid grid-4 mb">
        ${stat('Clientes registrados', S.clientes.length, 'Base de clientes', 'user', 'blue')}
        ${stat('Vehículos vinculados', nVeh, 'Una placa por registro en esta demo', 'car', 'green')}
        ${stat('Firmas capturadas', firmas, 'Autorización de diagnóstico', 'pen', 'orange')}
      </div>
      <div class="card card-pad">
        <div class="card-head"><div><h3 class="card-title">Directorio de clientes</h3><p class="card-sub">Selecciona un cliente para consultar sus datos y servicios.</p></div></div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr><th>Cliente</th><th>Documento</th><th>Contacto</th><th>Vehículo</th><th>Placa</th><th>Firma</th><th>Acción</th></tr></thead>
          <tbody>${lista.map((c) => {
            const v = c.vehiculos[0] || {};
            return `<tr>
              <td><div class="item-cell"><span class="initials">${iniciales(c.nombre)}</span><div><div class="td-strong">${esc(c.nombre)}</div><div class="td-sub">Cliente #${c.id}</div></div></div></td>
              <td>${esc(c.documento)}</td>
              <td><div>${esc(c.telefono)}</div><div class="td-sub">${esc(c.correo)}</div></td>
              <td><div>${esc(`${v.marca || ''} ${v.modelo || ''}`)}</div><div class="td-sub">${esc(v.anio || '')}</div></td>
              <td><span class="plate">${esc(v.placa || '')}</span></td>
              <td>${c.firma ? '<span class="badge b-green">Capturada</span>' : '<span class="badge b-orange">Pendiente</span>'}</td>
              <td><button class="btn btn-soft btn-sm" data-cliente="${c.id}">Ver ficha →</button></td></tr>`;
          }).join('') || '<tr><td colspan="7"><div class="empty">No hay clientes que coincidan con la búsqueda.</div></td></tr>'}
          </tbody></table></div>
      </div>`;
  }

  function vistaNotificaciones() {
    const ns = S.notificaciones;
    const pendientes = ns.filter((n) => !n.leida).length;
    const ordenes = new Set(ns.map((n) => n.orden_id).filter(Boolean)).size;
    return `
      ${encabezado('COMUNICACIÓN CON EL CLIENTE', 'Notificaciones', 'Historial de avisos disparados cuando cambia el estado de una reparación.',
        `<span class="pill-tag">${icon('bell')}Alertas de estado</span>
         <button class="btn btn-light" data-act="leer-todas" ${pendientes ? '' : 'disabled'}>Marcar como leídas</button>`)}
      <div class="grid grid-3 mb">
        ${stat('Total de notificaciones', ns.length, 'Historial de avisos del prototipo')}
        ${stat('Pendientes de lectura', pendientes, 'Marcas de lectura locales')}
        ${stat('Órdenes notificadas', ordenes, 'Órdenes con al menos un aviso')}
      </div>
      <div class="card card-pad">
        <div class="card-head"><div><h3 class="card-title">Centro de notificaciones</h3><p class="card-sub">El prototipo registra el aviso en pantalla. No envía SMS reales.</p></div></div>
        ${ns.map((n) => `
          <div class="notif ${n.leida ? 'read' : ''}">
            <div class="notif-ico">${icon(n.tipo === 'creada' || n.tipo === 'estado' ? 'bell' : 'check')}</div>
            <div class="notif-body">
              <div class="notif-title">${esc(n.titulo)} ${n.leida ? '<span class="badge b-gray">Leída</span>' : '<span class="badge b-blue">Nueva</span>'}</div>
              <div class="notif-msg">${esc(n.mensaje)}</div>
              <div class="notif-meta"><b>Cliente:</b> ${esc(n.cliente)} · <b>Orden:</b> ${esc(n.orden)}</div>
              <div class="notif-date">${fecha(n.fecha)}</div>
            </div>
            <button class="notif-btn" data-leer="${n.id}" ${n.leida ? 'disabled' : ''}>${n.leida ? 'Leída' : 'Marcar leída'}</button>
          </div>`).join('') || '<div class="empty">Aún no hay notificaciones.</div>'}
      </div>`;
  }

  function vistaReportes() {
    const al = bajos();
    const activas = S.ordenes.filter((o) => ACTIVOS.includes(o.estado)).length;
    const faltan = al.reduce((a, r) => a + (r.stock_minimo - r.stock), 0);
    return `
      ${encabezado('INDICADORES DEL NEGOCIO', 'Reportes', 'Lectura rápida de inventario, órdenes y actividad de servicio.',
        `<button class="btn btn-light" data-act="csv">${icon('download')}Exportar inventario CSV</button>`)}
      <div class="grid grid-3 mb">
        ${stat('Valor estimado del inventario', money(S.repuestos.reduce((a, r) => a + r.stock * r.precio, 0)), 'Costo unitario por existencia')}
        ${stat('Órdenes registradas', S.ordenes.length, `${activas} aún activas`)}
        ${stat('Repuestos bajo mínimo', al.length, `${faltan} unidades para alcanzar mínimos`)}
      </div>
      <div class="grid grid-rep">
        <div class="card card-pad">
          <div class="card-head"><div><h3 class="card-title">Órdenes por estado</h3><p class="card-sub">Carga operativa actual</p></div></div>
          ${barras(0)}
        </div>
        <div class="card card-pad">
          <div class="card-head"><div><h3 class="card-title">Inventario que requiere atención</h3><p class="card-sub">Repuestos por debajo del mínimo definido</p></div></div>
          ${al.map((r) => filaAlerta(r).replace(`Mínimo ${r.stock_minimo} unidades`, `mínimo ${r.stock_minimo}`)).join('') || '<div class="empty">Todo el inventario está sobre el mínimo.</div>'}
        </div>
      </div>`;
  }

  function vistaHistorial(param) {
    return `
      ${encabezado('TRAZABILIDAD DEL SERVICIO', 'Historial por placa', 'Consulta las órdenes registradas para conocer el recorrido técnico de cada vehículo.')}
      <div class="card card-pad">
        <form class="toolbar" id="hist-form" style="margin:0">
          <label class="search">${icon('search')}<input id="hist-q" placeholder="Escribe la placa del vehículo..." value="${esc(param)}" autocomplete="off" list="placas"></label>
          <datalist id="placas">${vehiculos().map((v) => `<option value="${esc(v.placa)}">`).join('')}</datalist>
          <button class="btn btn-primary" type="submit" style="height:34px">Consultar</button>
        </form>
        <div id="hist-res"><div class="empty" style="padding:44px 0 26px">Busca una placa para ver sus órdenes de servicio.</div></div>
      </div>`;
  }

  async function consultarHistorial(placa) {
    const box = $('#hist-res');
    if (!placa.trim()) return;
    try {
      const h = await Api.get(`/vehiculos/${encodeURIComponent(placa.trim())}/historial`);
      const v = h.vehiculo, c = h.cliente;
      box.innerHTML = `
        <div class="hist-head">
          <div class="car-tile">${icon('car')}</div>
          <div><div class="order-code">${esc(`${v.marca} ${v.modelo} ${v.anio}`)} <span class="plate">${esc(v.placa)}</span></div>
          <div class="order-meta">Propietario: ${esc(c.nombre)} · ${esc(c.telefono)} · ${plural(h.ordenes.length, 'orden registrada', 'órdenes registradas')}</div></div>
          <div class="order-side"><button class="btn btn-soft btn-sm" data-nueva-orden-placa="${esc(v.placa)}">${icon('plus')}Nueva orden</button></div>
        </div>
        ${h.ordenes.length ? `<div class="timeline">${h.ordenes.map((o) => `
          <div class="tl-item"><div class="tl-card">
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
              <span class="td-strong">${esc(o.codigo)}</span><span class="td-sub" style="margin:0">${fecha(o.fecha_ingreso, false)}</span>
              <span style="margin-left:auto">${badgeEstado(o.estado)}</span>
            </div>
            <div class="row-sub" style="font-size:10px;color:var(--ink-2);margin-top:8px"><b>Diagnóstico:</b> ${esc(o.diagnostico)}</div>
            ${o.tareas ? `<div class="row-sub" style="margin-top:4px">Tareas: ${esc(o.tareas)}</div>` : ''}
            <div class="row-sub" style="margin-top:4px">Repuestos: ${o.detalles.length ? esc(o.detalles.map((d) => `${repuesto(d.repuesto_id)?.nombre} × ${d.cantidad}`).join(', ')) : 'Sin asignar'}</div>
            <div style="margin-top:8px"><button class="link" data-orden="${o.id}">Ver orden →</button></div>
          </div></div>`).join('')}</div>` : '<div class="empty">Este vehículo aún no tiene órdenes de servicio.</div>'}`;
    } catch (e) {
      box.innerHTML = `<div class="empty">${esc(e.message)}</div>`;
    }
  }

  /* ───────────── Modales ───────────── */
  function modal({ titulo, sub = '', cuerpo, pie = '', grande = false, onMount }) {
    cerrarModal();
    const back = document.createElement('div');
    back.className = 'modal-back';
    back.id = 'modal';
    back.innerHTML = `<div class="modal ${grande ? 'lg' : ''}" role="dialog" aria-modal="true">
      <div class="modal-head"><div><h3>${titulo}</h3>${sub ? `<p>${sub}</p>` : ''}</div><button class="modal-close" data-close aria-label="Cerrar">${icon('x', 12)}</button></div>
      <div class="modal-body">${cuerpo}</div>
      ${pie ? `<div class="modal-foot">${pie}</div>` : ''}</div>`;
    back.addEventListener('mousedown', (e) => { if (e.target === back) cerrarModal(); });
    back.addEventListener('click', (e) => { if (e.target.closest('[data-close]')) cerrarModal(); });
    document.body.appendChild(back);
    const primero = back.querySelector('input:not([type=hidden]), select, textarea');
    if (primero && window.innerWidth > 960) setTimeout(() => primero.focus(), 30);
    if (onMount) onMount(back);
    return back;
  }
  function cerrarModal() { $('#modal')?.remove(); }
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') cerrarModal(); });

  function confirmar(titulo, mensaje, textoOk = 'Confirmar') {
    return new Promise((resolve) => {
      const m = modal({ titulo, cuerpo: `<p style="font-size:11.5px;color:var(--ink-2);margin:0;line-height:1.6">${esc(mensaje)}</p>`,
        pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" id="ok">${esc(textoOk)}</button>` });
      $('#ok', m).onclick = () => { cerrarModal(); resolve(true); };
      m.addEventListener('click', (e) => { if (e.target.closest('[data-close]')) resolve(false); });
    });
  }

  const formError = (form, msg) => {
    let box = $('.form-error', form);
    if (!box) { box = document.createElement('div'); box.className = 'form-error'; form.prepend(box); }
    box.textContent = msg;
    box.scrollIntoView({ block: 'nearest' });
  };
  const datosForm = (form) => Object.fromEntries(new FormData(form).entries());

  /* Firma digital: lienzo táctil (mouse, lápiz o dedo). */
  function firmaPad(contenedor) {
    contenedor.innerHTML = `<div class="sig-pad"><canvas></canvas><div class="sig-hint">Firme aquí con el dedo o el mouse</div></div>
      <div style="display:flex;justify-content:flex-end;margin-top:6px"><button type="button" class="link" data-limpiar>Limpiar firma</button></div>`;
    const canvas = $('canvas', contenedor), hint = $('.sig-hint', contenedor);
    const ctx = canvas.getContext('2d');
    let vacio = true, dibujando = false;
    function ajustar() {
      const r = canvas.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
      canvas.width = r.width * dpr; canvas.height = r.height * dpr;
      ctx.scale(dpr, dpr); ctx.lineWidth = 2.2; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = '#0f1b2d';
    }
    requestAnimationFrame(ajustar);
    const pos = (e) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    canvas.addEventListener('pointerdown', (e) => { dibujando = true; canvas.setPointerCapture(e.pointerId); ctx.beginPath(); ctx.moveTo(...pos(e)); });
    canvas.addEventListener('pointermove', (e) => { if (!dibujando) return; ctx.lineTo(...pos(e)); ctx.stroke(); if (vacio) { vacio = false; hint.hidden = true; } });
    canvas.addEventListener('pointerup', () => { dibujando = false; });
    $('[data-limpiar]', contenedor).onclick = () => { ctx.clearRect(0, 0, canvas.width, canvas.height); vacio = true; hint.hidden = false; };
    return { vacio: () => vacio, dataUrl: () => (vacio ? null : canvas.toDataURL('image/png')) };
  }

  function modalNuevaOrden(placaInicial = '') {
    const vs = vehiculos();
    if (!vs.length) { toast('Registre primero un cliente con su vehículo.', 'err'); return; }
    const opciones = S.repuestos.map((r) => `<option value="${r.id}" ${r.stock ? '' : 'disabled'}>${esc(r.nombre)} (${r.stock} uds.)</option>`).join('');
    const linea = () => `<div class="parts-line"><select class="select" name="rep"><option value="">Seleccione un repuesto…</option>${opciones}</select>
      <input class="select" style="min-width:0" type="number" min="1" value="1" name="cant"><button type="button" class="act" data-quitar title="Quitar">${icon('x', 10)}</button></div>`;
    const m = modal({
      titulo: 'Nueva orden de servicio', sub: 'La orden queda vinculada a la placa del vehículo y notifica al cliente.', grande: true,
      cuerpo: `<form id="f-orden" class="form-grid">
        <div class="field"><label>Vehículo (placa) *</label><select name="placa" required>
          <option value="">Seleccione la placa…</option>
          ${vs.map((v) => `<option value="${esc(v.placa)}" ${v.placa === placaInicial ? 'selected' : ''}>${esc(v.placa)} · ${esc(`${v.marca} ${v.modelo}`)} · ${esc(v.cliente.nombre)}</option>`).join('')}
        </select></div>
        <div class="field"><label>Estado inicial</label><select name="estado"><option>En Diagnóstico</option><option>En Reparación</option></select></div>
        <div class="field full"><label>Diagnóstico inicial *</label><textarea name="diagnostico" required placeholder="Ej.: Ruido al frenar; revisar pastillas"></textarea></div>
        <div class="field full"><label>Tareas a realizar</label><input name="tareas" placeholder="Ej.: Cambio de pastillas y rectificación de discos"></div>
        <div class="full"><div class="section-label">Repuestos requeridos</div><p class="card-sub" style="margin:4px 0 10px">Se descuentan del inventario al guardar. Si no hay stock suficiente, la orden no se guarda.</p>
          <div id="lineas"></div><button type="button" class="btn btn-soft btn-sm" data-agregar>${icon('plus')}Agregar repuesto</button></div>
      </form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-orden" type="submit">${icon('check')}Crear orden</button>`,
    });
    const lineas = $('#lineas', m);
    $('[data-agregar]', m).onclick = () => lineas.insertAdjacentHTML('beforeend', linea());
    lineas.addEventListener('click', (e) => { if (e.target.closest('[data-quitar]')) e.target.closest('.parts-line').remove(); });
    $('#f-orden', m).onsubmit = async (e) => {
      e.preventDefault();
      const d = datosForm(e.target);
      d.repuestos = $$('.parts-line', lineas).map((l) => ({ repuesto_id: Number($('[name=rep]', l).value), cantidad: Number($('[name=cant]', l).value) })).filter((x) => x.repuesto_id);
      try {
        const o = await Api.post('/ordenes', d);
        cerrarModal(); toast(`Orden ${o.codigo} creada y cliente notificado.`); await refrescar();
      } catch (err) { formError(e.target, err.message); }
    };
  }

  function modalOrden(id) {
    const o = S.ordenes.find((x) => x.id === id);
    if (!o) return;
    const v = vehiculo(o.placa);
    const idx = ESTADOS.indexOf(o.estado);
    const activa = ACTIVOS.includes(o.estado);
    const total = o.detalles.reduce((a, d) => a + d.subtotal, 0);
    const m = modal({
      titulo: `Orden ${esc(o.codigo)}`, sub: `${esc(v ? `${v.marca} ${v.modelo} ${v.anio}` : '')} · placa ${esc(o.placa)} · ingresó el ${fecha(o.fecha_ingreso, false)}`, grande: true,
      cuerpo: `
        <div class="section-label">Estado de la orden</div>
        <div class="steps">${ESTADOS.map((e, i) => `<button class="step ${i < idx ? 'done' : i === idx ? 'current' : 'next'}" ${i === idx ? 'disabled' : ''} data-estado="${e}">${i < idx ? icon('check', 10) : ''}${e}</button>`).join('')}</div>
        <div class="kv" style="margin-bottom:16px">
          <div><span>Cliente</span><b>${esc(v?.cliente.nombre)}</b></div>
          <div><span>Contacto</span><b>${esc(v?.cliente.telefono)}</b></div>
          <div style="grid-column:1/-1"><span>Diagnóstico</span><b>${esc(o.diagnostico)}</b></div>
          ${o.tareas ? `<div style="grid-column:1/-1"><span>Tareas</span><b>${esc(o.tareas)}</b></div>` : ''}
        </div>
        <div class="section-label">Repuestos consumidos</div>
        <table class="tbl" style="margin:8px 0 12px"><thead><tr><th>Repuesto</th><th>Cantidad</th><th>Subtotal</th><th>Fecha</th></tr></thead><tbody>
          ${o.detalles.map((d) => `<tr><td class="td-strong">${esc(repuesto(d.repuesto_id)?.nombre)}</td><td>${d.cantidad}</td><td>${money(d.subtotal)}</td><td>${fecha(d.fecha)}</td></tr>`).join('')
            || '<tr><td colspan="4"><div class="empty" style="padding:12px 0">Sin repuestos asignados.</div></td></tr>'}
          ${o.detalles.length ? `<tr><td colspan="2" class="td-strong">Total repuestos</td><td class="td-strong">${money(total)}</td><td></td></tr>` : ''}
        </tbody></table>
        ${activa ? `<form id="f-rep" class="parts-line" style="grid-template-columns:1fr 74px auto">
          <select class="select" name="repuesto_id" required><option value="">Asignar repuesto del inventario…</option>
            ${S.repuestos.map((r) => `<option value="${r.id}" ${r.stock ? '' : 'disabled'}>${esc(r.nombre)} (${r.stock} uds.)</option>`).join('')}</select>
          <input class="select" style="min-width:0" type="number" min="1" value="1" name="cantidad">
          <button class="btn btn-soft" style="height:34px" type="submit">${icon('plus')}Asignar</button></form>` : ''}`,
      pie: `<button class="btn btn-light" data-close>Cerrar</button>${o.estado !== 'Entregado' ? `<button class="btn btn-primary" data-estado="${ESTADOS[idx + 1]}">Pasar a ${ESTADOS[idx + 1]} →</button>` : ''}`,
    });
    m.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-estado]');
      if (b && !b.disabled) await cambiarEstado(o, b.dataset.estado, () => modalOrden(id));
    });
    const f = $('#f-rep', m);
    if (f) f.onsubmit = async (e) => {
      e.preventDefault();
      const d = datosForm(f);
      try {
        await Api.post(`/ordenes/${o.id}/repuestos`, { repuesto_id: Number(d.repuesto_id), cantidad: Number(d.cantidad) });
        toast('Repuesto asignado y descontado del inventario.'); await refrescar(); modalOrden(id);
      } catch (err) { formError(m.querySelector('.modal-body'), err.message); }
    };
  }

  async function cambiarEstado(o, estado, despues) {
    try {
      await Api.patch(`/ordenes/${o.id}/estado`, { estado });
    } catch (e) {
      if (e.codigo !== 'requiere_confirmacion') { toast(e.message, 'err'); return; }
      if (!(await confirmar('Cerrar orden sin consumos', '¿Desea cerrar la orden sin consumos de repuestos? El cliente será notificado de que su vehículo está listo.', 'Sí, marcar como listo'))) { despues?.(); return; }
      try { await Api.patch(`/ordenes/${o.id}/estado`, { estado, confirmar_sin_consumos: true }); } catch (e2) { toast(e2.message, 'err'); return; }
    }
    toast(`${o.codigo}: ${estado}. Cliente notificado.`);
    await refrescar();
    despues?.();
  }

  function modalRegistrarCliente() {
    let pad;
    const m = modal({
      titulo: 'Registrar cliente y vehículo', sub: 'Los datos quedan centralizados y el vehículo queda trazable por su placa.', grande: true,
      cuerpo: `<form id="f-cli" class="form-grid">
        <div class="section-label full">Datos del cliente</div>
        <div class="field"><label>Nombre completo *</label><input name="nombre" required placeholder="Ej.: Laura Méndez"></div>
        <div class="field"><label>Documento de identidad *</label><input name="documento" required inputmode="numeric" placeholder="Ej.: 1090456123"></div>
        <div class="field"><label>Teléfono móvil *</label><input name="telefono" required inputmode="tel" placeholder="300 555 0184"><div class="hint">10 dígitos. Aquí llegan los avisos de estado.</div></div>
        <div class="field"><label>Correo electrónico *</label><input name="correo" type="email" required placeholder="cliente@email.com"></div>
        <div class="section-label full">Vehículo</div>
        <div class="field"><label>Placa *</label><input name="placa" required placeholder="ABC-123" style="text-transform:uppercase"></div>
        <div class="field"><label>Marca *</label><input name="marca" required placeholder="Ej.: Chevrolet"></div>
        <div class="field"><label>Modelo *</label><input name="modelo" required placeholder="Ej.: Spark GT"></div>
        <div class="field"><label>Año *</label><input name="anio" type="number" min="1950" max="2030" required placeholder="2020"></div>
        <div class="field"><label>Color</label><input name="color" placeholder="Ej.: Rojo"></div>
        <div class="full"><div class="section-label">Autorización del diagnóstico (firma digital)</div><p class="card-sub" style="margin:4px 0 8px">Opcional: puede capturarse después desde la ficha del cliente.</p><div id="pad"></div></div>
      </form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-cli" type="submit">${icon('check')}Guardar cliente</button>`,
      onMount: (el) => { pad = firmaPad($('#pad', el)); },
    });
    $('#f-cli', m).onsubmit = async (e) => {
      e.preventDefault();
      const d = datosForm(e.target);
      d.firma = pad.dataUrl();
      try {
        const c = await Api.post('/clientes', d);
        cerrarModal(); toast(`Cliente registrado con el código #${c.id}.`); await refrescar();
      } catch (err) { formError(e.target, err.message); }
    };
  }

  async function modalFichaCliente(id) {
    const c = S.clientes.find((x) => x.id === id);
    if (!c) return;
    let pad;
    const ords = S.ordenes.filter((o) => c.vehiculos.some((v) => v.placa === o.placa));
    const m = modal({
      titulo: esc(c.nombre), sub: `Cliente #${c.id} · registrado el ${fecha(c.creado, false)}`, grande: true,
      cuerpo: `
        <div class="kv" style="margin-bottom:16px">
          <div><span>Documento</span><b>${esc(c.documento)}</b></div>
          <div><span>Teléfono</span><b>${esc(c.telefono)}</b></div>
          <div><span>Correo</span><b>${esc(c.correo)}</b></div>
          <div><span>Vehículo</span><b>${c.vehiculos.map((v) => `${esc(`${v.marca} ${v.modelo} ${v.anio}`)} <span class="plate">${esc(v.placa)}</span>`).join('<br>')}</b></div>
        </div>
        <div class="section-label">Autorización del diagnóstico</div>
        <div style="margin:8px 0 16px">${c.firma
          ? `<div class="sig-img"><img src="${esc(c.firma)}" alt="Firma del cliente"></div><div class="td-sub" style="font-size:9px">Firma capturada el ${fecha(c.firma_fecha)}</div>`
          : '<div id="pad"></div>'}</div>
        <div class="section-label">Servicios</div>
        <table class="tbl" style="margin-top:8px"><thead><tr><th>Orden</th><th>Fecha</th><th>Diagnóstico</th><th>Estado</th><th></th></tr></thead><tbody>
          ${ords.map((o) => `<tr><td class="td-strong">${esc(o.codigo)}</td><td>${esc(o.fecha_ingreso)}</td><td>${esc(o.diagnostico)}</td><td>${badgeEstado(o.estado)}</td><td><button class="link" data-orden="${o.id}">Ver →</button></td></tr>`).join('')
            || '<tr><td colspan="5"><div class="empty" style="padding:12px 0">Sin servicios registrados.</div></td></tr>'}
        </tbody></table>`,
      pie: `<button class="btn btn-light" data-close>Cerrar</button>
        <button class="btn btn-soft" data-nueva-orden-placa="${esc(c.vehiculos[0]?.placa || '')}">${icon('plus')}Nueva orden</button>
        ${c.firma ? '' : `<button class="btn btn-primary" id="guardar-firma">${icon('pen')}Guardar firma</button>`}`,
      onMount: (el) => { if (!c.firma) pad = firmaPad($('#pad', el)); },
    });
    const g = $('#guardar-firma', m);
    if (g) g.onclick = async () => {
      if (pad.vacio()) { toast('El cliente debe firmar en el recuadro.', 'err'); return; }
      try { await Api.put(`/clientes/${c.id}/firma`, { firma: pad.dataUrl() }); toast('Firma digital capturada.'); await refrescar(); modalFichaCliente(id); }
      catch (e) { toast(e.message, 'err'); }
    };
  }

  function formRepuesto(r = {}) {
    return `<form id="f-rep" class="form-grid">
      <div class="field"><label>Nombre *</label><input name="nombre" required value="${esc(r.nombre)}" placeholder="Ej.: Filtro de aceite"></div>
      <div class="field"><label>Código *</label><input name="codigo" required value="${esc(r.codigo)}" placeholder="Ej.: FO-101" style="text-transform:uppercase"></div>
      <div class="field"><label>Categoría *</label><input name="categoria" required value="${esc(r.categoria)}" list="cats" placeholder="Ej.: Filtros">
        <datalist id="cats">${[...new Set(S.repuestos.map((x) => x.categoria))].map((c) => `<option value="${esc(c)}">`).join('')}</datalist></div>
      <div class="field"><label>Ubicación *</label><input name="ubicacion" required value="${esc(r.ubicacion)}" placeholder="Ej.: Estante A1"></div>
      ${r.id ? '' : '<div class="field"><label>Existencias iniciales *</label><input name="stock" type="number" min="0" required value="0"></div>'}
      <div class="field"><label>Stock mínimo *</label><input name="stock_minimo" type="number" min="0" required value="${esc(r.stock_minimo ?? 1)}"></div>
      <div class="field"><label>Costo unitario (COP) *</label><input name="precio" type="number" min="0" step="100" required value="${esc(r.precio ?? '')}"></div>
    </form>`;
  }

  function modalNuevoRepuesto() {
    const m = modal({ titulo: 'Nuevo repuesto', sub: 'Agrega una referencia al catálogo del taller.', cuerpo: formRepuesto(),
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-rep" type="submit">${icon('check')}Guardar repuesto</button>` });
    $('#f-rep', m).onsubmit = async (e) => {
      e.preventDefault();
      try { await Api.post('/inventario', datosForm(e.target)); cerrarModal(); toast('Repuesto agregado al catálogo.'); await refrescar(); }
      catch (err) { formError(e.target, err.message); }
    };
  }

  function modalEditarRepuesto(id) {
    const r = repuesto(id);
    const movs = S.movimientos.filter((x) => x.repuesto_id === id).slice(0, 6);
    const m = modal({ titulo: esc(r.nombre), sub: `${esc(r.codigo)} · ${esc(r.ubicacion)} · ${r.stock} uds. en existencia`, grande: true,
      cuerpo: formRepuesto(r) + `<div class="section-label" style="margin-top:18px">Últimos movimientos</div>${movs.map(filaMovimiento).join('') || '<div class="empty">Sin movimientos.</div>'}`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-rep" type="submit">${icon('check')}Guardar cambios</button>` });
    $('#f-rep', m).onsubmit = async (e) => {
      e.preventDefault();
      try { await Api.put(`/inventario/${id}`, datosForm(e.target)); cerrarModal(); toast('Repuesto actualizado.'); await refrescar(); }
      catch (err) { formError(e.target, err.message); }
    };
  }

  function modalMovimientoStock(tipo, id) {
    const entrada = tipo === 'entrada';
    const m = modal({
      titulo: entrada ? 'Registrar entrada' : 'Registrar salida',
      sub: entrada ? 'Suma unidades al inventario (compra o lote recibido).' : 'Descuenta unidades. Para consumos de una reparación, asígnelos desde la orden.',
      cuerpo: `<form id="f-mov" class="form-grid">
        <div class="field full"><label>Repuesto *</label><select name="rid" required>
          <option value="">Seleccione…</option>${S.repuestos.map((r) => `<option value="${r.id}" ${r.id === id ? 'selected' : ''}>${esc(r.nombre)} · ${esc(r.codigo)} (${r.stock} uds.)</option>`).join('')}</select></div>
        <div class="field"><label>Cantidad *</label><input name="cantidad" type="number" min="1" value="${entrada ? 10 : 1}" required></div>
        <div class="field"><label>Referencia</label>${entrada
          ? '<input name="referencia" value="Compra / lote">'
          : `<select name="referencia"><option>Ajuste manual</option>${S.ordenes.filter((o) => ACTIVOS.includes(o.estado)).map((o) => `<option>${esc(o.codigo)}</option>`).join('')}</select>`}</div>
      </form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-mov" type="submit">${icon('check')}Registrar</button>`,
    });
    $('#f-mov', m).onsubmit = async (e) => {
      e.preventDefault();
      const d = datosForm(e.target);
      try {
        const ord = !entrada && S.ordenes.find((o) => o.codigo === d.referencia);
        if (ord) await Api.post(`/ordenes/${ord.id}/repuestos`, { repuesto_id: Number(d.rid), cantidad: Number(d.cantidad) });
        else await Api.post(`/inventario/${d.rid}/${entrada ? 'entradas' : 'salidas'}`, { cantidad: Number(d.cantidad), referencia: d.referencia });
        cerrarModal(); toast(entrada ? 'Entrada registrada.' : 'Salida registrada.'); await refrescar();
      } catch (err) { formError(e.target, err.message); }
    };
  }

  function modalMovimientos() {
    modal({ titulo: 'Movimientos del inventario', sub: 'Entradas por compra y salidas ligadas a órdenes de servicio.',
      cuerpo: S.movimientos.map(filaMovimiento).join('') || '<div class="empty">Sin movimientos registrados.</div>',
      pie: '<button class="btn btn-light" data-close>Cerrar</button>' });
  }

  function modalGuia() {
    modal({ titulo: 'Guía rápida de AutoGestión', sub: 'Los pasos básicos para registrar repuestos y gestionar una reparación.', grande: true,
      cuerpo: `<div class="guide-steps">
        <div class="guide-step"><div><b>Registra al cliente y su vehículo</b><p>En <i>Clientes y vehículos</i> usa “Registrar cliente y vehículo”. Captura documento, teléfono, placa y la firma de autorización del diagnóstico.</p></div></div>
        <div class="guide-step"><div><b>Crea la orden de servicio</b><p>Con “Nueva orden” selecciona la placa, escribe el diagnóstico y las tareas. La orden inicia <i>En Diagnóstico</i> y el cliente recibe un aviso.</p></div></div>
        <div class="guide-step"><div><b>Asigna los repuestos</b><p>Desde “Gestionar” agrega los repuestos usados: el inventario se descuenta solo. Si no hay stock suficiente, el sistema lo bloquea.</p></div></div>
        <div class="guide-step"><div><b>Actualiza el estado</b><p>Diagnóstico → Reparación → Listo para Entrega → Entregado. Cada cambio notifica al cliente. En patio usa el <i>Flujo rápido</i> (máximo 3 toques).</p></div></div>
        <div class="guide-step"><div><b>Controla el inventario</b><p>En <i>Inventario</i> registra entradas, revisa las alertas de stock mínimo y exporta el catálogo a CSV. <i>Reportes</i> resume órdenes y existencias.</p></div></div>
      </div>`,
      pie: '<button class="btn btn-primary" data-close>Entendido</button>' });
  }

  /* Vista de patio móvil: cambiar el estado de una orden en ≤ 3 toques (RNF-02). */
  function modalPatio(seleccion = null) {
    const activas = S.ordenes.filter((o) => o.estado !== 'Entregado');
    const sel = activas.find((o) => o.id === seleccion);
    const m = modal({
      titulo: `<span style="color:#f97316;display:inline-block;vertical-align:-2px">${icon('bolt', 15)}</span> Flujo rápido para patio`, sub: 'Toque el vehículo y luego el nuevo estado. El cliente recibe el aviso automáticamente.',
      cuerpo: `<div class="yard-list">${activas.map((o) => {
          const v = vehiculo(o.placa);
          return `<button class="yard-card ${sel?.id === o.id ? 'sel' : ''}" data-sel="${o.id}">
            <div class="car-tile">${icon('car')}</div>
            <div style="flex:1;min-width:0"><div class="order-code" style="font-size:13px">${esc(o.placa)} <span class="td-sub" style="margin:0;font-size:10px">${esc(o.codigo)}</span></div>
            <div class="order-meta" style="font-size:10.5px">${esc(v ? `${v.marca} ${v.modelo}` : '')} · ${esc(v?.cliente.nombre)}</div></div>${badgeEstado(o.estado)}</button>`;
        }).join('') || '<div class="empty">No hay vehículos en patio.</div>'}</div>
        ${sel ? `<div class="yard-states">${ESTADOS.map((e, i) => {
            const idx = ESTADOS.indexOf(sel.estado);
            return `<button class="yard-state ${i === idx + 1 ? 'go' : ''}" data-yard-estado="${e}" ${i === idx ? 'disabled style="opacity:.45"' : ''}>${e}<small>${i === idx ? 'Estado actual' : i === idx + 1 ? 'Siguiente paso' : ''}</small></button>`;
          }).join('')}</div>` : ''}
        <div class="taps">${sel ? 'Toque 2 de 2: elija el nuevo estado.' : 'Toque 1 de 2: elija el vehículo.'}</div>`,
    });
    m.addEventListener('click', async (e) => {
      const c = e.target.closest('[data-sel]');
      if (c) { modalPatio(Number(c.dataset.sel)); return; }
      const b = e.target.closest('[data-yard-estado]');
      if (b && !b.disabled) await cambiarEstado(sel, b.dataset.yardEstado, () => modalPatio(sel.id));
    });
  }

  /* ───────────── Render y eventos ───────────── */
  function render() {
    const { ruta, param } = rutaActual();
    const scroll = window.scrollY;
    const activo = document.activeElement?.id;
    const cursor = document.activeElement?.selectionStart;
    $('#app').innerHTML = shell(ruta, ruta.view(param));
    document.title = `${ruta.label} · AutoGestión`;
    if (activo && $('#' + activo)) { const el = $('#' + activo); el.focus(); if (cursor != null && el.setSelectionRange) el.setSelectionRange(cursor, cursor); window.scrollTo(0, scroll); }
    if (ruta.id === 'historial' && param) consultarHistorial(param);
  }

  function enlazarEventos() {
    document.addEventListener('click', async (e) => {
      const t = e.target.closest('[data-act],[data-go],[data-orden],[data-cliente],[data-entrada],[data-salida],[data-editar],[data-leer],[data-nueva-orden-placa]');
      if (!t) {
        if (document.body.classList.contains('nav-open') && !e.target.closest('#sidebar')) document.body.classList.remove('nav-open');
        return;
      }
      const d = t.dataset;
      if (d.go) { cerrarModal(); ir(d.go); return; }
      if (d.orden) { modalOrden(Number(d.orden)); return; }
      if (d.cliente) { modalFichaCliente(Number(d.cliente)); return; }
      if (d.entrada) { modalMovimientoStock('entrada', Number(d.entrada)); return; }
      if (d.salida) { modalMovimientoStock('salida', Number(d.salida)); return; }
      if (d.editar) { modalEditarRepuesto(Number(d.editar)); return; }
      if (d.nuevaOrdenPlaca !== undefined) { modalNuevaOrden(d.nuevaOrdenPlaca); return; }
      if (d.leer) { await accion(() => Api.patch(`/notificaciones/${d.leer}/leida`)); return; }
      switch (d.act) {
        case 'menu': document.body.classList.toggle('nav-open'); e.stopPropagation(); break;
        case 'guia': modalGuia(); break;
        case 'nueva-orden': modalNuevaOrden(); break;
        case 'registrar-cliente': modalRegistrarCliente(); break;
        case 'nuevo-repuesto': modalNuevoRepuesto(); break;
        case 'entrada': modalMovimientoStock('entrada'); break;
        case 'movimientos': modalMovimientos(); break;
        case 'patio': modalPatio(); break;
        case 'revisar-existencias': S.filtros.inv = { q: '', estado: 'bajo' }; ir('inventario'); break;
        case 'csv': try { await Api.descargarCsv(); toast('Inventario exportado a CSV.'); } catch (err) { toast(err.message, 'err'); } break;
        case 'leer-todas': await accion(() => Api.post('/notificaciones/marcar-todas'), 'Todas las notificaciones quedaron leídas.'); break;
        case 'logout': Api.cerrarSesion(); location.hash = ''; location.reload(); break;
        case 'reiniciar-demo':
          if (await confirmar('Restaurar demostración', '¿Desea volver a los datos de demostración originales? Se perderán los cambios hechos en este navegador.', 'Restaurar')) {
            DemoBackend.reiniciar(); await refrescar(); toast('Datos de demostración restaurados.');
          }
          break;
        default: break;
      }
    });

    document.addEventListener('input', (e) => {
      const id = e.target.id;
      if (id === 'inv-q') { S.filtros.inv = { ...(S.filtros.inv || { estado: '' }), q: e.target.value }; render(); }
      if (id === 'ord-q') { S.filtros.ord = { ...(S.filtros.ord || { estado: '' }), q: e.target.value }; render(); }
      if (id === 'cli-q') { S.filtros.cli = e.target.value; render(); }
    });
    document.addEventListener('change', (e) => {
      const id = e.target.id;
      if (id === 'inv-estado') { S.filtros.inv = { ...(S.filtros.inv || { q: '' }), estado: e.target.value }; render(); }
      if (id === 'ord-estado') { S.filtros.ord = { ...(S.filtros.ord || { q: '' }), estado: e.target.value }; render(); }
    });
    document.addEventListener('submit', (e) => {
      if (e.target.id === 'hist-form') {
        e.preventDefault();
        const placa = $('#hist-q').value.trim();
        if (placa) location.hash = '#/historial/' + encodeURIComponent(placa);
      }
    });
    window.addEventListener('hashchange', () => {
      document.body.classList.remove('nav-open');
      const { ruta } = rutaActual();
      if (ruta.id !== 'inventario') S.filtros.inv = S.filtros.inv?.estado === 'bajo' && ruta.id !== 'inventario' ? undefined : S.filtros.inv;
      render(); window.scrollTo(0, 0);
    });
  }

  /* ───────────── Inicio de sesión (modo servidor, JWT) ───────────── */
  function vistaLogin() {
    $('#app').innerHTML = `
      <div class="login">
        <div class="login-side">
          <div class="brand" style="padding:0"><div class="brand-tile">A</div><div><div class="brand-name">AutoGestión</div><div class="brand-sub">CONTROL DE TALLER</div></div></div>
          <h1>Gestión integral del taller automotriz</h1>
          <p>Clientes, órdenes de servicio, inventario con descuento automático y avisos al cliente en una sola fuente de información.</p>
          <div class="brand-sub" style="letter-spacing:1px">UNIVERSIDAD DE PAMPLONA · INGENIERÍA DE SOFTWARE II</div>
        </div>
        <div class="login-form-wrap">
          <form class="login-form" id="f-login">
            <img src="img/logo-autogestion.jpg" alt="AutoGestión">
            <h2>Iniciar sesión</h2>
            <p class="page-sub">Ingrese con su cuenta del taller.</p>
            <div class="field"><label>Correo</label><input name="correo" type="email" required autocomplete="username" placeholder="admin@autogestion.com"></div>
            <div class="field"><label>Contraseña</label><input name="clave" type="password" required autocomplete="current-password" placeholder="••••••••"></div>
            <button class="btn btn-primary btn-lg" style="width:100%" type="submit">Ingresar</button>
            <div class="login-demo"><b>Cuentas de demostración</b><br>Propietario: admin@autogestion.com · Admin123*<br>Mecánico: mecanico@autogestion.com · Mecanico123*</div>
          </form>
        </div>
      </div>`;
    $('#f-login').onsubmit = async (e) => {
      e.preventDefault();
      const d = datosForm(e.target);
      try { S.usuario = await Api.login(d.correo, d.clave); await iniciarApp(); }
      catch (err) { formError(e.target, err.message); }
    };
  }

  async function iniciarApp() {
    await cargar();
    render();
  }

  async function arrancar() {
    enlazarEventos();
    await Api.detectar();
    S.usuario = await Api.usuarioActual();
    if (!S.usuario) { vistaLogin(); return; }
    try { await iniciarApp(); }
    catch (e) { $('#app').innerHTML = `<div class="boot">No se pudo cargar AutoGestión: ${esc(e.message)}</div>`; }
  }

  arrancar();
})();
