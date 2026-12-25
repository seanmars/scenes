import { AXIS_OFFSET, skyDirection, sunAt, sunTimes } from './astronomy.js';
import { clock } from './format.js';
import {
  ROTUNDA_R as R, DRUM_R as DRUM, OCULUS_R, Z_OCULUS_INNER as OCULUS_LOW, Z_OCULUS_RIM as OCULUS_TOP, Z_SPRINGING as SPRINGING, EXEDRA_COLUMN_R as COLUMN_RING, Z_BLOCK_TOP, Z_PEDIMENT_APEX, Z_PIAZZA, PORTICO_COLUMN_H,
} from '../dims.json';

const RAD = Math.PI / 180;
const GROUND = -0.38;
const FLOOR = 0.05;
export const SKY_RADIUS = 68;

const STONE = [0.94, 0.9, 0.82];
const BRONZE = [0.88, 0.68, 0.4];
const PORPHYRY = [0.89, 0.55, 0.48];
const SUN = [1, 0.85, 0.55];

const metres = (value, digits = 1) => value.toFixed(digits);
const range = (count) => Array.from({ length: count + 1 }, (_, k) => k / count);
const polar = (radius, azimuth, y) => [Math.sin(azimuth * RAD) * radius, y, Math.cos(azimuth * RAD) * radius];
const flatCircle = (radius, y, count = 96) => range(count).map((t) => polar(radius, t * 360, y));
const meridian = (azimuth, count = 96) => range(count).map((t) => {
  const angle = -90 + t * 360;
  const [x, , z] = polar(Math.cos(angle * RAD) * R, azimuth, 0);
  return [x, R + Math.sin(angle * RAD) * R, z];
});
const add = (a, b, k = 1) => a.map((value, axis) => value + b[axis] * k);
const middle = (a, b) => a.map((value, axis) => (value + b[axis]) / 2);

export function drawSphere(pen, labels) {
  for (const azimuth of [0, 90]) pen.polyline(meridian(azimuth), { color: STONE, width: 1.7 });
  pen.polyline(flatCircle(R, R), { color: STONE, width: 1.7 });
  for (const azimuth of [22.5, 45, 67.5, 112.5, 135, 157.5]) pen.polyline(meridian(azimuth, 72), { color: STONE, width: 0.9, alpha: 0.34, from: 0.2 });
  for (const elevation of [-60, -45, -30, -15, 15, 30, 45, 60]) {
    pen.polyline(flatCircle(Math.cos(elevation * RAD) * R, R + Math.sin(elevation * RAD) * R, 72), { color: STONE, width: 0.9, alpha: 0.34, from: 0.35 });
  }
  pen.polyline([[0, 0, 0], [0, R * 2, 0]], { color: BRONZE, dash: 0.9, width: 1.2 });
  for (const axis of [[1, 0, 0], [0, 0, 1]]) pen.polyline([add([0, R, 0], axis, -0.7), add([0, R, 0], axis, 0.7)], { color: BRONZE, width: 1.6 });
  pen.polyline(flatCircle(0.8, FLOOR, 40), { color: BRONZE, width: 1.6 });
  for (const axis of [[1, 0, 0], [0, 0, 1]]) pen.polyline([add([0, FLOOR, 0], axis, -1.3), add([0, FLOOR, 0], axis, 1.3)], { color: BRONZE, width: 1.2 });
  labels.push(
    { text: '球心', position: [0, R, 0], offset: [14, 0], align: 'left', color: BRONZE, size: 13 },
    { text: '接地點', position: [0, FLOOR, 0], offset: [16, -4], align: 'left', color: BRONZE, size: 13 },
    { text: `球的赤道, 起拱線高出約 ${metres(SPRINGING - R)} m`, position: polar(R, 212, R), offset: [0, 14], color: STONE, size: 13 },
  );
}

