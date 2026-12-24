import {
  Color, CustomBlending, CylinderGeometry, DataTexture, DoubleSide, Float32BufferAttribute, FloatType, GLSL3, Group,
  InstancedBufferAttribute, InstancedBufferGeometry, LinearFilter, Mesh, OneFactor, OneMinusSrcAlphaFactor, RGFormat, RedFormat, RepeatWrapping,
  ShaderMaterial, UnsignedByteType, Vector2, Vector3, Vector4, BackSide,
} from 'three';

const COUNTS = {
  low: { rain: 5000, splash: 700, snow: 6000, curtains: 2 },
  medium: { rain: 9000, splash: 1200, snow: 11000, curtains: 3 },
  high: { rain: 14000, splash: 1800, snow: 18000, curtains: 3 },
  ultra: { rain: 22000, splash: 2600, snow: 28000, curtains: 4 },
};

const TRAVEL_PERIOD = 216;
const ROTUNDA_RADIUS = 27;
const DOME_TOP = 43.5;
const OCULUS_RADIUS = 4.46;

const uniform = (value) => ({ value });
const saturate = (x) => Math.min(Math.max(x, 0), 1);
const wrap = (x) => ((x % TRAVEL_PERIOD) + TRAVEL_PERIOD) % TRAVEL_PERIOD;

function createSolidTexture(value) {
  const texture = new DataTexture(new Float32Array([value]), 1, 1, RedFormat, FloatType);
  texture.needsUpdate = true;
  return texture;
}

function stampFlakes(data, width, height) {
  for (let i = 0; i < 420; i++) {
    const cx = Math.random() * width;
    const cy = Math.random() * height;
    const radius = 0.9 + Math.random() ** 2 * 1.9;
    const strength = 0.35 + Math.random() * 0.65;
    for (let y = Math.floor(cy - 4); y <= cy + 4; y++) {
      for (let x = Math.floor(cx - 4); x <= cx + 4; x++) {
        const fall = Math.max(1 - Math.hypot(x - cx, y - cy) / radius, 0) * strength;
        const index = (((y + height) % height) * width + ((x + width) % width)) * 2 + 1;
        data[index] = Math.max(data[index], Math.min(fall * 1.6, 1) * 255);
      }
    }
  }
}

function createStreakTexture() {
  const width = 256;
  const height = 256;
  const field = new Float32Array(width * height);
  for (let i = 0; i < 1500; i++) {
    const x = Math.floor(Math.random() * width);
    const y = Math.floor(Math.random() * height);
    const length = 14 + Math.random() * 44;
    const strength = 0.25 + Math.random() ** 3 * 0.9;
    for (let k = 0; k < length; k++) {
      const s = k / length;
      field[((y + k) % height) * width + x] += strength * Math.sin(Math.PI * s) * 0.8;
    }
  }
  const data = new Uint8Array(width * height * 2);
  field.forEach((v, i) => { data[i * 2] = Math.min(v, 1) * 255; });
  stampFlakes(data, width, height);
  const texture = new DataTexture(data, width, height, RGFormat, UnsignedByteType);
  texture.wrapS = RepeatWrapping;
  texture.wrapT = RepeatWrapping;
  texture.minFilter = LinearFilter;
  texture.magFilter = LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

function createInstances(count, corners, index) {
  const geometry = new InstancedBufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(corners, 3));
  geometry.setIndex(index);
  const seeds = new Float32Array(count * 4);
  for (let i = 0; i < seeds.length; i++) seeds[i] = Math.random();
  geometry.setAttribute('seed', new InstancedBufferAttribute(seeds, 4));
  geometry.instanceCount = 0;
  geometry.userData.capacity = count;
  return geometry;
}

const QUAD = [-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0];
const QUAD_INDEX = [0, 1, 2, 0, 2, 3];

