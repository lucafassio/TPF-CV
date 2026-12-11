'use strict';

// ------------------------------------------------------------ catalogo

const CATALOGO = [
  ['rodilla', 'Flexion de rodillas al bajar la cadera', 'perfil'],
  ['muneca', 'Mano firme', 'perfil'],
  ['codo-armado', 'Codo en el armado', 'perfil'],
  ['codo-estirado', 'Codo estirado', 'perfil'],
  ['hombro-90', 'Hombro a 90 grados con pelota arriba', 'perfil'],
  ['brazo-final', 'Altura final del brazo al soltar la pelota', 'perfil'],
  ['arranque-coordinado', 'Arranque coordinado', 'perfil'],
  ['llegada-coordinada', 'Subida coordinada', 'perfil'],
  ['liberacion-frente', 'Altura de liberacion', 'perfil'],
  ['tronco-quebrado', 'Torso adelantado al soltar la pelota', 'perfil'],
  ['cuerpo-inclinado', 'Inclinacion del cuerpo', 'perfil'],
  ['pie-adelantado', 'Pie adelantado', 'perfil'],
  ['codo-cuerpo', 'Distancia lateral del codo al cuerpo', 'atras'],
  ['antebrazo', 'Antebrazo alineado', 'atras'],
  ['brazo-aro', 'Brazo derecho al aro', 'atras'],
  ['apertura-pies', 'Apertura de pies', 'atras'],
  ['dedos-separados', 'Dedos separados', 'atras'],
  ['dedo-medio', 'Dedo medio sobre la pelota', 'atras'],
  ['mano-apoyo', 'Mano y brazo de apoyo', 'atras'],
].map(([clave, nombre, vista]) => ({ clave, nombre, vista }));
const GRUPOS = { perfil: 'Camara lateral', atras: 'Camara trasera' };
const CAMARA = { perfil: 'lateral', atras: 'trasera' };
const TIRADORES = { P1: 'Lauti', P2: 'Fran', P3: 'Luca' };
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

function dibujarEsqueleto(video, lienzo, poses, mano) {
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
    this.hora = crear('output', { clase: 'hora', texto: '0,00 s' });
    this.velocidades = crear('div', { clase: 'conmutador', role: 'group', 'aria-label': 'Velocidad' },
      [0.25, 0.5, 1].map((v) => crear('button', {
        'data-v': String(v), 'aria-pressed': String(v === 0.5),
        onclick: (e) => this.velocidad(Number(e.currentTarget.dataset.v)),
      }, `x${String(v).replace('.', ',')}`)));
    this.controles.replaceChildren(this.boton, crear('div', { clase: 'pista' }, this.rango),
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
      if (c.flujo) { video.srcObject = c.flujo; video.play().catch(() => {}); } else video.src = c.src;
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
      dibujarEsqueleto(p.video, p.lienzo, p.poses, p.mano);
    }
    if (!m.srcObject && document.activeElement !== this.rango) this.rango.value = String(m.currentTime);
    this.hora.textContent = seg(m.currentTime || 0);
  }
}

// ------------------------------------------------------------ lista de chequeos

