import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { insideRotunda, insidePassage } from './view.js';

const FURNISHING = /^(Fit_|AediculePodiumRaphael|Exedra(Broken)?Brick|ApseAlbaniEmblem|AtticCorniceCrack|DomeStub)/;

/** Altered parts of the building and the intact twin that replaces them in AD 126. */
const ANCIENT_TWIN = { AediculePodium: 'AediculePodiumRaphael', ExedraFlush: 'ExedraBrick' };
const INTERIOR = /^(Aedicule|Apse|Exedra|MainEntablature|Pier_|Attic|Coffer|DomeRibs|EntranceArch|Oculus(Cornice|Ornament|Strap)|FloorRotunda|FloorApse|FloorExedra|FloorBedding)/;
const PASSAGE = /^(BlockPassage|BlockDoorBronze|block_door_|FloorPassage|pilaster_[\d._]+_bronze_door)/;
const EXTERIOR = /^(Drum|Dome(AtticRing|Shell|Stair|StepRings)|OculusRim|RearButtress|Block|portico|Site|block_)/;

const REACH = { grass_tuft: 48 };

export function classify(meshName, x, y, z) {
  if (FURNISHING.test(meshName)) return 'furnishing';
  if (PASSAGE.test(meshName)) return 'passage';
  if (INTERIOR.test(meshName)) return 'interior';
  if (EXTERIOR.test(meshName)) return 'exterior';
  if (insideRotunda({ x, y, z })) return 'interior';
  return insidePassage({ x, y, z }) ? 'passage' : 'exterior';
}

function slice(bytes, [offset, length]) {
  return bytes.subarray(offset, offset + length);
}

function decodeIndex(bytes, lod, vertices) {
  const raw = new Uint8Array(lod.count * 4);
  MeshoptDecoder.decodeGltfBuffer(raw, lod.count, 4, slice(bytes, lod.view), 'TRIANGLES');
  const wide = new Uint32Array(raw.buffer);
  return new THREE.BufferAttribute(vertices < 65536 ? Uint16Array.from(wide) : wide, 1);
}

function decodeVertices(bytes, primitive, uvSteps) {
  const count = primitive.vertices;
  const raw = new Uint8Array(count * 20);
  MeshoptDecoder.decodeGltfBuffer(raw, count, 20, slice(bytes, primitive.vertex), 'ATTRIBUTES');
  const words = new Uint32Array(raw.buffer);
  const signed = new Int32Array(raw.buffer);
  const position = new Uint32Array(count * 2);
  const packed = new Uint32Array(count);
  const uv = new Float32Array(count * 2);
  for (let i = 0; i < count; i++) {
    const at = i * 5;
    position[i * 2] = words[at];
    position[i * 2 + 1] = words[at + 1];
    packed[i] = (words[at + 2] & 0xffff0000) | (((words[at + 2] & 0xff) + 127) & 0xff) | ((((words[at + 2] >>> 8) + 127) & 0xff) << 8);
    uv[i * 2] = signed[at + 3] / uvSteps;
    uv[i * 2 + 1] = signed[at + 4] / uvSteps;
  }
  const attributes = {
    position: new THREE.BufferAttribute(new Uint16Array(position.buffer), 4, true),
    packed: new THREE.BufferAttribute(new Uint8Array(packed.buffer), 4, true),
    texcoord: new THREE.BufferAttribute(uv, 2),
  };
  if (primitive.tint) {
    const tint = new Uint8Array(count * 4);
    MeshoptDecoder.decodeGltfBuffer(tint, count, 4, slice(bytes, primitive.tint), 'ATTRIBUTES');
    attributes.tint = new THREE.BufferAttribute(tint, 4, true);
  }
  return attributes;
}

function sameList(a, b) {
  return a.length === b.length && a.every((value, k) => value === b[k]);
}

function release() {
  this.array = null;
}

