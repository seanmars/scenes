import * as THREE from 'three';
import { COMMON, SHADOW, GI, BRDF } from './glsl.js';
import { materialSettings } from './materials.js';

const VERTEX = /* glsl */ `
in vec4 packed;
in vec2 texcoord;
#ifdef TINTED
in vec3 tint;
#endif
out vec3 vWorld;
out vec3 vNormal;
out vec2 vUv;
out vec2 vAux;
out vec3 vTint;
${COMMON}
void main() {
  mat4 placement = modelMatrix;
  #ifdef USE_INSTANCING
  placement = placement * instanceMatrix;
  #endif
  vec4 world = placement * vec4(position, 1.0);
  vWorld = world.xyz;
  vNormal = normalize(mat3(placement) * octDecode(packed.xy * (255.0 / 127.0) - 1.0));
  vUv = texcoord;
  vAux = packed.zw;
  #ifdef TINTED
  vTint = tint * tint;
  #else
  vTint = vec3(1.0);
  #endif
  gl_Position = projectionMatrix * viewMatrix * world;
}
`;

const SURFACE = /* glsl */ `
in vec3 vWorld;
in vec3 vNormal;
in vec2 vUv;
in vec2 vAux;
in vec3 vTint;

uniform sampler2D uAlbedo;
uniform sampler2D uSurface;
uniform sampler2D uDetail;
uniform sampler2D uTopMap;
uniform vec4 uTopBounds;
uniform vec3 uDark;
uniform vec2 uRough;
uniform vec3 uGain;
uniform float uMetal;
uniform float uPorosity;
uniform float uBump;
uniform float uDetailAmount;
uniform float uInner;
uniform float uTime;
uniform float uWet;
uniform float uPuddle;
uniform float uRain;
uniform float uSnow;
uniform float uEraLevel;
uniform vec4 uSection;
uniform float uMirrorY;
uniform float uNightWindows;
uniform float uLampGlow;

float fbm(vec2 p) {
  return 0.62 * texture(uDetail, p * 0.125).a + 0.38 * texture(uDetail, mat2(0.8, 0.6, -0.6, 0.8) * p * 0.31 + 0.37).a;
}

struct Surface { vec3 albedo; vec3 normal; float rough; float metal; float ao; float glow; float mirror; float flatShade; };

mat3 cotangentFrame(vec3 n, vec3 p, vec2 uv) {
  vec3 dp1 = dFdx(p), dp2 = dFdy(p);
  vec2 duv1 = dFdx(uv), duv2 = dFdy(uv);
  vec3 dp2perp = cross(dp2, n), dp1perp = cross(n, dp1);
  vec3 t = dp2perp * duv1.x + dp1perp * duv2.x;
  vec3 b = dp2perp * duv1.y + dp1perp * duv2.y;
  float scale = max(dot(t, t), dot(b, b));
  return scale > 0.0 ? mat3(t * inversesqrt(scale), b * inversesqrt(scale), n) : mat3(vec3(1, 0, 0), vec3(0, 1, 0), n);
}
float groove(float x, float width) { float d = abs(fract(x + 0.5) - 0.5); float f = fwidth(x); return 1.0 - smoothstep(width, width + max(f, width * 0.6), d); }
float skyExposure(vec3 p) {
  vec2 uv = (p.xz - uTopBounds.xy) / uTopBounds.zw;
  if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) return 1.0;
  return smoothstep(-0.45, -0.1, p.y - texture(uTopMap, uv).r);
}
vec2 rippleNormal(vec2 p, float time) {
  vec2 sum = vec2(0.0);
  for (int layer = 0; layer < 2; layer++) {
    vec2 q = p * (2.3 + float(layer) * 0.7) + float(layer) * 17.3;
    vec2 cell = floor(q);
    vec2 random = hash22(cell);
    float age = fract(time * (0.9 + random.x * 0.4) + random.y);
    vec2 d = fract(q) - 0.25 - random * 0.5;
    float r = length(d);
    float ring = sin(clamp((r - age * 0.45) * 42.0, -PI, PI)) * (1.0 - age) * smoothstep(0.5, 0.2, r);
    sum += d / max(r, 0.01) * ring;
  }
  return sum;
}

void applyAntiquity(inout Surface s, vec3 texel, vec3 geometric) {
#if ERA_STYLE != 0
  if (uEraLevel < 0.01) return;
  float edge = uEraLevel - 1.6 - vWorld.y + (valueNoise(vWorld.xz * 0.7 + vWorld.y) - 0.5) * 1.6;
  if (edge <= 0.0) return;
  float amount = smoothstep(0.0, 0.8, edge);
  float detail = luma(texel);
  vec3 albedo = s.albedo;
  float rough = s.rough, metal = s.metal;
  #if ERA_STYLE == 1
    float radius = length(vWorld.xz);
    float along = radius > 26.5 && abs(geometric.y) < 0.6 ? atan(vWorld.x, vWorld.z) * 27.9 : (abs(geometric.x) > 0.6 ? vWorld.z : vWorld.x);
    float course = vWorld.y / 0.92;
    float block = along / 1.86 + 0.5 * mod(floor(course + 0.5), 2.0);
    bool drum = abs(radius - 27.9) < 1.3;
    float flatWall = drum || max(abs(geometric.x), abs(geometric.z)) > 0.985 ? 1.0 : 0.0;
    float joint = max(groove(course, 0.022), groove(block, 0.011)) * flatWall * step(14.0, max(vWorld.y, drum ? 99.0 : 0.0) + (abs(vWorld.x) > 16.0 ? 99.0 : 0.0));
    float tone = hash12(vec2(floor(block + 0.5), floor(course + 0.5)));
    albedo = vec3(0.80, 0.77, 0.70) * (0.93 + 0.09 * tone) * (0.94 + 0.12 * fbm(vec2(along, vWorld.y) * 0.8)) * (1.0 - 0.38 * joint);
    rough = 0.62;
    s.normal = normalize(mix(s.normal, geometric, 0.85));
  #elif ERA_STYLE == 2
    albedo = vec3(0.94, 0.66, 0.30) * (0.82 + 0.35 * detail);
    metal = 1.0;
    rough = 0.34 + 0.16 * fbm(vUv * 6.0);
  #elif ERA_STYLE == 3
    albedo = mix(vec3(0.80, 0.775, 0.72), texel * 1.35, 0.32) * vTint;
    rough = mix(s.rough, 0.45, 0.7);
  #elif ERA_STYLE == 4
    vec3 q = vWorld - vec3(0.0, 21.7, 0.0);
    float r = length(q);
    albedo = vec3(0.79, 0.75, 0.67) * (0.9 + 0.2 * detail);
    if (r < 23.6 && r > 21.0 && vWorld.y > 21.0) {
      float azimuth = atan(q.x, q.z) / 6.2831853 * 28.0;
      float u = fract(azimuth + 0.5) - 0.5;
      float elevation = degrees(asin(q.y / r));
      vec2 row = elevation < 16.2 ? vec2(5.0, 14.8) : elevation < 28.1 ? vec2(17.6, 26.8) : elevation < 38.9 ? vec2(29.5, 37.7) : elevation < 48.5 ? vec2(40.2, 47.4) : vec2(49.7, 55.7);
      float v = (elevation - 0.5 * (row.x + row.y)) / (row.y - row.x);
      vec2 local = vec2(u / 0.8, v);
      float inside = step(max(abs(local.x), abs(local.y)), 0.27);
      vec3 blue = vec3(0.045, 0.10, 0.27) * (0.8 + 0.5 * fbm(vWorld.xz * 3.0));
      float reach = length(local) / 0.2;
      float petals = 0.72 + 0.28 * cos(atan(local.y, local.x) * 8.0);
      float star = 1.0 - smoothstep(petals - 0.05, petals + 0.05, reach);
      float recess = smoothstep(0.35, 0.6, r - 21.75);
      albedo = mix(albedo, blue, inside * recess);
      albedo = mix(albedo, vec3(0.94, 0.66, 0.30), star * recess);
      metal = star * recess;
      rough = mix(0.7, 0.34, star * recess);
    }
  #elif ERA_STYLE == 5
    albedo = vec3(0.80, 0.52, 0.24) * (0.75 + 0.5 * detail);
    rough = clamp(s.rough * 0.62, 0.18, 0.5);
    metal = 1.0;
  #elif ERA_STYLE == 6
    vec2 slab = vWorld.xz / vec2(2.96, 1.48);
    slab.x += 0.5 * mod(floor(slab.y + 0.5), 2.0);
    float gap = max(groove(slab.x, 0.005), groove(slab.y, 0.009));
    float shade = hash12(floor(slab + 0.5));
    albedo = vec3(0.62, 0.57, 0.48) * (0.86 + 0.2 * shade) * (0.82 + 0.3 * fbm(vWorld.xz * vec2(1.1, 5.0))) * (1.0 - 0.55 * gap);
    rough = 0.6;
    s.normal = normalize(mix(s.normal, geometric, 0.9));
  #endif
  s.albedo = mix(s.albedo, albedo, amount);
  s.rough = mix(s.rough, rough, amount);
  s.metal = mix(s.metal, metal, amount);
  s.glow = max(s.glow, 0.35 * smoothstep(0.35, 0.0, edge) * step(0.001, uEraLevel) * step(uEraLevel, 54.0));
#endif
}

void applyWeather(inout Surface s, vec3 geometric) {
  if (uWet + uSnow < 0.004) return;
  float exposed = skyExposure(vWorld);
  float up = saturate(geometric.y);
  float wall = exposed * 0.55 * smoothstep(0.35, 0.65, fbm(vec2(atan(vWorld.x, vWorld.z) * 30.0 + vWorld.x, vWorld.y * 0.12)));
  float wet = uWet * mix(wall, exposed, smoothstep(0.2, 0.7, up));
  if (wet > 0.003) {
    s.albedo *= mix(1.0, mix(0.78, 0.42, uPorosity), wet * step(s.metal, 0.6));
    s.rough = mix(s.rough, mix(0.16, 0.34, uPorosity), wet * 0.85);
    float puddle = 0.0;
    if (up > 0.97 && vWorld.y < 0.2) {
      float basin = fbm(vWorld.xz * 0.21) * 0.75 + 0.25 * fbm(vWorld.xz * 1.3);
      puddle = smoothstep(0.60 - 0.22 * uPuddle, 0.66 - 0.18 * uPuddle, basin) * exposed * smoothstep(0.15, 0.7, uPuddle);
    }
    vec3 film = geometric;
    float fade = smoothstep(26.0, 6.0, length(cameraPosition - vWorld));
    if (up > 0.9 && uRain > 0.02 && fade > 0.0) film = normalize(geometric + vec3(rippleNormal(vWorld.xz, uTime), 0.0).xzy * 0.16 * uRain * exposed * fade);
    s.normal = normalize(mix(s.normal, film, max(puddle, wet * 0.35 * up)));
    s.albedo *= mix(1.0, 0.62, puddle);
    s.rough = mix(s.rough, 0.035, puddle);
    s.mirror *= max(wet, 0.0);
  } else if (vWorld.y < -0.2) {
    s.mirror = 0.0;
  }
  float cover = uSnow * exposed * smoothstep(0.42, 0.78, geometric.y + (fbm(vWorld.xz * 2.1 + vWorld.y) - 0.5) * 0.5);
  cover = smoothstep(0.12, 0.5, cover * (0.62 + 0.75 * fbm(vWorld.xz * 0.45)) * mix(1.0, 0.75 + 0.5 * s.ao, 0.5));
  if (cover > 0.002) {
    float drift = fbm(vWorld.xz * 9.0);
    s.albedo = mix(s.albedo, vec3(0.86, 0.88, 0.92) * (0.93 + 0.1 * drift), cover);
    s.normal = normalize(mix(s.normal, normalize(geometric + 0.12 * vec3(drift - 0.5, 0.0, valueNoise(vWorld.zx * 9.0) - 0.5)), cover));
    s.rough = mix(s.rough, 0.72 - 0.35 * step(0.985, hash13(floor(vWorld * 260.0))), cover);
    s.metal *= 1.0 - cover;
    s.mirror *= 1.0 - cover;
  }
}

Surface readSurface() {
#ifndef UNCUT
  if (dot(uSection.xyz, vWorld) > uSection.w) discard;
#endif
  Surface s = Surface(vec3(0.0), vec3(0.0, 1.0, 0.0), 1.0, uMetal, vAux.x, 0.0, 0.0, 0.0);
  bool cut = uSection.w < 900.0;
  vec3 geometric = normalize(vNormal);
  if (!gl_FrontFacing) {
    if (cut) {
      float hatch = groove((vWorld.x + vWorld.y + vWorld.z) * 2.2, 0.09);
      s.albedo = mix(vec3(0.150, 0.047, 0.028), vec3(0.085, 0.024, 0.016), hatch);
      s.normal = normalize(uSection.xyz);
      s.rough = 1.0;
      s.metal = 0.0;
      s.ao = 1.0;
      s.flatShade = 1.0;
      return s;
    }
    geometric = -geometric;
  }
  vec3 texel = texture(uAlbedo, vUv).rgb;
  vec3 packedSurface = texture(uSurface, vUv).rgb;
  vec2 slope = (packedSurface.rb * 2.0 - 1.0) * vec2(uBump, -uBump);
  float closeness = uDetailAmount * smoothstep(9.0, 1.2, length(cameraPosition - vWorld));
  float grain = 0.5;
  if (closeness > 0.01) {
    vec3 fine = texture(uDetail, vUv * 5.3).rgb;
    slope += (fine.rg - 0.5) * 0.55 * closeness;
    grain = mix(0.5, fine.b, closeness);
  }
  s.normal = normalize(cotangentFrame(geometric, vWorld, vUv) * vec3(slope, sqrt(max(1.0 - dot(slope, slope), 0.05))));
  if (any(isnan(s.normal))) s.normal = geometric;
  float macro = fbm(vWorld.xz * 0.13 + vWorld.y * 0.17);
  vec3 dirt = 1.0 - (1.0 - uDark) * vAux.y * (1.0 - 0.85 * step(0.001, uEraLevel) * step(vWorld.y, uEraLevel));
  s.albedo = texel * uGain * vTint * dirt * (0.93 + 0.14 * macro) * (0.88 + 0.24 * grain);
  s.rough = clamp(packedSurface.g * uRough.x + uRough.y + (grain - 0.5) * 0.12, 0.04, 1.0);
  s.mirror = abs(vWorld.y - uMirrorY) < 0.035 && geometric.y > 0.97 ? 1.0 : 0.0;
  s.rough *= mix(1.0, 0.72, s.mirror * uInner);
  applyAntiquity(s, texel, geometric);
#if KIND == 1
  float lit = step(vTint.r, uNightWindows) * step(0.02, vTint.r);
  s.albedo = mix(vec3(0.02, 0.022, 0.025), mix(vec3(1.0, 0.58, 0.26), vec3(1.0, 0.76, 0.50), fract(vTint.r * 37.0)), lit);
  s.glow = lit * (0.10 + 0.22 * fract(vTint.r * 91.0));
  s.rough = 0.06;
  s.metal = 0.0;
#elif KIND == 2
  s.albedo = mix(vec3(0.75, 0.72, 0.65), vec3(1.0, 0.66, 0.34), uLampGlow);
  s.glow = uLampGlow;
#elif KIND == 3
  vec2 q = vWorld.xz * 3.1;
  vec2 wave = vec2(valueNoise(q + uTime * vec2(0.9, 0.7)) - valueNoise(q.yx * 1.3 - uTime * vec2(0.8, 1.1)), valueNoise(q * 1.7 - uTime * 1.1) - valueNoise(q + 9.0 + uTime * 0.6));
  s.albedo = vec3(0.018, 0.034, 0.030);
  s.normal = normalize(geometric + 0.10 * vec3(wave.x, 0.0, wave.y));
  s.rough = 0.05;
  s.metal = 0.0;
#elif KIND == 5
  float pane = texture(uAlbedo, vUv).a;
  float home = hash12(floor(vUv * 4.0) + floor(vWorld.xz / 23.0) * 7.0);
  float burning = pane * step(home, uNightWindows) * step(0.02, vTint.r);
  s.albedo = mix(mix(s.albedo, vec3(0.03), pane * 0.6), vec3(1.0, 0.66, 0.36), burning);
  s.glow = burning * 0.16 * fract(home * 71.0);
  applyWeather(s, geometric);
#else
  applyWeather(s, geometric);
#endif
  float variance = dot(dFdx(s.normal), dFdx(s.normal)) + dot(dFdy(s.normal), dFdy(s.normal));
  s.rough = sqrt(sqrt(saturate(pow(s.rough, 4.0) + min(0.35 * variance, 0.18))));
  return s;
}
`;

