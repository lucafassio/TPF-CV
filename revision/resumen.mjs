import { cuadroEvento, EVENTOS } from './bitacora.mjs';

export const VISTAS = {
  sin_identificar: 'Sin identificar', perfil: 'Perfil', atras: 'Desde atrás',
  frente: 'De frente', diagonal: 'Diagonal', otra: 'Otra',
};
export const SEGMENTOS = {
  brazo: 'Brazo de tiro', mano: 'Mano de tiro', apoyo: 'Brazo y mano de apoyo',
  tronco: 'Tronco', piernas: 'Piernas y pies',
};
export const FALLOS = {
  desplazado: 'Articulación desplazada', oculto: 'Segmento tapado',
  sin_deteccion: 'Tramo sin detección', otra_persona: 'Sigue a otra persona',
  inestable: 'Esqueleto inestable', otro: 'Otro fallo',
};
export const COBERTURA = { sin_registrar: 'Sin registrar', si: 'Sí', parcial: 'Parcial', no: 'No' };

const vistas = Object.keys(VISTAS);
const segmentos = Object.keys(SEGMENTOS);
const fallos = Object.keys(FALLOS);

function contarCobertura(revisiones, valor) {
  return Object.fromEntries(Object.keys(COBERTURA).map(estado => [estado,
    revisiones.filter(r => (valor(r) ?? 'sin_registrar') === estado).length,
  ]));
}

function resumir(filas) {
  const revisiones = filas.filter(fila => fila.revision?.estado === 'revisado').map(fila => fila.revision);
  const excluidos = filas.filter(fila => fila.revision?.estado === 'excluido').length;
  const marcas = filas.filter(fila => fila.revision?.estado !== 'excluido').flatMap(fila => fila.marcas);
  const errores = marcas.map(m => m.error_px).filter(error => error !== null);

  return {
    clips: { total: filas.length, revisados: revisiones.length, excluidos,
      pendientes: filas.length - revisiones.length - excluidos },
    tirador: contarCobertura(revisiones, r => r.tirador),
    esqueleto: contarCobertura(revisiones, r => r.esqueleto),
    segmentos: Object.fromEntries(segmentos.map(s => [s, contarCobertura(revisiones, r => r.segmentos?.[s])])),
    fallos: Object.fromEntries(fallos.map(f => [f, revisiones.filter(r => r.fallos?.includes(f)).length])),
    muestra: {
      clips: new Set(marcas.map(m => m.clip)).size,
      cuadros: new Set(marcas.map(m => JSON.stringify([m.clip, m.cuadro]))).size,
      marcas: marcas.length,
      comparables: errores.length,
      sin_estimacion: marcas.length - errores.length,
      media_px: errores.length ? errores.reduce((total, error) => total + error, 0) / errores.length : null,
    },
  };
}

export function exportarRevision(clips, leer) {
  const filas = clips.map(clip => {
    const registro = leer(clip.id);
    const vista = registro.revision?.vista ?? 'sin_identificar';
    const eventos = Object.fromEntries(Object.keys(EVENTOS).map(evento => [evento, {
      cuadro: cuadroEvento(clip, registro, evento),
      origen: Object.hasOwn(registro.eventos, evento) ? 'manual' :
        Number.isInteger(clip.eventos?.[evento]) ? 'automatico' : null,
    }]));
    const marcas = registro.marcas.map(m => ({ ...m,
      error_px: m.estimado && registro.revision?.estado !== 'excluido' ?
        Math.hypot(m.manual[0] - m.estimado[0], m.manual[1] - m.estimado[1]) : null,
    }));
    return { clip: clip.id, fuente: clip.fuente ?? null, vista, revision: registro.revision, eventos, marcas };
  });

  return {
    version: 1,
    resumen: {
      total: resumir(filas),
      por_vista: Object.fromEntries(vistas.map(vista => [vista, resumir(filas.filter(f => f.vista === vista))])),
    },
    revisiones: filas.map(({ marcas, ...fila }) => fila),
    marcas: filas.flatMap(fila => fila.marcas),
  };
}
