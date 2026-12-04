'use strict';

// ------------------------------------------------------------ catalogo

const CATALOGO = [
  ['rodilla', 'Flexion de rodilla', 'perfil'],
  ['muneca', 'Muneca en la carga', 'perfil'],
  ['codo-armado', 'Codo en el armado', 'perfil'],
  ['codo-estirado', 'Codo estirado', 'perfil'],
  ['hombro-90', 'Hombro a 90 grados', 'perfil'],
  ['brazo-final', 'Altura del brazo al terminar', 'perfil'],
  ['llegada-coordinada', 'Llegada coordinada', 'perfil'],
  ['liberacion-frente', 'Altura de liberacion', 'perfil'],
  ['tronco-quebrado', 'Quiebre del tronco', 'perfil'],
  ['cuerpo-inclinado', 'Inclinacion del cuerpo', 'perfil'],
  ['pie-adelantado', 'Pie adelantado', 'perfil'],
  ['codo-cuerpo', 'Codo cerca del cuerpo', 'atras'],
  ['antebrazo', 'Antebrazo alineado', 'atras'],
  ['brazo-aro', 'Brazo derecho al aro', 'atras'],
].map(([clave, nombre, vista]) => ({ clave, nombre, vista }));
const NOMBRE = Object.fromEntries(CATALOGO.map((c) => [c.clave, c.nombre]));
const GRUPOS = { perfil: 'Camara de perfil', atras: 'Camara desde atras' };
const ANGULO = { perfil: 'de perfil', oblicua: 'en diagonal', atras: 'desde atras', frente: 'de frente' };
const GRUPO_DE = { perfil: 'perfil', oblicua: 'perfil', atras: 'atras', frente: 'atras' };
const ESPERADO = {
  'Sin flexionar las piernas': { perfil: 'rodilla' },
  'Abrir mucho el codo': { atras: 'codo-cuerpo' },
  'Soltar antes de terminar de subir': { perfil: 'llegada-coordinada' },
  'Soltar después de subir el cuerpo': { perfil: 'llegada-coordinada' },
};
const LINEAS = [[5, 7], [7, 9], [6, 8], [8, 10], [5, 6], [5, 11], [6, 12], [11, 12],
  [11, 13], [13, 15], [12, 14], [14, 16], [0, 1], [0, 2], [1, 3], [2, 4]];
const LADO = { derecha: [6, 8, 10, 12, 14, 16], izquierda: [5, 7, 9, 11, 13, 15] };
const MENSAJES = [
  'Buscando al tirador y la pelota', 'Siguiendo al tirador', 'Ubicando la suelta',
  'Estimando el esqueleto', 'Midiendo angulos y tiempos',
];

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const seg = (t) => `${t.toFixed(2).replace('.', ',')} s`;

function crear(etiqueta, atributos = {}, ...hijos) {
  const nodo = document.createElement(etiqueta);
  for (const [clave, valor] of Object.entries(atributos)) {
    if (valor === undefined || valor === null || valor === false) continue;
    if (clave === 'texto') nodo.textContent = valor;
    else if (clave === 'clase') nodo.className = valor;
    else if (clave.startsWith('on')) nodo.addEventListener(clave.slice(2), valor);
    else nodo.setAttribute(clave, valor === true ? '' : valor);
  }
  for (const hijo of hijos.flat()) if (hijo !== null && hijo !== undefined && hijo !== false) nodo.append(hijo);
  return nodo;
}

async function pedir(url, opciones) {
  const respuesta = await fetch(url, opciones);
  let datos = null;
  try { datos = await respuesta.json(); } catch { /* sin JSON */ }
  if (!respuesta.ok) throw new Error((datos && datos.error) || `El servidor respondio ${respuesta.status}`);
  return datos;
}

// ------------------------------------------------------------ esqueleto

