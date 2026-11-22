import { ARTICULACIONES, GRUPOS, LINEAS } from './articulaciones.mjs';
import { abrirBitacora, cuadroEvento, esCuadroClave, EVENTOS } from './bitacora.mjs';
import { COBERTURA, exportarRevision, FALLOS, SEGMENTOS, VISTAS } from './resumen.mjs';

const $ = id => document.getElementById(id);
const video = $('video');
const capa = $('capa');
const lapiz = capa.getContext('2d');
const selector = $('clip');
const formulario = $('revision');
const articulacion = $('articulacion');
const muestra = $('muestra');
const cuadroInput = $('cuadro');
const campos = { tirador: 'Tirador visible', esqueleto: 'Esqueleto utilizable', ...SEGMENTOS };
const formato = new Intl.NumberFormat('es-AR', { maximumFractionDigits: 1 });
const botonesCuadro = [$('reproducir'), $('cuadro-anterior'), cuadroInput, $('cuadro-siguiente')];

let inventario = [];
let clip;
let registro;
let cuadro = 0;
let solicitado = null;
let objetoVideo;
let carga;
let listo = false;
let cambios = false;
let bitacora;

function elemento(tag, contenido) {
  const nodo = document.createElement(tag);
  if (contenido !== undefined) nodo.textContent = contenido;
  return nodo;
}

function boton(texto, accion) {
  const nodo = elemento('button', texto);
  nodo.type = 'button';
  nodo.addEventListener('click', accion);
  return nodo;
}

function opciones(select, valores) {
  for (const [valor, nombre] of Object.entries(valores)) select.add(new Option(nombre, valor));
}

async function pedir(url, signal) {
  const respuesta = await fetch(url, { signal, cache: 'no-store' });
  if (!respuesta.ok) throw new Error(`No se pudo cargar ${url.split('/').at(-1)}.`);
  return respuesta;
}

function mostrarError(error) {
  $('respuesta').textContent = error instanceof Error ? error.message : String(error);
}

function actualizarRegistro(accion, mensaje) {
  try {
    registro = accion();
    $('respuesta').textContent = mensaje;
    pintarEventos();
    pintarMarcas();
    pintarCuadro();
    pintarResumen();
    return true;
  } catch (error) {
    mostrarError(error);
    return false;
  }
}

function editarFormulario() {
  for (const [name, nombre] of Object.entries(campos)) {
    const label = elemento('label', nombre);
    const select = elemento('select');
    select.name = name;
    opciones(select, COBERTURA);
    label.append(select);
    $('campos-cobertura').append(label);
  }
  for (const [id, nombre] of Object.entries(FALLOS)) {
    const label = elemento('label');
    label.className = 'opcion';
    const input = elemento('input');
    input.type = 'checkbox';
    input.name = 'fallos';
    input.value = id;
    label.append(input, nombre);
    $('campos-fallos').append(label);
  }
  opciones($('vista'), VISTAS);

  articulacion.add(new Option('Seleccioná una articulación', ''));
  for (const { nombre, inicio, fin } of GRUPOS) {
    const grupo = elemento('optgroup');
    grupo.label = nombre;
    for (let i = inicio; i < fin; i++) grupo.append(new Option(ARTICULACIONES[i], i));
    articulacion.append(grupo);
  }
}

function configurarExclusion() {
  const excluir = $('excluido').checked;
  $('campo-motivo').hidden = !excluir;
  $('motivo').required = excluir;
  $('cobertura').disabled = excluir;
  $('fallos').disabled = excluir;
}

function recuperarFormulario() {
  formulario.reset();
  const guardado = registro.revision;
  $('vista').value = guardado?.vista ?? 'sin_identificar';
  for (const campo of Object.keys(campos)) {
    formulario.elements[campo].value = (guardado?.[campo] ?? guardado?.segmentos?.[campo]) ?? 'sin_registrar';
  }
  for (const input of formulario.querySelectorAll('[name=fallos]')) input.checked = guardado?.fallos?.includes(input.value) ?? false;
  $('nota').value = guardado?.nota ?? '';
  $('motivo').value = guardado?.motivo ?? '';
  $('excluido').checked = guardado?.estado === 'excluido';
  $('estado-clip').textContent = { revisado: 'Revisado', excluido: 'Excluido' }[guardado?.estado] ?? 'Pendiente';
  configurarExclusion();
  cambios = false;
}

