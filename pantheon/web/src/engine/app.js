import * as THREE from 'three';
import { sunAt, moonAt, daylight, headingOf, LATITUDE } from './astro.js';
import { insideRotunda, insidePassage } from './view.js';
import { ROTUNDA_R, Z_INNER_CORNICE_TOP } from '../dims.json';

const DEFAULT_STATE = {
  hour: 17.8, day: 172, playing: false, timeScale: 6, weather: 'clear', mode: 'fly', noclip: false, speed: 9, fov: 60, sensitivity: 1, invertY: false, era: 'today',
  section: { on: false, axis: 'x', offset: 0 }, overlays: { sphere: false, dims: false, axes: false, sunpath: false }, layers: { surroundings: true, hotspots: true }, lights: { flood: 1, interior: 1, auto: true },
  quality: 'auto', exposure: 0, bloom: 0.5, volumetric: 1, volume: 0.6, muted: false, tour: null, pointerLocked: false, photo: false,
};

export class App {
  constructor() {
    this.state = structuredClone(DEFAULT_STATE);
    this.listeners = new Map();
    this.sunDir = new THREE.Vector3(0, 1, 0);
    this.moonDir = new THREE.Vector3(0, -1, 0);
    this.sun = { azimuth: 0, elevation: 0, sunrise: 6, sunset: 18, moonPhase: 0 };
    this.camera = { position: [0, 0, 0], heading: 0, pitch: 0, fov: 60, place: 'piazza' };
    this.stats = { fps: 0, triangles: 0, drawCalls: 0 };
    this.shown = { hour: this.state.hour, day: this.state.day };
  }

  on(event, callback) {
    if (!this.listeners.has(event)) this.listeners.set(event, new Set());
    this.listeners.get(event).add(callback);
    return () => this.listeners.get(event).delete(callback);
  }

  emit(event, ...values) {
    for (const callback of this.listeners.get(event) ?? []) callback(...values);
  }

  set(path, value) {
    const keys = path.split('.');
    const last = keys.pop();
    const holder = keys.reduce((node, key) => node[key], this.state);
    if (path === 'hour') value = ((value % 24) + 24) % 24;
    if (path === 'day') value = Math.min(Math.max(value, 1), 365);
    if (Object.is(holder[last], value)) return;
    holder[last] = value;
    this.emit('change', path, value);
  }

  attach({ controls, camera, canvas, pipeline }) {
    Object.assign(this, { controls, lens: camera, canvas, pipeline });
    this.input = {
      move: controls.touch,
      look: (dx, dy) => controls.look(dx, dy),
      zoom: (factor) => controls.zoom(factor),
    };
    controls.onLock = (locked) => {
      this.state.pointerLocked = locked;
      this.emit('change', 'pointerLocked', locked);
      this.emit('lock', locked);
    };
    controls.onZoom = (fov) => {
      this.state.fov = fov;
      this.emit('change', 'fov', fov);
    };
    this.on('change', (path, value) => {
      if (path === 'fov' && Math.abs(controls.targetFov - value) > 0.01) controls.targetFov = value;
    });
  }

  flyTo(options) {
    return this.controls.flyTo(options);
  }

  lockPointer() {
    this.controls.lock();
  }

  screenshot() {
    this.pendingScreenshot = true;
  }

  project([x, y, z]) {
    const point = new THREE.Vector3(x, y, z);
    const distance = point.distanceTo(this.lens.position);
    const clip = point.clone().project(this.lens);
    const visible = clip.z < 1 && Math.abs(clip.x) < 1 && Math.abs(clip.y) < 1;
    return { x: (clip.x * 0.5 + 0.5) * innerWidth, y: (0.5 - clip.y * 0.5) * innerHeight, visible, occluded: visible && this.#blocked(point, distance), distance };
  }

  #blocked(point, distance) {
    const field = this.controls.collision;
    const from = this.lens.position;
    const direction = point.clone().sub(from).divideScalar(distance);
    let t = 0.4;
    for (let k = 0; k < 90 && t < distance - 1.1; k++) {
      const d = field.distance(from.x + direction.x * t, from.y + direction.y * t, from.z + direction.z * t);
      if (d < 0.16) return true;
      t += Math.max(d * 0.9, 0.22);
    }
    return false;
  }

  updateSky(dt) {
    const { state } = this;
    if (state.playing) {
      const next = state.hour + (dt * state.timeScale) / 60;
      if (next >= 24) this.set('day', state.day >= 365 ? 1 : state.day + 1);
      state.hour = next % 24;
      this.emit('change', 'hour', state.hour);
    }
    const ease = 1 - Math.exp(-dt * 5);
    let gap = state.hour - this.shown.hour;
    if (gap > 12) gap -= 24;
    if (gap < -12) gap += 24;
    this.shown.hour = (this.shown.hour + (Math.abs(gap) < 1e-4 ? gap : gap * (state.playing ? 1 : ease)) + 24) % 24;
    const dayGap = state.day - this.shown.day;
    this.shown.day += Math.abs(dayGap) < 0.01 || Math.abs(dayGap) > 300 ? dayGap : dayGap * ease;
    const sun = sunAt(this.shown.day, this.shown.hour, this.sunDir);
    const moon = moonAt(this.shown.day, this.shown.hour, this.moonDir);
    this.moon = moon;
    Object.assign(this.sun, { azimuth: THREE.MathUtils.radToDeg(sun.azimuth), elevation: THREE.MathUtils.radToDeg(sun.altitude), ...daylight(this.shown.day), moonPhase: moon.phase });
    this.latitude = LATITUDE;
  }

  updateCamera() {
    const { position } = this.lens;
    const direction = this.lens.getWorldDirection(new THREE.Vector3());
    this.camera.position[0] = position.x;
    this.camera.position[1] = position.y;
    this.camera.position[2] = position.z;
    this.camera.heading = headingOf(direction);
    this.camera.pitch = THREE.MathUtils.radToDeg(Math.asin(direction.y));
    this.camera.fov = this.lens.fov;
    const place = placeOf(position);
    if (place !== this.camera.place) {
      this.camera.place = place;
      this.emit('place', place);
    }
  }
}

function placeOf(p) {
  if (insideRotunda(p)) return Math.hypot(p.x, p.z) > ROTUNDA_R + 0.2 && p.y < Z_INNER_CORNICE_TOP ? 'exedra' : 'rotunda';
  if (insidePassage(p)) return 'passage';
  if (Math.abs(p.x) < 17.5 && p.z > 24 && p.z < 50 && p.y < 21) return 'portico';
  if (Math.hypot(p.x, p.z) < 32 && p.y > 24 && p.y < 60) return 'roof';
  return p.y > 14 ? 'air' : 'piazza';
}