function dimension(pen, labels, a, b, text, { tick = [0, 0, 1], witness = [], offset = [0, 13], align = 'center', at = 0.5, color = STONE } = {}) {
  pen.polyline([a, b], { color, width: 1.4 });
  const length = Math.hypot(...add(b, a, -1));
  const along = add(b, a, -1).map((value) => value / length);
  const slash = tick.map((value, axis) => (value + along[axis]) * 0.45);
  for (const end of [a, b]) pen.polyline([add(end, slash, -1), add(end, slash)], { color, width: 1.9, from: 0.4 });
  for (const [start, end] of witness) pen.polyline([start, end], { color, width: 0.9, alpha: 0.5 });
  labels.push({ text, position: add(a, add(b, a, -1), at), offset, align, color, size: 15 });
}

export function drawDimensions(pen, labels) {
  const side = { offset: [12, 0], align: 'left' };
  dimension(pen, labels, [-R, R, 0], [R, R, 0], `內徑 ${metres(R * 2, 2)} m`, { tick: [0, 1, 0], at: 0.3 });
  dimension(pen, labels, [0, 0, 0], [0, SPRINGING + R, 0], `地面到假想球頂 ${metres(SPRINGING + R, 2)} m`, { tick: [1, 0, 0], at: 0.74, ...side });
  dimension(pen, labels, polar(20.8, 242, 0), polar(20.8, 242, SPRINGING), `圓筒牆 ${metres(SPRINGING, 2)} m`, { tick: polar(1, 152, 0), at: 0.4, ...side });
  dimension(pen, labels, [-OCULUS_R, OCULUS_LOW, 0], [OCULUS_R, OCULUS_LOW, 0], `圓眼 ${metres(OCULUS_R * 2, 2)} m`, { tick: [0, 1, 0], offset: [0, -15] });
  dimension(pen, labels, polar(R, 292.5, 1.3), polar(DRUM, 292.5, 1.3), `牆厚 ${metres(DRUM - R)} m`, { tick: [0, 1, 0] });
  dimension(pen, labels, [0, Z_PIAZZA, -35], [0, OCULUS_TOP, -35], `總高 ${metres(OCULUS_TOP - Z_PIAZZA)} m`, { tick: [0, 0, 1], witness: [[[0, OCULUS_TOP, -6.3], [0, OCULUS_TOP, -35.8]]], ...side, at: 0.84 });
  dimension(pen, labels, [0, Z_PIAZZA, -32.2], [0, Z_BLOCK_TOP, -32.2], `圓筒牆外高 ${metres(Z_BLOCK_TOP - Z_PIAZZA)} m`, { tick: [0, 0, 1], witness: [[[0, Z_BLOCK_TOP, -29.1], [0, Z_BLOCK_TOP, -33]]], ...side, at: 0.6 });
  dimension(pen, labels, [-DRUM, GROUND, -38], [DRUM, GROUND, -38], `外徑 ${metres(DRUM * 2)} m`, { tick: [0, 0, 1], witness: [[[-DRUM, GROUND, 0], [-DRUM, GROUND, -38.8]], [[DRUM, GROUND, 0], [DRUM, GROUND, -38.8]]] });
  dimension(pen, labels, [-18.6, 0, 48.3], [-18.6, PORTICO_COLUMN_H, 48.3], `柱高 ${metres(PORTICO_COLUMN_H, 2)} m`, { tick: [0, 0, 1], witness: [[[-16.6, PORTICO_COLUMN_H, 48.3], [-19.3, PORTICO_COLUMN_H, 48.3]]], offset: [-12, 0], align: 'right' });
  dimension(pen, labels, [19.8, Z_PIAZZA, 50.4], [19.8, Z_PEDIMENT_APEX, 50.4], `山牆頂 ${metres(Z_PEDIMENT_APEX - Z_PIAZZA)} m`, { tick: [1, 0, 0], witness: [[[0, Z_PEDIMENT_APEX, 50.4], [20.6, Z_PEDIMENT_APEX, 50.4]]], ...side });
  dimension(pen, labels, [-15.95, GROUND, 52.6], [15.95, GROUND, 52.6], '角柱中心距 31.9 m', { tick: [0, 0, 1], witness: [[[-15.95, GROUND, 50.6], [-15.95, GROUND, 53.4]], [[15.95, GROUND, 50.6], [15.95, GROUND, 53.4]]], offset: [0, -15] });
  dimension(pen, labels, [-33, GROUND, -29.9], [-33, GROUND, 50.3], '全長 80.2 m', { tick: [1, 0, 0], witness: [[[-7.6, GROUND, -29.9], [-33.8, GROUND, -29.9]], [[-18, GROUND, 50.3], [-33.8, GROUND, 50.3]]] });
}