function guardarFormulario(evento) {
  evento.preventDefault();
  const excluido = $('excluido').checked;
  const revision = {
    estado: excluido ? 'excluido' : 'revisado',
    vista: $('vista').value,
    nota: $('nota').value.trim(),
    motivo: excluido ? $('motivo').value : '',
    tirador: formulario.elements.tirador.value,
    esqueleto: formulario.elements.esqueleto.value,
    segmentos: Object.fromEntries(Object.keys(SEGMENTOS).map(campo => [campo, formulario.elements[campo].value])),
    fallos: [...formulario.querySelectorAll('[name=fallos]:checked')].map(input => input.value),
  };
  if (actualizarRegistro(() => bitacora.guardarRevision(clip.id, revision), 'Revisión guardada en este navegador.')) {
    recuperarFormulario();
  }
}

async function abrirClip(indice) {
  if (cambios && !window.confirm('¿Cambiar de recorte y descartar los cambios sin guardar?')) {
    selector.value = clip.id;
    return;
  }
  carga?.abort();
  const peticion = new AbortController();
  carga = peticion;

  listo = false;
  video.pause();
  video.removeAttribute('src');
  video.load();
  if (objetoVideo) URL.revokeObjectURL(objetoVideo);
  clip = { ...inventario[indice] };
  cuadro = 0;
  solicitado = null;
  selector.value = clip.id;
  $('clip-anterior').disabled = indice === 0;
  $('clip-siguiente').disabled = indice === inventario.length - 1;
  $('estado-video').hidden = false;
  $('estado-video').textContent = 'Cargando video y esqueleto…';
  $('respuesta').textContent = '';
  articulacion.value = '';
  muestra.open = false;
  $('visor').style.aspectRatio = `${clip.ancho} / ${clip.alto}`;
  capa.width = clip.ancho;
  capa.height = clip.alto;
  cuadroInput.max = clip.cuadros - 1;
  registro = bitacora.leer(clip.id);
  recuperarFormulario();
  pintarEventos();
  pintarMarcas();
  pintarCuadro();

  try {
    const [datos, archivo] = await Promise.all([
      pedir(`/datos/${encodeURIComponent(clip.id)}.json`, peticion.signal).then(r => r.json()),
      pedir(`/clips/${encodeURIComponent(clip.archivo)}`, peticion.signal).then(r => r.blob()),
    ]);
    if (peticion.signal.aborted) return;
    if (datos.poses.length !== clip.cuadros || datos.tiempos.length !== clip.cuadros) {
      throw new Error('La reconstrucción no coincide con los cuadros del recorte.');
    }
    Object.assign(clip, datos);
    objetoVideo = URL.createObjectURL(archivo);
    video.src = objetoVideo;
  } catch (error) {
    if (!peticion.signal.aborted) $('estado-video').textContent = error.message;
  }
}

function pintarEventos() {
  $('eventos').replaceChildren();
  for (const [evento, etiqueta] of Object.entries(EVENTOS)) {
    const destino = cuadroEvento(clip, registro, evento);
    const tarjeta = elemento('div');
    tarjeta.className = 'evento';
    const ir = boton(etiqueta, () => irACuadro(destino));
    ir.disabled = !listo || destino === null;
    const origen = Object.hasOwn(registro.eventos, evento) ? 'manual' :
      evento === 'liberacion' ? 'aprox. por el codo' : 'automático';
    ir.append(elemento('small', destino === null ? 'Sin detectar' : `Cuadro ${destino} · ${origen}`));
    const usar = boton(destino === null ? 'Usar cuadro actual' : 'Cambiar al cuadro actual', () => {
      actualizarRegistro(() => bitacora.elegirEvento(clip, evento, cuadro), 'Cuadro clave guardado.');
    });
    usar.className = 'elegir';
    usar.disabled = !listo || !video.paused || video.seeking;
    tarjeta.append(ir, usar);
    $('eventos').append(tarjeta);
  }
}

function pintarMarcas() {
  const cantidad = registro.marcas.length;
  $('cantidad-marcas').textContent = cantidad ? `· ${cantidad} ${cantidad === 1 ? 'guardada' : 'guardadas'}` : '';
  const lista = $('marcas');
  lista.replaceChildren();
  for (const marca of registro.marcas) {
    const item = elemento('li');
    const nombre = ARTICULACIONES[marca.articulacion];
    const ir = boton(`Cuadro ${marca.cuadro} · ${nombre}`, () => irACuadro(marca.cuadro));
    ir.disabled = !listo;
    const quitar = boton('Quitar', () => {
      actualizarRegistro(() => bitacora.borrarMarca(clip.id, marca.cuadro, marca.articulacion), 'Marca eliminada.');
    });
    quitar.setAttribute('aria-label', `Quitar marca de ${nombre} en el cuadro ${marca.cuadro}`);
    item.append(ir, quitar);
    lista.append(item);
  }
}

