import * as THREE from 'three';
import { VIEWS } from '../content/index.js';
import { GROUND_ALBEDO } from './glsl.js';
import { insideRotunda } from './view.js';
import { Z_SPRINGING } from '../dims.json';

const SECTION_AXES = { x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] };
const LAMP_GAIN = { dome: 0.45, altar: 0.55, icon: 1, facade: 0.17, portico: 0.75, street: 0.5 };
const LAMP_TINT = { dome: [1, 0.96, 0.9], altar: [1, 0.95, 0.88], icon: [1, 0.95, 0.88], facade: [1, 0.97, 0.92], portico: [1, 0.95, 0.88], street: [1, 0.93, 0.82] };
export const ERA_ZONES = { today: ['piazza', 'furnishing'], antiquity: ['antiquity', 'forecourt', 'ancient'] };
const GROUND = new THREE.Color(...GROUND_ALBEDO);
const MOON_TINT = new THREE.Color(0.72, 0.92, 1.32);
const WARM_UP = [[[0, 1.8, 10], [0, 12, -12]], [[0, 3, 74], [0, 13, 44]], [[-34, 26, 104], [0, 15, 14]]];
const INDOOR_BIAS = 0.55;
const CHAPELS_BY_DAY = 0.3;
const FURNISHING_TOP = Z_SPRINGING + 3;
const smooth = THREE.MathUtils.smoothstep;

export class Director {
  constructor(parts) {
    Object.assign(this, parts);
    this.env = { time: 0, sunDir: this.app.sunDir, moonDir: this.app.moonDir, moonPhase: 0, siderealAngle: 0, latitude: 0, weather: this.weather.values };
    this.eraLevel = 0;
    this.section = 60;
    this.levels = { flood: 0, interior: 0, chapels: 0, near: 0, night: 0 };
    this.lightDir = new THREE.Vector3(0, 1, 0);
    this.attract = true;
    this.fade = 0;
    this.settle = 0;
    this.fps = 60;
    this.slow = 0;
    this.sky.onThunder = (delay, strength) => {
      this.audio.thunder(delay, strength);
      this.app.emit('thunder', delay, strength);
    };
    this.gi.onUpdate = () => this.pipeline.invalidateProbe();
    this.app.on('change', (path, value) => this.#changed(path, value));
    addEventListener('resize', () => this.resize());
    addEventListener('pantheon-enter', () => this.enter());
  }

  #changed(path, value) {
    if (path === 'weather') this.weather.set(value);
    if (path === 'quality') {
      this.pipeline.setQuality(value === 'auto' ? this.app.qualityName : value);
      this.resize();
    }
    if (path === 'volume' || path === 'muted') this.audio.setVolume(this.app.state.muted ? 0 : this.app.state.volume);
  }

  resize() {
    this.renderer.setPixelRatio(1);
    const ratio = Math.min(devicePixelRatio || 1, 2);
    this.pipeline.resize(innerWidth, innerHeight, ratio);
    this.renderer.setSize(this.pipeline.outputWidth, this.pipeline.outputHeight, false);
    this.camera.aspect = innerWidth / innerHeight;
    this.camera.updateProjectionMatrix();
  }

