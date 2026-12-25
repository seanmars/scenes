import { COMMON, SHADOW, GI, BRDF, glslFloat } from './glsl.js';
import { NEAR_LAMPS } from './lamps.js';
import { COFFER_R, RECESS_R } from './view.js';
import { APSE_HALF_WIDTH, OCULUS_R, ROTUNDA_R, Z_ARCH_SPRINGING, Z_EXEDRA_CEILING, Z_OCULUS_INNER, Z_OCULUS_RIM, Z_SPRINGING } from '../dims.json';

const ROTUNDA = /* glsl */ `
const float REFLECTED_PEAK = 12.0;
const float WALL_R = ${glslFloat(ROTUNDA_R)};
const float SPRINGING = ${glslFloat(Z_SPRINGING)};
const float COFFER_R = ${glslFloat(COFFER_R)};
const float RECESS_R = ${glslFloat(RECESS_R)};
const float RIM_Y = ${glslFloat(Z_OCULUS_RIM)};
const float BEAM_Y = ${glslFloat(Z_OCULUS_INNER + 0.6)};
const float BEAM_R = ${glslFloat(OCULUS_R + 0.3)};
const float CEILING = ${glslFloat(Z_EXEDRA_CEILING)};
const float ARCH_TOP = ${glslFloat(Z_ARCH_SPRINGING + APSE_HALF_WIDTH)};
const float ARCH_HALF_WIDTH = ${glslFloat(APSE_HALF_WIDTH + 0.4)};
`;

const RECONSTRUCT = /* glsl */ `
uniform highp sampler2D uDepth;
uniform mat4 uInverseViewProjection;
uniform vec3 uEye;
vec3 worldAt(vec2 uv, float depth) {
  vec4 p = uInverseViewProjection * vec4(vec3(uv, depth) * 2.0 - 1.0, 1.0);
  return p.xyz / p.w;
}
`;

export const OCCLUSION = /* glsl */ `
in vec2 vUv;
out vec4 outColor;
uniform highp sampler2D uDepth;
uniform sampler2D uNormalMap;
uniform mat4 uInverseProjection;
uniform mat4 uViewMatrix;
uniform vec2 uTexel;
uniform float uProjectionScale;
uniform float uFrame;
${COMMON}
vec3 viewAt(vec2 uv) {
  float d = textureLod(uDepth, uv, 0.0).r;
  vec4 p = uInverseProjection * vec4(vec3(uv, d) * 2.0 - 1.0, 1.0);
  return p.xyz / p.w;
}
void main() {
  float depth = texture(uDepth, vUv).r;
  if (depth >= 1.0) { outColor = vec4(1.0); return; }
  vec3 p = viewAt(vUv);
  vec3 n = normalize(mat3(uViewMatrix) * unpackNormal(texture(uNormalMap, vUv).rgb));
  vec3 v = normalize(-p);
  p += v * 0.002 * -p.z;
  float radius = 1.1;
  float reach = min(radius * uProjectionScale / -p.z, 0.22);
  float noise = gradientNoise(gl_FragCoord.xy + 5.588238 * mod(uFrame, 64.0));
  float offset = fract(noise * 7.13 + uFrame * 0.618034);
  float visibility = 0.0;
  const int SLICES = 2;
  const int STEPS = 5;
  for (int s = 0; s < SLICES; s++) {
    float phi = PI / float(SLICES) * (float(s) + noise);
    vec2 omega = vec2(cos(phi), sin(phi));
    vec3 direction = vec3(omega, 0.0);
    vec3 orthogonal = direction - dot(direction, v) * v;
    vec3 axis = normalize(cross(orthogonal, v));
    vec3 projected = n - axis * dot(n, axis);
    float weight = length(projected);
    float side = sign(dot(orthogonal, projected));
    float gamma = side * acos(clamp(dot(projected, v) / max(weight, 1e-4), -1.0, 1.0));
    float low0 = cos(gamma - PI * 0.5), low1 = cos(gamma + PI * 0.5);
    float h0 = low0, h1 = low1;
    for (int k = 0; k < STEPS; k++) {
      float t = (float(k) + offset) / float(STEPS);
      vec2 delta = omega * vec2(uTexel.x / uTexel.y, 1.0) * max(t * t * reach, uTexel.y * (1.5 + float(k)));
      vec3 a = viewAt(vUv + delta) - p;
      vec3 b = viewAt(vUv - delta) - p;
      float la = length(a), lb = length(b);
      h1 = max(h1, mix(low1, dot(a, v) / la, saturate(1.25 - la / radius)));
      h0 = max(h0, mix(low0, dot(b, v) / lb, saturate(1.25 - lb / radius)));
    }
    float a1 = acos(clamp(h1, -1.0, 1.0));
    float a0 = -acos(clamp(h0, -1.0, 1.0));
    a1 = gamma + min(a1 - gamma, PI * 0.5);
    a0 = gamma + max(a0 - gamma, -PI * 0.5);
    visibility += weight * 0.25 * (cos(gamma) + 2.0 * a1 * sin(gamma) - cos(2.0 * a1 - gamma) + cos(gamma) + 2.0 * a0 * sin(gamma) - cos(2.0 * a0 - gamma));
  }
  outColor = vec4(saturate(visibility / float(SLICES)), 0.0, 0.0, 1.0);
}
`;

