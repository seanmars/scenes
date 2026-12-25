import { readFile, writeFile } from 'node:fs/promises';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const [folder, out, tinted = ''] = process.argv.slice(2);
await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);

const manifest = JSON.parse(await readFile(`${folder}/manifest.json`, 'utf8'));
const FLOATS = 13;
const UV_STEPS = 8192;
const LOD_THRESHOLD = 6000;
const FURNISHING_LOD_THRESHOLD = 1500;
const FURNISHING = /^Fit_/;
const CLADDING = /^(Apse|Exedra|Aedicule|Pier|Attic|Floor|Block|Drum|Dome|Entrance|Main|Rear|Fit_.*(Wall|Lining|Altar))/;
const SOLID_LODS = [[0.3, 0.004], [0.08, 0.02]];
const LEAF_LODS = [{ ratio: 0.6, error: 0.006, cards: 0.45, blur: 0.18 }, { ratio: 0.12, error: 0.05, cards: 0, blur: 0.55 }];
const chunks = [];
let cursor = 0;

function append(bytes) {
  const offset = cursor;
  chunks.push(bytes);
  const padding = (4 - (bytes.length % 4)) % 4;
  if (padding) chunks.push(new Uint8Array(padding));
  cursor += bytes.length + padding;
  return [offset, bytes.length];
}

function octahedral(x, y, z) {
  const length = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1;
  let u = x / length;
  let v = y / length;
  if (z < 0) [u, v] = [(1 - Math.abs(v)) * (u >= 0 ? 1 : -1), (1 - Math.abs(u)) * (v >= 0 ? 1 : -1)];
  return [Math.round(u * 127), Math.round(v * 127)];
}

function quantise(source, count) {
  const low = [Infinity, Infinity, Infinity];
  const high = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < count; i++) for (let k = 0; k < 3; k++) {
    const value = source[i * FLOATS + k];
    low[k] = Math.min(low[k], value);
    high[k] = Math.max(high[k], value);
  }
  const extent = Math.max(high[0] - low[0], high[1] - low[1], high[2] - low[2], 1e-3);
  const packed = new ArrayBuffer(count * 20);
  const shorts = new Uint16Array(packed);
  const bytes = new Uint8Array(packed);
  const signed = new Int8Array(packed);
  const words = new Int32Array(packed);
  for (let i = 0; i < count; i++) {
    const at = i * FLOATS;
    for (let k = 0; k < 3; k++) shorts[i * 10 + k] = Math.round(((source[at + k] - low[k]) / extent) * 65535);
    const [u, v] = octahedral(source[at + 3], source[at + 4], source[at + 5]);
    signed[i * 20 + 8] = u;
    signed[i * 20 + 9] = v;
    bytes[i * 20 + 10] = Math.round(source[at + 8] * 255);
    bytes[i * 20 + 11] = Math.round(source[at + 9] * 255);
    words[i * 5 + 3] = Math.round(source[at + 6] * UV_STEPS);
    words[i * 5 + 4] = Math.round(source[at + 7] * UV_STEPS);
    shorts[i * 10 + 3] = 0;
  }
  return { packed: bytes, low, high, extent };
}

function tints(source, count) {
  const colours = new Uint8Array(count * 4);
  let useful = false;
  for (let i = 0; i < count; i++) for (let k = 0; k < 3; k++) {
    const value = Math.round(Math.sqrt(Math.min(Math.max(source[i * FLOATS + 10 + k], 0), 1)) * 255);
    colours[i * 4 + k] = value;
    if (value < 254) useful = true;
  }
  return useful ? colours : null;
}

function weld(packed, extra, index, count) {
  const seen = new Map();
  const remap = new Uint32Array(count);
  const keep = [];
  const view = new Uint32Array(packed.buffer);
  const extraView = extra ? new Uint32Array(extra.buffer) : null;
  for (let i = 0; i < count; i++) {
    const key = `${view[i * 5]},${view[i * 5 + 1]},${view[i * 5 + 2]},${view[i * 5 + 3]},${view[i * 5 + 4]},${extraView ? extraView[i] : 0}`;
    let slot = seen.get(key);
    if (slot === undefined) {
      slot = keep.length;
      seen.set(key, slot);
      keep.push(i);
    }
    remap[i] = slot;
  }
  const welded = [];
  for (let t = 0; t < index.length; t += 3) {
    const [a, b, c] = [remap[index[t]], remap[index[t + 1]], remap[index[t + 2]]];
    if (a !== b && b !== c && c !== a) welded.push(a, b, c);
  }
  const pick = (array, stride) => {
    const result = new Uint8Array(keep.length * stride);
    keep.forEach((from, to) => result.set(array.subarray(from * stride, from * stride + stride), to * stride));
    return result;
  };
  return { packed: pick(packed, 20), extra: extra ? pick(extra, 4) : null, index: new Uint32Array(welded), count: keep.length };
}