// grupos: {perfil: {lista}, atras: {lista}} (sin grupo = esa camara no esta)
// Sin resultados muestra solo "Esperando un tiro"; con resultados, tres secciones:
// correcciones (cruz roja), notas (tick verde) y sin confirmar (lo que no se pudo medir).
function renderLista(panel, { grupos = {}, esperado = {} } = {}) {
  panel.replaceChildren();
  if (!Object.values(grupos).some((g) => g && g.lista)) {
    panel.append(crear('h2', { clase: 'titular apagado', texto: 'Esperando un tiro' }));
    return;
  }
  const filas = { corregir: [], ok: [], dudosa: [] };
  for (const vista of ['perfil', 'atras']) {
    const catalogo = CATALOGO.filter((c) => c.vista === vista);
    const grupo = grupos[vista];
    if (!grupo || !grupo.lista) {
      filas.dudosa.push(fila('dudosa', `Chequeos de la ${GRUPOS[vista].toLowerCase()} (${catalogo.length})`, null,
        'Falta esa camara'));
      continue;
    }
    const porClave = Object.fromEntries(grupo.lista.map((c) => [c.clave, c]));
    for (const c of catalogo) {
      const r = porClave[c.clave];
      const esEsperado = esperado[vista] === c.clave;
      if (!r) { filas.dudosa.push(fila('dudosa', c.nombre, vista, 'Sin resultado', '', esEsperado)); continue; }
      const detalle = (r.detalle || '').split('\n').filter((l) => !/^\s*cuadro \d+/i.test(l)).join('\n').trim();
      if (r.estado === 'corregir') filas.corregir.push(fila('corregir', c.nombre, vista, r.medida, detalle, esEsperado));
      else if (r.estado === 'ok') filas.ok.push(fila('ok', c.nombre, vista, r.medida, '', esEsperado, detalle));
      else {
        const motivo = r.estado === 'prueba' ? 'Experimental' : 'Sin veredicto';
        const detalleVisible = r.estado === 'NA' && ['brazo-aro', 'codo-estirado', 'liberacion-frente'].includes(c.clave)
          ? detalle : '';
        filas.dudosa.push(fila('dudosa', c.nombre, vista, [motivo, r.medida].filter(Boolean).join(' · '),
          detalleVisible, esEsperado, detalle));
      }
    }
  }
  panel.append(crear('h2', { clase: 'seccion', texto: 'Correcciones:' }),
    filas.corregir.length ? crear('ul', { clase: 'chequeos' }, filas.corregir) : crear('p', { clase: 'ninguna', texto: 'Ninguna' }));
  if (filas.ok.length) panel.append(crear('h2', { clase: 'seccion', texto: 'Notas:' }), crear('ul', { clase: 'chequeos' }, filas.ok));
  if (filas.dudosa.length) panel.append(crear('h2', { clase: 'seccion', texto: 'Sin confirmar:' }), crear('ul', { clase: 'chequeos' }, filas.dudosa));
}

const ICONO = { corregir: '✕', ok: '✓', dudosa: '?' };

