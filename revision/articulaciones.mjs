export const ARTICULACIONES = [
  'Nariz', 'Ojo izquierdo', 'Ojo derecho', 'Oreja izquierda', 'Oreja derecha',
  'Hombro izquierdo', 'Hombro derecho', 'Codo izquierdo', 'Codo derecho',
  'Muñeca izquierda', 'Muñeca derecha', 'Cadera izquierda', 'Cadera derecha',
  'Rodilla izquierda', 'Rodilla derecha', 'Tobillo izquierdo', 'Tobillo derecho',
  'Dedo mayor del pie izquierdo', 'Dedo menor del pie izquierdo', 'Talón izquierdo',
  'Dedo mayor del pie derecho', 'Dedo menor del pie derecho', 'Talón derecho',
];

export const LINEAS = [
  [0, 1], [0, 2], [1, 3], [2, 4], [5, 6], [5, 7], [6, 8], [7, 9], [8, 10],
  [5, 11], [6, 12], [11, 12], [11, 13], [12, 14], [13, 15], [14, 16],
  [15, 19], [19, 17], [19, 18], [16, 22], [22, 20], [22, 21],
];

export const GRUPOS = [{ nombre: 'Cuerpo', inicio: 0, fin: ARTICULACIONES.length }];
for (const [lado, muneca] of [['izquierda', 9], ['derecha', 10]]) {
  const inicio = ARTICULACIONES.length;
  ARTICULACIONES.push(`Base de la mano ${lado}`);
  LINEAS.push([muneca, inicio]);
  for (const dedo of ['Pulgar', 'Índice', 'Medio', 'Anular', 'Meñique']) {
    let anterior = inicio;
    for (const parte of ['base', 'centro', 'extremo', 'punta']) {
      LINEAS.push([anterior, ARTICULACIONES.length]);
      anterior = ARTICULACIONES.length;
      ARTICULACIONES.push(`${dedo} ${lado === 'izquierda' ? 'izquierdo' : 'derecho'} · ${parte}`);
    }
  }
  GRUPOS.push({ nombre: `Mano ${lado}`, inicio, fin: ARTICULACIONES.length });
}