export function drawAxes(pen, labels) {
  const thin = { color: STONE, width: 1, alpha: 0.5 };
  pen.polyline([[0, FLOOR, -34], [0, FLOOR, 50]], { color: BRONZE, width: 1.7, dash: 2.4 });
  pen.polyline([[0, GROUND, 50], [0, GROUND, 104]], { color: BRONZE, width: 1.4, alpha: 0.8, dash: 2.4 });
  pen.polyline([[-34, FLOOR, 0], [34, FLOOR, 0]], { color: BRONZE, width: 1.7, dash: 2.4 });
  for (let k = 0; k < 16; k += 1) {
    if (k % 4) pen.polyline([polar(2.2, k * 22.5, FLOOR), polar(k % 2 ? DRUM : DRUM + 1.4, k * 22.5, FLOOR)], thin);
  }
  pen.polyline(flatCircle(2.2, FLOOR, 48), thin);
  pen.polyline(flatCircle(R, FLOOR), { color: STONE, width: 1.6 });
  pen.polyline(flatCircle(DRUM, FLOOR), { color: STONE, width: 1.6 });
  pen.polyline(flatCircle(COLUMN_RING, FLOOR, 128), { color: BRONZE, width: 1.3, dash: 1.1 });
  const half = COLUMN_RING / Math.SQRT2;
  const square = (z) => [[-half, FLOOR, z - half], [half, FLOOR, z - half], [half, FLOOR, z + half], [-half, FLOOR, z + half], [-half, FLOOR, z - half]];
  pen.polyline(square(0), { color: PORPHYRY, width: 1.4, dash: 0.8 });
  pen.polyline(square(half * 2), { color: PORPHYRY, width: 1.4, dash: 0.8 });
  const north = -AXIS_OFFSET;
  pen.polyline([polar(31, north, GROUND), polar(62, north, GROUND)], { color: STONE, width: 1.6 });
  pen.polyline([polar(59.6, north - 1, GROUND), polar(62, north, GROUND), polar(59.6, north + 1, GROUND)], { color: STONE, width: 1.6 });
  pen.polyline(range(8).map((t) => polar(56, north * t, GROUND)), { color: STONE, width: 1.2 });
  labels.push(
    { text: '真北', position: polar(62, north, GROUND), offset: [0, 16], color: STONE },
    { text: '軸線偏西 5.5°', position: polar(56, north / 2, GROUND), offset: [0, 15], color: STONE, size: 13 },
    { text: `柱環 ${metres(COLUMN_RING * 2)} m, 約 150 羅馬尺`, position: polar(COLUMN_RING, 45, FLOOR), offset: [0, 14], color: BRONZE },
    { text: '16 等分', position: polar(12, 78, FLOOR), offset: [0, 12], color: STONE, size: 13 },
    { text: '推測: 內接正方形', position: [0, FLOOR, -half], offset: [0, 13], color: PORPHYRY },
    { text: '推測: 翻轉後定出門廊柱位', position: [0, FLOOR, half * 3], offset: [0, -13], color: PORPHYRY },
  );
}

const onSky = (azimuth, elevation, radius = SKY_RADIUS) => skyDirection(azimuth, elevation).map((value) => value * radius);

function dayCurve(day, count = 72) {
  const { sunrise, sunset } = sunTimes(day);
  return range(count).map((t) => {
    const { azimuth, elevation } = sunAt(day, sunrise + (sunset - sunrise) * t);
    return onSky(azimuth, Math.max(0, elevation));
  });
}

