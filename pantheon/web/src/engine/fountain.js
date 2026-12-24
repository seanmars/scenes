import * as THREE from 'three';
import { COMMON } from './glsl.js';

const SEGMENTS = 22;
const GRAVITY = 9.81;

const VERTEX = /* glsl */ `
in vec3 origin;
in vec4 launch;
uniform float uTime;
out vec2 vStream;
out vec3 vWorld;
void main() {
  float t = position.y * launch.w;
  float wobble = 0.012 * sin(uTime * 7.0 + origin.x * 31.0 + position.y * 9.0) * position.y;
  vec3 p = origin + launch.xyz * t + vec3(wobble, -0.5 * ${GRAVITY.toFixed(2)} * t * t, wobble);
  vec3 along = normalize(launch.xyz + vec3(0.0, -${GRAVITY.toFixed(2)} * t, 0.0));
  vec3 side = normalize(cross(along, cameraPosition - p));
  p += side * position.x * mix(0.012, 0.045, position.y);
  vStream = position.xy;
  vWorld = p;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
`;

const FRAGMENT = /* glsl */ `
in vec2 vStream;
in vec3 vWorld;
layout(location = 0) out vec4 outColor;
uniform float uTime;
uniform vec3 uLightColor;
uniform vec3 uSkyLobe[6];
uniform float uLampGlow;
${COMMON}
void main() {
  float edge = 1.0 - vStream.x * vStream.x;
  float streak = valueNoise(vec2(vStream.x * 3.0, vStream.y * 14.0 - uTime * 9.0));
  float broken = smoothstep(vStream.y * 0.85 - 0.25, vStream.y * 0.85 + 0.2, streak);
  float alpha = edge * broken * mix(0.55, 0.3, vStream.y);
  vec3 light = uSkyLobe[2] * 0.9 + (uSkyLobe[0] + uSkyLobe[4]) * 0.35 + uLightColor * (0.05 + 0.16 * step(0.72, streak)) + vec3(0.30, 0.19, 0.09) * uLampGlow * 0.12;
  outColor = vec4(light, alpha);
}
`;

export class Fountain {
  constructor({ jets = [] }, uniforms) {
    this.group = new THREE.Group();
    if (jets.length === 0) return;
    const vertices = [];
    const index = [];
    for (let k = 0; k <= SEGMENTS; k++) vertices.push(-1, k / SEGMENTS, 0, 1, k / SEGMENTS, 0);
    for (let k = 0; k < SEGMENTS; k++) index.push(k * 2, k * 2 + 1, k * 2 + 2, k * 2 + 2, k * 2 + 1, k * 2 + 3);
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
    geometry.setIndex(index);
    geometry.setAttribute('origin', new THREE.InstancedBufferAttribute(new Float32Array(jets.flatMap((j) => [j.x, j.z, -j.y])), 3));
    geometry.setAttribute('launch', new THREE.InstancedBufferAttribute(new Float32Array(jets.flatMap((j) => [j.vx, j.vz, -j.vy, flightTime(j)])), 4));
    geometry.instanceCount = jets.length;
    const material = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERTEX, fragmentShader: FRAGMENT, uniforms, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.frustumCulled = false;
    this.group.add(mesh);
  }

  setVisible(value) {
    this.group.visible = value;
  }
}

function flightTime({ z, vz, floor = 0.4 }) {
  const drop = Math.max(z - floor, 0.05);
  return (vz + Math.sqrt(vz * vz + 2 * GRAVITY * drop)) / GRAVITY;
}