const commonVertex = `
in vec4 seed;
uniform sampler2D uExposure;
uniform vec4 uExposureBounds;
uniform vec3 uCamera;
uniform vec3 uVelocity;
uniform float uTime;
uniform float uInside;
uniform float uPixel;
const float OCULUS = ${OCULUS_RADIUS.toFixed(2)};

float surfaceHeight(vec2 xz) {
  vec2 uv = (xz - uExposureBounds.xy) / uExposureBounds.zw;
  if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) return -1000.0;
  return textureLod(uExposure, uv, 0.0).r;
}
bool isExposed(vec3 p) {
  vec2 upwind = -uVelocity.xz / max(-uVelocity.y, 0.5);
  if (p.y < surfaceHeight(p.xz) - 0.02) return false;
  return p.y + 3.0 > surfaceHeight(p.xz + upwind * 3.0) - 0.02;
}
vec3 wrapAround(vec3 p, vec3 box) { return uCamera + mod(p - uCamera + box * 0.5, box) - box * 0.5; }
vec2 insideOculus(vec2 s) { float a = s.x * 6.2831853; return vec2(cos(a), sin(a)) * sqrt(s.y) * OCULUS; }
float oculusLight(float y) {
  float d = max(43.0 - y, 0.0);
  return 0.10 + 0.80 * OCULUS * OCULUS / (OCULUS * OCULUS + d * d);
}
void hide() { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }`;

const commonFragment = `
uniform sampler2D uSceneDepth;
uniform float uCameraNear;
uniform float uCameraFar;
uniform vec2 uResolution;
uniform vec3 uSun;
uniform vec3 uSunDir;
uniform vec3 uAmbient;
in float vLight;
out vec4 outColor;
float sceneDistance() {
  float d = textureLod(uSceneDepth, gl_FragCoord.xy / uResolution, 0.0).r;
  return uCameraNear * uCameraFar / (uCameraFar - d * (uCameraFar - uCameraNear));
}
float softDepth(float viewDepth, float range) { return clamp((sceneDistance() - viewDepth) / range, 0.0, 1.0); }
float forward(float g, float c) { return (1.0 - g * g) / (12.566 * pow(1.0 + g * g - 2.0 * g * c, 1.5)); }`;

const rainVertex = `
${commonVertex}
uniform vec3 uTravel;
out vec2 vUv;
out float vAlpha;
out float vDepth;
out vec3 vDir;
out float vLight;
void main() {
  float pick = fract(seed.w * 97.0);
  float size = pick < 0.5 ? 12.0 : pick < 0.82 ? 36.0 : 108.0;
  vec3 box = vec3(size, size == 108.0 ? 72.0 : size, size);
  vec3 p;
  vec3 velocity = uVelocity;
  bool shaft = uInside > 0.5 && fract(seed.w * 53.0) < 0.38;
  if (shaft) {
    p = vec3(insideOculus(seed.xz), mod(seed.y * 54.0 + uTravel.y, 54.0) - 4.0).xzy;
    velocity.xz *= 0.06;
    size = 400.0;
  } else {
    p = wrapAround(seed.xyz * box + uTravel, box);
  }
  if (shaft ? p.y < 0.0 : !isExposed(p)) { hide(); return; }
  vLight = uInside > 0.5 && length(p.xz) < 5.2 ? oculusLight(p.y) : 1.0;
  float bead = 0.6 + 0.8 * fract(seed.w * 31.0);
  vec3 streak = velocity * 0.020 * bead;
  vec3 view = p - uCamera;
  float distance_ = length(view);
  vec3 side = normalize(cross(streak, view) + 1e-6);
  float width = 0.0011 * bead;
  float shown = max(width, uPixel * distance_ * 0.55);
  p += streak * (position.y - 0.5) + side * position.x * shown;
  vUv = vec2(position.x, position.y);
  vAlpha = pow(width / shown, 0.80) * smoothstep(0.7, 2.4, distance_) * (1.0 - smoothstep(size * 0.36, size * 0.5, distance_));
  vDir = view / max(distance_, 1e-3);
  vec4 v = viewMatrix * vec4(p, 1.0);
  vDepth = -v.z;
  gl_Position = projectionMatrix * v;
}`;

