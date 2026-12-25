import * as THREE from 'three';
import { Archive } from './engine/archive.js';
import { SurfaceLibrary } from './engine/surface.js';
import { Model } from './engine/model.js';
import { Pipeline, QUALITY } from './engine/pipeline.js';
import { GlobalIllumination } from './engine/gi.js';
import { Weather } from './engine/weather.js';
import { Controls, CollisionField, Terrain } from './engine/controls.js';
import { App } from './engine/app.js';
import { Director, ERA_ZONES } from './engine/director.js';
import { loadTextures, detailTexture, renderTopMap } from './engine/textures.js';
import { Fountain } from './engine/fountain.js';
import { SkySystem, Precipitation, Birds } from './sky/index.js';
import { createUI } from './ui/index.js';
import { createOverlays } from './ui/overlays.js';
import { createAudio } from './audio/index.js';

const TOP_BOUNDS = new THREE.Vector4(-62, -66, 124, 196);
const SURROUNDINGS = {
  landscape: (name) => ({ Ground: 'ground', Tiber: 'ground', grass_tuft: 'grass' })[name] ?? 'landscape',
  piazza: () => 'piazza',
  antiquity: (name) => (name === 'PedimentEagle' ? 'antiquity' : 'forecourt'),
};

async function breathe() {
  await new Promise((resolve) => setTimeout(resolve, 0));
}

function chooseQuality(renderer) {
  const wanted = new URLSearchParams(location.search).get('quality');
  if (wanted in QUALITY) return wanted;
  const gl = renderer.getContext();
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  const name = info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : '';
  if (/SwiftShader|Basic Render|llvmpipe/i.test(name)) return 'low';
  if (/RTX (30[6-9]0|[4-9]0[6-9]0)|RX (6[89]|7[7-9]|90)\d0|Apple M\d (Max|Ultra)/i.test(name)) return 'ultra';
  if (/RTX|RX (6|7|9)\d{3}|Arc|Apple M\d Pro/i.test(name)) return 'high';
  if (/Intel|Iris|UHD|Adreno|Mali|Apple/i.test(name)) return matchMedia('(pointer: coarse)').matches ? 'low' : 'medium';
  return 'medium';
}

async function start() {
  const canvas = document.getElementById('scene');
  const app = new App();
  window.app = app;
  const ui = createUI(app, document.getElementById('interface'));
  const progress = (fraction, label) => {
    ui.setLoading(fraction, label);
    app.emit('loading', fraction, label);
  };
  progress(0.02, '展開模型');
  await breathe();

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, stencil: false, powerPreference: 'high-performance' });
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.info.autoReset = false;
  const quality = chooseQuality(renderer);
  const archive = new Archive();

  const uniforms = Object.create(null);
  Object.assign(uniforms, {
    uTime: { value: 0 }, uResolution: { value: new THREE.Vector2(1, 1) },
    uLightDir: { value: new THREE.Vector3(0, 1, 0) }, uLightColor: { value: new THREE.Color() },
    uSkyLobe: { value: Array.from({ length: 6 }, () => new THREE.Color()) },
    uDetail: { value: detailTexture() }, uTopMap: { value: null }, uTopBounds: { value: TOP_BOUNDS },
    uWet: { value: 0 }, uPuddle: { value: 0 }, uRain: { value: 0 }, uSnow: { value: 0 },
    uEraLevel: { value: 0 }, uSection: { value: new THREE.Vector4(0, 0, 0, 1000) }, uLampGlow: { value: 0 }, uLensGlow: { value: 0 }, uGlowScale: { value: 7 }, uLightPass: { value: 1 }, uBounce: { value: new THREE.Color() },
  });

  const library = new SurfaceLibrary(uniforms, await archive.json('materials.json'));
  await Model.ready();
  const [modelBytes, manifest] = await Promise.all([archive.bytes('pantheon.bin'), archive.json('pantheon.json')]);
  progress(0.16, '解碼貼圖');
  await loadTextures(archive, library, renderer, QUALITY[quality].textures, (f) => progress(0.16 + 0.32 * f, '解碼貼圖'));

  progress(0.5, '組合石材');
  await breathe();
  const scene = new THREE.Scene();
  scene.matrixWorldAutoUpdate = false;
  const model = new Model(library);
  app.credits = await archive.json('credits.json');
  scene.add(model.group);
  model.add(modelBytes, manifest);
  model.addSlab('cobble_sampietrini', { x0: -31, x1: 31, z0: -33, z1: 53, y: -0.54, tile: 2.4 });
  for (const [part, zoneOf] of Object.entries(SURROUNDINGS)) model.add(await archive.bytes(`${part}.bin`), await archive.json(`${part}.json`), zoneOf);

  progress(0.66, '讀取光照資料');
  await breathe();
  const gi = new GlobalIllumination(await archive.bytes('light.bin'), await archive.json('light.json'), uniforms);
  const collisionMeta = await archive.json('collision.json');
  const collisions = { today: new CollisionField(await archive.bytes('collision.bin'), collisionMeta), antiquity: new CollisionField(await archive.bytes('collision-antiquity.bin'), collisionMeta) };

  progress(0.76, '生成天空');
  await breathe();
  const sky = new SkySystem(renderer, { quality });
  await sky.ready;
  const topMaps = { today: renderTopMap(renderer, scene, model, TOP_BOUNDS, ERA_ZONES.antiquity), antiquity: renderTopMap(renderer, scene, model, TOP_BOUNDS, ERA_ZONES.today) };
  uniforms.uTopMap.value = topMaps.today;
  const pipeline = new Pipeline(renderer, scene, model, uniforms, sky, quality);
  const camera = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, 0.15, 7000);
  const controls = new Controls(camera, canvas, app.state, collisions.today, new Terrain(await archive.json('terrain.json')));
  app.attach({ controls, camera, canvas, pipeline });
  app.qualityName = quality;

  const rain = new Precipitation({ exposureTexture: uniforms.uTopMap.value, exposureBounds: TOP_BOUNDS, quality });
  const birds = new Birds();
  const fountain = new Fountain(await archive.json('spots.json'), uniforms);
  pipeline.effects.add(rain.group);
  pipeline.transparent.add(birds.group, fountain.group);
  const overlays = createOverlays(THREE, app);
  pipeline.overlay.add(overlays.group);
  const audio = createAudio(app);

  const director = new Director({ app, renderer, scene, model, pipeline, uniforms, gi, sky, weather: new Weather(app.state.weather), rain, birds, fountain, overlays, audio, ui, controls, camera, collisions, topMaps });
  window.director = director;
  progress(0.86, '編譯著色器');
  await breathe();
  await director.prepare();
  progress(1, '完成');
  console.info('ready after', Math.round(performance.now()), 'ms');
  app.emit('ready');
  director.run();
}

start().catch((error) => {
  console.error(error);
  window.__failed = true;
  document.body.insertAdjacentHTML('beforeend', `<p class="fatal">無法啟動場景: ${error.message}</p>`);
});
