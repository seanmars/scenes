export const glslFloat = (value) => value.toFixed(4);
export const COMMON = /* glsl */ `
#define PI 3.14159265359
#define saturate(x) clamp(x, 0.0, 1.0)

float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float hash12(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec2 hash22(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
float hash13(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float gradientNoise(vec2 pixel) { return fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715)))); }

float valueNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
vec2 octEncode(vec3 n) {
  n /= abs(n.x) + abs(n.y) + abs(n.z);
  vec2 e = n.z >= 0.0 ? n.xy : (1.0 - abs(n.yx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0);
  return e;
}
vec3 octDecode(vec2 e) {
  vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y));
  float t = max(-n.z, 0.0);
  n.xy += vec2(n.x >= 0.0 ? -t : t, n.y >= 0.0 ? -t : t);
  return normalize(n);
}
vec3 packNormal(vec3 n) {
  vec2 q = floor(saturate(octEncode(n) * 0.5 + 0.5) * 4095.0 + 0.5);
  vec2 high = floor(q / 256.0);
  return vec3(q - high * 256.0, high.x + high.y * 16.0) / 255.0;
}
vec3 unpackNormal(vec3 c) {
  c = floor(c * 255.0 + 0.5);
  float highY = floor(c.z / 16.0);
  return octDecode((c.xy + vec2(c.z - highY * 16.0, highY) * 256.0) / 4095.0 * 2.0 - 1.0);
}
vec2 vogel(int index, int count, float angle) {
  float r = sqrt((float(index) + 0.5) / float(count));
  float a = float(index) * 2.39996323 + angle;
  return r * vec2(cos(a), sin(a));
}
`;

export const SHADOW = /* glsl */ `
uniform highp sampler2D uShadowMap;
uniform highp sampler2D uShadowWideMap;
uniform mat4 uShadowMatrix[3];
uniform vec4 uShadowInfo[3];
uniform vec3 uLightDir;
uniform vec3 uLightColor;
uniform float uLightAngle;

float shadowDepth(vec2 uv, int tile) {
  if (tile == 2) return textureLod(uShadowWideMap, uv, 0.0).r;
  return textureLod(uShadowMap, vec2((uv.x + float(tile)) * 0.5, uv.y), 0.0).r;
}
bool insideTile(vec3 q) { return all(greaterThan(q, vec3(0.004, 0.004, 0.0))) && all(lessThan(q, vec3(0.996, 0.996, 1.0))); }

float shadowTap(vec3 p) {
  for (int tile = 0; tile < 3; tile++) {
    vec3 q = (uShadowMatrix[tile] * vec4(p, 1.0)).xyz;
    if (insideTile(q)) return step(q.z - uShadowInfo[tile].w, shadowDepth(q.xy, tile));
  }
  return 1.0;
}

float shadowSoft(vec3 p, vec3 n, float noise, int blockerTaps, int filterTaps) {
  float slope = 1.0 - saturate(dot(n, uLightDir));
  int tile = 0;
  vec4 info;
  vec3 q;
  for (; tile < 3; tile++) {
    info = uShadowInfo[tile];
    q = (uShadowMatrix[tile] * vec4(p + n * info.x * (1.2 + 2.5 * slope), 1.0)).xyz;
    if (insideTile(q)) break;
  }
  if (tile == 3) return 1.0;
  float angle = noise * 6.2831853;
  float search = max(50.0 * uLightAngle, info.x * 2.0) / info.y;
  float sum = 0.0, blockers = 0.0;
  for (int k = 0; k < blockerTaps; k++) {
    float d = shadowDepth(q.xy + vogel(k, blockerTaps, angle) * search, tile);
    if (d < q.z - info.w) { sum += d; blockers += 1.0; }
  }
  if (blockers < 0.5) return 1.0;
  float gap = (q.z - sum / blockers) * info.z;
  float radius = max(gap * uLightAngle, info.x * 1.1) / info.y;
  float lit = 0.0;
  for (int k = 0; k < filterTaps; k++) lit += step(q.z - info.w, shadowDepth(q.xy + vogel(k, filterTaps, angle + 1.7) * radius, tile));
  return lit / float(filterTaps);
}
`;

export const GROUND_ALBEDO = [0.11, 0.125, 0.06];

