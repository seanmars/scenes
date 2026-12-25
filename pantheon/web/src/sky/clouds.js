import { clearSkyGlsl, mediumGlsl, phaseGlsl, transmittanceGlsl } from './atmosphere.js';

export const stereoGlsl = `
vec2 stereoUv(vec3 dir) { return dir.xz / (1.0 + dir.y) * 0.49 + 0.5; }
vec3 stereoDir(vec2 uv) {
  vec2 p = (uv - 0.5) / 0.49;
  float r2 = dot(p, p);
  return vec3(2.0 * p.x, 1.0 - r2, 2.0 * p.y) / (1.0 + r2);
}`;

export const sharpTextureGlsl = `
vec4 sharpTexture(sampler2D map, vec2 uv) {
  vec2 position = uv * uCloudMapSize;
  vec2 centre = floor(position - 0.5) + 0.5;
  vec2 f = position - centre;
  vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f));
  vec2 w1 = 1.0 + f * f * (-2.5 + 1.5 * f);
  vec2 w2 = f * (0.5 + f * (2.0 - 1.5 * f));
  vec2 w3 = f * f * (-0.5 + 0.5 * f);
  vec2 w12 = w1 + w2;
  vec2 t0 = (centre - 1.0) / uCloudMapSize;
  vec2 t3 = (centre + 2.0) / uCloudMapSize;
  vec2 t12 = (centre + w2 / w12) / uCloudMapSize;
  vec4 color = textureLod(map, t12, 0.0) * w12.x * w12.y;
  color += textureLod(map, vec2(t12.x, t0.y), 0.0) * w12.x * w0.y;
  color += textureLod(map, vec2(t0.x, t12.y), 0.0) * w0.x * w12.y;
  color += textureLod(map, vec2(t3.x, t12.y), 0.0) * w3.x * w12.y;
  color += textureLod(map, vec2(t12.x, t3.y), 0.0) * w12.x * w3.y;
  float weight = w12.x * w12.y + w12.x * w0.y + w0.x * w12.y + w3.x * w12.y + w12.x * w3.y;
  return max(color / weight, 0.0);
}`;

export const cloudFieldGlsl = `
uniform highp sampler3D uNoise;
uniform sampler2D uWeatherMap;
uniform vec4 uLayer;
uniform vec4 uCover;
uniform vec4 uShape;
uniform vec3 uOffset;
uniform vec2 uSkew;

float saturate_(float x) { return clamp(x, 0.0, 1.0); }
float remap01(float v, float a, float b) { return clamp((v - a) / max(b - a, 1e-4), 0.0, 1.0); }

float altitudeOf(vec3 p) { return p.y + dot(p.xz, p.xz) / (2.0 * 6360.0); }

float shellDistance(float sinE, float height) {
  float c2 = 1.0 - sinE * sinE;
  return 2.0 * height / (sinE + sqrt(sinE * sinE + 2.0 * c2 * height / 6360.0));
}

float cloudDensity(vec3 p, float altitude, float lod, int detail) {
  float h = (altitude - uLayer.x) * uLayer.z;
  if (h <= 0.0 || h >= 1.0) return 0.0;
  vec3 q = vec3(p.x, altitude, p.z) + uOffset;
  q.xz += uSkew * h;
  vec4 weather = textureLod(uWeatherMap, q.xz / 41.0, 0.0);
  float local = saturate_(uCover.x + (weather.r - 0.5) * uCover.y);
  if (local <= 0.01) return 0.0;
  float crown = mix(uShape.x, 1.0, saturate_(weather.g * 0.65 + local * 0.55 - 0.1));
  float profile = smoothstep(0.0, uShape.y, h) * (1.0 - smoothstep(crown * uShape.z, crown, h));
  float shape = textureLod(uNoise, q / uLayer.w, lod).r;
  shape = mix(shape, 1.0, uCover.z);
  float d = remap01(shape * profile, 1.0 - local, 1.0) * mix(1.0, local, 0.5);
  if (d <= 0.0) return 0.0;
  if (detail > 0) {
    float fine = textureLod(uNoise, q / (uLayer.w * 0.173) + vec3(0.31, 0.0, 0.17), max(lod - 1.0, 0.0)).g;
    float erosion = mix(fine, 1.0 - fine, saturate_(h * 6.0));
    if (detail > 1) {
      float finer = textureLod(uNoise, q.zxy / (uLayer.w * 0.041) + vec3(0.7, 0.13, 0.41), lod).g;
      erosion = mix(erosion, mix(finer, 1.0 - finer, saturate_(h * 6.0)), 0.30);
    }
    d = remap01(d, erosion * uShape.w * (1.0 - d * 0.55), 1.0);
  }
  return d * uCover.w * mix(0.55, 1.0, saturate_(h * 2.2));
}`;