  async prepare() {
    this.resize();
    this.app.updateSky(0);
    this.weather.set(this.app.state.weather, true);
    this.controls.place([-34, 26, 104], [0, 15, 14], 46);
    const marks = [performance.now()];
    await Promise.all([this.model.compile(this.renderer, this.scene, this.camera), this.pipeline.compile()]);
    marks.push(performance.now());
    for (let k = 0; k < 24; k++) this.sky.update(0.016, this.#environment(0.016), this.camera);
    this.#light(1);
    for (let k = 0; k < 200 && this.gi.version === 0; k++) await new Promise((resolve) => setTimeout(resolve, 20));
    marks.push(performance.now());
    for (const [position, target] of WARM_UP) {
      this.attract = false;
      this.controls.place(position, target, 70);
      for (let k = 0; k < 4; k++) {
        this.frame(0.016);
        await new Promise((resolve) => setTimeout(resolve, 0));
      }
    }
    this.attract = true;
    marks.push(performance.now());
    console.info('prepare', marks.slice(1).map((t, k) => Math.round(t - marks[k])).join(' / '), 'ms; programs', this.renderer.info.programs.length);
    this.fade = 0;
  }

  enter() {
    this.attract = false;
    this.controls.enabled = true;
    this.audio.resume();
    const [first] = VIEWS;
    this.controls.flyTo({ position: first.position, target: first.target, fov: first.fov, duration: 5.5, path: [[-20, 16, 104]] }).catch(() => {});
  }

  stage({ position, target, fov = 60, ...values }) {
    this.attract = false;
    this.controls.enabled = true;
    for (const [path, value] of Object.entries(values)) this.app.set(path, value);
    Object.assign(this.app.shown, { hour: this.app.state.hour, day: this.app.state.day });
    this.weather.set(this.app.state.weather, true);
    if (position) this.controls.place(position, target, fov);
    this.eraLevel = this.app.state.era === 'antiquity' ? 56 : 0;
    this.section = this.app.state.section.on ? this.app.state.section.offset : 60;
    this.levels.night = -1;
    this.fade = 1;
    this.settle = 40;
    this.pipeline.reset = 2;
  }

  run() {
    let last = performance.now();
    const loop = (now) => {
      requestAnimationFrame(loop);
      const dt = Math.min((now - last) / 1000, 0.1);
      last = now;
      this.frame(dt);
    };
    requestAnimationFrame(loop);
    window.__ready = true;
  }

  #environment(dt) {
    const { env, app } = this;
    env.time += dt;
    env.moonPhase = app.moon.phase;
    env.siderealAngle = app.moon.sidereal;
    env.latitude = app.latitude;
    return env;
  }

  #light(dt) {
    const { app, sky, gi, uniforms, levels } = this;
    const { state } = app;
    const moonLight = sky.moonColor.clone().multiply(MOON_TINT);
    const sunPower = luminance(sky.sunColor) * sky.sunCloudTransmission;
    const moonPower = luminance(moonLight) * sky.sunCloudTransmission;
    const useSun = sunPower >= moonPower;
    this.lightDir.copy(useSun ? app.sunDir : app.moonDir);
    uniforms.uLightDir.value.copy(this.lightDir);
    uniforms.uLightColor.value.copy(useSun ? sky.sunColor : moonLight);
    uniforms.uLightPass.value = sky.sunCloudTransmission;
    uniforms.uBounce.value.copy(uniforms.uLightColor.value).multiply(GROUND).multiplyScalar(sky.sunCloudTransmission * Math.max(this.lightDir.y, 0));

    const gloom = 0.35 * this.weather.values.cloudCover * smooth(this.weather.values.rain + this.weather.values.storm, 0.2, 1);
    const night = Math.min(1 - smooth(app.sunDir.y, -0.09, 0.05) + gloom * 0.5, 1);
    const ease = this.levels.night < 0 ? 1 : 1 - Math.exp(-dt * 2.2);
    const auto = state.lights.auto ? night : 1;
    levels.night += (night - levels.night) * ease;
    levels.flood += (state.lights.flood * auto - levels.flood) * ease;
    const ancient = state.era === 'antiquity';
    levels.interior += (state.lights.interior * auto - levels.interior) * ease;
    levels.chapels += (state.lights.interior * (ancient ? auto : Math.max(auto, CHAPELS_BY_DAY)) - levels.chapels) * ease;
    levels.near += ((ancient ? 0 : 1) - levels.near) * ease;

