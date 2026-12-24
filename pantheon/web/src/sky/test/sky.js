import * as THREE from 'three';
import { SkySystem, Precipitation, Birds } from '../index.js';
import { createTriangle } from '../FullscreenPass.js';

const WEATHER = {
  clear: { cloudCover: 0.16, cloudDensity: 0.45, cloudType: 0.9, haze: 0.18, fog: 0, rain: 0, snow: 0, storm: 0, wind: 0.2, windDir: 0.7 },
  fair: { cloudCover: 0.46, cloudDensity: 0.62, cloudType: 1, haze: 0.22, fog: 0, rain: 0, snow: 0, storm: 0, wind: 0.35, windDir: 0.7 },
  overcast: { cloudCover: 0.97, cloudDensity: 0.7, cloudType: 0.25, haze: 0.4, fog: 0.03, rain: 0, snow: 0, storm: 0, wind: 0.35, windDir: 0.7 },
  rain: { cloudCover: 1, cloudDensity: 0.85, cloudType: 0.3, haze: 0.6, fog: 0.1, rain: 0.65, snow: 0, storm: 0, wind: 0.45, windDir: 0.7 },
  storm: { cloudCover: 1, cloudDensity: 1, cloudType: 0.8, haze: 0.6, fog: 0.08, rain: 1, snow: 0, storm: 1, wind: 0.95, windDir: 0.7 },
  fog: { cloudCover: 0.8, cloudDensity: 0.4, cloudType: 0.1, haze: 0.9, fog: 1, rain: 0, snow: 0, storm: 0, wind: 0.08, windDir: 0.7 },
  snow: { cloudCover: 1, cloudDensity: 0.6, cloudType: 0.15, haze: 0.6, fog: 0.16, rain: 0, snow: 0.8, storm: 0, wind: 0.25, windDir: 0.7 },
};

const LATITUDE = 41.9 * Math.PI / 180;
const params = new URLSearchParams(location.search);
const quality = params.get('quality') ?? window.__quality ?? 'high';
const state = {
  hour: 16, day: 172, weather: 'fair', override: {}, azimuth: 250, pitch: 14, fov: 62, position: [0, 1.7, 110],
  moonPhase: 0.97, moonAzimuth: 150, moonElevation: 35, exposure: 0, freeze: false, bloom: 1,
};

const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.NoToneMapping;
document.body.append(renderer.domElement);
const gl = renderer.getContext();
const timer = gl.getExtension('EXT_disjoint_timer_query_webgl2');

const startedAt = performance.now();
const sky = new SkySystem(renderer, { quality });
window.__sky = sky;
const constructed = performance.now();
sky.ready.then(() => console.log(`constructor ${(constructed - startedAt).toFixed(0)} ms, clouds ready ${(performance.now() - startedAt).toFixed(0)} ms`));

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(state.fov, innerWidth / innerHeight, 0.1, 4000);
const depthTexture = new THREE.DepthTexture(innerWidth, innerHeight, THREE.FloatType);
const hdr = new THREE.WebGLRenderTarget(innerWidth, innerHeight, { type: THREE.HalfFloatType, depthTexture });
const composed = new THREE.WebGLRenderTarget(innerWidth, innerHeight, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });

const lit = {
  ...sky.uniforms,
  uSun: { value: new THREE.Color() }, uSunDir: { value: new THREE.Vector3() },
  uMoon: { value: new THREE.Color() }, uMoonDir: { value: new THREE.Vector3() },
  uLobes: { value: sky.lobes }, uFogAmount: { value: 0 }, uFlashLight: { value: 0 },
};

