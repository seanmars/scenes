import {
  ClampToEdgeWrapping, LinearFilter, LinearMipmapLinearFilter, RGFormat, RGBAFormat, RepeatWrapping, UnsignedByteType,
  Vector4, WebGL3DRenderTarget, WebGLRenderTarget,
} from 'three';
import { FullscreenPass } from './FullscreenPass.js';

export const hashGlsl = `
uvec3 pcg3(uvec3 v) {
  v = v * 1664525u + 1013904223u;
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
  v ^= v >> 16u;
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
  return v;
}
vec3 hash3(ivec3 p) { return vec3(pcg3(uvec3(p + 4096))) / 4294967295.0; }
ivec3 wrap3(ivec3 p, int n) { return ((p % n) + n) % n; }

float gradientDot(ivec3 cell, vec3 f, int n) {
  vec3 g = hash3(wrap3(cell, n)) * 2.0 - 1.0;
  return dot(g, f);
}

float perlin(vec3 x, int n) {
  ivec3 i = ivec3(floor(x));
  vec3 f = fract(x);
  vec3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  float a = mix(gradientDot(i, f, n), gradientDot(i + ivec3(1, 0, 0), f - vec3(1, 0, 0), n), u.x);
  float b = mix(gradientDot(i + ivec3(0, 1, 0), f - vec3(0, 1, 0), n), gradientDot(i + ivec3(1, 1, 0), f - vec3(1, 1, 0), n), u.x);
  float c = mix(gradientDot(i + ivec3(0, 0, 1), f - vec3(0, 0, 1), n), gradientDot(i + ivec3(1, 0, 1), f - vec3(1, 0, 1), n), u.x);
  float d = mix(gradientDot(i + ivec3(0, 1, 1), f - vec3(0, 1, 1), n), gradientDot(i + ivec3(1, 1, 1), f - vec3(1, 1, 1), n), u.x);
  return mix(mix(a, b, u.y), mix(c, d, u.y), u.z);
}

float worley(vec3 x, int n) {
  ivec3 i = ivec3(floor(x));
  vec3 f = fract(x);
  float best = 10.0;
  for (int k = 0; k < 27; k++) {
    ivec3 o = ivec3(k % 3, (k / 3) % 3, k / 9) - 1;
    vec3 d = vec3(o) + hash3(wrap3(i + o, n) + 77) - f;
    best = min(best, dot(d, d));
  }
  return clamp(1.0 - sqrt(best), 0.0, 1.0);
}`;

const volumeShader = `
in vec2 vUv;
out vec4 outColor;
uniform float uSlice;
${hashGlsl}
float remap(float v, float a, float b, float c, float d) { return c + (v - a) / (b - a) * (d - c); }
void main() {
  vec3 p = vec3(vUv, uSlice);
  float billow = 0.0;
  float amplitude = 0.5;
  int frequency = 4;
  for (int i = 0; i < 5; i++) {
    billow += amplitude * perlin(p * float(frequency), frequency);
    amplitude *= 0.55;
    frequency *= 2;
  }
  billow = clamp(abs(billow * 1.9), 0.0, 1.0);
  float w4 = worley(p * 4.0, 4);
  float w8 = worley(p * 8.0, 8);
  float w16 = worley(p * 16.0, 16);
  float w32 = worley(p * 32.0, 32);
  float low = w4 * 0.60 + w8 * 0.28 + w16 * 0.12;
  float mid = w8 * 0.60 + w16 * 0.28 + w32 * 0.12;
  float shape = mix(low, 1.0, billow * 0.62);
  shape = clamp(remap(shape, (1.0 - mid) * 0.42, 1.0, 0.0, 1.0), 0.0, 1.0);
  float detail = w8 * 0.50 + w16 * 0.31 + w32 * 0.19;
  outColor = vec4(shape, detail, 0.0, 1.0);
}`;