    gi.clear();
    sky.lobes.forEach((lobe, k) => uniforms.uSkyLobe.value[k].copy(lobe));
    const flash = sky.flash * 0.9;
    const put = (name, colour, extra = 0) => gi.add(name, colour.r + extra * 0.8, colour.g + extra * 0.9, colour.b + extra * 1.15);
    put('sky_px', sky.lobes[0], flash * 0.5);
    put('sky_nx', sky.lobes[1], flash * 0.5);
    put('sky_up', sky.lobes[2], flash);
    put('sky_pz', sky.lobes[4], flash * 0.5);
    put('sky_nz', sky.lobes[5], flash * 0.5);
    const through = sky.sunCloudTransmission;
    for (const [direction, colour] of [[app.sunDir, sky.sunColor], [app.moonDir, moonLight]]) gi.addSun(direction, colour.r * through, colour.g * through, colour.b * through);
    const lamps = { dome: levels.interior, altar: levels.chapels, icon: levels.near, facade: levels.flood * (ancient ? 0.15 : 1), portico: levels.flood, street: ancient ? 0 : levels.night };
    for (const [name, level] of Object.entries(lamps)) {
      const gain = level * LAMP_GAIN[name];
      if (gain > 0) gi.add(`lamp_${name}`, ...LAMP_TINT[name].map((c) => c * gain));
    }
    gi.commit(state.playing ? 0.01 : 0.004);
  }

  #surroundings(dt) {
    const { app, uniforms, weather } = this;
    const { state } = app;
    uniforms.uWet.value = weather.wetness;
    uniforms.uPuddle.value = weather.puddle;
    uniforms.uRain.value = weather.values.rain;
    uniforms.uSnow.value = weather.snowCover;
    uniforms.uLampGlow.value = this.levels.night;
    uniforms.uLensGlow.value = this.levels.chapels;

    const goal = state.era === 'antiquity' ? 56 : 0;
    this.eraLevel += Math.sign(goal - this.eraLevel) * Math.min(Math.abs(goal - this.eraLevel), dt * 17);
    uniforms.uEraLevel.value = this.eraLevel;

    const { on, axis, offset } = state.section;
    const target = on ? offset : 60;
    const shownEra = this.eraLevel > 0.5 ? 'antiquity' : 'today';
    this.controls.collision = this.collisions[shownEra];
    uniforms.uTopMap.value = this.topMaps[shownEra];
    this.rain.uniforms.uExposure.value = this.topMaps[shownEra];

    this.section += (target - this.section) * (1 - Math.exp(-dt * 3.2));
    const active = on || this.section < 55;
    uniforms.uSection.value.set(...SECTION_AXES[active ? axis : 'x'], active ? this.section : 1000);
    this.cutting = active;
  }

  #hiddenZones() {
    const { state } = this.app;
    const dissolving = this.eraLevel > 0.5 && this.eraLevel < FURNISHING_TOP;
    const hidden = this.eraLevel > 0.5 ? ERA_ZONES.today.filter((zone) => !(dissolving && zone === 'furnishing')) : [...ERA_ZONES.antiquity];
    if (this.cutting || !state.layers.surroundings) hidden.push('landscape', 'grass', 'piazza', 'forecourt');
    return hidden.join(' ');
  }

  #drift() {
    const t = this.env.time * 0.018;
    const angle = -0.32 + 0.42 * Math.sin(t);
    this.controls.place([Math.sin(angle) * 96, 25 + 5 * Math.sin(t * 1.7), 14 + Math.cos(angle) * 92], [0, 14.5, 12], 46);
  }

  frame(dt) {
    const { app, camera, sky, pipeline, uniforms, weather } = this;
    const { state } = app;
    this.renderer.info.reset();
    app.updateSky(dt);
    weather.update(dt);
    if (this.attract) this.#drift();
    else this.controls.update(dt);
    camera.updateMatrixWorld();
    const env = this.#environment(dt);
    uniforms.uTime.value = env.time % 3600;
    sky.update(dt, env, camera);
    this.#light(dt);
    this.#surroundings(dt);
    app.updateCamera();
    this.fade = Math.min(this.fade + dt / 1.6, 1);
    this.settle = Math.max(this.settle - 1, 0);

    const wind = weather.values;
    const hidden = this.#hiddenZones();
    this.fountain.setVisible(!hidden.includes('piazza'));
    this.rain.update(dt, env, camera, { sunColor: uniforms.uLightColor.value.clone().multiplyScalar(sky.sunCloudTransmission), sunDir: this.lightDir, ambient: ambientOf(sky.lobes), exposureScale: 1 });
    this.#bindEffects(camera);
    this.birds.update(dt, env, camera);
    this.overlays.update(dt, camera);
    this.#bindOverlay(camera);

    pipeline.render(camera, {
      dt, snapExposure: this.settle > 0, lightDir: this.lightDir, hidden, open: this.cutting,
      opened: this.cutting ? 1 - smooth(this.section, 10, 55) : 0,
      flatLight: ambientOf(sky.lobes).addScalar(0.02).multiplyScalar(1.1),
      flash: sky.flash, flashDir: sky.flashDir, nearLamps: this.levels.near,
      dust: (0.0011 + 0.003 * wind.rain + 0.0012 * wind.fog) * state.volumetric,
      haze: (0.00006 + 0.0005 * wind.haze ** 2 + 0.0012 * wind.rain + 0.0009 * wind.snow) * state.volumetric,
      fog: 0.024 * wind.fog ** 1.6 * Math.max(state.volumetric, 0.3),
      horizonSun: sky.horizonSun, horizonAnti: sky.horizonAnti, cloudPass: sky.sunCloudTransmission,
      bloom: 0.09 * state.bloom, gloom: smooth(wind.cloudCover, 0.6, 1) * (1 - this.levels.night), fade: this.fade, night: this.levels.night, exposure: state.exposure + this.exposureBias(), wet: weather.wetness,
    });
    if (app.pendingScreenshot) this.#save();
    this.audio.update(dt, app.camera);
    this.ui.update(dt);
    this.#measure(dt);
  }

  exposureBias() {
    const { rain, snow, cloudCover } = this.weather.values;
    const day = 1 - this.levels.night;
    if (insideRotunda(this.camera.position)) return -0.25 * this.levels.night + day * INDOOR_BIAS;
    return -0.25 * this.levels.night + day * (0.55 * snow + 0.12 * cloudCover - 0.1 * rain);
  }

  #bindEffects(camera) {
    const own = this.rain.uniforms;
    own.uSceneDepth.value = this.pipeline.common.depth.value;
    own.uCameraNear.value = camera.near;
    own.uCameraFar.value = camera.far;
    own.uResolution.value.set(this.pipeline.width, this.pipeline.height);
  }

  #bindOverlay(camera) {
    const own = this.overlays.group.userData.uniforms ?? this.overlays.uniforms;
    if (!own) return;
    if (own.uSceneDepth) own.uSceneDepth.value = this.pipeline.common.depth.value;
    if (own.uCameraNear) own.uCameraNear.value = camera.near;
    if (own.uCameraFar) own.uCameraFar.value = camera.far;
    if (own.uResolution) own.uResolution.value.set(this.pipeline.outputWidth, this.pipeline.outputHeight);
  }

  #save() {
    this.app.pendingScreenshot = false;
    this.renderer.domElement.toBlob((blob) => {
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = `pantheon-${Math.round(this.app.state.day)}-${this.app.state.hour.toFixed(1)}h.png`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 5000);
    }, 'image/png');
  }

  #measure(dt) {
    const { app, pipeline } = this;
    this.fps += (1 / Math.max(dt, 1e-3) - this.fps) * 0.05;
    app.stats.fps = this.fps;
    app.stats.triangles = pipeline.stats.triangles;
    app.stats.drawCalls = this.renderer.info.render.calls;
    if (app.state.quality !== 'auto' || document.hidden) return;
    this.slow = this.fps < 45 ? this.slow + dt : Math.max(this.slow - dt * 0.5, 0);
    if (this.slow > 2.5 && pipeline.renderScale > 0.5) {
      pipeline.renderScale = Math.max(pipeline.renderScale * 0.85, 0.5);
      this.slow = 0;
      this.resize();
    }
  }
}

function luminance(c) {
  return 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
}

function ambientOf(lobes) {
  const sum = new THREE.Color(0, 0, 0);
  for (const k of [0, 1, 2, 2, 4, 5]) sum.add(lobes[k]);
  return sum.multiplyScalar(1 / 6);
}