const rainFragment = `
${commonFragment}
in vec2 vUv;
in float vAlpha;
in float vDepth;
in vec3 vDir;
void main() {
  float across = 1.0 - vUv.x * vUv.x;
  float along = smoothstep(0.0, 0.35, vUv.y) * smoothstep(1.0, 0.75, vUv.y);
  float alpha = vAlpha * across * along * 0.62 * softDepth(vDepth, 0.25);
  if (alpha < 0.002) discard;
  vec3 light = uAmbient * 1.25 + uSun * (forward(0.82, dot(vDir, uSunDir)) * 0.42 + 0.012);
  outColor = vec4(light * vLight * alpha, alpha * 0.75);
}`;

const splashVertex = `
${commonVertex}
uniform float uFlat;
out vec2 vUv;
out float vAge;
out float vAlpha;
out float vDepth;
out float vSeed;
out float vLight;
float random(float a, float b) { return fract(sin(a * 127.1 + b * 311.7) * 43758.5453); }
void main() {
  float life = mix(0.24, 0.5, uFlat);
  float clock = uTime / life + seed.w * 17.0;
  float cycle = mod(floor(clock), 4096.0);
  vAge = fract(clock);
  vec2 s = vec2(random(seed.x, cycle), random(seed.y, cycle + 0.37));
  vec3 p;
  if (uInside > 0.5 && seed.z < 0.8) {
    p.xz = insideOculus(s);
  } else {
    float size = seed.z < 0.45 ? 14.0 : 34.0;
    p = wrapAround(vec3(s.x * size, 0.0, s.y * size), vec3(size));
  }
  p.y = surfaceHeight(p.xz);
  if (p.y < -900.0) p.y = -0.45;
  float distance_ = length(p - uCamera);
  if (uInside > 0.5 && p.y > 20.0) { hide(); return; }
  bool shaft = uInside > 0.5 && seed.z < 0.8;
  if (distance_ > (shaft ? 44.0 : 24.0)) { hide(); return; }
  float scale = 0.55 + 0.9 * seed.z;
  if (uFlat > 0.5) {
    p.xz += vec2(position.x, position.y * 2.0 - 1.0) * 0.075 * scale;
    p.y += 0.006;
  } else {
    vec3 right = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
    p += right * position.x * 0.050 * scale;
    p.y += position.y * 0.060 * scale;
  }
  vUv = vec2(position.x, position.y);
  vSeed = seed.x * 50.0 + cycle;
  vLight = uInside > 0.5 && length(p.xz) < 5.2 ? oculusLight(p.y) : 1.0;
  vAlpha = shaft ? 1.0 : 1.0 - smoothstep(9.0, 22.0, distance_);
  vec4 v = viewMatrix * vec4(p, 1.0);
  vDepth = -v.z;
  gl_Position = projectionMatrix * v;
}`;

