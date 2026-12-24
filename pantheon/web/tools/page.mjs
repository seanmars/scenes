import { writeFile, mkdir } from 'node:fs/promises';
import { dirname } from 'node:path';
import { bundle } from './bundle.mjs';

const [entry, out] = process.argv.slice(2);
const script = await bundle(entry, { minify: false });
await mkdir(dirname(out), { recursive: true });
await writeFile(out, `<!doctype html><html lang="zh-Hant-TW"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>html,body{margin:0;height:100%;background:#000;overflow:hidden}</style><body><script>${script}</script></body></html>`);
console.log(`${out} ${(script.length / 1e6).toFixed(2)} MB`);