function fila(tipo, nombre, vista, medida, detalle = '', esEsperado = false, ayuda = '') {
  return crear('li', { clase: `chequeo${esEsperado ? ' esperado' : ''}`, 'data-tipo': tipo, title: ayuda || detalle || null },
    crear('span', { clase: 'icono', 'aria-label': { corregir: 'Corregir', ok: 'Bien', dudosa: 'Dudosa' }[tipo], texto: ICONO[tipo] }),
    crear('span', { clase: 'chequeo-nombre' }, nombre, vista ? crear('span', { clase: 'camara', texto: CAMARA[vista] }) : null),
    crear('span', { clase: 'chequeo-medida', texto: medida || '' }),
    detalle ? crear('span', { clase: 'chequeo-detalle', texto: detalle }) : null,
    esEsperado ? crear('span', { clase: 'esperado-nota', texto: 'Error hecho a proposito' }) : null);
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

const SIN_CAMARA = '-';

const Video = (() => {
  const monitor = new Monitor($('#monitor-video'), $('#controles-video'));
  const caja = $('#monitor-video');
  // vivas: camaras abiertas en vivo [{id, flujo}], una por cada video que falta.
  // Se ven siempre; grabar solo prende el MediaRecorder sobre esos mismos flujos.
  const estado = { subidos: [], grabadores: [], vivas: [], grabadas: [], analizando: false, conResultado: false, apertura: 0 };
  const camaras = () => Number($('input[name="camaras"]:checked').value);
  const aviso = (texto, error = false) => { $('#estado').textContent = texto; $('#estado').classList.toggle('error', error); };

  function actualizarBotones() {
    const listos = estado.subidos.length === camaras();
    $('#analizar').disabled = !listos || estado.analizando || estado.grabadores.length > 0;
    $('#reiniciar').disabled = !estado.subidos.length && !estado.grabadores.length;
    // el lugar de la camara 2 queda reservado para que el monitor no cambie de tamano
    $('#opcion-dispositivo-2').hidden = !estado.hayDispositivos;
    $('#opcion-dispositivo-2').classList.toggle('invisible', camaras() < 2);
  }

  // Monitor: videos ya tomados + camaras en vivo para los que faltan
  function previa() {
    if (estado.conResultado) return;
    const total = estado.subidos.length + estado.vivas.length;
    const rotulo = (i, extra) => (total > 1 ? [crear('b', { texto: `Camara ${i + 1}` }), extra] : extra ? [extra] : null);
    $('#vacio-video').hidden = total > 0;
    monitor.mostrar([
      ...estado.subidos.map((s, i) => ({ src: s.video, rotulo: rotulo(i, null) })),
      ...estado.vivas.map((v, k) => ({ flujo: v.flujo, rotulo: rotulo(estado.subidos.length + k, total > 1 ? ' (en vivo)' : null) })),
    ], { velocidad: 1, controles: estado.vivas.length === 0 });
    renderLista($('#lista-video'));
  }

  // Camaras a tener en vivo: las elegidas (sin las puestas en "-" ni las que ya grabaron),
  // como mucho tantas como videos falten; el resto de los videos se sube como archivo.
  function idsFaltantes() {
    const n = Math.max(0, camaras() - estado.subidos.length);
    const elegidas = [$('#dispositivo-1').value, $('#dispositivo-2').value].slice(0, camaras())
      .filter((id) => id !== SIN_CAMARA && !estado.grabadas.includes(id));
    return n ? elegidas.slice(-n) : [];
  }

  function cerrarCamaras() {
    estado.apertura += 1;
    estado.vivas.forEach((v) => v.flujo.getTracks().forEach((t) => t.stop()));
    estado.vivas = [];
  }

  // Deja abiertas en vivo las camaras que faltan grabar: reusa las que ya estan
  // abiertas en la camara elegida, apaga las que sobran y abre las que faltan.
  async function abrirCamaras() {
    if (estado.grabadores.length || estado.conResultado) return;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !estado.hayDispositivos) {
      cerrarCamaras(); previa(); return;
    }
    let ids = idsFaltantes();
    if (ids.length === 2 && ids[0] && ids[0] === ids[1]) {
      aviso('Elegi dos camaras distintas.', true);
      ids = ids.slice(0, 1);
    }
    const apagar = (f) => f.getTracks().forEach((t) => t.stop());
    const libres = estado.vivas.filter((v) => v.flujo.getVideoTracks().some((t) => t.readyState === 'live'));
    const plan = ids.map((id) => {
      const k = libres.findIndex((v) => !id || v.id === id);
      return k < 0 ? null : libres.splice(k, 1)[0];
    });
    const sobran = estado.vivas.filter((v) => !plan.includes(v));
    if (plan.every(Boolean) && !sobran.length) { estado.vivas = plan; previa(); return; }
    estado.apertura += 1;
    const turno = estado.apertura;
    sobran.forEach((v) => apagar(v.flujo));
    estado.vivas = plan.filter(Boolean);
    try {
      for (const [k, id] of ids.entries()) {
        if (plan[k]) continue;
        const flujo = await navigator.mediaDevices.getUserMedia({
          video: { deviceId: id ? { exact: id } : undefined, width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 60 } },
          audio: false,
        });
        // si mientras se abria cambio algo (otra camara, cancelar, grabar), se descarta
        if (turno !== estado.apertura) { apagar(flujo); return; }
        const pista = flujo.getVideoTracks()[0];
        plan[k] = { flujo, id: pista.getSettings().deviceId || id || '' };
        pista.addEventListener('ended', () => abrirCamaras());
      }
    } catch (error) {
      if (turno === estado.apertura) {
        estado.vivas = plan.filter(Boolean);
        aviso(`No se pudo abrir la camara: ${error.message}`, true);
        previa();
      }
      return;
    }
    estado.vivas = plan;
    // con el permiso ya dado aparecen los nombres; los selectores quedan en la camara abierta
    await listarDispositivos();
    if (turno !== estado.apertura) return;
    estado.vivas.forEach((v, k) => {
      const sel = $(`#dispositivo-${estado.subidos.length + k + 1}`);
      if (v.id && [...sel.options].some((o) => o.value === v.id)) sel.value = v.id;
    });
    previa();
    actualizarBotones();
  }

  async function subir(blob, nombre) {
    const datos = await pedir('/api/videos', { method: 'POST', body: blob, headers: { 'X-Nombre': encodeURIComponent(nombre) } });
    estado.subidos.push(datos);
  }

  async function subirVarios(lista) {
    if (estado.grabadores.length) { aviso('Primero termina de grabar.', true); return; }
    const faltan = camaras() - estado.subidos.length;
    if (faltan <= 0) { aviso('Ya estan los videos. Para cambiarlos, toca Cancelar.', true); return; }
    const tomados = lista.slice(0, faltan);
    aviso(tomados.length > 1 ? 'Preparando los videos...' : 'Preparando el video...');
    try {
      for (const item of tomados) await subir(item.blob, item.nombre);
      const restan = camaras() - estado.subidos.length;
      if (!restan) aviso('Listo para analizar.');
      else aviso(idsFaltantes().length ? `Falta el video de la camara ${estado.subidos.length + 1}.`
        : `Falta el video de la camara ${estado.subidos.length + 1}: subilo con Subir video.`);
    } catch (error) {
      aviso(`No se pudo usar el video: ${error.message}`, true);
    }
    // con todos los videos tomados la camara se apaga; si falta alguno sigue en vivo
    if (estado.subidos.length >= camaras()) cerrarCamaras();
    previa();
    await abrirCamaras();
    actualizarBotones();
  }

  async function listarDispositivos() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
    const lista = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === 'videoinput');
    ['#dispositivo-1', '#dispositivo-2'].forEach((sel, k) => {
      const nodo = $(sel);
      const previo = nodo.value;
      nodo.replaceChildren(crear('option', { value: SIN_CAMARA, texto: '-' }),
        ...lista.map((d, i) => crear('option', { value: d.deviceId, texto: d.label || `Camara ${i + 1}` })));
      if (previo === SIN_CAMARA || (previo && lista.some((d) => d.deviceId === previo))) nodo.value = previo;
      // con una sola camara conectada, la segunda arranca en "-"
      else nodo.value = lista[k] ? lista[k].deviceId : SIN_CAMARA;
    });
    estado.hayDispositivos = lista.length > 0;
    $('#opcion-dispositivo-1').hidden = !lista.length;
    actualizarBotones();
  }

  async function alternarGrabacion() {
    const boton = $('#grabar');
    if (estado.grabadores.length) { estado.grabadores.forEach((g) => g.stop()); return; }
    const n = camaras() - estado.subidos.length;
    if (n <= 0) { aviso('Ya estan los videos. Para cambiarlos, toca Cancelar.', true); return; }
    await abrirCamaras();
    const esperadas = idsFaltantes().length;
    if (!esperadas) {
      aviso(estado.hayDispositivos ? 'No hay camara elegida: elegi una o subi el video.' : 'No se encontro ninguna camara.', true);
      return;
    }
    if (estado.vivas.length !== esperadas) {
      const ids = idsFaltantes();
      aviso(ids.length === 2 && ids[0] === ids[1] ? 'Elegi dos camaras distintas.' : 'No se pudieron abrir las camaras elegidas.', true);
      return;
    }
    if (estado.grabadores.length) return;
    const tipo = ['video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm'].find((t) => MediaRecorder.isTypeSupported(t));
    const piezas = estado.vivas.map(() => []);
    let pendientes = estado.vivas.length;
    const usadas = estado.vivas.map((v) => v.id);
    caja.classList.add('en-grabacion');
    estado.grabadores = estado.vivas.map(({ flujo }, i) => {
      const g = new MediaRecorder(flujo, { mimeType: tipo, videoBitsPerSecond: 12000000 });
      g.ondataavailable = (e) => { if (e.data.size) piezas[i].push(e.data); };
      g.onstop = async () => {
        pendientes -= 1;
        if (pendientes) return;
        terminarGrabacion();
        estado.grabadas.push(...usadas);
        await subirVarios(piezas.map((p, k) => ({
          blob: new Blob(p, { type: 'video/webm' }), nombre: `camara-${estado.subidos.length + k + 1}.webm`,
        })));
      };
      g.start(250);
      return g;
    });
    const inicio = performance.now();
    $('#reloj-grabacion').textContent = '0:00';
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

  function terminarGrabacion() {
    clearInterval(estado.reloj);
    estado.grabadores = [];
    caja.classList.remove('en-grabacion');
    $('#grabando').hidden = true;
    $('#grabar').textContent = 'Grabar';
    $('#grabar').classList.remove('grabando-ya');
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
    estado.conResultado = true;
    cerrarCamaras();
    const grupos = {};
    datos.camaras.forEach((c) => {
      const g = GRUPO_DE[c.vista];
      if (!grupos[g]) grupos[g] = { lista: c.chequeos };
    });
    renderLista($('#lista-video'), { grupos });
    monitor.mostrar(datos.camaras.map((c) => ({
      src: c.video, poses: c.poses, mano: datos.mano, suelta: c.suelta,
      rotulo: [crear('b', { texto: GRUPOS[GRUPO_DE[c.vista]] }),
        c.vista === 'oblicua' || c.vista === 'frente' ? ` (${ANGULO[c.vista]})` : ''],
    })));
    const s = datos.camaras[0].suelta;
    monitor.repetir(s - 2.2, s + 0.7);
  }

  async function reiniciar() {
    estado.grabadores.forEach((g) => { g.onstop = null; g.stop(); });
    terminarGrabacion();
    const ids = estado.subidos.map((s) => s.id);
    estado.subidos = [];
    estado.grabadas = [];
    estado.conResultado = false;
    aviso('');
    previa();
    actualizarBotones();
    abrirCamaras();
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
      if (estado.subidos.length > camaras()) aviso('Hay mas videos que camaras: toca Cancelar.', true);
      else if (estado.subidos.length && estado.subidos.length < camaras()) aviso(`Falta el video de la camara ${estado.subidos.length + 1}.`);
      actualizarBotones();
      abrirCamaras();
    }));
    ['#dispositivo-1', '#dispositivo-2'].forEach((sel) => $(sel).addEventListener('change', () => {
      if ($('#estado').classList.contains('error')) aviso('');
      abrirCamaras();
    }));
    // camara enchufada o desenchufada con la pagina abierta
    if (navigator.mediaDevices && navigator.mediaDevices.addEventListener) {
      navigator.mediaDevices.addEventListener('devicechange', async () => { await listarDispositivos(); abrirCamaras(); });
    }
    document.addEventListener('keydown', (e) => {
      if ($('#video').hidden || e.target.closest('input, select, button')) return;
      if (e.key === ' ') { e.preventDefault(); monitor.alternar(); }
    });
    actualizarBotones();
    listarDispositivos().then(abrirCamaras);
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
      caja.append(crear('div', { clase: 'tanda' },
        crear('div', { clase: 'tanda-nombre', texto: `Tanda ${numero}${TIRADORES[tiros[0].tirador] ? ` (${TIRADORES[tiros[0].tirador]})` : ''}` }),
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
          rotulo: [crear('b', { texto: GRUPOS[v] }), detectada],
        };
      }));
      const grupos = {};
      presentes.forEach((v) => { grupos[v] = { lista: t.camaras[v].chequeos }; });
      renderLista($('#lista-pruebas'), { grupos, esperado: t.esperado });
      const s = presentes.length ? (t.camaras[presentes[0]].suelta_registro ?? t.camaras[presentes[0]].suelta) : 0;
      monitor.repetir(s - 2.5, s + 1.2);
    } catch (error) {
      $('#lista-pruebas').replaceChildren(crear('p', { clase: 'estado error', texto: error.message }));
    }
  }

  async function cargar() {
    if (datos) return;
    if (!cargando) {
      cargando = pedir('/api/pruebas').then((d) => { datos = d; renderSelector(); })
        .catch((error) => { cargando = null; $('#selector-tiros').replaceChildren(crear('p', { clase: 'estado error', texto: error.message })); });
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
