import * as THREE from 'three';
import { View } from './view.js';

const NEAR = { centre: new THREE.Vector3(0, 19, 10), radius: 50 };
const FAR = { centre: new THREE.Vector3(0, 8, 28), radius: 135 };
const TO_TEXTURE = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);

export class SunShadow {
  constructor(renderer, model, uniforms, size) {
    this.renderer = renderer;
    this.model = model;
    this.uniforms = uniforms;
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 2);
    this.views = [new View('shadow', { forceLevel: 1 }), new View('shadow', { forceLevel: 2 })];
    this.direction = new THREE.Vector3();
    this.rendered = [new THREE.Vector3(), new THREE.Vector3()];
    this.stamp = ['', ''];
    uniforms.uShadowNear = { value: new THREE.Matrix4() };
    uniforms.uShadowFar = { value: new THREE.Matrix4() };
    uniforms.uShadowNearInfo = { value: new THREE.Vector4() };
    uniforms.uShadowFarInfo = { value: new THREE.Vector4() };
    uniforms.uShadowMap = { value: null };
    uniforms.uLightAngle = { value: 0.0052 };
    this.resize(size);
  }

  resize(size) {
    this.target?.dispose();
    this.size = size;
    this.target = new THREE.WebGLRenderTarget(size * 2, size, { count: 1, format: THREE.RedFormat, type: THREE.UnsignedByteType, generateMipmaps: false });
    this.target.depthTexture = new THREE.DepthTexture(size * 2, size, THREE.UnsignedIntType);
    this.target.scissorTest = true;
    this.uniforms.uShadowMap.value = this.target.depthTexture;
    this.stamp = ['', ''];
  }

  update(scene, direction, state) {
    const renderedNear = this.#tile(0, scene, direction, state, 0.0009);
    if (!renderedNear) this.#tile(1, scene, direction, state, 0.004);
  }

  force(scene, direction, state) {
    this.stamp = ['', ''];
    this.#tile(0, scene, direction, state, 0);
    this.#tile(1, scene, direction, state, 0);
  }

  #tile(tile, scene, direction, state, tolerance) {
    if (this.stamp[tile] === state && this.rendered[tile].distanceTo(direction) <= tolerance) return false;
    this.stamp[tile] = state;
    this.rendered[tile].copy(direction);
    const { centre, radius } = tile ? FAR : NEAR;
    const { camera, renderer, target, size } = this;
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
    view.hidden = new Set(state.split(' ').filter(Boolean));
    this.model.select(view.aim(camera, size, true));

    const matrix = (tile ? this.uniforms.uShadowFar : this.uniforms.uShadowNear).value;
    matrix.multiplyMatrices(TO_TEXTURE, camera.projectionMatrix).multiply(camera.matrixWorldInverse);
    const texel = (radius * 2) / size;
    (tile ? this.uniforms.uShadowFarInfo : this.uniforms.uShadowNearInfo).value.set(texel, radius * 2, depth - 1, (tile ? 0.06 : 0.025) / depth + 1e-6);

    target.viewport.set(tile * size, 0, size, size);
    target.scissor.set(tile * size, 0, size, size);
    renderer.setRenderTarget(target);
    renderer.clear(true, true, false);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    return true;
  }
}
