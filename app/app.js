'use strict';

// ------------------------------------------------------------ constantes

const LINEAS = [[5, 7], [7, 9], [6, 8], [8, 10], [5, 6], [5, 11], [6, 12], [11, 12],
  [11, 13], [13, 15], [12, 14], [14, 16], [0, 1], [0, 2], [1, 3], [2, 4]];
const LADO = { derecha: [6, 8, 10, 12, 14, 16], izquierda: [5, 7, 9, 11, 13, 15] };
const ESPERADO = {
  'Sin flexionar las piernas': { perfil: 'rodilla' },
  'Abrir mucho el codo': { atras: 'codo-cuerpo' },
  'Soltar antes de terminar de subir': { perfil: 'llegada-coordinada' },
  'Soltar después de subir el cuerpo': { perfil: 'llegada-coordinada' },
};
const NOMBRE_VISTA = { perfil: 'de perfil', atras: 'desde atras' };
const MENSAJES_ANALISIS = [
  'Buscando al tirador en cada cuadro',
  'Estimando el esqueleto',
  'Midiendo angulos y tiempos',
  'Armando la devolucion',
];

const $ = (selector, raiz = document) => raiz.querySelector(selector);
const $$ = (selector, raiz = document) => [...raiz.querySelectorAll(selector)];
const segundos = (t) => `${t.toFixed(2).replace('.', ',')} s`;

function crear(etiqueta, atributos = {}, ...hijos) {
  const nodo = document.createElement(etiqueta);
  for (const [clave, valor] of Object.entries(atributos)) {
    if (valor === undefined || valor === null || valor === false) continue;
    if (clave === 'texto') nodo.textContent = valor;
    else if (clave === 'clase') nodo.className = valor;
    else if (clave.startsWith('on')) nodo.addEventListener(clave.slice(2), valor);
    else nodo.setAttribute(clave, valor === true ? '' : valor);
  }
  for (const hijo of hijos.flat()) if (hijo !== null && hijo !== undefined) nodo.append(hijo);
  return nodo;
}

async function pedir(url, opciones) {
  const respuesta = await fetch(url, opciones);
  let datos = null;
  try { datos = await respuesta.json(); } catch { /* sin cuerpo JSON */ }
  if (!respuesta.ok) throw new Error((datos && datos.error) || `El servidor respondio ${respuesta.status}`);
  return datos;
}

// ------------------------------------------------------------ esqueleto sobre el video

class Escenario {
  constructor(video, lienzo) {
    this.video = video;
    this.lienzo = lienzo;
    // El marco toma la forma del video (vertical u horizontal) para no dejar bandas vacias.
    video.addEventListener('loadedmetadata', () => {
      if (video.videoWidth) video.parentElement.style.setProperty('--forma', `${video.videoWidth} / ${video.videoHeight}`);
    });
    this.ctx = lienzo.getContext('2d');
    this.poses = null;
    this.tramo = null;
    const dibujar = () => { this.dibujar(); requestAnimationFrame(dibujar); };
    requestAnimationFrame(dibujar);
  }

  mostrar(poses, mano, suelta) {
    this.poses = poses && poses.tiempos.length ? poses : null;
    this.mano = mano;
    this.suelta = suelta;
  }

  limpiar() { this.poses = null; this.tramo = null; }

  repetir(inicio, fin) {
    this.tramo = [Math.max(0, inicio), fin];
    this.video.currentTime = this.tramo[0];
  }

  posePara(t) {
    const { tiempos, puntos } = this.poses;
    let bajo = 0;
    let alto = tiempos.length - 1;
    if (t < tiempos[0] - 0.08 || t > tiempos[alto] + 0.08) return null;
    while (alto - bajo > 1) {
      const medio = (bajo + alto) >> 1;
      if (tiempos[medio] <= t) bajo = medio; else alto = medio;
    }
    const [a, b] = [bajo, alto];
    const ta = tiempos[a];
    const tb = tiempos[b];
    if (t <= ta || a === b) return puntos[a];
    if (t >= tb) return puntos[b];
    const f = (t - ta) / (tb - ta);
    if (tb - ta > 0.2) return f < 0.5 ? puntos[a] : puntos[b];
    return puntos[a].map((p, i) => {
      const q = puntos[b][i];
      if (!p || !q) return f < 0.5 ? p : q;
      return [p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f];
    });
  }

