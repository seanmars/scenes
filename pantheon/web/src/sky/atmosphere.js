export const GROUND_RADIUS = 6360;
export const TOP_RADIUS = 6460;
export const VIEWER_ALTITUDE = 0.06;
export const SKY_VIEW_SIZE = [256, 160];

const RAYLEIGH = [5.802e-3, 13.558e-3, 33.1e-3];
const MIE_SCATTERING = 3.996e-3;
const MIE_EXTINCTION = [4.25e-3, 4.44e-3, 4.75e-3];
const OZONE = [0.65e-3, 1.881e-3, 0.085e-3];
const RAYLEIGH_HEIGHT = 8;
const MIE_HEIGHT = 1.2;

export function transmittance(altitude, mu, mie, out) {
  const radius = GROUND_RADIUS + altitude;
  const discriminant = radius * radius * (mu * mu - 1) + TOP_RADIUS * TOP_RADIUS;
  const length = -radius * mu + Math.sqrt(Math.max(discriminant, 0));
  const steps = 48;
  let rayleigh = 0;
  let aerosol = 0;
  let ozone = 0;
  let previous = 0;
  for (let i = 0; i < steps; i++) {
    const next = length * ((i + 1) / steps) ** 2;
    const dt = next - previous;
    const t = previous + dt * 0.5;
    previous = next;
    const height = Math.max(Math.sqrt(radius * radius + t * t + 2 * radius * mu * t) - GROUND_RADIUS, 0);
    rayleigh += Math.exp(-height / RAYLEIGH_HEIGHT) * dt;
    aerosol += Math.exp(-height / MIE_HEIGHT) * dt;
    ozone += Math.max(0, 1 - Math.abs(height - 25) / 15) * dt;
  }
  const horizon = -Math.sqrt(1 - (GROUND_RADIUS / radius) ** 2);
  const edge = Math.min(Math.max((mu - horizon) / 0.0093 + 0.5, 0), 1);
  const visible = edge * edge * (3 - 2 * edge);
  for (let c = 0; c < 3; c++) {
    out[c] = visible * Math.exp(-(RAYLEIGH[c] * rayleigh + MIE_EXTINCTION[c] * mie * aerosol + OZONE[c] * ozone));
  }
  return out;
}

const vec3 = (values) => `vec3(${values.map((value) => value.toExponential(6)).join(', ')})`;

const medium = `
#define PI 3.14159265359
const float GROUND = ${GROUND_RADIUS.toFixed(1)};
const float TOP = ${TOP_RADIUS.toFixed(1)};
const vec3 RAYLEIGH = ${vec3(RAYLEIGH)};
const vec3 MIE_EXTINCTION = ${vec3(MIE_EXTINCTION)};
const float MIE_SCATTERING = ${MIE_SCATTERING};
const vec3 OZONE = ${vec3(OZONE)};

vec3 densities(float altitude) {
  float h = max(altitude, 0.0);
  return vec3(exp(-h / ${RAYLEIGH_HEIGHT.toFixed(2)}), exp(-h / ${MIE_HEIGHT.toFixed(2)}), max(0.0, 1.0 - abs(h - 25.0) / 15.0));
}

vec3 extinction(vec3 d, float mie) {
  return RAYLEIGH * d.x + MIE_EXTINCTION * mie * d.y + OZONE * d.z;
}

float distanceToTop(float r, float mu) {
  return -r * mu + sqrt(max(r * r * (mu * mu - 1.0) + TOP * TOP, 0.0));
}

float distanceToGround(float r, float mu) {
  float disc = r * r * (mu * mu - 1.0) + GROUND * GROUND;
  return mu < 0.0 && disc >= 0.0 ? -r * mu - sqrt(disc) : -1.0;
}`;

const transmittanceLookup = `
uniform sampler2D uTransmittanceLut;

vec3 sunTransmittance(float r, float mu) {
  float h = sqrt(TOP * TOP - GROUND * GROUND);
  float rho = sqrt(max(r * r - GROUND * GROUND, 0.0));
  float dMin = TOP - r;
  float dMax = rho + h;
  vec2 uv = vec2((distanceToTop(r, mu) - dMin) / (dMax - dMin), rho / h);
  float sinHorizon = GROUND / r;
  float cosHorizon = -sqrt(max(1.0 - sinHorizon * sinHorizon, 0.0));
  float visible = smoothstep(-0.00465, 0.00465, mu - cosHorizon);
  return visible * textureLod(uTransmittanceLut, clamp(uv, 0.0, 1.0) * vec2(255.0, 63.0) / vec2(256.0, 64.0) + 0.5 / vec2(256.0, 64.0), 0.0).rgb;
}`;