function reorder({ packed, extra, index, count }) {
  const [remap, unique] = MeshoptEncoder.reorderMesh(index, true, true);
  const move = (array, stride) => {
    const result = new Uint8Array(unique * stride);
    for (let i = 0; i < count; i++) if (remap[i] !== 0xffffffff) result.set(array.subarray(i * stride, i * stride + stride), remap[i] * stride);
    return result;
  };
  return { packed: move(packed, 20), extra: extra ? move(extra, 4) : null, index, count: unique };
}

/** Size of one texture repeat in units of the mesh, so that a shifted picture counts like a shifted edge. */
function textureWeight(positions, uv, index) {
  let surface = 0;
  let texture = 0;
  for (let t = 0; t < index.length; t += 3) {
    const [a, b, c] = [index[t], index[t + 1], index[t + 2]];
    const [ux, uy, uz, vx, vy, vz] = [b, c].flatMap((corner) => [0, 1, 2].map((k) => positions[corner * 3 + k] - positions[a * 3 + k]));
    surface += Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx);
    texture += Math.abs((uv[b * 2] - uv[a * 2]) * (uv[c * 2 + 1] - uv[a * 2 + 1]) - (uv[c * 2] - uv[a * 2]) * (uv[b * 2 + 1] - uv[a * 2 + 1]));
  }
  return texture > 0 ? Math.sqrt(surface / texture) * 0.5 : 0;
}

/** Cladding keeps the joints between its slabs, else a stone pattern would run across them. */
function lodIndex(mesh, ratio, error, joints = false) {
  const positions = new Float32Array(mesh.count * 3);
  const shorts = new Uint16Array(mesh.packed.buffer);
  for (let i = 0; i < mesh.count; i++) for (let k = 0; k < 3; k++) positions[i * 3 + k] = shorts[i * 10 + k] / 65535;
  const target = Math.floor((mesh.index.length * ratio) / 3) * 3;
  const words = new Int32Array(mesh.packed.buffer);
  const uv = Float32Array.from({ length: mesh.count * 2 }, (_, k) => words[(k >> 1) * 5 + 3 + (k & 1)] / UV_STEPS);
  const attributes = new Float32Array(mesh.count * 5);
  const signed = new Int8Array(mesh.packed.buffer);
  for (let i = 0; i < mesh.count; i++) {
    attributes.set([signed[i * 20 + 8] / 127, signed[i * 20 + 9] / 127, mesh.packed[i * 20 + 10] / 255, uv[i * 2], uv[i * 2 + 1]], i * 5);
  }
  const weight = textureWeight(positions, uv, mesh.index);
  return MeshoptSimplifier.simplifyWithAttributes(mesh.index, positions, 3, attributes, 5, [0.15, 0.15, 0.1, weight, weight], null, target, error, joints ? ['LockBorder'] : ['Permissive', 'LockBorder']);
}

/** Leaves are loose two-triangle cards around closed masses: thin out the cards, simplify the masses. */
function leafLods(mesh) {
  const parent = Uint32Array.from({ length: mesh.count }, (_, i) => i);
  const find = (i) => {
    while (parent[i] !== i) i = parent[i] = parent[parent[i]];
    return i;
  };
  const triangles = Array.from({ length: mesh.index.length / 3 }, (_, k) => [...mesh.index.subarray(k * 3, k * 3 + 3)]);
  for (const [a, b, c] of triangles) {
    parent[find(b)] = find(a);
    parent[find(c)] = find(a);
  }
  const parts = new Map(triangles.map(([a]) => [find(a), []]));
  for (const triangle of triangles) parts.get(find(triangle[0])).push(triangle);
  const cards = [...parts.values()].filter((part) => part.length <= 2);
  const masses = Uint32Array.from([...parts.values()].filter((part) => part.length > 2).flat(2));
  const shorts = new Uint16Array(mesh.packed.buffer);
  const reach = ([corners]) => Math.max(...[0, 1, 2].map((axis) => {
    const along = corners.map((corner) => shorts[corner * 10 + axis] / 65535);
    return Math.max(...along) - Math.min(...along);
  }));
  const size = cards.reduce((sum, card) => sum + reach(card), 0) / Math.max(cards.length, 1);
  return LEAF_LODS.map(({ ratio, error, cards: share, blur }) => {
    const [solid] = masses.length ? lodIndex({ ...mesh, index: masses }, ratio, error) : [masses];
    const kept = cards.filter((_, k) => (k * 0.618034) % 1 < share).flat(2);
    return [Uint32Array.from([...solid, ...kept]), size * blur];
  });
}

