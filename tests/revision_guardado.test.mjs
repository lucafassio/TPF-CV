import assert from 'node:assert/strict';
import test from 'node:test';
import { abrirBitacora } from '../revision/bitacora.mjs';

const clip = {
  id: 'tiro-1', ancho: 320, alto: 180, cuadros: 3,
  eventos: { inicio_concentrico: 0, inicio_lanzamiento: null, liberacion: 2 },
  poses: [[], [], [[10, 20]]],
};

test('la revisión, el cuadro elegido y las marcas siguen disponibles al volver a abrir la página', () => {
  const registros = new Map();
  const storage = { getItem: key => registros.get(key), setItem: (key, value) => registros.set(key, value) };
  const bitacora = abrirBitacora(storage);
  bitacora.elegirEvento(clip, 'inicio_lanzamiento', 2);
  bitacora.guardarMarca(clip, 2, 0, [13, 24]);
  bitacora.guardarMarca(clip, 2, 0, [16, 28]);
  bitacora.guardarRevision(clip.id, {
    estado: 'excluido', vista: 'diagonal', motivo: 'El tirador sale de cuadro',
  });

  const recargada = abrirBitacora(storage);
  assert.equal(recargada.leer(clip.id).revision.motivo, 'El tirador sale de cuadro');
  assert.equal(recargada.leer(clip.id).eventos.inicio_lanzamiento, 2);
  assert.deepEqual(recargada.leer(clip.id).marcas, [
    { clip: 'tiro-1', cuadro: 2, articulacion: 0, manual: [16, 28], estimado: [10, 20] },
  ]);
  assert.throws(() => recargada.guardarMarca(clip, 1, 0, [12, 18]), /cuadro clave/);
  assert.throws(() => recargada.guardarRevision(clip.id, { estado: 'excluido', motivo: '  ' }), /motivo/);
});

test('un MP4 distinto con el mismo nombre empieza sin aplicar marcas de un recorte anterior', () => {
  const registros = new Map();
  const storage = { getItem: key => registros.get(key), setItem: (key, value) => registros.set(key, value) };
  const original = abrirBitacora(storage, { [clip.id]: 'sha-del-original' });
  const reemplazo = abrirBitacora(storage, { [clip.id]: 'sha-del-reemplazo' });
  original.guardarMarca(clip, 2, 0, [16, 28]);

  assert.equal(original.leer(clip.id).marcas.length, 1);
  assert.deepEqual(reemplazo.leer(clip.id).marcas, []);
});