function dibujarEsqueleto(video, lienzo, poses, mano, suelta) {
  const ctx = lienzo.getContext('2d');
  const escala = window.devicePixelRatio || 1;
  const ancho = lienzo.clientWidth;
  const alto = lienzo.clientHeight;
  if (lienzo.width !== Math.round(ancho * escala) || lienzo.height !== Math.round(alto * escala)) {
    lienzo.width = Math.round(ancho * escala);
    lienzo.height = Math.round(alto * escala);
  }
  ctx.setTransform(escala, 0, 0, escala, 0, 0);
  ctx.clearRect(0, 0, ancho, alto);
  if (!poses || !poses.tiempos.length || !video.videoWidth) return;
  const pose = posePara(poses, video.currentTime);
  if (!pose) return;
  const f = Math.min(ancho / video.videoWidth, alto / video.videoHeight);
  const dx = (ancho - video.videoWidth * f) / 2;
  const dy = (alto - video.videoHeight * f) / 2;
  const sx = (video.videoWidth / poses.ancho) * f;
  const sy = (video.videoHeight / poses.alto) * f;
  const p = (q) => [dx + q[0] * sx, dy + q[1] * sy];
  const lado = new Set(LADO[mano] || []);
  const grosor = Math.max(2.5, Math.min(ancho, alto) / 170);
  ctx.lineCap = 'round';
  for (const resaltar of [false, true]) {
    for (const [i, j] of LINEAS) {
      if (!pose[i] || !pose[j] || (lado.has(i) && lado.has(j)) !== resaltar) continue;
      const [x1, y1] = p(pose[i]);
      const [x2, y2] = p(pose[j]);
      ctx.strokeStyle = 'rgba(0, 0, 0, 0.6)';
      ctx.lineWidth = grosor + 3;
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
      ctx.strokeStyle = resaltar ? '#f07f2e' : '#f2f5f8';
      ctx.lineWidth = grosor;
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
    }
  }
  pose.forEach((q, i) => {
    if (!q || i < 5) return;
    const [x, y] = p(q);
    ctx.fillStyle = lado.has(i) ? '#f07f2e' : '#f2f5f8';
    ctx.beginPath(); ctx.arc(x, y, grosor * 0.9, 0, Math.PI * 2); ctx.fill();
  });
  if (suelta !== undefined && suelta !== null && Math.abs(video.currentTime - suelta) < 0.06) {
    ctx.font = `600 ${Math.round(grosor * 7)}px Bahnschrift, sans-serif`;
    ctx.fillStyle = '#f07f2e';
    ctx.fillText('Suelta', dx + 14, dy + alto * 0.08 + grosor * 6);
  }
}

function posePara(poses, t) {
  const { tiempos, puntos } = poses;
  let a = 0;
  let b = tiempos.length - 1;
  if (t < tiempos[0] - 0.08 || t > tiempos[b] + 0.08) return null;
  while (b - a > 1) {
    const m = (a + b) >> 1;
    if (tiempos[m] <= t) a = m; else b = m;
  }
  if (t <= tiempos[a] || a === b) return puntos[a];
  if (t >= tiempos[b]) return puntos[b];
  const f = (t - tiempos[a]) / (tiempos[b] - tiempos[a]);
  if (tiempos[b] - tiempos[a] > 0.2) return f < 0.5 ? puntos[a] : puntos[b];
  return puntos[a].map((q, i) => {
    const r = puntos[b][i];
    if (!q || !r) return f < 0.5 ? q : r;
    return [q[0] + (r[0] - q[0]) * f, q[1] + (r[1] - q[1]) * f];
  });
}

// ------------------------------------------------------------ monitor con una o dos pantallas

class Monitor {
  constructor(caja, controles) {
    this.caja = caja;
    this.controles = controles;
    this.pantallas = [];
    this.tramo = null;
    this.armarControles();
    const ciclo = () => { this.cuadro(); requestAnimationFrame(ciclo); };
    requestAnimationFrame(ciclo);
  }

  armarControles() {
    this.boton = crear('button', { clase: 'redondo', 'aria-label': 'Reproducir', onclick: () => this.alternar() }, '▶');
    this.rango = crear('input', { type: 'range', min: '0', max: '1', step: '0.001', value: '0', 'aria-label': 'Posicion del video' });
    this.rango.addEventListener('input', () => {
      this.tramo = null;
      this.pausar();
      this.maestro.currentTime = Number(this.rango.value);
    });
    this.marca = crear('span', { clase: 'marca-suelta', hidden: true, title: 'Suelta' });
    this.hora = crear('output', { clase: 'hora', texto: '0,00 s' });
    this.velocidades = crear('div', { clase: 'conmutador', role: 'group', 'aria-label': 'Velocidad' },
      [0.25, 0.5, 1].map((v) => crear('button', {
        'data-v': String(v), 'aria-pressed': String(v === 0.5),
        onclick: (e) => this.velocidad(Number(e.currentTarget.dataset.v)),
      }, `x${String(v).replace('.', ',')}`)));
    this.controles.replaceChildren(this.boton, crear('div', { clase: 'pista' }, this.rango, this.marca),
      this.hora, this.velocidades);
  }

