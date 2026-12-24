import { readdir, writeFile, mkdir, stat } from 'node:fs/promises';
import sharp from 'sharp';

const [source, out, limit = '1280'] = process.argv.slice(2);
await mkdir(out, { recursive: true });
const names = [...new Set((await readdir(source)).filter((f) => f.endsWith('_albedo.jpg')).map((f) => f.replace('_albedo.jpg', '')))];

async function fresh(target, from) {
  const [a, b] = await Promise.all([stat(target).catch(() => null), stat(from)]);
  return a && a.mtimeMs > b.mtimeMs;
}

async function pack(name) {
  const albedoPath = `${source}/${name}_albedo.jpg`;
  if (await fresh(`${out}/${name}_s.avif`, albedoPath)) return;
  const size = { width: Number(limit), withoutEnlargement: true };
  const albedo = sharp(albedoPath).resize(size);
  const mask = `${source}/${name}_window.jpg`;
  if (await stat(mask).catch(() => null)) albedo.joinChannel(await sharp(mask).resize(size).greyscale().toColourspace('b-w').toBuffer());
  await albedo.avif({ quality: 74, effort: 5, chromaSubsampling: '4:2:0' }).toFile(`${out}/${name}_a.avif`);
  const normal = await sharp(`${source}/${name}_normal.jpg`).resize(size).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  const { width, height } = normal.info;
  const rough = await sharp(`${source}/${name}_roughness.jpg`).resize(width, height, { fit: 'fill' }).greyscale().raw().toBuffer();
  const packed = Buffer.alloc(width * height * 3);
  for (let i = 0; i < width * height; i++) {
    packed[i * 3] = normal.data[i * 3];
    packed[i * 3 + 1] = rough[i];
    packed[i * 3 + 2] = normal.data[i * 3 + 1];
  }
  await sharp(packed, { raw: { width, height, channels: 3 } }).avif({ quality: 78, effort: 5, chromaSubsampling: '4:4:4' }).toFile(`${out}/${name}_s.avif`);
}

await Promise.all(names.map(pack));
const files = (await readdir(out)).filter((f) => f.endsWith('.avif'));
const sizes = await Promise.all(files.map(async (f) => (await stat(`${out}/${f}`)).size));
await writeFile(`${out}/index.json`, JSON.stringify(names));
console.log(`${names.length} materials, ${(sizes.reduce((a, b) => a + b, 0) / 1e6).toFixed(1)} MB`);