export function drawSunDay(pen, labels, day) {
  const { sunrise, sunset } = sunTimes(day);
  pen.polyline(dayCurve(day), { color: SUN, width: 2 });
  for (const [reference, name] of [[355, '冬至'], [80, '春分, 秋分'], [172, '夏至']]) {
    pen.polyline(dayCurve(reference, 60), { color: STONE, width: 1, alpha: 0.55, dash: 1.6 });
    const { azimuth, elevation } = sunAt(reference, 12);
    if (Math.abs(sunAt(day, 12).elevation - elevation) > 2.5) labels.push({ text: name, position: onSky(azimuth, elevation), offset: [0, 13], color: STONE, size: 12 });
  }
  pen.polyline(range(120).map((t) => onSky(t * 360, 0)), { color: STONE, width: 1, alpha: 0.4 });
  for (let azimuth = 0; azimuth < 360; azimuth += 10) {
    pen.polyline([onSky(azimuth, 0), onSky(azimuth, 0, SKY_RADIUS + (azimuth % 90 ? 1 : 2.6))], { color: STONE, width: 1.1, alpha: 0.6 });
  }
  for (const [name, azimuth] of [['北', 0], ['東', 90], ['南', 180], ['西', 270]]) labels.push({ text: name, position: onSky(azimuth, 0, SKY_RADIUS + 5), color: STONE, size: 15 });
  for (let hour = Math.ceil(sunrise); hour <= sunset; hour += 1) {
    const { azimuth, elevation } = sunAt(day, hour);
    const inner = onSky(azimuth, elevation, SKY_RADIUS - (hour % 3 ? 0.9 : 1.6));
    const outer = onSky(azimuth, elevation, SKY_RADIUS + (hour % 3 ? 0.9 : 1.6));
    pen.polyline([inner, outer], { color: SUN, width: 1.6 });
    labels.push({ text: String(hour), position: onSky(azimuth, elevation, SKY_RADIUS + 3.4), color: SUN, size: hour % 3 ? 12 : 15 });
  }
  labels.push(
    { text: `日出 ${clock(sunrise)}`, position: dayCurve(day, 1)[0], offset: [0, -16], color: SUN, size: 13 },
    { text: `日落 ${clock(sunset)}`, position: dayCurve(day, 1)[1], offset: [0, -16], color: SUN, size: 13 },
  );
}

function firstSurface(point, direction) {
  const [px, py, pz] = point;
  const [dx, dy, dz] = direction;
  const a = dx * dx + dz * dz;
  const b = px * dx + pz * dz;
  const wall = a > 1e-9 ? (-b + Math.sqrt(b * b - a * (px * px + pz * pz - R * R))) / a : Infinity;
  if (py + wall * dy > SPRINGING) {
    const cy = py - SPRINGING;
    const half = b + cy * dy;
    return { t: -half + Math.sqrt(Math.max(0, half * half - (px * px + cy * cy + pz * pz - R * R))), surface: 'dome' };
  }
  if (py + wall * dy < 0) return { t: -py / dy, surface: 'floor' };
  return { t: wall, surface: 'wall' };
}

function trace(point, direction) {
  const { t, surface } = firstSurface(point, direction);
  const hit = add(point, direction, t);
  const inset = 0.996;
  return { point: surface === 'floor' ? [hit[0], 0.04, hit[2]] : [hit[0] * inset, hit[1], hit[2] * inset], surface };
}

function lensPoint(shift, angle) {
  const origin = [shift[0] / 2, shift[1] / 2];
  const ray = [Math.cos(angle), Math.sin(angle)];
  const reach = (centre) => {
    const [ox, oy] = [origin[0] - centre[0], origin[1] - centre[1]];
    const b = ox * ray[0] + oy * ray[1];
    return -b + Math.sqrt(Math.max(0, b * b - (ox * ox + oy * oy - OCULUS_R ** 2)));
  };
  const radius = Math.min(reach([0, 0]), reach(shift));
  return [origin[0] + ray[0] * radius, OCULUS_LOW, origin[1] + ray[1] * radius];
}

