import * as THREE from 'three';
import { View, INNER_ZONES, OUTSIDE_ZONES, insideRotunda, insidePassage } from './view.js';
import { SunShadow } from './shadow.js';
import * as PASS from './passes.js';

const HALF = THREE.HalfFloatType;
const PROBE_POSITION = new THREE.Vector3(0, 9, 0);
const BLOOM_LEVELS = 7;
const MIN_PIXELS = 0.8;
const FULLSCREEN_VERTEX = 'out vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';

export const QUALITY = {
  low: { textures: 0.5, shadow: 2048, scale: 0.66, mirror: 0, probe: 64, taps: 6, volumeSteps: 10, pixelError: 3, maxPixels: 1280 * 720 },
  medium: { textures: 0.7, shadow: 2048, scale: 0.8, mirror: 0.4, probe: 128, taps: 8, volumeSteps: 16, pixelError: 2, maxPixels: 1920 * 1080 },
  high: { textures: 1, shadow: 4096, scale: 1, mirror: 0.5, probe: 128, taps: 12, volumeSteps: 24, pixelError: 1.2, maxPixels: 2560 * 1440 },
  ultra: { textures: 1, shadow: 8192, scale: 1, mirror: 0.75, probe: 256, taps: 20, volumeSteps: 36, pixelError: 0.7, maxPixels: 3840 * 2160 },
};

class Quad {
  constructor(renderer) {
    this.renderer = renderer;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    this.mesh = new THREE.Mesh(geometry);
    this.mesh.frustumCulled = false;
    this.scene = new THREE.Scene();
    this.scene.matrixWorldAutoUpdate = false;
    this.scene.add(this.mesh);
    this.camera = new THREE.Camera();
  }

  draw(material, target) {
    this.mesh.material = material;
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.scene, this.camera);
  }
}

function pass(fragmentShader, uniforms, extra = {}) {
  return new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: FULLSCREEN_VERTEX, fragmentShader, uniforms, depthTest: false, depthWrite: false, ...extra });
}

function colorTarget(width, height, options = {}) {
  return new THREE.WebGLRenderTarget(width, height, { type: HALF, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...options });
}

function halton(index, base) {
  let result = 0;
  let f = 1;
  for (let i = index; i > 0; i = Math.floor(i / base)) {
    f /= base;
    result += f * (i % base);
  }
  return result;
}

