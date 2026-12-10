/* Validación de correo, cédula y celular colombianos (las mismas reglas que el servidor, app/domain/validaciones.py).
   Cada función devuelve el valor normalizado o lanza un Error con un mensaje claro para el formulario. */
const Validar = (() => {
  const DOMINIOS = {
    'gmial.com': 'gmail.com', 'gmal.com': 'gmail.com', 'gmai.com': 'gmail.com', 'gamil.com': 'gmail.com',
    'gmail.co': 'gmail.com', 'gmail.con': 'gmail.com', 'gmail.cm': 'gmail.com', 'gmail.es': 'gmail.com',
    'hotmial.com': 'hotmail.com', 'hotmai.com': 'hotmail.com', 'hotmail.co': 'hotmail.com', 'hotmail.con': 'hotmail.com',
    'outlok.com': 'outlook.com', 'outlook.co': 'outlook.com', 'yaho.com': 'yahoo.com', 'yahoo.co': 'yahoo.com',
  };
  const TLD = new Set(['com', 'net', 'org', 'edu', 'gov', 'mil', 'int', 'info', 'biz', 'pro', 'name', 'mobi', 'app', 'dev', 'io',
    'online', 'store', 'shop', 'tech', 'site', 'website', 'xyz', 'email', 'cloud', 'live', 'blog', 'club',
    'digital', 'agency', 'company', 'solutions', 'services', 'group', 'work', 'page', 'art', 'design']);
  const fallo = (m) => { throw new Error(m); };
  function correo(v) {
    const c = String(v || '').replace(/\s/g, '').toLowerCase();
    if (!c) fallo('Escriba el correo electrónico.');
    if (!/^[a-z0-9](?:[a-z0-9._%+-]*[a-z0-9])?@(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$/.test(c) || c.includes('..')) fallo('El correo electrónico no es válido. Ejemplo: nombre@gmail.com');
    const dom = c.split('@')[1];
    if (DOMINIOS[dom]) fallo(`Revise el correo: ¿quiso decir @${DOMINIOS[dom]}?`);
    const tld = dom.split('.').pop();
    if (tld.length !== 2 && !TLD.has(tld)) fallo(`El correo debe terminar en un dominio real, como .com o .co (escribió .${tld}).`);
    return c;
  }
  function cedula(v) {
    const d = String(v || '').replace(/[\s.,-]/g, '');
    if (!d) fallo('Escriba el número de cédula.');
    if (!/^\d+$/.test(d)) fallo('La cédula solo puede tener números.');
    if (d.length < 6 || d.length > 10 || d[0] === '0' || new Set(d).size === 1) fallo('La cédula no es válida: debe tener entre 6 y 10 dígitos y no empezar por 0.');
    return d;
  }
  function celular(v) {
    let d = String(v || '').replace(/\D/g, '');
    if (d.length === 12 && d.startsWith('57')) d = d.slice(2);
    if (!d) fallo('Escriba el número de celular.');
    if (d.length !== 10 || d[0] !== '3') fallo('El celular no es válido: debe tener 10 dígitos y empezar por 3. Ejemplo: 300 555 0184');
    return `${d.slice(0, 3)} ${d.slice(3, 6)} ${d.slice(6)}`;
  }
  function nombre(v) {
    const n = String(v || '').trim().split(/\s+/).join(' ');
    if (n.length < 3 || !/[A-Za-zÁÉÍÓÚáéíóúÑñ]{2,}/.test(n) || /\d/.test(n)) fallo('Escriba el nombre completo (solo letras).');
    return n;
  }
  /* Revisa los campos de un objeto de formulario. campos = { nombreDelCampo: 'correo' | 'cedula' | 'celular' | 'nombre' }.
     Devuelve el primer mensaje de error, o null si todo está bien. */
  function revisar(datos, campos) {
    for (const [k, tipo] of Object.entries(campos)) {
      if (datos[k] === undefined) continue;
      try { datos[k] = ({ correo, cedula, celular, nombre })[tipo](datos[k]); } catch (e) { return e.message; }
    }
    return null;
  }
  return { correo, cedula, celular, nombre, revisar };
})();
