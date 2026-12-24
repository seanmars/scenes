import {
  AdditiveBlending, BufferGeometry, Float32BufferAttribute, GLSL3, LessEqualDepth, Points, RGBAFormat,
  RepeatWrapping, ShaderMaterial, UnsignedByteType,
} from 'three';
import { FullscreenPass } from './FullscreenPass.js';
import { createTarget, hashGlsl } from './noise.js';

const BRIGHT_STARS = `
6.752 -16.72 -1.46 0.00;6.399 -52.70 -0.74 0.15;14.261 19.18 -0.05 1.23;18.616 38.78 0.03 0.00;5.278 46.00 0.08 0.80
5.242 -8.20 0.13 -0.03;7.655 5.22 0.34 0.42;5.919 7.41 0.50 1.85;19.846 8.87 0.77 0.22;4.599 16.51 0.85 1.54
16.490 -26.43 1.06 1.83;13.420 -11.16 0.97 -0.23;7.755 28.03 1.14 1.00;22.961 -29.62 1.16 0.09;20.690 45.28 1.25 0.09
10.140 11.97 1.35 -0.11;6.977 -28.97 1.50 -0.21;7.577 31.89 1.58 0.03;17.560 -37.10 1.62 -0.22;5.419 6.35 1.64 -0.22
5.438 28.61 1.65 -0.13;5.604 -1.20 1.69 -0.18;5.679 -1.94 1.77 -0.21;12.900 55.96 1.77 -0.02;11.062 61.75 1.79 1.07
3.405 49.86 1.80 0.48;18.403 -34.38 1.85 -0.03;7.140 -26.39 1.84 0.68;13.792 49.31 1.86 -0.19;17.622 -42.99 1.87 0.40
5.992 44.95 1.90 0.03;6.629 16.40 1.92 0.00;6.378 -17.96 1.98 -0.23;9.460 -8.66 1.98 1.44;2.120 23.46 2.00 1.15
2.530 89.26 1.98 0.60;0.726 -17.99 2.02 1.02;18.921 -26.30 2.05 -0.22;5.796 -9.67 2.06 -0.17;0.140 29.09 2.06 -0.11
1.162 35.62 2.05 1.58;14.845 74.16 2.08 1.47;17.582 12.56 2.07 0.15;3.136 40.96 2.12 -0.05;2.065 42.33 2.17 1.37
11.818 14.57 2.13 0.09;0.675 56.54 2.23 1.17;0.153 59.15 2.27 0.34;0.945 60.72 2.47 -0.15;1.430 60.24 2.68 0.13
1.907 63.67 3.37 -0.15;15.578 26.71 2.23 -0.02;20.370 40.26 2.23 0.68;17.943 51.49 2.23 1.52;13.399 54.93 2.23 0.02
11.031 56.38 2.37 -0.02;11.897 53.69 2.44 0.04;12.257 57.03 3.31 0.08;5.533 -0.30 2.23 -0.22;5.588 -5.91 2.77 -0.24
9.764 23.77 2.98 0.80;10.333 19.84 2.01 1.14;11.235 20.52 2.56 0.12;10.122 16.76 3.52 -0.03;10.278 23.42 3.44 0.31
16.006 -22.62 2.32 -0.12;16.091 -19.81 2.62 -0.07;15.981 -26.11 2.89 -0.19;16.353 -25.59 2.89 0.13;16.836 -34.29 2.29 1.15
17.708 -39.03 2.41 -0.22;17.202 -15.72 2.43 0.06;18.350 -29.83 2.70 1.38;19.044 -29.88 2.59 0.08;18.466 -25.42 2.81 1.04
19.771 10.61 2.72 1.52;19.922 6.41 3.71 0.86;20.770 33.97 2.48 1.03;19.750 45.13 2.87 -0.03;19.512 27.96 3.08 1.13
18.835 33.36 3.45 0.00;18.982 32.69 3.24 -0.05;21.736 9.88 2.39 1.53;23.079 15.21 2.49 -0.04;23.063 28.08 2.42 1.67
0.221 15.18 2.83 -0.23;22.691 10.83 3.40 -0.09;22.717 30.22 2.94 0.86;21.310 62.59 2.44 0.22;13.037 10.96 2.83 0.94
12.694 -1.45 2.74 0.36;14.749 27.07 2.37 0.97;13.911 18.40 2.68 0.58;14.535 38.31 3.03 0.19;15.738 6.43 2.65 1.17
16.504 21.49 2.77 0.94;17.250 14.39 3.35 1.44;16.688 31.60 2.81 0.65;17.005 30.93 3.92 -0.01;7.452 -29.30 2.45 -0.08
7.735 24.40 3.57 0.93;6.383 22.51 2.88 1.64;7.335 21.98 3.53 0.34;6.732 25.13 2.98 1.40;3.791 24.11 2.87 -0.09
3.763 24.11 3.70 -0.11;3.819 24.05 3.63 -0.08;3.772 24.37 3.87 -0.07;3.747 24.29 4.30 -0.11;5.627 21.14 3.00 -0.19
3.964 40.01 2.89 -0.18;3.080 53.51 2.93 0.70;3.902 31.88 2.85 0.12;1.911 20.81 2.64 0.13;3.038 4.09 2.53 1.64
12.263 -17.54 2.59 -0.11;12.573 -23.40 2.65 0.89;12.498 -16.52 2.95 -0.05;14.848 -16.04 2.75 0.15;15.283 -9.38 2.61 -0.11
15.345 71.83 3.05 0.05;17.507 52.30 2.79 0.98;17.146 65.71 3.17 -0.12;16.400 61.51 2.74 0.91;12.935 38.32 2.90 -0.12
5.545 -17.82 2.58 0.21;5.471 -20.76 2.84 0.82;5.661 -34.07 2.64 -0.12;5.131 -5.09 2.79 0.13;4.950 33.17 2.69 1.53
8.971 48.04 3.14 0.19;9.548 51.68 3.17 0.46;10.285 42.91 3.45 0.03;10.372 41.50 3.05 1.59;11.303 31.53 3.79 0.61`;

