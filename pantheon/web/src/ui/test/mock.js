import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import building from '../../../dist/test/ui_building.js';
import { AXIS_OFFSET, sunAt, sunTimes, skyDirection } from '../astronomy.js';

const COLOURS = {
  marble_white: '#d8d2c4', marble_pavonazzetto: '#b9aeb0', porphyry_red: '#5e2628', marble_giallo: '#b9854a', marble_green: '#33473a', ornament_cornice: '#cfc6b4', mosaic_apse: '#a8823c',
  relief_garland: '#c9c0ae', panel_attic: '#b8a58c', void_dark: '#0b0a09', bronze_patina: '#3b362c', marble_weathered: '#b5ab98', brick_roman: '#97694a', wood_beam: '#4b3524', lead_sheet: '#8d8f90',
  roof_tile: '#9d6a4e', dome_concrete: '#a59a88', granite_grey: '#8b8a88', granite_pink: '#94736a', paving_portico: '#9d9688', cobble_sampietrini: '#4a4744',
};
const HOUSES = [
  [-62, 62, 108, 122, 19], [34, 48, 61, 108, 18], [38.5, 52, -34, 54, 17], [-48, -34, 61, 108, 19], [-52, -38.5, -34, 53, 18], [-52, 14, -57, -43, 17], [19, 52, -57, -43, 17],
];
const STATE = {
  hour: 16.2, day: 171, playing: false, timeScale: 5, weather: 'fair', mode: 'fly', noclip: false, speed: 6, fov: 56, sensitivity: 1, invertY: false, era: 'today',
  section: { on: false, axis: 'x', offset: 0 }, overlays: { sphere: false, dims: false, axes: false, sunpath: false }, layers: { city: true, hotspots: true }, lights: { flood: 0.4, interior: 0.3, auto: true },
  quality: 'auto', exposure: 0, bloom: 0.4, volumetric: 1, volume: 0.6, muted: false, tour: null, pointerLocked: false, photo: false,
};

function decode(text) {
  const raw = atob(text);
  const bytes = new Uint8Array(raw.length);
  for (let k = 0; k < raw.length; k += 1) bytes[k] = raw.charCodeAt(k);
  return bytes.buffer;
}

function createScene(gltf) {
  const scene = new THREE.Scene();
  const plane = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0);
  gltf.scene.traverse((node) => {
    if (!node.isMesh) return;
    node.geometry.computeVertexNormals();
    node.castShadow = node.receiveShadow = true;
    node.material = new THREE.MeshLambertMaterial({ color: COLOURS[node.material.name] ?? '#999', side: THREE.DoubleSide, flatShading: true, clipShadows: false });
    node.material.userData.building = true;
  });
  scene.add(gltf.scene);
  const stucco = new THREE.MeshLambertMaterial({ color: '#b98f66' });
  for (const [x0, x1, z0, z1, height] of HOUSES) {
    const house = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, height, z1 - z0), stucco);
    house.position.set((x0 + x1) / 2, height / 2 - 0.45, (z0 + z1) / 2);
    house.castShadow = house.receiveShadow = true;
    scene.add(house);
  }
  const sun = new THREE.DirectionalLight('#fff1da', 3.2);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, { left: -75, right: 75, top: 75, bottom: -75, near: 1, far: 400 });
  sun.shadow.normalBias = 0.12;
  const sky = new THREE.HemisphereLight('#a8c4e6', '#8a7a66', 0.9);
  scene.add(sun, sun.target, sky);
  return { scene, sun, sky, plane, building: gltf.scene };
}

const SKY_SHADER = {
  uniforms: { uTexture: { value: null }, uDepth: { value: null }, uTop: { value: new THREE.Color() }, uLow: { value: new THREE.Color() }, uInverse: { value: new THREE.Matrix4() } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }',
  fragmentShader: `varying vec2 vUv; uniform sampler2D uTexture, uDepth; uniform vec3 uTop, uLow; uniform mat4 uInverse;
    void main(){ vec3 c = texture2D(uTexture, vUv).rgb; if (texture2D(uDepth, vUv).r > .99999) { vec4 p = uInverse * vec4(vUv * 2. - 1., 1., 1.); vec3 d = normalize(p.xyz / p.w); c = mix(uLow, uTop, pow(max(d.y, 0.), .55)); }
    c = c * 1.05 / (c * .72 + .62); gl_FragColor = vec4(pow(clamp(c, 0., 1.), vec3(1. / 2.2)), 1.); }`,
};