  dibujar() {
    const { video, lienzo, ctx } = this;
    if (this.tramo && !video.paused && video.currentTime >= this.tramo[1]) video.currentTime = this.tramo[0];
    const escala = window.devicePixelRatio || 1;
    const ancho = lienzo.clientWidth;
    const alto = lienzo.clientHeight;
    if (lienzo.width !== Math.round(ancho * escala) || lienzo.height !== Math.round(alto * escala)) {
      lienzo.width = Math.round(ancho * escala);
      lienzo.height = Math.round(alto * escala);
    }
    ctx.setTransform(escala, 0, 0, escala, 0, 0);
    ctx.clearRect(0, 0, ancho, alto);
    if (!this.poses || !video.videoWidth) return;
    const pose = this.posePara(video.currentTime);
    if (!pose) return;
    const factor = Math.min(ancho / video.videoWidth, alto / video.videoHeight);
    const dx = (ancho - video.videoWidth * factor) / 2;
    const dy = (alto - video.videoHeight * factor) / 2;
    const sx = (video.videoWidth / this.poses.ancho) * factor;
    const sy = (video.videoHeight / this.poses.alto) * factor;
    const punto = (p) => [dx + p[0] * sx, dy + p[1] * sy];
    const lado = new Set(LADO[this.mano] || []);
    const grosor = Math.max(3, Math.min(ancho, alto) / 160);
    ctx.lineCap = 'round';
    for (const destacar of [false, true]) {
      for (const [i, j] of LINEAS) {
        if (!pose[i] || !pose[j]) continue;
        const resaltada = lado.has(i) && lado.has(j);
        if (resaltada !== destacar) continue;
        const [x1, y1] = punto(pose[i]);
        const [x2, y2] = punto(pose[j]);
        ctx.strokeStyle = 'rgba(8, 20, 33, 0.65)';
        ctx.lineWidth = grosor + 3;
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
        ctx.strokeStyle = resaltada ? '#f07f2e' : '#f2f5f8';
        ctx.lineWidth = grosor;
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
      }
    }
    pose.forEach((p, i) => {
      if (!p || i < 5) return;
      const [x, y] = punto(p);
      ctx.fillStyle = lado.has(i) ? '#f07f2e' : '#f2f5f8';
      ctx.beginPath(); ctx.arc(x, y, grosor * 0.9, 0, Math.PI * 2); ctx.fill();
    });
    if (this.suelta !== undefined && Math.abs(video.currentTime - this.suelta) < 0.06) {
      ctx.font = `600 ${Math.round(grosor * 6)}px Bahnschrift, sans-serif`;
      ctx.fillStyle = '#f07f2e';
      ctx.fillText('Suelta', dx + 16, dy + grosor * 8);
    }
  }
}

// ------------------------------------------------------------ devolucion

