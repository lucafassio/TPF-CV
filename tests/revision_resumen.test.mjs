import assert from 'node:assert/strict';
import test from 'node:test';
import { exportarRevision } from '../revision/resumen.mjs';

test('el resumen cuenta todos los clips y mide solo marcas comparables de clips incluidos', () => {
  const clips = ['a', 'b', 'c', 'd'].map(id => ({ id, cuadros: 10 }));
  const marca = (clip, articulacion, manual, estimado) => ({ clip, cuadro: 4, articulacion, manual, estimado });
  const registros = new Map([
    ['a', {
      revision: { estado: 'revisado', vista: 'perfil', tirador: 'si', esqueleto: 'parcial',
        segmentos: { brazo: 'si' }, fallos: ['desplazado', 'oculto'] }, eventos: {},
      marcas: [marca('a', 0, [3, 4], [0, 0]), marca('a', 1, [12, 0], [0, 0]), marca('a', 2, [7, 8], null)],
    }],
    ['b', {
      revision: { estado: 'excluido', vista: 'perfil', motivo: 'Hay un corte' }, eventos: {},
      marcas: [marca('b', 0, [300, 400], [0, 0])],
    }],
    ['c', { revision: { estado: 'revisado', vista: 'atras', tirador: 'no', esqueleto: 'no', fallos: ['sin_deteccion'] }, eventos: {}, marcas: [] }],
    ['d', { revision: null, eventos: {}, marcas: [] }],
  ]);

  const { resumen, marcas, revisiones } = exportarRevision(clips, id => registros.get(id));
  assert.deepEqual(resumen.total.clips, { total: 4, revisados: 2, excluidos: 1, pendientes: 1 });
  assert.deepEqual(resumen.por_vista.perfil.clips, { total: 2, revisados: 1, excluidos: 1, pendientes: 0 });
  assert.equal(resumen.por_vista.sin_identificar.clips.pendientes, 1);
  assert.equal(resumen.total.esqueleto.parcial, 1);
  assert.equal(resumen.total.segmentos.brazo.si, 1);
  assert.equal(resumen.total.segmentos.brazo.sin_registrar, 1);
  assert.equal(resumen.total.fallos.oculto, 1);
  assert.deepEqual(resumen.total.muestra, {
    clips: 1, cuadros: 1, marcas: 3, comparables: 2, sin_estimacion: 1,
    media_px: 8.5,
  });
  assert.equal(resumen.por_vista.atras.muestra.media_px, null);
  assert.equal(revisiones.find(r => r.clip === 'b').revision.motivo, 'Hay un corte');
  assert.equal(marcas.find(m => m.clip === 'b').error_px, null);
  assert.equal(marcas.find(m => m.clip === 'a' && m.articulacion === 1).error_px, 12);
});