class Entry {
  constructor(name, zone, primitive, geometries, errors, matrices, library, group) {
    this.name = name;
    this.zone = zone;
    this.materialName = primitive.material;
    this.errors = errors;
    this.count = matrices.length;
    this.reach = REACH[name] ?? Infinity;
    this.triangles = geometries.map((g) => g.index.count / 3);
    this.materials = library.get(primitive.material, zone, Boolean(primitive.tint));
    this.matrices = new Float32Array(matrices.length * 16);
    this.spheres = [];
    const dequantise = new THREE.Matrix4().makeScale(primitive.extent, primitive.extent, primitive.extent).setPosition(...primitive.low);
    const low = new THREE.Vector3(...primitive.low);
    const high = new THREE.Vector3(...primitive.high);
    const centre = low.clone().add(high).multiplyScalar(0.5);
    const radius = high.distanceTo(low) / 2;
    const full = new THREE.Matrix4();
    matrices.forEach((matrix, k) => {
      full.multiplyMatrices(matrix, dequantise).toArray(this.matrices, k * 16);
      this.spheres.push(new THREE.Sphere(centre.clone().applyMatrix4(matrix), radius * matrix.getMaxScaleOnAxis()));
    });
    this.instanced = this.count > 1;
    this.meshes = geometries.map((geometry) => this.#mesh(geometry, group));
    this.shown = geometries.map(() => []);
  }

  #mesh(geometry, group) {
    const mesh = this.instanced ? new THREE.InstancedMesh(geometry, this.materials.gbuffer, this.count) : new THREE.Mesh(geometry, this.materials.gbuffer);
    if (this.instanced) mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    else {
      mesh.matrixAutoUpdate = false;
      mesh.matrix.fromArray(this.matrices);
      mesh.matrixWorld.copy(mesh.matrix);
      mesh.matrixWorldAutoUpdate = false;
    }
    if (this.instanced) mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1000);
    mesh.frustumCulled = false;
    mesh.name = this.name;
    mesh.visible = false;
    group.add(mesh);
    return mesh;
  }

  select(view) {
    const lists = this.meshes.map(() => []);
    for (let k = 0; k < this.count; k++) {
      const sphere = this.spheres[k];
      if (view.accepts(sphere, this.zone) && this.#near(view, sphere)) lists[this.#level(view, sphere)].push(k);
    }
    this.meshes.forEach((mesh, level) => {
      const chosen = lists[level];
      mesh.visible = chosen.length > 0;
      if (!mesh.visible) return;
      mesh.material = this.materials[view.pass];
      if (!this.instanced) return;
      mesh.count = chosen.length;
      if (sameList(chosen, this.shown[level])) return;
      this.shown[level] = chosen;
      const target = mesh.instanceMatrix.array;
      chosen.forEach((k, slot) => target.set(this.matrices.subarray(k * 16, k * 16 + 16), slot * 16));
      mesh.instanceMatrix.clearUpdateRanges();
      mesh.instanceMatrix.addUpdateRange(0, chosen.length * 16);
      mesh.instanceMatrix.needsUpdate = true;
    });
  }

  #near(view, sphere) {
    return this.reach === Infinity || view.position.distanceTo(sphere.center) < this.reach;
  }

  #level(view, sphere) {
    const last = this.meshes.length - 1;
    if (view.forceLevel !== undefined) return Math.min(view.forceLevel, last);
    const distance = Math.max(view.position.distanceTo(sphere.center) - sphere.radius, 0.5);
    const allowed = (view.pixelError * distance) / view.pixelsPerRadian;
    let level = 0;
    while (level < last && this.errors[level + 1] < allowed) level++;
    return level;
  }
}

export class Model {
  constructor(library) {
    this.library = library;
    this.group = new THREE.Group();
    this.group.matrixWorldAutoUpdate = false;
    this.entries = [];
  }

  static async ready() {
    await MeshoptDecoder.ready;
  }

