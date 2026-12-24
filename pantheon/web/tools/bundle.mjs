import { build } from 'esbuild';

export async function bundle(entry, { minify = true } = {}) {
  const result = await build({
    entryPoints: [entry],
    bundle: true,
    format: 'iife',
    target: 'chrome120',
    minify,
    write: false,
    legalComments: 'none',
    loader: { '.glsl': 'text', '.css': 'text', '.svg': 'text', '.woff2': 'dataurl' },
  });
  return result.outputFiles[0].text.replaceAll('</script', '<\\/script');
}
