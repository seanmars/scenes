import * as DIMS from '../dims.json';

const RAD = Math.PI / 180;
const { ROTUNDA_R, DRUM_R, OCULUS_R, Z_OCULUS_RIM: RIM_Y } = DIMS;

const point = ([x, y]) => `${x.toFixed(2)} ${y.toFixed(2)}`;
const polyline = (points, closed = false) => `M${points.map(point).join('L')}${closed ? 'Z' : ''}`;
const plan = (x, z) => [-x, -z];
const planPolar = (radius, azimuth) => plan(Math.sin(azimuth * RAD) * radius, Math.cos(azimuth * RAD) * radius);

function angleBetween(a, b) {
  return Math.abs(((a - b + 540) % 360) - 180);
}

function arcRecess(offset, centre, radius) {
  const across = Math.sin(offset * RAD) * centre;
  return Math.abs(across) < radius ? Math.cos(offset * RAD) * centre + Math.sqrt(radius ** 2 - across ** 2) : 0;
}

function innerRadius(azimuth) {
  const entrance = angleBetween(azimuth, 0);
  const half = DIMS.ENTRANCE_HALF_WIDTH;
  if (Math.tan(entrance * RAD) * ROTUNDA_R < half && entrance < 20) return Math.min(-DIMS.PASSAGE_FRONT_Y / Math.cos(entrance * RAD), half / Math.max(1e-6, Math.sin(entrance * RAD)));
  const nearest = (centres) => Math.min(...centres.map((centre) => angleBetween(azimuth, centre)));
  if (nearest(DIMS.EXEDRA_TRAPEZOID_AZIMUTHS) < DIMS.EXEDRA_HALF_ANGLE) return DIMS.EXEDRA_TRAPEZOID_BACK_R;
  const side = nearest(DIMS.EXEDRA_SEMICIRCULAR_AZIMUTHS);
  if (side < DIMS.EXEDRA_HALF_ANGLE) return Math.max(ROTUNDA_R, arcRecess(side, DIMS.EXEDRA_SEMICIRCLE_CENTRE_R, DIMS.EXEDRA_SEMICIRCLE_R));
  const apse = angleBetween(azimuth, DIMS.APSE_AZIMUTH);
  if (apse < 12.5) return Math.max(ROTUNDA_R, arcRecess(apse, DIMS.APSE_CENTRE_R, DIMS.APSE_R));
  return ROTUNDA_R;
}

function outerWall() {
  const { BLOCK_HALF_WIDTH: block, BUTTRESS_HALF_WIDTH: rear, DOOR_HALF_WIDTH: door, RECESS_HALF_WIDTH: recess, NICHE_X, NICHE_R } = DIMS;
  const [front, antae, back, recessBack, passage] = [DIMS.BLOCK_FRONT_Y, DIMS.BLOCK_ANTAE_FRONT_Y, DIMS.BUTTRESS_BACK_Y, DIMS.RECESS_BACK_Y, DIMS.PASSAGE_FRONT_Y].map((y) => -y);
  const blockFoot = Math.asin(block / DRUM_R) / RAD;
  const buttress = Math.asin(rear / DRUM_R) / RAD;
  const side = [];
  for (let a = blockFoot; a <= 180 - buttress; a += 2) side.push([Math.sin(a * RAD) * DRUM_R, Math.cos(a * RAD) * DRUM_R]);
  const niche = Array.from({ length: 13 }, (_, k) => [NICHE_X - Math.cos(k * 15 * RAD) * NICHE_R, front - Math.sin(k * 15 * RAD) * NICHE_R]);
  const half = [[door, passage], [door, recessBack], [recess, recessBack], [recess, front], ...niche, [block, front], [block, antae], [block, Math.cos(blockFoot * RAD) * DRUM_R], ...side, [rear, -Math.cos(buttress * RAD) * DRUM_R], [rear, back]];
  return [...half, ...half.map(([x, z]) => [-x, z]).reverse()].map(([x, z]) => plan(x, z));
}

function innerWall() {
  const points = [];
  for (let a = 0; a < 360; a += 1) points.push(planPolar(innerRadius(a), a));
  return points;
}

export const PLAN_WALL = `${polyline(outerWall(), true)}${polyline(innerWall(), true)}`;
export const PLAN_STYLOBATE = polyline([[1, 35], [1, -DIMS.STYLOBATE_FRONT_Y], [-1, -DIMS.STYLOBATE_FRONT_Y], [-1, 35]].map(([side, z]) => plan(side * DIMS.STYLOBATE_HALF_WIDTH, z)));