export const OCCLUSION_BLUR = /* glsl */ `
in vec2 vUv;
out vec4 outColor;
uniform sampler2D uSource;
uniform highp sampler2D uDepth;
uniform vec2 uTexel;
uniform vec2 uPlanes;
float linearDepth(vec2 uv) { float d = textureLod(uDepth, uv, 0.0).r; return uPlanes.x * uPlanes.y / (uPlanes.y - d * (uPlanes.y - uPlanes.x)); }
void main() {
  float centre = linearDepth(vUv);
  float sum = 0.0, total = 0.0;
  for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) {
    vec2 at = vUv + vec2(x, y) * uTexel;
    float w = exp(-0.22 * float(x * x + y * y)) / (0.02 + abs(linearDepth(at) - centre) / centre * 12.0);
    sum += w * texture(uSource, at).r;
    total += w;
  }
  outColor = vec4(sum / total);
}
`;

export const lighting = (skyGlsl) => /* glsl */ `
in vec2 vUv;
layout(location = 0) out vec4 outColor;
uniform sampler2D uG0;
uniform sampler2D uG1;
uniform sampler2D uG2;
uniform sampler2D uOcclusion;
uniform samplerCube uProbe;
uniform vec3 uProbePosition;
uniform float uProbeLevels;
uniform sampler2D uMirror;
uniform mat4 uMirrorMatrix;
uniform vec3 uMirrorEye;
uniform vec3 uMirrorInfo;
uniform float uFrame;
uniform float uGlowScale;
uniform vec3 uFlatLight;
uniform float uFlash;
uniform vec3 uFlashDir;
uniform float uShadowTaps;
uniform float uOpened;
uniform float uNearLamps;
${COMMON}${RECONSTRUCT}${SHADOW}${GI}${BRDF}${NEAR_LAMPS}
${skyGlsl}

vec3 multiBounce(float x, vec3 albedo) {
  vec3 a = 2.0404 * albedo - 0.3324, b = -4.7951 * albedo + 0.6417, c = 2.7552 * albedo + 0.6903;
  return max(vec3(x), ((x * a + b) * x + c) * x);
}
${ROTUNDA}
vec3 rotundaHit(vec3 p, vec3 r) {
  vec2 o = p.xz, d = r.xz;
  float a = max(dot(d, d), 1e-6), b = dot(o, d), c = dot(o, o) - WALL_R * WALL_R;
  float t = (-b + sqrt(max(b * b - a * c, 0.0))) / a;
  if (p.y + r.y * t > SPRINGING) {
    vec3 q = p - vec3(0.0, SPRINGING, 0.0);
    float k = dot(q, r);
    t = -k + sqrt(max(k * k - dot(q, q) + WALL_R * WALL_R, 0.0));
  }
  if (r.y < 0.0) t = min(t, -p.y / r.y);
  return p + r * max(t, 0.0);
}
/** A chapel, the apse and the passage look into the rotunda only below the head of their opening. */
float throughOpening(vec3 p, vec3 r) {
  float c = dot(p.xz, p.xz) - WALL_R * WALL_R;
  if (c < 2.0) return 1.0;
  float a = max(dot(r.xz, r.xz), 1e-6), b = dot(p.xz, r.xz), root = b * b - a * c;
  if (root < 0.0 || b > 0.0) return 0.0;
  float head = abs(p.x) < ARCH_HALF_WIDTH ? ARCH_TOP : CEILING;
  return smoothstep(head + 0.6, head - 0.6, p.y - r.y * (b + sqrt(root)) / a);
}
vec3 innerReflection(vec3 p, vec3 r, float rough) {
  vec3 hit = rotundaHit(p, r);
  float level = rough * (1.7 - 0.7 * rough) * uProbeLevels;
  vec3 captured = textureLod(uProbe, hit - uProbePosition, level).rgb;
  vec3 local = irradianceInner(p, r);
  float there = luma(irradianceInner(uProbePosition, r));
  vec3 seen = captured * clamp(luma(local) / max(there, 1e-5), 0.0, 1.35);
  seen /= 1.0 + luma(seen) * PI / (REFLECTED_PEAK * max(luma(local), 1e-5));
  return mix(local / PI, seen, throughOpening(p, r));
}
vec3 outerReflection(vec3 p, vec3 r, float rough) {
  vec3 local = irradianceOuter(p, r);
  vec3 open = openField(r);
  vec3 soft = local / PI;
  if (r.y < 0.0 || rough > 0.65) return soft;
  float seen = saturate(luma(local) / max(luma(open), 1e-5));
  vec3 sharp = mix(soft, sampleSky(r), seen * seen);
  return mix(sharp, soft, smoothstep(0.15, 0.65, rough));
}
vec4 mirrorReflection(vec3 p, vec3 r, vec3 n, float rough, float inner, float noise) {
  vec4 q = uMirrorMatrix * vec4(p + vec3(n.x, 0.0, n.z) * 0.9, 1.0);
  vec2 uv = q.xy / q.w;
  vec2 edge = smoothstep(vec2(0.0), vec2(0.01), uv) * smoothstep(vec2(1.0), vec2(0.99), uv);
  float eye = distance(uMirrorEye, p);
  float hit = inner > 0.5 ? max(distance(rotundaHit(p, r), p), 0.05) : 18.0;
  float cone = rough * rough * 1.3 * hit / (hit + eye) * uMirrorInfo.y;
  float level = max(log2(max(cone * 0.8, 1.0)) - 0.5, 0.0);
  vec4 sum = vec4(0.0);
  for (int k = 0; k < 6; k++) {
    vec2 at = clamp(uv + vogel(k, 6, noise * 6.283) * cone * 0.6 / vec2(uMirrorInfo.x, uMirrorInfo.y), vec2(0.002), vec2(0.998));
    sum += min(textureLod(uMirror, at, level), vec4(60.0));
  }
  return vec4(sum.rgb / max(sum.a, 1e-3), edge.x * edge.y * smoothstep(0.0, 1.2, sum.a) * uMirrorInfo.z);
}

void main() {
  ivec2 pixel = ivec2(gl_FragCoord.xy);
  float depth = texelFetch(uDepth, pixel, 0).r;
  if (depth >= 1.0) discard;
  gl_FragDepth = depth;
  vec4 g0 = texelFetch(uG0, pixel, 0), g1 = texelFetch(uG1, pixel, 0), g2 = texelFetch(uG2, pixel, 0);
  vec3 albedo = g0.rgb * g0.rgb;
  int flags = int(g2.g * 255.0 + 0.5);
  if ((flags & 64) != 0) { outColor = vec4(albedo * uFlatLight, 1.0); return; }
  float inner = (flags & 128) != 0 ? 1.0 : 0.0;
  bool leafy = (flags & 32) != 0;
  vec3 n = unpackNormal(g1.rgb);
  float rough = g1.a, metal = g2.r;
  vec3 p = worldAt(vUv, depth);
  vec3 v = normalize(uEye - p);
  float nv = saturate(dot(n, v));
  float noise = gradientNoise(gl_FragCoord.xy + 5.588238 * mod(uFrame, 64.0));

  vec3 f0 = mix(vec3(0.04), albedo, metal);
  vec3 diffuse = albedo * (1.0 - metal);
  float occlusion = texture(uOcclusion, vUv).r;
  float visible = occlusion * mix(g0.a, 1.0, 0.35);

  vec3 color = vec3(0.0);
  if ((leafy || dot(n, uLightDir) > 0.0) && luma(uLightColor) > 0.0) {
    int taps = int(uShadowTaps);
    float shadow = shadowSoft(p, n, noise, taps / 2 + 2, taps);
    vec3 lit = leafy ? leafLight(n, v, uLightDir, diffuse) : directLight(n, v, uLightDir, diffuse, f0, rough);
    if (shadow > 0.0) color += lit * uLightColor * shadow * cloudShadow(p);
  }

  vec3 e = irradiance(p, n, inner);
  if (inner < 0.5) e += uFlash * vec3(1.5, 1.7, 2.2) * saturate(dot(n, uFlashDir) * 0.7 + 0.3) * step(0.5, g0.a);
  if (inner > 0.5 && uOpened > 0.0) e += uOpened * (0.30 * skyCube(n) + 0.22 * skyCube(vec3(0.0, 1.0, 0.0))) * (0.6 + 0.4 * saturate(p.y / 30.0));
  color += e / PI * diffuse * multiBounce(visible, diffuse);
  if (inner > 0.5 && uNearLamps > 0.0) color += uNearLamps * nearLamps(p, n, v, diffuse, f0, rough);

  if (leafy) { outColor = vec4(color, 1.0); return; }
  vec3 r = reflect(-v, n);
  r = normalize(mix(r, n, rough * rough * 0.6));
  vec3 mirrored = inner > 0.5 ? innerReflection(p, r, rough) : outerReflection(p, r, rough);
  float specularVisible = saturate(pow(nv + visible, exp2(-16.0 * rough - 1.0)) - 1.0 + visible);
  if (g2.a > 0.02 && uMirrorInfo.z > 0.0) {
    vec4 m = mirrorReflection(p, r, n, rough, inner, noise);
    mirrored = mix(mirrored, m.rgb, m.a * g2.a);
    specularVisible = mix(specularVisible, 1.0, 0.6 * m.a * g2.a);
  }
  color += mirrored * environmentBrdf(f0, rough, max(nv, 0.03)) * specularVisible;
  color += albedo * g2.b * g2.b * uGlowScale;
  outColor = vec4(min(color, vec3(4000.0)), 1.0);
}
`;

