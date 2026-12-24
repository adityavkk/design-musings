// Solids from flat outlines: walls between heights, and flat faces. Nothing here knows about sundials.
// An outline is a closed list of [x, y] that keeps its material on the left: edges run anticlockwise, holes clockwise.
// A mesh is a plain list of numbers, nine for each triangle, whose corners run anticlockwise seen from outside.

const { PI, sin, cos, hypot } = Math;

/** What an outline surrounds: more than 0 for an edge, less for a hole. */
export const area = outline => outline.reduce((sum, [x, y], i) => sum + outline.at(i - 1)[0] * y - x * outline.at(i - 1)[1], 0) / 2;

/** A circle as an edge. */
export const circle = ([x, y], r, steps = 48) =>
  Array.from({ length: steps }, (_, i) => [x + r * cos(2 * PI * i / steps), y + r * sin(2 * PI * i / steps)]);

/** The outlines of a line with a width: one with round ends, or the edge and the hole of a closed ring that runs clockwise. */
export function band(points, width, closed = false, steps = 8) {
  const n = points.length, r = width / 2;
  const across = points.map((p, i) => { // half the width, to the left of the way the line runs
    const a = closed ? points.at(i - 1) : points[Math.max(0, i - 1)], b = points[closed ? (i + 1) % n : Math.min(n - 1, i + 1)];
    const x = b[0] - a[0], y = b[1] - a[1], l = hypot(x, y) / r;
    return [-y / l, x / l];
  });
  const side = s => points.map((p, i) => [p[0] + s * across[i][0], p[1] + s * across[i][1]]);
  if (closed) return [side(1).reverse(), side(-1)];
  const end = (i, s) => Array.from({ length: steps - 1 }, (_, k) => { // from one side round to the other
    const a = PI * (k + 1) / steps, [u, v] = across[i];
    return [points[i][0] - s * (u * cos(a) - v * sin(a)), points[i][1] - s * (v * cos(a) + u * sin(a))];
  });
  return [[...side(-1), ...end(n - 1, 1), ...side(1).reverse(), ...end(0, -1)]];
}

const cross = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
const holds = (a, b, c, p) => cross(a, b, p) >= 0 && cross(b, c, p) >= 0 && cross(c, a, p) >= 0;
const meet = (a, b, p, q) => p !== a && p !== b && q !== a && q !== b
  && cross(a, b, p) * cross(a, b, q) <= 0 && cross(p, q, a) * cross(p, q, b) <= 0;

/** Whether a point lies inside an outline. */
export function inside(outline, [x, y]) {
  let odd = false;
  outline.forEach(([bx, by], i) => {
    const [ax, ay] = outline.at(i - 1);
    if (ay > y !== by > y && x < (bx - ax) * (y - ay) / (by - ay) + ax) odd = !odd;
  });
  return odd;
}

/** Cuts a flat shape, an edge with its holes, into triangles that use the corners of the outlines and no others. */
export function fill([edge, ...holes]) {
  const ring = [...edge], out = [];
  // Tie the holes in from left to right, each with a bridge from its leftmost corner to the nearest one in sight, and
  // there always is one. That leaves one long outline.
  const tied = holes.map(hole => {
    const i = hole.reduce((least, p, k) => (p[0] < hole[least][0] ? k : least), 0);
    return [...hole.slice(i), ...hole.slice(0, i)];
  }).sort((a, b) => a[0][0] - b[0][0]);
  tied.forEach((hole, k) => {
    const from = hole[0], open = [ring, ...tied.slice(k)], near = p => hypot(p[0] - from[0], p[1] - from[1]);
    const order = ring.map((p, i) => [near(p), i]).sort((a, b) => a[0] - b[0]);
    const [, at] = order.find(([, i]) => {
      const a = ring.at(i - 1), p = ring[i], b = ring[(i + 1) % ring.length];
      const ahead = cross(a, p, from) > 0, behind = cross(p, b, from) > 0;
      return (cross(a, p, b) > 0 ? ahead && behind : ahead || behind)
        && open.every(line => line.every((q, j) => !meet(p, from, line.at(j - 1), q)));
    });
    ring.splice(at + 1, 0, ...hole, from, ring[at]);
  });
  // Then cut off one corner after the other, always one with nothing else in it.
  for (let i = 0, missed = 0; ring.length > 3; i++) {
    i %= ring.length;
    const a = ring.at(i - 1), b = ring[i], c = ring[(i + 1) % ring.length];
    if (cross(a, b, c) > 1e-10 && ring.every(p => p === a || p === b || p === c || !holds(a, b, c, p))) {
      out.push([a, b, c]);
      ring.splice(i, 1);
      missed = 0;
    } else if (++missed > ring.length) throw new Error('an outline crosses itself');
  }
  return [...out, ring];
}

/** Adds a flat face at a height, seen from above or from below. */
export function face(mesh, outlines, z, up) {
  for (const [a, b, c] of fill(outlines)) for (const p of up ? [a, b, c] : [a, c, b]) mesh.push(p[0], p[1], z);
}

/** Adds a wall along an outline from a lower to a higher z. The upper end may be another outline with as many points. */
export function wall(mesh, outline, low, high, upper = outline) {
  outline.forEach((b, i) => {
    const a = outline.at(i - 1), c = upper[i], d = upper.at(i - 1);
    mesh.push(a[0], a[1], low, b[0], b[1], low, c[0], c[1], high, a[0], a[1], low, c[0], c[1], high, d[0], d[1], high);
  });
}

/** Meshes as one binary STL file in millimetres, as an ArrayBuffer. */
export function stl(meshes, title = '') {
  const all = meshes.flat(), count = all.length / 9, view = new DataView(new ArrayBuffer(84 + 50 * count));
  [...title.slice(0, 79)].forEach((c, i) => view.setUint8(i, c.charCodeAt(0) & 127));
  view.setUint32(80, count, true);
  for (let i = 0; i < count; i++) {
    const v = all.slice(9 * i, 9 * i + 9), u = [0, 1, 2].map(k => v[3 + k] - v[k]), w = [0, 1, 2].map(k => v[6 + k] - v[k]);
    const n = [0, 1, 2].map(k => u[(k + 1) % 3] * w[(k + 2) % 3] - u[(k + 2) % 3] * w[(k + 1) % 3]), l = hypot(...n) || 1;
    [...n.map(x => x / l), ...v].forEach((x, k) => view.setFloat32(84 + 50 * i + 4 * k, x, true));
  }
  return view.buffer;
}