function encodeIndex(index, deviation = 0) {
  const ordered = index.slice();
  return { count: ordered.length, error: +deviation.toFixed(6), view: append(MeshoptEncoder.encodeGltfBuffer(new Uint8Array(ordered.buffer), ordered.length, 4, 'TRIANGLES')) };
}

const meshes = [];
let before = 0;
let after = 0;
for (const entry of manifest) {
  const drawn = entry.primitives.reduce((sum, p) => sum + p.triangles, 0);
  const threshold = FURNISHING.test(entry.name) ? FURNISHING_LOD_THRESHOLD : LOD_THRESHOLD;
  const primitives = [];
  for (const primitive of entry.primitives) {
    const raw = await readFile(`${folder}/${primitive.file}.v.bin`);
    const indexBytes = await readFile(`${folder}/${primitive.file}.i.bin`);
    const source = new Float32Array(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength));
    const index = new Uint32Array(indexBytes.buffer.slice(indexBytes.byteOffset, indexBytes.byteOffset + indexBytes.byteLength));
    const count = primitive.vertices;
    const quantised = quantise(source, count);
    const mesh = reorder(weld(quantised.packed, tinted ? tints(source, count) : null, index, count));
    before += count;
    after += mesh.count;
    const record = {
      material: primitive.material,
      low: quantised.low.map((v) => +v.toFixed(5)),
      high: quantised.high.map((v) => +v.toFixed(5)),
      extent: +quantised.extent.toFixed(6),
      vertices: mesh.count,
      vertex: append(MeshoptEncoder.encodeGltfBuffer(mesh.packed, mesh.count, 20, 'ATTRIBUTES')),
      lods: [encodeIndex(mesh.index)],
    };
    if (mesh.extra) record.tint = append(MeshoptEncoder.encodeGltfBuffer(mesh.extra, mesh.count, 4, 'ATTRIBUTES'));
    const leaves = primitive.material === 'foliage';
    if (leaves || drawn > threshold) {
      const lods = leaves ? leafLods(mesh) : SOLID_LODS.map(([ratio, error]) => lodIndex(mesh, ratio, error, CLADDING.test(entry.name)));
      for (const [lod, deviation] of lods) {
        if (lod.length < record.lods.at(-1).count * 0.8 && lod.length > 0) record.lods.push(encodeIndex(lod, deviation));
      }
    }
    primitives.push(record);
  }
  meshes.push({ name: entry.name, nodes: entry.nodes, primitives });
}

const matrices = [];
for (const mesh of meshes) {
  mesh.instances = mesh.nodes.length;
  mesh.first = matrices.length / 16;
  for (const node of mesh.nodes) matrices.push(...node.matrix);
  delete mesh.nodes;
}
const matrixView = append(new Uint8Array(new Float32Array(matrices).buffer));
await writeFile(`${out}.bin`, Buffer.concat(chunks.map((c) => Buffer.from(c.buffer, c.byteOffset, c.byteLength))));
await writeFile(`${out}.json`, JSON.stringify({ uvSteps: UV_STEPS, matrices: matrixView, meshes }));
const lodCounts = [0, 1, 2].map((level) => meshes.reduce((sum, m) => sum + m.primitives.reduce((s, p) => s + p.lods[Math.min(level, p.lods.length - 1)].count / 3, 0) * m.instances, 0));
console.log(`${out}.bin ${(cursor / 1e6).toFixed(2)} MB, vertices ${before} -> ${after}, drawn triangles per LOD ${lodCounts.map(Math.round)}`);