export const VOLUME = /* glsl */ `
in vec2 vUv;
layout(location = 0) out vec4 outColor;
uniform float uFrame;
uniform float uTime;
uniform float uDust;
uniform float uHazeDensity;
uniform float uFogDensity;
uniform float uFogHeight;
uniform float uEyeInner;
uniform vec3 uHorizonSun;
uniform vec3 uHorizonAnti;
uniform float uCloudPass;
uniform int uSteps;
uniform highp sampler3D uNoise3;
${COMMON}${RECONSTRUCT}${SHADOW}
uniform vec3 uSkyLobe[6];
float phase(float mu, float g) { float d = 1.0 + g * g - 2.0 * g * mu; return (1.0 - g * g) / (4.0 * PI * d * sqrt(d)); }
${ROTUNDA}
bool inRotunda(vec3 p) {
  float r = length(p.xz), up = p.y - SPRINGING;
  return p.y < RIM_Y && r < (up > 0.0 ? sqrt(max(COFFER_R * COFFER_R - up * up, 20.0)) : RECESS_R);
}
void main() {
  float depth = texture(uDepth, vUv).r;
  vec3 end = worldAt(vUv, min(depth, 0.9999999));
  vec3 ray = end - uEye;
  float reach = length(ray);
  ray /= reach;
  float noise = gradientNoise(gl_FragCoord.xy + 5.588238 * mod(uFrame, 64.0));
  float mu = dot(ray, uLightDir);
  vec3 scattered = vec3(0.0);
  float through = 1.0;

  if (uLightDir.y > 0.02 && uDust > 0.0) {
    vec2 slope = uLightDir.xz / uLightDir.y;
    vec2 q0 = uEye.xz + slope * (BEAM_Y - uEye.y);
    vec2 qd = ray.xz - slope * ray.y;
    float a = dot(qd, qd), b = dot(q0, qd), c = dot(q0, q0) - BEAM_R * BEAM_R;
    float disc = b * b - a * c;
    if (disc > 0.0 && a > 1e-7) {
      float root = sqrt(disc);
      float t0 = max((-b - root) / a, 0.0), t1 = min((-b + root) / a, min(reach, 120.0));
      if (t1 > t0) {
        const int N = 18;
        float dt = (t1 - t0) / float(N);
        float glow = 0.0;
        for (int k = 0; k < N; k++) {
          vec3 p = uEye + ray * (t0 + (float(k) + noise) * dt);
          if (!inRotunda(p)) continue;
          float swirl = textureLod(uNoise3, p * vec3(0.055, 0.04, 0.055) + vec3(0.006, -0.004, 0.005) * uTime, 0.0).r * 0.65
            + textureLod(uNoise3, p * 0.21 + vec3(-0.012, 0.009, 0.01) * uTime, 0.0).r * 0.35;
          glow += shadowTap(p) * (0.35 + 1.3 * smoothstep(0.25, 0.8, swirl));
        }
        float beam = glow * dt * uDust;
        scattered += uLightColor * uCloudPass * beam * (0.55 * phase(mu, 0.6) + 0.45 * phase(mu, -0.1));
        through *= exp(-beam * 0.35);
      }
    }
  }

  float outside = uEyeInner > 0.5 ? 0.0 : 1.0;
  if (outside > 0.5) {
    float limit = depth >= 1.0 ? (uFogDensity > 0.0005 ? 900.0 : 0.0) : reach;
    float marched = min(limit, 170.0);
    float t = 0.0, sun = 0.0, optical = 0.0;
    vec3 sum = vec3(0.0);
    float previous = 0.0;
    vec3 ambient = (uSkyLobe[0] + uSkyLobe[1] + uSkyLobe[2] * 2.0 + uSkyLobe[4] + uSkyLobe[5]) / 6.0;
    vec3 sunIn = uLightColor * uCloudPass * (0.75 * phase(mu, 0.7) + 0.25 / (4.0 * PI));
    if (marched > 0.0) for (int k = 0; k < uSteps; k++) {
      float f = (float(k) + noise) / float(uSteps);
      float at = marched * f * f;
      float edge = (float(k) + 1.0) / float(uSteps);
      float next = marched * edge * edge;
      float dt = next - previous;
      previous = next;
      vec3 p = uEye + ray * at;
      if (inRotunda(p)) continue;
      float wisps = uFogDensity > 0.0005 ? 0.45 + 1.1 * textureLod(uNoise3, p * vec3(0.012, 0.03, 0.012) + vec3(0.004, 0.0, 0.003) * uTime, 0.0).r : 1.0;
      float sigma = uHazeDensity * exp(-max(p.y, 0.0) / 380.0) + uFogDensity * wisps * exp(-max(p.y, 0.0) / uFogHeight);
      float step_ = exp(-sigma * dt);
      sum += through * (1.0 - step_) * (ambient + sunIn * shadowTap(p));
      through *= step_;
    }
    scattered += sum;
    if (limit > marched) {
      float rise = max(ray.y, 0.0);
      float rest = limit - marched;
      float heightAt = max(uEye.y + ray.y * marched, 0.0);
      float fogRest = uFogDensity * exp(-heightAt / uFogHeight) * (rise > 1e-3 ? (1.0 - exp(-rise * rest / uFogHeight)) * uFogHeight / rise : rest);
      float hazeRest = uHazeDensity * exp(-heightAt / 380.0) * (rise > 1e-3 ? (1.0 - exp(-rise * rest / 380.0)) * 380.0 / rise : rest);
      float step_ = exp(-fogRest - hazeRest);
      vec3 far = mix(uHorizonAnti, uHorizonSun, 0.5 + 0.5 * mu);
      vec3 near = ambient + sunIn * 0.7;
      scattered += through * (1.0 - step_) * mix(far, near, saturate(uFogDensity * 60.0));
      through *= step_;
    }
  }
  outColor = vec4(scattered, through);
}
`;

