import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { networkInterfaces } from 'node:os';
import { parseArgs } from 'node:util';
import { gzipSync } from 'node:zlib';

const { values } = parseArgs({ options: { port: { type: 'string', short: 'p', default: process.env.PORT ?? '8080' } } });
const port = Number(values.port);
const body = gzipSync(await readFile('dist/pantheon.html'));

const server = createServer((request, response) => {
  const [path] = request.url.split('?');
  if (path !== '/') return response.writeHead(404).end();
  response.writeHead(200, {
    'content-type': 'text/html; charset=utf-8',
    'content-encoding': 'gzip',
    'content-length': body.length,
  }).end(body);
});

server.listen(port, '0.0.0.0', () => {
  console.log(`http://localhost:${port}/`);
  for (const [name, addresses] of Object.entries(networkInterfaces())) {
    for (const { family, internal, address } of addresses) {
      if (family === 'IPv4' && !internal) console.log(`http://${address}:${port}/  (${name})`);
    }
  }
});