const phases = `
float henyey(float g, float c) {
  float g2 = g * g;
  float d = 1.0 + g2 - 2.0 * g * c;
  return (1.0 - g2) / (4.0 * PI * d * sqrt(d));
}

float rayleighPhase(float c) {
  return 3.0 / (16.0 * PI) * (1.0 + c * c);
}

float aerosolPhase(float c) {
  return 0.80 * henyey(0.72, c) + 0.14 * henyey(0.93, c) + 0.06 * henyey(-0.2, c);
}`;

export const transmittanceShader = `
in vec2 vUv;
out vec4 outColor;
uniform float uMie;
${medium}
void main() {
  vec2 uv = (gl_FragCoord.xy - 0.5) / vec2(255.0, 63.0);
  float h = sqrt(TOP * TOP - GROUND * GROUND);
  float rho = h * uv.y;
  float r = sqrt(rho * rho + GROUND * GROUND);
  float dMin = TOP - r;
  float dMax = rho + h;
  float d = dMin + uv.x * (dMax - dMin);
  float mu = d <= 0.0 ? 1.0 : clamp((h * h - rho * rho - d * d) / (2.0 * r * d), -1.0, 1.0);
  float len = distanceToTop(r, mu);
  vec3 depth = vec3(0.0);
  float previous = 0.0;
  for (int i = 0; i < 48; i++) {
    float s = float(i + 1) / 48.0;
    float next = len * s * s;
    float dt = next - previous;
    float t = previous + dt * 0.5;
    previous = next;
    depth += extinction(densities(sqrt(r * r + t * t + 2.0 * r * mu * t) - GROUND), uMie) * dt;
  }
  outColor = vec4(exp(-depth), 1.0);
}`;

export const multiScatteringShader = `
in vec2 vUv;
out vec4 outColor;
uniform float uMie;
${medium}
${transmittanceLookup}
void main() {
  vec2 uv = (gl_FragCoord.xy - 0.5) / 31.0;
  float sunMu = uv.x * 2.0 - 1.0;
  float r = GROUND + 0.01 + uv.y * uv.y * (TOP - GROUND - 0.02);
  vec3 sun = vec3(sqrt(max(1.0 - sunMu * sunMu, 0.0)), sunMu, 0.0);
  vec3 origin = vec3(0.0, r, 0.0);
  vec3 radiance = vec3(0.0);
  vec3 transfer = vec3(0.0);
  for (int k = 0; k < 48; k++) {
    float y = 1.0 - (float(k) + 0.5) / 24.0;
    float a = float(k) * 2.39996323;
    vec3 dir = vec3(cos(a) * sqrt(1.0 - y * y), y, sin(a) * sqrt(1.0 - y * y));
    float ground = distanceToGround(r, dir.y);
    float len = ground > 0.0 ? ground : distanceToTop(r, dir.y);
    vec3 throughput = vec3(1.0);
    for (int i = 0; i < 16; i++) {
      float s0 = float(i) / 16.0;
      float s1 = float(i + 1) / 16.0;
      float dt = len * (s1 * s1 - s0 * s0);
      vec3 p = origin + dir * len * 0.5 * (s0 * s0 + s1 * s1);
      float pr = length(p);
      vec3 d = densities(pr - GROUND);
      vec3 ext = extinction(d, uMie);
      vec3 scatter = RAYLEIGH * d.x + MIE_SCATTERING * uMie * d.y;
      vec3 stepT = exp(-ext * dt);
      vec3 weight = throughput * scatter * (1.0 - stepT) / max(ext, vec3(1e-9));
      radiance += weight * sunTransmittance(pr, dot(p, sun) / pr) / (4.0 * PI);
      transfer += weight;
      throughput *= stepT;
    }
    if (ground > 0.0) {
      vec3 p = normalize(origin + dir * ground);
      radiance += throughput * sunTransmittance(GROUND + 0.01, dot(p, sun)) * max(dot(p, sun), 0.0) * 0.25 / PI;
    }
  }
  radiance /= 48.0;
  transfer /= 48.0;
  outColor = vec4(radiance / max(1.0 - transfer, vec3(0.05)), 1.0);
}`;

