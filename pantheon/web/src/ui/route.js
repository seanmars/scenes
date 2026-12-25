import { ROTUNDA_R, APSE_CENTRE_R, APSE_R, ENTRANCE_HALF_WIDTH, Z_OCULUS_INNER } from '../dims.json';

const isInside = ([x, y, z]) => y < Z_OCULUS_INNER && (Math.hypot(x, z) < APSE_CENTRE_R + APSE_R || (Math.abs(x) < ENTRANCE_HALF_WIDTH && z > 0 && z < 30));
const isInPortico = ([x, y, z]) => y < 14 && Math.abs(x) < 17 && z >= 30 && z < 50;

const DOOR_WAY = [[0, 2, 22], [0, 2, 36], [0, 2.4, 55]];
const OCULUS_WAY = [[0, 30, 0], [0, 52, 0]];

function crossesBuilding(a, b) {
  for (let k = 1; k < 16; k += 1) {
    const t = k / 16;
    const [x, y, z] = [0, 1, 2].map((axis) => a[axis] + (b[axis] - a[axis]) * t);
    const inDrum = Math.hypot(x, z) < 30 && y < 47;
    const inFront = Math.abs(x) < 18 && z > 0 && z < 51 && y < 32;
    if (inDrum || inFront) return true;
  }
  return false;
}

function overTheTop(a, b) {
  const middle = [(a[0] + b[0]) / 2, 0, (a[2] + b[2]) / 2];
  const reach = Math.max(Math.hypot(middle[0], middle[2]), 1);
  const push = Math.max(1, 34 / reach);
  return [middle[0] * push, Math.max(54, a[1], b[1]), middle[2] * push];
}

function outOfRecess([x, y, z]) {
  const reach = Math.hypot(x, z);
  if (reach < ROTUNDA_R - 2 || y > 12 || (Math.abs(x) < ENTRANCE_HALF_WIDTH && z > 0)) return [];
  const scale = (ROTUNDA_R - 5) / reach;
  return [[x * scale, y, z * scale]];
}

export function routeBetween(from, to) {
  const [start, end] = [isInside(from), isInside(to)];
  if (start && end) return [...outOfRecess(from), ...outOfRecess(to)];
  if (start !== end) {
    const outside = start ? to : from;
    const way = outside[1] > 30 ? OCULUS_WAY : isInPortico(outside) ? DOOR_WAY.slice(0, 2) : DOOR_WAY;
    return start ? way : [...way].reverse();
  }
  const exits = [isInPortico(from) && [0, 2.4, 55], isInPortico(to) && [0, 2.4, 55]].filter(Boolean);
  if (exits.length === 1) return Math.hypot(from[0] - to[0], from[2] - to[2]) > 45 ? exits : [];
  return crossesBuilding(from, to) ? [overTheTop(from, to)] : [];
}

export function routeLength(from, path, to) {
  const points = [from, ...path, to];
  return points.slice(1).reduce((sum, point, k) => sum + Math.hypot(...point.map((value, axis) => value - points[k][axis])), 0);
}