  get maestro() { return this.pantallas[0] && this.pantallas[0].video; }

  vaciar() {
    this.pantallas.forEach((p) => { p.video.pause(); p.video.removeAttribute('src'); p.video.srcObject = null; p.nodo.remove(); });
    this.pantallas = [];
    this.tramo = null;
    this.controles.hidden = true;
  }

  // camaras: [{src | flujo, poses, mano, suelta, rotulo}]
  mostrar(camaras, { controles = true, velocidad = 0.5 } = {}) {
    this.vaciar();
    for (const c of camaras) {
      const video = crear('video', { playsinline: true, muted: true });
      video.muted = true;
      const lienzo = crear('canvas', { 'aria-hidden': 'true' });
      const nodo = crear('div', { clase: 'pantalla' }, video, lienzo,
        c.rotulo ? crear('p', { clase: 'rotulo' }, ...c.rotulo) : null);
      if (c.flujo) { video.srcObject = c.flujo; video.play(); } else video.src = c.src;
      this.caja.append(nodo);
      this.pantallas.push({ nodo, video, lienzo, poses: c.poses, mano: c.mano, suelta: c.suelta });
    }
    const s0 = this.pantallas[0] && this.pantallas[0].suelta;
    this.pantallas.forEach((p) => { p.desfase = (p.suelta ?? 0) - (s0 ?? 0); });
    this.controles.hidden = !controles;
    if (controles && this.maestro) {
      this.velocidad(velocidad);
      this.maestro.addEventListener('loadedmetadata', () => {
        this.rango.max = String(this.maestro.duration);
        this.rango.step = '0.001';
        if (s0 !== undefined && s0 !== null) {
          this.marca.hidden = false;
          this.marca.style.left = `${(s0 / this.maestro.duration) * 100}%`;
        } else this.marca.hidden = true;
      }, { once: true });
      this.maestro.addEventListener('play', () => { this.boton.textContent = '❚❚'; });
      this.maestro.addEventListener('pause', () => { this.boton.textContent = '▶'; });
      this.maestro.addEventListener('ended', () => { this.maestro.currentTime = 0; this.reproducir(); });
    }
  }

  repetir(inicio, fin) {
    if (!this.maestro) return;
    this.tramo = [Math.max(0, inicio), fin];
    this.maestro.currentTime = this.tramo[0];
    this.reproducir();
  }

  reproducir() { this.pantallas.forEach((p) => p.video.play().catch(() => {})); }
  pausar() { this.pantallas.forEach((p) => p.video.pause()); }
  alternar() { if (!this.maestro) return; if (this.maestro.paused) this.reproducir(); else this.pausar(); }

  velocidad(v) {
    this.pantallas.forEach((p) => { p.video.playbackRate = v; });
    $$('button', this.velocidades).forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.v) === v)));
  }

  cuadro() {
    const m = this.maestro;
    if (!m) return;
    if (this.tramo && !m.paused && m.currentTime >= this.tramo[1]) m.currentTime = this.tramo[0];
    for (const [i, p] of this.pantallas.entries()) {
      if (i > 0 && !p.video.srcObject && p.video.readyState >= 1) {
        const objetivo = Math.min(Math.max(0, m.currentTime + p.desfase), p.video.duration || Infinity);
        if (Math.abs(p.video.currentTime - objetivo) > (m.paused ? 0.01 : 0.12)) p.video.currentTime = objetivo;
        if (p.video.paused !== m.paused) { if (m.paused) p.video.pause(); else p.video.play().catch(() => {}); }
      }
      dibujarEsqueleto(p.video, p.lienzo, p.poses, p.mano, p.suelta);
    }
    if (!m.srcObject && document.activeElement !== this.rango) this.rango.value = String(m.currentTime);
    this.hora.textContent = seg(m.currentTime || 0);
  }
}

// ------------------------------------------------------------ lista de chequeos