export const skyViewShader = `
in vec2 vUv;
layout(location = 0) out vec4 outSmooth;
layout(location = 1) out vec4 outAerosol;
uniform float uMie;
uniform vec2 uLightSin;
uniform vec3 uSunIlluminance;
uniform vec3 uMoonIlluminance;
uniform sampler2D uMultiScatteringLut;
${medium}
${transmittanceLookup}
${phases}
vec3 multiScattering(float r, float mu) {
  vec2 uv = vec2(mu * 0.5 + 0.5, sqrt(clamp((r - GROUND - 0.01) / (TOP - GROUND - 0.02), 0.0, 1.0)));
  return textureLod(uMultiScatteringLut, uv * 31.0 / 32.0 + 0.5 / 32.0, 0.0).rgb;
}
void main() {
  const vec2 half_ = vec2(${(SKY_VIEW_SIZE[0] / 2).toFixed(1)}, ${SKY_VIEW_SIZE[1].toFixed(1)});
  bool moon = gl_FragCoord.x > half_.x;
  vec2 cell = gl_FragCoord.xy - vec2(moon ? half_.x : 0.0, 0.0);
  vec2 uv = (cell - 0.5) / (half_ - 1.0);
  float azimuth = uv.x * PI;
  float elevation = uv.y * uv.y * PI * 0.5;
  vec3 dir = vec3(cos(azimuth) * cos(elevation), sin(elevation), sin(azimuth) * cos(elevation));
  float lightSin = moon ? uLightSin.y : uLightSin.x;
  vec3 light = vec3(sqrt(max(1.0 - lightSin * lightSin, 0.0)), lightSin, 0.0);
  float r = GROUND + ${VIEWER_ALTITUDE.toFixed(3)};
  vec3 origin = vec3(0.0, r, 0.0);
  float len = distanceToTop(r, dir.y);
  float phase = rayleighPhase(dot(dir, light));
  vec3 throughput = vec3(1.0);
  vec3 smooth_ = vec3(0.0);
  vec3 aerosol = vec3(0.0);
  for (int i = 0; i < 36; i++) {
    float s0 = float(i) / 36.0;
    float s1 = float(i + 1) / 36.0;
    float dt = len * (s1 * s1 - s0 * s0);
    vec3 p = origin + dir * len * 0.5 * (s0 * s0 + s1 * s1);
    float pr = length(p);
    float mu = dot(p, light) / pr;
    vec3 d = densities(pr - GROUND);
    vec3 ext = extinction(d, uMie);
    vec3 stepT = exp(-ext * dt);
    vec3 integral = throughput * (1.0 - stepT) / max(ext, vec3(1e-9));
    vec3 sun = sunTransmittance(pr, mu);
    vec3 scatterR = RAYLEIGH * d.x;
    float scatterM = MIE_SCATTERING * uMie * d.y;
    smooth_ += integral * (scatterR * phase * sun + (scatterR + scatterM) * multiScattering(pr, mu));
    aerosol += integral * scatterM * sun;
    throughput *= stepT;
  }
  vec3 illuminance = moon ? uMoonIlluminance : uSunIlluminance;
  outSmooth = vec4(smooth_ * illuminance, 1.0);
  outAerosol = vec4(aerosol * illuminance, 1.0);
}`;

export const clearSkyGlsl = `
uniform sampler2D uSkySmooth;
uniform sampler2D uSkyAerosol;
uniform vec3 uSunDir;
uniform vec3 uMoonDir;
uniform vec3 uAirglow;
uniform vec3 uHorizonGlow;

vec3 lightSky(vec3 dir, vec3 light, float offset, float v) {
  float c = dot(dir.xz, light.xz) / max(length(dir.xz) * length(light.xz), 1e-5);
  float u = acos(clamp(c, -1.0, 1.0)) / PI;
  vec2 uv = vec2((u * ${(SKY_VIEW_SIZE[0] / 2 - 1).toFixed(1)} + 0.5) / ${SKY_VIEW_SIZE[0].toFixed(1)} + offset, (v * ${(SKY_VIEW_SIZE[1] - 1).toFixed(1)} + 0.5) / ${SKY_VIEW_SIZE[1].toFixed(1)});
  return textureLod(uSkySmooth, uv, 0.0).rgb + textureLod(uSkyAerosol, uv, 0.0).rgb * aerosolPhase(dot(dir, light));
}

vec3 clearSky(vec3 dir) {
  float y = max(dir.y, 0.0);
  float elevation = asin(min(y, 1.0));
  float v = sqrt(elevation / (PI * 0.5));
  vec3 color = lightSky(dir, uSunDir, 0.0, v) + lightSky(dir, uMoonDir, 0.5, v);
  color += uAirglow * (1.0 + 0.9 * exp(-y * 5.0)) + uHorizonGlow * (exp(-y * 9.0) + 0.12 * exp(-y * 2.2));
  return color;
}`;

export { medium as mediumGlsl, phases as phaseGlsl, transmittanceLookup as transmittanceGlsl };
