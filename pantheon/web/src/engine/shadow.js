import * as THREE from 'three';
import { SunShaft, View } from './view.js';

const TILES = [
  { centre: new THREE.Vector3(0, 19, 10), radius: 50, bias: 0.025, tolerance: 0.0009 },
  { centre: new THREE.Vector3(0, 8, 28), radius: 135, bias: 0.06, tolerance: 0.004 },
  { centre: new THREE.Vector3(0, 0, 28), radius: 470, bias: 0.5, tolerance: 0.012 },
];
const WIDE = 2;
const TO_TEXTURE = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);

export class SunShadow {
  constructor(renderer, model, uniforms, size) {
    this.renderer = renderer;
    this.model = model;
    this.uniforms = uniforms;
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 2);
    this.views = [1, 2, 2].map((forceLevel) => new View('shadow', { forceLevel }));
    this.rendered = TILES.map(() => new THREE.Vector3());
    uniforms.uShadowMatrix = { value: TILES.map(() => new THREE.Matrix4()) };
    uniforms.uShadowInfo = { value: TILES.map(() => new THREE.Vector4()) };
    uniforms.uShadowMap = { value: null };
    uniforms.uShadowWideMap = { value: null };
    uniforms.uLightAngle = { value: 0.0052 };
    this.resize(size);
  }

  resize(size) {
    this.target?.dispose();
    this.wideTarget?.dispose();
    this.size = size;
    this.target = depthTarget(size * 2, size);
    this.wideTarget = depthTarget(size / 2, size / 2);
    this.uniforms.uShadowMap.value = this.target.depthTexture;
    this.uniforms.uShadowWideMap.value = this.wideTarget.depthTexture;
    this.stamp = TILES.map(() => '');
  }

  update(scene, direction, state) {
    TILES.some((_, tile) => this.#tile(tile, scene, direction, state));
  }

  #tile(tile, scene, direction, state) {
    const { centre, radius, bias, tolerance } = TILES[tile];
    if (this.stamp[tile] === state && this.rendered[tile].distanceTo(direction) <= tolerance) return false;
    this.stamp[tile] = state;
    this.rendered[tile].copy(direction);
    const { camera, renderer } = this;
    const wide = tile === WIDE;
    const target = wide ? this.wideTarget : this.target;
    const size = wide ? this.size / 2 : this.size;
    const depth = radius * 2 + 120;
    camera.left = camera.bottom = -radius;
    camera.right = camera.top = radius;
    camera.near = 1;
    camera.far = depth;
    camera.position.copy(centre).addScaledVector(direction, depth - radius);
    camera.up.set(0, 1, 0);
    if (Math.abs(direction.y) > 0.99) camera.up.set(0, 0, 1);
    camera.lookAt(centre);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld(true);

    const view = this.views[tile];
    view.hidden = new Set([...state.split(' '), 'ground', 'grass']);
    view.shaft = new SunShaft(direction.clone());
    this.model.select(view.aim(camera, size, true));

    this.uniforms.uShadowMatrix.value[tile].multiplyMatrices(TO_TEXTURE, camera.projectionMatrix).multiply(camera.matrixWorldInverse);
    const texel = (radius * 2) / size;
    this.uniforms.uShadowInfo.value[tile].set(texel, radius * 2, depth - 1, bias / depth + 1e-6);

    const left = wide ? 0 : tile * size;
    target.viewport.set(left, 0, size, size);
    target.scissor.set(left, 0, size, size);
    renderer.setRenderTarget(target);
    renderer.clear(true, true, false);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    return true;
  }
}

function depthTarget(width, height) {
  const target = new THREE.WebGLRenderTarget(width, height, { count: 1, format: THREE.RedFormat, type: THREE.UnsignedByteType, generateMipmaps: false });
  target.depthTexture = new THREE.DepthTexture(width, height, THREE.UnsignedIntType);
  target.scissorTest = true;
  return target;
}