export const cloudMapShader = `
in vec2 vUv;
out vec4 outColor;
uniform sampler2D uProbe;
uniform vec3 uLight;
uniform vec3 uLightDir;
uniform vec3 uCloudGround;
uniform vec4 uHigh;
uniform vec4 uAir;
uniform vec2 uHighOffset;
uniform float uJitter;
uniform vec4 uRainShaft;
uniform vec4 uMood;
uniform sampler2D uHistory;
uniform vec4 uHistoryShift;
uniform float uCloudMapSize;
${mediumGlsl}
${transmittanceGlsl}
${phaseGlsl}
${clearSkyGlsl}
${stereoGlsl}
${cloudFieldGlsl}
${sharpTextureGlsl}

vec3 lightAt(vec3 p, float altitude) {
  vec3 up = normalize(vec3(p.x, 6360.0 + p.y, p.z));
  return uLight * sunTransmittance(GROUND + altitude, dot(up, uLightDir));
}

float lightDepth(vec3 p, float lod, int count) {
  float depth = 0.0;
  float stepLength = count > 3 ? 0.05 : 0.09;
  float growth = count > 3 ? 2.15 : 3.4;
  float t = 0.0;
  for (int i = 0; i < count; i++) {
    vec3 s = p + uLightDir * (t + stepLength * 0.5);
    float altitude = altitudeOf(s);
    if (altitude > uLayer.x + uLayer.y) break;
    depth += cloudDensity(s, altitude, lod + float(i) * 0.5, i < 1 ? 1 : 0) * stepLength;
    t += stepLength;
    stepLength *= growth;
  }
  return depth;
}

vec3 aerialTransmittance(float distance_, float altitude) {
  vec3 low = extinction(densities(altitude * 0.45), uAir.x);
  return exp(-low * distance_ * uAir.y);
}

float interleaved(vec2 pixel) { return fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715)))); }

vec4 highClouds(vec3 dir, float cosLight, vec3 skyBehind, vec3 ambient) {
  vec4 result = vec4(0.0, 0.0, 0.0, 1.0);
  float t = shellDistance(dir.y, 9.2);
  vec3 p = dir * t;
  vec2 q = p.xz + uHighOffset;
  float slope = 1.0 / max(dir.y, 0.05);
  float footprint = t * 0.0016 * slope;
  float wisps = textureLod(uWeatherMap, q / 38.0, log2(max(footprint * 1024.0 / 38.0, 1.0))).b;
  vec2 turned = mat2(0.94, 0.34, -0.34, 0.94) * q;
  float threads = textureLod(uWeatherMap, turned / 15.1 + 0.37, log2(max(footprint * 1024.0 / 15.1, 1.0))).b;
  float strands = textureLod(uWeatherMap, q / 6.3 + 0.71, log2(max(footprint * 1024.0 / 6.3, 1.0))).b;
  float body = remap01(wisps, 1.0 - uHigh.x * 1.6, 1.15);
  float alpha = body * (0.30 + 0.95 * threads) * (0.55 + 0.80 * strands);
  alpha = 1.0 - exp(-alpha * alpha * 1.9 * mix(1.0, slope, 0.35));
  float phase = 0.45 * henyey(0.74, cosLight) + 0.47 * henyey(0.1, cosLight) + 0.08 * henyey(0.95, cosLight);
  vec3 air = aerialTransmittance(t, 9.2);
  vec3 color = lightAt(p, 9.2) * (phase * 1.5 + 0.055) + ambient * 0.55;
  result.rgb = alpha * (color * air + skyBehind * (1.0 - air));
  result.a = 1.0 - alpha;

  t = shellDistance(dir.y, 4.9);
  p = dir * t;
  q = p.xz + uHighOffset * 0.8 + 7.3;
  float lod = log2(max(t * 0.0016 * slope * 1024.0 / 31.0, 1.0));
  float cells = textureLod(uWeatherMap, q / 31.0, lod).a;
  float density = cells * uHigh.y;
  if (density > 0.002) {
    vec2 toLight = uLightDir.xz / max(uLightDir.y, 0.20) * 0.055;
    float shade = textureLod(uWeatherMap, (q + toLight) / 31.0, lod).a + textureLod(uWeatherMap, (q + toLight * 2.4) / 31.0, lod + 0.7).a;
    float ragged = textureLod(uWeatherMap, q / 7.7, lod + 1.0).b;
    density *= 0.65 + 0.6 * ragged;
    float a = 1.0 - exp(-density * density * 7.5 * mix(1.0, slope, 0.4));
    float depth = density * 1.5 + shade * uHigh.y * 0.9;
    phase = 0.55 * henyey(0.78, cosLight) + 0.45 * henyey(-0.1, cosLight);
    color = lightAt(p, 4.9) * (phase * exp(-depth * 1.5) * 2.0 + 0.20 * exp(-depth * 0.55)) + ambient * mix(0.95, 0.60, density);
    air = aerialTransmittance(t, 4.9);
    result.rgb = result.rgb * (1.0 - a) + a * (color * air + skyBehind * (1.0 - air));
    result.a *= 1.0 - a;
  }
  return result;
}

vec4 rainShafts(vec3 dir, vec3 sky) {
  vec4 result = vec4(0.0, 0.0, 0.0, 1.0);
  float flatLength = length(dir.xz);
  float distance_ = 2.6;
  for (int i = 0; i < 6; i++) {
    float along = distance_ * (0.80 + 0.42 * fract(interleaved(gl_FragCoord.xy + float(i) * 7.0) + uJitter * 0.61803399));
    vec3 p = dir * (along / flatLength);
    float altitude = altitudeOf(p);
    float below = altitude / uLayer.x;
    if (below < 1.05) {
      vec2 slanted = p.xz + uOffset.xz - uRainShaft.yz * altitude;
      float cell = textureLod(uWeatherMap, slanted / 27.0 + 0.19, 1.0).r;
      float streak = textureLod(uNoise, vec3(slanted.x * 0.55, altitude * 0.06, slanted.y * 0.55), 0.0).g;
      float fine = textureLod(uNoise, vec3(slanted.x * 2.1, altitude * 0.05, slanted.y * 2.1), 0.0).g;
      float column = smoothstep(0.50, 0.86, cell) * smoothstep(1.05, 0.15, below) * min(0.45 + float(i) * 0.3, 1.0) * (0.35 + 0.95 * streak * (0.5 + fine));
      float a = 1.0 - exp(-column * uRainShaft.x * 1.15);
      vec3 air = exp(-vec3(0.030, 0.034, 0.038) * along);
      vec3 color = sky * 0.52 * air + sky * (1.0 - air);
      result.rgb = result.rgb + result.a * a * color;
      result.a *= 1.0 - a;
    }
    distance_ *= 1.52;
  }
  return result;
}

void main() {
  vec2 wobble = (fract(uJitter * vec2(0.7548777, 0.5698403)) - 0.5) * 0.8;
  vec3 dir = stereoDir(vUv + wobble / uCloudMapSize);
  if (dir.y < -0.03) { outColor = vec4(0.0, 0.0, 0.0, 1.0); return; }
  dir = normalize(vec3(dir.x, max(dir.y, 0.0012), dir.z));

  vec3 ambientTop = texelFetch(uProbe, ivec2(8, 0), 0).rgb;
  ambientTop = mix(ambientTop, dot(ambientTop, vec3(0.2126, 0.7152, 0.0722)) * vec3(0.95, 1.0, 1.06), uAir.z * 0.85);
  float cosLight = dot(dir, uLightDir);
  vec3 sky = clearSky(dir);
  vec3 dullSky = (ambientTop + uLight * max(uLightDir.y, 0.0) * 0.318 * sunTransmittance(GROUND + 1.0, uLightDir.y)) * uAir.w + uHorizonGlow * 0.55;
  sky = mix(sky, dullSky, uAir.z);

  float phase0 = 0.62 * henyey(0.80, cosLight) + 0.28 * henyey(-0.22, cosLight) + 0.10 * henyey(0.965, cosLight);
  float phase1 = 0.70 * henyey(0.42, cosLight) + 0.30 * henyey(-0.12, cosLight);
  float phase2 = henyey(0.12, cosLight);

  float start = shellDistance(dir.y, uLayer.x);
  float end = shellDistance(dir.y, uLayer.x + uLayer.y);
  end = min(end, start + 34.0);
  float meanStep = max((end - start) / float(STEPS), 0.018);
  float baseStep = meanStep * 0.45;
  float fineStep = baseStep;
  float t = start + fineStep * fract(interleaved(gl_FragCoord.xy) + uJitter * 0.61803399);
  float coarse = 2.5;
  float stride = coarse;
  int misses = 0;
  vec3 radiance = vec3(0.0);
  float transmission = 1.0;
  float weightedDistance = 0.0;
  float weightSum = 0.0;
  float lod = clamp(log2(start * 0.0016 / (uLayer.w / 128.0)), 0.0, 3.0);

  for (int i = 0; i < STEPS + 16; i++) {
    if (t > end || transmission < 0.018) break;
    baseStep = meanStep * mix(0.45, 1.75, (t - start) / (end - start));
    vec3 p = dir * t;
    float altitude = altitudeOf(p);
    float density = cloudDensity(p, altitude, lod, transmission > 0.35 ? 2 : 1);
    if (density > 0.0) {
      if (stride > 1.0) { t -= baseStep * (coarse - 0.45); stride = 1.0; misses = 0; fineStep = baseStep * 0.45; continue; }
      fineStep = baseStep * mix(1.1, 0.45, transmission);
      misses = 0;
      float h = saturate_((altitude - uLayer.x) * uLayer.z);
      float depth = lightDepth(p, lod, transmission > 0.4 ? 5 : 3);
      float powder = mix(1.0, 1.0 - 0.75 * exp(-depth * 1.1 - density * 0.06), 0.55 * saturate_(0.75 - cosLight * 0.6));
      float direct = phase0 * exp(-depth) + 0.50 * phase1 * exp(-depth * 0.30) + 0.23 * phase2 * exp(-depth * 0.07);
      vec3 source = lightAt(p, altitude) * direct * powder * 4.0;
      source += ambientTop * mix(0.30, 1.0, pow(h, 0.7)) * uMood.x + uCloudGround * mix(0.60, 0.10, h);
      float stepT = exp(-density * fineStep);
      radiance += transmission * source * (1.0 - stepT);
      float w = transmission * (1.0 - stepT);
      weightedDistance += t * w;
      weightSum += w;
      transmission *= stepT;
    } else if (++misses > 5) {
      stride = coarse;
      fineStep = baseStep;
    }
    if (stride > 1.0) fineStep = baseStep;
    t += fineStep * stride;
  }

  transmission = max(transmission - 0.018, 0.0) / 0.982;
  if (uMood.y > 0.0) {
    vec2 base = dir.xz * start + uOffset.xz;
    float mass = textureLod(uWeatherMap, base / 19.0 + 0.43, 2.0).g;
    vec3 q = vec3(base.x, 0.0, base.y);
    float shelf = textureLod(uNoise, q / 5.3 + 0.2, 0.0).r;
    float rags = textureLod(uNoise, q / 2.1 + 0.6, 0.0).g;
    float relief = (0.42 + 1.05 * mass) * (0.62 + 0.62 * shelf) * (0.78 + 0.5 * rags);
    radiance *= mix(1.0, relief, uMood.y);
  }

  vec4 high = highClouds(dir, cosLight, sky, ambientTop);
  float d = weightedDistance / max(weightSum, 1e-5);
  float far = 1.0 - smoothstep(mix(32.0, 16.0, uAir.z), 62.0, max(d, start));
  radiance = radiance * far;
  transmission = mix(1.0, transmission, far);
  float opacity = 1.0 - transmission;
  if (opacity > 0.0) {
    vec3 air = aerialTransmittance(d, uLayer.x + uLayer.y * 0.3);
    radiance = radiance * air + sky * (1.0 - air) * opacity;
  }
  radiance += high.rgb * transmission;
  transmission *= high.a;
  float closed = (1.0 - far) * uAir.z;
  radiance += sky * closed * transmission;
  transmission *= 1.0 - closed;
  if (uRainShaft.x > 0.01 && dir.y < 0.36) {
    vec4 shafts = rainShafts(dir, sky);
    radiance = radiance * shafts.a + shafts.rgb;
    transmission *= shafts.a;
  }

  vec4 fresh = vec4(radiance, transmission);
  if (uHistoryShift.z < 1.0) {
    vec3 still = stereoDir(vUv);
    still = normalize(vec3(still.x, max(still.y, 0.0), still.z));
    vec3 moved = normalize(vec3(still.x - uHistoryShift.x * (still.y + 0.01) / uHistoryShift.w, still.y, still.z - uHistoryShift.y * (still.y + 0.01) / uHistoryShift.w));
    vec4 history = sharpTexture(uHistory, stereoUv(moved));
    history.a = min(history.a, 1.0);
    fresh = mix(history, fresh, uHistoryShift.z);
  }
  outColor = fresh;
}`;