export const VOLUME_COMPOSITE = /* glsl */ `
in vec2 vUv;
layout(location = 0) out vec4 outColor;
uniform sampler2D uSource;
uniform highp sampler2D uDepth;
uniform vec2 uTexel;
uniform vec2 uPlanes;
float linearDepth(vec2 uv) { float d = textureLod(uDepth, uv, 0.0).r; return uPlanes.x * uPlanes.y / (uPlanes.y - d * (uPlanes.y - uPlanes.x)); }
void main() {
  float centre = linearDepth(vUv);
  vec4 sum = vec4(0.0);
  float total = 0.0;
  for (int y = 0; y < 2; y++) for (int x = 0; x < 2; x++) {
    vec2 at = (floor(vUv / uTexel - 0.5) + vec2(x, y) + 0.5) * uTexel;
    vec2 f = 1.0 - abs(vUv - at) / uTexel;
    float w = (f.x * f.y + 0.01) / (0.01 + abs(linearDepth(at) - centre) / centre);
    sum += w * texture(uSource, at);
    total += w;
  }
  outColor = sum / total;
}
`;

export const TEMPORAL = /* glsl */ `
in vec2 vUv;
layout(location = 0) out vec4 outColor;
uniform sampler2D uSource;
uniform sampler2D uHistory;
uniform highp sampler2D uDepth;
uniform mat4 uReproject;
uniform vec2 uTexel;
uniform vec2 uJitter;
uniform float uReset;
uniform float uStill;
vec3 compress(vec3 c) { return c / (1.0 + max(c.r, max(c.g, c.b))); }
vec3 expand(vec3 c) { return c / max(1.0 - max(c.r, max(c.g, c.b)), 1e-4); }
vec3 toYcocg(vec3 c) { return vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0.0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))); }
vec3 toRgb(vec3 c) { return vec3(c.x + c.y - c.z, c.x + c.z, c.x - c.y - c.z); }
vec3 history(vec2 uv) {
  vec2 size = 1.0 / uTexel;
  vec2 at = uv * size;
  vec2 centre = floor(at - 0.5) + 0.5;
  vec2 f = at - centre;
  vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f));
  vec2 w1 = 1.0 + f * f * (-2.5 + 1.5 * f);
  vec2 w2 = f * (0.5 + f * (2.0 - 1.5 * f));
  vec2 w3 = f * f * (-0.5 + 0.5 * f);
  vec2 w12 = w1 + w2;
  vec2 p0 = (centre - 1.0) * uTexel, p3 = (centre + 2.0) * uTexel, p12 = (centre + w2 / w12) * uTexel;
  vec4 sum = vec4(texture(uHistory, vec2(p12.x, p0.y)).rgb, 1.0) * w12.x * w0.y
    + vec4(texture(uHistory, vec2(p0.x, p12.y)).rgb, 1.0) * w0.x * w12.y
    + vec4(texture(uHistory, p12).rgb, 1.0) * w12.x * w12.y
    + vec4(texture(uHistory, vec2(p3.x, p12.y)).rgb, 1.0) * w3.x * w12.y
    + vec4(texture(uHistory, vec2(p12.x, p3.y)).rgb, 1.0) * w12.x * w3.y;
  return max(sum.rgb / sum.a, vec3(0.0));
}
void main() {
  vec3 centre = vec3(0.0), mean = vec3(0.0), square = vec3(0.0);
  float nearest = 1.0;
  vec2 nearestUv = vUv;
  float weight = 0.0;
  vec3 filtered = vec3(0.0);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 at = vUv + vec2(x, y) * uTexel;
    vec3 c = toYcocg(compress(max(texture(uSource, at).rgb, vec3(0.0))));
    mean += c;
    square += c * c;
    vec2 offset = vec2(x, y) - uJitter;
    float w = exp(-2.29 * dot(offset, offset));
    filtered += c * w;
    weight += w;
    float d = texture(uDepth, at).r;
    if (d < nearest) { nearest = d; nearestUv = at; }
  }
  mean /= 9.0;
  centre = filtered / weight;
  vec3 deviation = sqrt(max(square / 9.0 - mean * mean, vec3(0.0)));
  vec4 before = uReproject * vec4(vec3(nearestUv, nearest) * 2.0 - 1.0, 1.0);
  vec2 previous = vUv + (before.xy / before.w * 0.5 + 0.5 - nearestUv);
  if (uReset > 0.5 || any(lessThan(previous, vec2(0.0))) || any(greaterThan(previous, vec2(1.0)))) {
    outColor = vec4(expand(toRgb(centre)), 1.0);
    return;
  }
  vec3 old = toYcocg(compress(history(previous)));
  float speed = length((previous - vUv) / uTexel);
  float loose = mix(1.25, 0.9, clamp(speed * 0.2, 0.0, 1.0)) + uStill * 1.5;
  vec3 low = mean - deviation * loose, high = mean + deviation * loose;
  vec3 middle = 0.5 * (low + high), extent = 0.5 * (high - low) + 1e-4;
  vec3 offset = old - middle;
  vec3 unit = abs(offset / extent);
  float outside = max(unit.x, max(unit.y, unit.z));
  if (outside > 1.0) old = middle + offset / outside;
  float blend = mix(0.075, 0.14, clamp(speed * 0.08, 0.0, 1.0));
  blend = mix(blend, 0.035, uStill);
  outColor = vec4(expand(toRgb(mix(old, centre, blend))), 1.0);
}
`;