// grupos: {perfil: {lista, nota}, atras: {lista, nota}} (lista null = esa camara no esta)
function renderLista(panel, { grupos = {}, titulo, esperado = {} } = {}) {
  panel.replaceChildren();
  const todos = Object.values(grupos).flatMap((g) => (g && g.lista) || []);
  const n = todos.filter((c) => c.estado === 'corregir').length;
  const ok = todos.filter((c) => c.estado === 'ok').length;
  const na = todos.filter((c) => c.estado === 'NA').length;
  let cabeza = 'Esperando un tiro';
  if (todos.length) cabeza = n ? `${n} ${n === 1 ? 'cosa' : 'cosas'} para corregir` : ok ? 'Todo en rango' : 'Sin veredicto';
  if (titulo) panel.append(crear('p', { clase: 'bajada', texto: titulo }));
  panel.append(crear('h2', { clase: `titular${todos.length ? '' : ' apagado'}`, texto: cabeza }));
  if (todos.length) {
    const partes = [];
    if (ok) partes.push(`${ok} en rango`);
    if (na) partes.push(`${na} sin veredicto`);
    if (partes.length) panel.append(crear('p', { clase: 'bajada', texto: partes.join(', ') }));
  }
  for (const vista of ['perfil', 'atras']) {
    const grupo = grupos[vista];
    const porClave = Object.fromEntries(((grupo && grupo.lista) || []).map((c) => [c.clave, c]));
    const encabezado = grupo && grupo.nota ? `${GRUPOS[vista]}: ${grupo.nota}` : GRUPOS[vista];
    panel.append(crear('div', { clase: 'grupo-vista' },
      crear('h3', { texto: encabezado }),
      crear('ul', { clase: 'chequeos' }, CATALOGO.filter((c) => c.vista === vista).map((c) => {
        const r = porClave[c.clave];
        const esEsperado = esperado[vista] === c.clave;
        if (!r) {
          return crear('li', { clase: `chequeo${esEsperado ? ' esperado' : ''}` },
            crear('span', { clase: 'chequeo-nombre', texto: c.nombre }), crear('span', { clase: 'chequeo-medida', texto: '-' }));
        }
        const detalle = (r.detalle || '').split('\n').filter((l) => !/^\s*cuadro \d+/i.test(l)).join('\n').trim();
        const mostrar = detalle && (r.estado !== 'ok' || !/^dentro del rango$/i.test(detalle));
        return crear('li', { clase: `chequeo${esEsperado ? ' esperado' : ''}`, 'data-estado': r.estado },
          crear('span', { clase: 'chequeo-nombre', texto: c.nombre }),
          crear('span', { clase: 'chequeo-medida', texto: r.medida || '' }),
          mostrar ? crear('span', { clase: 'chequeo-detalle', texto: detalle }) : null,
          esEsperado ? crear('span', { clase: 'esperado-nota', texto: 'Este es el error que se hizo a proposito' }) : null);
      }))));
  }
}

// ------------------------------------------------------------ pestanas

function activarPestana(nombre) {
  for (const b of $$('[role="tab"]')) {
    const activa = b.getAttribute('aria-controls') === nombre;
    b.setAttribute('aria-selected', String(activa));
    $(`#${b.getAttribute('aria-controls')}`).hidden = !activa;
  }
  if (nombre === 'pruebas') Pruebas.cargar();
  if (location.hash !== `#${nombre}`) history.replaceState(null, '', `#${nombre}`);
}

// ------------------------------------------------------------ Video: el producto

