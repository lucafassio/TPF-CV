export const EVENTOS = {
  inicio_concentrico: 'Inicio de la subida',
  inicio_lanzamiento: 'Inicio del lanzamiento',
  liberacion: 'Liberación',
};

export function cuadroValido(clip, cuadro) {
  return Number.isInteger(cuadro) && cuadro >= 0 && cuadro < clip.cuadros;
}

export function cuadroEvento(clip, registro, evento) {
  const cuadro = registro.eventos[evento] ?? clip.eventos?.[evento];
  return cuadroValido(clip, cuadro) ? cuadro : null;
}

export function esCuadroClave(clip, registro, cuadro) {
  return cuadroValido(clip, cuadro) && Object.keys(EVENTOS).some(evento =>
    cuadro === cuadroEvento(clip, registro, evento));
}

export function abrirBitacora(storage, fuentes = {}) {
  const prefijo = 'bard:revision:v1:';
  const clave = id => `${prefijo}${id}:${fuentes[id] ?? ''}`;

  function leer(id) {
    const guardado = storage.getItem(clave(id));
    return guardado ? JSON.parse(guardado) : { revision: null, eventos: {}, marcas: [] };
  }

  function actualizar(id, cambiar) {
    const registro = leer(id);
    cambiar(registro);
    storage.setItem(clave(id), JSON.stringify(registro));
    return registro;
  }

  return {
    leer,
    guardarRevision(id, revision) {
      const motivo = revision.motivo?.trim() ?? '';
      if (revision.estado === 'excluido' && !motivo) {
        throw new Error('Indicá el motivo de exclusión.');
      }
      return actualizar(id, registro => { registro.revision = { ...revision, motivo }; });
    },
    elegirEvento(clip, evento, cuadro) {
      if (!Object.hasOwn(EVENTOS, evento) || !cuadroValido(clip, cuadro)) {
        throw new Error('Elegí un cuadro válido para el evento.');
      }
      return actualizar(clip.id, registro => {
        const anterior = cuadroEvento(clip, registro, evento);
        const sigueSiendoClave = Object.keys(EVENTOS).some(otro =>
          otro !== evento && cuadroEvento(clip, registro, otro) === anterior);
        if (anterior !== cuadro && !sigueSiendoClave && registro.marcas.some(m => m.cuadro === anterior)) {
          throw new Error('Borrá las marcas del cuadro anterior antes de cambiar el evento.');
        }
        registro.eventos[evento] = cuadro;
      });
    },
    guardarMarca(clip, cuadro, articulacion, manual) {
      return actualizar(clip.id, registro => {
        if (!esCuadroClave(clip, registro, cuadro)) {
          throw new Error('Elegí un cuadro clave antes de marcar.');
        }
        if (registro.revision?.estado === 'excluido') {
          throw new Error('Volvé a incluir el clip para guardar marcas nuevas.');
        }
        const [x, y] = manual;
        if (!Number.isFinite(x) || !Number.isFinite(y) || x < 0 || y < 0 || x >= clip.ancho || y >= clip.alto) {
          throw new Error('Marcá un punto dentro de la imagen.');
        }
        const estimado = clip.poses[cuadro]?.[articulacion] ?? null;
        registro.marcas = registro.marcas.filter(m => m.cuadro !== cuadro || m.articulacion !== articulacion);
        registro.marcas.push({ clip: clip.id, cuadro, articulacion, manual, estimado });
      });
    },
    borrarMarca(id, cuadro, articulacion) {
      return actualizar(id, registro => {
        registro.marcas = registro.marcas.filter(m => m.cuadro !== cuadro || m.articulacion !== articulacion);
      });
    },
  };
}
