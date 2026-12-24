// Draws an object from the outlines of its print layers.
// Seen from above it is a cell of growth rings. Seen from the side it is the lamp.

export function random(seed) {
  let a = 1779033703;
  for (const c of seed) a = Math.imul(a ^ c.charCodeAt(0), 3432918353);
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
export const css = c => `rgb(${c.map(Math.round).join(' ')})`;
export function smooth(a, b, t) {
  t = Math.max(0, Math.min(1, (t - a) / (b - a)));
  return t * t * (3 - 2 * t);
}

// Even steps along a closed outline, starting at the same bearing on every ring.
function even(path, n) {
  const m = path.length / 2, at = new Float64Array(m + 1);
  let first = 0, best = -Infinity;
  for (let i = 0; i < m; i++) {
    const v = path[2 * i] - Math.abs(path[2 * i + 1]) * 3;
    if (v > best) { best = v; first = i; }
  }
  const x = i => path[2 * ((i + first) % m)], y = i => path[2 * ((i + first) % m) + 1];
  for (let i = 0; i < m; i++) at[i + 1] = at[i] + Math.hypot(x(i + 1) - x(i), y(i + 1) - y(i));
  const out = new Float32Array(2 * n);
  for (let k = 0, i = 0; k < n; k++) {
    const d = at[m] * k / n;
    while (at[i + 1] < d) i++;
    const t = (d - at[i]) / (at[i + 1] - at[i] || 1);
    out[2 * k] = x(i) + (x(i + 1) - x(i)) * t;
    out[2 * k + 1] = y(i) + (y(i + 1) - y(i)) * t;
  }
  return out;
}

function inside(p, x, y) {
  let odd = false;
  for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) {
    if (p[i + 1] > y !== p[j + 1] > y && x < (p[j] - p[i]) * (y - p[i + 1]) / (p[j + 1] - p[i + 1]) + p[i]) odd = !odd;
  }
  return odd;
}

const ROD = 4.6; // outlines smaller than this (mm) are legs, wires and slats, drawn as one line from layer to layer

export function prepare(o) {
  const rnd = random(o.key), heights = [...new Set(o.rings.map(r => r[0]))];
  const step = heights.length > 1 ? (heights.at(-1) - heights[0]) / (heights.length - 1) : 1;
  const mid = o.size[2] / 2;
  const rings = o.rings.map(([z, black, ...path]) => {
    const raw = path.map(v => v / 10), n = raw.length / 2;
    let reach = 0, area = 0, cx = 0, cy = 0;
    for (let i = 0; i < 2 * n; i += 2) {
      const j = (i + 2) % (2 * n), a = raw[i] * raw[j + 1] - raw[j] * raw[i + 1];
      reach = Math.max(reach, Math.hypot(raw[i], raw[i + 1]));
      area += a / 2;
      cx += (raw[i] + raw[j]) * a / 6;
      cy += (raw[i + 1] + raw[j + 1]) * a / 6;
    }
    const round = Math.sqrt(Math.abs(area) / Math.PI);
    cx /= area || 1;
    cy /= area || 1;
    let wide = 0;
    for (let i = 0; i < 2 * n; i += 2) wide = Math.max(wide, Math.hypot(raw[i] - cx, raw[i + 1] - cy));
    return {
      z: z - mid, black: !!black, reach, round, cx, cy, rod: round < ROD && wide < 2.4 * round + 1,
      points: even(raw, Math.max(24, Math.min(144, Math.round(wide * 2.6)))),
      weight: rnd() ** 1.4, start: rnd(), span: 0.06 + 0.2 * rnd(),
    };
  });
  // Tie each small outline to the nearest one in the layer above.
  for (const r of rings) {
    if (!r.rod) continue;
    let near = step * 2.6;
    for (const q of rings) {
      if (!q.rod || q.black !== r.black || Math.abs(q.z - r.z - step) > step / 2) continue;
      const d = Math.hypot(q.cx - r.cx, q.cy - r.cy);
      if (d < near) { near = d; r.next = q; }
    }
  }
  // From above, a growth ring is an outline that lies wholly inside the one before it.
  const cells = [];
  for (const r of rings.filter(r => !r.rod && r.round > r.reach * 0.5).sort((a, b) => b.reach - a.reach)) {
    const last = cells.at(-1);
    let fits = true;
    if (last) for (let i = 0; fits && i < r.points.length; i += 2) fits = inside(last.points, r.points[i], r.points[i + 1]);
    if (fits) cells.push(r);
  }
  const heart = cells.at(-1);
  return { ...o, rings, cells, heart: [heart.cx, heart.cy], flame: o.flame[2] - mid, step, height: o.size[2], reach: cells[0].reach };
}