function parseBrightStars() {
  return BRIGHT_STARS.trim().split(/[;\n]/).map((entry) => {
    const [hours, declination, magnitude, colorIndex] = entry.trim().split(/\s+/).map(Number);
    return { ascension: hours / 12 * Math.PI, declination: declination / 180 * Math.PI, magnitude, colorIndex };
  });
}

function createRandom(seed) {
  let state = seed;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const GALACTIC = [-0.054876, -0.873437, -0.483835, 0.494109, -0.444830, 0.746982, -0.867666, -0.198076, 0.455984];

function galacticLatitudeSin(x, y, z) {
  return GALACTIC[6] * x + GALACTIC[7] * y + GALACTIC[8] * z;
}

function colorFromIndex(index) {
  const temperature = 4600 * (1 / (0.92 * index + 1.7) + 1 / (0.92 * index + 0.62));
  const t = temperature / 100;
  const red = t <= 66 ? 255 : 329.7 * (t - 60) ** -0.1332;
  const green = t <= 66 ? 99.47 * Math.log(t) - 161.12 : 288.12 * (t - 60) ** -0.0755;
  const blue = t >= 66 ? 255 : 138.52 * Math.log(Math.max(t - 10, 1)) - 305.04;
  const linear = [red, green, blue].map((v) => (Math.min(Math.max(v, 0), 255) / 255) ** 2.2);
  const peak = Math.max(...linear);
  return linear.map((v) => 0.25 + 0.75 * v / peak);
}

function createStarGeometry(count) {
  const random = createRandom(41902);
  const positions = [];
  const colors = [];
  const properties = [];
  const add = (x, y, z, magnitude, index) => {
    positions.push(x, y, z);
    colors.push(...colorFromIndex(index));
    properties.push(magnitude, random() * 100);
  };
  for (const star of parseBrightStars()) {
    const c = Math.cos(star.declination);
    add(c * Math.cos(star.ascension), c * Math.sin(star.ascension), Math.sin(star.declination), star.magnitude, star.colorIndex);
  }
  while (positions.length < count * 3) {
    const z = random() * 2 - 1;
    const a = random() * Math.PI * 2;
    const r = Math.sqrt(1 - z * z);
    const x = r * Math.cos(a);
    const y = r * Math.sin(a);
    const plane = Math.exp(-((galacticLatitudeSin(x, y, z) / 0.22) ** 2));
    if (random() > 0.42 + 0.58 * plane) continue;
    const magnitude = 6.9 + Math.log10(random() * 0.9994 + 0.0006) / 0.50;
    const hot = random() < 0.42;
    const index = hot ? -0.15 + random() * 0.45 : 0.45 + random() * 1.15;
    add(x, y, z, Math.max(magnitude, 3.6), index);
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
  geometry.setAttribute('color', new Float32BufferAttribute(colors, 3));
  geometry.setAttribute('star', new Float32BufferAttribute(properties, 2));
  return geometry;
}

export function createStars(count, uniforms, cloudLookupGlsl) {
  const material = new ShaderMaterial({
    glslVersion: GLSL3,
    transparent: true,
    blending: AdditiveBlending,
    depthTest: true,
    depthWrite: false,
    depthFunc: LessEqualDepth,
    uniforms,
    vertexShader: `
in vec3 color;
in vec2 star;
out vec3 vColor;
out float vSharp;
uniform mat3 uCelestial;
uniform float uTime;
uniform float uStarLimit;
uniform float uPointScale;
${cloudLookupGlsl}
void main() {
  vec3 dir = uCelestial * position;
  float reach = smoothstep(-0.4, 1.4, uStarLimit - star.x);
  if (dir.y < 0.005 || reach <= 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; return; }
  float airMass = 1.0 / (dir.y + 0.03);
  float speed = 5.0 + fract(star.y * 7.13) * 9.0;
  float shimmer = sin(uTime * speed + star.y * 31.0) * 0.6 + sin(uTime * speed * 1.71 + star.y * 57.0) * 0.4;
  float twinkle = 1.0 + shimmer * min(0.10 + 0.045 * airMass, 0.55);
  float flux = pow(10.0, -0.4 * star.x) * exp(-0.16 * (airMass - 1.0)) * twinkle * reach;
  float veil = skyVeil(dir);
  vec3 redden = exp(-vec3(0.02, 0.06, 0.13) * min(airMass, 18.0));
  float size = clamp(1.7 + 1.5 * pow(max(flux, 0.0), 0.26), 1.7, 5.5) * uPointScale;
  vColor = color * redden * veil * 0.17 * pow(flux, 0.74);
  vSharp = size;
  vec4 view = viewMatrix * vec4(dir, 0.0);
  vec4 clip = projectionMatrix * vec4(view.xyz, 1.0);
  gl_Position = vec4(clip.xy, clip.w, clip.w);
  gl_PointSize = size * 2.0;
}`,
    fragmentShader: `
in vec3 vColor;
in float vSharp;
out vec4 outColor;
void main() {
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float r2 = dot(p, p);
  if (r2 > 1.0) discard;
  float core = exp(-r2 * 7.0) + 0.05 * (1.0 - r2);
  outColor = vec4(vColor * core, 1.0);
}`,
  });
  const points = new Points(createStarGeometry(count), material);
  points.frustumCulled = false;
  points.renderOrder = -999;
  return points;
}

export function updateCelestialMatrix(matrix, siderealAngle, latitude, northOffset) {
  const sinL = Math.sin(siderealAngle);
  const cosL = Math.cos(siderealAngle);
  const sinP = Math.sin(latitude);
  const cosP = Math.cos(latitude);
  const sinN = Math.sin(northOffset);
  const cosN = Math.cos(northOffset);
  const west = [sinL, -cosL, 0];
  const up = [cosP * cosL, cosP * sinL, sinP];
  const north = [-sinP * cosL, -sinP * sinL, cosP];
  const x = west.map((v, i) => v * cosN + north[i] * sinN);
  const z = west.map((v, i) => -v * sinN + north[i] * cosN);
  matrix.set(x[0], x[1], x[2], up[0], up[1], up[2], z[0], z[1], z[2]);
  return matrix;
}

const milkyWayShader = `
in vec2 vUv;
out vec4 outColor;
${hashGlsl}
float fbm(vec3 p, int octaves) {
  float sum = 0.0;
  float a = 0.5;
  for (int i = 0; i < octaves; i++) {
    sum += a * perlin(p, 4096);
    p = p * 2.03 + 11.7;
    a *= 0.55;
  }
  return sum;
}
void main() {
  float l = (vUv.x - 0.5) * 6.2831853;
  float b = (vUv.y - 0.5) * 3.14159265;
  vec3 d = vec3(cos(b) * cos(l), cos(b) * sin(l), sin(b));
  float n = fbm(d * 6.0 + 40.0, 6);
  float m = fbm(d * 15.0 + 90.0, 5);
  float centre = exp(-l * l * 0.55);
  float width = 0.085 + 0.10 * centre;
  float offset = b + n * 0.09;
  float disc = exp(-offset * offset / (width * width)) * (0.36 + 0.64 * centre + 0.18 * exp(-pow(l - 1.35, 2.0) * 3.0));
  float glow = exp(-abs(b) * 4.2) * (0.16 + 0.34 * centre);
  float lane = smoothstep(0.115, 0.0, abs(b - 0.030 - 0.055 * smoothstep(0.0, 1.2, l) * step(0.0, l) + n * 0.16 + m * 0.05));
  float rift = lane * lane * (0.30 + 0.45 * smoothstep(-2.0, 0.3, l) * smoothstep(2.1, 0.8, l));
  float mottling = 1.0 + n * 1.5 + m * 1.2;
  float light = 0.66 * max(disc * mottling + glow * 0.8, 0.0) * (1.0 - clamp(rift + max(m, 0.0) * lane * 1.2, 0.0, 0.92));
  vec3 color = mix(vec3(0.72, 0.84, 1.0), vec3(1.0, 0.84, 0.66), centre * 0.75 + rift * 0.25);
  outColor = vec4(sqrt(clamp(light, 0.0, 1.0)) * color, 1.0);
}`;

export const createMilkyWayPass = () => new FullscreenPass(milkyWayShader, {});

export function createMilkyWay(renderer, pass) {
  const target = createTarget(1024, 512, { format: RGBAFormat, type: UnsignedByteType, wrapS: RepeatWrapping });
  pass.render(renderer, target);
  return target;
}

export const celestialGlsl = `
uniform sampler2D uMilkyWay;
uniform mat3 uCelestial;
uniform float uNight;
uniform vec3 uSunDisc;
uniform vec3 uMoonDisc;
uniform vec3 uMoonLight;
const mat3 GALACTIC = mat3(${[0, 3, 6, 1, 4, 7, 2, 5, 8].map((i) => GALACTIC[i].toFixed(6)).join(', ')});

vec3 milkyWay(vec3 dir) {
  vec3 g = GALACTIC * (transpose(uCelestial) * dir);
  vec2 uv = vec2(atan(g.y, g.x) / 6.2831853 + 0.5, asin(clamp(g.z, -1.0, 1.0)) / 3.14159265 + 0.5);
  vec3 c = textureLod(uMilkyWay, uv, 0.0).rgb;
  return c * c * exp(-0.22 / (dir.y + 0.05)) * uNight;
}

vec3 sunDisc(vec3 dir, float pixel) {
  float angle = length(cross(dir, uSunDir));
  if (dot(dir, uSunDir) < 0.0 || angle > 0.0060 + pixel) return vec3(0.0);
  float r = angle / 0.00466;
  float mu = sqrt(max(1.0 - r * r, 0.0));
  vec3 limb = 1.0 - vec3(0.42, 0.56, 0.72) * (1.0 - mu);
  return uSunDisc * limb * (1.0 - smoothstep(0.00466 - pixel * 0.6, 0.00466 + pixel * 0.6, angle));
}

float moonHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float moonNoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(moonHash(i), moonHash(i + vec2(1, 0)), f.x), mix(moonHash(i + vec2(0, 1)), moonHash(i + vec2(1, 1)), f.x), f.y);
}
float moonFbm(vec2 p) {
  return moonNoise(p) * 0.5 + moonNoise(p * 2.1 + 3.7) * 0.27 + moonNoise(p * 4.3 + 9.1) * 0.15 + moonNoise(p * 8.9 + 1.3) * 0.08;
}
float mare(vec2 p, vec2 centre, vec2 size) {
  vec2 d = (p - centre) / size;
  return 1.0 - smoothstep(0.55, 1.25, length(d));
}
float moonAlbedo(vec2 p) {
  vec2 q = p + (vec2(moonFbm(p * 5.0), moonFbm(p * 5.0 + 17.0)) - 0.5) * 0.17;
  float dark = mare(q, vec2(-0.28, 0.52), vec2(0.32, 0.27));
  dark = max(dark, mare(q, vec2(0.26, 0.45), vec2(0.23, 0.19)));
  dark = max(dark, mare(q, vec2(0.44, 0.17), vec2(0.27, 0.21)));
  dark = max(dark, mare(q, vec2(0.80, 0.29), vec2(0.075, 0.105)));
  dark = max(dark, mare(q, vec2(0.73, -0.08), vec2(0.12, 0.19)));
  dark = max(dark, mare(q, vec2(0.52, -0.25), vec2(0.10, 0.10)));
  dark = max(dark, 0.9 * mare(q, vec2(-0.66, 0.20), vec2(0.20, 0.42)));
  dark = max(dark, 0.9 * mare(q, vec2(-0.30, -0.02), vec2(0.30, 0.20)));
  dark = max(dark, mare(q, vec2(-0.24, -0.34), vec2(0.22, 0.17)));
  dark = max(dark, mare(q, vec2(-0.60, -0.40), vec2(0.11, 0.12)));
  dark = max(dark, 0.7 * mare(q, vec2(0.0, 0.80), vec2(0.62, 0.05)));
  vec2 tycho = p - vec2(-0.14, -0.68);
  float a = atan(tycho.y, tycho.x);
  float rays = pow(0.5 + 0.5 * sin(a * 9.0 + sin(a * 4.0) * 2.0), 5.0) * exp(-length(tycho) * 1.9) + exp(-dot(tycho, tycho) * 160.0);
  vec2 copernicus = p - vec2(-0.33, 0.17);
  rays += 0.8 * exp(-dot(copernicus, copernicus) * 260.0);
  float highland = 0.90 + 0.26 * (moonFbm(p * 14.0) - 0.5) + 0.16 * (moonFbm(p * 31.0) - 0.5);
  return highland * (1.0 - 0.50 * dark * (0.72 + 0.5 * moonFbm(p * 7.0 + 5.0))) + 0.22 * rays;
}

vec4 moonDisc(vec3 dir, float pixel) {
  const float radius = 0.00485;
  float angle = length(cross(dir, uMoonDir));
  if (dot(dir, uMoonDir) < 0.0 || angle > radius + pixel) return vec4(0.0);
  vec3 pole = uCelestial[2];
  vec3 right = normalize(cross(uMoonDir, pole));
  vec3 up = cross(right, uMoonDir);
  vec2 p = vec2(dot(dir, right), dot(dir, up)) / radius;
  float z = sqrt(max(1.0 - dot(p, p), 0.0));
  float lit = dot(vec3(p, z), uMoonLight);
  float lambert = smoothstep(-0.02, 0.10, lit) * pow(max(lit, 0.0) + 0.02, 0.35);
  float albedo = moonAlbedo(p);
  float earthshine = 0.010 * (1.0 - uMoonLight.z);
  float cover = 1.0 - smoothstep(radius - pixel * 0.6, radius + pixel * 0.6, angle);
  return vec4(uMoonDisc * albedo * (lambert + earthshine * vec3(0.75, 0.9, 1.15)), cover);
}`;