export const GI = /* glsl */ `
uniform highp sampler3D uGiInner;
uniform highp sampler3D uGiOuter;
uniform vec4 uGiLow[4];
uniform vec4 uGiDims[4];
uniform vec3 uGiInnerSize;
uniform vec3 uGiOuterSize;
uniform vec3 uSkyLobe[6];
uniform vec3 uBounce;

vec3 ambientCube(highp sampler3D volume, vec3 size, vec3 cell, vec4 dims, vec3 n) {
  vec3 at = clamp(cell, vec3(0.0), dims.xyz - 1.0) + 0.5;
  at.z += dims.w;
  vec3 face = vec3(n.x < 0.0 ? 1.0 : 0.0, n.y < 0.0 ? 3.0 : 2.0, n.z < 0.0 ? 5.0 : 4.0) * dims.x + at.x;
  vec3 w = n * n;
  return w.x * textureLod(volume, vec3(face.x, at.yz) / size, 0.0).rgb
    + w.y * textureLod(volume, vec3(face.y, at.yz) / size, 0.0).rgb
    + w.z * textureLod(volume, vec3(face.z, at.yz) / size, 0.0).rgb;
}
vec3 skyCube(vec3 n) {
  vec3 w = n * n;
  return PI * (w.x * (n.x < 0.0 ? uSkyLobe[1] : uSkyLobe[0]) + w.y * (n.y < 0.0 ? uSkyLobe[3] : uSkyLobe[2]) + w.z * (n.z < 0.0 ? uSkyLobe[5] : uSkyLobe[4]));
}
vec3 openField(vec3 n) {
  vec3 level = 0.0625 * (uSkyLobe[0] + uSkyLobe[1] + uSkyLobe[4] + uSkyLobe[5]);
  vec3 up = 0.5 * uSkyLobe[2] + 2.0 * level;
  vec3 ground = vec3(${GROUND_ALBEDO.join(', ')}) * PI * up + uBounce;
  vec3 beside = PI * (0.125 * uSkyLobe[2] + level) + 0.5 * ground;
  vec3 w = n * n;
  return w.y * (n.y < 0.0 ? ground : PI * up)
    + w.x * (beside + PI * (0.25 * (n.x < 0.0 ? uSkyLobe[1] : uSkyLobe[0]) - 0.0625 * (uSkyLobe[0] + uSkyLobe[1])))
    + w.z * (beside + PI * (0.25 * (n.z < 0.0 ? uSkyLobe[5] : uSkyLobe[4]) - 0.0625 * (uSkyLobe[4] + uSkyLobe[5])));
}
float volumeFade(vec3 cell, vec4 dims) {
  vec3 edge = min(cell, dims.xyz - 1.0 - cell);
  return smoothstep(0.0, 1.5, min(edge.x, min(edge.y + 1.5, edge.z)));
}
vec3 irradianceInner(vec3 p, vec3 n) {
  vec3 cell = (p + n * mix(0.95, 1.9, smoothstep(23.0, 36.0, p.y)) - uGiLow[0].xyz) / uGiLow[0].w;
  return ambientCube(uGiInner, uGiInnerSize, cell, uGiDims[0], n);
}
vec3 irradianceOuter(vec3 p, vec3 n) {
  vec3 total = vec3(0.0);
  float left = 1.0;
  for (int k = 1; k < 4; k++) {
    vec3 cell = (p + n * uGiLow[k].w * 0.35 - uGiLow[k].xyz) / uGiLow[k].w;
    float w = volumeFade(cell, uGiDims[k]) * left;
    if (w > 0.001) total += w * ambientCube(uGiOuter, uGiOuterSize, cell, uGiDims[k], n);
    left -= w;
    if (left < 0.01) return total;
  }
  return total + left * openField(n);
}
vec3 irradiance(vec3 p, vec3 n, float inner) {
  return inner > 0.5 ? irradianceInner(p, n) : irradianceOuter(p, n);
}
`;

export const BRDF = /* glsl */ `
float ggx(float nh, float a) { float a2 = a * a; float d = nh * nh * (a2 - 1.0) + 1.0; return a2 / (PI * d * d); }
float smithVisibility(float nl, float nv, float a) {
  float k = a * 0.5;
  return 0.25 / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k));
}
vec3 fresnel(vec3 f0, float vh) { return f0 + (1.0 - f0) * pow(1.0 - vh, 5.0); }
vec3 environmentBrdf(vec3 f0, float rough, float nv) {
  const vec4 c0 = vec4(-1.0, -0.0275, -0.572, 0.022);
  const vec4 c1 = vec4(1.0, 0.0425, 1.04, -0.04);
  vec4 r = rough * c0 + c1;
  float a004 = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
  vec2 ab = vec2(-1.04, 1.04) * a004 + r.zw;
  return f0 * ab.x + ab.y;
}
vec3 leafLight(vec3 n, vec3 v, vec3 l, vec3 albedo) {
  float front = saturate((dot(n, l) + 0.25) / 1.25);
  float through = 0.35 * pow(saturate(dot(-v, l)), 3.0);
  return albedo / PI * (front + through * vec3(1.1, 1.15, 0.7));
}
vec3 directLight(vec3 n, vec3 v, vec3 l, vec3 albedo, vec3 f0, float rough) {
  float nl = saturate(dot(n, l));
  if (nl <= 0.0) return vec3(0.0);
  vec3 h = normalize(l + v);
  float nv = max(dot(n, v), 0.02), nh = saturate(dot(n, h)), vh = saturate(dot(v, h));
  float a = max(rough * rough, 0.012);
  vec3 f = fresnel(f0, vh);
  return (albedo * (1.0 - f) / PI + min(ggx(nh, a), 400.0) * smithVisibility(nl, nv, a) * f) * nl;
}
`;