function pintarCuadro() {
  cuadroInput.value = solicitado ?? cuadro;
  $('posicion').value = `${solicitado ?? cuadro} / ${clip.cuadros - 1}`;
  for (const boton of botonesCuadro) boton.disabled = !listo;
  $('reproducir').textContent = video.paused ? 'Reproducir' : 'Pausar';
  const quieto = listo && video.paused && solicitado === null && !video.seeking;
  const clave = esCuadroClave(clip, registro, cuadro);
  const excluido = registro.revision?.estado === 'excluido';
  $('sin-esqueleto').hidden = !quieto || !$('esqueleto').checked || Boolean(clip.poses[cuadro]);
  articulacion.disabled = !quieto || !clave || excluido;
  capa.toggleAttribute('data-activo', muestra.open && !articulacion.disabled && articulacion.value !== '');
  for (const elegir of $('eventos').querySelectorAll('.elegir')) elegir.disabled = !quieto;
  $('ayuda-marca').textContent = excluido ? 'Volvé a incluir el recorte para agregar marcas.' :
    quieto && clave ? 'Elegí una articulación y hacé clic sobre ella en la imagen.' : 'Pausá el video en un cuadro clave para marcar.';
  lapiz.clearRect(0, 0, capa.width, capa.height);
  if (!listo || solicitado !== null || video.seeking) return;
  const puntos = clip.poses[cuadro];
  if ($('esqueleto').checked && puntos) dibujarEsqueleto(puntos);
  if (muestra.open && video.paused) {
    for (const marca of registro.marcas.filter(m => m.cuadro === cuadro)) dibujarPunto(marca.manual, '#ffba54', 4.5);
  }
}

function dibujarEsqueleto(puntos) {
  lapiz.strokeStyle = '#d6f284';
  lapiz.lineWidth = Math.max(1, capa.width / 630);
  lapiz.beginPath();
  for (const [inicio, fin] of LINEAS) {
    if (!puntos[inicio] || !puntos[fin]) continue;
    lapiz.moveTo(...puntos[inicio]);
    lapiz.lineTo(...puntos[fin]);
  }
  lapiz.stroke();
  for (const [indice, punto] of puntos.entries()) {
    if (punto) dibujarPunto(punto, '#c6f15b', indice < 23 ? 3.1 : 1.7);
  }
}

function dibujarPunto(punto, color, radio) {
  lapiz.fillStyle = color;
  lapiz.beginPath();
  lapiz.arc(...punto, radio * Math.max(0.7, capa.width / 1280), 0, 2 * Math.PI);
  lapiz.fill();
}

function irACuadro(destino) {
  if (!listo || destino === null) return;
  destino = Math.max(0, Math.min(clip.cuadros - 1, destino));
  video.pause();
  const inicio = clip.tiempos[destino];
  const fin = clip.tiempos[destino + 1] ?? video.duration;
  solicitado = destino;
  video.currentTime = (inicio + fin) / 2;
  if (!video.seeking) sincronizar(video.currentTime);
  else pintarCuadro();
}

function sincronizar(tiempo) {
  if (!listo) return;
  // Buscar el mayor PTS menor o igual que el tiempo presentado por el navegador.
  let inicio = 0;
  let fin = clip.cuadros;
  while (inicio + 1 < fin) {
    const medio = Math.floor((inicio + fin) / 2);
    if (clip.tiempos[medio] <= tiempo + 0.00001) inicio = medio;
    else fin = medio;
  }
  cuadro = inicio;
  if (!video.seeking) solicitado = null;
  pintarCuadro();
}

function pintarResumen() {
  const { resumen } = exportarRevision(inventario, bitacora.leer);
  const { total, por_vista: porVista } = resumen;
  const { clips, muestra: puntos } = total;
  $('avance').textContent = `${clips.revisados} de ${clips.total} revisados · ${clips.excluidos} ${clips.excluidos === 1 ? 'excluido' : 'excluidos'} · ${clips.pendientes} ${clips.pendientes === 1 ? 'pendiente' : 'pendientes'}`;
  $('error-muestra').textContent = puntos.comparables ?
    `Error medio ${formato.format(puntos.media_px)} px · ${puntos.comparables} de ${puntos.marcas} marcas comparables` :
    `${puntos.marcas} marcas · sin puntos comparables`;
  $('por-vista').replaceChildren();
  for (const [id, grupo] of Object.entries(porVista)) {
    if (!grupo.clips.total) continue;
    const fila = elemento('tr');
    const vista = elemento('th', VISTAS[id]);
    vista.scope = 'row';
    fila.append(vista);
    const { clips, esqueleto, muestra } = grupo;
    for (const valor of [clips.total, clips.revisados, clips.excluidos,
      clips.revisados ? `${esqueleto.si} / ${clips.revisados}` : '—',
      muestra.comparables ? `${formato.format(muestra.media_px)} px · ${muestra.comparables} puntos` : '—']) {
      fila.append(elemento('td', valor));
    }
    $('por-vista').append(fila);
  }
  $('fallos-resumen').replaceChildren(...Object.entries(FALLOS).map(([id, nombre]) =>
    elemento('li', `${nombre} (${total.fallos[id]})`)));
}