export const SHARPEN = /* glsl */ `
in vec2 vUv;
layout(location = 0) out vec4 outColor;
uniform sampler2D uSource;
uniform vec2 uTexel;
uniform float uSharpness;
vec3 compress(vec3 c) { return c / (1.0 + max(c.r, max(c.g, c.b))); }
vec3 expand(vec3 c) { return c / max(1.0 - max(c.r, max(c.g, c.b)), 1e-4); }
void main() {
  vec3 c = compress(texture(uSource, vUv).rgb);
  vec3 a = compress(texture(uSource, vUv + vec2(uTexel.x, 0.0)).rgb), b = compress(texture(uSource, vUv - vec2(uTexel.x, 0.0)).rgb);
  vec3 d = compress(texture(uSource, vUv + vec2(0.0, uTexel.y)).rgb), e = compress(texture(uSource, vUv - vec2(0.0, uTexel.y)).rgb);
  vec3 low = min(c, min(min(a, b), min(d, e))), high = max(c, max(max(a, b), max(d, e)));
  vec3 sharp = clamp(c + (c * 4.0 - a - b - d - e) * uSharpness, low, high);
  outColor = vec4(expand(sharp), 1.0);
}
`;

export const BLOOM_DOWN = /* glsl */ `
in vec2 vUv;
layout(location = 0) out vec4 outColor;
uniform sampler2D uSource;
uniform vec2 uTexel;
uniform float uFirst;
vec3 tap(float x, float y) { return min(texture(uSource, vUv + vec2(x, y) * uTexel).rgb, vec3(3000.0)); }
vec3 calm(vec3 c) { return c / (1.0 + max(c.r, max(c.g, c.b)) * uFirst); }
void main() {
  vec3 a = tap(-2.0, 2.0), b = tap(0.0, 2.0), c = tap(2.0, 2.0), d = tap(-2.0, 0.0), e = tap(0.0, 0.0), f = tap(2.0, 0.0);
  vec3 g = tap(-2.0, -2.0), h = tap(0.0, -2.0), i = tap(2.0, -2.0), j = tap(-1.0, 1.0), k = tap(1.0, 1.0), l = tap(-1.0, -1.0), m = tap(1.0, -1.0);
  vec3 sum = calm((j + k + l + m) * 0.25) * 0.5 + (calm((a + b + d + e) * 0.25) + calm((b + c + e + f) * 0.25) + calm((d + e + g + h) * 0.25) + calm((e + f + h + i) * 0.25)) * 0.125;
  float top = max(sum.r, max(sum.g, sum.b));
  outColor = vec4(uFirst > 0.0 ? sum / max(1.0 - top * uFirst, 0.02) : sum, 1.0);
}
`;

