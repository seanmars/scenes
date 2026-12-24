import { clearSkyGlsl, phaseGlsl } from './atmosphere.js';
import { sharpTextureGlsl, stereoGlsl } from './clouds.js';

export const cloudLookupGlsl = `
uniform sampler2D uCloudMapA;
uniform sampler2D uCloudMapB;
uniform float uCloudBlend;
uniform vec4 uCloudShift;
uniform float uCloudHeight;
uniform float uCloudMapSize;
uniform vec4 uFog;

vec2 cloudUv(vec3 dir, vec2 shift) {
  float y = max(dir.y, 0.0);
  vec3 d = normalize(vec3(dir.xz - shift * (y + 0.01) / uCloudHeight, y)).xzy;
  return d.xz / (1.0 + d.y) * 0.49 + 0.5;
}

#ifdef SHARP_CLOUDS
${sharpTextureGlsl}
#else
vec4 sharpTexture(sampler2D map, vec2 uv) { return textureLod(map, uv, 0.0); }
#endif

vec4 skyClouds(vec3 dir, vec2 ruffle) {
  vec4 a = sharpTexture(uCloudMapA, cloudUv(dir, uCloudShift.xy) + ruffle);
  vec4 b = sharpTexture(uCloudMapB, cloudUv(dir, uCloudShift.zw) + ruffle);
  vec4 c = mix(a, b, uCloudBlend);
  c.a = min(c.a, 1.0);
  return c;
}

float fogTransmittance(vec3 dir) {
  return exp(-uFog.w / (max(dir.y, 0.0) + 0.045));
}

float skyVeil(vec3 dir) {
  float a = textureLod(uCloudMapA, cloudUv(dir, uCloudShift.xy), 0.0).a;
  float b = textureLod(uCloudMapB, cloudUv(dir, uCloudShift.zw), 0.0).a;
  return min(mix(a, b, uCloudBlend), 1.0) * fogTransmittance(dir);
}`;

const atmosphereAndClouds = `
#define PI 3.14159265359
${phaseGlsl}
${clearSkyGlsl}
${stereoGlsl}
${cloudLookupGlsl}
uniform vec3 uFogSun;
uniform vec4 uFlash;
uniform vec3 uSkyGround;
uniform float uHorizonHaze;

vec3 addFog(vec3 color, vec3 dir) {
  float t = fogTransmittance(dir);
  vec3 glow = uFogSun * (0.7 * henyey(0.62, dot(dir, uSunDir)) + 0.3 * henyey(0.9, dot(dir, uSunDir)));
  return color * t + (uFog.rgb + glow) * (1.0 - t);
}

vec3 flashLight(vec3 dir, float opacity, float structure) {
  float c = dot(dir, uFlash.xyz);
  float near_ = (exp((c - 1.0) * 30.0) * 1.2 + 0.34 * exp((c - 1.0) * 6.0)) * structure + 0.05;
  return vec3(0.62, 0.72, 1.0) * uFlash.w * near_ * opacity * 0.62;
}`;

export const skyMapShader = `
in vec2 vUv;
out vec4 outColor;
${atmosphereAndClouds}
void main() {
  vec3 dir = stereoDir(vUv);
  dir = normalize(vec3(dir.x, max(dir.y, 0.002), dir.z));
  vec4 cloud = skyClouds(dir, vec2(0.0));
  vec3 color = clearSky(dir) * cloud.a + cloud.rgb + flashLight(dir, 1.0 - cloud.a, 1.0);
  outColor = vec4(addFog(color, dir), 1.0);
}`;

export const backgroundVertexShader = `
out vec3 vRay;
void main() {
  vec3 view = vec3((position.x + projectionMatrix[2][0]) / projectionMatrix[0][0], (position.y + projectionMatrix[2][1]) / projectionMatrix[1][1], -1.0);
  vRay = view * mat3(viewMatrix);
  gl_Position = vec4(position.xy, 1.0, 1.0);
}`;