export function beamAt(azimuth, elevation, count = 64) {
  if (elevation <= 1) return null;
  const sun = skyDirection(azimuth, elevation);
  const direction = sun.map((value) => -value);
  const shift = [direction[0], direction[2]].map((value) => (value * (OCULUS_TOP - OCULUS_LOW)) / sun[1]);
  if (Math.hypot(...shift) > OCULUS_R * 1.94) return null;
  const rim = range(count).map((t) => lensPoint(shift, t * Math.PI * 2));
  const centre = trace([shift[0] / 2, OCULUS_LOW, shift[1] / 2], direction);
  return { sun, rim, patch: rim.map((point) => trace(point, direction).point), centre };
}

const SURFACE_NAMES = { floor: '地面', wall: '牆面', dome: '穹頂' };

function describeSpot({ point, surface }) {
  if (surface === 'floor') return `光斑在${SURFACE_NAMES.floor}, 距圓心 ${Math.hypot(point[0], point[2]).toFixed(1)} m`;
  return `光斑在${SURFACE_NAMES[surface]}, 離地 ${point[1].toFixed(1)} m`;
}

export function drawBeam(pen, { azimuth, elevation }) {
  if (elevation < -0.8) return '';
  const place = onSky(azimuth, elevation);
  const axes = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  for (const [u, v] of [[0, 1], [1, 2], [2, 0]]) {
    pen.polyline(range(28).map((t) => add(add(place, axes[u], Math.cos(t * Math.PI * 2) * 1.5), axes[v], Math.sin(t * Math.PI * 2) * 1.5)), { color: SUN, width: 1.8 });
  }
  for (const axis of axes) for (const side of [-1, 1]) pen.polyline([add(place, axis, side * 2.1), add(place, axis, side * 3.3)], { color: SUN, width: 1.8 });
  const beam = beamAt(azimuth, elevation);
  if (!beam) return '';
  const entry = [beam.rim[0], beam.rim[32]].reduce((a, b) => middle(a, b));
  pen.polyline([add(place, beam.sun, -3.6), [entry[0], OCULUS_TOP, entry[2]]], { color: SUN, width: 1.3, dash: 2.2 });
  pen.polyline([[entry[0], OCULUS_TOP, entry[2]], beam.centre.point], { color: SUN, width: 1.5 });
  for (let k = 0; k < 64; k += 8) pen.polyline([beam.rim[k], beam.patch[k]], { color: SUN, width: 1, alpha: 0.45 });
  pen.polyline(beam.rim, { color: SUN, width: 1.6 });
  pen.polyline(beam.patch, { color: SUN, width: 2.2 });
  const spot = beam.centre.point;
  const cross = beam.centre.surface === 'floor' ? [[1, 0, 0], [0, 0, 1]] : [[0, 1, 0], [spot[2] / R, 0, -spot[0] / R]];
  for (const axis of cross) pen.polyline([add(spot, axis, -0.5), add(spot, axis, 0.5)], { color: SUN, width: 1.6 });
  return { text: describeSpot(beam.centre), position: spot, offset: [20, 0], align: 'left', color: SUN, size: 14 };
}

export function drawNoonLine(pen, labels) {
  const noon = (day) => beamAt(180, sunAt(day, 12).elevation, 8)?.centre.point;
  const days = Array.from({ length: 48 }, (_, k) => -10 + (k * 182) / 47);
  pen.polyline(days.map(noon).filter(Boolean), { color: PORPHYRY, width: 1.3, dash: 0.7 });
  for (const [day, name] of [[355, '冬至正午'], [80, '春秋分正午'], [111, '4 月 21 日正午'], [172, '夏至正午']]) {
    const spot = noon(day);
    const side = [Math.cos(AXIS_OFFSET * RAD) * 0.7, 0, Math.sin(AXIS_OFFSET * RAD) * 0.7];
    pen.polyline([add(spot, side, -1), add(spot, side)], { color: PORPHYRY, width: 1.8 });
    labels.push({ text: name, position: add(spot, side), offset: [-10, 0], align: 'right', color: PORPHYRY, size: 13 });
  }
}