export const BLOOM_UP = /* glsl */ `
in vec2 vUv;
layout(location = 0) out vec4 outColor;
uniform sampler2D uSource;
uniform vec2 uTexel;
uniform float uWeight;
void main() {
  vec3 sum = texture(uSource, vUv).rgb * 4.0;
  for (int k = 0; k < 4; k++) {
    vec2 side = k < 2 ? vec2(float(k) * 2.0 - 1.0, 0.0) : vec2(0.0, float(k) * 2.0 - 5.0);
    vec2 corner = vec2(k % 2 == 0 ? -1.0 : 1.0, k < 2 ? -1.0 : 1.0);
    sum += texture(uSource, vUv + side * uTexel).rgb * 2.0 + texture(uSource, vUv + corner * uTexel).rgb;
  }
  outColor = vec4(sum / 16.0 * uWeight, uWeight);
}
`;

export const EXPOSURE = /* glsl */ `
in vec2 vUv;
layout(location = 0) out vec4 outColor;
uniform sampler2D uSource;
uniform sampler2D uPrevious;
uniform float uAdapt;
uniform float uCompensation;
uniform vec2 uRange;
void main() {
  float sum = 0.0, total = 0.0;
  for (int y = 0; y < 12; y++) for (int x = 0; x < 20; x++) {
    vec2 uv = (vec2(x, y) + 0.5) / vec2(20.0, 12.0);
    float value = log2(max(dot(texture(uSource, uv).rgb, vec3(0.2126, 0.7152, 0.0722)), 1e-6));
    vec2 q = uv - vec2(0.5, 0.46);
    float w = mix(0.35, 1.0, exp(-dot(q, q) * 7.0));
    sum += clamp(value, -13.0, 5.0) * w;
    total += w;
  }
  float mean = sum / total;
  float key = mix(0.42, 1.08, smoothstep(-9.5, -4.6, mean));
  float target = clamp(log2(0.20 * key) - mean, uRange.x, uRange.y) + uCompensation;
  float old = texture(uPrevious, vec2(0.5)).r;
  float speed = target < old ? 1.0 : 0.6;
  outColor = vec4(uAdapt >= 1.0 ? target : mix(old, target, 1.0 - exp(-uAdapt * speed)), mean, 0.0, 1.0);
}
`;