export const createBackgroundShader = (celestialGlsl) => `
in vec3 vRay;
out vec4 outColor;
${atmosphereAndClouds}
${celestialGlsl}
uniform highp sampler3D uNoise;
uniform vec4 uRuffleShift;
uniform vec3 uRuffle;
uniform float uCloudRelief;
vec2 ruffleNoise(vec2 uv, float seed) {
  vec3 q = vec3(uv * uCloudMapSize / 26.0, seed);
  return vec2(textureLod(uNoise, q, 0.0).g, textureLod(uNoise, q.yxz + vec3(0.37, 0.71, 0.5), 0.0).g) - 0.42;
}
vec2 edgeRuffle(vec3 dir, float pixel) {
  float texel = 2.04 / uCloudMapSize * (1.0 + dir.y);
  float strength = smoothstep(texel, texel * 0.35, pixel);
  if (strength <= 0.0) return vec2(0.0);
  float veil = textureLod(uCloudMapB, cloudUv(dir, uCloudShift.zw), 0.0).a;
  strength *= smoothstep(1.0, 0.96, veil);
  if (strength <= 0.0) return vec2(0.0);
  vec2 n = mix(ruffleNoise(cloudUv(dir, uRuffleShift.xy), uRuffle.y), ruffleNoise(cloudUv(dir, uRuffleShift.zw), uRuffle.z), uRuffle.x);
  return n * strength * 6.0;
}
float flashStructure(vec3 dir) {
  vec2 p = dir.xz / (dir.y + 0.12);
  float large = textureLod(uNoise, vec3(p * 0.11, 0.3), 0.0).r;
  float fine = textureLod(uNoise, vec3(p * 0.42, 0.7), 0.0).g;
  return 0.18 + 2.3 * smoothstep(0.25, 0.95, large) * (0.55 + 0.9 * fine);
}
void main() {
  vec3 dir = normalize(vRay);
  float pixel = length(fwidth(dir)) * 0.7;
  vec3 up = normalize(vec3(dir.x, max(dir.y, 0.0), dir.z));
  vec2 ruffle = edgeRuffle(up, pixel);
  vec4 cloud = skyClouds(up, ruffle / uCloudMapSize);
  cloud.rgb *= 1.0 + ruffle.x * uCloudRelief * (1.0 - cloud.a);
  vec3 color = clearSky(up);
  if (uNight > 0.0) color += milkyWay(up);
  vec4 moon = moonDisc(dir, pixel);
  color += moon.rgb * moon.a;
  color += sunDisc(dir, pixel) * cloud.a * sqrt(cloud.a);
  color = color * cloud.a + cloud.rgb + flashLight(up, 1.0 - cloud.a, uFlash.w > 0.0 ? flashStructure(up) : 1.0);
  color = addFog(color, up);
  float below = 1.0 - exp(min(dir.y + 0.001, 0.0) * uHorizonHaze);
  outColor = vec4(mix(color, uSkyGround, below), 1.0);
}`;