function createStone(albedo, wet = 0) {
  return new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3,
    uniforms: { ...lit, uAlbedo: { value: new THREE.Color(...albedo) }, uWet: { value: wet } },
    side: THREE.DoubleSide,
    vertexShader: `out vec3 vP; out vec3 vN; void main() { vP = (modelMatrix * vec4(position, 1.0)).xyz; vN = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }`,
    fragmentShader: `
in vec3 vP; in vec3 vN; out vec4 c;
uniform vec3 uSun, uSunDir, uMoon, uMoonDir, uAlbedo; uniform vec3 uLobes[6]; uniform float uFogAmount, uWet, uFlashLight;
${sky.glsl}
void main() {
  vec3 n = normalize(vN) * (gl_FrontFacing ? 1.0 : -1.0);
  vec3 n2 = n * n;
  vec3 a = n2.x * uLobes[n.x > 0.0 ? 0 : 1] + n2.y * uLobes[n.y > 0.0 ? 2 : 3] + n2.z * uLobes[n.z > 0.0 ? 4 : 5];
  bool inside = length(vP.xz) < 21.6 && vP.y < 43.0;
  float grid = smoothstep(0.02, 0.0, min(abs(fract(vP.x * 0.5) - 0.5), abs(fract(vP.z * 0.5) - 0.5))) * 0.25 * step(0.9, abs(n.y));
  float s = inside ? 0.0 : cloudShadow(vP);
  vec3 e = (uSun * max(dot(n, uSunDir), 0.0) + uMoon * max(dot(n, uMoonDir), 0.0)) * s / 3.14159 + a * (inside ? 0.05 : 1.0) + uFlashLight * vec3(0.6, 0.7, 1.0) * 0.12;
  vec3 color = uAlbedo * (1.0 - grid) * e;
  vec3 v = normalize(vP - cameraPosition);
  if (uWet > 0.0) color = mix(color * 0.6, sampleSkyLod(reflect(v, n), 1.0), 0.04 + 0.6 * pow(1.0 - abs(dot(v, n)), 5.0));
  float d = length(vP - cameraPosition);
  color = mix(sampleSkyLod(normalize(vec3(v.x, max(v.y, 0.01), v.z)), 3.0), color, exp(-d * uFogAmount));
  c = vec4(color, 1.0);
}`,
  });
}

function buildScene() {
  const stone = createStone([0.42, 0.36, 0.29]);
  const add = (geometry, material, x, y, z) => {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.set(x, y, z);
    scene.add(mesh);
    return mesh;
  };
  add(new THREE.CylinderGeometry(27.9, 27.9, 31.4, 96, 1, true), stone, 0, 15.25, 0);
  add(new THREE.CylinderGeometry(21.7, 21.7, 22.2, 96, 1, true), stone, 0, 10.6, 0);
  const oculus = Math.asin(4.46 / 25.66);
  add(new THREE.SphereGeometry(25.66, 96, 32, 0, Math.PI * 2, oculus, 0.85), stone, 0, 19.2, 0);
  add(new THREE.RingGeometry(16, 28, 96).rotateX(-Math.PI / 2), stone, 0, 31, 0);
  add(new THREE.BoxGeometry(34, 24, 12), stone, 0, 11.5, 33);
  add(new THREE.BoxGeometry(36, 4, 18), stone, 0, 16, 45);
  for (let i = 0; i < 8; i++) add(new THREE.CylinderGeometry(0.7, 0.75, 14, 24), stone, -15.4 + i * 4.4, 7, 48);
  add(new THREE.PlaneGeometry(8000, 8000).rotateX(-Math.PI / 2), createStone([0.16, 0.155, 0.15], 1), 0, -0.45, 0);
  const plaster = createStone([0.5, 0.36, 0.24]);
  const random = (i) => Math.abs(Math.sin(i * 91.7) * 4758.5453) % 1;
  for (let i = 0; i < 260; i++) {
    const a = random(i) * Math.PI * 2;
    const r = 75 + random(i + 0.3) ** 1.4 * 700;
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r + 20;
    if (Math.abs(x) < 26 && z > 30 && z < 135) continue;
    const h = 11 + random(i + 0.6) * 12;
    add(new THREE.BoxGeometry(14 + random(i + 0.1) * 22, h, 14 + random(i + 0.2) * 22), plaster, x, h / 2 - 0.45, z);
  }
}

function createExposure() {
  const size = 512;
  const bounds = new THREE.Vector4(-64, -64, 128, 128);
  const data = new Float32Array(size * size);
  for (let j = 0; j < size; j++) {
    for (let i = 0; i < size; i++) {
      const x = bounds.x + (i + 0.5) / size * bounds.z;
      const z = bounds.y + (j + 0.5) / size * bounds.w;
      const r = Math.hypot(x, z);
      let h = -0.45;
      if (Math.abs(x) < 17 && z > 27 && z < 39) h = 23.5;
      if (Math.abs(x) < 18 && z >= 36 && z < 54) h = 18;
      if (r < 27.9) h = 31;
      if (r < 21) h = 19.2 + Math.sqrt(Math.max(25.66 ** 2 - r * r, 0));
      if (r < 4.46) h = 0;
      data[j * size + i] = h;
    }
  }
  const texture = new THREE.DataTexture(data, size, size, THREE.RedFormat, THREE.FloatType);
  texture.needsUpdate = true;
  return { texture, bounds };
}

buildScene();
const exposure = createExposure();
const precipitation = new Precipitation({ exposureTexture: exposure.texture, exposureBounds: exposure.bounds, quality });
precipitation.uniforms.uSceneDepth.value = depthTexture;
const birds = new Birds();
scene.add(sky.background, birds.group);
const rainScene = new THREE.Scene();
rainScene.add(precipitation.group);

