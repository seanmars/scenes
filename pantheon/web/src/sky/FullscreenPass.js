import { BufferGeometry, Camera, Float32BufferAttribute, GLSL3, Mesh, NoBlending, ShaderMaterial } from 'three';

const camera = new Camera();

export function createTriangle() {
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  return geometry;
}

const triangle = createTriangle();

const vertexShader = `
out vec2 vUv;
void main() {
  vUv = position.xy * 0.5 + 0.5;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}`;

export class FullscreenPass {
  constructor(fragmentShader, uniforms, defines = {}) {
    this.uniforms = uniforms;
    this.material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader,
      fragmentShader,
      uniforms,
      defines,
      depthTest: false,
      depthWrite: false,
      blending: NoBlending,
    });
    this.mesh = new Mesh(triangle, this.material);
    this.mesh.frustumCulled = false;
  }

  compile(renderer) {
    return renderer.compileAsync(this.mesh, camera);
  }

  render(renderer, target, layer = 0) {
    renderer.setRenderTarget(target, layer);
    renderer.render(this.mesh, camera);
  }

  dispose() {
    this.material.dispose();
  }
}
