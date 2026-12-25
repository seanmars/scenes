import {
  Color, FloatType, GLSL3, HalfFloatType, LessEqualDepth, LinearFilter, LinearMipmapLinearFilter, Matrix3, Mesh, NearestFilter,
  NoBlending, PerspectiveCamera, RedFormat, RGBAFormat, ShaderMaterial, Vector2, Vector3, Vector4,
} from 'three';
import { FullscreenPass, createTriangle } from './FullscreenPass.js';
import {
  SKY_VIEW_SIZE, multiScatteringShader, skyViewShader, transmittance, transmittanceShader,
} from './atmosphere.js';
import { cloudMapShader, cloudShadowShader, describeClouds } from './clouds.js';
import {
  backgroundVertexShader, cloudLookupGlsl, createBackgroundShader, probeShader, publicSkyGlsl, skyMapShader,
} from './composite.js';
import { celestialGlsl, createMilkyWay, createMilkyWayPass, createStars, updateCelestialMatrix } from './celestial.js';
import { createNoiseVolume, createTarget, createVolumePass, createWeatherMap, createWeatherPass } from './noise.js';
import { Lightning } from './lightning.js';

const QUALITY = {
  low: { cloudMap: 768, grid: 6, steps: 40, skyMap: 256, shadow: 192, stars: 3500 },
  medium: { cloudMap: 1024, grid: 8, steps: 52, skyMap: 384, shadow: 256, stars: 6000 },
  high: { cloudMap: 1344, grid: 8, steps: 68, skyMap: 512, shadow: 320, stars: 9000 },
  ultra: { cloudMap: 1792, grid: 9, steps: 88, skyMap: 768, shadow: 384, stars: 9000 },
};

const SUN_AT_SPACE = [11.5, 12.0, 13.4];
const MOON_AT_SPACE = [0.0335, 0.0362, 0.0420];
const SUN_SOLID_ANGLE = 6.8e-5;
const SHADOW_EXTENT = 7;
const PROBE_WIDTH = 16;
const AXIS_OFFSET = -5.5 * Math.PI / 180;

