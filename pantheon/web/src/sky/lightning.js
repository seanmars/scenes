import { AdditiveBlending, BufferGeometry, DoubleSide, Float32BufferAttribute, GLSL3, LessEqualDepth, Mesh, ShaderMaterial, Vector3 } from 'three';

const MAX_SEGMENTS = 900;
const SOUND_SPEED = 343;

function subdivide(a, b, roughness, depth) {
  if (depth === 0) return [a];
  const length = a.distanceTo(b);
  const middle = a.clone().lerp(b, 0.42 + Math.random() * 0.16);
  middle.x += (Math.random() - 0.5) * length * roughness;
  middle.y += (Math.random() - 0.5) * length * roughness * 0.35;
  middle.z += (Math.random() - 0.5) * length * roughness;
  return [...subdivide(a, middle, roughness, depth - 1), ...subdivide(middle, b, roughness, depth - 1)];
}

export class Lightning {
  constructor() {
    this.flash = 0;
    this.direction = new Vector3(0, 0.3, -1).normalize();
    this.onThunder = null;
    this.strokes = [];
    this.wait = 1.5;
    this.boltLife = 0;
    this.mesh = this.createMesh();
  }

  createMesh() {
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new Float32BufferAttribute(new Float32Array(MAX_SEGMENTS * 18), 3));
    geometry.setAttribute('next', new Float32BufferAttribute(new Float32Array(MAX_SEGMENTS * 18), 3));
    geometry.setAttribute('shape', new Float32BufferAttribute(new Float32Array(MAX_SEGMENTS * 24), 4));
    const material = new ShaderMaterial({
      glslVersion: GLSL3,
      transparent: true,
      blending: AdditiveBlending,
      depthWrite: false,
      depthFunc: LessEqualDepth,
      side: DoubleSide,
      uniforms: { uBolt: { value: 0 }, uAspect: { value: 1.7 }, uFade: { value: 1 } },
      vertexShader: `
in vec3 next;
in vec4 shape;
out float vSide;
out float vGlow;
uniform float uAspect;
void main() {
  vec4 a = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0);
  vec4 b = projectionMatrix * vec4(mat3(viewMatrix) * next, 1.0);
  if (a.w < 0.05 || b.w < 0.05) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  vec2 pa = a.xy / a.w;
  vec2 pb = b.xy / b.w;
  vec2 along = normalize((pb - pa) * vec2(uAspect, 1.0) + 1e-6);
  vec2 normal = vec2(-along.y / uAspect, along.x);
  vec2 p = mix(pa, pb, shape.x) + normal * shape.y * shape.z + along / vec2(uAspect, 1.0) * (shape.x * 2.0 - 1.0) * shape.z * 0.3;
  vSide = shape.y;
  vGlow = shape.w;
  gl_Position = vec4(p, 1.0, 1.0);
}`,
      fragmentShader: `
in float vSide;
in float vGlow;
out vec4 outColor;
uniform float uBolt;
uniform float uFade;
void main() {
  float d = abs(vSide);
  float core = smoothstep(0.42, 0.10, d);
  float halo = pow(1.0 - d, 3.0) * 0.045;
  outColor = vec4(vec3(0.72, 0.80, 1.0) * (core + halo) * vGlow * uBolt * uFade, 1.0);
}`,
    });
    const mesh = new Mesh(geometry, material);
    mesh.frustumCulled = false;
    mesh.renderOrder = -998;
    mesh.visible = false;
    mesh.onBeforeRender = (renderer, scene, camera) => {
      material.uniforms.uAspect.value = camera.projectionMatrix.elements[5] / camera.projectionMatrix.elements[0];
      material.uniformsNeedUpdate = true;
    };
    return mesh;
  }

  buildBolt(azimuth, distance) {
    const base = 1.15;
    const x = Math.sin(azimuth);
    const z = Math.cos(azimuth);
    const start = new Vector3(x * distance, base * 1.35, z * distance);
    const lean = (Math.random() - 0.5) * 1.1;
    const end = new Vector3(x * distance + z * lean, 0, z * distance - x * lean);
    const main = [...subdivide(start, end, 0.36, 7), end];
    const segments = [];
    const addPath = (points, width, glow) => {
      for (let i = 0; i + 1 < points.length; i++) {
        const taper = 1 - 0.6 * i / points.length;
        const emerge = width === 1 ? Math.min((i + 1) / (points.length * 0.22), 1) : 1;
        segments.push([points[i], points[i + 1], width * taper, glow * taper * emerge]);
      }
    };
    addPath(main, 1, 1);
    const branches = 4 + Math.floor(Math.random() * 5);
    for (let i = 0; i < branches; i++) {
      const root = main[4 + Math.floor(Math.random() * (main.length - 40))];
      const length = (0.18 + Math.random() * 0.5) * root.y;
      const swing = (Math.random() < 0.5 ? -1 : 1) * (0.5 + Math.random() * 0.9);
      const tip = new Vector3(root.x + z * swing * length, root.y - length, root.z - x * swing * length);
      const path = [...subdivide(root, tip, 0.34, 4), tip];
      addPath(path, 0.45, 0.13);
      if (Math.random() < 0.7) {
        const fork = path[5 + Math.floor(Math.random() * 6)];
        const end2 = fork.clone().add(new Vector3(z * swing * -0.2, -0.22, x * swing * 0.2).multiplyScalar(length * 1.6));
        addPath([...subdivide(fork, end2, 0.36, 3), end2], 0.3, 0.06);
      }
    }
    this.writeSegments(segments.slice(0, MAX_SEGMENTS), distance);
  }

  writeSegments(segments, distance) {
    const { position, next, shape } = this.mesh.geometry.attributes;
    const corners = [[0, -1], [1, -1], [1, 1], [0, -1], [1, 1], [0, 1]];
    const size = 0.016 / Math.sqrt(distance);
    segments.forEach(([a, b, width, glow], index) => {
      corners.forEach(([t, side], corner) => {
        const i = index * 6 + corner;
        position.setXYZ(i, a.x, a.y, a.z);
        next.setXYZ(i, b.x, b.y, b.z);
        shape.setXYZW(i, t, side, Math.max(size * width, 0.0042), glow);
      });
    });
    position.needsUpdate = true;
    next.needsUpdate = true;
    shape.needsUpdate = true;
    this.mesh.geometry.setDrawRange(0, segments.length * 6);
  }

  strike(storm, forced = {}) {
    const azimuth = forced.azimuth ?? Math.random() * Math.PI * 2;
    const distance = forced.distance ?? 1.4 + Math.random() ** 1.5 * 7;
    const elevation = Math.atan2(1.5, distance);
    this.direction.set(Math.sin(azimuth) * Math.cos(elevation), Math.sin(elevation), Math.cos(azimuth) * Math.cos(elevation));
    const strength = (0.55 + Math.random() * 0.45) * (0.5 + 0.5 * storm) * 3 / (1 + distance * 0.16);
    const count = 2 + Math.floor(Math.random() * 4);
    let delay = 0;
    this.strokes = Array.from({ length: count }, (_, i) => {
      const stroke = { delay, peak: strength * (i === 0 ? 1 : 0.35 + Math.random() * 0.6), decay: 0.045 + Math.random() * 0.09, age: -delay };
      delay += 0.05 + Math.random() * 0.13;
      return stroke;
    });
    const withBolt = forced.bolt ?? Math.random() < 0.5;
    if (withBolt) this.buildBolt(azimuth, distance);
    this.mesh.visible = withBolt;
    this.onThunder?.(distance * 1000 / SOUND_SPEED, Math.min(strength / 3 * 1.4, 1));
  }

  update(dt, storm, fade) {
    this.wait -= dt * storm;
    if (this.wait <= 0 && storm > 0.15) {
      this.wait = 2.5 + -Math.log(1 - Math.random() * 0.98) * 5;
      this.strike(storm);
    }
    let flash = 0;
    let alive = false;
    for (const stroke of this.strokes) {
      stroke.age += dt;
      if (stroke.age < 0) { alive = true; continue; }
      const level = stroke.peak * Math.exp(-stroke.age / stroke.decay);
      if (level > 0.002) alive = true;
      flash += level;
    }
    this.flash = Math.min(flash, 3);
    if (!alive) this.mesh.visible = false;
    const uniforms = this.mesh.material.uniforms;
    uniforms.uBolt.value = this.flash * 60;
    uniforms.uFade.value = fade;
  }

  dispose() {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}
