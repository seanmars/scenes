/**
 * Pack the textures that the models use, each in the resolution that a visitor can see, and the material list for the engine.
 *
 * node tools/pack-textures.mjs [out folder] [building.glb]
 */
import { mkdir, open, readFile, readdir, rm, stat, writeFile } from 'node:fs/promises';
import sharp from 'sharp';

const [out = 'assets/cache/textures', building = '../pantheon.glb'] = process.argv.slice(2);
const MODELS = [building, ...['piazza', 'landscape', 'antiquity'].map((name) => `assets/surroundings/${name}.glb`)];
const FOLDERS = ['../textures/pbr', 'assets/surroundings/textures'];
const REGISTRIES = ['../textures/interior.json', '../textures/art.json'];
const MAPS = ['albedo', 'normal', 'roughness'];
const PIXELS_PER_METRE = 620;
const LIMITS = { wall: [512, 1280], panel: [512, 1024], small: [256, 512], picture: [256, 1024], mural: [8192, 8192] };
const PANEL_AREA = 60;
const SMALL_AREA = 6;
const SURFACE_SHARE = { wall: 0.8, panel: 0.8, small: 1, picture: 0.5, mural: 0.5 };
const POLISHED = { roughness: 0.35, share: 0.6 };
const STEP = 64;

const JSON_AT = 20;
const COMPONENTS = { 5121: Uint8Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const WIDTHS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };

async function readGlb(path) {
  const file = await open(path);
  const header = Buffer.alloc(JSON_AT);
  await file.read(header, 0, JSON_AT, 0);
  const length = header.readUInt32LE(12);
  const text = Buffer.alloc(length);
  await file.read(text, 0, length, JSON_AT);
  const json = JSON.parse(text);
  async function accessor(index) {
    const { bufferView, componentType, type, count, byteOffset = 0 } = json.accessors[index];
    const view = json.bufferViews[bufferView];
    const Kind = COMPONENTS[componentType];
    const width = WIDTHS[type];
    const bytes = Buffer.alloc(count * width * Kind.BYTES_PER_ELEMENT);
    await file.read(bytes, 0, bytes.length, JSON_AT + length + 8 + (view.byteOffset ?? 0) + byteOffset);
    return new Kind(bytes.buffer, bytes.byteOffset, count * width);
  }
  return { json, accessor, close: () => file.close() };
}

function areas(position, uv, index) {
  let world = 0;
  let texture = 0;
  for (let t = 0; t < index.length; t += 3) {
    const [a, b, c] = [index[t], index[t + 1], index[t + 2]];
    const [ux, uy, uz, vx, vy, vz] = [b, c].flatMap((corner) => [0, 1, 2].map((k) => position[corner * 3 + k] - position[a * 3 + k]));
    world += Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2;
    texture += Math.abs((uv[b * 2] - uv[a * 2]) * (uv[c * 2 + 1] - uv[a * 2 + 1]) - (uv[c * 2] - uv[a * 2]) * (uv[b * 2 + 1] - uv[a * 2 + 1])) / 2;
  }
  return [world, texture];
}

async function measureUse(paths) {
  const use = new Map();
  for (const path of paths) {
    const { json, accessor, close } = await readGlb(path);
    const copies = json.meshes.map((_, mesh) => json.nodes.filter((node) => node.mesh === mesh).length);
    const primitives = json.meshes.flatMap((mesh, k) => (copies[k] ? mesh.primitives.map((primitive) => ({ ...primitive, count: copies[k] })) : []));
    for (const { material, attributes, indices, count } of primitives) {
      const { name } = json.materials[material];
      const total = use.get(name) ?? { world: 0, texture: 0 };
      if (attributes.TEXCOORD_0 !== undefined) {
        const [world, texture] = areas(await accessor(attributes.POSITION), await accessor(attributes.TEXCOORD_0), await accessor(indices));
        total.world += world * count;
        total.texture += texture * count;
      }
      use.set(name, total);
    }
    await close();
  }
  return use;
}

const registry = new Map((await Promise.all(REGISTRIES.map(async (path) => JSON.parse(await readFile(path, 'utf8'))))).flat().map((entry) => [entry.name, entry]));
const folders = await Promise.all(FOLDERS.map(async (folder) => [folder, new Set(await readdir(folder))]));
const use = await measureUse(MODELS);

function classOf(name) {
  if (registry.get(name)?.repeats === false) return 'mural';
  if (registry.get(name)?.ground) return 'picture';
  if (!registry.has(name) || use.get(name).world > PANEL_AREA) return 'wall';
  return use.get(name).world < SMALL_AREA ? 'small' : 'panel';
}