  add(bytes, manifest, zoneOf = classify) {
    const [matrixOffset, matrixLength] = manifest.matrices;
    const matrixData = new Float32Array(bytes.slice(matrixOffset, matrixOffset + matrixLength).buffer);
    const matricesOf = ({ first, instances }) => Array.from({ length: instances }, (_, k) => new THREE.Matrix4().fromArray(matrixData, (first + k) * 16));
    for (const mesh of manifest.meshes) {
      const matrices = matricesOf(mesh);
      const altered = manifest.meshes.find(({ name }) => name === ANCIENT_TWIN[mesh.name]);
      for (const primitive of mesh.primitives) {
        const attributes = decodeVertices(bytes, primitive, manifest.uvSteps);
        const geometries = primitive.lods.map((lod) => {
          const geometry = new THREE.BufferGeometry();
          for (const [name, attribute] of Object.entries(attributes)) geometry.setAttribute(name, attribute);
          geometry.setIndex(decodeIndex(bytes, lod, primitive.vertices));
          geometry.index.onUpload(release);
          geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(0.5, 0.5, 0.5), 1);
          return geometry;
        });
        for (const attribute of Object.values(attributes)) attribute.onUpload(release);
        const errors = primitive.lods.map((lod) => lod.error * primitive.extent);
        this.#split(mesh.name, primitive, geometries, errors, matrices, zoneOf);
        if (altered) this.#split(mesh.name, primitive, geometries, errors, matricesOf(altered), () => 'ancient');
      }
    }
  }

  #split(name, primitive, geometries, errors, matrices, zoneOf) {
    const zones = new Map();
    const middle = new THREE.Vector3();
    for (const matrix of matrices) {
      middle.set((primitive.low[0] + primitive.high[0]) / 2, (primitive.low[1] + primitive.high[1]) / 2, (primitive.low[2] + primitive.high[2]) / 2).applyMatrix4(matrix);
      const zone = zoneOf(name, middle.x, middle.y, middle.z);
      if (!zones.has(zone)) zones.set(zone, []);
      zones.get(zone).push(matrix);
    }
    for (const [zone, list] of zones) this.entries.push(new Entry(name, zone, primitive, geometries, errors, list, this.library, this.group));
  }

  addSlab(material, { x0, x1, z0, z1, y, tile }) {
    const geometry = new THREE.BufferGeometry();
    const corners = [[x0, z0], [x0, z1], [x1, z1], [x1, z0]];
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(corners.flatMap(([x, z]) => [x, y, z]), 3));
    geometry.setAttribute('packed', new THREE.BufferAttribute(new Uint8Array(corners.flatMap(() => [127, 254, 255, 0])), 4, true));
    geometry.setAttribute('texcoord', new THREE.Float32BufferAttribute(corners.flatMap(([x, z]) => [x / tile, z / tile]), 2));
    geometry.setIndex([0, 1, 2, 0, 2, 3]);
    const primitive = { material, extent: 1, low: [0, 0, 0], high: [x1, y, z1] };
    const entry = new Entry('Slab', 'exterior', primitive, [geometry], [0], [new THREE.Matrix4()], this.library, this.group);
    entry.spheres = [new THREE.Sphere(new THREE.Vector3((x0 + x1) / 2, y, (z0 + z1) / 2), Math.hypot(x1 - x0, z1 - z0) / 2)];
    this.entries.push(entry);
  }

  async compile(renderer, scene, camera) {
    const jobs = [];
    for (const pass of ['gbuffer', 'forward', 'shadow']) {
      for (const entry of this.entries) {
        entry.meshes.forEach((mesh, level) => {
          mesh.visible = level === 0;
          mesh.material = entry.materials[pass];
        });
      }
      jobs.push(renderer.compileAsync(scene, camera));
    }
    await Promise.all(jobs);
  }

  select(view) {
    let triangles = 0;
    for (const entry of this.entries) {
      entry.select(view);
      entry.meshes.forEach((mesh, level) => {
        if (mesh.visible) triangles += entry.triangles[level] * (entry.instanced ? mesh.count : 1);
      });
    }
    return triangles;
  }
}
