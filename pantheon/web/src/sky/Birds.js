import {
  Color, DoubleSide, Float32BufferAttribute, GLSL3, Group, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial, Vector3,
} from 'three';

const FLOCKS = 6;
const COUNT = 46;

const saturate = (x) => Math.min(Math.max(x, 0), 1);
const smoothstep = (a, b, x) => { const t = saturate((x - a) / (b - a)); return t * t * (3 - 2 * t); };

function createSwiftGeometry() {
  const body = [
    [0, 0.004, 0.085], [0.016, 0.004, 0.045], [0, 0.020, 0.040],
    [0, 0.004, 0.085], [0, 0.020, 0.040], [-0.016, 0.004, 0.045],
    [0.016, 0.004, 0.045], [0.010, 0.002, -0.045], [0, 0.016, -0.020],
    [0.016, 0.004, 0.045], [0, 0.016, -0.020], [0, 0.020, 0.040],
    [-0.016, 0.004, 0.045], [0, 0.020, 0.040], [0, 0.016, -0.020],
    [-0.016, 0.004, 0.045], [0, 0.016, -0.020], [-0.010, 0.002, -0.045],
    [0, 0.004, 0.085], [-0.016, 0.004, 0.045], [0.016, 0.004, 0.045],
    [0.016, 0.004, 0.045], [-0.016, 0.004, 0.045], [0.010, 0.002, -0.045],
    [-0.016, 0.004, 0.045], [-0.010, 0.002, -0.045], [0.010, 0.002, -0.045],
    [0.010, 0.004, -0.040], [0.026, 0.002, -0.098], [0, 0.004, -0.066],
    [-0.010, 0.004, -0.040], [0, 0.004, -0.066], [-0.026, 0.002, -0.098],
    [0.010, 0.004, -0.040], [0, 0.004, -0.066], [-0.010, 0.004, -0.040],
  ];
  const leading = [[0.012, 0.048], [0.070, 0.056], [0.130, 0.024], [0.205, -0.062]];
  const trailing = [[0.012, 0.000], [0.070, 0.012], [0.130, -0.012], [0.205, -0.062]];
  const wings = [];
  for (const side of [1, -1]) {
    for (let i = 0; i < 3; i++) {
      const a = [side * leading[i][0], 0.008, leading[i][1]];
      const b = [side * leading[i + 1][0], 0.008, leading[i + 1][1]];
      const c = [side * trailing[i][0], 0.008, trailing[i][1]];
      const d = [side * trailing[i + 1][0], 0.008, trailing[i + 1][1]];
      wings.push(a, b, c, b, d, c);
    }
  }
  const geometry = new InstancedBufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute([...body, ...wings].flat(), 3));
  geometry.setAttribute('wing', new Float32BufferAttribute([...body.map(() => 0), ...wings.map(([x]) => x / 0.205)], 1));
  return geometry;
}

function createFlight() {
  const flock = [];
  const bird = [];
  for (let i = 0; i < COUNT; i++) {
    const group = Math.floor(FLOCKS * (i / COUNT) ** 1.3);
    flock.push(group, 0.75 + 0.5 * Math.random());
    bird.push(Math.random(), Math.random(), Math.random(), Math.random());
  }
  return { flock: new Float32Array(flock), bird: new Float32Array(bird) };
}