export async function createMock({ overlaysFactory } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: false });
  renderer.shadowMap.enabled = true;
  renderer.localClippingEnabled = true;
  renderer.setPixelRatio(devicePixelRatio);
  renderer.setSize(innerWidth, innerHeight);
  renderer.domElement.style.cssText = 'position:fixed;inset:0';
  document.body.append(renderer.domElement);
  const size = renderer.getDrawingBufferSize(new THREE.Vector2());
  const target = new THREE.WebGLRenderTarget(size.x, size.y, { samples: 4, type: THREE.HalfFloatType, depthTexture: new THREE.DepthTexture(size.x, size.y, THREE.FloatType) });
  const probe = new THREE.WebGLRenderTarget(240, 135, { type: THREE.FloatType });
  const probePixels = new Float32Array(240 * 135 * 4);
  const probeMaterial = new THREE.ShaderMaterial({ uniforms: { uDepth: { value: target.depthTexture } }, vertexShader: SKY_SHADER.vertexShader, fragmentShader: 'varying vec2 vUv; uniform sampler2D uDepth; void main(){ gl_FragColor = vec4(texture2D(uDepth, vUv).r); }', depthTest: false });
  const composite = new THREE.ShaderMaterial({ ...SKY_SHADER, depthTest: false });
  composite.uniforms.uTexture.value = target.texture;
  composite.uniforms.uDepth.value = target.depthTexture;
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), composite);
  quad.frustumCulled = false;
  const flat = new THREE.OrthographicCamera();
  const gltf = await new GLTFLoader().parseAsync(decode(building), '');
  const world = createScene(gltf);
  const camera = new THREE.PerspectiveCamera(56, innerWidth / innerHeight, 0.1, 1200);
  camera.position.set(0, 2.2, 74);

  const listeners = {};
  const emit = (name, ...values) => (listeners[name] ?? []).forEach((callback) => callback(...values));
  const state = structuredClone(STATE);
  const look = { heading: 180, pitch: 9 };
  let flight = null;
  let place = '';
  const spot = new THREE.Vector3();

  const aim = () => {
    const [h, p] = [look.heading * Math.PI / 180, look.pitch * Math.PI / 180];
    camera.lookAt(camera.position.x - Math.sin(h) * Math.cos(p), camera.position.y + Math.sin(p), camera.position.z + Math.cos(h) * Math.cos(p));
  };
  const lookToward = (from, to) => {
    const d = new THREE.Vector3().subVectors(to, from).normalize();
    return { heading: ((Math.atan2(-d.x, d.z) * 180 / Math.PI) + 360) % 360, pitch: Math.asin(d.y) * 180 / Math.PI };
  };
  const placeOf = ({ x, y, z }) => {
    const r = Math.hypot(x, z);
    if (y > 44) return r < 30 ? 'roof' : 'air';
    if (r < 21.7) return 'rotunda';
    if (r < 26 && !(Math.abs(x) < 4 && z > 0)) return 'exedra';
    if (Math.abs(x) < 4 && z > 0 && z < 29) return 'passage';
    if (Math.abs(x) < 17 && z > 28 && z < 50 && y < 15) return 'portico';
    return y > 25 ? 'air' : 'piazza';
  };

  const app = {
    state,
    set(path, value) {
      const keys = path.split('.');
      const last = keys.pop();
      keys.reduce((node, key) => node[key], state)[last] = value;
      if (path === 'fov') camera.fov = value;
      emit('change', path, value);
    },
    on: (name, callback) => { (listeners[name] ??= []).push(callback); },
    camera: { position: [0, 0, 0], get heading() { return (look.heading - AXIS_OFFSET + 360) % 360; }, get pitch() { return look.pitch; }, get fov() { return camera.fov; }, get place() { return placeOf(camera.position); } },
    get sun() { return { ...sunAt(state.day, state.hour), ...sunTimes(state.day), moonPhase: 0.73 }; },
    flyTo({ position, target: to, fov, duration, path = [] }) {
      flight?.reject(new Error('interrupted'));
      return new Promise((resolve, reject) => {
        const points = [camera.position.clone(), ...path.map((p) => new THREE.Vector3(...p)), new THREE.Vector3(...position)];
        flight = { curve: new THREE.CatmullRomCurve3(points, false, 'centripetal'), end: points.at(-1), to: new THREE.Vector3(...to), from: { ...look }, fovFrom: camera.fov, fov, duration: app.instant ? 0.001 : duration, time: 0, resolve, reject };
      });
    },
    project(point) {
      spot.set(...point);
      const distance = spot.distanceTo(camera.position);
      spot.project(camera);
      const visible = spot.z < 1 && spot.z > -1 && Math.abs(spot.x) < 1 && Math.abs(spot.y) < 1;
      const depth = visible ? probePixels[(Math.floor((spot.y + 1) / 2 * 135) * 240 + Math.floor((spot.x + 1) / 2 * 240)) * 4] : 1;
      const linear = (d) => (0.1 * 1200) / (1200 - d * (1200 - 0.1));
      return { x: (spot.x + 1) / 2 * innerWidth, y: (1 - spot.y) / 2 * innerHeight, visible, occluded: visible && linear(depth) < linear(spot.z * 0.5 + 0.5) - 1.2, distance };
    },
    input: { move: { x: 0, y: 0, z: 0 }, look(dx, dy) { look.heading += dx * 0.2; look.pitch = Math.max(-89, Math.min(89, look.pitch - dy * 0.2)); }, zoom(factor) { camera.fov = Math.max(12, Math.min(100, camera.fov * factor)); } },
    screenshot: () => console.log('screenshot'),
    lockPointer: () => renderer.domElement.requestPointerLock?.(),
    stats: { fps: 60, triangles: 4.2e6, drawCalls: 310 },
    emit, camera3: camera, look, renderer,
  };
  const overlays = overlaysFactory?.(THREE, app);
  const overlayScene = new THREE.Scene();
  if (overlays) {
    overlayScene.add(overlays.group);
    if (overlays.uniforms) {
      overlays.uniforms.uSceneDepth.value = target.depthTexture;
      overlays.uniforms.uResolution.value.copy(size);
    }
  }

  function advanceFlight(dt) {
    if (!flight) return;
    flight.time += dt;
    const t = Math.min(1, flight.time / flight.duration);
    const k = t * t * (3 - 2 * t);
    flight.curve.getPointAt(k, camera.position);
    if (t >= 1) camera.position.copy(flight.end);
    const goal = lookToward(flight.end, flight.to);
    look.heading = flight.from.heading + (((goal.heading - flight.from.heading + 540) % 360) - 180) * k;
    look.pitch = flight.from.pitch + (goal.pitch - flight.from.pitch) * k;
    camera.fov = flight.fovFrom + (flight.fov - flight.fovFrom) * k;
    state.fov = camera.fov;
    if (t < 1) return;
    const { resolve } = flight;
    flight = null;
    resolve();
  }

  function applySection() {
    const { on, axis, offset } = state.section;
    world.plane.normal.set(axis === 'x' ? -1 : 0, axis === 'y' ? -1 : 0, axis === 'z' ? -1 : 0);
    world.plane.constant = offset;
    world.building.traverse((node) => { if (node.isMesh) node.material.clippingPlanes = on ? [world.plane] : null; });
  }

  function lightScene() {
    const { azimuth, elevation } = sunAt(state.day, state.hour);
    const day = THREE.MathUtils.smoothstep(elevation, -5, 14);
    const cloudy = { clear: 0, fair: 0.15 }[state.weather] ?? 0.85;
    world.sun.position.set(...skyDirection(azimuth, Math.max(elevation, 2))).multiplyScalar(180);
    world.sun.intensity = 3.4 * day * (1 - cloudy);
    world.sun.color.set('#ff9a55').lerp(new THREE.Color('#fff3df'), THREE.MathUtils.smoothstep(elevation, 0, 30));
    world.sky.intensity = 0.06 + 1.25 * day;
    composite.uniforms.uTop.value.set('#05070d').lerp(new THREE.Color(cloudy > 0.5 ? '#6f7982' : '#2c5a9c'), day);
    composite.uniforms.uLow.value.set('#0d1220').lerp(new THREE.Color(cloudy > 0.5 ? '#a8adb0' : elevation < 14 ? '#d9a878' : '#a9c4dc'), day);
  }

  function fitScreen() {
    if (renderer.domElement.clientWidth === innerWidth && renderer.domElement.clientHeight === innerHeight) return;
    renderer.setSize(innerWidth, innerHeight);
    renderer.getDrawingBufferSize(size);
    target.setSize(size.x, size.y);
    camera.aspect = innerWidth / innerHeight;
    overlays?.uniforms?.uResolution.value.copy(size);
  }

  function frame(dt, ui) {
    fitScreen();
    if (state.playing) app.set('hour', (state.hour + (dt * state.timeScale) / 60) % 24);
    advanceFlight(dt);
    aim();
    camera.position.toArray(app.camera.position);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    if (placeOf(camera.position) !== place) {
      place = placeOf(camera.position);
      emit('place', place);
    }
    lightScene();
    applySection();
    composite.uniforms.uInverse.value.copy(camera.matrixWorld).multiply(camera.projectionMatrixInverse).premultiply(new THREE.Matrix4().makeTranslation(camera.position.clone().negate()));
    renderer.setRenderTarget(target);
    renderer.render(world.scene, camera);
    quad.material = probeMaterial;
    renderer.setRenderTarget(probe);
    renderer.render(quad, flat);
    renderer.readRenderTargetPixels(probe, 0, 0, 240, 135, probePixels);
    quad.material = composite;
    renderer.setRenderTarget(null);
    renderer.render(quad, flat);
    if (overlays) {
      overlays.update(dt, camera);
      renderer.autoClear = false;
      renderer.render(overlayScene, camera);
      renderer.autoClear = true;
    }
    ui?.update(dt);
  }

  return { app, frame, camera, renderer, overlays, target };
}