const GBUFFER = /* glsl */ `
layout(location = 0) out vec4 outAlbedo;
layout(location = 1) out vec4 outNormal;
layout(location = 2) out vec4 outMisc;
void main() {
  Surface s = readSurface();
  outAlbedo = vec4(sqrt(saturate(s.albedo)), s.ao);
  outNormal = vec4(packNormal(s.normal), s.rough);
  outMisc = vec4(s.metal, (uInner * 128.0 + s.flatShade * 64.0) / 255.0, sqrt(saturate(s.glow)), s.mirror);
}
`;

const FORWARD = /* glsl */ `
layout(location = 0) out vec4 outColor;
uniform float uGlowScale;
uniform float uLightPass;
void main() {
  if (vWorld.y < uClipY || (uClipY > -900.0 && !gl_FrontFacing)) discard;
  Surface s = readSurface();
  vec3 v = normalize(cameraPosition - vWorld);
  vec3 f0 = mix(vec3(0.04), s.albedo, s.metal);
  vec3 diffuse = s.albedo * (1.0 - s.metal);
  float shadow = dot(s.normal, uLightDir) > 0.0 ? shadowSoft(vWorld, s.normal, gradientNoise(gl_FragCoord.xy), 4, 6) : 0.0;
  vec3 color = directLight(s.normal, v, uLightDir, diffuse, f0, max(s.rough, 0.25)) * uLightColor * uLightPass * shadow;
  vec3 r = reflect(-v, s.normal);
  color += (irradiance(vWorld, s.normal, uInner) * diffuse + irradiance(vWorld, r, uInner) * environmentBrdf(f0, s.rough, saturate(dot(s.normal, v)))) / PI * s.ao;
  color += s.albedo * s.glow * uGlowScale;
  outColor = vec4(min(color, vec3(200.0)), 1.0);
}
`;