const splashFragment = `
${commonFragment}
uniform float uFlat;
in vec2 vUv;
in float vAge;
in float vAlpha;
in float vDepth;
in float vSeed;
float random(float x) { return fract(sin(x * 91.7) * 4758.5453); }
void main() {
  float shape = 0.0;
  if (uFlat > 0.5) {
    vec2 q = vec2(vUv.x, vUv.y * 2.0 - 1.0);
    float r = length(q);
    float front = sqrt(vAge) * 0.9;
    shape = (smoothstep(0.10, 0.0, abs(r - front)) + 0.5 * smoothstep(0.08, 0.0, abs(r - front * 0.55))) * (1.0 - vAge) * 0.42;
  } else {
    for (int i = 0; i < 6; i++) {
      float n = vSeed + float(i) * 3.1;
      float side = (random(n) * 2.0 - 1.0) * 0.95;
      float rise = 0.45 + 0.55 * random(n + 1.7);
      vec2 drop = vec2(side * vAge, 4.0 * rise * vAge * (1.0 - vAge));
      vec2 d = (vUv - drop) * vec2(1.0, 1.25);
      shape += smoothstep(0.085, 0.02, length(d));
    }
    shape = min(shape, 1.0) * (1.0 - vAge * vAge) * 0.60;
    shape += smoothstep(0.5, 0.0, length(vUv * vec2(1.0, 2.2))) * exp(-vAge * 7.0) * 0.30;
  }
  float alpha = shape * vAlpha * clamp((sceneDistance() - vDepth) / 0.05 + 1.0, 0.0, 1.0);
  if (alpha < 0.004) discard;
  outColor = vec4((uAmbient * 1.15 + uSun * 0.05) * vLight * alpha, alpha * 0.8);
}`;

const curtainVertex = `
uniform vec3 uCamera;
uniform float uRadius;
out vec3 vWorld;
out vec2 vUv;
out float vDepth;
out float vLight;
void main() {
  vLight = 1.0;
  vUv = vec2(uv.x, position.y);
  vWorld = uCamera + vec3(position.x * uRadius, position.y * uRadius, position.z * uRadius);
  vec4 v = viewMatrix * vec4(vWorld, 1.0);
  vDepth = -v.z;
  gl_Position = projectionMatrix * v;
}`;

const curtainFragment = `
${commonFragment}
uniform sampler2D uStreaks;
uniform sampler2D uExposure;
uniform vec4 uExposureBounds;
uniform vec3 uCamera;
uniform vec3 uVelocity;
uniform float uTime;
uniform float uRadius;
uniform float uSnow;
uniform float uStrength;
in vec3 vWorld;
in vec2 vUv;
in float vDepth;
void main() {
  vec2 xz = (vWorld.xz - uExposureBounds.xy) / uExposureBounds.zw;
  bool mapped = all(greaterThan(xz, vec2(0.0))) && all(lessThan(xz, vec2(1.0)));
  if (mapped && vWorld.y < textureLod(uExposure, xz, 0.0).r) discard;
  vec3 dir = normalize(vWorld - uCamera);
  vec2 tangent = normalize(vec2(-dir.z, dir.x));
  float lean = dot(uVelocity.xz, tangent) / uVelocity.y;
  float repeat = floor(uRadius * 0.55);
  float fall = -uVelocity.y / uRadius;
  vec2 a = vec2(vUv.x * repeat - lean * vUv.y * repeat / 6.2831853, vUv.y * uRadius * 0.10 + uTime * fall * uRadius * 0.10);
  vec2 b = vec2(a.x * 1.7 + 0.37, a.y * 0.73 + 0.5);
  float streaks = textureLod(uStreaks, a, 0.0).r * 0.6 + textureLod(uStreaks, b, 0.0).r * 0.5;
  if (uSnow > 0.5) {
    float scale = uRadius * 0.10;
    float sway = 0.03 * sin(uTime * 0.9 + vUv.y * 3.0);
    vec2 s = vec2(vUv.x * repeat + sway + uTime * length(uVelocity.xz) * 0.035, vUv.y * scale + uTime * fall * scale);
    streaks = textureLod(uStreaks, s, 0.0).g + 0.8 * textureLod(uStreaks, s * vec2(1.7, 1.31) + vec2(0.31 - sway, 0.47), 0.0).g;
    streaks *= 3.6;
  }
  float gust = 0.65 + 0.35 * sin(vUv.x * 25.13 + uTime * 0.7) * sin(vUv.x * 43.98 - uTime * 0.43);
  float fade = 1.0 - smoothstep(0.75, 1.5, abs(vUv.y));
  float alpha = (streaks * 0.24 + 0.022) * gust * fade * uStrength * softDepth(vDepth, uRadius * 0.12);
  if (alpha < 0.002) discard;
  vec3 light = uAmbient * 1.05 + uSun * (forward(0.75, dot(dir, uSunDir)) * 0.30 + 0.01);
  outColor = vec4(light * vLight * alpha, alpha * 0.85);
}`;