const vertexShader = `
in float wing;
in vec2 flock;
in vec4 bird;
uniform float uTime;
uniform vec3 uCentre;
out vec3 vNormal;
out float vHeight;

vec3 pathAt(float t) {
  float g = flock.x;
  float direction = mod(g, 2.0) < 0.5 ? 1.0 : -1.0;
  float radius = 26.0 + 9.0 * mod(g * 2.0, 6.0);
  float rate = direction * 14.0 / radius;
  float lag = bird.x * 1.15 * direction;
  float a = t * rate + g * 2.17 - lag;
  float breathe = 1.0 + 0.24 * sin(t * 0.13 + g * 1.9) + 0.10 * sin(t * 0.41 + g + bird.x * 1.4);
  vec3 p = vec3(cos(a) * radius * breathe, 0.0, sin(a) * radius * breathe * 0.82);
  p.xz += vec2(sin(t * 0.057 + g * 1.3), cos(t * 0.071 + g * 2.1)) * 17.0;
  p.y = 10.0 + 6.0 * mod(g * 3.0, 5.0) + 9.0 * sin(t * 0.17 + g * 2.6) + 4.0 * sin(a * 2.0 + g);
  float loose = 2.4 + 3.0 * bird.w;
  p += vec3(sin(t * (0.53 + 0.3 * bird.y) + bird.z * 40.0), 0.75 * sin(t * (0.67 + 0.3 * bird.z) + bird.w * 40.0), cos(t * (0.59 + 0.3 * bird.w) + bird.y * 40.0)) * loose;
  p.y = max(p.y, 3.5 + 0.8 * abs(p.y) * step(p.y, 0.0));
  return uCentre + p;
}

void main() {
  float t = uTime + bird.y * 0.6;
  vec3 before = pathAt(t - 0.14);
  vec3 here = pathAt(t);
  vec3 after = pathAt(t + 0.14);
  vec3 forward = normalize(after - before);
  vec3 turn = (after + before - 2.0 * here) / (0.14 * 0.14);
  vec3 lift = normalize(vec3(0.0, 9.8, 0.0) + (turn - forward * dot(turn, forward)) * 1.1);
  vec3 right = normalize(cross(lift, forward));
  vec3 up = cross(forward, right);
  float burst = smoothstep(-0.15, 0.35, sin(uTime * (0.8 + bird.z * 0.7) + bird.x * 30.0));
  float beat = sin(uTime * (46.0 + 9.0 * bird.w) + bird.y * 6.28);
  float angle = mix(-0.10, 0.62 * beat + 0.10, burst) * (0.45 + 0.55 * abs(wing));
  vec3 q = position;
  float span = abs(q.x);
  float s = sign(q.x) * step(0.001, abs(wing));
  if (abs(wing) > 0.0) {
    q.x = s * span * cos(angle);
    q.y += span * sin(angle);
  }
  q *= flock.y * 1.12;
  vec3 world = here + right * q.x + up * q.y + forward * q.z;
  vNormal = normalize(up - right * s * sin(angle));
  vHeight = q.y;
  gl_Position = projectionMatrix * viewMatrix * vec4(world, 1.0);
}`;

const fragmentShader = `
in vec3 vNormal;
in float vHeight;
uniform vec3 uSunLight;
uniform vec3 uSkyLight;
uniform vec3 uSunDir;
layout(location = 0) out vec4 outColor;
void main() {
  vec3 n = normalize(vNormal);
  float through = 0.12 * abs(dot(n, uSunDir));
  vec3 light = uSunLight * (max(dot(n, uSunDir), 0.0) + through) * 0.318 + uSkyLight * (0.65 + 0.35 * n.y);
  outColor = vec4(vec3(0.052, 0.045, 0.040) * light, 1.0);
}`;

export class Birds {
  constructor() {
    const geometry = createSwiftGeometry();
    const { flock, bird } = createFlight();
    geometry.setAttribute('flock', new InstancedBufferAttribute(flock, 2));
    geometry.setAttribute('bird', new InstancedBufferAttribute(bird, 4));
    geometry.instanceCount = COUNT;
    this.uniforms = {
      uTime: { value: 0 },
      uCentre: { value: new Vector3(0, 46, 4) },
      uSunLight: { value: new Color() },
      uSkyLight: { value: new Color() },
      uSunDir: { value: new Vector3(0, 1, 0) },
    };
    this.material = new ShaderMaterial({ glslVersion: GLSL3, vertexShader, fragmentShader, uniforms: this.uniforms, side: DoubleSide });
    this.mesh = new Mesh(geometry, this.material);
    this.mesh.frustumCulled = false;
    this.group = new Group();
    this.group.name = 'Birds';
    this.group.add(this.mesh);
    this.level = 0;
  }

  update(dt, env) {
    const { weather, sunDir } = env;
    this.uniforms.uTime.value = (this.uniforms.uTime.value + dt) % 7200;
    this.uniforms.uSunDir.value.copy(sunDir);
    const day = smoothstep(-0.11, 0.12, sunDir.y);
    const low = 1 - smoothstep(0, 0.35, sunDir.y);
    this.uniforms.uSunLight.value.setRGB(9.5, 8.6 - 3.5 * low, 7.2 - 5.4 * low).multiplyScalar(smoothstep(-0.01, 0.16, sunDir.y) * (1 - 0.9 * weather.cloudCover ** 3));
    this.uniforms.uSkyLight.value.setRGB(0.42, 0.50, 0.62).multiplyScalar(0.02 + day);
    const dry = 1 - smoothstep(0.05, 0.25, Math.max(weather.rain, weather.snow, weather.storm, weather.fog));
    const evening = smoothstep(-0.10, -0.02, sunDir.y) * (1 - 0.45 * smoothstep(0.35, 0.75, sunDir.y));
    const target = dry * evening;
    this.level += (target - this.level) * Math.min(dt * 0.6, 1);
    this.mesh.geometry.instanceCount = Math.round(COUNT * this.level);
    this.group.visible = this.mesh.geometry.instanceCount > 0;
  }

  dispose() {
    this.mesh.geometry.dispose();
    this.material.dispose();
  }
}
