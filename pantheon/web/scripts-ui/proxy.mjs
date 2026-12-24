import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, flatten, join, prune, simplify, weld } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
import { writeFile, mkdir } from 'node:fs/promises';

const [source = '../pantheon.glb', out = 'dist/test/ui_building.js'] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const document = await io.read(source);
const root = document.getRoot();

for (const material of root.listMaterials()) {
  material.setBaseColorTexture(null).setNormalTexture(null).setMetallicRoughnessTexture(null).setOcclusionTexture(null).setEmissiveTexture(null);
}
for (const mesh of root.listMeshes()) {
  for (const primitive of mesh.listPrimitives()) {
    for (const semantic of primitive.listSemantics()) {
      if (semantic !== 'POSITION') primitive.setAttribute(semantic, null);
    }
  }
}
const count = () => root.listNodes().reduce((sum, node) => sum + (node.getMesh()?.listPrimitives().reduce((n, p) => n + (p.getIndices()?.getCount() ?? 0) / 3, 0) ?? 0), 0);
console.log('triangles', count(), 'materials', root.listMaterials().map((m) => m.getName()).join(' '));
await MeshoptSimplifier.ready;
await document.transform(prune(), dedup(), weld(), simplify({ simplifier: MeshoptSimplifier, ratio: 0.03, error: 0.006 }), flatten(), join(), prune());
console.log('proxy triangles', count());
const binary = await io.writeBinary(document);
await mkdir('dist/test', { recursive: true });
await writeFile(out, `export default "${Buffer.from(binary).toString('base64')}";\n`);
console.log(out, (binary.length / 1e6).toFixed(1), 'MB');