const DEPTH_ONLY = /* glsl */ `void main() {}`;

const TOP_VERTEX = /* glsl */ `
uniform vec4 uTopBounds;
out float vHeight;
void main() {
  vec4 local = vec4(position, 1.0);
  #ifdef USE_INSTANCING
  local = instanceMatrix * local;
  #endif
  vec4 world = modelMatrix * local;
  vHeight = world.y;
  gl_Position = vec4((world.xz - uTopBounds.xy) / uTopBounds.zw * 2.0 - 1.0, 1.0 - (world.y + 5.0) / 100.0, 1.0);
}`;
const TOP_FRAGMENT = 'in float vHeight; layout(location = 0) out vec4 outHeight; void main() { outHeight = vec4(vHeight, 0.0, 0.0, 1.0); }';

const PLAIN_IN_ANTIQUITY = new Set(['roof_tile', 'brick_roman', 'lead_sheet']);

export class SurfaceLibrary {
  constructor(uniforms) {
    this.uniforms = uniforms;
    this.cache = new Map();
    this.textures = new Map();
    this.white = pixel(255, 255, 255);
    this.flat = pixel(128, 230, 128);
    this.shadow = this.#depthMaterial();
    this.top = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: TOP_VERTEX, fragmentShader: TOP_FRAGMENT, uniforms, side: THREE.DoubleSide });
  }

  #depthMaterial() {
    return new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: `void main() {
      vec4 local = vec4(position, 1.0);
      #ifdef USE_INSTANCING
      local = instanceMatrix * local;
      #endif
      gl_Position = projectionMatrix * viewMatrix * modelMatrix * local;
    }`, fragmentShader: DEPTH_ONLY, side: THREE.DoubleSide, colorWrite: false });
  }

  setTextures(name, albedo, surface) {
    this.textures.set(name, { albedo, surface });
  }

  get(name, inner, tinted, zone) {
    const plain = zone === 'antiquity' && PLAIN_IN_ANTIQUITY.has(name);
    const key = `${name}|${inner}|${tinted}|${plain}`;
    if (!this.cache.has(key)) this.cache.set(key, this.#create(name, inner, tinted, plain));
    return this.cache.get(key);
  }

  #create(name, inner, tinted, plain) {
    const settings = materialSettings(name);
    const maps = this.textures.get(settings.texture ?? name);
    const own = {
      uAlbedo: { value: maps?.albedo ?? this.white },
      uSurface: { value: maps?.surface ?? this.flat },
      uDark: { value: new THREE.Vector3(...settings.dark) },
      uRough: { value: new THREE.Vector2(...settings.rough) },
      uGain: { value: new THREE.Vector3(...settings.gain) },
      uMetal: { value: settings.metal },
      uPorosity: { value: settings.porosity },
      uBump: { value: settings.bump },
      uDetailAmount: { value: settings.detail },
      uInner: { value: inner ? 1 : 0 },
    };
    const uniforms = Object.assign(Object.create(this.uniforms), own);
    const defines = { ERA_STYLE: plain ? 0 : settings.era, KIND: settings.kind };
    if (tinted) defines.TINTED = '';
    if (settings.uncut) defines.UNCUT = '';
    const base = { glslVersion: THREE.GLSL3, vertexShader: VERTEX, defines, side: THREE.DoubleSide };
    const gbuffer = new THREE.ShaderMaterial({ ...base, uniforms, fragmentShader: COMMON + SURFACE + GBUFFER });
    const forward = new THREE.ShaderMaterial({ ...base, uniforms, fragmentShader: `${COMMON}${SHADOW}${GI}${BRDF}uniform float uClipY;\n${SURFACE}${FORWARD}` });
    gbuffer.name = `${name}-gbuffer`;
    forward.name = `${name}-forward`;
    return { gbuffer, forward, shadow: this.shadow, top: this.top, name };
  }
}

function pixel(r, g, b) {
  const texture = new THREE.DataTexture(new Uint8Array([r, g, b, 255]), 1, 1);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.needsUpdate = true;
  return texture;
}
