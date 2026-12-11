/* Cliente de la API REST (/api/v1). Si no hay servidor Flask disponible (vista previa estática),
   usa el backend de demostración del navegador con las mismas reglas de negocio. */
const Api = (() => {
  const BASE = 'api/v1';
  const TOKEN_KEY = 'autogestion-token';
  let modo = null; // 'servidor' | 'demo'
  let salud = null;
  const store = { get(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { sessionStorage.setItem(k, v); } catch (e) { /* almacenamiento no disponible */ } },
    del(k) { try { sessionStorage.removeItem(k); } catch (e) { /* almacenamiento no disponible */ } } };
  let token = store.get(TOKEN_KEY);

  class ApiError extends Error { constructor(status, codigo, mensaje) { super(mensaje); this.status = status; this.codigo = codigo; } }

  async function detectar() {
    if (modo) return modo;
    if (new URLSearchParams(location.search).has('demo') || location.protocol === 'file:') return (modo = 'demo');
    try {
      const ctrl = new AbortController();
      const t = setTimeout(() => ctrl.abort(), 2500);
      const r = await fetch(`${BASE}/health`, { signal: ctrl.signal, headers: { Accept: 'application/json' } });
      clearTimeout(t);
      const j = r.ok ? await r.json() : null;
      salud = j;
      modo = j && j.servicio === 'AutoGestión API' ? 'servidor' : 'demo';
    } catch (e) { modo = 'demo'; }
    return modo;
  }

  async function request(method, path, body) {
    if (modo === 'demo') {
      try { return await DemoBackend.request(method, path, body); }
      catch (e) { throw new ApiError(e.status || 500, e.codigo || 'error', e.message); }
    }
    const r = await fetch(`${BASE}${path}`, {
      method,
      headers: { 'Content-Type': 'application/json', Accept: 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    let data = null;
    try { data = await r.json(); } catch (e) { /* sin cuerpo */ }
    if (!r.ok) {
      if (r.status === 401 && !/^\/auth\/(login|olvido|restablecer)/.test(path)) { cerrarSesion(); location.reload(); }
      throw new ApiError(r.status, data?.error || 'error', data?.mensaje || 'No se pudo completar la solicitud.');
    }
    return data;
  }

  async function login(correo, clave) {
    const d = await request('POST', '/auth/login', { correo, clave });
    token = d.token; store.set(TOKEN_KEY, token);
    return d.usuario;
  }
  async function registro(datos) {
    const d = await request('POST', '/auth/registro', datos);
    token = d.token; store.set(TOKEN_KEY, token);
    return d;
  }
  async function restablecer(t, clave) {
    const d = await request('POST', '/auth/restablecer', { token: t, clave });
    token = d.token; store.set(TOKEN_KEY, token);
    return d.usuario;
  }
  async function agendar(datos) {
    const d = await request('POST', '/citas', datos);
    if (d.token) { token = d.token; store.set(TOKEN_KEY, token); }
    return d;
  }
  async function usuarioActual() {
    if (modo === 'demo') return { nombre: 'Administrador', rol: 'Propietario del taller', demo: true };
    if (!token) return null;
    try { return await request('GET', '/auth/me'); } catch (e) { return null; }
  }
  function cerrarSesion() { token = null; store.del(TOKEN_KEY); }

  async function descargarCsv() {
    let texto;
    if (modo === 'demo') texto = DemoBackend.csv();
    else {
      const r = await fetch(`${BASE}/inventario/export.csv`, { headers: { Authorization: `Bearer ${token}` } });
      if (!r.ok) throw new ApiError(r.status, 'error', 'No se pudo exportar el inventario.');
      texto = await r.text();
    }
    const url = URL.createObjectURL(new Blob([texto], { type: 'text/csv;charset=utf-8' }));
    const a = Object.assign(document.createElement('a'), { href: url, download: 'inventario_autogestion.csv' });
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  }

  return {
    ApiError, detectar, login, registro, restablecer, agendar, usuarioActual, cerrarSesion, descargarCsv,
    get modo() { return modo; },
    get salud() { return salud; },
    get: (p) => request('GET', p),
    post: (p, b) => request('POST', p, b),
    put: (p, b) => request('PUT', p, b),
    patch: (p, b) => request('PATCH', p, b),
    del: (p) => request('DELETE', p),
  };
})();