export const probeShader = `
in vec2 vUv;
out vec4 outColor;
uniform sampler2D uSkyMap;
uniform sampler2D uSkyShadowMap;
uniform vec3 uShadowSun;
uniform vec4 uSkyShadowArea;
${atmosphereAndClouds}
vec3 mapped(vec3 dir, float lod) {
  vec3 d = normalize(vec3(dir.x, max(dir.y, 0.004), dir.z));
  vec3 color = textureLod(uSkyMap, stereoUv(d), lod).rgb;
  return dir.y < 0.0 ? mix(color, uSkyGround, 1.0 - exp(dir.y * uHorizonHaze)) : color;
}
vec3 hemisphere(int i, int count) {
  float u = (float(i) + 0.5) / float(count);
  float a = float(i) * 2.39996323;
  return vec3(cos(a) * sqrt(u), sqrt(1.0 - u), sin(a) * sqrt(u));
}
vec3 irradiance(vec3 n, bool clear_) {
  vec3 t = normalize(abs(n.y) > 0.5 ? cross(n, vec3(1, 0, 0)) : cross(n, vec3(0, 1, 0)));
  vec3 b = cross(n, t);
  vec3 sum = vec3(0.0);
  for (int i = 0; i < 96; i++) {
    vec3 h = hemisphere(i, 96);
    vec3 d = t * h.x + n * h.y + b * h.z;
    sum += clear_ ? clearSky(d) : mapped(d, 4.0);
  }
  return sum / 96.0;
}
vec3 horizon(vec2 towards) {
  vec3 sum = vec3(0.0);
  for (int i = 0; i < 12; i++) {
    float a = (float(i % 4) - 1.5) * 0.35;
    float e = 0.02 + float(i / 4) * 0.045;
    vec2 d = mat2(cos(a), sin(a), -sin(a), cos(a)) * towards;
    sum += mapped(vec3(d.x, e, d.y), 3.0);
  }
  return sum / 12.0;
}
void main() {
  int id = int(gl_FragCoord.x);
  vec2 towards = normalize(uSunDir.xz + 1e-5);
  vec3 value = vec3(0.0);
  if (id == 6) value = horizon(towards);
  else if (id == 7) value = horizon(-towards);
  else if (id == 9) {
    float sum = 0.0;
    vec2 centre = 0.5 - uShadowSun.xz / uShadowSun.y * 0.025 * uSkyShadowArea.z;
    for (int i = 0; i < 48; i++) {
      vec3 h = hemisphere(i, 48);
      sum += textureLod(uSkyShadowMap, centre + h.xz * 0.16 * uSkyShadowArea.z, 0.0).r;
    }
    float broad = 0.0;
    for (int i = 0; i < 48; i++) broad += textureLod(uSkyShadowMap, hemisphere(i, 48).xz * 0.48 + 0.5, 0.0).r;
    value = vec3(sum, broad, 0.0) / 48.0;
  }
  else if (id == 10) value = vec3(skyVeil(uSunDir), skyVeil(uMoonDir), 0.0);
  else {
    vec3 n = id == 0 ? vec3(1, 0, 0) : id == 1 ? vec3(-1, 0, 0) : id == 4 ? vec3(0, 0, 1) : id == 5 ? vec3(0, 0, -1) : vec3(0, 1, 0);
    value = irradiance(n, id == 8);
  }
  outColor = vec4(value, 1.0);
}`;

export const publicSkyGlsl = `
uniform sampler2D uSkyMap;
uniform sampler2D uSkyShadowMap;
uniform vec3 uSkyGround;
uniform float uHorizonHaze;
uniform vec4 uSkyShadowArea;
uniform vec3 uSkyShadowDir;

vec3 sampleSkyLod(vec3 dir, float lod) {
  vec3 d = normalize(vec3(dir.x, max(dir.y, 0.003), dir.z));
  vec3 color = textureLod(uSkyMap, d.xz / (1.0 + d.y) * 0.49 + 0.5, lod).rgb;
  return dir.y < 0.0 ? mix(color, uSkyGround, 1.0 - exp(dir.y * uHorizonHaze)) : color;
}

vec3 sampleSky(vec3 dir) { return sampleSkyLod(dir, 0.0); }

float cloudShadow(vec3 worldPos) {
  vec2 ground = worldPos.xz - uSkyShadowDir.xz * (worldPos.y / uSkyShadowDir.y);
  vec2 uv = (ground * 0.001 - uSkyShadowArea.xy) * uSkyShadowArea.z + 0.5;
  vec2 edge = abs(uv - 0.5);
  float inside = 1.0 - smoothstep(0.40, 0.49, max(edge.x, edge.y));
  return mix(uSkyShadowArea.w, textureLod(uSkyShadowMap, uv, 0.0).r, inside);
}`;
