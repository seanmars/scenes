import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const bytes = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
const files = window.CITY_FILES;
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = 0.42;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
document.body.append(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0.35, 0.55, 0.9);
scene.fog = new THREE.FogExp2(new THREE.Color(0.75, 0.86, 1.0), 0.00022);
const camera = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.1, 9000);
const sun = new THREE.DirectionalLight(0xfff1dc, 9);
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
Object.assign(sun.shadow.camera, { left: -150, right: 150, top: 150, bottom: -150, near: 1, far: 700 });
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.05;
scene.add(sun, sun.target, new THREE.HemisphereLight(0xbcd4ff, 0x8a7a66, 3.2));

async function texture(name, kind, colour) {
  const data = files[`${name}_${kind}`];
  if (!data) return null;
  const bitmap = await createImageBitmap(new Blob([bytes(data)], { type: 'image/jpeg' }), { imageOrientation: 'flipY' });
  const map = new THREE.Texture(bitmap);
  map.flipY = false;
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = 8;
  map.colorSpace = colour ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  map.needsUpdate = true;
  return map;
}

async function dress(source) {
  const material = new THREE.MeshStandardMaterial({ name: source.name, vertexColors: true, side: source.side });
  const [map, normalMap, roughnessMap] = await Promise.all([texture(source.name, 'albedo', true), texture(source.name, 'normal', false), texture(source.name, 'roughness', false)]);
  const glass = /glass/.test(source.name);
  Object.assign(material, { map: glass ? null : map, normalMap, roughnessMap, vertexColors: !glass });
  if (glass) material.color.setRGB(0.02, 0.022, 0.025);
  return material;
}

function instanced(root) {
  const groups = new Map();
  root.updateMatrixWorld(true);
  root.traverse((node) => {
    if (!node.isMesh) return;
    const key = node.geometry.uuid + node.material.name;
    (groups.get(key) ?? groups.set(key, []).get(key)).push(node);
  });
  const out = new THREE.Group();
  for (const nodes of groups.values()) {
    const { geometry, material } = nodes[0];
    const mesh = new THREE.InstancedMesh(geometry, material, nodes.length);
    nodes.forEach((node, i) => mesh.setMatrixAt(i, node.matrixWorld));
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.computeBoundingSphere();
    out.add(mesh);
  }
  return out;
}

const place = ([x, y, z]) => new THREE.Vector3(x, z, -y);
window.t = {
  view({ cam, look, fov = 55, sun: [elevation, azimuth] = [45, 215] }) {
    camera.position.copy(place(cam));
    camera.fov = fov;
    camera.updateProjectionMatrix();
    camera.lookAt(place(look));
    const e = THREE.MathUtils.degToRad(elevation), a = THREE.MathUtils.degToRad(azimuth);
    const direction = place([Math.cos(e) * Math.sin(a), -Math.cos(e) * Math.cos(a), Math.sin(e)]);
    sun.target.position.copy(place([0, -50, 0]));
    sun.position.copy(sun.target.position).addScaledVector(direction, 350);
    const gl = renderer.getContext();
    const pixel = new Uint8Array(4);
    const frames = [];
    for (let i = 0; i < 12; i++) {
      const start = performance.now();
      renderer.render(scene, camera);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
      frames.push(performance.now() - start);
    }
    return { ms: +frames.slice(4).sort((x, y) => x - y)[4].toFixed(2), calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
  },
};

new GLTFLoader().parse(bytes(files.city).buffer, '', async (gltf) => {
  const dressed = new Map();
  gltf.scene.traverse((node) => node.isMesh && dressed.set(node.material.name, node.material));
  for (const [name, source] of dressed) dressed.set(name, await dress(source));
  gltf.scene.traverse((node) => node.isMesh && (node.material = dressed.get(node.material.name)));
  scene.add(instanced(gltf.scene));
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(220, 220).rotateX(-Math.PI / 2), dressed.get('cobble_sampietrini').clone());
  floor.material.vertexColors = false;
  for (const key of ['map', 'normalMap', 'roughnessMap']) {
    if (!floor.material[key]) continue;
    floor.material[key] = floor.material[key].clone();
    floor.material[key].repeat.set(220 / 2.4, 220 / 2.4);
  }
  floor.position.y = -0.45;
  floor.receiveShadow = true;
  scene.add(floor);
  window.t.view({ cam: [0, -60, 1.6], look: [0, -110, 9] });
  window.__ready = true;
}, (error) => console.error(error));