const snowVertex = `
${commonVertex}
uniform vec3 uTravel;
out vec2 vUv;
out float vAlpha;
out float vDepth;
out vec3 vDir;
out float vSoft;
out float vSpin;
out float vLight;
void main() {
  float pick = fract(seed.w * 97.0);
  float size = pick < 0.24 ? 9.0 : pick < 0.58 ? 24.0 : 54.0;
  vec3 box = vec3(size);
  float a = seed.x * 6.2831853;
  float b = seed.z * 6.2831853;
  vec3 drift = vec3(sin(uTime * (0.7 + seed.y) + a) + 0.5 * sin(uTime * 1.9 + b), 0.4 * sin(uTime * 1.3 + b), cos(uTime * (0.6 + seed.x) + b) + 0.5 * sin(uTime * 2.3 + a)) * (0.10 + 0.16 * seed.y);
  vec3 p;
  bool shaft = uInside > 0.5 && fract(seed.w * 53.0) < 0.55;
  if (shaft) {
    size = 400.0;
    float y = mod(seed.y * 54.0 + uTravel.y, 54.0) - 4.0;
    float fallen = clamp((43.0 - y) / 43.0, 0.0, 1.0);
    vec2 spread = insideOculus(seed.xz) * (1.0 + 0.7 * fallen * fallen * fract(seed.w * 29.0));
    spread += fallen * 1.5 * vec2(sin(uTime * 0.23 + y * 0.11 + a), cos(uTime * 0.19 + y * 0.09 + b));
    p = vec3(spread, y).xzy + drift * 1.6;
  } else {
    p = wrapAround(seed.xyz * box + uTravel + drift, box);
  }
  if (shaft ? p.y < 0.0 : !isExposed(p)) { hide(); return; }
  float axis = length(p.xz);
  if (!shaft && uInside > 0.5 && axis < 6.0) { hide(); return; }
  vLight = uInside > 0.5 && axis < 16.0 ? oculusLight(p.y) : 1.0;
  vec3 view = p - uCamera;
  float distance_ = length(view);
  float radius = mix(0.0034, 0.0098, seed.y * seed.y);
  float blur = 0.0035 * smoothstep(3.0, 0.4, distance_);
  float shown = max(radius + blur, uPixel * distance_ * 0.75);
  vSoft = blur / (radius + blur);
  vAlpha = pow(min((radius * radius) / (shown * shown), 1.0), 0.72) * smoothstep(0.2, 0.7, distance_) * (1.0 - smoothstep(size * 0.36, size * 0.5, distance_));
  vUv = vec2(position.x, position.y * 2.0 - 1.0);
  vSpin = a + uTime * (seed.y - 0.5) * 3.0;
  vDir = view / max(distance_, 1e-3);
  vec4 v = viewMatrix * vec4(p, 1.0);
  v.xy += vUv * shown * 1.35;
  vDepth = -v.z;
  gl_Position = projectionMatrix * v;
}`;

const snowFragment = `
${commonFragment}
in vec2 vUv;
in float vAlpha;
in float vDepth;
in vec3 vDir;
in float vSoft;
in float vSpin;
void main() {
  float r = length(vUv);
  float a = atan(vUv.y, vUv.x) + vSpin;
  float rim = 0.74 + 0.08 * sin(a * 3.0) * (1.0 - vSoft) + 0.05 * sin(a * 7.0 + 1.3) * (1.0 - vSoft);
  float disc = smoothstep(rim + 0.24, rim - mix(0.45, 0.10, vSoft), r);
  float alpha = disc * vAlpha * 0.94 * softDepth(vDepth, 0.15);
  if (alpha < 0.004) discard;
  vec3 light = uAmbient * 1.18 + uSun * (forward(0.55, dot(vDir, uSunDir)) * 0.9 + 0.09);
  outColor = vec4(light * vLight * alpha, alpha);
}`;

