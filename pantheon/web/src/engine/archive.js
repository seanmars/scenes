function decodeBase64(text) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(text);
  const binary = atob(text);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return bytes;
}

async function inflate(bytes) {
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

export class Archive {
  constructor(root = document) {
    this.nodes = new Map([...root.querySelectorAll('script[type="application/x-asset"]')].map((node) => [node.dataset.name, node]));
  }

  names(prefix) {
    return [...this.nodes.keys()].filter((name) => name.startsWith(prefix));
  }

  async bytes(name) {
    const node = this.nodes.get(name);
    if (!node) throw new Error(`missing asset ${name}`);
    const raw = decodeBase64(node.textContent.trim());
    const packed = node.dataset.gzip === '1';
    node.remove();
    return packed ? inflate(raw) : raw;
  }

  async json(name) {
    return JSON.parse(new TextDecoder().decode(await this.bytes(name)));
  }
}