export const cloudShadowShader = `
in vec2 vUv;
out vec4 outColor;
uniform vec3 uShadowDir;
uniform float uShadowExtent;
uniform vec4 uHigh;
uniform vec2 uHighOffset;
${cloudFieldGlsl}
void main() {
  vec3 ground = vec3((vUv.x - 0.5) * uShadowExtent, 0.0, (vUv.y - 0.5) * uShadowExtent);
  float start = shellDistance(uShadowDir.y, uLayer.x);
  float end = shellDistance(uShadowDir.y, uLayer.x + uLayer.y);
  float dt = (end - start) / 18.0;
  float depth = 0.0;
  for (int i = 0; i < 18; i++) {
    vec3 p = ground + uShadowDir * (start + (float(i) + 0.5) * dt);
    depth += cloudDensity(p, altitudeOf(p), 1.0, 0) * dt;
  }
  float t = shellDistance(uShadowDir.y, 9.2);
  vec2 q = ground.xz + uShadowDir.xz * t + uHighOffset;
  float veil = textureLod(uWeatherMap, q / 34.0, 1.0).b * uHigh.x;
  outColor = vec4(exp(-depth * 0.55) * (1.0 - 0.35 * veil), 0.0, 0.0, 1.0);
}`;

const mix = (a, b, t) => a + (b - a) * t;
const saturate = (x) => Math.min(Math.max(x, 0), 1);
const smoothstep = (a, b, x) => { const t = saturate((x - a) / (b - a)); return t * t * (3 - 2 * t); };