const post = new THREE.Mesh(createTriangle(), new THREE.ShaderMaterial({
  glslVersion: THREE.GLSL3,
  uniforms: { uHdr: { value: composed.texture }, uExposure: { value: 1 }, uBloom: { value: 1 } },
  vertexShader: 'out vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: `
in vec2 vUv; out vec4 c; uniform sampler2D uHdr; uniform float uExposure, uBloom;
const mat3 IN = mat3(0.856627153315983, 0.137318972929847, 0.11189821299995, 0.0951212405381588, 0.761241990602591, 0.0767994186031903, 0.0482516061458583, 0.101439036467562, 0.811302368396859);
const mat3 OUT = mat3(1.1271005818144368, -0.1413297634984383, -0.14132976349843826, -0.11060664309660323, 1.157823702216272, -0.11060664309660294, -0.016493938717834573, -0.016493938717834257, 1.2519364065950405);
const mat3 TO_2020 = mat3(0.6274, 0.0691, 0.0164, 0.3293, 0.9195, 0.0880, 0.0433, 0.0113, 0.8956);
const mat3 FROM_2020 = mat3(1.6605, -0.1246, -0.0182, -0.5876, 1.1329, -0.1006, -0.0728, -0.0083, 1.1187);
vec3 curve(vec3 x) { vec3 x2 = x * x; vec3 x4 = x2 * x2; return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232; }
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec3 color = textureLod(uHdr, vUv, 0.0).rgb;
  vec3 bloom = vec3(0.0);
  for (int i = 2; i < 8; i++) bloom += textureLod(uHdr, vUv, float(i)).rgb;
  color = mix(color, bloom / 6.0, 0.05 * uBloom) * uExposure;
  color = IN * (TO_2020 * color);
  color = clamp((log2(max(color, 1e-10)) + 12.47393) / 16.5, 0.0, 1.0);
  color = OUT * curve(color);
  color = FROM_2020 * pow(max(color, 0.0), vec3(2.2));
  color = clamp(color, 0.0, 1.0);
  color = mix(color * 12.92, 1.055 * pow(color, vec3(0.41666)) - 0.055, step(0.0031308, color));
  c = vec4(color + (hash(gl_FragCoord.xy) - 0.5) / 255.0, 1.0);
}`,
}));
post.frustumCulled = false;
const copy = new THREE.Mesh(createTriangle(), new THREE.ShaderMaterial({
  glslVersion: THREE.GLSL3, uniforms: { uHdr: { value: hdr.texture } }, depthTest: false, depthWrite: false,
  vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: 'out vec4 c; uniform sampler2D uHdr; void main() { c = texelFetch(uHdr, ivec2(gl_FragCoord.xy), 0); }',
}));
copy.frustumCulled = false;
const flat = new THREE.Camera();

const env = {
  time: 100, sunDir: new THREE.Vector3(0, 1, 0), moonDir: new THREE.Vector3(0, -1, 0), moonPhase: 0.97, siderealAngle: 0, latitude: LATITUDE, northOffset: 0,
  weather: { ...WEATHER.fair },
};

const compass = (azimuth, elevation, out) => {
  const a = azimuth * Math.PI / 180;
  const e = elevation * Math.PI / 180;
  return out.set(-Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e));
};

function updateEnv(dt) {
  const declination = -0.4093 * Math.cos(2 * Math.PI * (state.day + 10) / 365);
  const hourAngle = (state.hour - 12) / 12 * Math.PI;
  env.sunDir.set(
    Math.cos(declination) * Math.sin(hourAngle),
    Math.sin(LATITUDE) * Math.sin(declination) + Math.cos(LATITUDE) * Math.cos(declination) * Math.cos(hourAngle),
    Math.cos(LATITUDE) * Math.sin(declination) - Math.sin(LATITUDE) * Math.cos(declination) * Math.cos(hourAngle),
  ).normalize();
  compass(state.moonAzimuth, state.moonElevation, env.moonDir);
  env.moonPhase = state.moonPhase;
  env.siderealAngle = hourAngle + 2 * Math.PI * (state.day - 80) / 365.25;
  env.time += dt;
  Object.assign(env.weather, WEATHER[state.weather], state.override);
}

const queries = new Map();
const timings = {};
function measure(name, work) {
  if (!timer) return work();
  const list = queries.get(name) ?? queries.set(name, []).get(name);
  const query = gl.createQuery();
  gl.beginQuery(timer.TIME_ELAPSED_EXT, query);
  work();
  gl.endQuery(timer.TIME_ELAPSED_EXT);
  list.push(query);
  while (list.length && gl.getQueryParameter(list[0], gl.QUERY_RESULT_AVAILABLE)) {
    const done = list.shift();
    const ms = gl.getQueryParameter(done, gl.QUERY_RESULT) / 1e6;
    timings[name] = timings[name] === undefined ? ms : timings[name] * 0.95 + ms * 0.05;
    gl.deleteQuery(done);
  }
}

let previous = performance.now();
let frames = 0;
let exposureNow = 1;
const viewDir = new THREE.Vector3();
const lookTarget = new THREE.Vector3();

function meterScene() {
  const lum = (c) => c.r * 0.21 + c.g * 0.72 + c.b * 0.07;
  const key = (lum(sky.lobes[0]) + lum(sky.lobes[1]) + lum(sky.lobes[4]) + lum(sky.lobes[5]) + lum(sky.lobes[2])) / 5;
  return 0.24 / Math.max(key, 0.0011) ** 0.80;
}

function frame() {
  const now = performance.now();
  const dt = state.freeze ? 0 : Math.min((now - previous) / 1000, 0.1);
  previous = now;
  updateEnv(dt);
  camera.fov = state.fov;
  camera.position.set(...state.position);
  compass(state.azimuth, state.pitch, viewDir);
  if (Math.abs(state.pitch) > 88) camera.up.set(0, 0, 1); else camera.up.set(0, 1, 0);
  camera.lookAt(lookTarget.copy(camera.position).add(viewDir));
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();

  measure('update', () => sky.update(dt, env, camera));
  birds.update(dt, env, camera);
  lit.uSun.value.copy(sky.sunColor);
  lit.uMoon.value.copy(sky.moonColor);
  lit.uSunDir.value.copy(env.sunDir);
  lit.uMoonDir.value.copy(env.moonDir);
  lit.uFogAmount.value = 0.00006 + env.weather.haze * 0.0006 + env.weather.fog ** 1.5 * 0.02;
  lit.uFlashLight.value = sky.flash;

  renderer.setRenderTarget(hdr);
  renderer.setClearColor(0xff00ff, 1);
  measure('scene', () => renderer.render(scene, camera));
  renderer.setRenderTarget(composed);
  renderer.autoClear = false;
  renderer.render(copy, flat);
  const { uniforms } = precipitation;
  uniforms.uCameraNear.value = camera.near;
  uniforms.uCameraFar.value = camera.far;
  uniforms.uResolution.value.set(hdr.width, hdr.height);
  const inside = Math.hypot(camera.position.x, camera.position.z) < 21.7 && camera.position.y < 43;
  const ambient = sky.lobes[2].clone().add(sky.lobes[4]).add(sky.lobes[5]).multiplyScalar(inside ? 0.12 : 0.36);
  precipitation.update(dt, env, camera, { sunColor: sky.sunColor.clone().multiplyScalar(sky.sunCloudTransmission), sunDir: env.sunDir, ambient, exposureScale: exposureNow });
  measure('precipitation', () => renderer.render(rainScene, camera));
  renderer.autoClear = true;
  renderer.setRenderTarget(null);
  const target = (state.exposure || meterScene()) * (inside && !state.exposure ? 3 : 1);
  exposureNow = frames < 30 ? target : exposureNow + (target - exposureNow) * 0.15;
  post.material.uniforms.uExposure.value = exposureNow;
  post.material.uniforms.uBloom.value = state.bloom;
  renderer.render(post, flat);
  frames++;
  if (sky.isReady && frames > 40) window.__ready = true;
  requestAnimationFrame(frame);
}

window.t = {
  sky, env, state, WEATHER, birds, precipitation, renderer,
  set(values) { Object.assign(state, values); },
  gpu: () => ({ ...timings, exposure: exposureNow, sunCloud: sky.sunCloudTransmission, sun: sky.sunColor.toArray(), lobes: sky.lobes.map((c) => c.toArray().map((v) => +v.toPrecision(3))) }),
  radiance: () => {
    const buffer = new Uint16Array(hdr.width * hdr.height * 4);
    renderer.readRenderTargetPixels(hdr, 0, Math.floor(hdr.height / 2), hdr.width, Math.floor(hdr.height / 2), buffer);
    const values = [];
    for (let i = 0; i < hdr.width * Math.floor(hdr.height / 2); i += 7) values.push(THREE.DataUtils.fromHalfFloat(buffer[i * 4 + 1]));
    values.sort((a, b) => a - b);
    return Object.fromEntries([0, 0.05, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99, 0.999, 1].map((q) => [q, +values[Math.min(Math.floor(q * values.length), values.length - 1)].toPrecision(3)]));
  },
  flash: (options) => sky.triggerLightning(options),
};
frame();