export const FINISH = /* glsl */ `
in vec2 vUv;
layout(location = 0) out vec4 outColor;
uniform sampler2D uSource;
uniform sampler2D uBloom;
uniform sampler2D uExposure;
uniform float uBloomAmount;
uniform float uTime;
uniform float uVignette;
uniform float uGrain;
uniform float uFade;
uniform float uNight;
uniform float uGloom;
${COMMON}
const mat3 AGX_IN = mat3(0.856627153315983, 0.137318972929847, 0.11189821299995, 0.0951212405381588, 0.761241990602591, 0.0767994186031903, 0.0482516061458583, 0.101439036467562, 0.811302368396859);
const mat3 AGX_OUT = mat3(1.1271005818144368, -0.1413297634984383, -0.14132976349843826, -0.11060664309660323, 1.157823702216272, -0.11060664309660294, -0.016493938717834573, -0.016493938717834257, 1.2519364065950405);
const mat3 TO_2020 = mat3(0.6274, 0.0691, 0.0164, 0.3293, 0.9195, 0.0880, 0.0433, 0.0113, 0.8956);
const mat3 FROM_2020 = mat3(1.6605, -0.1246, -0.0182, -0.5876, 1.1329, -0.1006, -0.0728, -0.0083, 1.1187);
vec3 agxCurve(vec3 x) {
  vec3 x2 = x * x, x4 = x2 * x2;
  return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232;
}
vec3 agx(vec3 c) {
  c = AGX_IN * (TO_2020 * c);
  c = clamp((log2(max(c, 1e-10)) + 12.47393) / 16.5, 0.0, 1.0);
  c = agxCurve(c);
  c = pow(max(c, vec3(0.0)), vec3(1.16));
  c = mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, 1.28);
  c = AGX_OUT * c;
  c = pow(max(c, vec3(0.0)), vec3(2.2));
  return clamp(FROM_2020 * c, 0.0, 1.0);
}
void main() {
  vec3 c = texture(uSource, vUv).rgb;
  vec3 glow = texture(uBloom, vUv).rgb;
  c = mix(c, glow, uBloomAmount);
  float exposure = exp2(texture(uExposure, vec2(0.5)).r);
  c *= exposure;
  vec2 q = vUv - 0.5;
  c *= mix(1.0, smoothstep(1.05, 0.25, length(q * vec2(1.05, 0.9))), uVignette);
  c = mix(c, vec3(luma(c)) * vec3(0.82, 0.95, 1.25), uNight * 0.35 * smoothstep(0.12, 0.0, luma(c)));
  c *= mix(vec3(1.0), vec3(0.93, 1.0, 1.10), uGloom);
  c = agx(c);
  c = mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  float grain = hash12(gl_FragCoord.xy + fract(uTime) * 977.0) - 0.5;
  c += grain * (uGrain * (1.0 - luma(c)) + 1.0 / 255.0);
  outColor = vec4(c * uFade, 1.0);
}
`;