export function describeClouds(weather) {
  const { cloudCover, cloudDensity, cloudType, storm, rain, snow, haze } = weather;
  const overcast = smoothstep(0.62, 0.95, cloudCover);
  const sheet = 1 - smoothstep(0.15, 0.55, cloudType);
  const tower = storm * smoothstep(0.4, 0.9, cloudType);
  const base = mix(1.35, 0.85, sheet) - 0.25 * Math.max(rain, snow * 0.8) - 0.1 * storm;
  const thickness = mix(1.7, 0.95, sheet) + 4.2 * tower;
  const cover = mix(0.10, 1.0, cloudCover ** 0.85) + 0.22 * overcast + 0.1 * rain;
  const gloom = mix(1, 0.56, overcast) * (1 - 0.42 * rain) * (1 - 0.50 * storm) * (1 - 0.18 * snow);
  return {
    overcast,
    gloom,
    layer: [base, thickness, 1 / thickness, mix(6.4, 7.6, sheet)],
    cover: [cover, mix(1.15, 0.35, overcast), overcast * mix(0.16, 0.30, Math.max(rain, snow, storm)), mix(16, 46, cloudDensity) * mix(1, 0.75, sheet)],
    shape: [mix(mix(0.42, 0.75, sheet), 0.45, tower), mix(0.17, 0.20, sheet) / thickness, mix(0.35, 0.55, sheet), mix(0.72, 0.34, sheet)],
    mood: [gloom, Math.max(storm, rain * 0.55, snow * 0.35, 0.3) * overcast, 0, 0],
    shafts: Math.max(rain * 0.75, storm) * overcast,
    high: [mix(0.54, 0.3, overcast), mix(0.8, 0.4, overcast) * smoothstep(0.05, 0.40, cloudCover), 0, 0],
    air: [1.5 + haze * 8, 1, overcast * mix(0.93, 1, Math.max(rain, snow)), mix(0.20, 0.27, snow) * (1 - 0.45 * rain) * (1 - 0.20 * storm)],
  };
}
