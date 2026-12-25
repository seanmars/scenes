/** Lamps in spaces that are smaller than the light grid. Each one is a glowing strip; three.js axes, metres. */
const STRIPS = [
  { from: [-19.39, 0.45, -8.20], to: [-19.51, 0.45, -7.92], colour: [1.0, 0.52, 0.16], power: 0.34, reach: 1.5 },
  { from: [-0.47, 6.75, -26.02], to: [-0.47, 7.45, -26.02], colour: [1.0, 0.60, 0.22], power: 0.07, reach: 1.2 },
  { from: [0.47, 6.75, -26.02], to: [0.47, 7.45, -26.02], colour: [1.0, 0.60, 0.22], power: 0.07, reach: 1.2 },
];

const vec3 = (values) => `vec3(${values.map((value) => value.toFixed(3)).join(', ')})`;
const strip = ({ from, to, colour, power, reach }) => `  sum += stripLight(p, n, v, diffuse, f0, rough, ${vec3(from)}, ${vec3(to)}, ${reach.toFixed(2)}) * ${vec3(colour.map((value) => value * power))};`;

/** Needs BRDF. */
export const NEAR_LAMPS = /* glsl */ `
vec3 stripLight(vec3 p, vec3 n, vec3 v, vec3 diffuse, vec3 f0, float rough, vec3 from, vec3 to, float reach) {
  vec3 along = to - from;
  vec3 toward = from + along * saturate(dot(p - from, along) / dot(along, along)) - p;
  float squared = dot(toward, toward), edge = squared / (reach * reach);
  if (edge >= 1.0) return vec3(0.0);
  float fade = 1.0 - edge * edge;
  return directLight(n, v, toward / sqrt(squared), diffuse, f0, max(rough, 0.25)) * fade * fade / (squared + 0.01);
}
vec3 nearLamps(vec3 p, vec3 n, vec3 v, vec3 diffuse, vec3 f0, float rough) {
  vec3 sum = vec3(0.0);
${STRIPS.map(strip).join('\n')}
  return sum;
}
`;