const Video = (() => {
  const monitor = new Monitor($('#monitor-video'), $('#controles-video'));
  const caja = $('#monitor-video');
  const estado = { subidos: [], grabadores: [], analizando: false };
  const camaras = () => Number($('input[name="camaras"]:checked').value);
  const aviso = (texto, error = false) => { $('#estado').textContent = texto; $('#estado').classList.toggle('error', error); };

  function actualizarBotones() {
    const listos = estado.subidos.length === camaras();
    $('#analizar').disabled = !listos || estado.analizando || estado.grabadores.length > 0;
    $('#reiniciar').disabled = !estado.subidos.length && !estado.grabadores.length;
    $('#dispositivo-2').hidden = camaras() < 2;
  }

  function previa() {
    $('#vacio-video').hidden = estado.subidos.length > 0;
    monitor.mostrar(estado.subidos.map((s, i) => ({
      src: s.video, rotulo: estado.subidos.length > 1 ? [crear('b', { texto: `Camara ${i + 1}` })] : null,
    })), { velocidad: 1 });
    renderLista($('#lista-video'));
  }

  async function subir(blob, nombre) {
    const datos = await pedir('/api/videos', { method: 'POST', body: blob, headers: { 'X-Nombre': encodeURIComponent(nombre) } });
    estado.subidos.push(datos);
  }

  async function subirVarios(lista) {
    const faltan = camaras() - estado.subidos.length;
    if (faltan <= 0) { aviso('Ya estan los videos. Para cambiarlos, saca el video y reinicia.', true); return; }
    const tomados = lista.slice(0, faltan);
    aviso(tomados.length > 1 ? 'Preparando los videos...' : 'Preparando el video...');
    try {
      for (const item of tomados) await subir(item.blob, item.nombre);
      const restan = camaras() - estado.subidos.length;
      aviso(restan ? `Falta el video de la camara ${estado.subidos.length + 1}.` : 'Listo para analizar.');
      previa();
    } catch (error) {
      aviso(`No se pudo usar el video: ${error.message}`, true);
    }
    actualizarBotones();
  }

  async function listarDispositivos() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
    const lista = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === 'videoinput');
    ['#dispositivo-1', '#dispositivo-2'].forEach((sel, k) => {
      const nodo = $(sel);
      const previo = nodo.value;
      nodo.replaceChildren(...lista.map((d, i) => crear('option', { value: d.deviceId, texto: d.label || `Camara ${i + 1}` })));
      if (previo && lista.some((d) => d.deviceId === previo)) nodo.value = previo;
      else if (lista[k]) nodo.value = lista[k].deviceId;
    });
    $('#opcion-dispositivos').hidden = !lista.length;
  }

  async function alternarGrabacion() {
    const boton = $('#grabar');
    if (estado.grabadores.length) { estado.grabadores.forEach((g) => g.stop()); return; }
    const n = camaras() - estado.subidos.length;
    if (n <= 0) { aviso('Ya estan los videos. Para cambiarlos, saca el video y reinicia.', true); return; }
    const ids = [$('#dispositivo-1').value, $('#dispositivo-2').value].slice(estado.subidos.length, estado.subidos.length + n);
    if (n === 2 && ids[0] && ids[0] === ids[1]) { aviso('Elegi dos camaras distintas.', true); return; }
    let flujos;
    try {
      flujos = await Promise.all(ids.map((id) => navigator.mediaDevices.getUserMedia({
        video: { deviceId: id ? { exact: id } : undefined, width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 60 } },
        audio: false,
      })));
    } catch (error) {
      aviso(`No se pudo abrir la camara: ${error.message}`, true);
      return;
    }
    listarDispositivos();
    const tipo = ['video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm'].find((t) => MediaRecorder.isTypeSupported(t));
    const piezas = flujos.map(() => []);
    let pendientes = flujos.length;
    $('#vacio-video').hidden = true;
    monitor.mostrar(flujos.map((flujo, i) => ({ flujo, rotulo: flujos.length > 1 ? [crear('b', { texto: `Camara ${i + 1}` })] : null })),
      { controles: false });
    estado.grabadores = flujos.map((flujo, i) => {
      const g = new MediaRecorder(flujo, { mimeType: tipo, videoBitsPerSecond: 12000000 });
      g.ondataavailable = (e) => { if (e.data.size) piezas[i].push(e.data); };
      g.onstop = async () => {
        flujo.getTracks().forEach((t) => t.stop());
        pendientes -= 1;
        if (pendientes) return;
        clearInterval(estado.reloj);
        estado.grabadores = [];
        $('#grabando').hidden = true;
        boton.textContent = 'Grabar';
        boton.classList.remove('grabando-ya');
        await subirVarios(piezas.map((p, k) => ({ blob: new Blob(p, { type: 'video/webm' }), nombre: `camara-${k + 1}.webm` })));
      };
      g.start(250);
      return g;
    });
    const inicio = performance.now();
    $('#grabando').hidden = false;
    estado.reloj = setInterval(() => {
      const s = Math.floor((performance.now() - inicio) / 1000);
      $('#reloj-grabacion').textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
    }, 250);
    boton.textContent = 'Terminar de grabar';
    boton.classList.add('grabando-ya');
    aviso('Grabando. Un solo tiro por video, con unos segundos antes de tirar.');
    actualizarBotones();
  }

  async function analizar() {
    if (estado.analizando || estado.subidos.length !== camaras()) return;
    estado.analizando = true;
    actualizarBotones();
    const mano = $('input[name="mano"]:checked').value;
    const inicio = performance.now();
    const tic = () => {
      const s = (performance.now() - inicio) / 1000;
      aviso(`${MENSAJES[Math.min(MENSAJES.length - 1, Math.floor(s / 12))]}... ${Math.floor(s)} s`);
    };
    tic();
    const reloj = setInterval(tic, 500);
    try {
      const datos = await pedir('/api/analisis', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ids: estado.subidos.map((s) => s.id), mano }),
      });
      mostrarResultado(datos);
      aviso(`Analizado en ${seg(datos.segundos)}.`);
    } catch (error) {
      aviso(error.message, true);
    } finally {
      clearInterval(reloj);
      estado.analizando = false;
      actualizarBotones();
    }
  }

  function mostrarResultado(datos) {
    const grupos = {};
    datos.camaras.forEach((c, i) => {
      const g = GRUPO_DE[c.vista];
      const nota = `${datos.camaras.length > 1 ? `camara ${i + 1}, ` : ''}filma ${ANGULO[c.vista]}`;
      if (!grupos[g]) grupos[g] = { lista: c.chequeos, nota };
    });
    renderLista($('#lista-video'), { grupos });
    monitor.mostrar(datos.camaras.map((c, i) => ({
      src: c.video, poses: c.poses, mano: datos.mano, suelta: c.suelta,
      rotulo: [crear('b', { texto: datos.camaras.length > 1 ? `Camara ${i + 1} ` : '' }),
        `filma ${ANGULO[c.vista]}, suelta en ${seg(c.suelta)}${c.metodo_suelta === 'pose' ? ' (sin ver la pelota)' : ''}`],
    })));
    const s = datos.camaras[0].suelta;
    monitor.repetir(s - 2.2, s + 0.7);
  }

  async function reiniciar() {
    estado.grabadores.forEach((g) => { g.onstop = null; g.stop(); g.stream.getTracks().forEach((t) => t.stop()); });
    estado.grabadores = [];
    clearInterval(estado.reloj);
    $('#grabando').hidden = true;
    $('#grabar').textContent = 'Grabar';
    $('#grabar').classList.remove('grabando-ya');
    const ids = estado.subidos.map((s) => s.id);
    estado.subidos = [];
    monitor.vaciar();
    $('#vacio-video').hidden = false;
    renderLista($('#lista-video'));
    aviso('');
    actualizarBotones();
    await Promise.all(ids.map((id) => fetch(`/api/videos/${id}`, { method: 'DELETE' }).catch(() => {})));
  }

  function iniciar() {
    renderLista($('#lista-video'));
    $('#grabar').addEventListener('click', alternarGrabacion);
    $('#analizar').addEventListener('click', analizar);
    $('#reiniciar').addEventListener('click', reiniciar);
    $('#archivo').addEventListener('change', (e) => {
      const lista = [...e.target.files].map((f) => ({ blob: f, nombre: f.name }));
      e.target.value = '';
      if (lista.length) subirVarios(lista);
    });
    for (const ev of ['dragenter', 'dragover']) caja.addEventListener(ev, (e) => { e.preventDefault(); caja.classList.add('arrastrando'); });
    for (const ev of ['dragleave', 'drop']) caja.addEventListener(ev, () => caja.classList.remove('arrastrando'));
    caja.addEventListener('drop', (e) => {
      e.preventDefault();
      const lista = [...e.dataTransfer.files].map((f) => ({ blob: f, nombre: f.name }));
      if (lista.length) subirVarios(lista);
    });
    $$('input[name="camaras"]').forEach((r) => r.addEventListener('change', () => {
      if (estado.subidos.length > camaras()) aviso('Hay mas videos que camaras: saca el video y reinicia.', true);
      else if (estado.subidos.length && estado.subidos.length < camaras()) aviso(`Falta el video de la camara ${estado.subidos.length + 1}.`);
      actualizarBotones();
    }));
    document.addEventListener('keydown', (e) => {
      if ($('#video').hidden || e.target.closest('input, select, button')) return;
      if (e.key === ' ') { e.preventDefault(); monitor.alternar(); }
    });
    listarDispositivos();
    actualizarBotones();
  }

  return { iniciar };
})();

