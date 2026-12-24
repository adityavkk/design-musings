// An object as the page's files describe it: its parts, where every copy goes, and where the eye stands.
// Lengths are millimetres. A pose is a turn (quaternion) and the place of the part's middle.

const { PI, sin, cos, min, max, hypot, sqrt, ceil, abs } = Math;
export const clamp = (v, a, b) => max(a, min(b, v));
export const mix = (a, b, t) => a + (b - a) * t;
export const smooth = t => (t = clamp(t, 0, 1), t * t * (3 - 2 * t));
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const blend = (a, b, t) => a.map((v, i) => mix(v, b[i], t));

// ---- turns ----

const about = (degrees, axis = [0, 0, 1]) => {
  const s = sin(degrees * PI / 360) / hypot(...axis);
  return [...axis.map(v => v * s), cos(degrees * PI / 360)];
};
const after = ([a, b, c, d], [x, y, z, w]) => [
  d * x + a * w + b * z - c * y, d * y - a * z + b * w + c * x,
  d * z + a * y - b * x + c * w, d * w - a * x - b * y - c * z];

// The three rows of a turn.
function rows([x, y, z, w]) {
  return [
    [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
    [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
    [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]];
}
const turned = (q, p) => rows(q).map(r => dot(r, p));

function quaternion(m) { // of a matrix by columns
  const t = [m[0] - m[5] - m[10], m[5] - m[0] - m[10], m[10] - m[0] - m[5], m[0] + m[5] + m[10]];
  const i = t.indexOf(max(...t)), s = 2 * sqrt(1 + t[i]);
  const [a, b, c, d, e, f] = [m[6] - m[9], m[8] - m[2], m[1] - m[4], m[1] + m[4], m[8] + m[2], m[6] + m[9]].map(v => v / s);
  return [[s / 4, d, e, a], [d, s / 4, f, b], [e, f, s / 4, c], [a, b, c, s / 4]][i];
}

function between(a, b, t) {
  let c = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
  if (c < 0) { b = b.map(v => -v); c = -c; }
  const angle = Math.acos(min(1, c)), s = sin(angle);
  if (s < 1e-4) return b;
  return a.map((v, i) => (v * sin((1 - t) * angle) + b[i] * sin(t * angle)) / s);
}

// ---- the object ----

// Evenly spread directions, to find the outermost points of a part.
const WAYS = Array.from({ length: 90 }, (_, i) => {
  const z = 1 - (2 * i + 1) / 90, r = sqrt(1 - z * z), a = i * 2.39996;
  return [r * cos(a), r * sin(a), z];
});

export function read(info, bytes) {
  const parts = info.parts.map(p => {
    const steps = new Int16Array(bytes, p.at[0], p.vertices * 6), n = p.vertices, skip = max(1, n >> 12) * 6;
    const best = WAYS.map(() => -Infinity), points = WAYS.map(() => 0);
    const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (let i = 0; i < 6 * n; i += 6) for (let k = 0; k < 3; k++) {
      const v = steps[i + k] / 100;
      if (v < lo[k]) lo[k] = v;
      if (v > hi[k]) hi[k] = v;
    }
    for (let i = 0; i < 6 * n; i += skip) for (let k = 0; k < WAYS.length; k++) {
      const w = WAYS[k], d = steps[i] * w[0] + steps[i + 1] * w[1] + steps[i + 2] * w[2];
      if (d > best[k]) { best[k] = d; points[k] = i; }
    }
    surfaces(p, steps, bytes);
    const middle = lo.map((v, k) => (v + hi[k]) / 2);
    const rim = [...new Set(points)].map(i => [0, 1, 2].map(k => steps[i + k] / 100 - middle[k]));
    return { ...p, black: p.colour === 'black', steps, middle, rim, wide: hi.map((v, k) => v - lo[k]) };
  });
  const copies = parts.flatMap(part => part.places.map((m, i) => {
    const turn = quaternion(m), at = turned(turn, part.middle).map((v, k) => v + m[12 + k]);
    const moves = info.moves.map(v => v.parts.includes(part.name) && { ...v, share: v.share[v.parts.indexOf(part.name)] });
    return { part, home: { turn, at }, apart: part.explode[i], moves };
  }));
  copies.forEach((c, i) => { c.id = i + 1; });
  return { info, bytes, parts, copies, walls: walls(parts, bytes, info), bed: layOut(copies), layers: ceil(max(...parts.map(p => p.wide[2])) / info.layer - 0.01) };
}

// How far the white walls are from the flame: half of what glows is nearer. The lamp is drawn as bright as this asks for,
// so that a wide hem or a tray does not make the rest too bright.
function walls(parts, bytes, { flame, size }) {
  const seen = [];
  for (const { at, triangles, index, steps, places } of parts.filter(p => !p.black)) {
    const corners = new (index === 2 ? Uint16Array : Uint32Array)(bytes, at[1], 3 * triangles), skip = 3 * ceil(triangles / 4096);
    for (const m of places) for (let i = 0; i < corners.length; i += skip) {
      const [a, b, c] = [0, 1, 2].map(k => {
        const j = 6 * corners[i + k];
        return [0, 1, 2].map(r => (m[r] * steps[j] + m[4 + r] * steps[j + 1] + m[8 + r] * steps[j + 2]) / 100 + m[12 + r] - flame[r]);
      });
      const u = b.map((v, k) => v - a[k]), w = c.map((v, k) => v - a[k]), r = hypot(...a);
      const n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
      if (dot(n, a) > 0 && a[2] > -0.3 * r) seen.push([r, hypot(...n)]); // the outside of a wall, not too far below the flame
    }
  }
  const half = seen.reduce((sum, s) => sum + s[1], 0) / 2, wide = (size[0] + size[1]) / 4;
  let sum = 0;
  return min(wide, 1.15 * (seen.sort((a, b) => a[0] - b[0]).find(s => (sum += s[1]) >= half)?.[0] ?? wide));
}

// Numbers the smooth surfaces of a part, in the two spare bytes of each vertex. The files split the vertices
// along every sharp edge, so two triangles belong to one surface when they share vertices.
function surfaces({ at, triangles, vertices, index }, steps, bytes) {
  const corners = new (index === 2 ? Uint16Array : Uint32Array)(bytes, at[1], 3 * triangles);
  const first = Uint32Array.from({ length: vertices }, (_, i) => i);
  const root = i => { while (first[i] !== i) i = first[i] = first[first[i]]; return i; };
  for (let i = 0; i < corners.length; i++) first[root(corners[i])] = root(corners[i % 3 ? i - 1 : i]);
  for (let i = 0; i < vertices; i++) steps[6 * i + 3] = root(i) % 32768;
}

// Rows on the print bed, the deepest parts at the back. Returns the bed's width and depth.
function layOut(copies) {
  const gap = 6, items = copies.map(c => {
    const [w, d] = c.part.wide, flip = d > w + 0.01;
    return { c, flip, w: flip ? d : w, d: flip ? w : d };
  }).sort((a, b) => b.d - a.d || b.w - a.w);
  const room = max(...items.map(i => i.w), 1.15 * sqrt(items.reduce((a, i) => a + (i.w + gap) * (i.d + gap), 0)));
  const lines = [];
  for (const i of items) {
    let line = lines.find(l => l.w + i.w <= room + 0.01);
    if (!line) lines.push(line = { w: 0, d: i.d, items: [] });
    line.items.push(i);
    line.w += i.w + gap;
  }
  const wide = max(...lines.map(l => l.w)) - gap, deep = lines.reduce((a, l) => a + l.d + gap, -gap);
  let y = deep / 2;
  for (const l of lines) {
    let x = (gap - l.w) / 2;
    for (const i of l.items) {
      i.c.bed = { turn: about(i.flip ? 90 : 0), at: [x + i.w / 2, y - l.d / 2, i.c.part.wide[2] / 2] };
      x += i.w + gap;
    }
    y -= l.d + gap;
  }
  return [wide, deep].map(v => 10 * ceil((v + 14) / 10));
}

// Where every copy is now. `apart` and `print` run from 0 to 1, `moves` holds one amount per move.
export function pose(object, { apart, print, moves }) {
  const n = object.copies.length;
  object.copies.forEach((c, i) => {
    let { turn, at } = c.home;
    c.moves.forEach((m, k) => {
      if (!m || !moves[k]) return;
      const t = moves[k] * m.share, q = about(m.turn * t, m.axis);
      turn = after(q, turn);
      at = turned(q, at.map((v, j) => v - m.pivot[j])).map((v, j) => v + m.pivot[j] + m.shift[j] * t);
    });
    at = at.map((v, k) => v + c.apart[k] * apart);
    c.landed = smooth(print * 1.5 - 0.5 * i / n); // one after another
    if (c.landed) {
      turn = between(turn, c.bed.turn, c.landed);
      at = blend(at, c.bed.at, c.landed);
      at[2] += 14 * sin(PI * c.landed);
    }
    c.turn = turn;
    c.at = at;
  });
}

// ---- the eye ----

// Right, up and towards the eye. `turn` walks the eye around the object, `pitch` lifts it.
export function eye(turn, pitch) {
  const a = turn * PI / 180, p = pitch * PI / 180;
  return [
    [cos(a), sin(a), 0],
    [-sin(a) * sin(p), cos(a) * sin(p), cos(p)],
    [sin(a) * cos(p), -cos(a) * cos(p), sin(p)]];
}

// How large the object may be drawn, and the height on the paper of its middle. Every point counts as the
// circle it makes when the object turns, so that turning never changes the size.
export function fit(object, print, pitch, width, height) {
  const p = pitch * PI / 180, box = [0, Infinity, -Infinity, 0];
  const add = (r, z) => {
    box[0] = max(box[0], r);
    box[1] = min(box[1], z * cos(p) - r * sin(p));
    box[2] = max(box[2], z * cos(p) + r * sin(p));
    box[3] = max(box[3], hypot(r, z));
  };
  if (print) add(hypot(...object.bed) / 2, 0);
  for (const c of object.copies) {
    const m = rows((print ? c.bed : c).turn), at = (print ? c.bed : c).at;
    for (const q of c.part.rim) add(hypot(dot(m[0], q) + at[0], dot(m[1], q) + at[1]), dot(m[2], q) + at[2]);
  }
  return { scale: min(width / 2 / box[0], height / (box[2] - box[1])), middle: (box[1] + box[2]) / 2, reach: box[3] };
}

// The matrix from a copy's print pose to what is seen from `middle` along the rows of `view`, by columns,
// and the row that gives back the print height.
export function seen(c, view, middle) {
  const r = rows(c.turn), m = c.part.middle, out = new Float32Array(16), up = new Float32Array(4);
  for (let j = 0; j < 3; j++) {
    const column = [r[0][j], r[1][j], r[2][j]];
    for (let i = 0; i < 3; i++) out[4 * j + i] = dot(view[i], column);
  }
  for (let i = 0; i < 3; i++) {
    out[12 + i] = dot(view[i], c.at) - middle[i] - out[i] * m[0] - out[4 + i] * m[1] - out[8 + i] * m[2];
    up[i] = out[8 + i];
  }
  out[15] = 1;
  up[3] = -(up[0] * out[12] + up[1] * out[13] + up[2] * out[14]);
  return { matrix: out, up };
}

// ---- thin lines in space ----

// The outline of the bed, with a short mark every 10 mm along the front and the left and a longer one every 50.
export function bedLines([w, d]) {
  const x = w / 2, y = d / 2, out = [];
  const add = (a, b, c, e) => out.push([a, b, 0, c, e, 0]);
  add(-x, -y, x, -y); add(x, -y, x, y); add(x, y, -x, y); add(-x, y, -x, -y);
  for (let k = 10; k < w; k += 10) add(k - x, -y, k - x, -y + (k % 50 ? 2 : 4.5));
  for (let k = 10; k < d; k += 10) add(-x, k - y, -x + (k % 50 ? 2 : 4.5), k - y);
  return out;
}

// Points where two copies touch in the finished object, for every pair that comes apart.
export function joints(object) {
  const cell = 1.6, grid = new Map(), found = new Map();
  for (const c of object.copies) {
    const { steps, middle, vertices } = c.part, r = rows(c.home.turn), mine = new Set(), skip = max(1, vertices >> 13) * 6;
    for (let i = 0; i < steps.length; i += skip) {
      const q = [0, 1, 2].map(k => steps[i + k] / 100 - middle[k]), p = r.map((row, k) => dot(row, q) + c.home.at[k]);
      const key = p.map(v => Math.round(v / cell)).join();
      if (mine.has(key)) continue;
      mine.add(key);
      for (const o of grid.get(key) ?? []) {
        if (hypot(...o.apart.map((v, k) => v - c.apart[k])) < 1) continue;
        const pair = o.id + ' ' + c.id;
        if (!found.has(pair)) found.set(pair, { a: o, b: c, points: [] });
        found.get(pair).points.push(p);
      }
    }
    for (const key of mine) grid.has(key) ? grid.get(key).push(c) : grid.set(key, [c]);
  }
  return [...found.values()];
}

// From each pair, the leftmost and the rightmost point as the eye sees them: two rails that show the way back.
// A soft choice, so that the rails glide when the object turns.
export function rails(pairs, view, apart) {
  const out = [];
  for (const { a, b, points } of pairs) {
    const x = points.map(p => dot(view[0], p)), ends = [-1, 1].map(side => {
      const far = max(...x.map(v => v * side)), sum = [0, 0, 0, 0];
      points.forEach((p, i) => {
        const w = Math.exp((x[i] * side - far) * 1.5);
        p.forEach((v, k) => { sum[k] += v * w; });
        sum[3] += w;
      });
      return sum.slice(0, 3).map(v => v / sum[3]);
    });
    if (abs(dot(view[0], ends[0]) - dot(view[0], ends[1])) < 5) ends.splice(0, 2, blend(ends[0], ends[1], 0.5));
    for (const p of ends) out.push([...p.map((v, k) => v + a.apart[k] * apart), ...p.map((v, k) => v + b.apart[k] * apart)]);
  }
  return out;
}