function createMaterial(vertexShader, fragmentShader, uniforms, side = DoubleSide) {
  return new ShaderMaterial({
    glslVersion: GLSL3,
    vertexShader,
    fragmentShader,
    uniforms,
    side,
    transparent: true,
    depthTest: false,
    depthWrite: false,
    blending: CustomBlending,
    blendSrc: OneFactor,
    blendDst: OneMinusSrcAlphaFactor,
    blendSrcAlpha: OneFactor,
    blendDstAlpha: OneMinusSrcAlphaFactor,
  });
}

export class Precipitation {
  constructor({ exposureTexture = null, exposureBounds = null, quality = 'high' } = {}) {
    this.counts = COUNTS[quality] ?? COUNTS.high;
    this.rainTravel = new Vector3();
    this.snowTravel = new Vector3();
    this.clock = 0;
    this.farDepth = createSolidTexture(1);
    this.openSky = createSolidTexture(-1000);
    this.streaks = createStreakTexture();
    this.uniforms = {
      uSceneDepth: uniform(this.farDepth),
      uCameraNear: uniform(0.1),
      uCameraFar: uniform(1000),
      uResolution: uniform(new Vector2(1920, 1080)),
      uExposure: uniform(exposureTexture ?? this.openSky),
      uExposureBounds: uniform(exposureBounds ?? new Vector4(-1, -1, 2, 2)),
      uCamera: uniform(new Vector3()),
      uTime: uniform(0),
      uInside: uniform(0),
      uPixel: uniform(0.001),
      uSun: uniform(new Color()),
      uSunDir: uniform(new Vector3(0, 1, 0)),
      uAmbient: uniform(new Color(0.5, 0.5, 0.5)),
      uStreaks: uniform(this.streaks),
    };
    this.rainVelocity = uniform(new Vector3(0, -9, 0));
    this.snowVelocity = uniform(new Vector3(0, -1.1, 0));
    this.group = new Group();
    this.group.name = 'Precipitation';
    this.createRain();
    this.createSplashes();
    this.createCurtains();
    this.createSnow();
  }

  add(geometry, material, order) {
    const mesh = new Mesh(geometry, material);
    mesh.frustumCulled = false;
    mesh.renderOrder = order;
    mesh.visible = false;
    this.group.add(mesh);
    return mesh;
  }

  createRain() {
    const uniforms = { ...this.uniforms, uVelocity: this.rainVelocity, uTravel: uniform(this.rainTravel) };
    this.rain = this.add(createInstances(this.counts.rain, QUAD, QUAD_INDEX), createMaterial(rainVertex, rainFragment, uniforms), 30);
  }

  createSplashes() {
    const uniforms = (flat) => ({ ...this.uniforms, uVelocity: this.rainVelocity, uFlat: uniform(flat) });
    this.splashes = this.add(createInstances(this.counts.splash, QUAD, QUAD_INDEX), createMaterial(splashVertex, splashFragment, uniforms(0)), 25);
    this.ripples = this.add(createInstances(this.counts.splash, QUAD, QUAD_INDEX), createMaterial(splashVertex, splashFragment, uniforms(1)), 24);
  }

