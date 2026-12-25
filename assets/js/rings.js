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

// The objects of one file, ready to draw. All scripts of a page share them.
const files = new Map();
export const load = url => files.get(url) ?? files.set(url, fetch(url).then(r => r.json()).then(list => list.map(prepare))).get(url);

// The name that shows next to an object, and its Japanese name or whose design it follows.
export const nameTag = o => `<span class="tag"><b>${o.name}</b> ${o.by ? `<span>${o.by}</span>` : `<span lang="ja">${o.japanese}</span>`}</span>`;

// Even steps along a closed outline. Every outline starts where it crosses the level line through its middle, on the
// right, so that the points of two layers match.
function even(path, n) {
  const m = path.length / 2, x = i => path[2 * (i % m)], y = i => path[2 * (i % m) + 1];
  let low = Infinity, high = -Infinity;
  for (let i = 0; i < m; i++) { low = Math.min(low, y(i)); high = Math.max(high, y(i)); }
  const level = (low + high) / 2;
  let first = 0, start = -Infinity;
  for (let i = 0; i < m; i++) {
    if (y(i) > level === y(i + 1) > level) continue;
    const at = x(i) + (x(i + 1) - x(i)) * (level - y(i)) / (y(i + 1) - y(i));
    if (at > start) { start = at; first = i; }
  }
  const px = [start], py = [level], at = [0];
  for (let i = 1; i <= m + 1; i++) {
    px.push(i > m ? start : x(first + i));
    py.push(i > m ? level : y(first + i));
    at.push(at[i - 1] + Math.hypot(px[i] - px[i - 1], py[i] - py[i - 1]));
  }
  const out = new Float32Array(2 * n);
  for (let k = 0, i = 0; k < n; k++) {
    const d = at[m + 1] * k / n;
    while (at[i + 1] < d) i++;
    const t = (d - at[i]) / (at[i + 1] - at[i] || 1);
    out[2 * k] = px[i] + (px[i + 1] - px[i]) * t;
    out[2 * k + 1] = py[i] + (py[i + 1] - py[i]) * t;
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
const FINE = 1.3; // where there is room, steps between layers are filled in down to this many mm, so that slopes stay smooth

export function prepare(o) {
  const rnd = random(o.key), heights = [...new Set(o.rings.map(r => r[0]))];
  const steps = heights.slice(1).map((z, i) => z - heights[i]).sort((a, b) => a - b), step = steps[steps.length >> 1] ?? 1;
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
      z: z - mid, black: black === 1, dull: black === 2, reach, round, cx, cy, rod: round < ROD && wide < 1.7 * round + 0.3, raw, nest: 0,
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
  const tied = new Set(rings.map(r => r.next));
  for (const r of rings) if (r.rod && !r.next && !tied.has(r)) r.rod = false;
  // From above, a growth ring is an outline that lies wholly inside the one before it.
  const cells = [];
  for (const r of rings.filter(r => !r.rod && r.round > r.reach * 0.5).sort((a, b) => b.reach - a.reach)) {
    const last = cells.at(-1);
    let fits = true;
    if (last) for (let i = 0; fits && i < r.points.length; i += 2) fits = inside(last.points, r.points[i], r.points[i + 1]);
    if (fits) cells.push(r);
  }
  const heart = cells.at(-1), layers = stack(rings, step), lines = (o.lines ?? []).map(l => thin(l, layers.own, mid));
  for (const r of rings) delete r.raw;
  return { ...o, rings, lines, layers, cells, heart: [heart.cx, heart.cy], flame: o.flame[2] - mid, step, height: o.size[2], reach: cells[0].reach, span: Math.max(...rings.map(r => r.reach), ...lines.flatMap(l => l.points.map(p => Math.hypot(p.x, p.y) + l.round))) };
}

// A thin part: a line of points such as a reed or a vein, or, without a radius, the edge of a sheet such as a leaf.
// Each point knows which way it faces, away from the body beside it.
function thin([black, round, ...p], layers, mid) {
  const points = [];
  for (let i = 0; i < p.length; i += 3) {
    const x = p[i] / 10, y = p[i + 1] / 10, z = p[i + 2] / 10 - mid;
    let nx = x, ny = y, near = Infinity, within = null;
    for (const r of layers.reduce((a, b) => (Math.abs(b.z - z) < Math.abs(a.z - z) ? b : a)).rings) {
      const c = r.points, n = c.length;
      for (let k = 0; !r.rod && k < n; k += 2) {
        const ax = c[k], ay = c[k + 1], bx = c[(k + 2) % n] - ax, by = c[(k + 3) % n] - ay;
        const t = Math.max(0, Math.min(1, ((x - ax) * bx + (y - ay) * by) / (bx * bx + by * by || 1)));
        const dx = x - ax - bx * t, dy = y - ay - by * t, d = Math.hypot(dx, dy);
        if (d < near) { near = d; [nx, ny] = [dx, dy]; within = c; }
      }
    }
    const long = (Math.hypot(nx, ny) || 1) * (within && inside(within, x, y) ? -1 : 1);
    points.push({ x, y, z, nx: nx / long, ny: ny / long });
  }
  return { black: black === 1, dull: black === 2, round: round / 10, points };
}

// The outlines layer by layer, lowest first, with in-between layers where one outline turns into the next.
function stack(rings, step) {
  const layers = [], more = Math.max(1, Math.round(step / FINE));
  for (const r of rings) {
    if (layers.at(-1)?.z !== r.z) layers.push({ z: r.z, rings: [], between: false });
    layers.at(-1).rings.push(r);
  }
  for (const { rings } of layers) {
    for (const r of rings) r.nest = rings.filter(q => q !== r && q.round > r.round && inside(q.points, r.points[0], r.points[1])).length;
  }
  const out = [];
  layers.forEach((layer, i) => {
    out.push(layer);
    const above = layers[i + 1]?.z - layer.z < 1.6 * step ? layers[i + 1] : null; // nothing but thin parts may lie between two layers
    for (let k = 1; above && k < more; k++) out.push({ z: layer.z + (above.z - layer.z) * k / more, rings: [], between: true });
    if (!above) return;
    const met = new Set();
    for (const r of layer.rings) {
      if (r.rod) continue;
      let next = null, least = Infinity;
      for (const q of above.rings) {
        const off = Math.hypot(q.cx - r.cx, q.cy - r.cy), ratio = q.round / r.round;
        if (q.rod || q.black !== r.black || q.dull !== r.dull || q.nest !== r.nest || off > step + 0.35 * r.round || ratio < 0.5 || ratio > 2) continue;
        if (off + Math.abs(q.round - r.round) < least) { least = off + Math.abs(q.round - r.round); next = q; }
      }
      const n = next && Math.max(r.points.length, next.points.length) / 2, a = next && even(r.raw, n), b = next && even(next.raw, n);
      met.add(next);
      for (let k = 1; k < more; k++) {
        const t = k / more, at = out[out.length - more + k];
        if (next) at.rings.push({ ...r, z: at.z, points: a.map((v, j) => v + (b[j] - v) * t), cx: r.cx + (next.cx - r.cx) * t, cy: r.cy + (next.cy - r.cy) * t, round: r.round + (next.round - r.round) * t });
        else if (t <= 0.5) at.rings.push({ ...r, z: at.z });
      }
    }
    // An outline without a partner goes on for half the way, so that nothing shows through where shapes split or join.
    for (const q of above.rings) {
      if (!q.rod && !met.has(q)) for (let k = Math.ceil(more / 2); k < more; k++) out[out.length - more + k].rings.push({ ...q, z: out[out.length - more + k].z });
    }
  });
  return { all: out, own: layers, more };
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
  const { s, light } = v, tall = o.step * s * v.lift, fine = tall > 2.6, edge = 2.3;
  const layers = fine ? o.layers.all : o.layers.own, slab = fine ? tall / o.layers.more : tall;
  // On dark paper white is a dim grey, and black is darker than the room.
  const black = ink.dark ? ink.paper.map(v => v * 0.5) : ink.ink, white = ink.dark ? mix(ink.paper, ink.ink, 0.2) : ink.paper, seam = ink.dark ? ink.ink : ink.paper;
  const far = r => r.cx * v.sin + r.cy * v.cos, runs = facing(o, v, layers);
  ctx.globalAlpha = 1;
  // A solid silhouette first, so that the outline is one line.
  ctx.strokeStyle = css(ink.ink);
  for (const { rings } of layers) {
    for (const r of rings) r.rod ? rod(ctx, r, v, edge) : (trace(ctx, r.points, v, r.z), ctx.lineWidth = slab + edge, ctx.stroke());
  }
  for (const l of o.lines) line(ctx, l, v, edge);
  const lines = list => {
    for (const l of list ?? []) {
      ctx.strokeStyle = css(l.black ? black : mix(white, ink.lamp, l.dull ? 0 : light));
      line(ctx, l, v, 0);
    }
  };
  for (const [i, { rings, between }] of layers.entries()) {
    lines(runs.before[i]);
    // What lies inside another outline is hidden by it. Side by side, the far one comes first.
    for (const r of rings.length > 1 ? rings.toSorted((a, b) => b.nest - a.nest || far(b) - far(a)) : rings) {
      const away = Math.hypot((r.z - o.flame) * 0.8, r.round) / 34;
      const glow = r.black || r.dull ? 0 : light * Math.max(0.3, Math.min(1, 1.35 - 0.4 * away * away));
      ctx.strokeStyle = ctx.fillStyle = css(r.black ? black : mix(white, ink.lamp, glow));
      if (r.rod) { rod(ctx, r, v, 0); continue; }
      trace(ctx, r.points, v, r.z);
      ctx.lineWidth = slab;
      ctx.stroke();
      ctx.fill();
      if (between) continue;
      ctx.globalAlpha = r.black ? (ink.dark ? 0.3 : 0.42) : 0.42 + 0.4 * r.weight;
      ctx.strokeStyle = css(r.black ? seam : ink.dark && light > 0.5 && !r.dull ? mix(ink.paper, ink.lamp, 0.2) : ink.ink);
      ctx.lineWidth = r.black ? 0.5 : 0.65 + 0.35 * r.weight;
      ctx.stroke();
      ctx.globalAlpha = 1;
    }
    lines(runs.after[i]);
  }
}

// Thin parts go between the layers: what faces away from the eye comes before the layers beside it, what faces the eye after them.
function facing(o, v, layers) {
  const before = [], after = [];
  const put = r => {
    const at = Math.max(0, layers.findLastIndex(l => l.z <= (r.away ? r.low - r.round : r.high + r.round)));
    ((r.away ? before : after)[at] ??= []).push(r);
  };
  for (const { black, dull, round, points } of o.lines) {
    let run;
    const back = p => p.nx * v.sin + p.ny * v.cos, whole = !round && points.reduce((sum, p) => sum + back(p), 0) > 0;
    for (let i = 1; i < points.length; i++) {
      const p = points[i - 1], q = points[i], away = round ? back(p) + back(q) > 0 : whole;
      if (run?.away !== away) {
        if (run) put(run);
        run = { black, dull, round, away, points: [p], low: p.z, high: p.z };
      }
      run.points.push(q);
      run.low = Math.min(run.low, q.z);
      run.high = Math.max(run.high, q.z);
    }
    if (run) put(run);
  }
  return { before, after };
}

function line(ctx, l, v, edge) {
  ctx.beginPath();
  for (const p of l.points) ctx.lineTo(v.x + (p.x * v.cos - p.y * v.sin) * v.s, v.y - ((p.x * v.sin + p.y * v.cos) * v.rise + p.z * v.lift) * v.s);
  if (!l.round) { ctx.closePath(); ctx.fillStyle = ctx.strokeStyle; ctx.fill(); }
  ctx.lineWidth = Math.max(l.round && l.round < 0.6 ? 0.7 : 1.1, 1.9 * l.round * v.s) + edge;
  ctx.stroke();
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