export const PLAN_COLUMNS = [
  ...DIMS.COLUMN_X_FRONT.map((x) => plan(x, -DIMS.COLUMN_Y_FRONT)),
  ...DIMS.COLUMN_X_INNER.flatMap((x) => DIMS.COLUMN_Y_INNER.map((y) => plan(x, -y))),
  ...[...DIMS.EXEDRA_TRAPEZOID_AZIMUTHS, ...DIMS.EXEDRA_SEMICIRCULAR_AZIMUTHS].flatMap((a) => [-1, 1].map((side) => planPolar(DIMS.EXEDRA_COLUMN_R, a + side * DIMS.EXEDRA_COLUMN_OFFSET_ANGLE))),
  ...[-1, 1].map((side) => plan(side * DIMS.APSE_FLANK_COLUMN_X, -DIMS.APSE_FLANK_COLUMN_Y)),
];

export function isStandable(x, z) {
  const radius = Math.hypot(x, z);
  if (radius < 19.5) return Math.abs(x) > 4 || z > -17.5;
  if (Math.abs(x) < 2.2 && z > 0 && z < 60) return true;
  if (Math.abs(x) < 17.5 && z > 36.5 && z < 50) return PLAN_COLUMNS.every(([px, py]) => Math.hypot(px + x, py + z) > 1.6);
  const outside = radius > 30.5 && !(Math.abs(x) < 18.5 && z > 0 && z < 51) && !(Math.abs(x) < 9 && z < 0 && z > -31);
  return outside && Math.abs(x) < 33 && z > -41 && z < 105 && Math.hypot(x, z - 80) > 7;
}

const RINGS = [[DIMS.ATTIC_RING_R, DIMS.Z_ATTIC_RING[1]], ...DIMS.STEP_RINGS_R.map((radius, k) => [radius, DIMS.STEP_RINGS_TOP_Z[k]])];

function domeArc(from, to, count = 18) {
  return Array.from({ length: count + 1 }, (_, k) => {
    const r = from + (to - from) * (k / count);
    return [r, DIMS.DOME_SHELL_CENTRE_Z + Math.sqrt(DIMS.DOME_SHELL_R ** 2 - r ** 2)];
  });
}

function halfShell() {
  const rings = [];
  let height = DIMS.Z_BLOCK_TOP;
  for (const [radius, top] of RINGS) {
    rings.push([radius, height], [radius, top]);
    height = top;
  }
  return [...rings, ...domeArc(DIMS.DOME_SHELL_FOOT[0], DIMS.OCULUS_OUTER_R), [DIMS.OCULUS_OUTER_R, RIM_Y], [OCULUS_R, RIM_Y]];
}

export function profilePoints() {
  const front = [[-60, -0.45], [-51, -0.45], [-51, -0.1], [-49.6, -0.1], [-49.6, 0], [-49.1, 0], [-49, 13], [-49.4, 14.15], [-49, 14.15], [-49, 16.2], [-50.3, 17.25], [-50.3, 25.3], [-33.4, 25.3], [-33.4, 29.9], [-34.6, 31]];
  const near = halfShell().map(([r, y]) => [-r, y]);
  const far = halfShell().reverse();
  const back = [[29.1, 31], [27.9, 29.9], [27.9, 22.3], [29, 22.3], [27.9, 21.25], [27.9, 12.8], [28.65, 12.8], [27.9, 12.15], [27.9, -0.45], [40, -0.45]];
  return [...front, ...near, ...far, ...back];
}

export function sectionPoints() {
  const dome = Array.from({ length: 33 }, (_, k) => {
    const angle = (k / 32) * Math.acos(OCULUS_R / ROTUNDA_R);
    return [Math.cos(angle) * ROTUNDA_R, DIMS.Z_SPRINGING + Math.sin(angle) * ROTUNDA_R];
  });
  const vault = (k) => [DIMS.APSE_CENTRE_R + Math.cos(k * 15 * RAD) * DIMS.APSE_R, DIMS.Z_ARCH_SPRINGING + Math.sin(k * 15 * RAD) * DIMS.APSE_R];
  const back = DIMS.APSE_CENTRE_R + DIMS.APSE_R;
  const crown = DIMS.Z_ENTRANCE_ARCH_SPRINGING + DIMS.ENTRANCE_HALF_WIDTH;
  const door = DIMS.PASSAGE_FRONT_Y;
  return [
    [[door, 0], [back, 0]],
    [[back, 0], ...[0, 1, 2, 3, 4, 5, 6].map(vault), [ROTUNDA_R, DIMS.Z_SPRINGING], ...dome, [OCULUS_R, RIM_Y]],
    [[-OCULUS_R, RIM_Y], ...dome.map(([x, y]) => [-x, y]).reverse(), [-ROTUNDA_R, crown], [door, crown], [door, DIMS.Z_DOOR_TOP]],
  ];
}

export const toPath = (points) => polyline(points.map(([x, y]) => [x, -y]));
