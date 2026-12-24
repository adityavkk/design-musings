// Writes the print files for eight places, the files for the 3D viewer and the outlines for the cover drawing.
//     node build.mjs
//     node build.mjs 20.7       only the print files for this latitude, into 3d-models/20.7; south is negative
//     node build.mjs --check    writes nothing, but makes the parts for every half degree and looks for holes
import { mkdirSync, writeFileSync } from 'node:fs';
import { PLATE, design, parts, stl } from './dial.js';
import { band, circle } from './solid.js';

const PLACES = {
  'oslo': 59.92, 'london': 51.51, 'new-york': 40.71, 'kyoto': 35.01,
  'mumbai': 19.08, 'singapore': 1.28, 'sao-paulo': -23.53, 'sydney': -33.87,
};
const SHOWN = 'kyoto'; // the one in the 3D viewer and on the cover
const LAYER = 0.2; // of the printer, in mm
const DENSITY = 1.24e-3; // of PLA, in g per mm3
const { round, hypot, cos, PI } = Math;
const here = path => new URL(path, import.meta.url);
const write = (path, data) => { mkdirSync(here(path.replace(/[^/]*$/, './')), { recursive: true }); writeFileSync(here(path), data); };

if (process.argv.includes('--check')) {
  // Closed: every edge of a triangle has a neighbour that runs along it the other way.
  const open = mesh => {
    const edges = new Map(), corner = i => mesh.slice(i, i + 3).map(v => v.toFixed(4)).join();
    for (let i = 0; i < mesh.length; i += 9) {
      const [a, b, c] = [corner(i), corner(i + 3), corner(i + 6)];
      for (const [p, q] of [[a, b], [b, c], [c, a]]) if (edges.get(q + ' ' + p) === 1) edges.delete(q + ' ' + p); else edges.set(p + ' ' + q, (edges.get(p + ' ' + q) ?? 0) + 1);
    }
    return edges.size;
  };
  const bad = [];
  for (let l = -60; l <= 60; l += 0.5) {
    try { for (const [name, mesh] of Object.entries(parts(design(l, LAYER)))) if (open(mesh)) bad.push(`${l} ${name} has ${open(mesh)} open edges`); }
    catch (e) { bad.push(`${l} ${e.message}`); }
  }
  console.log(bad.length ? bad.join('\n') : 'closed at every half degree from 60 south to 60 north');
  process.exit(bad.length ? 1 : 0);
}

// ---- print files ----

function print(place, latitude) {
  const { whole, ...rest } = parts(design(latitude, LAYER));
  for (const [name, mesh] of Object.entries({ ...rest, 'one-colour': whole })) {
    write(`3d-models/${place}/${name}.stl`, new Uint8Array(stl([mesh], `sundial ${place} ${name}, millimetres`)));
  }
}

if (process.argv.length > 2) {
  const latitude = Number(process.argv[2]);
  if (!(Math.abs(latitude) <= 60)) { console.log('Give a latitude between -60 and 60, such as 20.7 or -33.9.'); process.exit(1); }
  print(latitude, latitude);
  console.log(`3d-models/${latitude}: plate, lines, pin and one-colour`);
  process.exit();
}
for (const [place, latitude] of Object.entries(PLACES)) print(place, latitude);

// ---- the 3D viewer, see docs/object-files.md ----

// A mesh as vertices of 12 bytes and triangles. Corners on a smooth surface share a vertex, a sharp edge has its own on either side.
function pack(mesh) {
  const at = mesh.map(v => round(100 * v)), faces = [], around = new Map(), known = new Map(), vertices = [], corners = [];
  const key = i => at.slice(i, i + 3).join();
  for (let i = 0; i < mesh.length; i += 9) {
    const [u, v] = [3, 6].map(k => [0, 1, 2].map(j => mesh[i + k + j] - mesh[i + j]));
    const n = [0, 1, 2].map(j => u[(j + 1) % 3] * v[(j + 2) % 3] - u[(j + 2) % 3] * v[(j + 1) % 3]), size = hypot(...n);
    const face = { size, n: n.map(x => x / size) };
    faces.push(face);
    for (const k of [0, 3, 6]) around.set(key(i + k), [...around.get(key(i + k)) ?? [], face]);
  }
  for (let i = 0; i < mesh.length; i += 3) {
    const { n } = faces[Math.floor(i / 9)], sum = [0, 0, 0];
    for (const f of around.get(key(i))) {
      if (f.n[0] * n[0] + f.n[1] * n[1] + f.n[2] * n[2] > cos(38 * PI / 180)) f.n.forEach((x, j) => { sum[j] += x * f.size; });
    }
    const vertex = [...at.slice(i, i + 3), ...sum.map(x => round(127 * x / hypot(...sum)))], name = vertex.join();
    if (!known.has(name)) { known.set(name, vertices.length); vertices.push(vertex); }
    corners.push(known.get(name));
  }
  const bytes = new DataView(new ArrayBuffer(12 * vertices.length));
  vertices.forEach((v, i) => v.forEach((x, j) => (j < 3 ? bytes.setInt16(12 * i + 2 * j, x, true) : bytes.setInt8(12 * i + 5 + j, x))));
  return { vertices, corners, bytes: Buffer.from(bytes.buffer) };
}