// How far the outline seen from above reaches in a given direction, in mm.
export function wall(o, bearing) {
  const p = o.cells[0].points, n = p.length / 2;
  let best = 0, close = -2;
  const x = Math.cos(bearing), y = Math.sin(bearing);
  for (let i = 0; i < n; i++) {
    const d = Math.hypot(p[2 * i], p[2 * i + 1]), c = (p[2 * i] * x + p[2 * i + 1] * y) / d;
    if (c > close) { close = c; best = d; }
  }
  return best;
}

function trace(ctx, p, v, z, from = 0, count = p.length / 2) {
  const n = p.length / 2, whole = count >= n;
  const at = k => {
    const i = 2 * ((from + k + n) % n), u = p[i] * v.cos - p[i + 1] * v.sin, w = p[i] * v.sin + p[i + 1] * v.cos;
    return [v.x + u * v.s, v.y - (w * v.rise + z * v.lift) * v.s];
  };
  ctx.beginPath();
  let a = at(0), b = at(1);
  ctx.moveTo((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
  for (let k = 1; k <= count; k++) {
    a = b;
    b = at(k + 1);
    ctx.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
  }
  if (whole) ctx.closePath();
}

/* view: x, y, s (pixels per millimetre), turn, up (0 seen from above, 1 seen from the side), light and alpha (0 to 1)
   ink:  ink, paper, lamp as [r, g, b]; dark, whether the paper is dark */
export function draw(ctx, o, view, ink) {
  const up = view.up, pitch = Math.PI / 2 - up * (Math.PI / 2 - 0.26);
  const v = { ...view, cos: Math.cos(view.turn), sin: Math.sin(view.turn), rise: Math.sin(pitch), lift: Math.cos(pitch) };
  const side = smooth(0.02, 0.3, up);
  ctx.save();
  ctx.lineJoin = ctx.lineCap = 'round';
  if (side < 1) fromAbove(ctx, o, v, ink, (1 - side) * v.alpha, 1 - side);
  if (side > 0) blend(ctx, o, v, ink, side * v.alpha);
  ctx.restore();
}

function fromAbove(ctx, o, v, ink, a, solid) {
  const { light, s } = v, outer = o.cells[0], R = outer.reach * s;
  // A cell hides what lies under it, also when its ink is pale.
  trace(ctx, outer.points, v, 0);
  ctx.globalAlpha = solid;
  ctx.fillStyle = css(ink.paper);
  ctx.fill();
  // One flat print of lamplight, a hair out of register, the way a second ink lands on paper.
  if (light > 0.01) {
    const off = ink.dark ? 0 : R * 0.05, w = { ...v, x: v.x + off, y: v.y + off * 0.8 };
    ctx.fillStyle = css(ink.lamp);
    for (let k = 0; k < 4; k++) {
      trace(ctx, outer.points, { ...w, s: s * (1 - k * 0.21) }, 0);
      ctx.globalAlpha = a * light * (ink.dark ? [0.2, 0.22, 0.3, 0.45] : [0.5, 0.34, 0.4, 0.5])[k];
      ctx.fill();
    }
  }
  ctx.strokeStyle = css(ink.ink);
  const gap = R > 60 ? 4.2 : R > 34 ? 3.4 : 2.8, core = Math.max(2.6, R * 0.105);
  let last = R, drawn = 0;
  for (const r of o.cells.slice(1)) {
    const here = r.reach * s;
    if (last - here < gap || here < core * 1.9) continue;
    // Where the wall runs flat no layer has an outline: let the ring outside grow inwards.
    const more = Math.floor((last - here) / (gap * 2.1));
    for (let k = more; k > 0; k--) growth(ctx, r, v, (here + (last - here) * k / (more + 1)) / here, a * 0.7);
    growth(ctx, r, v, 1, a, drawn++ % 2 === 0);
    last = here;
  }
  const inner = o.cells.at(-1);
  for (let here = last - gap * 1.6; here > core * 2; here -= gap * 1.6) growth(ctx, inner, v, here / (inner.reach * s), a * 0.6);
  trace(ctx, outer.points, v, 0);
  ctx.globalAlpha = a;
  ctx.lineWidth = R > 34 ? 1.25 : 1.05;
  ctx.stroke();
  const [hx, hy] = o.heart;
  nucleus(ctx, v.x + (hx * v.cos - hy * v.sin) * s, v.y - (hx * v.sin + hy * v.cos) * s, core, v.turn, ink, a, light);
}

function growth(ctx, r, v, scale, a, accent) {
  const w = { ...v, s: v.s * scale }, n = r.points.length / 2;
  trace(ctx, r.points, w, 0);
  ctx.globalAlpha = a * (0.4 + 0.4 * r.weight);
  ctx.lineWidth = 0.6 + 0.3 * r.weight;
  ctx.stroke();
  if (!accent) return;
  trace(ctx, r.points, w, 0, Math.floor(r.start * n), Math.round(r.span * n));
  ctx.globalAlpha = a * 0.85;
  ctx.lineWidth = 1.35;
  ctx.stroke();
}

// The light itself: a solid six-sided core with an eye that opens when it is on.
export function nucleus(ctx, x, y, r, turn, ink, alpha, light) {
  const at = (k, f) => [x + r * f * Math.cos(turn + k * Math.PI / 3), y + r * f * Math.sin(turn + k * Math.PI / 3)];
  ctx.beginPath();
  ctx.moveTo(...at(-0.5, 1.02));
  for (let k = 0; k < 6; k++) ctx.arcTo(...at(k, 1.22), ...at(k + 0.5, 1.02), r * 0.3);
  ctx.closePath();
  ctx.globalAlpha = alpha;
  ctx.fillStyle = css(ink.ink);
  ctx.fill();
  ctx.beginPath();
  ctx.arc(x, y, r * (0.3 + 0.45 * light), 0, 7);
  ctx.fillStyle = css(mix(ink.paper, ink.lamp, light));
  ctx.fill();
}

// Draw the side view on its own sheet first, so that a half faded lamp fades as one thing.
let sheet;
function blend(ctx, o, v, ink, a) {
  if (a > 0.995) return fromTheSide(ctx, o, v, ink);
  const k = ctx.getTransform().a, half = Math.ceil((Math.hypot(o.size[0], o.size[1], o.height) / 2 * v.s + 6) * k);
  sheet ??= document.createElement('canvas');
  if (sheet.width < 2 * half) sheet.width = sheet.height = 2 * half;
  const c = sheet.getContext('2d');
  c.setTransform(1, 0, 0, 1, 0, 0);
  c.clearRect(0, 0, sheet.width, sheet.height);
  c.setTransform(k, 0, 0, k, half, half);
  c.lineJoin = c.lineCap = 'round';
  fromTheSide(c, o, { ...v, x: 0, y: 0 }, ink);
  ctx.globalAlpha = a;
  ctx.drawImage(sheet, 0, 0, 2 * half, 2 * half, v.x - half / k, v.y - half / k, 2 * half / k, 2 * half / k);
}

function fromTheSide(ctx, o, v, ink) {
  const { s, light } = v, slab = o.step * s * v.lift, edge = 2.3;
  const black = ink.dark ? mix(ink.paper, ink.ink, 0.1) : ink.ink, seam = ink.dark ? ink.ink : ink.paper;
  ctx.globalAlpha = 1;
  // A solid silhouette first, so that the outline is one line.
  ctx.strokeStyle = css(ink.ink);
  for (const r of o.rings) r.rod ? rod(ctx, r, v, edge) : (trace(ctx, r.points, v, r.z), ctx.lineWidth = slab + edge, ctx.stroke());
  for (const r of o.rings) {
    const far = Math.hypot((r.z - o.flame) * 0.8, r.round) / 34;
    const glow = r.black ? 0 : light * Math.max(0.3, Math.min(1, 1.35 - 0.4 * far * far));
    ctx.strokeStyle = ctx.fillStyle = css(r.black ? black : mix(ink.paper, ink.lamp, glow));
    if (r.rod) { rod(ctx, r, v, 0); continue; }
    trace(ctx, r.points, v, r.z);
    ctx.lineWidth = slab;
    ctx.stroke();
    ctx.fill();
    ctx.globalAlpha = r.black ? 0.42 : 0.42 + 0.4 * r.weight;
    ctx.strokeStyle = css(r.black ? seam : ink.dark && light > 0.5 ? mix(ink.paper, ink.lamp, 0.2) : ink.ink);
    ctx.lineWidth = r.black ? 0.5 : 0.65 + 0.35 * r.weight;
    ctx.stroke();
    ctx.globalAlpha = 1;
  }
}

function rod(ctx, r, v, edge) {
  const at = q => [v.x + (q.cx * v.cos - q.cy * v.sin) * v.s, v.y - ((q.cx * v.sin + q.cy * v.cos) * v.rise + q.z * v.lift) * v.s];
  const a = at(r), b = r.next ? at(r.next) : [a[0], a[1] - 0.01];
  ctx.beginPath();
  ctx.moveTo(...a);
  ctx.lineTo(...b);
  ctx.lineWidth = Math.max(1.2, 1.85 * r.round * v.s) + edge;
  ctx.stroke();
}