function renderDevolucion(contenedor, datos, { titulo, esperado } = {}) {
  contenedor.replaceChildren();
  const chequeos = datos.chequeos || [];
  const grupos = { corregir: [], ok: [], NA: [], prueba: [] };
  chequeos.forEach((c) => grupos[c.estado].push(c));
  const n = grupos.corregir.length;
  let titular = n === 0 ? 'Todo en rango' : `${n} ${n === 1 ? 'cosa' : 'cosas'} para corregir`;
  if (n === 0 && grupos.ok.length === 0) titular = 'Sin veredicto';
  const partes = [];
  if (grupos.ok.length) partes.push(`${grupos.ok.length} en rango`);
  if (grupos.NA.length) partes.push(`${grupos.NA.length} sin veredicto`);
  partes.push(`camara ${NOMBRE_VISTA[datos.vista]}, mano ${datos.mano}`);
  const cabeza = crear('h2', { clase: 'titular' }, titulo || titular);
  if (titulo) cabeza.append(crear('small', { texto: titular }));
  cabeza.append(crear('small', { texto: partes.join(', ') }));
  contenedor.append(cabeza);

  const seccion = (nombre, lista) => {
    if (!lista.length) return;
    contenedor.append(crear('div', { clase: 'grupo' },
      crear('h3', { texto: nombre }),
      crear('ul', { clase: 'chequeos' }, lista.map((c) => {
        const esEsperado = esperado && esperado === c.clave;
        // Los numeros de cuadro son del video original: no le dicen nada a quien mira.
        const detalle = (c.detalle || '').split('\n').filter((l) => !/^\s*cuadro \d+/i.test(l)).join('\n').trim();
        const mostrarDetalle = detalle && (c.estado !== 'ok' || !/^dentro del rango$/i.test(detalle));
        return crear('li', { clase: `chequeo${esEsperado ? ' esperado' : ''}`, 'data-estado': c.estado },
          crear('span', { clase: 'chequeo-nombre', texto: c.nombre }),
          crear('span', { clase: 'chequeo-medida', texto: c.medida || '' }),
          mostrarDetalle ? crear('span', { clase: 'chequeo-detalle', texto: detalle }) : null,
          esEsperado ? crear('span', { clase: 'esperado-nota', texto: 'Este es el error que se hizo a proposito' }) : null);
      }))));
  };
  seccion('Para corregir', grupos.corregir);
  seccion('En rango', grupos.ok);
  seccion('Sin veredicto', grupos.NA);
  seccion('En prueba', grupos.prueba);
  if (datos.segundos !== undefined) {
    contenedor.append(crear('p', { clase: 'pie-devolucion', texto: `Analizado en ${segundos(datos.segundos)}.` }));
  }
}

// ------------------------------------------------------------ pestanas

function activarPestana(nombre) {
  for (const boton of $$('[role="tab"]')) {
    const activa = boton.getAttribute('aria-controls') === nombre;
    boton.setAttribute('aria-selected', String(activa));
    $(`#${boton.getAttribute('aria-controls')}`).hidden = !activa;
  }
  if (nombre === 'pruebas') Pruebas.cargar();
  if (location.hash !== `#${nombre}`) history.replaceState(null, '', `#${nombre}`);
}

// ------------------------------------------------------------ en vivo