function volume(mesh) {
  let sum = 0;
  for (let i = 0; i < mesh.length; i += 9) {
    const [a, b, c, d, e, f, g, h, k] = mesh.slice(i, i + 9);
    sum += a * (e * k - f * h) + b * (f * g - d * k) + c * (d * h - e * g);
  }
  return sum / 6;
}

const dial = design(PLACES[SHOWN], LAYER), { at, pin, foot } = dial, solids = parts(dial), top = PLATE.thick + pin.height;
const PARTS = [
  { name: 'plate', title: 'Plate', colour: 'white', note: 'Prints as it lies. The groove underneath holds the pin when the dial is in your pocket.', lift: 0 },
  { name: 'lines', title: 'Lines', colour: 'black', note: 'Two layers on top of the plate, printed in one go with it.', lift: 14 },
  { name: 'pin', title: 'Pin', colour: 'black', note: 'Prints standing on its foot, with a brim. It pushes into the hole.', lift: 30, place: [...at, PLATE.thick - foot.deep] },
];
let bin = Buffer.alloc(0);
const packed = PARTS.map(({ lift, place = [0, 0, 0], ...part }) => {
  const mesh = solids[part.name], { vertices, corners, bytes } = pack(mesh), wide = vertices.length > 65535, start = bin.length;
  const index = Buffer.from((wide ? Uint32Array : Uint16Array).from(corners).buffer), heights = vertices.map(v => v[2] / 100).sort((a, b) => a - b);
  bin = Buffer.concat([bin, bytes, index, Buffer.alloc(-index.length & 3)]);
  return {
    ...part, vertices: vertices.length, triangles: corners.length / 3, at: [start, start + bytes.length], index: wide ? 4 : 2,
    places: [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, ...place.map(v => +v.toFixed(3)), 1]], explode: [[0, 0, lift]],
    grams: +(volume(mesh) * DENSITY).toFixed(1), layers: round((heights.at(-1) - heights[0]) / LAYER),
  };
});

// Outlines of the plate, the closed rings and the pin. What comes later covers what lies below it, so each ring is a
// black disc with a white one on top, a hair higher every time.
const rings = [], add = (z, colour, line) => rings.push({ z: +z.toFixed(2), colour, paths: [line.flatMap(p => p.map(v => round(10 * v)))] });
const some = line => line.filter((_, i) => i % 3 === 0);
for (const z of [0.4, 1.6, 2.8, 4]) add(z, 'white', dial.outline);
let height = PLATE.thick;
for (const ring of dial.rings.filter(r => r.closed).reverse()) {
  const [outer, inner] = band(ring.points, ring.width, true);
  add(height += 0.02, 'black', some(outer));
  add(height += 0.02, 'white', some(inner.toReversed()));
}
add(height += 0.02, 'black', some(dial.core));
for (let z = PLATE.thick + PLATE.relief; z < top + 0.01; z += (pin.height - PLATE.relief) / 11) {
  add(z, 'black', circle(at, foot.radius + (pin.tip - foot.radius) * (z - PLATE.thick - PLATE.relief) / (pin.height - PLATE.relief), 12));
}

const [w, d] = [0, 1].map(k => Math.max(...dial.outline.map(p => p[k])));
const info = {
  key: 'sundial', name: 'Sundial', japanese: '日時計', bin: 'sundial.bin', size: [2 * w, 2 * d, top].map(v => +v.toFixed(1)),
  bounds: [-w, -d, 0, w, d, top].map(v => +v.toFixed(2)), flame: [...at, top].map(v => +v.toFixed(2)), layer: LAYER, parts: packed, rings,
  moves: [{ title: 'Lift the pin out', parts: ['pin'], turn: 0, shift: [0, 0, 26], axis: [0, 0, 1], pivot: [0, 0, 0], share: [1] }],
};
write('web/sundial.json', JSON.stringify(info));
write('web/sundial.bin', bin);

// ---- the cover, the same as tools/rings.py makes ----

const { key, name, japanese, size, flame } = info;
write('rings.json', JSON.stringify([{ key, name, japanese, size, flame, rings: rings.flatMap(r => r.paths.map(p => [r.z, +(r.colour === 'black'), ...p])) }]));