function surfaceShare(name, kind) {
  const { roughness, metallic } = registry.get(name) ?? {};
  const polished = roughness < POLISHED.roughness && metallic < 0.5 && kind !== 'small';
  return polished ? Math.min(POLISHED.share, SURFACE_SHARE[kind]) : SURFACE_SHARE[kind];
}

const stepped = (pixels) => Math.round(pixels / STEP) * STEP;

/** One repeat of the texture covers `metres` of the surface; pictures cover it once. */
function wantedSize(name, { width, height }) {
  const { world, texture } = use.get(name);
  const metres = Math.sqrt(world / Math.max(texture, 1e-9)) * Math.sqrt(Math.max(width, height) / Math.min(width, height));
  const kind = classOf(name);
  const [low, high] = LIMITS[kind];
  const side = Math.min(Math.max(metres * PIXELS_PER_METRE, low), high, Math.max(width, height));
  return { albedo: stepped(side), surface: stepped(Math.max(side * surfaceShare(name, kind), 256)) };
}

const changeTimes = (paths) => Promise.all(paths.map((path) => stat(path).then((s) => s.ctimeMs, () => 0)));
const inside = (side) => ({ width: side, height: side, fit: 'inside', withoutEnlargement: true });

async function pack(name, folder, size) {
  const [albedo, normal, roughness] = MAPS.map((map) => `${folder}/${name}_${map}.jpg`);
  await sharp(albedo).resize(inside(size.albedo)).avif({ quality: 74, effort: 5, chromaSubsampling: '4:2:0' }).toFile(`${out}/${name}_a.avif`);
  const slope = await sharp(normal).resize(inside(size.surface)).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  const { width, height } = slope.info;
  const rough = await sharp(roughness).resize(width, height, { fit: 'fill' }).greyscale().raw().toBuffer();
  const packed = Buffer.alloc(width * height * 3);
  for (let i = 0; i < width * height; i++) {
    packed[i * 3] = slope.data[i * 3];
    packed[i * 3 + 1] = rough[i];
    packed[i * 3 + 2] = slope.data[i * 3 + 1];
  }
  await sharp(packed, { raw: { width, height, channels: 3 } }).avif({ quality: 78, effort: 5, chromaSubsampling: '4:4:4' }).toFile(`${out}/${name}_s.avif`);
}

await mkdir(out, { recursive: true });
const before = await readFile(`${out}/index.json`, 'utf8').then(JSON.parse, () => ({}));

async function describe(name) {
  const [folder] = folders.find(([, files]) => files.has(`${name}_albedo.jpg`)) ?? [];
  if (!folder) return null;
  const size = wantedSize(name, await sharp(`${folder}/${name}_albedo.jpg`).metadata());
  const read = await changeTimes(MAPS.map((map) => `${folder}/${name}_${map}.jpg`));
  const written = await changeTimes(['a', 's'].map((kind) => `${out}/${name}_${kind}.avif`));
  const same = before[name]?.size?.albedo === size.albedo && before[name]?.size?.surface === size.surface;
  if (!same || Math.min(...written) <= Math.max(...read)) await pack(name, folder, size);
  const { metallic, roughness, colour, ground } = registry.get(name) ?? {};
  return [name, { size, metallic, roughness, colour, ground }];
}

const materials = Object.fromEntries((await Promise.all([...use.keys()].sort().map(describe))).filter(Boolean));
await writeFile(`${out}/index.json`, `${JSON.stringify(materials, null, 1)}\n`);

const wanted = new Set(Object.keys(materials).flatMap((name) => [`${name}_a.avif`, `${name}_s.avif`]));
const files = (await readdir(out)).filter((file) => file.endsWith('.avif'));
await Promise.all(files.filter((file) => !wanted.has(file)).map((file) => rm(`${out}/${file}`)));

const bytes = await Promise.all([...wanted].map(async (file) => (await stat(`${out}/${file}`)).size));
const memory = await Promise.all([...wanted].map(async (file) => {
  const { width, height } = await sharp(`${out}/${file}`).metadata();
  return (width * height * 4 * 4) / 3;
}));
const megabytes = (values) => (values.reduce((sum, value) => sum + value, 0) / 1e6).toFixed(1);
const plain = [...use.keys()].filter((name) => !materials[name]);
console.log(`${Object.keys(materials).length} materials, ${megabytes(bytes)} MB of files, ${megabytes(memory)} MB on the graphics card, without texture: ${plain.join(', ') || 'none'}`);