// ------------------------------------------------------------ Pruebas

const Pruebas = (() => {
  const monitor = new Monitor($('#monitor-pruebas'), $('#controles-pruebas'));
  let datos = null;
  let cargando = null;
  let elegido = null;

  const estadoDe = (lista, clave) => { const i = (lista || []).find((c) => c.clave === clave); return i ? i.estado : null; };

  function clasificar(tiro) {
    const vistas = ['perfil', 'atras'].filter((v) => tiro.resultados[v]);
    if (!vistas.length) return { res: 'falta' };
    const esperado = ESPERADO[tiro.consigna] || {};
    for (const [v, clave] of Object.entries(esperado)) {
      if (!tiro.resultados[v]) continue;
      const e = estadoDe(tiro.resultados[v], clave);
      if (e === 'corregir') return { res: 'detectado' };
      if (e === 'NA' || e === null) return { res: 'na' };
      return { res: 'omitido' };
    }
    const n = vistas.reduce((k, v) => k + tiro.resultados[v].filter((c) => c.estado === 'corregir').length, 0);
    return n ? { res: 'marcado', extra: n } : { res: 'limpio' };
  }

  function renderSelector() {
    const caja = $('#selector-tiros');
    caja.replaceChildren();
    const tandas = new Map();
    datos.tiros.forEach((t) => { if (!tandas.has(t.tanda)) tandas.set(t.tanda, []); tandas.get(t.tanda).push(t); });
    for (const [numero, tiros] of tandas) {
      const normal = tiros.every((t) => t.consigna === 'Tiro normal');
      caja.append(crear('div', { clase: 'tanda' },
        crear('div', { clase: 'tanda-nombre' }, crear('b', { texto: `Tanda ${numero}` }),
          `${tiros[0].tirador}, mano ${tiros[0].mano}, ${normal ? 'tiros normales' : 'errores a proposito'}`),
        crear('div', { clase: 'tiros' }, tiros.map((t) => {
          const { res, extra } = clasificar(t);
          return crear('button', {
            clase: 'tiro', 'data-res': res, 'aria-pressed': String(elegido === t.id), disabled: res === 'falta',
            title: `${t.id}: ${t.consigna}`, onclick: () => abrir(t.id),
          }, String(t.tiro), extra ? crear('span', { clase: 'extra', texto: String(extra) }) : null);
        }))));
    }
    caja.append(crear('p', {
      clase: 'leyenda',
      texto: 'Relleno naranja: marco el error hecho a proposito. Borde naranja: no lo marco. Borde verde: sin correcciones '
        + '(el numero chico cuenta las que dio). Punteado: sin veredicto. Apagado: sin analizar.',
    }));
  }

  function renderResumen() {
    const caja = $('#resumen-pruebas');
    caja.replaceChildren();
    const hay = datos.tiros.some((t) => t.resultados.perfil || t.resultados.atras);
    if (!hay) {
      caja.append(crear('div', { clase: 'vacio-calculo' },
        crear('p', { texto: 'Todavia no hay tiros analizados. Se calculan una sola vez, mejor en una compu con placa de video:' }),
        crear('p', {}, crear('code', { texto: 'python scripts\\app_demo.py precalcular --dispositivo cuda' }))));
      return;
    }
    const errores = crear('div', {}, crear('h3', { texto: 'Errores hechos a proposito' }),
      crear('p', { clase: 'ayuda', texto: 'Cada pelota es un tiro. Llena: el sistema marco el error.' }));
    for (const f of datos.resumen.consignas) {
      const tiros = datos.tiros.filter((t) => t.consigna === f.consigna);
      const notas = [`Deberia marcar: ${(NOMBRE[f.chequeo] || f.chequeo).toLowerCase()}, ${GRUPOS[f.vista].toLowerCase()}`];
      if (f.sin_veredicto) notas.push(`${f.sin_veredicto} sin veredicto`);
      if (f.tiros - f.analizados) notas.push(`${f.tiros - f.analizados} sin analizar`);
      errores.append(crear('div', { clase: 'fila-error' },
        crear('span', { clase: 'que', texto: f.consigna }),
        crear('span', { clase: 'cuenta' }, f.analizados ? String(f.detectados) : '-', crear('small', { texto: ` de ${f.analizados}` })),
        crear('span', { clase: 'como', texto: notas.join('. ') }),
        crear('span', { clase: 'pelotas', 'aria-hidden': 'true' }, tiros.map((t) => {
          const e = t.resultados[f.vista] ? estadoDe(t.resultados[f.vista], f.chequeo) : undefined;
          return crear('i', { clase: e === 'corregir' ? 'si' : e === 'NA' || e === null ? 'na' : e === undefined ? 'falta' : '', title: t.id });
        }))));
    }
    const normales = crear('div', {}, crear('h3', { texto: 'Correcciones en tiros normales' }),
      crear('p', { clase: 'ayuda', texto: 'En un tiro normal no deberia aparecer ninguna.' }));
    const lista = crear('ul', { clase: 'falsas' });
    [...datos.resumen.normales].filter((f) => f.analizados)
      .sort((a, b) => b.correcciones / b.analizados - a.correcciones / a.analizados)
      .forEach((f) => lista.append(crear('li', {},
        crear('span', { texto: `${NOMBRE[f.chequeo] || f.chequeo}, ${f.vista === 'perfil' ? 'de perfil' : 'desde atras'}` }),
        crear('span', { clase: `cuenta${f.correcciones / f.analizados > 0.2 ? ' alta' : ''}`, texto: `${f.correcciones} de ${f.analizados}` }))));
    normales.append(lista);
    const s = datos.resumen.suelta || { tiros: 0 };
    const suelta = crear('div', {}, crear('h3', { texto: 'Suelta detectada sola' }),
      crear('p', { clase: 'ayuda', texto: 'Comparada con la marca hecha a mano en el registro de la grabacion.' }),
      s.tiros ? [
        crear('p', { clase: 'cifra' }, String(s.cerca), crear('small', { texto: ` de ${s.tiros} videos a menos de 100 ms` })),
        crear('p', { clase: 'ayuda', texto: `Error tipico: ${s.mediana_ms} ms (unos ${Math.round(s.mediana_ms / 16.7)} cuadros a 60 por segundo).` }),
      ] : crear('p', { clase: 'ayuda', texto: 'Todavia sin datos.' }));
    caja.append(errores, normales, suelta);
  }

  async function abrir(id) {
    elegido = id;
    renderSelector();
    try {
      const t = await pedir(`/api/pruebas/${encodeURIComponent(id)}`);
      const presentes = ['perfil', 'atras'].filter((v) => t.camaras[v]);
      $('#vacio-pruebas').hidden = presentes.length > 0;
      monitor.mostrar(presentes.map((v) => {
        const c = t.camaras[v];
        const detectada = c.vista_detectada && GRUPO_DE[c.vista_detectada] !== v ? ` (el sistema la vio ${ANGULO[c.vista_detectada]})` : '';
        return {
          src: c.video, poses: c.poses, mano: c.mano, suelta: c.suelta_registro ?? c.suelta,
          rotulo: [crear('b', { texto: v === 'perfil' ? 'De perfil' : 'Desde atras' }), detectada],
        };
      }));
      const grupos = {};
      presentes.forEach((v) => {
        const c = t.camaras[v];
        const error = Math.round(Math.abs(c.suelta - c.suelta_registro) * 1000);
        grupos[v] = { lista: c.chequeos, nota: `suelta detectada a ${error} ms de la marcada` };
      });
      renderLista($('#lista-pruebas'), { grupos, titulo: `${t.id}: ${t.consigna}`, esperado: t.esperado });
      const s = presentes.length ? (t.camaras[presentes[0]].suelta_registro ?? t.camaras[presentes[0]].suelta) : 0;
      monitor.repetir(s - 2.5, s + 1.2);
    } catch (error) {
      $('#lista-pruebas').replaceChildren(crear('p', { clase: 'estado error', texto: error.message }));
    }
  }

  async function cargar() {
    if (datos) return;
    if (!cargando) {
      cargando = pedir('/api/pruebas').then((d) => { datos = d; renderSelector(); renderResumen(); })
        .catch((error) => { cargando = null; $('#resumen-pruebas').replaceChildren(crear('p', { clase: 'estado error', texto: error.message })); });
    }
    await cargando;
  }

  function iniciar() {
    renderLista($('#lista-pruebas'));
    document.addEventListener('keydown', (e) => {
      if ($('#pruebas').hidden || e.target.closest('input, select, button')) return;
      if (e.key === ' ') { e.preventDefault(); monitor.alternar(); }
    });
  }

  return { iniciar, cargar };
})();

// ------------------------------------------------------------ arranque

$$('[role="tab"]').forEach((b) => b.addEventListener('click', () => activarPestana(b.getAttribute('aria-controls'))));
Video.iniciar();
Pruebas.iniciar();
activarPestana(location.hash === '#pruebas' ? 'pruebas' : 'video');