  createCurtains() {
    const geometry = new CylinderGeometry(1, 1, 3, 48, 1, true);
    this.curtains = [150, 75, 38, 24].slice(0, this.counts.curtains).map((radius, i) => {
      const uniforms = { ...this.uniforms, uVelocity: this.rainVelocity, uRadius: uniform(radius), uSnow: uniform(0), uStrength: uniform(0) };
      return this.add(geometry, createMaterial(curtainVertex, curtainFragment, uniforms, BackSide), 10 + i);
    });
    this.flurries = [70, 36, 21].slice(0, this.counts.curtains).map((radius, i) => {
      const uniforms = { ...this.uniforms, uVelocity: this.snowVelocity, uRadius: uniform(radius), uSnow: uniform(1), uStrength: uniform(0) };
      return this.add(geometry, createMaterial(curtainVertex, curtainFragment, uniforms, BackSide), 10 + i);
    });
  }

  createSnow() {
    const uniforms = { ...this.uniforms, uVelocity: this.snowVelocity, uTravel: uniform(this.snowTravel) };
    this.snow = this.add(createInstances(this.counts.snow, QUAD, QUAD_INDEX), createMaterial(snowVertex, snowFragment, uniforms), 30);
  }

  update(dt, env, camera, light) {
    const { uniforms } = this;
    const { weather } = env;
    this.clock = (this.clock + dt) % 3600;
    uniforms.uTime.value = this.clock;
    uniforms.uCamera.value.setFromMatrixPosition(camera.matrixWorld);
    uniforms.uPixel.value = 2 / (camera.projectionMatrix.elements[5] * uniforms.uResolution.value.y);
    this.updateLight(light, env);
    this.updateWind(dt, weather);
    const eye = uniforms.uCamera.value;
    const inside = Math.hypot(eye.x, eye.z) < ROTUNDA_RADIUS && eye.y < DOME_TOP;
    uniforms.uInside.value = inside ? 1 : 0;
    this.showInstances(this.rain, weather.rain ** 0.8);
    this.showInstances(this.splashes, weather.rain ** 0.7);
    this.showInstances(this.ripples, weather.rain ** 0.7);
    this.showInstances(this.snow, weather.snow ** 0.8);
    for (const curtain of this.curtains) {
      curtain.visible = weather.rain > 0.02;
      curtain.material.uniforms.uStrength.value = weather.rain ** 1.3 * (inside ? 0.3 : 0.8);
    }
    for (const flurry of this.flurries) {
      flurry.visible = weather.snow > 0.02 && !inside;
      flurry.material.uniforms.uStrength.value = weather.snow;
    }
  }

  updateLight(light, env) {
    if (!light) return;
    const { uniforms } = this;
    if (light.sunColor) uniforms.uSun.value.copy(light.sunColor);
    uniforms.uSunDir.value.copy(light.sunDir ?? env.sunDir);
    if (light.ambient) uniforms.uAmbient.value.copy(light.ambient);
  }

  updateWind(dt, weather) {
    const x = Math.sin(weather.windDir);
    const z = Math.cos(weather.windDir);
    const gust = 1 + 0.25 * Math.sin(this.clock * 0.61) + 0.15 * Math.sin(this.clock * 1.37 + 1);
    const rainWind = weather.wind * 5.5 * gust;
    const snowWind = (0.15 + weather.wind * 4.5) * gust;
    this.rainVelocity.value.set(x * rainWind, -8.8, z * rainWind);
    this.snowVelocity.value.set(x * snowWind, -1.15, z * snowWind);
    for (const [travel, velocity] of [[this.rainTravel, this.rainVelocity.value], [this.snowTravel, this.snowVelocity.value]]) {
      travel.addScaledVector(velocity, dt);
      travel.set(wrap(travel.x), wrap(travel.y), wrap(travel.z));
    }
  }

  showInstances(mesh, level) {
    const amount = saturate(level);
    mesh.visible = amount > 0.01;
    mesh.geometry.instanceCount = Math.floor(mesh.geometry.userData.capacity * amount);
  }

  dispose() {
    for (const mesh of this.group.children) {
      mesh.geometry.dispose();
      mesh.material.dispose();
    }
    this.farDepth.dispose();
    this.openSky.dispose();
    this.streaks.dispose();
  }
}
