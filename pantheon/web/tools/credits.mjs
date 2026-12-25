import { readFile } from 'node:fs/promises';

const ROOT = '..';
const AREAS = ['apse', 'east', 'south', 'west_a'];
const read = async (path) => JSON.parse(await readFile(`${ROOT}/${path}`, 'utf8'));

function personName(text) {
  return text.replace(/^This Photo was taken by ([^.]+)\..*$/, '$1').replace(/ \([^)]*(derived|detail)[^)]*\)$/, '').replace(/ from .*$/, '').trim();
}

/** "A + CC BY 2.0 | B" and "A + B" with "CC0 + CC BY 2.0" name one photographer and licence per part. */
function peopleOf(licence, photographer) {
  const licences = licence.split(' + ');
  return photographer.split(' + ').map((part, k) => {
    const [first, second] = part.split(' | ');
    return second ? { name: personName(second), licence: first } : { name: personName(first), licence: licences[k] ?? licences[0] };
  });
}

const linksIn = (text) => text.match(/https?:\/\/\S+/g) ?? [];
const photosOf = (object) => (object?.sources ?? []).filter((link) => link.includes('commons.wikimedia.org/wiki/File:'));
const commonsPage = (source) => (source.startsWith('File:') ? [`https://commons.wikimedia.org/wiki/${source.replaceAll(' ', '_')}`] : []);
const readable = (id) => (id[0].toUpperCase() + id.slice(1)).replaceAll('_', ' ');

function pictureCredit({ title, author, licence, photographer, source, generated, completed }) {
  if (generated) return { title, reconstructed: author.replace(/^reconstruction after /, '') };
  return { title, people: peopleOf(licence, photographer), links: linksIn(source), completed };
}

function sculptureCredit({ id, licence, source, generated }, object) {
  const title = object?.name.en ?? readable(id);
  if (generated || licence.startsWith('generated')) return { title, reconstructed: '' };
  const [kind, name] = licence.split(' | ');
  const links = [linksIn(source), photosOf(object), commonsPage(source)].find((found) => found.length) ?? [];
  return { title, people: [{ name: personName(name), licence: kind }], links };
}

/** Sources of the pictures and sculptures in the page. `materials` is the list written by pack-textures.mjs. */
export async function collectCredits(materials) {
  const pictures = (await read('textures/art.json')).filter(({ name }) => name in materials);
  const sculptures = await read('sculpts/index.json');
  const objects = (await Promise.all(AREAS.map((area) => read(`ref/interior/${area}.json`)))).flat();
  const byId = new Map(objects.map((object) => [object.id, object]));
  return [...pictures.map(pictureCredit), ...sculptures.map((entry) => sculptureCredit(entry, byId.get(entry.id)))];
}