const Vivo = (() => {
  const video = $('#video-vivo');
  const escenario = new Escenario(video, $('#esqueleto-vivo'));
  const lienzo = video.parentElement;
  const rango = $('#tiempo-vivo');
  const estado = { id: null, fps: 30, duracion: 0, suelta: null, grabador: null, flujo: null, analizando: false };

  const pasos = { video: $('#paso-video'), suelta: $('#paso-suelta'), analisis: $('#paso-analisis') };
  const marcarPaso = (nombre, valor) => { pasos[nombre].dataset.estado = valor; };
  const aviso = (id, texto, error = false) => {
    const nodo = $(id);
    nodo.textContent = texto;
    nodo.classList.toggle('error', error);
  };

  function reiniciarSuelta() {
    estado.suelta = null;
    $('#marca-suelta').hidden = true;
    $('#analizar').disabled = true;
    marcarPaso('suelta', estado.id ? 'actual' : 'pendiente');
    marcarPaso('analisis', 'pendiente');
  }

  function verPasos() {
    $('#flujo').classList.remove('con-devolucion');
    $('#otra-vez').hidden = true;
    $('#devolucion-vivo').hidden = true;
    escenario.limpiar();
    video.playbackRate = 1;
    video.pause();
  }

  function mostrarVideo(datos) {
    Object.assign(estado, { id: datos.id, fps: datos.fps || 30, duracion: datos.duracion });
    verPasos();
    $('#grabar').classList.remove('primario');
    $('#vacio-vivo').hidden = true;
    $('#linea-vivo').hidden = false;
    video.srcObject = null;
    video.src = datos.video;
    video.loop = false;
    video.playbackRate = 1;
    rango.max = String(datos.duracion);
    rango.step = String(1 / estado.fps);
    marcarPaso('video', 'hecho');
    reiniciarSuelta();
    aviso('#estado-video', `Video listo: ${segundos(datos.duracion)} a ${Math.round(estado.fps)} cuadros por segundo.`);
  }

  async function subir(blob, nombre) {
    aviso('#estado-video', 'Preparando el video...');
    $('#grabar').disabled = true;
    try {
      const datos = await pedir('/api/videos', {
        method: 'POST', body: blob, headers: { 'X-Nombre': encodeURIComponent(nombre) },
      });
      mostrarVideo(datos);
    } catch (error) {
      aviso('#estado-video', `No se pudo usar el video: ${error.message}`, true);
    } finally {
      $('#grabar').disabled = false;
    }
  }

  async function alternarGrabacion() {
    const boton = $('#grabar');
    if (estado.grabador) {
      estado.grabador.stop();
      return;
    }
    let flujo;
    try {
      flujo = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 60 } }, audio: false,
      });
    } catch (error) {
      aviso('#estado-video', `No se pudo abrir la camara: ${error.message}`, true);
      return;
    }
    const tipo = ['video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm']
      .find((t) => window.MediaRecorder && MediaRecorder.isTypeSupported(t));
    const grabador = new MediaRecorder(flujo, { mimeType: tipo, videoBitsPerSecond: 12_000_000 });
    const partes = [];
    grabador.ondataavailable = (e) => { if (e.data.size) partes.push(e.data); };
    grabador.onstop = () => {
      flujo.getTracks().forEach((pista) => pista.stop());
      clearInterval(estado.reloj);
      estado.grabador = null;
      $('#grabando').hidden = true;
      boton.textContent = 'Grabar con la camara';
      boton.classList.remove('grabando-ya');
      subir(new Blob(partes, { type: 'video/webm' }), 'grabacion.webm');
    };
    escenario.limpiar();
    $('#devolucion-vivo').hidden = true;
    $('#vacio-vivo').hidden = true;
    video.removeAttribute('src');
    video.srcObject = flujo;
    video.play();
    grabador.start(250);
    estado.grabador = grabador;
    const inicio = performance.now();
    $('#grabando').hidden = false;
    estado.reloj = setInterval(() => {
      const s = Math.floor((performance.now() - inicio) / 1000);
      $('#reloj-grabacion').textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
    }, 250);
    boton.textContent = 'Terminar de grabar';
    boton.classList.add('grabando-ya');
  }

  function mover(cuadros) {
    if (!estado.id) return;
    video.pause();
    escenario.tramo = null;
    video.currentTime = Math.min(estado.duracion, Math.max(0, video.currentTime + cuadros / estado.fps));
  }

  function marcarSuelta() {
    if (!estado.id) return;
    video.pause();
    estado.suelta = Math.round(video.currentTime * 1000) / 1000;
    const marca = $('#marca-suelta');
    marca.hidden = false;
    marca.style.left = `${(estado.suelta / estado.duracion) * 100}%`;
    aviso('#estado-suelta', `Suelta en ${segundos(estado.suelta)}.`);
    marcarPaso('suelta', 'hecho');
    marcarPaso('analisis', 'actual');
    $('#analizar').disabled = false;
  }

  async function analizar() {
    if (!estado.id || estado.suelta === null || estado.analizando) return;
    estado.analizando = true;
    const boton = $('#analizar');
    boton.disabled = true;
    const vista = $('input[name="vista"]:checked').value;
    const mano = $('input[name="mano"]:checked').value;
    const inicio = performance.now();
    const tic = () => {
      const s = (performance.now() - inicio) / 1000;
      const mensaje = MENSAJES_ANALISIS[Math.min(MENSAJES_ANALISIS.length - 1, Math.floor(s / 9))];
      aviso('#estado-analisis', `${mensaje}... ${Math.floor(s)} s`);
    };
    tic();
    const reloj = setInterval(tic, 500);
    try {
      const datos = await pedir('/api/analisis', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: estado.id, suelta: estado.suelta, mano, vista }),
      });
      aviso('#estado-analisis', '');
      marcarPaso('analisis', 'hecho');
      const devolucion = $('#devolucion-vivo');
      renderDevolucion(devolucion, datos);
      devolucion.hidden = false;
      $('#otra-vez').hidden = false;
      $('#flujo').classList.add('con-devolucion');
      escenario.mostrar(datos.poses, mano, datos.suelta);
      video.playbackRate = 0.5;
      escenario.repetir(datos.suelta - 2.2, datos.suelta + 0.7);
      video.play();
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (error) {
      aviso('#estado-analisis', error.message, true);
    } finally {
      clearInterval(reloj);
      estado.analizando = false;
      boton.disabled = estado.suelta === null;
    }
  }

  function iniciar() {
    $('#grabar').addEventListener('click', alternarGrabacion);
    $('#archivo').addEventListener('change', (e) => {
      const archivo = e.target.files[0];
      if (archivo) subir(archivo, archivo.name);
      e.target.value = '';
    });
    for (const evento of ['dragenter', 'dragover']) {
      lienzo.addEventListener(evento, (e) => { e.preventDefault(); lienzo.classList.add('arrastrando'); });
    }
    for (const evento of ['dragleave', 'drop']) {
      lienzo.addEventListener(evento, () => lienzo.classList.remove('arrastrando'));
    }
    lienzo.addEventListener('drop', (e) => {
      e.preventDefault();
      const archivo = e.dataTransfer.files[0];
      if (archivo) subir(archivo, archivo.name);
    });
    $$('[data-paso]').forEach((b) => b.addEventListener('click', () => mover(Number(b.dataset.paso))));
    $('#marcar').addEventListener('click', marcarSuelta);
    $('#cambiar-suelta').addEventListener('click', () => {
      verPasos();
      if (estado.suelta !== null) video.currentTime = estado.suelta;
    });
    $('#otro-tiro').addEventListener('click', () => {
      verPasos();
      Object.assign(estado, { id: null, suelta: null });
      video.removeAttribute('src');
      video.load();
      $('#linea-vivo').hidden = true;
      $('#vacio-vivo').hidden = false;
      $('#grabar').classList.add('primario');
      aviso('#estado-video', '');
      aviso('#estado-suelta', 'Teclas: flechas para mover un cuadro (con Shift, diez) y S para marcar.');
      aviso('#estado-analisis', '');
      marcarPaso('video', 'actual');
      reiniciarSuelta();
    });
    $('#analizar').addEventListener('click', analizar);
    $('#play-vivo').addEventListener('click', () => (video.paused ? video.play() : video.pause()));
    video.addEventListener('play', () => { $('#play-vivo').innerHTML = '&#10074;&#10074;'; });
    video.addEventListener('pause', () => { $('#play-vivo').innerHTML = '&#9654;'; });
    rango.addEventListener('input', () => {
      escenario.tramo = null;
      video.pause();
      video.currentTime = Number(rango.value);
    });
    const seguir = () => {
      if (!video.srcObject && estado.id) {
        if (document.activeElement !== rango) rango.value = String(video.currentTime);
        $('#hora-vivo').textContent = segundos(video.currentTime);
      }
      requestAnimationFrame(seguir);
    };
    requestAnimationFrame(seguir);
    document.addEventListener('keydown', (e) => {
      if ($('#vivo').hidden || $('#flujo').classList.contains('con-devolucion')
        || e.target.closest('input[type="radio"], input[type="file"]')) return;
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault();
        mover((e.key === 'ArrowLeft' ? -1 : 1) * (e.shiftKey ? 10 : 1));
      } else if (e.key === 's' || e.key === 'S') {
        marcarSuelta();
      } else if (e.key === ' ' && estado.id && e.target === document.body) {
        e.preventDefault();
        if (video.paused) video.play(); else video.pause();
      }
    });
    $$('input[name="vista"], input[name="mano"]').forEach((r) => r.addEventListener('change', () => {
      if (estado.suelta !== null) $('#analizar').disabled = false;
    }));
  }

  return { iniciar };
})();

