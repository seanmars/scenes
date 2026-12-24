const RAD = Math.PI / 180;
const ROTUNDA_R = 21.7;
const DRUM_R = 27.9;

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
  if (Math.tan(entrance * RAD) * ROTUNDA_R < 4 && entrance < 20) return Math.min(27 / Math.cos(entrance * RAD), 4 / Math.max(1e-6, Math.sin(entrance * RAD)));
  if ([45, 135, 225, 315].some((centre) => angleBetween(azimuth, centre) < 11.3)) return 25.85;
  const side = Math.min(angleBetween(azimuth, 90), angleBetween(azimuth, 270));
  if (side < 11.3) return Math.max(ROTUNDA_R, arcRecess(side, 22, 4.3));
  const apse = angleBetween(azimuth, 180);
  if (apse < 12) return Math.max(ROTUNDA_R, arcRecess(apse, 21.7, 4.5));
  return ROTUNDA_R;
}

function outerWall() {
  const blockFoot = Math.asin(16.65 / DRUM_R) / RAD;
  const buttress = Math.asin(7.4 / DRUM_R) / RAD;
  const side = [];
  for (let a = blockFoot; a <= 180 - buttress; a += 2) side.push([Math.sin(a * RAD) * DRUM_R, Math.cos(a * RAD) * DRUM_R]);
  const niche = Array.from({ length: 13 }, (_, k) => [11.45 - Math.cos(k * 15 * RAD) * 2.93, 33.4 - Math.sin(k * 15 * RAD) * 2.93]);
  const half = [[2.93, 27], [2.93, 28.6], [5.63, 28.6], [5.63, 33.4], ...niche, [16.65, 33.4], [16.65, 35.07], [16.65, Math.cos(blockFoot * RAD) * DRUM_R], ...side, [7.4, -Math.cos(buttress * RAD) * DRUM_R], [7.4, -29.9]];
  return [...half, ...half.map(([x, z]) => [-x, z]).reverse()].map(([x, z]) => plan(x, z));
}

function innerWall() {
  const points = [];
  for (let a = 0; a < 360; a += 1) points.push(planPolar(innerRadius(a), a));
  return points;
}

export const PLAN_WALL = `${polyline(outerWall(), true)}${polyline(innerWall(), true)}`;
export const PLAN_STYLOBATE = polyline([plan(17.1, 35), plan(17.1, 49.6), plan(-17.1, 49.6), plan(-17.1, 35)]);

export const PLAN_COLUMNS = [
  ...[-15.95, -11.45, -6.9, -2.4, 2.4, 6.9, 11.45, 15.95].map((x) => plan(x, 48.3)),
  ...[-15.95, -6.9, 6.9, 15.95].flatMap((x) => [plan(x, 43.56), plan(x, 38.83)]),
  ...[45, 90, 135, 225, 270, 315].flatMap((a) => [planPolar(22.35, a - 4.6), planPolar(22.35, a + 4.6)]),
];

export function isStandable(x, z) {
  const radius = Math.hypot(x, z);
  if (radius < 19.5) return true;
  if (Math.abs(x) < 2.2 && z > 0 && z < 60) return true;
  if (Math.abs(x) < 17.5 && z > 36.5 && z < 50) return PLAN_COLUMNS.every(([px, py]) => Math.hypot(px + x, py + z) > 1.6);
  const outside = radius > 30.5 && !(Math.abs(x) < 18.5 && z > 0 && z < 51) && !(Math.abs(x) < 9 && z < 0 && z > -31);
  return outside && Math.abs(x) < 33 && z > -41 && z < 105 && Math.hypot(x, z - 80) > 7;
}

const RINGS = [[25.2, 33.9], [23.79, 34.67], [22.92, 35.54], [21.78, 36.37], [20.63, 37.22], [19.49, 38.07], [18.35, 39.35]];

function domeArc(from, to, count = 18) {
  return Array.from({ length: count + 1 }, (_, k) => {
    const r = from + (to - from) * (k / count);
    return [r, 19.67 + Math.sqrt(25.66 ** 2 - r ** 2)];
  });
}

function halfShell() {
  const rings = [];
  let height = 31;
  for (const [radius, top] of RINGS) {
    rings.push([radius, height], [radius, top]);
    height = top;
  }
  return [...rings, ...domeArc(16.47, 6.08), [6.08, 44.85], [4.46, 44.85]];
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
    const angle = (k / 32) * Math.acos(4.46 / ROTUNDA_R);
    return [Math.cos(angle) * ROTUNDA_R, 21.7 + Math.sin(angle) * ROTUNDA_R];
  });
  const vault = (k) => [21.7 + Math.cos(k * 15 * RAD) * 4.5, 12.4 + Math.sin(k * 15 * RAD) * 4.5];
  const apse = [[26.2, 0], ...[0, 1, 2, 3, 4, 5, 6].map(vault)];
  return [
    [[-27, 0], [26.2, 0]],
    [...apse, [21.7, 21.7], ...dome, [4.46, 44.85]],
    [[-4.46, 44.85], ...dome.map(([x, y]) => [-x, y]).reverse(), [-21.7, 16.9], [-27, 16.9], [-27, 11.9]],
  ];
}

export const toPath = (points) => polyline(points.map(([x, y]) => [x, -y]));
