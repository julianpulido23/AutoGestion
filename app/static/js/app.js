/* AutoGestión · Interfaz web (panel del taller, vista de patio móvil y firma digital). */
(() => {
  'use strict';

  /* ───────────── Utilidades ───────────── */
  const $ = (sel, el = document) => el.querySelector(sel);
  const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const money = (n) => { const v = Math.round(Number(n) || 0); return (v < 0 ? '−$ ' : '$ ') + Math.abs(v).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.'); };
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

  /* ───────────── Aprobación, fotos y calificación ───────────── */
  const ESTRELLAS = (n, max = 5) => `<span class="stars" title="${n} de ${max}">${'★'.repeat(Math.round(n || 0))}<i>${'★'.repeat(max - Math.round(n || 0))}</i></span>`;
  const BADGE_APROB = { Aprobada: 'b-green', Rechazada: 'b-red', Pendiente: 'b-orange' };
  const textoAprob = (a) => ({ Aprobada: 'Cotización aprobada', Rechazada: 'Cotización rechazada' }[a] || 'Esperando aprobación');
  const badgeAprob = (a) => `<span class="badge ${BADGE_APROB[a] || 'b-orange'}">${textoAprob(a)}</span>`;
  const pideAprobacion = (o) => o.total > 0 && !o.numero_factura && o.estado !== 'Entregado';
  function sumarDias(f, dias) {
    if (!f) return '';
    const d = new Date(String(f).slice(0, 10) + 'T12:00:00');
    d.setDate(d.getDate() + Number(dias || 0));
    return d.toISOString().slice(0, 10);
  }
  // Reduce la foto en el navegador (máx. 1280 px, JPEG) para que suba rápido desde el celular.
  function comprimirFoto(archivo, max = 1280, calidad = 0.75) {
    return new Promise((ok, mal) => {
      const lector = new FileReader();
      lector.onerror = () => mal(new Error('No se pudo leer la foto.'));
      lector.onload = () => {
        const img = new Image();
        img.onerror = () => mal(new Error('El archivo no es una imagen válida.'));
        img.onload = () => {
          const k = Math.min(1, max / Math.max(img.width, img.height));
          const c = document.createElement('canvas');
          c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
          c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
          ok(c.toDataURL('image/jpeg', calidad));
        };
        img.src = lector.result;
      };
      lector.readAsDataURL(archivo);
    });
  }
  function verFotoGrande(f) {
    const el = document.createElement('div');
    el.className = 'lightbox';
    el.innerHTML = `<figure><img src="${f.imagen}" alt="Foto ${esc(f.tipo)}"><figcaption><b>${esc(f.tipo)}</b>${f.nota ? ` · ${esc(f.nota)}` : ''} · ${fecha(f.creado)}</figcaption></figure><button aria-label="Cerrar">${icon('x', 16)}</button>`;
    el.onclick = () => el.remove();
    document.body.appendChild(el);
  }
  function galeriaFotos(cont, fotos, alBorrar) {
    if (!fotos.length) { cont.innerHTML = '<div class="empty" style="padding:10px 0">Aún no hay fotos de este vehículo.</div>'; return; }
    cont.innerHTML = `<div class="fotos-grid">${fotos.map((f, i) => `<div class="foto" data-i="${i}">
      <img src="${f.imagen}" alt="Foto ${esc(f.tipo)}" loading="lazy">
      <span class="foto-tag t-${f.tipo === 'Daño' ? 'dano' : f.tipo === 'Trabajo' ? 'trabajo' : 'ingreso'}">${esc(f.tipo)}</span>
      ${f.nota ? `<small>${esc(f.nota)}</small>` : ''}
      ${alBorrar ? `<button type="button" class="foto-borrar" data-borrar="${f.id}" title="Borrar foto" aria-label="Borrar foto">${icon('x', 11)}</button>` : ''}</div>`).join('')}</div>`;
    cont.onclick = async (e) => {
      const b = e.target.closest('[data-borrar]');
      if (b) { e.stopPropagation(); await alBorrar(Number(b.dataset.borrar)); return; }
      const f = e.target.closest('.foto');
      if (f) verFotoGrande(fotos[Number(f.dataset.i)]);
    };
  }

  /* ───────────── Estado ───────────── */
  const S = { usuario: null, clientes: [], ordenes: [], repuestos: [], movimientos: [], notificaciones: [], compras: [], proveedores: [], canales: {}, citas: [], solicitudes: [], mecanicos: [], panelMec: null, recordatorios: null, filtros: {} };
  const vehiculos = () => S.clientes.flatMap((c) => c.vehiculos.map((v) => ({ ...v, cliente: c })));
  const vehiculo = (placa) => vehiculos().find((v) => v.placa === placa);
  const repuesto = (id) => S.repuestos.find((r) => r.id === id);
  const bajos = () => S.repuestos.filter((r) => r.stock < r.stock_minimo);

  async function cargar() {
    const [clientes, ordenes, repuestos, movimientos, notificaciones, compras, proveedores, canales, citas, solicitudes] = await Promise.all([
      Api.get('/clientes'), Api.get('/ordenes'), Api.get('/inventario'), Api.get('/inventario/movimientos'), Api.get('/notificaciones'),
      Api.get('/compras'), Api.get('/proveedores'), Api.get('/notificaciones/canales').catch(() => ({})),
      Api.get('/citas').catch(() => []), Api.get('/solicitudes').catch(() => []),
    ]);
    const [mecanicos, panelMec, recordatorios] = await Promise.all([
      Api.get('/mecanicos').catch(() => []), Api.get('/mecanicos/panel').catch(() => null), Api.get('/recordatorios').catch(() => null),
    ]);
    Object.assign(S, { clientes, ordenes, repuestos, movimientos, notificaciones, compras, proveedores, canales, citas, solicitudes, mecanicos, panelMec, recordatorios });
    S.ordenes.forEach((o) => { o.aprobacion = o.aprobacion || 'Pendiente'; });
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
    { id: 'compras', label: 'Compras de stock', icon: 'cart', title: 'Compras de stock', view: vistaCompras },
    { id: 'ordenes', label: 'Órdenes de servicio', icon: 'wrench', title: 'Órdenes de servicio', view: vistaOrdenes },
    { id: 'mecanicos', label: 'Mecánicos', icon: 'user', title: 'Mecánicos del taller', view: vistaMecanicos },
    { id: 'citas', label: 'Citas', icon: 'calendar', title: 'Citas y cotizaciones', view: vistaCitas },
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
          <div class="brand-tile"><img src="img/logo-icono.png" alt="AutoGestión"></div>
          <div><div class="brand-name">AutoGestión</div><div class="brand-sub">CONTROL DE TALLER</div></div>
        </div>
        <div class="menu-label">MENÚ PRINCIPAL</div>
        <nav class="nav">
          ${RUTAS.map((r) => { const n = r.id === 'citas' ? S.citas.filter((c) => c.estado === 'Pendiente').length + S.solicitudes.filter((x) => x.estado === 'Pendiente').length : 0;
            return `<a href="#/${r.id}" class="${r.id === ruta.id ? 'active' : ''}">${icon(r.icon)}<span>${r.label}</span>${n ? `<em class="nav-count">${n}</em>` : ''}</a>`; }).join('')}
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
        <main class="content">${Api.salud?.aviso ? `<div class="db-warn">${icon('warn')}<span><b>Atención:</b> ${esc(Api.salud.aviso)}</span></div>` : ''}${contenido}</main>
        <div class="footer-note">AutoGestión · ${Api.modo === 'demo' ? 'Datos de demostración guardados en este navegador.' : 'Datos guardados en el servidor del taller.'}</div>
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
          <button class="btn btn-light" data-act="pdf-inventario" style="height:34px">${icon('pdf')}Reporte PDF</button>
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
              <td>${badgeEstado(o.estado)}${pideAprobacion(o) || o.aprobacion !== 'Pendiente' ? `<div style="margin-top:4px">${badgeAprob(o.aprobacion)}</div>` : ''}${o.mecanico_id ? `<div class="td-sub">${icon('wrench', 10)} ${esc(S.mecanicos.find((m) => m.id === o.mecanico_id)?.nombre || '')}</div>` : ''}</td>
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
          <thead><tr><th>Cliente</th><th>Documento</th><th>Contacto</th><th>Vehículo</th><th>Placa</th><th>Órdenes</th><th>Firma</th><th>Acción</th></tr></thead>
          <tbody>${lista.map((c) => {
            const v = c.vehiculos[0] || {};
            return `<tr>
              <td><div class="item-cell"><span class="initials">${iniciales(c.nombre)}</span><div><div class="td-strong">${esc(c.nombre)}</div><div class="td-sub">Cliente #${c.id}</div></div></div></td>
              <td>${esc(c.documento)}</td>
              <td><div>${esc(c.telefono)}</div><div class="td-sub">${esc(c.correo)}</div></td>
              <td><div>${esc(`${v.marca || ''} ${v.modelo || ''}`)}</div><div class="td-sub">${esc(v.anio || '')}</div></td>
              <td><span class="plate">${esc(v.placa || '')}</span></td>
              <td>${(c.ordenes || []).length ? `<button class="link" data-orden="${c.ordenes[0].id}">${esc(c.ordenes[0].codigo)}</button> ${badgeEstado(c.ordenes[0].estado)}<div class="td-sub">${plural(c.ordenes.length, 'orden', 'órdenes')} · ${money(c.ordenes.reduce((a, x) => a + x.total, 0))}</div>` : '<span style="color:var(--muted)">Sin órdenes</span>'}</td>
              <td>${c.firma ? '<span class="badge b-green">Capturada</span>' : '<span class="badge b-orange">Pendiente</span>'}</td>
              <td><div class="act-group" style="gap:6px"><button class="btn btn-soft btn-sm" data-cliente="${c.id}">Ver ficha →</button>
                <button class="act plus" title="Nueva orden para ${esc(c.nombre)}" data-nueva-orden-placa="${esc(v.placa || '')}">+</button></div></td></tr>`;
          }).join('') || '<tr><td colspan="8"><div class="empty">No hay clientes que coincidan con la búsqueda.</div></td></tr>'}
          </tbody></table></div>
      </div>`;
  }

  const telIntl = (t) => { const d = String(t || '').replace(/\D/g, ''); return d.length === 10 ? '57' + d : d; };
  const ETIQUETA_CANAL = { whatsapp: 'WhatsApp', sms: 'SMS', correo: 'Correo' };
  function enlacesAviso(n) {
    const texto = `Hola ${n.cliente || ''}, le escribimos de ${TALLER.nombre}. ${n.mensaje} (Orden ${n.orden || ''})`;
    return `<div class="notif-send">
      <a class="send-btn wa" target="_blank" rel="noopener" href="https://wa.me/${telIntl(n.telefono)}?text=${encodeURIComponent(texto)}">${icon('whatsapp')}WhatsApp</a>
      <a class="send-btn" href="mailto:${esc(n.correo || '')}?subject=${encodeURIComponent(`${TALLER.nombre} · ${n.titulo}`)}&body=${encodeURIComponent(texto)}">${icon('mail')}Correo</a>
      <a class="send-btn" href="sms:+${telIntl(n.telefono)}?body=${encodeURIComponent(texto)}">${icon('sms')}SMS</a>
      ${Object.entries(n.entregas || {}).filter(([, v]) => v !== 'no configurado').map(([k, v]) => `<span class="deliv ${v === 'enviado' ? 'ok' : v === 'error' ? 'bad' : ''}">${ETIQUETA_CANAL[k] || k}: ${esc(v)}</span>`).join('')}
    </div>`;
  }

  function vistaNotificaciones() {
    const ns = S.notificaciones;
    const pendientes = ns.filter((n) => !n.leida).length;
    const ordenes = new Set(ns.map((n) => n.orden_id).filter(Boolean)).size;
    const activos = Object.entries(S.canales || {}).filter(([, on]) => on).map(([k]) => ETIQUETA_CANAL[k] || k);
    return `
      ${encabezado('COMUNICACIÓN CON EL CLIENTE', 'Notificaciones', 'Historial de avisos disparados cuando cambia el estado de una reparación.',
        `<span class="pill-tag">${icon('bell')}Alertas de estado</span>
         <button class="btn btn-light" data-act="leer-todas" ${pendientes ? '' : 'disabled'}>Marcar como leídas</button>`)}
      <div class="grid grid-3 mb">
        ${stat('Total de notificaciones', ns.length, 'Historial de avisos del taller')}
        ${stat('Pendientes de lectura', pendientes, 'Marcas de lectura locales')}
        ${stat('Órdenes notificadas', ordenes, 'Órdenes con al menos un aviso')}
      </div>
      <div class="card card-pad">
        <div class="card-head">
          <div><h3 class="card-title">Centro de notificaciones</h3><p class="card-sub">${activos.length
            ? `Cada cambio de estado se envía solo al cliente por ${activos.join(', ')}. También puede reenviarlo con un toque.`
            : 'Cada aviso queda aquí. Envíelo al cliente con un toque por WhatsApp, correo o SMS.'}</p></div>
          <div class="right"><span class="pill-tag">${icon('send')}${activos.length ? 'Envío automático activo' : 'Envío con un toque'}</span></div>
        </div>
        ${ns.map((n) => `
          <div class="notif ${n.leida ? 'read' : ''}">
            <div class="notif-ico">${icon(n.tipo === 'creada' || n.tipo === 'estado' ? 'bell' : 'check')}</div>
            <div class="notif-body">
              <div class="notif-title">${esc(n.titulo)} ${n.leida ? '<span class="badge b-gray">Leída</span>' : '<span class="badge b-blue">Nueva</span>'}</div>
              <div class="notif-msg">${esc(n.mensaje)}</div>
              <div class="notif-meta"><b>Cliente:</b> ${esc(n.cliente)} · <b>Orden:</b> ${esc(n.orden)}</div>
              <div class="notif-date">${fecha(n.fecha)}</div>
              ${n.cliente ? enlacesAviso(n) : ''}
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
        `<button class="btn btn-light" data-act="csv">${icon('download')}Exportar inventario CSV</button>
         <button class="btn btn-primary" data-act="pdf-reporte">${icon('pdf')}Reporte PDF</button>`)}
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
      </div>
      ${seccionMes()}`;
  }

  function seccionMes() {
    const d = datosMes(S.filtros.mes);
    return `
      <div class="card card-pad" style="margin-top:16px">
        <div class="card-head">
          <div><h3 class="card-title">Ganancias e inversión del mes</h3><p class="card-sub">Ingresos por facturas de órdenes frente a lo invertido en compras de stock.</p></div>
          <div class="right"><select class="select" id="rep-mes" style="min-width:150px">${d.meses.map((m) => `<option value="${m}" ${m === d.mes ? 'selected' : ''}>${nombreMes(m)}</option>`).join('')}</select></div>
        </div>
        <div class="grid grid-3 mb">
          <div class="money-card"><span>Ingresos del mes</span><b>${money(d.ingresos)}</b><small>${plural(d.facturas.length, 'factura', 'facturas')} · servicios ${money(d.servicios)} · repuestos ${money(d.repuestos)}</small></div>
          <div class="money-card"><span>Invertido en compras</span><b>${money(d.invertido)}</b><small>${plural(d.compras.length, 'compra', 'compras')} de stock</small></div>
          <div class="money-card ${d.ganancia >= 0 ? 'pos' : 'neg'}"><span>Ganancia del mes</span><b>${money(d.ganancia)}</b><small>Ingresos menos compras</small></div>
        </div>
        <div class="grid grid-rep" style="grid-template-columns:1fr 1fr">
          <div><div class="section-label">Facturas del mes</div>
            ${d.facturas.map((o) => `<div class="alert-row"><div class="mov-tile mov-in">${icon('invoice')}</div><div><div class="row-title">${esc(o.numero_factura)} · ${esc(o.codigo)}</div><div class="row-sub">${esc(vehiculo(o.placa)?.cliente.nombre)} · ${fecha(o.fecha_factura)}</div></div><div class="row-qty t-green">${money(o.total)}</div></div>`).join('') || '<div class="empty">No hubo facturas este mes.</div>'}</div>
          <div><div class="section-label">Compras del mes</div>
            ${d.compras.map((c) => `<div class="alert-row"><div class="mov-tile mov-out">${icon('cart')}</div><div><div class="row-title">${esc(c.numero)} · ${esc(c.proveedor)}</div><div class="row-sub">${esc(c.items.map((i) => `${i.repuesto} × ${i.cantidad}`).join(', '))} · ${fecha(c.fecha, false)}</div></div><div class="row-qty t-red">${money(c.total)}</div></div>`).join('') || '<div class="empty">No hubo compras este mes.</div>'}</div>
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
  /* En el celular cada fila de tabla se muestra como una tarjeta: cada celda lleva el nombre de su columna. */
  function etiquetarTablas() {
    document.querySelectorAll('table.tbl').forEach((t) => {
      const ths = [...t.querySelectorAll('thead th')].map((th) => th.textContent.trim());
      t.classList.add('tbl-movil');
      t.querySelectorAll('tbody td:not([data-label])').forEach((td) => {
        td.dataset.label = td.hasAttribute('colspan') ? '' : (ths[td.cellIndex] || '');
      });
    });
  }
  new MutationObserver(etiquetarTablas).observe(document.body, { childList: true, subtree: true });

  function modal({ titulo, sub = '', cuerpo, pie = '', grande = false, xl = false, onMount }) {
    cerrarModal();
    const back = document.createElement('div');
    back.className = 'modal-back';
    back.id = 'modal';
    back.innerHTML = `<div class="modal ${grande ? 'lg' : ''} ${xl ? 'xl' : ''}" role="dialog" aria-modal="true">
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
    const opciones = S.repuestos.map((r) => `<option value="${r.id}" ${r.stock ? '' : 'disabled'}>${esc(r.nombre)} (${r.stock} uds. · ${money(r.precio_venta)})</option>`).join('');
    const linea = () => `<div class="parts-line"><select class="select" name="rep"><option value="">Seleccione un repuesto…</option>${opciones}</select>
      <input class="select" style="min-width:0" type="number" min="1" value="1" name="cant"><button type="button" class="act" data-quitar title="Quitar">${icon('x', 10)}</button></div>`;
    const lineaSrv = () => `<div class="parts-line srv-line"><input class="select" name="sdesc" placeholder="Ej.: Mano de obra cambio de pastillas">
      <input class="select" style="min-width:0" type="number" min="0" step="1000" name="sval" placeholder="Valor"><button type="button" class="act" data-quitar title="Quitar">${icon('x', 10)}</button></div>`;
    let modo = placaInicial ? 'registrado' : 'nuevo';
    const m = modal({
      titulo: 'Nueva orden de servicio', sub: 'Llega el carro, se registra todo de una vez y se notifica al cliente.', grande: true,
      cuerpo: `<form id="f-orden" class="form-grid">
        <div class="full"><div class="seg" id="seg-cli">
          <button type="button" data-modo="nuevo" class="${modo === 'nuevo' ? 'on' : ''}">${icon('plus')}Cliente nuevo</button>
          <button type="button" data-modo="registrado" class="${modo === 'registrado' ? 'on' : ''}" ${vs.length ? '' : 'disabled'}>${icon('user')}Cliente ya registrado</button></div></div>
        <div class="form-grid full" id="cli-nuevo" style="gap:inherit" ${modo === 'nuevo' ? '' : 'hidden'}>
          <div class="field"><label>Nombre del cliente *</label><input name="c_nombre" placeholder="Ej.: Laura Méndez"></div>
          <div class="field"><label>Cédula *</label><input name="c_documento" inputmode="numeric" maxlength="13" placeholder="Ej.: 1090456123"></div>
          <div class="field"><label>Celular *</label><input name="c_telefono" inputmode="tel" maxlength="16" placeholder="300 555 0184"><div class="hint">10 dígitos, empieza por 3. Aquí llegan WhatsApp y SMS.</div></div>
          <div class="field"><label>Correo *</label><input name="c_correo" type="email" placeholder="cliente@email.com"></div>
          <div class="field"><label>Placa *</label><input name="c_placa" placeholder="ABC-123" style="text-transform:uppercase"></div>
          <div class="field"><label>Marca *</label><input name="c_marca" placeholder="Ej.: Chevrolet"></div>
          <div class="field"><label>Modelo *</label><input name="c_modelo" placeholder="Ej.: Spark GT"></div>
          <div class="field"><label>Año *</label><input name="c_anio" type="number" min="1950" max="2030" placeholder="2020"></div>
        </div>
        <div class="field full" id="cli-reg" ${modo === 'registrado' ? '' : 'hidden'}><label>Vehículo (placa) *</label><select name="placa">
          <option value="">Seleccione la placa o el cliente…</option>
          ${vs.map((v) => `<option value="${esc(v.placa)}" ${v.placa === placaInicial ? 'selected' : ''}>${esc(v.placa)} · ${esc(`${v.marca} ${v.modelo}`)} · ${esc(v.cliente.nombre)}</option>`).join('')}
        </select><div class="cli-card" id="cli-card"></div></div>
        <div class="field"><label>Estado inicial</label><select name="estado"><option>En Diagnóstico</option><option>En Reparación</option></select></div>
        <div class="field"></div>
        <div class="field full"><label>Diagnóstico inicial *</label><textarea name="diagnostico" required placeholder="Ej.: Ruido al frenar; revisar pastillas"></textarea></div>
        <div class="field full"><label>Tareas a realizar</label><input name="tareas" placeholder="Ej.: Cambio de pastillas y rectificación de discos"></div>
        <div class="full"><div class="section-label">Mano de obra y servicios</div><p class="card-sub" style="margin:4px 0 10px">Lo que se le cobra al cliente por el trabajo. Sale en la cotización y en la factura.</p>
          <div id="lineas-srv"></div><button type="button" class="btn btn-soft btn-sm" data-agregar-srv>${icon('plus')}Agregar servicio</button></div>
        <div class="full"><div class="section-label">Repuestos requeridos</div><p class="card-sub" style="margin:4px 0 10px">Se descuentan del inventario al guardar. Si no hay stock suficiente, la orden no se guarda.</p>
          <div id="lineas"></div><button type="button" class="btn btn-soft btn-sm" data-agregar>${icon('plus')}Agregar repuesto</button></div>
      </form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-orden" type="submit">${icon('check')}Crear orden</button>`,
    });
    const lineas = $('#lineas', m), lineasSrv = $('#lineas-srv', m);
    const tarjeta = () => {
      const v = vehiculo($('[name=placa]', m).value);
      const n = v ? S.ordenes.filter((o) => o.placa === v.placa).length : 0;
      $('#cli-card', m).innerHTML = v ? `<span class="initials">${iniciales(v.cliente.nombre)}</span><div><b>${esc(v.cliente.nombre)}</b><span>${esc(v.cliente.telefono)} · ${esc(v.cliente.correo)} · ${plural(n, 'orden previa', 'órdenes previas')}</span></div>` : '';
    };
    tarjeta();
    $('[name=placa]', m).onchange = tarjeta;
    lineasSrv.insertAdjacentHTML('beforeend', lineaSrv());
    $('[data-agregar]', m).onclick = () => lineas.insertAdjacentHTML('beforeend', linea());
    $('[data-agregar-srv]', m).onclick = () => lineasSrv.insertAdjacentHTML('beforeend', lineaSrv());
    m.addEventListener('click', (e) => { if (e.target.closest('[data-quitar]')) e.target.closest('.parts-line').remove(); });
    $('#seg-cli', m).addEventListener('click', (e) => {
      const b = e.target.closest('[data-modo]'); if (!b || b.disabled) return;
      modo = b.dataset.modo;
      $$('#seg-cli button', m).forEach((x) => x.classList.toggle('on', x === b));
      $('#cli-nuevo', m).hidden = modo !== 'nuevo'; $('#cli-reg', m).hidden = modo !== 'registrado';
    });
    $('#f-orden', m).onsubmit = async (e) => {
      e.preventDefault();
      const d = datosForm(e.target);
      const body = { estado: d.estado, diagnostico: d.diagnostico, tareas: d.tareas };
      if (modo === 'nuevo') {
        const malo = Validar.revisar(d, { c_nombre: 'nombre', c_documento: 'cedula', c_telefono: 'celular', c_correo: 'correo' });
        if (malo) { formError(e.target, malo); return; }
        body.cliente_nuevo = { nombre: d.c_nombre, documento: d.c_documento, telefono: d.c_telefono, correo: d.c_correo, placa: d.c_placa, marca: d.c_marca, modelo: d.c_modelo, anio: d.c_anio };
      } else {
        if (!d.placa) { formError(e.target, 'Seleccione el vehículo del cliente.'); return; }
        body.placa = d.placa;
      }
      body.repuestos = $$('.parts-line:not(.srv-line)', lineas).map((l) => ({ repuesto_id: Number($('[name=rep]', l).value), cantidad: Number($('[name=cant]', l).value) })).filter((x) => x.repuesto_id);
      body.servicios = $$('.srv-line', lineasSrv).map((l) => ({ descripcion: $('[name=sdesc]', l).value.trim(), valor: Number($('[name=sval]', l).value) || 0 })).filter((x) => x.descripcion);
      try {
        const o = await Api.post('/ordenes', body);
        cerrarModal(); toast(`Orden ${o.codigo} creada y cliente notificado.`); await refrescar(); modalOrden(o.id);
      } catch (err) { formError(e.target, err.message); }
    };
  }

  function modalOrden(id) {
    const o = S.ordenes.find((x) => x.id === id);
    if (!o) return;
    const v = vehiculo(o.placa);
    const idx = ESTADOS.indexOf(o.estado);
    const activa = ACTIVOS.includes(o.estado);
    const facturada = !!o.numero_factura;
    const m = modal({
      titulo: `Orden ${esc(o.codigo)}${facturada ? ` <span class="badge b-green" style="vertical-align:3px">Facturada ${esc(o.numero_factura)}</span>` : ''}`,
      sub: `${esc(v ? `${v.marca} ${v.modelo} ${v.anio}` : '')} · placa ${esc(o.placa)} · ingresó el ${fecha(o.fecha_ingreso, false)}`, grande: true,
      cuerpo: `
        <div class="section-label">Estado de la orden</div>
        <div class="steps">${ESTADOS.map((e, i) => `<button class="step ${i < idx ? 'done' : i === idx ? 'current' : 'next'}" ${i === idx ? 'disabled' : ''} data-estado="${e}">${i < idx ? icon('check', 10) : ''}${e}</button>`).join('')}</div>
        <div class="kv" style="margin-bottom:16px">
          <div><span>Cliente</span><b>${esc(v?.cliente.nombre)}</b></div>
          <div><span>Contacto</span><b>${esc(v?.cliente.telefono)}</b></div>
          <div style="grid-column:1/-1"><span>Diagnóstico</span><b>${esc(o.diagnostico)}</b></div>
          ${o.tareas ? `<div style="grid-column:1/-1"><span>Tareas</span><b>${esc(o.tareas)}</b></div>` : ''}
          <div><span>Mecánico asignado</span><select class="select" id="sel-mecanico" style="margin-top:4px;width:100%">
            <option value="">Sin asignar</option>${S.mecanicos.map((mc) => `<option value="${mc.id}" ${mc.id === o.mecanico_id ? 'selected' : ''}>${esc(mc.nombre)}</option>`).join('')}</select>
            ${S.mecanicos.length ? '' : '<small class="td-sub">Agregue mecánicos en la sección “Mecánicos”.</small>'}</div>
          <div><span>Respuesta del cliente</span><b>${o.total > 0 || o.aprobacion !== 'Pendiente' ? badgeAprob(o.aprobacion) : '<span class="td-sub">Se pide cuando la orden tenga valor</span>'}</b>
            ${o.aprobacion_nota ? `<small class="td-sub">“${esc(o.aprobacion_nota)}”</small>` : ''}${o.aprobacion_fecha ? `<small class="td-sub"> ${fecha(o.aprobacion_fecha)}</small>` : ''}</div>
          ${o.calificacion ? `<div style="grid-column:1/-1"><span>Calificación del cliente</span><b>${ESTRELLAS(o.calificacion)}${o.comentario ? ` <span class="td-sub">“${esc(o.comentario)}”</span>` : ''}</b></div>` : ''}
        </div>
        <div class="section-label">Mano de obra y servicios</div>
        <table class="tbl" style="margin:8px 0 12px"><thead><tr><th>Servicio</th><th>Valor</th><th>Fecha</th>${facturada ? '' : '<th></th>'}</tr></thead><tbody>
          ${o.servicios.map((x) => `<tr><td class="td-strong">${esc(x.descripcion)}</td><td>${money(x.valor)}</td><td>${fecha(x.fecha)}</td>${facturada ? '' : `<td class="td-quitar"><button type="button" class="btn-quitar" data-quitar-srv="${x.id}" title="Quitar de la orden" aria-label="Quitar ${esc(x.descripcion)}">${icon('x', 12)}Quitar</button></td>`}</tr>`).join('')
            || '<tr><td colspan="4"><div class="empty" style="padding:12px 0">Sin servicios registrados.</div></td></tr>'}
        </tbody></table>
        ${facturada ? '' : `<form id="f-srv" class="parts-line" style="grid-template-columns:1fr 110px auto">
          <input class="select" name="descripcion" required placeholder="Agregar servicio o mano de obra…">
          <input class="select" style="min-width:0" type="number" min="0" step="1000" name="valor" required placeholder="Valor">
          <button class="btn btn-soft" style="height:34px" type="submit">${icon('plus')}Agregar</button></form>`}
        <div class="section-label" style="margin-top:14px">Repuestos consumidos</div>
        <table class="tbl" style="margin:8px 0 12px"><thead><tr><th>Repuesto</th><th>Cantidad</th><th>Subtotal</th><th>Fecha</th>${facturada ? '' : '<th></th>'}</tr></thead><tbody>
          ${o.detalles.map((d) => `<tr><td class="td-strong">${esc(repuesto(d.repuesto_id)?.nombre)}</td><td>${d.cantidad}</td><td>${money(d.subtotal)}</td><td>${fecha(d.fecha)}</td>${facturada ? '' : `<td class="td-quitar"><button type="button" class="btn-quitar" data-quitar-rep="${d.id}" title="Quitar de la orden" aria-label="Quitar ${esc(repuesto(d.repuesto_id)?.nombre)}">${icon('x', 12)}Quitar</button></td>`}</tr>`).join('')
            || '<tr><td colspan="5"><div class="empty" style="padding:12px 0">Sin repuestos asignados.</div></td></tr>'}
        </tbody></table>
        ${activa && !facturada ? `<form id="f-rep" class="parts-line" style="grid-template-columns:1fr 74px auto">
          <select class="select" name="repuesto_id" required><option value="">Asignar repuesto del inventario…</option>
            ${S.repuestos.map((r) => `<option value="${r.id}" ${r.stock ? '' : 'disabled'}>${esc(r.nombre)} (${r.stock} uds. · ${money(r.precio_venta)})</option>`).join('')}</select>
          <input class="select" style="min-width:0" type="number" min="1" value="1" name="cantidad">
          <button class="btn btn-soft" style="height:34px" type="submit">${icon('plus')}Asignar</button></form>` : ''}
        <div class="order-totals">
          <div><span>Servicios</span><b>${money(o.total_servicios)}</b></div>
          <div><span>Repuestos</span><b>${money(o.total_repuestos)}</b></div>
          <div class="grand"><span>Total</span><b>${money(o.total)}</b></div>
        </div>
        <div class="section-label" style="margin-top:16px">Fotos del vehículo <span class="td-sub">· el cliente las ve en su cuenta</span></div>
        <div id="fotos-orden"><div class="empty" style="padding:10px 0">Cargando fotos…</div></div>
        <form id="f-foto" class="parts-line foto-form">
          <select class="select" name="tipo"><option value="Ingreso">Al recibirlo</option><option value="Daño">Daño encontrado</option><option value="Trabajo">Trabajo hecho</option></select>
          <input class="select" name="nota" maxlength="200" placeholder="Nota (opcional): ej. rayón puerta trasera">
          <label class="btn btn-soft" style="height:34px;cursor:pointer">${icon('plus')}Subir fotos<input type="file" id="in-foto" accept="image/*" capture="environment" multiple hidden></label>
        </form>
        <details class="historial-estados" id="hist-orden"><summary>${icon('history', 12)} Historial de estados</summary><div class="hist-body"><div class="empty" style="padding:8px 0">Cargando…</div></div></details>
        <div class="doc-actions">
          <button class="btn btn-light btn-sm" id="b-cot">${icon('pdf')}Cotización PDF</button>
          ${facturada ? `<button class="btn btn-light btn-sm" id="b-fac">${icon('invoice')}Factura ${esc(o.numero_factura)} PDF</button>`
                      : `<button class="btn btn-light btn-sm" id="b-facturar">${icon('invoice')}Generar factura</button>`}
        </div>`,
      pie: `<button class="btn btn-light" data-close>Cerrar</button>${o.estado !== 'Entregado' ? `<button class="btn btn-primary" data-estado="${ESTADOS[idx + 1]}">Pasar a ${ESTADOS[idx + 1]} →</button>` : ''}`,
    });
    m.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-estado]');
      if (b && !b.disabled) await cambiarEstado(o, b.dataset.estado, () => modalOrden(id));
    });
    m.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-quitar-srv],[data-quitar-rep]');
      if (!b) return;
      const esRep = !!b.dataset.quitarRep;
      const item = esRep ? o.detalles.find((x) => x.id === Number(b.dataset.quitarRep)) : o.servicios.find((x) => x.id === Number(b.dataset.quitarSrv));
      const nombre = esRep ? `${item.cantidad} × ${repuesto(item.repuesto_id)?.nombre || 'repuesto'}` : item.descripcion;
      const ok = await confirmar(esRep ? 'Quitar repuesto' : 'Quitar servicio',
        esRep ? `Se quitará “${nombre}” de la orden ${o.codigo} y las unidades vuelven al inventario.` : `Se quitará “${nombre}” (${money(item.valor)}) de la orden ${o.codigo}.`, 'Quitar');
      if (!ok) { modalOrden(id); return; }
      try {
        await Api.del(esRep ? `/ordenes/${o.id}/repuestos/${item.id}` : `/ordenes/${o.id}/servicios/${item.id}`);
        toast(esRep ? 'Repuesto quitado. Las unidades volvieron al inventario.' : 'Servicio quitado de la orden.');
        await refrescar();
      } catch (err) { toast(err.message, 'err'); }
      modalOrden(id);
    });
    $('#b-cot', m).onclick = () => pdfCotizacion(o);
    $('#sel-mecanico', m).onchange = async (e) => {
      try { await Api.patch(`/ordenes/${o.id}/mecanico`, { mecanico_id: e.target.value ? Number(e.target.value) : null }); toast(e.target.value ? 'Mecánico asignado a la orden.' : 'La orden quedó sin mecánico.'); await refrescar(); modalOrden(id); }
      catch (err) { toast(err.message, 'err'); }
    };
    const pintarFotos = async () => {
      const cont = $('#fotos-orden', m);
      if (!cont) return;
      try {
        galeriaFotos(cont, await Api.get(`/ordenes/${o.id}/fotos`), async (fid) => {
          if (!(await confirmar('Borrar foto', '¿Desea borrar esta foto? El cliente ya no la verá.', 'Borrar'))) { modalOrden(id); return; }
          try { await Api.del(`/ordenes/${o.id}/fotos/${fid}`); toast('Foto borrada.'); await refrescar(); } catch (err) { toast(err.message, 'err'); }
          modalOrden(id);
        });
      } catch (err) { cont.innerHTML = `<div class="empty" style="padding:10px 0">${esc(Api.modo === 'demo' ? 'Las fotos se guardan solo en el servidor del taller.' : err.message)}</div>`; }
    };
    pintarFotos();
    $('#in-foto', m).onchange = async (e) => {
      const archivos = [...e.target.files];
      if (!archivos.length) return;
      const d = datosForm($('#f-foto', m));
      const cont = $('#fotos-orden', m);
      let subidas = 0;
      for (const a of archivos) {
        try {
          cont.insertAdjacentHTML('afterbegin', `<div class="td-sub subiendo">Subiendo ${esc(a.name)}…</div>`);
          await Api.post(`/ordenes/${o.id}/fotos`, { imagen: await comprimirFoto(a), tipo: d.tipo, nota: d.nota });
          subidas++;
        } catch (err) { toast(err.message, 'err'); }
      }
      if (subidas) { toast(subidas === 1 ? 'Foto guardada. El cliente ya la puede ver.' : `${subidas} fotos guardadas. El cliente ya las puede ver.`); await refrescar(); }
      modalOrden(id);
    };
    $('#hist-orden', m).addEventListener('toggle', async (e) => {
      if (!e.target.open || e.target.dataset.ok) return;
      const cuerpo = $('.hist-body', e.target);
      try {
        const h = await Api.get(`/ordenes/${o.id}/historial`);
        e.target.dataset.ok = '1';
        cuerpo.innerHTML = h.map((x) => `<div class="hist-row">${badgeEstado(x.estado)}<span>${fecha(x.fecha)}</span><small>${esc(x.usuario || '')}</small></div>`).join('')
          || `<div class="hist-row"><span class="badge b-gray">Ingresó al taller</span><span>${fecha(o.fecha_ingreso)}</span><small>Los próximos cambios de estado quedan registrados aquí.</small></div>`;
      } catch (err) { cuerpo.innerHTML = `<div class="empty" style="padding:8px 0">${esc(err.message)}</div>`; }
    });
    if ($('#b-fac', m)) $('#b-fac', m).onclick = () => pdfFactura(o);
    if ($('#b-facturar', m)) $('#b-facturar', m).onclick = async () => {
      if (!o.total) { toast('Agregue servicios o repuestos antes de facturar.', 'err'); return; }
      if (!(await confirmar('Generar factura', `Se generará la factura de la orden ${o.codigo} por ${money(o.total)}. Después ya no se podrán agregar servicios ni repuestos.`, 'Generar factura'))) { modalOrden(id); return; }
      try {
        await Api.post(`/ordenes/${o.id}/factura`);
        await refrescar(); pdfFactura(S.ordenes.find((x) => x.id === id));
      } catch (err) { toast(err.message, 'err'); }
    };
    const fs = $('#f-srv', m);
    if (fs) fs.onsubmit = async (e) => {
      e.preventDefault();
      const d = datosForm(fs);
      try { await Api.post(`/ordenes/${o.id}/servicios`, { descripcion: d.descripcion, valor: Number(d.valor) }); toast('Servicio agregado a la orden.'); await refrescar(); modalOrden(id); }
      catch (err) { formError(m.querySelector('.modal-body'), err.message); }
    };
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
    toast(`${o.codigo}: ${estado}. Le enviamos el correo al cliente.`);
    await refrescar();
    avisoWhatsApp(S.ordenes.find((x) => x.id === o.id) || { ...o, estado }, despues);
  }

  /* Aviso por WhatsApp en español con el estado real del carro: abre el chat del cliente con el mensaje listo
     (desde el WhatsApp del taller) y se envía con un toque. Gratis y sin plantillas de Twilio. */
  const FRASE_ESTADO = {
    'En Diagnóstico': 'está en diagnóstico: nuestros mecánicos lo están revisando para saber qué necesita.',
    'En Reparación': 'ya está en reparación. Le avisaremos apenas esté listo.',
    'Listo para Entrega': '¡ya está listo! Puede pasar a recogerlo.',
    Entregado: 'fue entregado. ¡Gracias por confiar en nosotros!',
  };
  function textoWhatsApp(o) {
    const v = vehiculo(o.placa) || {};
    const c = v.cliente || {};
    const total = o.estado === 'Listo para Entrega' && o.total ? ` Total a pagar: ${money(o.total)}.` : '';
    return `Hola ${(c.nombre || '').split(' ')[0]}, le escribimos de ${TALLER.nombre}. 🚗\n\n`
      + `Su ${[v.marca, v.modelo].filter(Boolean).join(' ')} de placa ${o.placa} (orden ${o.codigo}) ${FRASE_ESTADO[o.estado] || `está en estado: ${o.estado}.`}${total}\n\n`
      + `Puede ver el detalle en ${location.origin}\n\n${TALLER.representante}\nRepresentante de ${TALLER.nombre}`;
  }
  function avisoWhatsApp(o, despues) {
    const c = vehiculo(o.placa)?.cliente;
    if (!c?.telefono) { despues?.(); return; }
    const texto = textoWhatsApp(o);
    const m = modal({
      titulo: 'Avisar al cliente por WhatsApp', sub: `${esc(c.nombre)} · ${esc(c.telefono)}`,
      cuerpo: `<div class="wa-preview">${esc(texto).replace(/\n/g, '<br>')}</div>
        <p class="card-sub" style="margin-top:10px">Se abre WhatsApp con este mensaje listo; solo toque <b>Enviar</b>.</p>`,
      pie: `<button class="btn btn-light" id="wa-no">Ahora no</button>
        <a class="btn btn-wa" id="wa-si" target="_blank" rel="noopener" href="https://wa.me/${telIntl(c.telefono)}?text=${encodeURIComponent(texto)}">${icon('whatsapp')}Abrir WhatsApp</a>`,
    });
    let hecho = false;
    const seguir = () => { if (hecho) return; hecho = true; cerrarModal(); despues?.(); };
    $('#wa-no', m).onclick = seguir;
    $('#wa-si', m).addEventListener('click', () => setTimeout(seguir, 300));
    m.addEventListener('click', (e) => { if (e.target.closest('[data-close]')) seguir(); });
  }

  function modalRegistrarCliente() {
    let pad;
    const m = modal({
      titulo: 'Registrar cliente y vehículo', sub: 'Los datos quedan centralizados y el vehículo queda trazable por su placa.', grande: true,
      cuerpo: `<form id="f-cli" class="form-grid">
        <div class="section-label full">Datos del cliente</div>
        <div class="field"><label>Nombre completo *</label><input name="nombre" required placeholder="Ej.: Laura Méndez"></div>
        <div class="field"><label>Cédula *</label><input name="documento" required inputmode="numeric" maxlength="13" placeholder="Ej.: 1090456123"></div>
        <div class="field"><label>Celular *</label><input name="telefono" required inputmode="tel" maxlength="16" placeholder="300 555 0184"><div class="hint">10 dígitos, empieza por 3. Aquí llegan los avisos de estado.</div></div>
        <div class="field"><label>Correo electrónico *</label><input name="correo" type="email" required placeholder="cliente@email.com"></div>
        <div class="section-label full">Vehículo</div>
        <div class="field"><label>Placa *</label><input name="placa" required placeholder="ABC-123" style="text-transform:uppercase"></div>
        <div class="field"><label>Marca *</label><input name="marca" required placeholder="Ej.: Chevrolet"></div>
        <div class="field"><label>Modelo *</label><input name="modelo" required placeholder="Ej.: Spark GT"></div>
        <div class="field"><label>Año *</label><input name="anio" type="number" min="1950" max="2030" required placeholder="2020"></div>
        <div class="field"><label>Color</label><input name="color" placeholder="Ej.: Rojo"></div>
        <div class="full"><div class="section-label">Autorización del diagnóstico (firma digital)</div><p class="card-sub" style="margin:4px 0 8px">Opcional: puede capturarse después desde la ficha del cliente.</p><div id="pad"></div></div>
      </form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button>
        <button class="btn btn-soft" form="f-cli" type="submit" data-luego="orden">${icon('wrench')}Guardar y crear orden</button>
        <button class="btn btn-primary" form="f-cli" type="submit">${icon('check')}Guardar cliente</button>`,
      onMount: (el) => { pad = firmaPad($('#pad', el)); },
    });
    $('#f-cli', m).onsubmit = async (e) => {
      e.preventDefault();
      const conOrden = e.submitter?.dataset.luego === 'orden';
      const d = datosForm(e.target);
      const malo = Validar.revisar(d, { nombre: 'nombre', documento: 'cedula', telefono: 'celular', correo: 'correo' });
      if (malo) { formError(e.target, malo); return; }
      d.firma = pad.dataUrl();
      try {
        const c = await Api.post('/clientes', d);
        cerrarModal(); toast(`Cliente registrado con el código #${c.id}.`); await refrescar();
        if (conOrden) modalNuevaOrden(c.vehiculos[0]?.placa || '');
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
        <table class="tbl" style="margin-top:8px"><thead><tr><th>Orden</th><th>Fecha</th><th>Diagnóstico</th><th>Total</th><th>Estado</th><th></th></tr></thead><tbody>
          ${ords.map((o) => `<tr><td class="td-strong">${esc(o.codigo)}</td><td>${esc(o.fecha_ingreso)}</td><td>${esc(o.diagnostico)}</td><td>${money(o.total)}</td><td>${badgeEstado(o.estado)}</td><td><button class="link" data-orden="${o.id}">Ver →</button></td></tr>`).join('')
            || '<tr><td colspan="6"><div class="empty" style="padding:12px 0">Sin servicios registrados.</div></td></tr>'}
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
      <div class="field"><label>Costo unitario (COP) *</label><input name="precio" type="number" min="0" step="100" required value="${esc(r.precio ?? '')}"><div class="hint">Lo que le cuesta al taller.</div></div>
      <div class="field"><label>Precio de venta al cliente (COP)</label><input name="precio_venta" type="number" min="0" step="100" value="${esc(r.precio_venta ?? '')}" placeholder="Si lo deja vacío: costo + 40 %"><div class="hint">Lo que se cobra en la cotización y la factura.</div></div>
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
        <div class="guide-step"><div><b>Crea la orden de servicio</b><p>Con “Nueva orden” registra al cliente nuevo ahí mismo o elige uno ya registrado, escribe el diagnóstico, la mano de obra y los repuestos. La orden inicia <i>En Diagnóstico</i> y el cliente recibe un aviso.</p></div></div>
        <div class="guide-step"><div><b>Asigna los repuestos</b><p>Desde “Gestionar” agrega los repuestos usados: el inventario se descuenta solo. Si no hay stock suficiente, el sistema lo bloquea.</p></div></div>
        <div class="guide-step"><div><b>Actualiza el estado</b><p>Diagnóstico → Reparación → Listo para Entrega → Entregado. Cada cambio notifica al cliente. En patio usa el <i>Flujo rápido</i> (máximo 3 toques).</p></div></div>
        <div class="guide-step"><div><b>Controla el inventario y las compras</b><p>En <i>Inventario</i> revisa las alertas de stock mínimo y descarga el reporte en PDF. En <i>Compras de stock</i> registra lo que compra el taller y a qué proveedor. <i>Reportes</i> muestra cuánto se ganó y cuánto se invirtió en el mes.</p></div></div>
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

  /* ───────────── Documentos PDF (inventario, cotización, factura, compra, reporte) ───────────── */
  const TALLER = { nombre: 'AutoGestión', lema: 'Taller automotriz · Control de servicio', representante: 'Héctor Julian Pulido' };
  const firmaTaller = () => `<div><img class="doc-firma" src="img/firma-representante.png" alt="Firma de ${TALLER.representante}"><span></span><b>${TALLER.representante}</b><small>Representante del taller</small></div>`;
  const MESES_LARGOS = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  const nombreMes = (m) => { const [y, mm] = m.split('-'); const n = MESES_LARGOS[Number(mm) - 1]; return `${n[0].toUpperCase()}${n.slice(1)} ${y}`; };
  const hoyTxt = () => { const d = new Date(); const p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`; };

  function docBase({ tipo, numero, fechaDoc, partes = '', cuerpo, nota = '' }) {
    return `<div class="doc">
      <div class="doc-head">
        <img src="img/logo-autogestion.jpg" alt="AutoGestión">
        <div class="doc-id"><div class="doc-type">${tipo}</div>${numero ? `<div class="doc-num">${esc(numero)}</div>` : ''}<div class="doc-date">${fecha(fechaDoc)}</div></div>
      </div>
      <div class="doc-band"><span></span></div>
      ${partes}
      ${cuerpo}
      ${nota ? `<div class="doc-note">${nota}</div>` : ''}
      <div class="doc-foot">${TALLER.nombre} · ${TALLER.lema} · Documento generado el ${fecha(hoyTxt())}</div>
    </div>`;
  }
  const docParte = (titulo, filas) => `<div class="doc-party"><div class="doc-label">${titulo}</div>${filas.filter((f) => f[1]).map(([k, v]) => `<div><span>${k}</span><b>${esc(v)}</b></div>`).join('')}</div>`;
  const docTotales = (filas) => `<div class="doc-totals">${filas.map(([k, v, fuerte]) => `<div class="${fuerte ? 'grand' : ''}"><span>${k}</span><b>${money(v)}</b></div>`).join('')}</div>`;

  function vistaDocumento(titulo, archivo, html, envio = null) {
    const m = modal({
      titulo, sub: 'Vista previa del documento. Descárguelo en PDF o imprímalo.', xl: true,
      cuerpo: `<div class="doc-preview"><div id="doc-zona">${html}</div></div>`,
      pie: `<button class="btn btn-light" data-close>Cerrar</button>
        ${envio ? `<button class="btn btn-soft" id="doc-mail">${icon('send')}Enviar al correo</button>` : ''}
        <button class="btn btn-soft" id="doc-print">${icon('printer')}Imprimir</button>
        <button class="btn btn-primary" id="doc-pdf">${icon('download')}Descargar PDF</button>`,
    });
    $('#doc-pdf', m).onclick = async (e) => {
      if (!window.html2pdf) { toast('El generador de PDF aún está cargando. Intente de nuevo.', 'err'); return; }
      const b = e.currentTarget; b.disabled = true;
      try {
        await window.html2pdf().set({
          margin: [8, 8, 10, 8], filename: archivo, image: { type: 'jpeg', quality: 0.97 },
          html2canvas: { scale: 2, useCORS: true, backgroundColor: '#ffffff' },
          jsPDF: { unit: 'mm', format: 'letter', orientation: 'portrait' },
          pagebreak: { mode: ['css', 'legacy'], avoid: ['tr', '.doc-totals', '.doc-kpis', '.doc-party', '.doc-sign'] },
        }).from($('#doc-zona .doc', m)).save();
        toast(`PDF descargado: ${archivo}`);
      } catch (err) { toast('No se pudo generar el PDF.', 'err'); }
      finally { b.disabled = false; }
    };
    if (envio) $('#doc-mail', m).onclick = async (e) => {
      const b = e.currentTarget; b.disabled = true;
      try {
        const r = await Api.post(envio.ruta, { tipo: envio.tipo });
        toast(`Enviado en PDF a ${r.correo}`);
      } catch (err) { toast(err.message, 'err'); }
      finally { b.disabled = false; }
    };
    $('#doc-print', m).onclick = () => {
      const f = document.createElement('iframe');
      f.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0';
      document.body.appendChild(f);
      const base = location.href.replace(/[#?].*$/, '').replace(/[^/]*$/, '');
      f.contentDocument.write(`<!DOCTYPE html><html><head><meta charset="utf-8"><base href="${base}"><title>${esc(archivo)}</title>
        <link rel="stylesheet" href="css/styles.css"><style>@page{size:letter;margin:10mm}body{background:#fff}.doc{box-shadow:none;margin:0 auto}</style></head>
        <body>${$('#doc-zona', m).innerHTML}</body></html>`);
      f.contentDocument.close();
      const imprimir = () => { f.contentWindow.focus(); f.contentWindow.print(); setTimeout(() => f.remove(), 1500); };
      const img = f.contentDocument.querySelector('img');
      setTimeout(() => (img && !img.complete ? img.addEventListener('load', imprimir, { once: true }) : imprimir()), 400);
    };
  }

  function pdfInventario() {
    const al = bajos();
    const valor = S.repuestos.reduce((a, r) => a + r.stock * r.precio, 0);
    const valorVenta = S.repuestos.reduce((a, r) => a + r.stock * r.precio_venta, 0);
    const cuerpo = `
      <div class="doc-kpis">
        <div><span>Referencias</span><b>${S.repuestos.length}</b></div>
        <div><span>Unidades</span><b>${S.repuestos.reduce((a, r) => a + r.stock, 0)}</b></div>
        <div><span>Bajo mínimo</span><b class="${al.length ? 't-red' : ''}">${al.length}</b></div>
        <div><span>Valor a costo</span><b>${money(valor)}</b></div>
      </div>
      <h4 class="doc-h">Catálogo de repuestos</h4>
      <table class="doc-tbl"><thead><tr><th>Código</th><th>Repuesto</th><th>Categoría</th><th>Ubicación</th><th class="n">Exist.</th><th class="n">Mín.</th><th class="n">Costo</th><th class="n">Venta</th><th>Estado</th></tr></thead>
      <tbody>${S.repuestos.map((r) => `<tr><td>${esc(r.codigo)}</td><td><b>${esc(r.nombre)}</b></td><td>${esc(r.categoria)}</td><td>${esc(r.ubicacion)}</td>
        <td class="n ${r.stock < r.stock_minimo ? 't-red' : ''}"><b>${r.stock}</b></td><td class="n">${r.stock_minimo}</td><td class="n">${money(r.precio)}</td><td class="n">${money(r.precio_venta)}</td>
        <td>${r.stock < r.stock_minimo ? '<span class="doc-chip red">Stock bajo</span>' : '<span class="doc-chip green">Disponible</span>'}</td></tr>`).join('')}</tbody></table>
      ${docTotales([['Valor del inventario a costo', valor], ['Valor a precio de venta', valorVenta], ['Margen potencial', valorVenta - valor, true]])}
      ${al.length ? `<h4 class="doc-h">Repuestos por comprar</h4>
        <table class="doc-tbl"><thead><tr><th>Código</th><th>Repuesto</th><th class="n">Existencias</th><th class="n">Mínimo</th><th class="n">Faltan</th></tr></thead>
        <tbody>${al.map((r) => `<tr><td>${esc(r.codigo)}</td><td><b>${esc(r.nombre)}</b></td><td class="n t-red">${r.stock}</td><td class="n">${r.stock_minimo}</td><td class="n"><b>${r.stock_minimo - r.stock}</b></td></tr>`).join('')}</tbody></table>` : ''}`;
    vistaDocumento('Reporte de inventario', `inventario_${hoyTxt().slice(0, 10)}.pdf`,
      docBase({ tipo: 'Reporte de inventario', fechaDoc: hoyTxt(), cuerpo }));
  }

  function docOrden(o, tipo) {
    const v = vehiculo(o.placa) || {};
    const c = v.cliente || {};
    const factura = tipo === 'factura';
    const partes = `<div class="doc-parties">
      ${docParte('Cliente', [['Nombre', c.nombre], ['Documento', c.documento], ['Teléfono', c.telefono], ['Correo', c.correo]])}
      ${docParte('Vehículo', [['Placa', o.placa], ['Vehículo', `${v.marca || ''} ${v.modelo || ''} ${v.anio || ''}`.trim()], ['Color', v.color], ['Orden de servicio', `${o.codigo} · ingresó el ${fecha(o.fecha_ingreso, false)}`]])}
    </div>`;
    const filas = [
      ...o.servicios.map((x) => [x.descripcion, 'Servicio', 1, x.valor, x.valor]),
      ...o.detalles.map((d) => { const r = repuesto(d.repuesto_id) || {}; return [`${r.nombre || 'Repuesto'} (${r.codigo || ''})`, 'Repuesto', d.cantidad, Math.round(d.subtotal / d.cantidad), d.subtotal]; }),
    ];
    const cuerpo = `
      <div class="doc-box"><div class="doc-label">Diagnóstico</div><p>${esc(o.diagnostico)}</p>${o.tareas ? `<div class="doc-label" style="margin-top:8px">Trabajo a realizar</div><p>${esc(o.tareas)}</p>` : ''}</div>
      <table class="doc-tbl"><thead><tr><th>Descripción</th><th>Tipo</th><th class="n">Cant.</th><th class="n">Valor unitario</th><th class="n">Valor total</th></tr></thead>
      <tbody>${filas.map((f) => `<tr><td><b>${esc(f[0])}</b></td><td>${f[1]}</td><td class="n">${f[2]}</td><td class="n">${money(f[3])}</td><td class="n">${money(f[4])}</td></tr>`).join('')
        || '<tr><td colspan="5" style="text-align:center;color:#7b8798">Aún no hay servicios ni repuestos en esta orden.</td></tr>'}</tbody></table>
      ${docTotales([['Mano de obra y servicios', o.total_servicios], ['Repuestos', o.total_repuestos], [factura ? 'Total a pagar' : 'Total estimado', o.total, true]])}
      <div class="doc-sign">${firmaTaller()}<div>${!factura && c.firma ? `<img src="${esc(c.firma)}" alt="">` : ''}<span></span>${factura ? 'Recibido por el cliente' : 'Aprobación del cliente'}</div></div>`;
    const nota = factura
      ? `Estado de la orden: <b>${esc(o.estado)}</b>. Gracias por confiar en ${TALLER.nombre}. Documento de control interno del taller.`
      : 'Esta cotización es un estimado del trabajo y los repuestos. Los valores pueden cambiar si durante la reparación se encuentran daños adicionales; cualquier cambio se consulta antes con el cliente. Válida por 15 días.';
    return docBase({ tipo: factura ? 'Factura de venta' : 'Cotización', numero: factura ? o.numero_factura : `COT-${o.codigo.slice(3)}`,
      fechaDoc: factura ? o.fecha_factura : hoyTxt(), partes, cuerpo, nota });
  }
  const envioDoc = (o, tipo) => (Api.modo === 'servidor'
    ? { tipo, ruta: S.usuario?.rol === 'Cliente' ? `/mi-cuenta/ordenes/${o.id}/enviar` : `/ordenes/${o.id}/enviar` } : null);
  const pdfCotizacion = (o) => vistaDocumento(`Cotización · ${o.codigo}`, `cotizacion_${o.codigo}.pdf`, docOrden(o, 'cotizacion'), envioDoc(o, 'cotizacion'));
  const pdfFactura = (o) => vistaDocumento(`Factura ${o.numero_factura}`, `factura_${o.numero_factura}_${o.codigo}.pdf`, docOrden(o, 'factura'), envioDoc(o, 'factura'));

  async function pdfCompra(id) {
    let c;
    try { c = await Api.get(`/compras/${id}`); } catch (e) { toast(e.message, 'err'); return; }
    const partes = `<div class="doc-parties">
      ${docParte('Proveedor', [['Nombre', c.proveedor], ['NIT', c.nit], ['Teléfono', c.telefono], ['Correo', c.correo], ['Dirección', c.direccion]])}
      ${docParte('Comprado por', [['Taller', TALLER.nombre], ['Compra', c.numero], ['Fecha', fecha(c.fecha)], ['Notas', c.notas]])}
    </div>`;
    const cuerpo = `
      <table class="doc-tbl"><thead><tr><th>Código</th><th>Producto</th><th class="n">Cant.</th><th class="n">Costo unitario</th><th class="n">Subtotal</th></tr></thead>
      <tbody>${c.items.map((i) => `<tr><td>${esc(i.codigo)}</td><td><b>${esc(i.repuesto)}</b></td><td class="n">${i.cantidad}</td><td class="n">${money(i.costo_unitario)}</td><td class="n">${money(i.subtotal)}</td></tr>`).join('')}</tbody></table>
      ${docTotales([['Total pagado al proveedor', c.total, true]])}`;
    vistaDocumento(`Factura de compra ${c.numero}`, `compra_${c.numero}.pdf`,
      docBase({ tipo: 'Factura de compra', numero: c.numero, fechaDoc: c.fecha, partes, cuerpo,
        nota: 'Las unidades de esta compra ya se sumaron al inventario y el costo de cada repuesto quedó actualizado.' }));
  }

  /* Reporte del mes: ingresos por facturas y lo invertido en compras de stock. */
  function datosMes(mes) {
    const facturadas = S.ordenes.filter((o) => o.numero_factura);
    const conMov = [...new Set([...facturadas.map((o) => o.fecha_factura.slice(0, 7)), ...S.compras.map((c) => c.fecha.slice(0, 7))])].sort().reverse();
    const meses = [...new Set([hoyTxt().slice(0, 7), ...conMov, ...S.ordenes.map((o) => o.fecha_ingreso.slice(0, 7))])].sort().reverse();
    mes = mes && meses.includes(mes) ? mes : (conMov[0] || meses[0]);
    const facturas = facturadas.filter((o) => o.fecha_factura.slice(0, 7) === mes).sort((a, b) => a.fecha_factura.localeCompare(b.fecha_factura));
    const compras = S.compras.filter((c) => c.fecha.slice(0, 7) === mes).sort((a, b) => a.fecha.localeCompare(b.fecha));
    const ingresos = facturas.reduce((a, o) => a + o.total, 0);
    const invertido = compras.reduce((a, c) => a + c.total, 0);
    return { mes, meses, facturas, compras, ingresos, invertido, ganancia: ingresos - invertido,
      repuestos: facturas.reduce((a, o) => a + o.total_repuestos, 0), servicios: facturas.reduce((a, o) => a + o.total_servicios, 0),
      ordenesMes: S.ordenes.filter((o) => o.fecha_ingreso.slice(0, 7) === mes).length };
  }

  function pdfReporte() {
    const d = datosMes(S.filtros.mes);
    const al = bajos();
    const cuerpo = `
      <h4 class="doc-h" style="margin-top:0">Resultados de ${nombreMes(d.mes).toLowerCase()}</h4>
      <div class="doc-kpis">
        <div><span>Ingresos (facturado)</span><b>${money(d.ingresos)}</b></div>
        <div><span>Invertido en compras</span><b>${money(d.invertido)}</b></div>
        <div class="${d.ganancia >= 0 ? 'ok' : 'bad'}"><span>Ganancia del mes</span><b>${money(d.ganancia)}</b></div>
        <div><span>Órdenes recibidas</span><b>${d.ordenesMes}</b></div>
      </div>
      ${docTotales([['Mano de obra y servicios', d.servicios], ['Repuestos vendidos', d.repuestos], ['Total ingresos', d.ingresos], ['Compras de stock', -d.invertido], ['Ganancia del mes', d.ganancia, true]])}
      <h4 class="doc-h">Facturas del mes</h4>
      <table class="doc-tbl"><thead><tr><th>Factura</th><th>Fecha</th><th>Orden</th><th>Cliente</th><th>Placa</th><th class="n">Total</th></tr></thead>
      <tbody>${d.facturas.map((o) => `<tr><td><b>${esc(o.numero_factura)}</b></td><td>${fecha(o.fecha_factura, false)}</td><td>${esc(o.codigo)}</td><td>${esc(vehiculo(o.placa)?.cliente.nombre)}</td><td>${esc(o.placa)}</td><td class="n">${money(o.total)}</td></tr>`).join('')
        || '<tr><td colspan="6" style="text-align:center;color:#7b8798">No hubo facturas este mes.</td></tr>'}</tbody></table>
      <h4 class="doc-h">Compras de stock del mes</h4>
      <table class="doc-tbl"><thead><tr><th>Compra</th><th>Fecha</th><th>Proveedor</th><th>Productos</th><th class="n">Total</th></tr></thead>
      <tbody>${d.compras.map((c) => `<tr><td><b>${esc(c.numero)}</b></td><td>${fecha(c.fecha, false)}</td><td>${esc(c.proveedor)}</td><td>${esc(c.items.map((i) => `${i.repuesto} × ${i.cantidad}`).join(', '))}</td><td class="n">${money(c.total)}</td></tr>`).join('')
        || '<tr><td colspan="5" style="text-align:center;color:#7b8798">No hubo compras este mes.</td></tr>'}</tbody></table>
      <h4 class="doc-h">Estado actual del taller</h4>
      <div class="doc-kpis">
        ${ESTADOS.map((e) => `<div><span>${e}</span><b>${S.ordenes.filter((o) => o.estado === e).length}</b></div>`).join('')}
      </div>
      <div class="doc-kpis" style="margin-top:8px">
        <div><span>Valor del inventario</span><b>${money(S.repuestos.reduce((a, r) => a + r.stock * r.precio, 0))}</b></div>
        <div><span>Repuestos bajo mínimo</span><b class="${al.length ? 't-red' : ''}">${al.length}</b></div>
        <div><span>Clientes registrados</span><b>${S.clientes.length}</b></div>
        <div><span>Proveedores guardados</span><b>${S.proveedores.length}</b></div>
      </div>`;
    vistaDocumento(`Reporte de ${nombreMes(d.mes)}`, `reporte_${d.mes}.pdf`, docBase({ tipo: 'Reporte mensual', numero: nombreMes(d.mes), fechaDoc: hoyTxt(), cuerpo }));
  }

  /* ───────────── Citas y solicitudes de cotización (personal del taller) ───────────── */
  function vistaCitas() {
    const proximas = S.citas.filter((c) => c.estado === 'Pendiente' || c.estado === 'Confirmada');
    const hoy = hoyTxt().slice(0, 10);
    const pend = S.solicitudes.filter((s) => s.estado === 'Pendiente');
    const lista = S.filtros.citasTodas ? S.citas : proximas;
    return `
      ${encabezado('AGENDA DEL TALLER', 'Citas y cotizaciones', 'Citas que agendan los clientes desde la página de inicio y cotizaciones que piden desde su cuenta.')}
      <div class="grid grid-4 mb">
        ${stat('Citas por atender', proximas.length, 'Pendientes y confirmadas', 'clock', 'blue')}
        ${stat('Citas para hoy', proximas.filter((c) => c.fecha === hoy).length, fecha(hoy, false), 'car', 'green')}
        ${stat('Cotizaciones por responder', pend.length, pend.length ? '<b class="t-red">El cliente espera respuesta</b>' : 'Todo respondido', 'pdf', 'orange')}
        ${stat('Citas atendidas', S.citas.filter((c) => c.estado === 'Atendida').length, 'Convertidas en orden', 'check', 'red')}
      </div>
      <div class="card card-pad mb">
        <div class="card-head">
          <div><h3 class="card-title">Citas agendadas</h3><p class="card-sub">Cuando el carro llegue, use “Crear orden” y queda todo vinculado.</p></div>
          <div class="right"><button class="pill-tag" data-act="citas-todas" style="cursor:pointer">${S.filtros.citasTodas ? 'Ver solo próximas' : 'Ver todas'}</button></div>
        </div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr><th>Fecha y hora</th><th>Cliente</th><th>Vehículo / Placa</th><th>Lo que necesita</th><th>Estado</th><th>Acciones</th></tr></thead>
          <tbody>${lista.map((c) => `<tr>
            <td><div class="td-strong">${fecha(c.fecha, false)}</div><div class="td-sub">${esc(c.hora)}${c.fecha === hoy ? ' · <b class="t-green">Hoy</b>' : ''}</div></td>
            <td><div>${esc(c.cliente)}</div><div class="td-sub">${esc(c.telefono)}</div></td>
            <td><span class="td-strong">${esc(`${c.marca || ''} ${c.modelo || ''}`)}</span> <span class="plate">${esc(c.placa)}</span></td>
            <td style="max-width:260px;white-space:normal">${esc(c.motivo)}</td>
            <td><span class="badge ${BADGE_CITA[c.estado] || 'b-gray'}">${esc(c.estado)}</span>${c.orden ? `<div class="td-sub">Orden ${esc(c.orden)}</div>` : ''}</td>
            <td><div class="act-group" style="gap:6px">${c.orden_id ? `<button class="btn btn-soft btn-sm" data-orden="${c.orden_id}">Ver orden →</button>` : c.estado === 'Cancelada' ? '' : `
              <button class="btn btn-soft btn-sm" data-cita-orden="${c.id}">${icon('wrench')}Crear orden</button>
              ${c.estado === 'Pendiente' ? `<button class="act plus" title="Confirmar cita" data-cita-estado="${c.id}" data-estado-cita="Confirmada">✓</button>` : ''}
              <button class="act" title="Cancelar cita" data-cita-estado="${c.id}" data-estado-cita="Cancelada">${icon('x', 10)}</button>`}</div></td></tr>`).join('')
            || '<tr><td colspan="6"><div class="empty">No hay citas por atender.</div></td></tr>'}
          </tbody></table></div>
      </div>
      ${tarjetaRecordatorios()}
      <div class="card card-pad">
        <div class="card-head"><div><h3 class="card-title">Solicitudes de cotización</h3><p class="card-sub">Responda con el valor: el cliente lo ve en su cuenta y le llega la cotización en PDF a su correo.</p></div></div>
        ${S.solicitudes.map((s) => `<div class="quote-item">
          <div class="quote-top"><b>#${s.id} · ${esc(s.cliente)}</b>${s.placa ? ` <span class="plate">${esc(s.placa)}</span>` : ''} <span class="badge ${s.estado === 'Respondida' ? 'b-green' : 'b-orange'}">${esc(s.estado)}</span><span class="td-sub" style="margin-left:auto">${esc(s.telefono)} · ${fecha(s.creado)}</span></div>
          <p>${esc(s.descripcion).replace(/\n/g, '<br>')}</p>
          ${s.estimado ? `<div class="td-sub">Estimado de repuestos (precio de venta): ${money(s.estimado)}</div>` : ''}
          ${s.estado === 'Respondida' ? `<div class="quote-answer"><b>Respondido · ${money(s.valor)}</b><p>${esc(s.respuesta)}</p></div>
              <div style="margin-top:6px">${s.decision ? `${badgeAprob(s.decision)} <span class="td-sub">${fecha(s.decidido)}</span>` : '<span class="badge b-orange">Esperando que el cliente apruebe</span>'}</div>`
            : `<form class="parts-line" data-responder="${s.id}" style="grid-template-columns:1fr 120px auto;margin-top:10px">
                <input class="select" name="respuesta" required placeholder="Respuesta para el cliente: qué incluye, tiempo, etc.">
                <input class="select" style="min-width:0" type="number" min="0" step="1000" name="valor" required placeholder="Valor" value="${s.estimado || ''}">
                <button class="btn btn-primary" style="height:34px" type="submit">${icon('send')}Responder</button></form>`}
        </div>`).join('') || '<div class="empty">Aún no hay solicitudes de cotización.</div>'}
      </div>`;
  }

  const NOMBRE_REC = { cita: 'Cita mañana', mantenimiento: 'Mantenimiento' };
  function tarjetaRecordatorios() {
    const r = S.recordatorios;
    if (!r) return '';
    return `<div class="card card-pad mb">
      <div class="card-head">
        <div><h3 class="card-title">Recordatorios automáticos</h3><p class="card-sub">El sistema avisa por correo un día antes de cada cita y cuando a un cliente le toca mantenimiento (${r.meses} meses desde su último servicio). Se revisa solo cada hora.</p></div>
        <div class="right"><button class="btn btn-soft btn-sm" data-act="enviar-recordatorios">${icon('send')}Enviar ahora</button></div>
      </div>
      <div class="recordatorios-res">
        <div><b>${r.citas_manana}</b><span>citas de mañana por avisar</span></div>
        <div><b>${r.mantenimiento}</b><span>clientes para mantenimiento</span></div>
      </div>
      ${r.enviados.length ? `<div class="rec-lista">${r.enviados.map((x) => `<div><span class="badge ${x.tipo === 'cita' ? 'b-blue' : 'b-green'}">${NOMBRE_REC[x.tipo] || esc(x.tipo)}</span> ${esc(x.cliente || '')} <span class="td-sub">· ${fecha(x.fecha)}</span></div>`).join('')}</div>`
        : '<div class="td-sub" style="margin-top:8px">Aún no se han enviado recordatorios.</div>'}
    </div>`;
  }

  /* ───────────── Mecánicos ───────────── */
  function vistaMecanicos() {
    const p = S.panelMec || { mecanicos: [], sin_asignar: [], resenas: [], calificacion_taller: null };
    const horas = (h) => (h == null ? '—' : h < 24 ? `${h} h` : `${Math.round((h / 24) * 10) / 10} días`);
    const activasTot = p.mecanicos.reduce((a, m) => a + m.activas.length, 0);
    return `
      ${encabezado('EQUIPO DEL TALLER', 'Mecánicos', 'Qué órdenes tiene cada mecánico, cuánto se demora en promedio y cómo lo califican los clientes.',
        `<button class="btn btn-primary" data-act="nuevo-mecanico">${icon('plus')}Agregar mecánico</button>`)}
      <div class="grid grid-4 mb">
        ${stat('Mecánicos', p.mecanicos.length, 'Con usuario en el sistema', 'user', 'blue')}
        ${stat('Órdenes en curso asignadas', activasTot, 'Diagnóstico y reparación', 'wrench', 'green')}
        ${stat('Órdenes sin mecánico', p.sin_asignar.length, p.sin_asignar.length ? '<b class="t-red">Asígnelas desde la orden</b>' : 'Todo asignado', 'warn', 'orange')}
        ${stat('Calificación del taller', p.calificacion_taller ? `${p.calificacion_taller} ★` : '—', p.resenas.length ? plural(p.resenas.length, 'reseña reciente', 'reseñas recientes') : 'Aún sin calificaciones', 'check', 'red')}
      </div>
      <div class="mec-grid mb">
        ${p.mecanicos.map((m) => `<div class="card card-pad mec-card">
          <div class="mec-head"><div class="avatar">${iniciales(m.nombre)}</div><div><b>${esc(m.nombre)}</b><span>${esc(m.correo)}</span></div></div>
          <div class="mec-kpis">
            <div><b>${m.activas.length}</b><span>En curso</span></div>
            <div><b>${m.terminadas}</b><span>Terminadas</span></div>
            <div><b>${horas(m.horas_promedio)}</b><span>Tiempo promedio</span></div>
            <div><b>${m.calificacion ? `${m.calificacion} ★` : '—'}</b><span>${m.calificaciones ? plural(m.calificaciones, 'calificación', 'calificaciones') : 'Sin calificar'}</span></div>
          </div>
          ${m.activas.map((o) => `<button class="mec-orden" data-orden="${o.id}"><b>${esc(o.codigo)}</b> <span class="plate">${esc(o.placa)}</span> ${badgeEstado(o.estado)}</button>`).join('') || '<div class="td-sub">Sin órdenes en curso.</div>'}
        </div>`).join('') || `<div class="card card-pad"><div class="empty">Aún no hay mecánicos. Agregue uno con el botón “Agregar mecánico”: tendrá su propio usuario y las órdenes que mueva quedan a su nombre.</div></div>`}
      </div>
      <div class="portal-grid">
        <div class="card card-pad">
          <div class="card-head"><div><h3 class="card-title">Órdenes sin mecánico</h3><p class="card-sub">Ábrala y elija el mecánico en “Mecánico asignado”.</p></div></div>
          ${p.sin_asignar.map((o) => `<button class="mec-orden" data-orden="${o.id}"><b>${esc(o.codigo)}</b> <span class="plate">${esc(o.placa)}</span> ${badgeEstado(o.estado)}</button>`).join('') || '<div class="empty">Todas las órdenes en curso tienen mecánico.</div>'}
        </div>
        <div class="card card-pad">
          <div class="card-head"><div><h3 class="card-title">Lo que dicen los clientes</h3><p class="card-sub">Calificaciones después de entregar el carro.</p></div></div>
          ${p.resenas.map((r) => `<div class="alert-row"><div><div class="row-title">${ESTRELLAS(r.estrellas)} <span class="td-sub">${esc(r.codigo)} · ${esc(r.placa)}</span></div><div class="row-sub">${r.comentario ? `“${esc(r.comentario)}”` : 'Sin comentario'} · ${fecha(r.fecha)}</div></div></div>`).join('') || '<div class="empty">Aún no hay calificaciones.</div>'}
        </div>
      </div>`;
  }

  function modalNuevoMecanico() {
    const m = modal({ titulo: 'Agregar mecánico', sub: 'Tendrá su propio usuario para entrar y mover las órdenes desde el patio.',
      cuerpo: `<form id="f-mec" class="form-grid">
        <div class="field full"><label>Nombre completo *</label><input name="nombre" required minlength="3" placeholder="Ej.: Carlos Rodríguez"></div>
        <div class="field"><label>Correo *</label><input name="correo" type="email" required placeholder="mecanico@correo.com"></div>
        <div class="field"><label>Contraseña inicial *</label><input name="clave" type="password" required minlength="8" autocomplete="new-password" placeholder="Mínimo 8 caracteres"></div></form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-mec" type="submit">${icon('check')}Guardar</button>` });
    $('#f-mec', m).onsubmit = async (e) => {
      e.preventDefault();
      try { await Api.post('/mecanicos', datosForm(e.target)); cerrarModal(); toast('Mecánico agregado.'); await refrescar(); }
      catch (err) { formError(e.target, err.message); }
    };
  }

  function modalCitaOrden(id) {
    const c = S.citas.find((x) => x.id === id);
    const m = modal({ titulo: 'Crear orden desde la cita', sub: `${esc(c.cliente)} · ${esc(c.placa)} · cita del ${fecha(c.fecha, false)} ${esc(c.hora)}`,
      cuerpo: `<form id="f-co" class="form-grid">
        <div class="field full"><label>Diagnóstico inicial *</label><textarea name="diagnostico" required>${esc(c.motivo)}</textarea></div>
        <div class="field full"><label>Tareas a realizar</label><input name="tareas" placeholder="Ej.: Revisión de suspensión delantera"></div></form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-co" type="submit">${icon('check')}Crear orden</button>` });
    $('#f-co', m).onsubmit = async (e) => {
      e.preventDefault();
      try {
        const r = await Api.post(`/citas/${id}/orden`, datosForm(e.target));
        cerrarModal(); toast(`Orden ${r.orden} creada y cliente notificado.`); await refrescar(); modalOrden(r.orden_id);
      } catch (err) { formError(e.target, err.message); }
    };
  }

  /* ───────────── Compras de stock ───────────── */
  function vistaCompras() {
    const mes = hoyTxt().slice(0, 7);
    const total = S.compras.reduce((a, c) => a + c.total, 0);
    const delMes = S.compras.filter((c) => c.fecha.slice(0, 7) === mes);
    const q = (S.filtros.comp || '').toLowerCase();
    const lista = S.compras.filter((c) => !q || `${c.numero} ${c.proveedor} ${c.items.map((i) => i.repuesto).join(' ')}`.toLowerCase().includes(q));
    return `
      ${encabezado('COMPRAS DEL TALLER', 'Compras de stock', 'Registra lo que compra el taller, a quién y cuánto costó. El stock y el costo se actualizan solos.',
        `<button class="btn btn-light" data-act="nuevo-proveedor">${icon('truck')}Nuevo proveedor</button>
         <button class="btn btn-primary" data-act="nueva-compra">${icon('plus')}Registrar compra</button>`)}
      <div class="grid grid-4 mb">
        ${stat('Compras registradas', S.compras.length, 'Facturas de proveedores', 'invoice', 'blue')}
        ${stat('Total invertido', money(total), 'Desde que se usa el sistema', 'dollar', 'orange')}
        ${stat('Invertido este mes', money(delMes.reduce((a, c) => a + c.total, 0)), `${plural(delMes.length, 'compra', 'compras')} en ${nombreMes(mes).toLowerCase()}`, 'cart', 'green')}
        ${stat('Proveedores guardados', S.proveedores.length, 'Listos para la próxima compra', 'truck', 'red')}
      </div>
      <div class="card card-pad mb">
        <div class="card-head">
          <div><h3 class="card-title">Historial de compras</h3><p class="card-sub">Cada compra suma unidades al inventario y guarda su factura.</p></div>
          <div class="right"><span class="pill-tag">${icon('cart')}Costo ≠ precio de venta</span></div>
        </div>
        <div class="toolbar">
          <label class="search">${icon('search')}<input id="comp-q" placeholder="Buscar por número, proveedor o producto..." value="${esc(S.filtros.comp || '')}"></label>
        </div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr><th>Compra</th><th>Proveedor</th><th>Productos</th><th>Total</th><th>Acción</th></tr></thead>
          <tbody>${lista.map((c) => `<tr>
            <td><div class="td-strong">${esc(c.numero)}</div><div class="td-sub">${fecha(c.fecha)}</div></td>
            <td><div class="td-strong">${esc(c.proveedor)}</div>${c.notas ? `<div class="td-sub">${esc(c.notas)}</div>` : ''}</td>
            <td>${c.items.map((i) => `<div>${esc(i.repuesto)} × ${i.cantidad} <span class="td-sub" style="display:inline">a ${money(i.costo_unitario)}</span></div>`).join('')}</td>
            <td class="td-strong">${money(c.total)}</td>
            <td><button class="btn btn-soft btn-sm" data-compra-pdf="${c.id}">${icon('pdf')}Factura PDF</button></td></tr>`).join('')
            || '<tr><td colspan="5"><div class="empty">Aún no hay compras registradas.</div></td></tr>'}
          </tbody></table></div>
      </div>
      <div class="card card-pad">
        <div class="card-head"><div><h3 class="card-title">Proveedores</h3><p class="card-sub">Quedan guardados para registrar la siguiente compra más rápido.</p></div></div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr><th>Proveedor</th><th>Contacto</th><th>Compras</th><th>Total comprado</th><th>Acción</th></tr></thead>
          <tbody>${S.proveedores.map((p) => `<tr>
            <td><div class="item-cell"><span class="initials">${iniciales(p.nombre)}</span><div><div class="td-strong">${esc(p.nombre)}</div><div class="td-sub">${p.nit ? 'NIT ' + esc(p.nit) : 'Sin NIT'}${p.direccion ? ' · ' + esc(p.direccion) : ''}</div></div></div></td>
            <td><div>${esc(p.telefono || '—')}</div><div class="td-sub">${esc(p.correo || '')}</div></td>
            <td>${p.compras}${p.ultima_compra ? `<div class="td-sub">Última: ${fecha(p.ultima_compra, false)}</div>` : ''}</td>
            <td class="td-strong">${money(p.total_comprado)}</td>
            <td><div class="act-group" style="gap:6px">
              <button class="btn btn-soft btn-sm" data-comprar-a="${p.id}">${icon('cart')}Comprar</button>
              <button class="act" title="Editar proveedor" data-proveedor="${p.id}">…</button></div></td></tr>`).join('')
            || '<tr><td colspan="5"><div class="empty">Aún no hay proveedores guardados.</div></td></tr>'}
          </tbody></table></div>
      </div>`;
  }

  const camposProveedor = (p = {}, pref = '') => `
    <div class="field"><label>Nombre del proveedor *</label><input name="${pref}nombre" ${pref ? '' : 'required'} value="${esc(p.nombre)}" placeholder="Ej.: Distribuidora Autopartes del Norte"></div>
    <div class="field"><label>NIT</label><input name="${pref}nit" value="${esc(p.nit)}" placeholder="Ej.: 900456789-1"></div>
    <div class="field"><label>Teléfono</label><input name="${pref}telefono" value="${esc(p.telefono)}" inputmode="tel" placeholder="315 220 4410"></div>
    <div class="field"><label>Correo</label><input name="${pref}correo" type="email" value="${esc(p.correo)}" placeholder="ventas@proveedor.com"></div>
    <div class="field full"><label>Dirección</label><input name="${pref}direccion" value="${esc(p.direccion)}" placeholder="Ej.: Calle 10 # 4-18"></div>`;

  function modalProveedor(id) {
    const p = id ? S.proveedores.find((x) => x.id === id) : {};
    const m = modal({ titulo: id ? 'Editar proveedor' : 'Nuevo proveedor', sub: 'Los datos quedan guardados para futuras compras.',
      cuerpo: `<form id="f-prov" class="form-grid">${camposProveedor(p)}</form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-prov" type="submit">${icon('check')}Guardar proveedor</button>` });
    $('#f-prov', m).onsubmit = async (e) => {
      e.preventDefault();
      try {
        if (id) await Api.put(`/proveedores/${id}`, datosForm(e.target)); else await Api.post('/proveedores', datosForm(e.target));
        cerrarModal(); toast('Proveedor guardado.'); await refrescar();
      } catch (err) { formError(e.target, err.message); }
    };
  }

  function modalNuevaCompra(proveedorId = null) {
    if (!S.repuestos.length) { toast('Primero cree los repuestos en Inventario.', 'err'); return; }
    const opciones = S.repuestos.map((r) => `<option value="${r.id}">${esc(r.nombre)} · ${esc(r.codigo)} (${r.stock} uds.)</option>`).join('');
    const linea = () => `<div class="buy-line">
      <select class="select" name="rep" required><option value="">Producto…</option>${opciones}</select>
      <input class="select" type="number" min="1" value="1" name="cant" title="Cantidad">
      <input class="select" type="number" min="0" step="100" name="costo" placeholder="Costo" title="Costo unitario (lo que paga el taller)" required>
      <input class="select" type="number" min="0" step="100" name="venta" placeholder="Venta" title="Precio de venta al cliente">
      <span class="buy-sub">$ 0</span>
      <button type="button" class="act" data-quitar title="Quitar">${icon('x', 10)}</button></div>`;
    const hayProv = S.proveedores.length > 0;
    const m = modal({
      titulo: 'Registrar compra de stock', sub: 'Lo comprado se suma al inventario. El costo queda separado del precio de venta al cliente.', grande: true,
      cuerpo: `<form id="f-compra" class="form-grid">
        <div class="full"><div class="seg" id="seg-prov">
          <button type="button" class="${hayProv ? 'on' : ''}" data-modo="guardado" ${hayProv ? '' : 'disabled'}>Proveedor guardado</button>
          <button type="button" class="${hayProv ? '' : 'on'}" data-modo="nuevo">Proveedor nuevo</button></div></div>
        <div class="field full" id="prov-guardado" ${hayProv ? '' : 'hidden'}><label>Proveedor *</label><select name="proveedor_id">
          ${S.proveedores.map((p) => `<option value="${p.id}" ${p.id === proveedorId ? 'selected' : ''}>${esc(p.nombre)}${p.telefono ? ' · ' + esc(p.telefono) : ''}</option>`).join('')}</select>
          <div class="hint">¿No está en la lista? Elija “Proveedor nuevo” y quedará guardado.</div></div>
        <div class="form-grid full" id="prov-nuevo" ${hayProv ? 'hidden' : ''} style="gap:inherit">${camposProveedor({}, 'p_')}</div>
        <div class="full"><div class="section-label">Productos comprados</div>
          <div class="buy-head"><span>Producto</span><span>Cant.</span><span>Costo unit.</span><span>Venta unit.</span><span>Subtotal</span><span></span></div>
          <div id="lineas-compra"></div>
          <button type="button" class="btn btn-soft btn-sm" data-agregar>${icon('plus')}Agregar producto</button>
          <div class="hint" style="margin-top:6px">Costo: lo que le cobra el proveedor al taller. Venta: lo que se le cobrará al cliente. Si el producto no existe, créelo primero en Inventario.</div></div>
        <div class="field full"><label>Notas</label><input name="notas" placeholder="Ej.: Factura del proveedor n.º 4581"></div>
        <div class="full buy-total"><span>Total de la compra</span><b id="total-compra">$ 0</b></div>
      </form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-compra" type="submit">${icon('check')}Guardar compra</button>`,
    });
    let modo = hayProv ? 'guardado' : 'nuevo';
    const lineas = $('#lineas-compra', m);
    const recalcular = () => {
      let t = 0;
      $$('.buy-line', lineas).forEach((l) => {
        const sub = (Number($('[name=cant]', l).value) || 0) * (Number($('[name=costo]', l).value) || 0);
        t += sub; $('.buy-sub', l).textContent = money(sub);
        const c = Number($('[name=costo]', l).value), v = Number($('[name=venta]', l).value);
        $('[name=venta]', l).classList.toggle('warn-input', !!(c && v && v <= c));
      });
      $('#total-compra', m).textContent = money(t);
    };
    const agregar = () => { lineas.insertAdjacentHTML('beforeend', linea()); };
    agregar();
    $('[data-agregar]', m).onclick = agregar;
    lineas.addEventListener('click', (e) => { if (e.target.closest('[data-quitar]')) { e.target.closest('.buy-line').remove(); recalcular(); } });
    lineas.addEventListener('change', (e) => {
      if (e.target.name === 'rep') {
        const r = repuesto(Number(e.target.value)); const l = e.target.closest('.buy-line');
        if (r) { $('[name=costo]', l).value = r.precio; $('[name=venta]', l).value = r.precio_venta; }
      }
      recalcular();
    });
    lineas.addEventListener('input', recalcular);
    $('#seg-prov', m).addEventListener('click', (e) => {
      const b = e.target.closest('[data-modo]'); if (!b || b.disabled) return;
      modo = b.dataset.modo;
      $$('#seg-prov button', m).forEach((x) => x.classList.toggle('on', x === b));
      $('#prov-guardado', m).hidden = modo !== 'guardado'; $('#prov-nuevo', m).hidden = modo !== 'nuevo';
    });
    $('#f-compra', m).onsubmit = async (e) => {
      e.preventDefault();
      const d = datosForm(e.target);
      const body = { notas: d.notas, items: $$('.buy-line', lineas).map((l) => ({
        repuesto_id: Number($('[name=rep]', l).value), cantidad: Number($('[name=cant]', l).value),
        costo_unitario: Number($('[name=costo]', l).value), precio_venta: Number($('[name=venta]', l).value) || undefined,
      })).filter((x) => x.repuesto_id) };
      if (modo === 'nuevo') {
        if (!d.p_nombre?.trim()) { formError(e.target, 'Escriba el nombre del proveedor nuevo.'); return; }
        body.proveedor_nuevo = { nombre: d.p_nombre, nit: d.p_nit, telefono: d.p_telefono, correo: d.p_correo, direccion: d.p_direccion };
      } else body.proveedor_id = Number(d.proveedor_id);
      try {
        const c = await Api.post('/compras', body);
        cerrarModal(); toast(`Compra ${c.numero} registrada. Inventario actualizado.`); await refrescar(); pdfCompra(c.id);
      } catch (err) { formError(e.target, err.message); }
    };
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
      const t = e.target.closest('[data-act],[data-go],[data-orden],[data-cliente],[data-entrada],[data-salida],[data-editar],[data-leer],[data-nueva-orden-placa],[data-compra-pdf],[data-comprar-a],[data-proveedor],[data-cita-orden],[data-cita-estado]');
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
      if (d.citaOrden) { modalCitaOrden(Number(d.citaOrden)); return; }
      if (d.citaEstado) {
        const cancelar = d.estadoCita === 'Cancelada';
        if (cancelar && !(await confirmar('Cancelar cita', '¿Desea cancelar esta cita? El cupo queda libre para otro cliente.', 'Sí, cancelar'))) return;
        await accion(() => Api.patch(`/citas/${d.citaEstado}/estado`, { estado: d.estadoCita }), cancelar ? 'Cita cancelada.' : 'Cita confirmada.');
        return;
      }
      if (d.compraPdf) { pdfCompra(Number(d.compraPdf)); return; }
      if (d.comprarA) { modalNuevaCompra(Number(d.comprarA)); return; }
      if (d.proveedor) { modalProveedor(Number(d.proveedor)); return; }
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
        case 'nuevo-mecanico': modalNuevoMecanico(); break;
        case 'enviar-recordatorios':
          try {
            const r = await Api.post('/recordatorios/enviar');
            toast(r.citas || r.mantenimiento ? `Enviados: ${plural(r.citas, 'aviso de cita', 'avisos de cita')} y ${plural(r.mantenimiento, 'de mantenimiento', 'de mantenimiento')}.` : 'No había recordatorios pendientes por enviar.');
            await refrescar();
          } catch (err) { toast(err.message, 'err'); }
          break;
        case 'citas-todas': S.filtros.citasTodas = !S.filtros.citasTodas; render(); break;
        case 'pdf-inventario': pdfInventario(); break;
        case 'pdf-reporte': pdfReporte(); break;
        case 'nueva-compra': modalNuevaCompra(); break;
        case 'nuevo-proveedor': modalProveedor(); break;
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
      if (id === 'comp-q') { S.filtros.comp = e.target.value; render(); }
    });
    document.addEventListener('change', (e) => {
      const id = e.target.id;
      if (id === 'inv-estado') { S.filtros.inv = { ...(S.filtros.inv || { q: '' }), estado: e.target.value }; render(); }
      if (id === 'rep-mes') { S.filtros.mes = e.target.value; render(); }
      if (id === 'ord-estado') { S.filtros.ord = { ...(S.filtros.ord || { q: '' }), estado: e.target.value }; render(); }
    });
    document.addEventListener('submit', async (e) => {
      const fr = e.target.closest('[data-responder]');
      if (fr) {
        e.preventDefault();
        const d = datosForm(fr);
        try { await accion(() => Api.post(`/solicitudes/${fr.dataset.responder}/respuesta`, { respuesta: d.respuesta, valor: Number(d.valor) }), 'Respuesta enviada al cliente.'); } catch (err) { /* ya se mostró */ }
        return;
      }
      if (e.target.id === 'hist-form') {
        e.preventDefault();
        const placa = $('#hist-q').value.trim();
        if (placa) location.hash = '#/historial/' + encodeURIComponent(placa);
      }
    });
    window.addEventListener('hashchange', () => {
      if (location.hash.startsWith('#restablecer=')) { location.reload(); return; }
      if (S.usuario?.rol === 'Cliente') return;
      cerrarModal();
      document.body.classList.remove('nav-open');
      const { ruta } = rutaActual();
      if (ruta.id !== 'inventario') S.filtros.inv = S.filtros.inv?.estado === 'bajo' && ruta.id !== 'inventario' ? undefined : S.filtros.inv;
      render(); window.scrollTo(0, 0);
    });
  }

  /* ───────────── Inicio de sesión (modo servidor, JWT) ───────────── */
  /* Selector de fecha y hora con los cupos libres del taller. */
  function selectorFranja(cont, dias) {
    let dia = dias.find((d) => d.horas.some((h) => h.libres > 0)) || dias[0];
    let hora = '';
    const pintar = () => {
      cont.innerHTML = `<input type="hidden" name="fecha" value="${dia ? dia.fecha : ''}"><input type="hidden" name="hora" value="${hora}">
        <div class="slot-days">${dias.map((d) => { const [, m, dd] = d.fecha.split('-'); const libres = d.horas.reduce((a, h) => a + h.libres, 0);
          return `<button type="button" class="slot-day ${d === dia ? 'on' : ''}" data-dia="${d.fecha}" ${libres ? '' : 'disabled'}><small>${d.dia.slice(0, 3)}</small><b>${Number(dd)}</b><small>${MESES[Number(m) - 1]}</small></button>`; }).join('')}</div>
        <div class="slot-hours">${dia ? dia.horas.map((h) => `<button type="button" class="slot-hour ${h.hora === hora ? 'on' : ''}" data-hora="${h.hora}" ${h.libres ? '' : 'disabled'}>${h.hora}<small>${h.libres ? plural(h.libres, 'cupo', 'cupos') : 'Lleno'}</small></button>`).join('') : '<div class="empty">No hay horarios disponibles.</div>'}</div>`;
    };
    cont.addEventListener('click', (e) => {
      const d = e.target.closest('[data-dia]'); const h = e.target.closest('[data-hora]');
      if (d && !d.disabled) { dia = dias.find((x) => x.fecha === d.dataset.dia); hora = ''; pintar(); }
      if (h && !h.disabled) { hora = h.dataset.hora; pintar(); }
    });
    pintar();
  }

  const CAMPOS_CARRO = `
    <div class="field"><label>Placa *</label><input name="placa" required placeholder="ABC-123" style="text-transform:uppercase"></div>
    <div class="field"><label>Marca *</label><input name="marca" placeholder="Ej.: Chevrolet"></div>
    <div class="field"><label>Modelo *</label><input name="modelo" placeholder="Ej.: Spark GT"></div>
    <div class="field"><label>Año *</label><input name="anio" type="number" min="1950" max="2030" placeholder="2020"></div>`;

  /* Pantalla de inicio: Iniciar sesión (con “¿Olvidó su contraseña?” y “Registrarse”), Consultar orden y Agendar cita.
     Agendar cita pide entrar con la cuenta de cliente (o registrarse) y luego abre el formulario de la cita. */
  function vistaLogin(modo = 'entrar') {
    if (modo === 'agendar') S.despues = 'cita';
    else if (modo === 'entrar' && !S.despuesFijo) S.despues = null;
    S.despuesFijo = false;
    const paraCita = S.despues === 'cita';
    const T = {
      entrar: ['Iniciar sesión', 'Ingrese con su correo y su contraseña.'],
      agendar: ['Agendar cita', 'Para agendar su cita, inicie sesión con su cuenta. Si todavía no tiene, regístrese: es rápido.'],
      registro: ['Registrarse', paraCita ? 'Cree su cuenta y enseguida agenda su cita.' : 'Cree su cuenta para seguir sus carros, agendar citas y ver sus facturas.'],
      recuperar: ['Recuperar contraseña', 'Escriba el correo de su cuenta y le enviaremos un enlace para crear una contraseña nueva.'],
      cedula: ['Recuperar con cédula y placa', 'Confirme su cédula y la placa de su carro, y escriba una contraseña nueva.'],
      restablecer: ['Crear contraseña nueva', 'Escriba su contraseña nueva dos veces.'],
      consultar: ['Consultar orden', 'Escriba la placa de su carro para ver en qué va.'],
    };
    const anio = new Date().getFullYear() + 1;
    const claves = (nueva) => `<div class="field"><label>${nueva ? 'Contraseña nueva' : 'Contraseña'} *</label><input name="clave" type="password" required minlength="8" autocomplete="new-password" placeholder="Mínimo 8 caracteres"></div>
        <div class="field"><label>Repita la contraseña *</label><input name="clave2" type="password" required minlength="8" autocomplete="new-password" placeholder="••••••••"></div>`;
    const entrar = `<div class="field"><label>Correo, placa o cédula</label><input name="correo" required autocomplete="username" autocapitalize="none" spellcheck="false" placeholder="nombre@gmail.com"></div>
        <div class="field"><label>Contraseña</label><input name="clave" type="password" required autocomplete="current-password" placeholder="••••••••"></div>
        <div class="login-forgot"><button type="button" class="link" data-login="recuperar">¿Olvidó su contraseña?</button></div>`;
    const campos = {
      entrar,
      agendar: entrar,
      registro: `<div class="form-grid">
          <div class="section-label full">Sus datos</div>
          <div class="field full"><label>Nombre completo *</label><input name="nombre" required minlength="3" autocomplete="name" placeholder="Ej.: Laura Méndez"></div>
          <div class="field"><label>Cédula *</label><input name="documento" required inputmode="numeric" maxlength="13" pattern="[0-9 .]{6,13}" title="Solo números, entre 6 y 10 dígitos" placeholder="Ej.: 1090456123"></div>
          <div class="field"><label>Celular *</label><input name="telefono" required inputmode="tel" maxlength="16" autocomplete="tel" placeholder="300 555 0184"></div>
          <div class="field full"><label>Correo electrónico *</label><input name="correo" type="email" required autocomplete="email" autocapitalize="none" spellcheck="false" placeholder="nombre@gmail.com"><div class="hint">Le enviaremos un correo para confirmar su cuenta.</div></div>
          <div class="section-label full">Su carro</div>
          <div class="field"><label>Placa *</label><input name="placa" required maxlength="7" placeholder="ABC-123" style="text-transform:uppercase"></div>
          <div class="field"><label>Marca *</label><input name="marca" required placeholder="Ej.: Chevrolet"></div>
          <div class="field"><label>Modelo *</label><input name="modelo" required placeholder="Ej.: Spark GT"></div>
          <div class="field"><label>Año *</label><input name="anio" type="number" required min="1950" max="${anio}" placeholder="2020"></div>
          <div class="section-label full">Contraseña</div>
          ${claves(false)}
        </div>`,
      recuperar: `<div class="field"><label>Correo de su cuenta</label><input name="ident" required autocomplete="username" autocapitalize="none" spellcheck="false" placeholder="nombre@gmail.com"><div class="hint">También puede escribir su cédula o la placa de su carro.</div></div><div id="recuperar-res"></div>`,
      restablecer: `<div id="restablecer-info"></div>${claves(true)}`,
      cedula: `<div class="field"><label>Cédula</label><input name="documento" required inputmode="numeric" maxlength="13" placeholder="Ej.: 1090456123"></div>
        <div class="field"><label>Placa de su carro</label><input name="placa" required placeholder="ABC-123" style="text-transform:uppercase"></div>
        ${claves(true)}`,
      consultar: `<div class="field"><label>Placa del carro</label><input name="placa" required placeholder="ABC-123" style="text-transform:uppercase"></div><div id="consulta-res"></div>`,
    };
    const botones = { entrar: 'Ingresar', agendar: 'Ingresar y agendar', registro: paraCita ? 'Registrarme y agendar' : 'Registrarme', recuperar: 'Enviarme el enlace', cedula: 'Guardar contraseña nueva', restablecer: 'Guardar y entrar', consultar: 'Consultar' };
    const pie = {
      entrar: `<p class="login-registro">¿No tiene cuenta? <button type="button" class="link" data-login="registro">Registrarse</button></p>
              <div class="login-or"><span>¿Es cliente del taller?</span></div>
              <div class="login-options dos">
                <button type="button" data-login="consultar">${icon('search')}<b>Consultar orden</b><small>Con la placa de su carro</small></button>
                <button type="button" data-login="agendar">${icon('clock')}<b>Agendar cita</b><small>Elija día y hora</small></button>
              </div>`,
      agendar: `<p class="login-registro">¿No tiene cuenta? <button type="button" class="link" data-login="registro">Registrarse</button></p>`,
      recuperar: `<p class="login-registro">¿No tiene acceso a ese correo? <button type="button" class="link" data-login="cedula">Use su cédula y placa</button></p>`,
      registro: `<p class="login-registro">¿Ya tiene cuenta? <button type="button" class="link" data-login="${paraCita ? 'agendar' : 'entrar'}">Iniciar sesión</button></p>`,
    };
    $('#app').innerHTML = `
      <div class="login">
        <div class="login-form-wrap">
          <form class="login-form ${modo === 'registro' ? 'wide' : ''}" id="f-login" novalidate>
            <img src="img/logo-autogestion.jpg" alt="AutoGestión" class="${modo === 'entrar' ? '' : 'small'}">
            <h2>${T[modo][0]}</h2>
            <p class="page-sub">${T[modo][1]}</p>
            ${campos[modo]}
            <button class="btn btn-primary btn-lg" style="width:100%" type="submit">${botones[modo]}</button>
            ${pie[modo] || ''}
            ${modo !== 'entrar' ? '<div class="login-switch"><button type="button" class="link" data-login="entrar">← Volver al inicio</button></div>' : ''}
          </form>
        </div>
      </div>`;
    $$('[data-login]').forEach((b) => {
      b.onclick = () => {
        const destino = b.dataset.login;
        S.despuesFijo = ['registro', 'recuperar', 'cedula'].includes(destino);
        vistaLogin(destino);
      };
    });
    if (modo === 'restablecer') {
      Api.post('/auth/restablecer/revisar', { token: S.tokenRecuperar })
        .then((r) => { $('#restablecer-info').innerHTML = `<p class="login-help">Hola ${esc(r.nombre)}, esta será la contraseña nueva de la cuenta <b>${esc(r.correo)}</b>.</p>`; })
        .catch((err) => { S.tokenRecuperar = null; vistaLogin('recuperar'); formError($('#f-login'), err.message); });
    }
    $('#f-login').onsubmit = async (e) => {
      e.preventDefault();
      const f = e.target;
      const d = datosForm(f);
      const vacio = [...f.querySelectorAll('[required]')].find((i) => !String(i.value).trim());
      if (vacio) { formError(f, `Complete el campo “${vacio.closest('.field')?.querySelector('label')?.textContent.replace(' *', '') || 'obligatorio'}”.`); vacio.focus(); return; }
      if (d.clave2 !== undefined && d.clave !== d.clave2) { formError(f, 'Las contraseñas no coinciden.'); return; }
      const esEntrar = modo === 'entrar' || modo === 'agendar';
      const malo = Validar.revisar(d, { nombre: 'nombre', documento: 'cedula', telefono: 'celular', ...(esEntrar ? {} : { correo: 'correo' }) });
      if (malo) { formError(f, malo); return; }
      if (modo === 'registro') {
        if (!/^[A-Za-z]{3}-?\s?\d{2}[A-Za-z0-9]$/.test(d.placa.trim())) { formError(f, 'La placa debe tener el formato ABC-123.'); return; }
        const a = Number(d.anio);
        if (!(a >= 1950 && a <= anio)) { formError(f, `El año del carro debe estar entre 1950 y ${anio}.`); return; }
      }
      if (d.clave && !esEntrar && d.clave.trim().length < 8) { formError(f, 'La contraseña debe tener mínimo 8 caracteres.'); return; }
      try {
        if (esEntrar) S.usuario = await Api.login(d.correo, d.clave);
        else if (modo === 'registro') {
          const r = await Api.registro({ nombre: d.nombre, documento: d.documento, telefono: d.telefono, correo: d.correo,
            placa: d.placa, marca: d.marca, modelo: d.modelo, anio: d.anio, clave: d.clave });
          S.usuario = r.usuario;
          toast(r.confirmacion === 'enviando' ? `¡Cuenta creada! Le enviamos un correo a ${r.usuario.correo} para confirmarla.` : '¡Cuenta creada! Bienvenido.');
        } else if (modo === 'recuperar') {
          const b = $('[type=submit]', f); b.disabled = true;
          try {
            const r = await Api.post('/auth/olvido', { correo: d.ident });
            $('.form-error', f)?.remove();
            $('#recuperar-res').innerHTML = `<div class="consulta"><p><b>Revise su correo.</b> ${esc(r.mensaje)}</p><p class="login-help">El enlace sirve durante 1 hora.</p></div>`;
            b.textContent = 'Enviar otra vez';
          } finally { b.disabled = false; }
          return;
        } else if (modo === 'restablecer') {
          S.usuario = await Api.restablecer(S.tokenRecuperar, d.clave);
          S.tokenRecuperar = null;
          toast('¡Listo! Su contraseña quedó cambiada.');
        } else if (modo === 'cedula') {
          const r = await Api.post('/auth/recuperar', { documento: d.documento, placa: d.placa, clave: d.clave });
          S.despuesFijo = true; vistaLogin(S.despues === 'cita' ? 'agendar' : 'entrar');
          $('[name=correo]').value = r.correo; toast(r.creada ? `Cuenta creada con el correo ${r.correo}. Ya puede ingresar.` : 'Contraseña actualizada. Ya puede ingresar.'); return;
        } else if (modo === 'consultar') {
          const r = await Api.get(`/consulta/${encodeURIComponent(d.placa.trim())}`);
          $('.form-error', f)?.remove();
          $('#consulta-res').innerHTML = `<div class="consulta">
            <div class="order-code">${esc(r.vehiculo)} <span class="plate">${esc(r.placa)}</span></div>
            ${r.ordenes.map((o, i) => `<div class="consulta-item ${i ? 'old' : ''}"><div>${badgeEstado(o.estado)} <span class="td-sub" style="display:inline">${esc(o.codigo)} · ${fecha(o.fecha_ingreso, false)}</span></div>
              <p>${esc(o.mensaje)}</p></div>`).join('') || '<p class="login-help">Este vehículo no tiene órdenes de servicio.</p>'}
            <p class="login-help">Para ver el presupuesto, la cotización y la factura, inicie sesión con su cuenta.</p></div>`;
          return;
        }
        const cita = S.despues === 'cita' && S.usuario?.rol === 'Cliente';
        S.despues = null;
        await iniciarApp();
        if (cita) portalCita();
      } catch (err) {
        if (modo === 'consultar') $('#consulta-res').innerHTML = '';
        formError(f, err.message);
      }
    };
  }

  /* ───────────── Portal del cliente: “¿En qué va mi carro?” ───────────── */
  const PASO_TEXTO = {
    'En Diagnóstico': 'En espera: estamos revisando su vehículo para saber qué necesita.',
    'En Reparación': 'Su vehículo está en reparación.',
    'Listo para Entrega': '¡Su vehículo está listo! Puede pasar a recogerlo.',
    Entregado: 'Vehículo entregado. Gracias por confiar en nosotros.',
  };
  const BADGE_CITA = { Pendiente: 'b-orange', Confirmada: 'b-blue', Atendida: 'b-green', Cancelada: 'b-gray' };
  async function vistaPortal() {
    const c = await Api.get('/mi-cuenta');
    // Datos mínimos para reutilizar la cotización y la factura en PDF.
    S.clientes = [c]; S.ordenes = c.ordenes; S.portal = c;
    S.repuestos = c.ordenes.flatMap((o) => o.detalles).map((d) => ({ id: d.repuesto_id, codigo: d.codigo, nombre: d.repuesto }));
    const activas = c.ordenes.filter((o) => o.estado !== 'Entregado');
    const avisos = c.notificaciones.filter((n) => n.tipo !== 'aprobacion');  // esas son avisos para el taller
    const citas = c.citas.filter((x) => x.estado === 'Pendiente' || x.estado === 'Confirmada');
    $('#app').innerHTML = `
      <div class="portal">
        <header class="portal-top">
          <img src="img/logo-autogestion.jpg" alt="AutoGestión">
          <div class="portal-user"><b>${esc(c.nombre)}</b><span>Cliente · ${esc(S.usuario.correo)}</span></div>
          <button class="btn btn-light btn-sm" data-act="logout">${icon('logout')}Salir</button>
        </header>
        <main class="portal-main">
          ${S.usuario.correo_confirmado ? '' : `<div class="confirm-banner">${icon('bell')}<span>Confirme su correo: le enviamos un enlace a <b>${esc(S.usuario.correo)}</b>. Revise también la carpeta de spam.</span><button class="btn btn-light btn-sm" data-act="reenviar-conf">Reenviar correo</button></div>`}
          <div class="eyebrow">MI CUENTA DE CLIENTE</div>
          <h1 class="page-title">Hola, ${esc(c.nombre.split(' ')[0])}</h1>
          <p class="page-sub">${activas.length ? `Tiene ${plural(activas.length, 'orden en proceso', 'órdenes en proceso')}. Aquí ve en qué va.` : 'No tiene vehículos en el taller en este momento.'}${citas.length ? ` Próxima cita: ${fecha(citas[citas.length - 1].fecha, false)} a las ${esc(citas[citas.length - 1].hora)}.` : ''}</p>
          <div class="portal-actions">
            <button class="btn btn-primary" data-portal="cita">${icon('clock')}Agendar cita</button>
            <button class="btn btn-light" data-portal="cotizacion">${icon('pdf')}Pedir cotización</button>
            <button class="btn btn-light" data-portal="carro">${icon('car')}Agregar otro carro</button>
          </div>
          ${c.ordenes.map((o) => {
            const v = c.vehiculos.find((x) => x.placa === o.placa) || {};
            const idx = ESTADOS.indexOf(o.estado);
            return `<div class="card card-pad portal-card">
              <div class="portal-head">
                <div class="car-tile">${icon('car')}</div>
                <div><div class="order-code">${esc(`${v.marca} ${v.modelo} ${v.anio}`)} <span class="plate">${esc(o.placa)}</span></div>
                  <div class="order-meta">Orden ${esc(o.codigo)} · ingresó el ${fecha(o.fecha_ingreso, false)}</div></div>
                <div class="order-side">${badgeEstado(o.estado)}</div>
              </div>
              <div class="track">${ESTADOS.map((e, i) => `<div class="track-step ${i < idx ? 'done' : i === idx ? 'current' : ''}"><span>${i <= idx ? icon('check', 10) : i + 1}</span><b>${e}</b></div>`).join('')}</div>
              <div class="portal-msg">${PASO_TEXTO[o.estado] || ''}</div>
              <div class="kv" style="margin:14px 0">
                <div style="grid-column:1/-1"><span>Diagnóstico</span><b>${esc(o.diagnostico)}</b></div>
                ${o.tareas ? `<div style="grid-column:1/-1"><span>Trabajo a realizar</span><b>${esc(o.tareas)}</b></div>` : ''}
                <div><span>${o.numero_factura ? 'Total facturado' : 'Presupuesto'}</span><b>${money(o.total)}</b></div>
                <div><span>Factura</span><b>${o.numero_factura ? esc(o.numero_factura) : 'Aún no generada'}</b></div>
              </div>
              ${pideAprobacion(o) ? `<div class="aprob-box ${o.aprobacion === 'Pendiente' ? '' : 'hecho'}">
                ${o.aprobacion === 'Pendiente'
                  ? `<div><b>¿Aprueba el trabajo por ${money(o.total)}?</b><span>Revise la cotización y díganos si seguimos. Puede cambiar su respuesta mientras el carro esté en el taller.</span></div>
                     <div class="aprob-btns"><button class="btn btn-ok btn-sm" data-aprobar="${o.id}">${icon('check')}Aprobar</button><button class="btn btn-light btn-sm" data-rechazar="${o.id}">${icon('x', 11)}Rechazar</button></div>`
                  : `<div>${badgeAprob(o.aprobacion)} <span class="td-sub">${fecha(o.aprobacion_fecha)}${o.aprobacion_nota ? ` · “${esc(o.aprobacion_nota)}”` : ''}</span></div>
                     <button class="btn btn-light btn-sm" data-${o.aprobacion === 'Aprobada' ? 'rechazar' : 'aprobar'}="${o.id}">Cambiar a ${o.aprobacion === 'Aprobada' ? 'rechazar' : 'aprobar'}</button>`}
              </div>` : !o.numero_factura && o.aprobacion !== 'Pendiente' ? `<div style="margin-bottom:10px">${badgeAprob(o.aprobacion)}</div>` : ''}
              ${o.estado === 'Entregado' ? `<div class="garantia-box">
                ${o.fecha_entrega ? `<div class="garantia">${icon('shield', 14)}<span>Garantía del trabajo hasta el <b>${fecha(sumarDias(o.fecha_entrega, c.garantia_dias), false)}</b> (${c.garantia_dias} días desde la entrega).</span></div>` : ''}
                ${o.calificacion ? `<div class="calif-hecha">Su calificación: ${ESTRELLAS(o.calificacion)}${o.comentario ? ` <span class="td-sub">“${esc(o.comentario)}”</span>` : ''}</div>`
                  : `<form class="calificar" data-calificar="${o.id}"><b>¿Cómo le fue con nosotros?</b>
                      <div class="star-pick" role="radiogroup" aria-label="Calificación">${[1, 2, 3, 4, 5].map((n) => `<button type="button" data-n="${n}" aria-label="${n} estrellas">★</button>`).join('')}</div>
                      <input type="hidden" name="estrellas"><input class="select" name="comentario" maxlength="500" placeholder="Cuéntenos algo (opcional)">
                      <button class="btn btn-primary btn-sm" type="submit">${icon('send')}Enviar</button></form>`}
              </div>` : ''}
              <div class="doc-actions">
                <button class="btn btn-light btn-sm" data-portal-cot="${o.id}">${icon('pdf')}Ver cotización / reporte</button>
                ${o.numero_factura ? `<button class="btn btn-light btn-sm" data-portal-fac="${o.id}">${icon('invoice')}Ver factura</button>` : ''}
                ${o.num_fotos ? `<button class="btn btn-light btn-sm" data-portal-fotos="${o.id}">${icon('eye')}Ver fotos (${o.num_fotos})</button>` : ''}
              </div>
            </div>`;
          }).join('') || '<div class="card card-pad portal-card"><div class="empty">Aún no hay órdenes de servicio para sus vehículos.</div></div>'}
          <div class="portal-grid">
            <div class="card card-pad">
              <div class="card-head"><div><h3 class="card-title">Mis carros</h3><p class="card-sub">Puede tener varios en la misma cuenta.</p></div></div>
              ${c.vehiculos.map((v) => `<div class="alert-row"><div class="car-tile" style="width:30px;height:30px">${icon('car')}</div><div><div class="row-title">${esc(`${v.marca} ${v.modelo} ${v.anio}`)}</div><div class="row-sub"><span class="plate">${esc(v.placa)}</span> · ${plural(c.ordenes.filter((o) => o.placa === v.placa).length, 'orden', 'órdenes')}</div></div></div>`).join('')}
            </div>
            <div class="card card-pad">
              <div class="card-head"><div><h3 class="card-title">Mis citas</h3><p class="card-sub">Revisiones agendadas en el taller.</p></div></div>
              ${c.citas.map((x) => `<div class="alert-row"><div class="mov-tile mov-in">${icon('clock')}</div><div><div class="row-title">${fecha(x.fecha, false)} · ${esc(x.hora)} <span class="badge ${BADGE_CITA[x.estado] || 'b-gray'}">${esc(x.estado)}</span></div><div class="row-sub">${esc(x.placa)} · ${esc(x.motivo)}${x.orden ? ` · Orden ${esc(x.orden)}` : ''}</div></div></div>`).join('') || '<div class="empty">No tiene citas agendadas.</div>'}
            </div>
          </div>
          <div class="card card-pad" style="margin-top:16px">
            <div class="card-head"><div><h3 class="card-title">Mis cotizaciones</h3><p class="card-sub">Lo que ha pedido cotizar y la respuesta del taller.</p></div></div>
            ${c.solicitudes.map((x) => `<div class="quote-item">
              <div class="quote-top"><b>Solicitud #${x.id}</b>${x.placa ? ` <span class="plate">${esc(x.placa)}</span>` : ''} <span class="badge ${x.estado === 'Respondida' ? 'b-green' : 'b-orange'}">${esc(x.estado)}</span><span class="td-sub" style="margin-left:auto">${fecha(x.creado)}</span></div>
              <p>${esc(x.descripcion).replace(/\n/g, '<br>')}</p>
              ${x.estimado ? `<div class="td-sub">Estimado de repuestos según catálogo: ${money(x.estimado)}</div>` : ''}
              ${x.estado === 'Respondida' ? `<div class="quote-answer"><b>Respuesta del taller · ${money(x.valor)}</b><p>${esc(x.respuesta)}</p></div>
                <div class="aprob-box ${x.decision ? 'hecho' : ''}">${x.decision ? `<div>${badgeAprob(x.decision)} <span class="td-sub">${fecha(x.decidido)}</span></div>`
                  : `<div><b>¿Le sirve esta cotización?</b><span>Si la aprueba, el taller lo contacta para agendar.</span></div>
                     <div class="aprob-btns"><button class="btn btn-ok btn-sm" data-sol-aprobar="${x.id}">${icon('check')}Aprobar</button><button class="btn btn-light btn-sm" data-sol-rechazar="${x.id}">${icon('x', 11)}Rechazar</button></div>`}</div>` : ''}
            </div>`).join('') || '<div class="empty">Aún no ha pedido cotizaciones.</div>'}
          </div>
          ${avisos.length ? `<div class="card card-pad" style="margin-top:16px">
            <div class="card-head"><div><h3 class="card-title">Avisos recibidos</h3><p class="card-sub">Lo que el taller le ha notificado.</p></div></div>
            ${avisos.slice(0, 8).map((n) => `<div class="alert-row"><div class="mov-tile mov-in">${icon('bell')}</div><div><div class="row-title">${esc(n.titulo)}</div><div class="row-sub">${esc(n.mensaje)} · ${fecha(n.fecha)}</div></div></div>`).join('')}
          </div>` : ''}
        </main>
      </div>`;
    $$('[data-portal-cot]').forEach((b) => { b.onclick = () => pdfCotizacion(S.ordenes.find((o) => o.id === Number(b.dataset.portalCot))); });
    $$('[data-portal-fac]').forEach((b) => { b.onclick = () => pdfFactura(S.ordenes.find((o) => o.id === Number(b.dataset.portalFac))); });
    $$('[data-portal]').forEach((b) => { b.onclick = () => ({ cita: portalCita, cotizacion: portalCotizacion, carro: portalCarro })[b.dataset.portal](); });
    $$('[data-aprobar]').forEach((b) => { b.onclick = () => portalResponder(Number(b.dataset.aprobar), 'Aprobada'); });
    $$('[data-rechazar]').forEach((b) => { b.onclick = () => portalResponder(Number(b.dataset.rechazar), 'Rechazada'); });
    $$('[data-sol-aprobar],[data-sol-rechazar]').forEach((b) => {
      b.onclick = async () => {
        const aprobar = !!b.dataset.solAprobar;
        const sid = Number(b.dataset.solAprobar || b.dataset.solRechazar);
        if (!(await confirmar(aprobar ? 'Aprobar cotización' : 'Rechazar cotización', aprobar ? '¿Aprueba esta cotización? Le avisamos al taller para que lo contacte.' : '¿Desea rechazar esta cotización? Le avisamos al taller.', aprobar ? 'Sí, aprobar' : 'Sí, rechazar'))) return;
        try { await Api.post(`/mi-cuenta/solicitudes/${sid}/aprobacion`, { decision: aprobar ? 'Aprobada' : 'Rechazada' }); toast(aprobar ? '¡Gracias! Le avisamos al taller que aprobó.' : 'Listo, le avisamos al taller.'); await vistaPortal(); }
        catch (err) { toast(err.message, 'err'); }
      };
    });
    $$('[data-portal-fotos]').forEach((b) => {
      b.onclick = async () => {
        const o = S.ordenes.find((x) => x.id === Number(b.dataset.portalFotos));
        const m = modal({ titulo: `Fotos de su carro · ${esc(o.placa)}`, sub: `Orden ${esc(o.codigo)} · toque una foto para verla grande.`, grande: true, cuerpo: '<div id="fotos-cli"><div class="empty">Cargando fotos…</div></div>', pie: '<button class="btn btn-light" data-close>Cerrar</button>' });
        try { galeriaFotos($('#fotos-cli', m), await Api.get(`/mi-cuenta/ordenes/${o.id}/fotos`)); } catch (err) { toast(err.message, 'err'); }
      };
    });
    $$('[data-calificar]').forEach((f) => {
      const pintar = (n) => $$('.star-pick button', f).forEach((s) => s.classList.toggle('on', Number(s.dataset.n) <= n));
      $$('.star-pick button', f).forEach((s) => {
        s.onclick = () => { f.estrellas.value = s.dataset.n; pintar(Number(s.dataset.n)); };
        s.onmouseenter = () => pintar(Number(s.dataset.n));
      });
      $('.star-pick', f).onmouseleave = () => pintar(Number(f.estrellas.value || 0));
      f.onsubmit = async (e) => {
        e.preventDefault();
        if (!f.estrellas.value) { toast('Toque las estrellas para calificar.', 'err'); return; }
        try { await Api.post(`/mi-cuenta/ordenes/${f.dataset.calificar}/calificacion`, { estrellas: Number(f.estrellas.value), comentario: f.comentario.value }); toast('¡Gracias por calificarnos!'); await vistaPortal(); }
        catch (err) { toast(err.message, 'err'); }
      };
    });
    const reenviar = $('[data-act="reenviar-conf"]');
    if (reenviar) reenviar.onclick = async () => {
      try {
        const r = await Api.post('/auth/confirmacion', {});
        toast(r.confirmacion === 'enviando' ? 'Le enviamos el correo otra vez.' : r.confirmacion === 'confirmado' ? 'Su correo ya está confirmado.' : 'El envío de correos todavía no está activado en el taller.');
      } catch (e) { toast(e.message, 'err'); }
    };
  }

  async function portalResponder(oid, decision) {
    const o = S.ordenes.find((x) => x.id === oid);
    const aprobar = decision === 'Aprobada';
    const m = modal({ titulo: aprobar ? 'Aprobar cotización' : 'Rechazar cotización', sub: `Orden ${esc(o.codigo)} · ${esc(o.placa)} · ${money(o.total)}`,
      cuerpo: `<form id="f-aprob" class="form-grid"><div class="field full"><label>${aprobar ? 'Comentario para el taller (opcional)' : '¿Por qué la rechaza? (opcional)'}</label>
        <textarea name="nota" maxlength="500" placeholder="${aprobar ? 'Ej.: Sí, adelante. Llámenme si sale algo más.' : 'Ej.: Solo quiero el cambio de aceite por ahora.'}"></textarea></div></form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn ${aprobar ? 'btn-ok' : 'btn-danger'}" form="f-aprob" type="submit">${icon(aprobar ? 'check' : 'x')}${aprobar ? 'Aprobar' : 'Rechazar'}</button>` });
    $('#f-aprob', m).onsubmit = async (e) => {
      e.preventDefault();
      try {
        await Api.post(`/mi-cuenta/ordenes/${oid}/aprobacion`, { decision, nota: e.target.nota.value });
        cerrarModal(); toast(aprobar ? '¡Gracias! El taller ya sabe que aprobó y sigue con el trabajo.' : 'Listo, le avisamos al taller.'); await vistaPortal();
      } catch (err) { formError(e.target, err.message); }
    };
  }

  const opcionesCarros = () => S.portal.vehiculos.map((v) => `<option value="${esc(v.placa)}">${esc(v.placa)} · ${esc(`${v.marca} ${v.modelo}`)}</option>`).join('');

  function portalCarro() {
    const m = modal({ titulo: 'Agregar otro carro', sub: 'Quedará en su cuenta para agendar citas y seguir sus órdenes.',
      cuerpo: `<form id="f-carro" class="form-grid">${CAMPOS_CARRO.replace(/placeholder="Ej.: Chevrolet"/, 'required placeholder="Ej.: Chevrolet"')}<div class="field"><label>Color</label><input name="color" placeholder="Ej.: Rojo"></div></form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-carro" type="submit">${icon('check')}Guardar carro</button>` });
    $('#f-carro', m).onsubmit = async (e) => {
      e.preventDefault();
      try { await Api.post('/mi-cuenta/vehiculos', datosForm(e.target)); cerrarModal(); toast('Carro agregado a su cuenta.'); await vistaPortal(); }
      catch (err) { formError(e.target, err.message); }
    };
  }

  async function portalCita() {
    const m = modal({ titulo: 'Agendar cita', sub: 'Elija el carro, cuéntenos qué necesita y escoja día y hora.', grande: true,
      cuerpo: `<form id="f-cita" class="form-grid">
        <div class="field"><label>Carro *</label><select name="placa">${opcionesCarros()}</select></div><div class="field"></div>
        <div class="field full"><label>¿Qué necesita? *</label><textarea name="motivo" required placeholder="Ej.: Cambio de aceite y revisión de frenos"></textarea></div>
        <div class="full" id="franjas-p"><div class="empty">Cargando horarios…</div></div></form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-cita" type="submit">${icon('check')}Agendar</button>` });
    try { selectorFranja($('#franjas-p', m), await Api.get('/citas/disponibilidad')); } catch (e) { toast(e.message, 'err'); }
    $('#f-cita', m).onsubmit = async (e) => {
      e.preventDefault();
      const d = datosForm(e.target);
      if (!d.fecha || !d.hora) { formError(e.target, 'Elija el día y la hora.'); return; }
      try { const c = await Api.post('/mi-cuenta/citas', d); cerrarModal(); toast(`Cita agendada: ${fecha(c.fecha, false)} a las ${c.hora}.`); await vistaPortal(); }
      catch (err) { formError(e.target, err.message); }
    };
  }

  async function portalCotizacion() {
    let cat = [];
    try { cat = await Api.get('/mi-cuenta/catalogo'); } catch (e) { toast(e.message, 'err'); }
    const m = modal({ titulo: 'Pedir cotización', sub: 'Elija repuestos del catálogo o describa el trabajo. El taller le responde aquí y le avisa.', grande: true,
      cuerpo: `<form id="f-cot" class="form-grid">
        <div class="field"><label>Carro</label><select name="placa"><option value="">General (sin carro)</option>${opcionesCarros()}</select></div><div class="field"></div>
        <div class="field full"><label>¿Qué necesita cotizar?</label><textarea name="descripcion" placeholder="Ej.: Cambio de pastillas delanteras con mano de obra"></textarea></div>
        <div class="full"><div class="section-label">Catálogo de repuestos</div>
          <div class="cat-list">${cat.map((r) => `<label class="cat-item"><input type="number" min="0" value="0" data-rid="${r.id}" data-precio="${r.precio}">
            <div><b>${esc(r.nombre)}</b><span>${esc(r.categoria)} · ${r.disponible ? 'Disponible' : 'Bajo pedido'}</span></div><em>${money(r.precio)}</em></label>`).join('')}</div></div>
        <div class="full buy-total"><span>Estimado de repuestos</span><b id="cot-total">$ 0</b></div></form>`,
      pie: `<button class="btn btn-light" data-close>Cancelar</button><button class="btn btn-primary" form="f-cot" type="submit">${icon('send')}Enviar solicitud</button>` });
    const total = () => { $('#cot-total', m).textContent = money($$('[data-rid]', m).reduce((a, i) => a + (Number(i.value) || 0) * Number(i.dataset.precio), 0)); };
    m.addEventListener('input', total);
    $('#f-cot', m).onsubmit = async (e) => {
      e.preventDefault();
      const d = datosForm(e.target);
      const items = $$('[data-rid]', m).filter((i) => Number(i.value) > 0).map((i) => ({ repuesto_id: Number(i.dataset.rid), cantidad: Number(i.value) }));
      try { await Api.post('/mi-cuenta/solicitudes', { placa: d.placa, descripcion: d.descripcion, items }); cerrarModal(); toast('Solicitud enviada. El taller le responderá pronto.'); await vistaPortal(); }
      catch (err) { formError(e.target, err.message); }
    };
  }

  async function iniciarApp() {
    if (S.usuario?.rol === 'Cliente') { await vistaPortal(); return; }
    await cargar();
    render();
  }

  async function arrancar() {
    enlazarEventos();
    await Api.detectar();
    S.usuario = await Api.usuarioActual();
    if (location.hash.startsWith('#correo-')) {
      const ok = location.hash === '#correo-confirmado';
      history.replaceState(null, '', location.pathname);
      setTimeout(() => toast(ok ? '¡Listo! Su correo quedó confirmado.' : 'El enlace no es válido o ya venció. Entre a su cuenta y pida otro.', ok ? undefined : 'err'), 300);
      if (ok && S.usuario) S.usuario.correo_confirmado = true;
    }
    const hash = location.hash;
    if (/^#(cotizacion|calificacion)-/.test(hash)) {
      history.replaceState(null, '', location.pathname);
      const n = Number((hash.match(/^#calificacion-(\d)$/) || [])[1]);
      const msg = hash === '#cotizacion-aprobada' ? ['¡Gracias! Le avisamos al taller que aprobó la cotización.']
        : hash === '#cotizacion-rechazada' ? ['Listo, le avisamos al taller que no aprobó la cotización.']
        : n ? [`¡Gracias por su calificación de ${n} ${n === 1 ? 'estrella' : 'estrellas'}!`]
        : [hash.startsWith('#cotizacion') ? 'Ese enlace ya no sirve (venció o la orden ya se cerró). Entre a su cuenta para responder.' : 'Ese enlace ya no sirve. Entre a su cuenta para calificar.', 'err'];
      setTimeout(() => toast(...msg), 400);
    }
    if (location.hash.startsWith('#restablecer=')) {
      S.tokenRecuperar = decodeURIComponent(location.hash.slice('#restablecer='.length));
      history.replaceState(null, '', location.pathname);
      vistaLogin('restablecer'); return;
    }
    if (!S.usuario) { vistaLogin(); return; }
    try { await iniciarApp(); }
    catch (e) { $('#app').innerHTML = `<div class="boot">No se pudo cargar AutoGestión: ${esc(e.message)}</div>`; }
  }

  arrancar();
})();