// ------------------------------------------------------------ pruebas

const Pruebas = (() => {
  const escenario = new Escenario($('#video-prueba'), $('#esqueleto-prueba'));
  let datos = null;
  let cargando = null;
  let vista = 'perfil';
  let elegido = null;

  function estadoDe(lista, clave) {
    const item = (lista || []).find((c) => c.clave === clave);
    return item ? item.estado : null;
  }

  function clasificar(tiro, v) {
    const lista = tiro.resultados[v];
    if (!lista) return { res: 'falta' };
    const esperado = (ESPERADO[tiro.consigna] || {})[v];
    if (esperado) {
      const e = estadoDe(lista, esperado);
      if (e === 'corregir') return { res: 'detectado' };
      if (e === 'NA' || e === null) return { res: 'na' };
      return { res: 'omitido' };
    }
    const correcciones = lista.filter((c) => c.estado === 'corregir').length;
    return correcciones ? { res: 'marcado', extra: correcciones } : { res: 'limpio' };
  }

  function nombres() {
    const mapa = {};
    for (const tiro of datos.tiros) {
      for (const v of ['perfil', 'atras']) (tiro.resultados[v] || []).forEach((c) => { mapa[c.clave] = c.nombre; });
    }
    return mapa;
  }

  function renderResumen() {
    const caja = $('#resumen-pruebas');
    caja.replaceChildren();
    const calculados = datos.tiros.reduce((n, t) => n + (t.resultados.perfil ? 1 : 0) + (t.resultados.atras ? 1 : 0), 0);
    if (!calculados) {
      caja.append(crear('div', { clase: 'vacio-pruebas' },
        crear('p', { texto: 'Todavia no hay tiros analizados para mostrar. Se calculan una sola vez, con este comando:' }),
        crear('p', {}, crear('code', { texto: 'python scripts\\app_demo.py precalcular' }))));
      return;
    }
    const nombre = nombres();
    const errores = crear('div', {},
      crear('h3', { texto: 'Errores hechos a proposito' }),
      crear('p', { clase: 'ayuda', texto: 'Cada pelota es un tiro. Llena: el sistema marco el error.' }));
    for (const fila of datos.resumen.consignas) {
      const tiros = datos.tiros.filter((t) => t.consigna === fila.consigna);
      const faltan = fila.tiros - fila.analizados;
      const como = [`Deberia marcar: ${(nombre[fila.chequeo] || fila.chequeo).toLowerCase()}, camara ${NOMBRE_VISTA[fila.vista]}`];
      if (fila.sin_veredicto) como.push(`${fila.sin_veredicto} sin veredicto`);
      if (faltan) como.push(`${faltan} sin analizar`);
      errores.append(crear('div', { clase: 'fila-error' },
        crear('span', { clase: 'que', texto: fila.consigna }),
        crear('span', { clase: 'cuenta' }, fila.analizados ? String(fila.detectados) : '-',
          crear('small', { texto: ` de ${fila.analizados}` })),
        crear('span', { clase: 'como', texto: como.join('. ') }),
        crear('span', { clase: 'pelotas', 'aria-hidden': 'true' }, tiros.map((t) => {
          const e = t.resultados[fila.vista] ? estadoDe(t.resultados[fila.vista], fila.chequeo) : undefined;
          const clase = e === 'corregir' ? 'si' : e === 'NA' || e === null ? 'na' : e === undefined ? 'falta' : '';
          return crear('i', { clase, title: t.id });
        }))));
    }
    const normales = crear('div', {},
      crear('h3', { texto: 'Correcciones en tiros normales' }),
      crear('p', { clase: 'ayuda', texto: 'En un tiro normal no deberia aparecer ninguna. Cuantas mas, mas avisos de sobra.' }));
    const lista = crear('ul', { clase: 'falsas' });
    [...datos.resumen.normales]
      .filter((f) => f.analizados)
      .sort((a, b) => b.correcciones / b.analizados - a.correcciones / a.analizados)
      .forEach((f) => lista.append(crear('li', {},
        crear('span', { texto: `${nombre[f.chequeo] || f.chequeo}, ${NOMBRE_VISTA[f.vista]}` }),
        crear('span', {
          clase: `cuenta${f.correcciones / f.analizados > 0.2 ? ' alta' : ''}`,
          texto: `${f.correcciones} de ${f.analizados}`,
        }))));
    normales.append(lista);
    caja.append(errores, normales);
  }

  function renderTandas() {
    const caja = $('#tandas');
    caja.replaceChildren();
    $('#leyenda-tiros').textContent = 'Relleno naranja: marco el error hecho a proposito. Borde naranja: no lo marco. '
      + 'Borde verde: sin correcciones (el numero chico cuenta las que dio). Punteado: sin veredicto. Apagado: sin analizar.';
    const tandas = new Map();
    datos.tiros.forEach((t) => {
      if (!tandas.has(t.tanda)) tandas.set(t.tanda, []);
      tandas.get(t.tanda).push(t);
    });
    for (const [numero, tiros] of tandas) {
      const consignas = [...new Set(tiros.map((t) => t.consigna))];
      const sub = consignas.length === 1 && consignas[0] === 'Tiro normal' ? 'tiros normales' : 'errores a proposito';
      caja.append(crear('div', { clase: 'tanda' },
        crear('div', { clase: 'tanda-nombre' },
          crear('b', { texto: `Tanda ${numero}` }), `${tiros[0].tirador}, mano ${tiros[0].mano}, ${sub}`),
        crear('div', { clase: 'tiros' }, tiros.map((t) => {
          const { res, extra } = clasificar(t, vista);
          return crear('button', {
            clase: 'tiro', 'data-res': res, 'aria-pressed': String(elegido === t.id),
            title: `${t.id}: ${t.consigna}`, disabled: res === 'falta',
            onclick: () => abrir(t.id),
          }, String(t.tiro), extra ? crear('span', { clase: 'extra', texto: String(extra) }) : null);
        }))));
    }
  }

  async function abrir(id) {
    elegido = id;
    renderTandas();
    const tiro = datos.tiros.find((t) => t.id === id);
    try {
      const prueba = await pedir(`/api/pruebas/${encodeURIComponent(id)}/${vista}`);
      const detalle = $('#detalle');
      detalle.hidden = false;
      const video = $('#video-prueba');
      escenario.limpiar();
      video.src = prueba.video;
      video.playbackRate = Number($('.velocidades [aria-pressed="true"]').dataset.velocidad);
      escenario.mostrar(prueba.poses, prueba.mano, prueba.suelta);
      video.play().catch(() => {});
      const esperado = (ESPERADO[tiro.consigna] || {})[vista];
      renderDevolucion($('#devolucion-prueba'), prueba, {
        titulo: `${tiro.id}: ${tiro.consigna}`, esperado,
      });
      detalle.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (error) {
      $('#devolucion-prueba').replaceChildren(crear('p', { clase: 'estado error', texto: error.message }));
    }
  }

  async function cargar() {
    if (datos) return;
    if (!cargando) {
      cargando = pedir('/api/pruebas').then((d) => { datos = d; renderResumen(); renderTandas(); })
        .catch((error) => {
          cargando = null;
          $('#resumen-pruebas').replaceChildren(crear('p', { clase: 'estado error', texto: error.message }));
        });
    }
    await cargando;
  }

  function iniciar() {
    $$('.tablero-cabeza [data-vista]').forEach((b) => b.addEventListener('click', () => {
      vista = b.dataset.vista;
      $$('.tablero-cabeza [data-vista]').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      if (datos) renderTandas();
      if (elegido && datos) {
        const tiro = datos.tiros.find((t) => t.id === elegido);
        if (tiro && tiro.resultados[vista]) abrir(elegido);
        else $('#detalle').hidden = true;
      }
    }));
    $$('.velocidades [data-velocidad]').forEach((b) => b.addEventListener('click', () => {
      $$('.velocidades [data-velocidad]').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      $('#video-prueba').playbackRate = Number(b.dataset.velocidad);
    }));
  }

  return { iniciar, cargar };
})();

// ------------------------------------------------------------ arranque

$$('[role="tab"]').forEach((b) => b.addEventListener('click', () => activarPestana(b.getAttribute('aria-controls'))));
Vivo.iniciar();
Pruebas.iniciar();
activarPestana(location.hash === '#pruebas' ? 'pruebas' : 'vivo');