const weatherShader = `
in vec2 vUv;
out vec4 outColor;
uniform vec4 uFields[8];
uniform int uFieldCount;
uniform int uFibreCount;
${hashGlsl}
float fbm(vec2 p, vec4 field) {
  float sum = 0.0;
  float amplitude = 1.0;
  float total = 0.0;
  int frequency = int(field.x);
  for (int i = 0; i < int(field.z); i++) {
    sum += amplitude * perlin(vec3(p * float(frequency), field.y + float(i) * 3.7), frequency);
    total += amplitude;
    amplitude *= field.w;
    frequency *= 2;
  }
  return sum / total;
}
void main() {
  float fields[8];
  vec2 warp = vec2(0.0);
  for (int k = 0; k < uFieldCount; k++) {
    if (k == 2) warp = vec2(fields[0], fields[1]);
    vec2 p = vUv + warp * (k == 6 ? 0.06 : 0.0);
    fields[k] = fbm(p, uFields[k]);
  }
  vec2 r = vUv + warp * 0.035 + vec2(fields[4], fields[5]) * 0.009;
  float cells[3];
  for (int k = 0; k < uFieldCount && k < 3; k++) {
    int n = k == 0 ? 13 : k == 1 ? 78 : 156;
    cells[k] = worley(vec3((k == 0 ? vUv : r) * float(n), 0.5), n);
  }

  float cover = smoothstep(-0.30, 0.30, fields[2]);
  cover = clamp(cover * 0.72 + smoothstep(0.25, 0.85, cells[0]) * 0.28, 0.0, 1.0);
  float height = smoothstep(-0.26, 0.26, fields[3]);

  vec2 q = vUv + warp * vec2(0.055, 0.10);
  float fibre = 0.0;
  float amplitude = 0.5;
  ivec2 f = ivec2(2, 16);
  for (int i = 0; i < uFibreCount; i++) {
    fibre += amplitude * perlin(vec3(q * vec2(f), 0.37 + float(i) * 1.9), f.x * 8);
    amplitude *= 0.72;
    f *= 2;
  }
  float veil = smoothstep(-0.02, 0.34, fields[6]);
  float cirrus = clamp((fibre * 1.25 + 0.42) * (0.35 + 0.65 * veil) + veil * 0.30 - 0.20, 0.0, 1.0);

  float puffs = cells[1] * 0.62 + cells[2] * 0.38;
  float bands = 0.5 + 0.5 * sin((r.x + r.y * 2.0) * 6.2831853 * 11.0 + warp.x * 16.0);
  float field = smoothstep(0.02, 0.42, fields[7] + (bands - 0.5) * 0.10);
  float mackerel = clamp(field * 1.5 - (1.0 - puffs) * (1.15 - field * 0.45), 0.0, 1.0);
  outColor = vec4(cover, height, cirrus, mackerel);
}`;

const WEATHER_FIELDS = [
  [4, 11, 4, 0.55], [4, 17, 4, 0.55], [5, 0.3, 5, 0.52], [9, 5.7, 3, 0.5],
  [60, 41, 2, 0.5], [60, 47, 2, 0.5], [3, 23, 5, 0.56], [4, 31, 6, 0.58],
];

export const createVolumePass = () => new FullscreenPass(volumeShader, { uSlice: { value: 0 } });
export const createWeatherPass = () => new FullscreenPass(weatherShader, {
  uFields: { value: WEATHER_FIELDS.map((field) => new Vector4(...field)) }, uFieldCount: { value: 8 }, uFibreCount: { value: 6 },
});

export function createNoiseVolume(renderer, pass, size = 128) {
  const target = new WebGL3DRenderTarget(size, size, size, {
    format: RGFormat, type: UnsignedByteType, depthBuffer: false,
    minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: false,
    wrapS: RepeatWrapping, wrapT: RepeatWrapping,
  });
  target.texture.wrapR = RepeatWrapping;
  for (let slice = 0; slice < size; slice++) {
    pass.uniforms.uSlice.value = (slice + 0.5) / size;
    target.texture.generateMipmaps = slice === size - 1;
    pass.render(renderer, target, slice);
  }
  return target;
}

export function createWeatherMap(renderer, pass, size = 1024) {
  const target = new WebGLRenderTarget(size, size, {
    format: RGBAFormat, type: UnsignedByteType, depthBuffer: false,
    minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true,
    wrapS: RepeatWrapping, wrapT: RepeatWrapping,
  });
  pass.render(renderer, target);
  return target;
}

export function createTarget(width, height, options = {}) {
  return new WebGLRenderTarget(width, height, {
    depthBuffer: false,
    minFilter: LinearFilter, magFilter: LinearFilter, generateMipmaps: false,
    wrapS: ClampToEdgeWrapping, wrapT: ClampToEdgeWrapping,
    ...options,
  });
}