const luminance = (c) => c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722;
const saturate = (x) => Math.min(Math.max(x, 0), 1);
const smoothstep = (a, b, x) => { const t = saturate((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;
const uniform = (value) => ({ value });

function createTileOrder(grid) {
  const tiles = [];
  for (let y = 0; y < grid; y++) {
    for (let x = 0; x < grid; x++) {
      const nearest = (i) => Math.max(Math.abs(i + 0.5 - grid / 2) - 0.5, 0) / (grid / 2);
      const radius = Math.hypot(nearest(x), nearest(y));
      if (radius < 1.02) tiles.push({ x, y, radius });
    }
  }
  tiles.sort((a, b) => a.radius - b.radius);
  const order = [];
  while (tiles.length) {
    order.push(tiles.shift());
    if (tiles.length) order.push(tiles.pop());
  }
  return order;
}

export class SkySystem {
  constructor(renderer, { quality = 'high' } = {}) {
    this.renderer = renderer;
    this.settings = QUALITY[quality] ?? QUALITY.high;
    this.sunColor = new Color();
    this.moonColor = new Color();
    this.sunCloudTransmission = 1;
    this.lobes = Array.from({ length: 6 }, () => new Color());
    this.horizonSun = new Color();
    this.horizonAnti = new Color();
    this.flash = 0;
    this.flashDir = new Vector3(0, 0.3, 1);
    this.onThunder = null;
    this.isReady = false;
    this.windOffset = new Vector3();
    this.highOffset = new Vector2();
    this.primed = false;
    this.frame = 0;
    this.tile = 0;
    this.probePending = false;
    this.cloudsReady = false;
    this.probeData = new Float32Array(PROBE_WIDTH * 4);
    this.clearAmbient = new Color();
    this.lastMie = -1;
    this.createTargets();
    this.createUniforms();
    this.createPasses();
    this.createBackground();
    this.withRendererState(() => this.clearCloudTargets());
    this.ready = this.compilePasses();
  }

  createTargets() {
    const { cloudMap, skyMap, shadow } = this.settings;
    const float = { type: HalfFloatType, format: RGBAFormat };
    this.transmittanceTarget = createTarget(256, 64, float);
    this.multiScatteringTarget = createTarget(32, 32, float);
    this.skyViewTarget = createTarget(...SKY_VIEW_SIZE, { ...float, count: 2 });
    this.cloudSkyTarget = createTarget(...SKY_VIEW_SIZE, { ...float, count: 2 });
    this.cloudTargets = Array.from({ length: 3 }, () => createTarget(cloudMap, cloudMap, float));
    this.skyMapTarget = createTarget(skyMap, skyMap, { ...float, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true });
    this.shadowTarget = createTarget(shadow, shadow, { type: HalfFloatType, format: RedFormat });
    const probe = { type: FloatType, format: RGBAFormat, minFilter: NearestFilter, magFilter: NearestFilter };
    this.probeTarget = createTarget(PROBE_WIDTH, 1, probe);
    this.cloudProbeTarget = createTarget(PROBE_WIDTH, 1, probe);
  }

  createUniforms() {
    const [smooth, aerosol] = this.skyViewTarget.textures;
    this.shared = {
      uMie: uniform(1.5),
      uTransmittanceLut: uniform(this.transmittanceTarget.texture),
      uMultiScatteringLut: uniform(this.multiScatteringTarget.texture),
      uSkySmooth: uniform(smooth),
      uSkyAerosol: uniform(aerosol),
      uSunDir: uniform(new Vector3(0, 1, 0)),
      uMoonDir: uniform(new Vector3(0, -1, 0)),
      uSunIlluminance: uniform(new Vector3(...SUN_AT_SPACE)),
      uMoonIlluminance: uniform(new Vector3()),
      uLightSin: uniform(new Vector2()),
      uAirglow: uniform(new Vector3()),
      uHorizonGlow: uniform(new Vector3()),
      uCloudMapA: uniform(this.cloudTargets[0].texture),
      uCloudMapB: uniform(this.cloudTargets[1].texture),
      uCloudBlend: uniform(0),
      uCloudShift: uniform(new Vector4()),
      uCloudHeight: uniform(2),
      uRuffleShift: uniform(new Vector4()),
      uRuffle: uniform(new Vector3()),
      uCloudRelief: uniform(0),
      uCloudMapSize: uniform(this.settings.cloudMap),
      uFog: uniform(new Vector4()),
      uFogSun: uniform(new Vector3()),
      uFlash: uniform(new Vector4(0, 1, 0, 0)),
      uSkyGround: uniform(new Vector3()),
      uHorizonHaze: uniform(30),
      uSkyMap: uniform(this.skyMapTarget.texture),
      uSkyShadowMap: uniform(this.shadowTarget.texture),
      uSkyShadowArea: uniform(new Vector4(0, 0, 1 / SHADOW_EXTENT, 1)),
      uSkyShadowDir: uniform(new Vector3(0, 1, 0)),
      uMilkyWay: uniform(null),
      uNoise: uniform(null),
      uCelestial: uniform(new Matrix3()),
      uNight: uniform(0),
      uSunDisc: uniform(new Vector3()),
      uMoonDisc: uniform(new Vector3()),
      uMoonLight: uniform(new Vector3(0, 0, 1)),
      uTime: uniform(0),
      uStarLimit: uniform(-10),
      uPointScale: uniform(1),
    };
    const field = () => ({
      uNoise: uniform(null), uWeatherMap: uniform(null),
      uLayer: uniform(new Vector4()), uCover: uniform(new Vector4()), uShape: uniform(new Vector4()), uMood: uniform(new Vector4()),
      uOffset: uniform(new Vector3()), uSkew: uniform(new Vector2()), uHigh: uniform(new Vector4()), uHighOffset: uniform(new Vector2()),
    });
    this.cloudUniforms = {
      ...field(),
      uTransmittanceLut: this.shared.uTransmittanceLut,
      uSkySmooth: uniform(this.cloudSkyTarget.textures[0]),
      uSkyAerosol: uniform(this.cloudSkyTarget.textures[1]),
      uProbe: uniform(this.cloudProbeTarget.texture),
      uHistory: uniform(this.cloudTargets[1].texture), uHistoryShift: uniform(new Vector4(0, 0, 1, 1)), uCloudMapSize: this.shared.uCloudMapSize,
      uSunDir: uniform(new Vector3()), uMoonDir: uniform(new Vector3()), uAirglow: uniform(new Vector3()), uHorizonGlow: uniform(new Vector3()),
      uLight: uniform(new Vector3()), uLightDir: uniform(new Vector3(0, 1, 0)), uCloudGround: uniform(new Vector3()),
      uAir: uniform(new Vector4()), uJitter: uniform(0), uRainShaft: uniform(new Vector4()),
    };
    this.shadowUniforms = { ...field(), uShadowDir: uniform(new Vector3(0, 1, 0)), uShadowExtent: uniform(SHADOW_EXTENT) };
    this.uniforms = Object.fromEntries(
      ['uSkyMap', 'uSkyShadowMap', 'uSkyGround', 'uHorizonHaze', 'uSkyShadowArea', 'uSkyShadowDir'].map((name) => [name, this.shared[name]]),
    );
    this.glsl = publicSkyGlsl;
  }

  createPasses() {
    const { shared } = this;
    this.transmittancePass = new FullscreenPass(transmittanceShader, shared);
    this.multiScatteringPass = new FullscreenPass(multiScatteringShader, shared);
    this.skyViewPass = new FullscreenPass(skyViewShader, shared);
    this.cloudPass = new FullscreenPass(cloudMapShader, this.cloudUniforms, { STEPS: this.settings.steps });
    this.shadowPass = new FullscreenPass(cloudShadowShader, this.shadowUniforms);
    this.skyMapPass = new FullscreenPass(skyMapShader, shared);
    this.probePass = new FullscreenPass(probeShader, { ...shared, uShadowSun: shared.uSkyShadowDir });
    this.volumePass = createVolumePass();
    this.weatherPass = createWeatherPass();
    this.milkyWayPass = createMilkyWayPass();
    this.tiles = createTileOrder(this.settings.grid);
  }

  createBackground() {
    const material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: backgroundVertexShader,
      fragmentShader: createBackgroundShader(celestialGlsl),
      uniforms: this.shared,
      defines: { SHARP_CLOUDS: 1 },
      depthTest: true,
      depthFunc: LessEqualDepth,
      depthWrite: false,
      blending: NoBlending,
    });
    this.background = new Mesh(createTriangle(), material);
    this.background.frustumCulled = false;
    this.background.renderOrder = -1000;
    this.stars = createStars(this.settings.stars, this.shared, cloudLookupGlsl);
    const viewport = new Vector4();
    this.stars.onBeforeRender = (renderer) => {
      renderer.getCurrentViewport(viewport);
      this.shared.uPointScale.value = Math.max(viewport.w / 1080, 0.6);
    };
    this.lightning = new Lightning();
    this.lightning.onThunder = (delay, strength) => this.onThunder?.(delay, strength);
    this.background.add(this.stars, this.lightning.mesh);
  }

  withRendererState(work) {
    const { renderer } = this;
    const target = renderer.getRenderTarget();
    const face = renderer.getActiveCubeFace();
    const level = renderer.getActiveMipmapLevel();
    const { autoClear } = renderer;
    const xr = renderer.xr.enabled;
    const shadows = renderer.shadowMap.autoUpdate;
    renderer.autoClear = false;
    renderer.xr.enabled = false;
    renderer.shadowMap.autoUpdate = false;
    work();
    renderer.autoClear = autoClear;
    renderer.xr.enabled = xr;
    renderer.shadowMap.autoUpdate = shadows;
    renderer.setRenderTarget(target, face, level);
  }

  renderStaticTextures() {
    this.noiseTarget = createNoiseVolume(this.renderer, this.volumePass);
    this.weatherTarget = createWeatherMap(this.renderer, this.weatherPass);
    this.milkyWayTarget = createMilkyWay(this.renderer, this.milkyWayPass);
    this.shared.uNoise.value = this.noiseTarget.texture;
    for (const uniforms of [this.cloudUniforms, this.shadowUniforms]) {
      uniforms.uNoise.value = this.noiseTarget.texture;
      uniforms.uWeatherMap.value = this.weatherTarget.texture;
    }
    this.shared.uMilkyWay.value = this.milkyWayTarget.texture;
    for (const pass of [this.volumePass, this.weatherPass, this.milkyWayPass]) pass.dispose();
  }

  clearCloudTargets() {
    const { renderer } = this;
    const color = renderer.getClearColor(new Color());
    const alpha = renderer.getClearAlpha();
    renderer.setClearColor(0x000000, 1);
    for (const target of this.cloudTargets) {
      renderer.setRenderTarget(target);
      renderer.clear(true, false, false);
    }
    renderer.setClearColor(0xffffff, 1);
    renderer.setRenderTarget(this.shadowTarget);
    renderer.clear(true, false, false);
    renderer.setClearColor(color, alpha);
  }

  async compilePasses() {
    const { renderer } = this;
    const passes = [
      this.cloudPass, this.shadowPass, this.volumePass, this.weatherPass, this.milkyWayPass, this.transmittancePass,
      this.multiScatteringPass, this.skyViewPass, this.skyMapPass, this.probePass,
    ];
    const camera = new PerspectiveCamera();
    await Promise.all([...passes.map((pass) => pass.compile(renderer)), renderer.compileAsync(this.background, camera)]);
    this.withRendererState(() => this.renderStaticTextures());
    this.cloudsReady = true;
    this.primeClouds = true;
  }

  update(dt, env, camera) {
    this.frame++;
    this.advanceWind(dt, env.weather);
    this.updateLights(env);
    this.updateNight(env);
    this.updateFog(env);
    this.updateLightning(dt, env);
    this.withRendererState(() => this.renderPasses(env));
    this.updateCloudBlend();
    this.requestProbe();
  }

  advanceWind(dt, weather) {
    const speed = mix(0.004, 0.026, weather.wind);
    const x = Math.sin(weather.windDir) * speed * dt;
    const z = Math.cos(weather.windDir) * speed * dt;
    this.windOffset.x -= x;
    this.windOffset.z -= z;
    this.windOffset.y -= dt * 0.0016;
    this.advanceRuffle(dt);
    this.highOffset.x -= x * 1.6;
    this.highOffset.y -= z * 1.6;
  }

  advanceRuffle(dt) {
    const period = 9;
    this.ruffles ??= [{ age: 0, seed: 0.1, x: 0, z: 0 }, { age: period / 2, seed: 0.6, x: 0, z: 0 }];
    for (const ruffle of this.ruffles) {
      ruffle.age += dt;
      if (ruffle.age < period) continue;
      ruffle.age %= period;
      ruffle.seed = (ruffle.seed + 0.381966) % 1;
      ruffle.x = this.windOffset.x;
      ruffle.z = this.windOffset.z;
    }
    const [a, b] = this.ruffles;
    this.shared.uRuffleShift.value.set(a.x - this.windOffset.x, a.z - this.windOffset.z, b.x - this.windOffset.x, b.z - this.windOffset.z);
    this.shared.uRuffle.value.set(1 - Math.abs(2 * b.age / period - 1), a.seed, b.seed);
  }

  updateLights(env) {
    const { shared } = this;
    const mie = 1.15 + env.weather.haze * 7 + env.weather.fog * 2;
    shared.uMie.value = mie;
    shared.uSunDir.value.copy(env.sunDir);
    shared.uMoonDir.value.copy(env.moonDir);
    shared.uLightSin.value.set(env.sunDir.y, env.moonDir.y);

    const phase = saturate(env.moonPhase);
    const moonStrength = phase ** 1.8;
    shared.uMoonIlluminance.value.fromArray(MOON_AT_SPACE).multiplyScalar(moonStrength);

    const sun = transmittance(0.02, env.sunDir.y, mie, [0, 0, 0]).map((t, i) => t * SUN_AT_SPACE[i]);
    const moon = transmittance(0.02, env.moonDir.y, mie, [0, 0, 0]).map((t, i) => t * MOON_AT_SPACE[i] * moonStrength);
    this.sunColor.setRGB(...sun);
    this.moonColor.setRGB(...moon);

    const peak = Math.max(...sun) / SUN_SOLID_ANGLE;
    const clampScale = Math.min(1, 4000 / Math.max(peak, 1e-6)) / SUN_SOLID_ANGLE;
    shared.uSunDisc.value.fromArray(sun).multiplyScalar(clampScale);

    const highSun = transmittance(4, env.sunDir.y, mie, [0, 0, 0]).map((t, i) => t * SUN_AT_SPACE[i]);
    const highMoon = transmittance(4, env.moonDir.y, mie, [0, 0, 0]).map((t, i) => t * MOON_AT_SPACE[i] * moonStrength);
    this.cloudLightIsSun = luminance(highSun) >= luminance(highMoon) || env.moonDir.y < 0;
    this.groundLightIsSun = luminance(sun) >= luminance(moon);
    const main = this.groundLightIsSun ? env.sunDir : env.moonDir;
    shared.uSkyShadowDir.value.set(main.x, Math.max(main.y, 0.1), main.z).normalize();
  }

  updateNight(env) {
    const { shared } = this;
    const { weather } = env;
    const sunY = env.sunDir.y;
    const night = smoothstep(-0.05, -0.26, sunY);
    const lamps = smoothstep(0.06, -0.08, sunY);
    const moonLight = luminance(this.moonColor.toArray()) / 0.03;
    shared.uAirglow.value.set(0.00034, 0.00062, 0.00135).multiplyScalar(1.0);
    shared.uHorizonGlow.value.set(0.0021, 0.0017, 0.0016).multiplyScalar(lamps * (0.6 + weather.haze * 0.8 + weather.fog));
    shared.uNight.value = night * 0.0017 * (1 - 0.6 * saturate(moonLight));
    shared.uTime.value = env.time;
    shared.uStarLimit.value = mix(-2.2, 6.6, smoothstep(-0.02, -0.27, sunY)) - 1.3 * saturate(moonLight) - weather.haze * 1.2;
    updateCelestialMatrix(shared.uCelestial.value, env.siderealAngle, env.latitude, env.northOffset ?? AXIS_OFFSET);

    const cosPhase = saturate(env.moonPhase) * 2 - 1;
    const sinPhase = Math.sqrt(Math.max(1 - cosPhase * cosPhase, 0));
    const pole = new Vector3().setFromMatrix3Column(shared.uCelestial.value, 2);
    const right = new Vector3().crossVectors(env.moonDir, pole).normalize();
    const up = new Vector3().crossVectors(right, env.moonDir);
    const towards = env.sunDir.clone().addScaledVector(env.moonDir, -env.sunDir.dot(env.moonDir)).normalize();
    shared.uMoonLight.value.set(towards.dot(right) * sinPhase, towards.dot(up) * sinPhase, cosPhase);
    const moonAir = transmittance(0.02, env.moonDir.y, shared.uMie.value, [0, 0, 0]);
    const discLevel = mix(0.42, 0.13, night);
    shared.uMoonDisc.value.set(moonAir[0] * 1.0, moonAir[1] * 0.98, moonAir[2] * 0.95).multiplyScalar(discLevel);
  }

  updateFog(env) {
    const { shared } = this;
    const { weather } = env;
    const clouds = describeClouds(weather);
    this.clouds = clouds;
    shared.uCloudRelief.value = 0.026 * (1 - clouds.overcast);
    const pass = mix(1, 0.24, clouds.overcast) * clouds.gloom * mix(0.75, 0.42, weather.fog);
    const sunLevel = Math.max(env.sunDir.y, 0) * pass / Math.PI;
    const moonLevel = Math.max(env.moonDir.y, 0) * pass / Math.PI;
    const { clearAmbient } = this;
    const grey = luminance(clearAmbient.toArray());
    const tint = { r: 0.96, g: 1, b: 1.05 };
    const ambientLevel = mix(1, 0.6 * clouds.gloom, clouds.overcast);
    const channel = (name) => this.sunColor[name] * sunLevel + this.moonColor[name] * moonLevel
      + mix(clearAmbient[name], grey * tint[name], clouds.overcast * 0.85) * ambientLevel;
    const lamps = shared.uHorizonGlow.value;
    shared.uFog.value.set(channel('r') * 0.92 + lamps.x * 0.7, channel('g') * 0.95 + lamps.y * 0.7, channel('b') + lamps.z * 0.7, weather.fog ** 1.5 * 2.6);
    const glow = (1 - clouds.overcast) * 0.55;
    shared.uFogSun.value.set(this.sunColor.r * glow, this.sunColor.g * glow, this.sunColor.b * glow);
    shared.uHorizonHaze.value = mix(38, 9, saturate(weather.haze + weather.fog));
    this.updateGround(env);
  }

  updateGround(env) {
    const albedo = [0.13, 0.14, 0.08];
    const top = this.lobes[2];
    const sunLevel = Math.max(env.sunDir.y, 0) * this.sunCloudTransmission / Math.PI;
    const moonLevel = Math.max(env.moonDir.y, 0) * this.sunCloudTransmission / Math.PI;
    const lamps = this.shared.uHorizonGlow.value.toArray();
    const ground = ['r', 'g', 'b'].map((c, i) => albedo[i] * (this.sunColor[c] * sunLevel + this.moonColor[c] * moonLevel + top[c]) + lamps[i] * 1.4);
    this.shared.uSkyGround.value.fromArray(ground);
    this.lobes[3].setRGB(...ground);
  }

  updateLightning(dt, env) {
    const { lightning, shared } = this;
    lightning.update(dt, env.weather.storm, 1 - env.weather.fog * 0.8);
    this.flash = lightning.flash;
    this.flashDir.copy(lightning.direction);
    shared.uFlash.value.set(lightning.direction.x, lightning.direction.y, lightning.direction.z, lightning.flash);
  }

  renderPasses(env) {
    const { renderer, shared } = this;
    if (Math.abs(shared.uMie.value - this.lastMie) > 0.004) {
      this.lastMie = shared.uMie.value;
      this.transmittancePass.render(renderer, this.transmittanceTarget);
      this.multiScatteringPass.render(renderer, this.multiScatteringTarget);
    }
    this.skyViewPass.render(renderer, this.skyViewTarget);
    if (!this.primed) this.primeProbe();
    if (this.cloudsReady) this.renderClouds(env);
    if (this.primeClouds || this.frame % 2 === 0 || !this.primed) this.skyMapPass.render(renderer, this.skyMapTarget);
    this.probePass.render(renderer, this.probeTarget);
    if (!this.primed || this.primeClouds) {
      renderer.readRenderTargetPixels(this.probeTarget, 0, 0, PROBE_WIDTH, 1, this.probeData);
      this.applyProbe(1);
      this.primed = true;
      if (this.primeClouds) this.finishPriming();
    }
  }

  primeProbe() {
    this.skyMapPass.render(this.renderer, this.skyMapTarget);
    this.probePass.render(this.renderer, this.probeTarget);
  }

  finishPriming() {
    this.primeClouds = false;
    this.isReady = true;
  }

  renderClouds(env) {
    if (this.primeClouds) {
      for (let map = 0; map < 3; map++) {
        this.beginCloudMap(env);
        for (let i = 0; i < this.tiles.length; i++) this.renderCloudTile();
        this.swapCloudMaps();
      }
      this.renderShadow(env);
      this.beginCloudMap(env);
      return;
    }
    const count = this.tilesPerFrame(env);
    for (let i = 0; i < count; i++) {
      this.renderCloudTile();
      if (this.tile >= this.tiles.length) {
        this.swapCloudMaps();
        this.beginCloudMap(env);
      }
    }
    if (this.frame % 2 === 1) this.renderShadow(env);
  }

  tilesPerFrame(env) {
    const change = this.changeSince(this.cloudTargets[2].snapshot, env);
    return change > 0.5 ? 6 : change > 0.12 ? 4 : 2;
  }

  applyField(uniforms) {
    const { clouds } = this;
    uniforms.uLayer.value.fromArray(clouds.layer);
    uniforms.uCover.value.fromArray(clouds.cover);
    uniforms.uShape.value.fromArray(clouds.shape);
    uniforms.uMood.value.fromArray(clouds.mood);
    uniforms.uHigh.value.fromArray(clouds.high);
    uniforms.uOffset.value.copy(this.windOffset);
    uniforms.uHighOffset.value.copy(this.highOffset);
  }

  beginCloudMap(env) {
    const { shared, cloudUniforms: u, clouds } = this;
    this.tile = 0;
    this.applyField(u);
    const { weather } = env;
    u.uSkew.value.set(Math.sin(weather.windDir), Math.cos(weather.windDir)).multiplyScalar(-0.35 * weather.wind);
    u.uSunDir.value.copy(env.sunDir);
    u.uMoonDir.value.copy(env.moonDir);
    u.uAirglow.value.copy(shared.uAirglow.value);
    u.uHorizonGlow.value.copy(shared.uHorizonGlow.value);
    u.uLightDir.value.copy(this.cloudLightIsSun ? env.sunDir : env.moonDir);
    u.uLight.value.copy(this.cloudLightIsSun ? shared.uSunIlluminance.value : shared.uMoonIlluminance.value);
    u.uLight.value.multiplyScalar(clouds.gloom);
    u.uCloudGround.value.copy(shared.uSkyGround.value);
    u.uRainShaft.value.set(clouds.shafts, -Math.sin(weather.windDir) * weather.wind * 0.55, -Math.cos(weather.windDir) * weather.wind * 0.55, 0);
    u.uAir.value.fromArray(clouds.air);
    u.uAir.value.x = shared.uMie.value;
    u.uJitter.value = (u.uJitter.value + 1) % 64;
    this.skyViewPass.render(this.renderer, this.cloudSkyTarget);
    this.probePass.render(this.renderer, this.cloudProbeTarget);
    const height = clouds.layer[0] + clouds.layer[1] * 0.3;
    this.applyHistory(env, height);
    this.cloudTargets[2].snapshot = {
      offsetX: this.windOffset.x, offsetZ: this.windOffset.z, height,
      cover: weather.cloudCover, rain: weather.rain, storm: weather.storm, sunDir: env.sunDir.clone(),
    };
  }

  applyHistory(env, height) {
    const { snapshot, texture } = this.cloudTargets[1];
    const shift = this.cloudUniforms.uHistoryShift.value;
    if (!snapshot) { shift.set(0, 0, 1, height); return; }
    const change = this.changeSince(snapshot, env);
    shift.set(snapshot.offsetX - this.windOffset.x, snapshot.offsetZ - this.windOffset.z, mix(0.10, 1, saturate(change * 4)), height);
    this.cloudUniforms.uHistory.value = texture;
  }

  changeSince(snapshot, env) {
    const { weather } = env;
    return Math.abs(weather.cloudCover - snapshot.cover) * 6 + Math.abs(weather.rain - snapshot.rain) * 4
      + Math.abs(weather.storm - snapshot.storm) * 4 + env.sunDir.distanceTo(snapshot.sunDir) * 14;
  }

  renderCloudTile() {
    const target = this.cloudTargets[2];
    const { grid, cloudMap } = this.settings;
    const { x, y } = this.tiles[this.tile++];
    const edge = (i) => Math.round(i * cloudMap / grid);
    target.scissorTest = true;
    target.scissor.set(edge(x), edge(y), edge(x + 1) - edge(x), edge(y + 1) - edge(y));
    this.cloudPass.render(this.renderer, target);
  }

  swapCloudMaps() {
    const [previous, current, finished] = this.cloudTargets;
    this.cloudTargets = [current, finished, previous];
    this.shared.uCloudMapA.value = current.texture;
    this.shared.uCloudMapB.value = finished.texture;
  }

  updateCloudBlend() {
    if (!this.isReady) return;
    const [a, b] = this.cloudTargets;
    const shift = (map) => [map.snapshot.offsetX - this.windOffset.x, map.snapshot.offsetZ - this.windOffset.z];
    this.shared.uCloudBlend.value = this.tile / this.tiles.length;
    this.shared.uCloudShift.value.set(...shift(a.snapshot ? a : b), ...shift(b));
    this.shared.uCloudHeight.value = b.snapshot.height;
  }

  renderShadow(env) {
    const u = this.shadowUniforms;
    this.applyField(u);
    u.uSkew.value.copy(this.cloudUniforms.uSkew.value);
    u.uShadowDir.value.copy(this.shared.uSkyShadowDir.value);
    this.shadowPass.render(this.renderer, this.shadowTarget);
  }

  requestProbe() {
    if (this.probePending || !this.primed || this.frame % 3 !== 0) return;
    this.probePending = true;
    const requestedAt = performance.now();
    const elapsed = Math.min((requestedAt - (this.probedAt ?? requestedAt)) / 1000, 1);
    this.probedAt = requestedAt;
    const blend = 1 - Math.exp(-elapsed * 5);
    this.renderer.readRenderTargetPixelsAsync(this.probeTarget, 0, 0, PROBE_WIDTH, 1, this.probeData)
      .then(() => { this.applyProbe(blend); this.probePending = false; }, () => { this.probePending = false; });
  }

  applyProbe(blend) {
    const { probeData: data } = this;
    if (!data.every(Number.isFinite)) return;
    const read = (id, color) => {
      color.r = mix(color.r, data[id * 4], blend);
      color.g = mix(color.g, data[id * 4 + 1], blend);
      color.b = mix(color.b, data[id * 4 + 2], blend);
    };
    for (const id of [0, 1, 2, 4, 5]) read(id, this.lobes[id]);
    read(6, this.horizonSun);
    read(7, this.horizonAnti);
    read(8, this.clearAmbient);
    this.sunCloudTransmission = mix(this.sunCloudTransmission, saturate(data[36]), blend);
    this.shared.uSkyShadowArea.value.w = mix(this.shared.uSkyShadowArea.value.w, saturate(data[37]), blend);
  }

  fogColor(dir, out = new Color()) {
    const sun = this.shared.uSunDir.value;
    const length = Math.hypot(dir.x, dir.z) * Math.hypot(sun.x, sun.z) || 1;
    const facing = (dir.x * sun.x + dir.z * sun.z) / length;
    return out.lerpColors(this.horizonAnti, this.horizonSun, smoothstep(-0.6, 1, facing));
  }

  triggerLightning(options) {
    this.lightning.strike(1, options);
  }

  dispose() {
    for (const target of [
      this.transmittanceTarget, this.multiScatteringTarget, this.skyViewTarget, this.cloudSkyTarget, this.cloudProbeTarget, ...this.cloudTargets, this.skyMapTarget,
      this.shadowTarget, this.probeTarget, this.noiseTarget, this.weatherTarget, this.milkyWayTarget,
    ]) target?.dispose();
    for (const pass of [
      this.transmittancePass, this.multiScatteringPass, this.skyViewPass, this.cloudPass, this.shadowPass, this.skyMapPass, this.probePass,
    ]) pass.dispose();
    this.background.geometry.dispose();
    this.background.material.dispose();
    this.stars.geometry.dispose();
    this.stars.material.dispose();
    this.lightning.dispose();
  }
}