editarFormulario();
formulario.addEventListener('submit', guardarFormulario);
formulario.addEventListener('input', () => { cambios = true; });
$('excluido').addEventListener('change', configurarExclusion);
window.addEventListener('beforeunload', e => { if (cambios) e.preventDefault(); });
selector.addEventListener('change', () => abrirClip(selector.selectedIndex));
$('clip-anterior').addEventListener('click', () => abrirClip(selector.selectedIndex - 1));
$('clip-siguiente').addEventListener('click', () => abrirClip(selector.selectedIndex + 1));
$('cuadro-anterior').addEventListener('click', () => irACuadro((solicitado ?? cuadro) - 1));
$('cuadro-siguiente').addEventListener('click', () => irACuadro((solicitado ?? cuadro) + 1));
cuadroInput.addEventListener('input', () => irACuadro(Number(cuadroInput.value)));
$('esqueleto').addEventListener('change', pintarCuadro);
muestra.addEventListener('toggle', pintarCuadro);
articulacion.addEventListener('change', pintarCuadro);
$('reproducir').addEventListener('click', () => {
  if (video.paused) video.play().catch(mostrarError);
  else video.pause();
});
video.addEventListener('loadeddata', () => {
  if (video.videoWidth !== clip.ancho || video.videoHeight !== clip.alto) {
    $('estado-video').textContent = 'Las dimensiones del video cambiaron. Volvé a precalcular el recorte.';
    return;
  }
  listo = true;
  $('estado-video').hidden = true;
  pintarEventos();
  pintarMarcas();
  sincronizar(0);
});
video.addEventListener('error', () => { if (video.src) $('estado-video').textContent = 'El navegador no pudo reproducir el recorte.'; });
video.addEventListener('seeked', () => sincronizar(video.currentTime));
video.addEventListener('play', pintarCuadro);
video.addEventListener('pause', pintarCuadro);
if (video.requestVideoFrameCallback) {
  function presentar(_, datos) {
    if (!video.paused) sincronizar(datos.mediaTime);
    video.requestVideoFrameCallback(presentar);
  }
  video.requestVideoFrameCallback(presentar);
} else {
  video.addEventListener('timeupdate', () => sincronizar(video.currentTime));
}
capa.addEventListener('click', e => {
  if (!capa.hasAttribute('data-activo')) return;
  const rect = capa.getBoundingClientRect();
  const punto = [Math.min(capa.width - 0.01, (e.clientX - rect.left) * capa.width / rect.width),
    Math.min(capa.height - 0.01, (e.clientY - rect.top) * capa.height / rect.height)];
  actualizarRegistro(() => bitacora.guardarMarca(clip, cuadro, Number(articulacion.value),
    punto.map(valor => Math.round(valor * 100) / 100)), 'Marca guardada.');
});
$('exportar').addEventListener('click', () => {
  const datos = exportarRevision(inventario, bitacora.leer);
  datos.articulaciones = ARTICULACIONES;
  const archivo = new Blob([JSON.stringify(datos, null, 2) + '\n'], { type: 'application/json' });
  const href = URL.createObjectURL(archivo);
  const link = elemento('a');
  link.href = href;
  link.download = 'revision-bard.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
});

try {
  const respuesta = await pedir('/datos/clips.json');
  const datos = await respuesta.json();
  if (datos.version !== 1 || !datos.clips.length) throw new Error('El lote preparado está vacío o usa otro formato.');
  inventario = datos.clips;
  bitacora = abrirBitacora(localStorage, Object.fromEntries(inventario.map(item => [item.id, item.fuente])));
  for (const [i, item] of inventario.entries()) selector.add(new Option(`${i + 1} / ${inventario.length} · ${item.id}`, item.id));
  pintarResumen();
  $('estado').hidden = true;
  $('espacio').hidden = false;
  $('resumen').hidden = false;
  $('exportar').disabled = false;
  await abrirClip(0);
} catch (error) {
  $('estado').textContent = `${error.message} Ejecutá «python scripts/revision_bard.py preparar» y recargá la página.`;
}