export class Pipeline {
  constructor(renderer, scene, model, uniforms, sky, qualityName) {
    Object.assign(this, { renderer, scene, model, uniforms, sky });
    renderer.autoClear = false;
    this.quality = QUALITY[qualityName];
    this.quad = new Quad(renderer);
    this.frame = 0;
    this.renderScale = this.quality.scale;
    this.transparent = new THREE.Scene();
    this.effects = new THREE.Scene();
    this.overlay = new THREE.Scene();
    this.backdrop = new THREE.Scene();
    this.backdrop.add(sky.background);
    this.shadow = new SunShadow(renderer, model, uniforms, this.quality.shadow);
    this.mainView = new View('gbuffer', { pixelError: this.quality.pixelError, minPixels: MIN_PIXELS });
    this.mirrorView = new View('forward', { pixelError: this.quality.pixelError * 2.5, minPixels: MIN_PIXELS * 4 });
    this.probeView = new View('forward', { forceLevel: 2 });
    this.mirrorCamera = new THREE.PerspectiveCamera();
    this.probeCamera = new THREE.PerspectiveCamera(90, 1, 0.2, 200);
    this.inverseViewProjection = new THREE.Matrix4();
    this.viewProjection = new THREE.Matrix4();
    this.previousViewProjection = new THREE.Matrix4();
    this.lastMatrix = new THREE.Matrix4();
    this.probeQueue = [];
    this.reset = 2;
    this.stats = { triangles: 0 };
    this.#materials();
    this.#probeTarget();
    this.exposure = [0, 1].map(() => colorTarget(1, 1, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }));
    this.exposureReady = false;
  }

  #materials() {
    const shared = this.uniforms;
    const planes = { value: new THREE.Vector2() };
    const depth = { value: null };
    const eye = { value: new THREE.Vector3() };
    const inverse = { value: this.inverseViewProjection };
    const frame = { value: 0 };
    this.common = { planes, depth, eye, inverse, frame };
    shared.uSceneDepth = depth;
    shared.uMirrorY = { value: 0 };
    shared.uClipY = { value: -1000 };
    const link = (own) => Object.assign(Object.create(null), shared, this.sky.uniforms, { uDepth: depth, uInverseViewProjection: inverse, uEye: eye, uPlanes: planes, uFrame: frame }, own);

    this.occlusionPass = pass(PASS.OCCLUSION, link({ uNormalMap: { value: null }, uInverseProjection: { value: new THREE.Matrix4() }, uViewMatrix: { value: new THREE.Matrix4() }, uTexel: { value: new THREE.Vector2() }, uProjectionScale: { value: 1 } }));
    this.occlusionBlur = pass(PASS.OCCLUSION_BLUR, link({ uSource: { value: null }, uTexel: { value: new THREE.Vector2() } }));
    this.lightingPass = pass(PASS.lighting(this.sky.glsl), link({
      uG0: { value: null }, uG1: { value: null }, uG2: { value: null }, uOcclusion: { value: null },
      uProbe: { value: null }, uProbePosition: { value: PROBE_POSITION }, uProbeLevels: { value: 7 },
      uMirror: { value: null }, uMirrorMatrix: { value: new THREE.Matrix4() }, uMirrorEye: { value: new THREE.Vector3() }, uMirrorInfo: { value: new THREE.Vector3() },
      uFlatLight: { value: new THREE.Color() }, uFlash: { value: 0 }, uFlashDir: { value: new THREE.Vector3(0, 1, 0) }, uShadowTaps: { value: this.quality.taps }, uOpened: { value: 0 }, uNearLamps: { value: 0 },
    }), { depthTest: true, depthWrite: true, depthFunc: THREE.AlwaysDepth });
    this.volumePass = pass(PASS.VOLUME, link({
      uDust: { value: 0.006 }, uHazeDensity: { value: 0.0001 }, uFogDensity: { value: 0 }, uFogHeight: { value: 40 }, uEyeInner: { value: 0 },
      uHorizonSun: { value: new THREE.Color() }, uHorizonAnti: { value: new THREE.Color() }, uCloudPass: { value: 1 }, uSteps: { value: this.quality.volumeSteps }, uNoise3: { value: smokeTexture() },
    }));
    this.volumeComposite = pass(PASS.VOLUME_COMPOSITE, link({ uSource: { value: null }, uTexel: { value: new THREE.Vector2() } }), {
      transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.SrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    });
    this.temporalPass = pass(PASS.TEMPORAL, link({ uSource: { value: null }, uHistory: { value: null }, uReproject: { value: new THREE.Matrix4() }, uTexel: { value: new THREE.Vector2() }, uJitter: { value: new THREE.Vector2() }, uReset: { value: 1 }, uStill: { value: 0 } }));
    this.sharpenPass = pass(PASS.SHARPEN, { uSource: { value: null }, uTexel: { value: new THREE.Vector2() }, uSharpness: { value: 0.22 } });
    this.bloomDown = pass(PASS.BLOOM_DOWN, { uSource: { value: null }, uTexel: { value: new THREE.Vector2() }, uFirst: { value: 0 } });
    this.bloomUp = pass(PASS.BLOOM_UP, { uSource: { value: null }, uTexel: { value: new THREE.Vector2() }, uWeight: { value: 0.5 } }, {
      transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    });
    this.exposurePass = pass(PASS.EXPOSURE, { uSource: { value: null }, uPrevious: { value: null }, uAdapt: { value: 0 }, uCompensation: { value: 0 }, uRange: { value: new THREE.Vector2(-5, 9) } });
    this.finishPass = pass(PASS.FINISH, { uSource: { value: null }, uBloom: { value: null }, uExposure: { value: null }, uBloomAmount: { value: 0.045 }, uTime: shared.uTime, uVignette: { value: 0.35 }, uGrain: { value: 0.018 }, uFade: { value: 1 }, uNight: { value: 0 }, uGloom: { value: 0 } });
  }

  #probeTarget() {
    this.probe?.dispose();
    const size = this.quality.probe;
    this.probe = new THREE.WebGLCubeRenderTarget(size, { type: HALF, generateMipmaps: false, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true });
    this.probe.texture.mipmaps = [];
    this.lightingPass.uniforms.uProbe.value = this.probe.texture;
    this.lightingPass.uniforms.uProbeLevels.value = Math.log2(size) - 0.5;
    this.probeQueue = [0, 1, 2, 3, 4, 5];
  }

  async compile() {
    const names = ['occlusionPass', 'occlusionBlur', 'lightingPass', 'volumePass', 'volumeComposite', 'temporalPass', 'sharpenPass', 'bloomDown', 'bloomUp', 'exposurePass', 'finishPass'];
    const scene = new THREE.Scene();
    for (const name of names) scene.add(new THREE.Mesh(this.quad.mesh.geometry, this[name]));
    await Promise.all([scene, this.transparent, this.effects, this.overlay].map((s) => this.renderer.compileAsync(s, this.probeCamera)));
  }

  setQuality(name) {
    this.quality = QUALITY[name];
    this.renderScale = this.quality.scale;
    this.mainView.pixelError = this.quality.pixelError;
    this.mirrorView.pixelError = this.quality.pixelError * 2.5;
    this.lightingPass.uniforms.uShadowTaps.value = this.quality.taps;
    this.volumePass.uniforms.uSteps.value = this.quality.volumeSteps;
    this.shadow.resize(this.quality.shadow);
    this.#probeTarget();
    this.width = 0;
  }

  resize(cssWidth, cssHeight, pixelRatio) {
    this.outputWidth = Math.max(1, Math.round(cssWidth * pixelRatio));
    this.outputHeight = Math.max(1, Math.round(cssHeight * pixelRatio));
    const budget = Math.min(1, Math.sqrt(this.quality.maxPixels / (this.outputWidth * this.outputHeight)));
    const scale = this.renderScale * budget;
    const width = Math.max(2, Math.round((this.outputWidth * scale) / 2) * 2);
    const height = Math.max(2, Math.round((this.outputHeight * scale) / 2) * 2);
    if (width === this.width && height === this.height) return;
    Object.assign(this, { width, height });
    this.#dispose();
    const half = [width / 2, height / 2];
    const depthTexture = new THREE.DepthTexture(width, height, THREE.FloatType);
    this.gbuffer = new THREE.WebGLRenderTarget(width, height, { count: 3, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthTexture });
    this.occlusion = [0, 1].map(() => colorTarget(...half, { type: THREE.UnsignedByteType, format: THREE.RedFormat }));
    this.color = colorTarget(width, height, { depthBuffer: true });
    this.volume = colorTarget(...half);
    this.history = [0, 1].map(() => colorTarget(width, height));
    this.post = colorTarget(width, height);
    this.bloom = Array.from({ length: BLOOM_LEVELS }, (_, k) => colorTarget(Math.max(1, width >> (k + 1)), Math.max(1, height >> (k + 1))));
    if (this.quality.mirror > 0) this.mirror = colorTarget(Math.round(width * this.quality.mirror), Math.round(height * this.quality.mirror), { depthBuffer: true, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    this.common.depth.value = depthTexture;
    this.uniforms.uResolution.value.set(width, height);
    this.reset = 2;
  }

  #dispose() {
    for (const target of [this.gbuffer, this.color, this.volume, this.post, this.mirror, ...(this.occlusion ?? []), ...(this.history ?? []), ...(this.bloom ?? [])]) target?.dispose();
    this.gbuffer?.depthTexture?.dispose();
    this.mirror = null;
  }

  invalidateProbe() {
    if (this.probeQueue.length === 0) this.probeQueue = [0, 1, 2, 3, 4, 5];
    else this.probeAgain = true;
  }

  render(camera, state) {
    this.frame++;
    const { renderer } = this;
    camera.updateMatrixWorld();
    const eyeInner = insideRotunda(camera.position) || insidePassage(camera.position);
    const seesInside = eyeInner || (camera.position.z > 24 && camera.position.y < 24) || camera.position.y > 44;
    this.stats.triangles = 0;

    const unseen = seesInside || state.open ? [] : INNER_ZONES;
    this.shadow.update(this.scene, state.lightDir, [state.hidden, ...unseen].join(' '));
    this.#renderProbe(state, eyeInner || seesInside);
    this.#renderMirror(camera, state, eyeInner);

    const { jitter, still } = this.#jitter(camera);
    this.#renderSurfaces(camera, state);
    this.#renderOcclusion(camera);
    this.#renderLighting(camera, state, eyeInner);
    this.#renderVolume(state, eyeInner);
    this.#resolve(jitter, still);
    camera.clearViewOffset();
    camera.updateProjectionMatrix();
    this.#finish(camera, state);
    renderer.setRenderTarget(null);
  }

  #jitter(camera) {
    const k = (this.frame % 32) + 1;
    const jitter = new THREE.Vector2(halton(k, 2) - 0.5, halton(k, 3) - 0.5);
    camera.updateProjectionMatrix();
    this.viewProjection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    camera.projectionMatrix.elements[8] += (jitter.x * 2) / this.width;
    camera.projectionMatrix.elements[9] += (jitter.y * 2) / this.height;
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    this.inverseViewProjection.multiplyMatrices(camera.matrixWorld, camera.projectionMatrixInverse);
    const still = this.lastMatrix.equals(this.viewProjection);
    this.lastMatrix.copy(this.viewProjection);
    this.stillFrames = still ? (this.stillFrames ?? 0) + 1 : 0;
    this.common.frame.value = this.frame;
    this.common.eye.value.copy(camera.position);
    this.common.planes.value.set(camera.near, camera.far);
    return { jitter, still: Math.min(this.stillFrames / 12, 1) };
  }

  #hidden(view, state) {
    view.hidden = new Set(state.hidden.split(' ').filter(Boolean));
  }

  #renderSurfaces(camera, state) {
    const { renderer, mainView } = this;
    this.#hidden(mainView, state);
    mainView.aim(camera, this.height, state.open);
    this.stats.triangles += this.model.select(mainView);
    renderer.setRenderTarget(this.gbuffer);
    renderer.clear(true, true, false);
    renderer.render(this.scene, camera);
  }

  #renderOcclusion(camera) {
    const own = this.occlusionPass.uniforms;
    own.uNormalMap.value = this.gbuffer.textures[1];
    own.uInverseProjection.value.copy(camera.projectionMatrixInverse);
    own.uViewMatrix.value.copy(camera.matrixWorldInverse);
    own.uTexel.value.set(2 / this.width, 2 / this.height);
    own.uProjectionScale.value = camera.projectionMatrix.elements[5] * 0.5;
    this.quad.draw(this.occlusionPass, this.occlusion[0]);
    this.occlusionBlur.uniforms.uSource.value = this.occlusion[0].texture;
    this.occlusionBlur.uniforms.uTexel.value.set(2 / this.width, 2 / this.height);
    this.quad.draw(this.occlusionBlur, this.occlusion[1]);
  }

  #renderLighting(camera, state) {
    const { renderer } = this;
    const own = this.lightingPass.uniforms;
    [own.uG0.value, own.uG1.value, own.uG2.value] = this.gbuffer.textures;
    own.uOcclusion.value = this.occlusion[1].texture;
    own.uFlatLight.value.copy(state.flatLight);
    own.uFlash.value = state.flash;
    own.uOpened.value = state.opened;
    own.uNearLamps.value = state.nearLamps;
    own.uFlashDir.value.copy(state.flashDir);
    renderer.setRenderTarget(this.color);
    renderer.clear(true, true, false);
    this.quad.draw(this.lightingPass, this.color);
    renderer.render(this.backdrop, camera);
    renderer.render(this.transparent, camera);
  }

  #renderVolume(state, eyeInner) {
    const own = this.volumePass.uniforms;
    own.uEyeInner.value = eyeInner ? 1 : 0;
    own.uDust.value = state.dust;
    own.uHazeDensity.value = state.haze;
    own.uFogDensity.value = state.fog;
    own.uHorizonSun.value.copy(state.horizonSun);
    own.uHorizonAnti.value.copy(state.horizonAnti);
    own.uCloudPass.value = state.cloudPass;
    this.quad.draw(this.volumePass, this.volume);
    this.volumeComposite.uniforms.uSource.value = this.volume.texture;
    this.volumeComposite.uniforms.uTexel.value.set(2 / this.width, 2 / this.height);
    this.quad.draw(this.volumeComposite, this.color);
  }

  #resolve(jitter, still) {
    const own = this.temporalPass.uniforms;
    const [target, source] = this.frame % 2 ? this.history : [this.history[1], this.history[0]];
    own.uSource.value = this.color.texture;
    own.uHistory.value = source.texture;
    own.uTexel.value.set(1 / this.width, 1 / this.height);
    own.uJitter.value.set(-jitter.x, -jitter.y);
    own.uReproject.value.multiplyMatrices(this.previousViewProjection, this.inverseViewProjection);
    own.uReset.value = this.reset > 0 ? 1 : 0;
    own.uStill.value = still;
    this.quad.draw(this.temporalPass, target);
    this.previousViewProjection.copy(this.viewProjection);
    this.reset = Math.max(0, this.reset - 1);
    this.sharpenPass.uniforms.uSource.value = target.texture;
    this.sharpenPass.uniforms.uTexel.value.set(1 / this.width, 1 / this.height);
    this.quad.draw(this.sharpenPass, this.post);
  }

  #finish(camera, state) {
    const { renderer } = this;
    renderer.setRenderTarget(this.post);
    renderer.render(this.effects, camera);
    let source = this.post;
    this.bloom.forEach((target, k) => {
      this.bloomDown.uniforms.uSource.value = source.texture;
      this.bloomDown.uniforms.uTexel.value.set(1 / source.width, 1 / source.height);
      this.bloomDown.uniforms.uFirst.value = k === 0 ? 0.15 : 0;
      this.quad.draw(this.bloomDown, target);
      source = target;
    });
    this.#measure(state);
    for (let k = BLOOM_LEVELS - 1; k > 0; k--) {
      this.bloomUp.uniforms.uSource.value = this.bloom[k].texture;
      this.bloomUp.uniforms.uTexel.value.set(1 / this.bloom[k].width, 1 / this.bloom[k].height);
      this.bloomUp.uniforms.uWeight.value = 0.62;
      this.quad.draw(this.bloomUp, this.bloom[k - 1]);
    }
    const own = this.finishPass.uniforms;
    own.uSource.value = this.post.texture;
    own.uBloom.value = this.bloom[0].texture;
    own.uExposure.value = this.exposure[0].texture;
    own.uBloomAmount.value = state.bloom;
    own.uFade.value = state.fade;
    own.uNight.value = state.night;
    own.uGloom.value = state.gloom;
    this.quad.draw(this.finishPass, null);
    renderer.render(this.overlay, camera);
  }

  #measure(state) {
    const own = this.exposurePass.uniforms;
    own.uSource.value = this.bloom[3].texture;
    own.uPrevious.value = this.exposure[0].texture;
    own.uAdapt.value = this.exposureReady ? state.dt * 2.2 : 10;
    own.uCompensation.value = state.exposure;
    this.quad.draw(this.exposurePass, this.exposure[1]);
    this.exposure.reverse();
    this.exposureReady = this.frame > 6 && !state.snapExposure;
  }

  #renderMirror(camera, state, eyeInner) {
    const own = this.lightingPass.uniforms;
    const level = eyeInner ? 0 : -0.45;
    this.uniforms.uMirrorY.value = level;
    const active = this.mirror && camera.position.y > level + 0.05 && !state.open && (eyeInner ? camera.position.y < 40 : state.wet > 0.08 && camera.position.y < 60);
    own.uMirrorInfo.value.set(this.mirror?.width ?? 1, this.mirror?.height ?? 1, active ? 1 : 0);
    if (!active) return;
    const { renderer, mirrorCamera, mirrorView } = this;
    const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
    const up = new THREE.Vector3(0, 1, 0).applyQuaternion(camera.quaternion);
    forward.y *= -1;
    up.y *= -1;
    mirrorCamera.position.set(camera.position.x, 2 * level - camera.position.y, camera.position.z);
    mirrorCamera.up.copy(up);
    mirrorCamera.lookAt(forward.add(mirrorCamera.position));
    mirrorCamera.near = camera.near;
    mirrorCamera.far = camera.far;
    mirrorCamera.fov = camera.fov;
    mirrorCamera.aspect = camera.aspect;
    mirrorCamera.updateProjectionMatrix();
    mirrorCamera.updateMatrixWorld(true);
    this.uniforms.uClipY.value = level + 0.02;
    this.#hidden(mirrorView, state);
    for (const zone of eyeInner ? OUTSIDE_ZONES : [...INNER_ZONES, 'grass']) mirrorView.hidden.add(zone);
    mirrorView.aim(mirrorCamera, this.mirror.height, true);
    this.stats.triangles += this.model.select(mirrorView);
    renderer.setRenderTarget(this.mirror);
    renderer.setClearColor(0x000000, 0);
    renderer.clear(true, true, false);
    renderer.setClearColor(0x000000, 1);
    this.mirror.texture.generateMipmaps = eyeInner;
    renderer.render(this.scene, mirrorCamera);
    if (!eyeInner) {
      this.mirror.texture.generateMipmaps = true;
      renderer.render(this.backdrop, mirrorCamera);
    }
    this.uniforms.uClipY.value = -1000;
    own.uMirror.value = this.mirror.texture;
    own.uMirrorEye.value.copy(mirrorCamera.position);
    own.uMirrorMatrix.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(mirrorCamera.projectionMatrix).multiply(mirrorCamera.matrixWorldInverse);
  }

  #renderProbe(state, useful) {
    if (this.probeHidden !== state.hidden) this.invalidateProbe();
    this.probeHidden = state.hidden;
    if (!useful || this.probeQueue.length === 0) return;
    const face = this.probeQueue.shift();
    const { renderer, probeCamera, probeView } = this;
    const [direction, up] = CUBE_FACES[face];
    probeCamera.position.copy(PROBE_POSITION);
    probeCamera.up.copy(up);
    probeCamera.lookAt(direction.clone().add(PROBE_POSITION));
    probeCamera.updateMatrixWorld(true);
    probeView.hidden = new Set([...OUTSIDE_ZONES, ...state.hidden.split(' ')]);
    probeView.aim(probeCamera, this.quality.probe, true);
    this.model.select(probeView);
    renderer.setRenderTarget(this.probe, face);
    const zenith = this.uniforms.uSkyLobe.value[2];
    const grey = (zenith.r + zenith.g + zenith.b) / 3;
    renderer.setClearColor(new THREE.Color(grey, grey, grey).lerp(zenith, 0.4).multiplyScalar(0.8), 1);
    renderer.clear(true, true, false);
    renderer.setClearColor(0x000000, 1);
    this.probe.texture.generateMipmaps = true;
    renderer.render(this.scene, probeCamera);
    if (this.probeQueue.length === 0 && this.probeAgain) {
      this.probeAgain = false;
      this.probeQueue = [0, 1, 2, 3, 4, 5];
    }
  }

  debugTexture(name) {
    return { ao: this.occlusion[1].texture, albedo: this.gbuffer.textures[0], normal: this.gbuffer.textures[1], misc: this.gbuffer.textures[2], mirror: this.mirror?.texture, volume: this.volume.texture, color: this.color.texture }[name];
  }
}

const CUBE_FACES = [
  [[1, 0, 0], [0, -1, 0]], [[-1, 0, 0], [0, -1, 0]], [[0, 1, 0], [0, 0, 1]],
  [[0, -1, 0], [0, 0, -1]], [[0, 0, 1], [0, -1, 0]], [[0, 0, -1], [0, -1, 0]],
].map((pair) => pair.map((v) => new THREE.Vector3(...v)));

function smokeTexture(size = 32) {
  const data = new Uint8Array(size ** 3);
  let seed = 9;
  const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const octaves = [4, 8, 16].map((cells) => ({ cells, grid: Float32Array.from({ length: cells ** 3 }, random) }));
  const smooth = (t) => t * t * (3 - 2 * t);
  const sample = ({ cells, grid }, x, y, z) => {
    const p = [x, y, z].map((v) => (v / size) * cells);
    const i = p.map(Math.floor);
    const f = p.map((v, k) => smooth(v - i[k]));
    let sum = 0;
    for (let c = 0; c < 8; c++) {
      const o = [c & 1, (c >> 1) & 1, (c >> 2) & 1];
      const w = o.reduce((product, bit, k) => product * (bit ? f[k] : 1 - f[k]), 1);
      sum += w * grid[((i[0] + o[0]) % cells) + cells * (((i[1] + o[1]) % cells) + cells * ((i[2] + o[2]) % cells))];
    }
    return sum;
  };
  for (let z = 0, at = 0; z < size; z++) for (let y = 0; y < size; y++) for (let x = 0; x < size; x++, at++) {
    data[at] = 255 * (sample(octaves[0], x, y, z) * 0.55 + sample(octaves[1], x, y, z) * 0.3 + sample(octaves[2], x, y, z) * 0.15);
  }
  const texture = new THREE.Data3DTexture(data, size, size, size);
  texture.format = THREE.RedFormat;
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  texture.wrapS = texture.wrapT = texture.wrapR = THREE.RepeatWrapping;
  texture.unpackAlignment = 1;
  texture.needsUpdate = true;
  return texture;
}
