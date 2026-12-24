// The cover: every object is a cell on a thread. Point at one and it stands up and lights;
// the light then walks along the threads to its neighbours.
import { prepare, draw, wall, random, smooth, css, nameTag } from './rings.js';
import { inks } from './lights.js';
import { pools } from './pools.js';

const plate = document.querySelector('.plate'), canvas = plate.querySelector('canvas'), nav = plate.querySelector('.cells');
const table = document.createElement('canvas');
table.className = 'table';
table.setAttribute('aria-hidden', 'true');
canvas.before(table);
const pour = pools(table, () => wake());
const ctx = canvas.getContext('2d'), still = matchMedia('(prefers-reduced-motion: reduce)');
const cells = [], sparks = [];
let threads = [], ink, W = 0, H = 0, time = 0, last = 0, frame = 0, seen = false, raised = null, walker = null, next = 2;
let pace = 1, stirred = performance.now(); // the drawing slows down and stops when nobody has moved for a while

for (const source of plate.dataset.rings.trim().split(/\s+/)) {
  const [url, size] = source.split('@'), home = new URL('.', new URL(url, location));
  for (const one of await (await fetch(url)).json()) {
    const o = prepare(one), rnd = random('cell ' + o.key), link = document.createElement('a');
    link.href = `${home.pathname}#${o.key}`;
    link.tabIndex = cells.length ? -1 : 0;
    link.innerHTML = nameTag(o);
    const c = {
      o, link, rnd, size: size * (0.86 + 0.34 * rnd()), turn: rnd() * 6.28, spin: (rnd() < 0.5 ? -1 : 1) * (0.02 + 0.02 * rnd()),
      phase: [rnd() * 6.28, rnd() * 6.28], up: 0, light: 0, until: 0, fade: 1, near: [], x: 0, y: 0, ax: 0, ay: 0,
    };
    cells.push(c);
    nav.append(link);
    listen(c);
  }
}

function listen(c) {
  const { link } = c;
  let touched = false;
  link.addEventListener('pointerenter', e => e.pointerType === 'mouse' && raise(c));
  link.addEventListener('pointerleave', e => e.pointerType === 'mouse' && !link.matches(':focus-visible') && raise(null));
  link.addEventListener('pointerdown', e => { touched = e.pointerType !== 'mouse'; });
  link.addEventListener('click', e => {
    if (touched && raised !== c) { e.preventDefault(); raise(c); }
    touched = false;
  });
  link.addEventListener('focus', () => link.matches(':focus-visible') && raise(c));
  link.addEventListener('blur', () => raised === c && raise(null));
  link.addEventListener('keydown', e => {
    const way = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowDown: [0, 1], ArrowUp: [0, -1] }[e.key];
    if (!way) return;
    e.preventDefault();
    let best = null, least = Infinity;
    for (const q of cells) {
      const dx = q.x - c.x, dy = q.y - c.y, along = dx * way[0] + dy * way[1], off = Math.abs(dx * way[1] + dy * way[0]);
      if (along > 4 && along + 2.2 * off < least) { least = along + 2.2 * off; best = q; }
    }
    if (!best) return;
    link.tabIndex = -1;
    best.link.tabIndex = 0;
    best.link.focus();
  });
}
document.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse' && !e.target.closest?.('.cells a')) raise(null); });

function raise(c) {
  if (raised === c) return;
  if (raised) {
    raised.link.classList.remove('up');
    if (!still.matches) for (const t of raised.near) send(t, raised);
  }
  raised = c;
  if (c) {
    c.link.classList.add('up');
    shine(c, 8);
    const { tall, y } = standing(c), tag = c.link.firstChild.offsetWidth / 2;
    c.room = [[c.x, y, c.R * 1.22, tall], [Math.max(tag + 4, Math.min(W - tag - 4, c.x)), y + tall + 30, tag, 22]];
  }
  wake();
}
// Half the height of a lamp that stands, and where its middle has to be for all of it to stay on the plate.
function standing(c) {
  const tall = (c.o.height * 0.48 + c.o.reach * 0.26) * c.s * 1.22;
  return { tall, y: Math.max(tall + 6, Math.min(H - tall - 54, c.py ?? c.y)) };
}
function shine(c, seconds) {
  c.until = Math.max(c.until, time + seconds * (ink.dark ? 2.6 : 1));
  c.lit = true;
}
function send(t, from, wait = 0) {
  sparks.push({ t, back: t.b === from, at: -wait, takes: 0.7 + Math.hypot(t.a.x - t.b.x, t.a.y - t.b.y) / 260 });
}

// ---- where the cells sit ----

function settle() {
  const box = canvas.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, 2.5);
  if (!box.width) return;
  W = box.width; H = box.height;
  canvas.width = Math.round(W * k); canvas.height = Math.round(H * k);
  ctx.setTransform(k, 0, 0, k, 0, 0);
  const sum = cells.reduce((a, c) => a + (c.o.reach * c.size) ** 2 * Math.PI, 0);
  const s = Math.min(Math.sqrt(W * H * (W > 700 ? 0.2 : 0.23) / sum), 2.1), wide = W >= H, gap = Math.min(30, W * 0.035);
  const rnd = random('plate');
  cells.forEach((c, i) => {
    c.s = s * c.size; c.R = c.o.reach * c.s;
    const along = (i + 0.5) / cells.length, across = 0.5 + 0.32 * Math.sin(i * 2.4) + 0.06 * (rnd() - 0.5);
    [c.x, c.y] = wide ? [along * W, across * H] : [across * W, along * H];
    c.hx = c.x; c.hy = c.y;
  });
  const low = 30; // room for a name under the lowest cell
  for (let n = 0; n < 420; n++) {
    for (const c of cells) { c.x += (c.hx - c.x) * 0.006; c.y += (c.hy - c.y) * 0.006; }
    for (let i = 0; i < cells.length; i++) for (let j = 0; j < i; j++) {
      const a = cells[i], b = cells[j], dx = a.x - b.x, dy = a.y - b.y, d = Math.hypot(dx, dy) || 1;
      const want = a.R + b.R + gap * 1.9, push = d < want ? (want - d) * 0.32 / d : 0;
      a.x += dx * push; a.y += dy * push; b.x -= dx * push; b.y -= dy * push;
    }
    for (const c of cells) {
      c.x = Math.max(c.R + 8, Math.min(W - c.R - 8, c.x));
      c.y = Math.max(c.R + 8, Math.min(H - c.R - low, c.y));
    }
  }
  // Tie two cells together unless a third one sits closer to both.
  threads = [];
  const far = (a, b) => Math.hypot(a.x - b.x, a.y - b.y) - (a.R + b.R) * 0.55;
  for (let i = 0; i < cells.length; i++) for (let j = 0; j < i; j++) {
    const a = cells[i], b = cells[j], d = far(a, b);
    if (cells.every(c => c === a || c === b || Math.max(far(a, c), far(b, c)) >= d)) threads.push({ a, b });
  }
  for (const c of cells) {
    c.near = threads.filter(t => t.a === c || t.b === c);
    c.link.style.width = c.link.style.height = `${2 * c.R}px`;
  }
  sparks.length = 0;
}

// ---- drawing ----

function ends(t) {
  const { a, b } = t, dx = b.px - a.px, dy = b.py - a.py, d = Math.hypot(dx, dy) || 1, sag = Math.min(26, d * 0.09);
  const port = (c, x, y) => {
    const g = Math.atan2(-y, x), r = wall(c.o, g - c.turn) * c.s * (1 - smooth(0, 0.4, c.up));
    return [c.px + r * Math.cos(g), c.py - r * Math.sin(g)];
  };
  const [x, y] = port(a, dx, dy + sag * 2), [u, v] = port(b, -dx, -dy + sag * 2);
  return [x, y, x + (u - x) * 0.3, y + (v - y) * 0.3 + sag, x + (u - x) * 0.7, y + (v - y) * 0.7 + sag, u, v];
}
const on = (p, t) => {
  const s = 1 - t, at = i => s * s * s * p[i] + 3 * s * s * t * p[i + 2] + 3 * s * t * t * p[i + 4] + t * t * t * p[i + 6];
  return [at(0), at(1)];
};

// The light that falls on the table: from every lit lamp, and a little from every light on its way.
function shed() {
  const box = table.getBoundingClientRect(), at = canvas.getBoundingClientRect(), left = at.left - box.left;
  const lamps = cells.map(c => {
    const high = (c.o.flame + c.o.height / 2) * c.s * 0.9, foot = (c.foot ?? c.py) - c.o.reach * 0.26 * c.s;
    return [left + c.px, c.py + (foot - c.py) * c.up, high, c.light * c.fade, 1 + 2.8 * c.up];
  });
  for (const k of sparks) if (k.at > 0) lamps.push([left + k.x, k.y, 16, 0.3 * Math.min(1, 4 * k.at, 4 * (k.takes - k.at))]);
  pour(lamps, {
    width: box.width, height: H, px: Math.min(devicePixelRatio || 1, 2), ink: ink.dark ? ink.lamp : ink.ink,
    weight: ink.dark ? [0.7, 1.7] : [0.5, 0.9], strength: ink.dark ? 0.75 : 0.5,
  });
}

function paint() {
  ctx.clearRect(0, 0, W, H);
  ctx.lineCap = ctx.lineJoin = 'round';
  for (const t of threads) {
    const p = t.path = ends(t), warm = raised && (t.a === raised || t.b === raised);
    ctx.globalAlpha = (warm ? 1 : Math.min(t.a.fade, t.b.fade)) * 0.74;
    ctx.strokeStyle = css(ink.ink);
    ctx.lineWidth = warm ? 1.15 : 0.84;
    ctx.beginPath();
    ctx.moveTo(p[0], p[1]);
    ctx.bezierCurveTo(...p.slice(2));
    ctx.stroke();
    for (const [i, c] of [[0, t.a], [6, t.b]]) {
      if (c.up > 0.2) continue;
      ctx.beginPath();
      ctx.arc(p[i], p[i + 1], 1.9, 0, 7);
      ctx.fillStyle = css(ink.paper);
      ctx.globalAlpha = 1;
      ctx.fill();
      ctx.globalAlpha = 0.7 * c.fade;
      ctx.lineWidth = 0.8;
      ctx.stroke();
    }
  }
  for (const c of cells) if (c.up < 0.02) one(c);
  for (const k of sparks) {
    if (k.at < 0) continue;
    const t = smooth(0, 1, k.at / k.takes), [x, y] = [k.x, k.y] = on(k.t.path, k.back ? 1 - t : t), r = 5 * Math.min(1, 6 * k.at, 6 * (k.takes - k.at) + 0.2);
    ctx.globalAlpha = 1;
    ctx.beginPath();
    for (let i = 0; i < 6; i++) ctx.lineTo(x + r * Math.cos(i * 1.0472 + time), y + r * Math.sin(i * 1.0472 + time));
    ctx.closePath();
    ctx.fillStyle = css(ink.lamp);
    ctx.fill();
    ctx.strokeStyle = css(ink.ink);
    ctx.lineWidth = 1;
    ctx.stroke();
  }
  for (const c of cells) if (c.up >= 0.02) one(c);
  ctx.globalAlpha = 1;
  shed();
}
function one(c) {
  const s = c.s * (1 + 0.22 * c.up), up = standing(c), y = c.py + (up.y - c.py) * smooth(0, 1, c.up);
  c.foot = y + up.tall;
  draw(ctx, c.o, { x: c.px, y, s, turn: c.turn, up: c.up, light: c.light, alpha: c.fade }, ink);
}

// ---- time ----

function step(dt) {
  time += dt;
  for (const c of cells) {
    const ease = r => still.matches ? 1 : 1 - Math.exp(-dt * r);
    const go = c === raised ? 1 : 0;
    c.up += (go - c.up) * ease(go ? 7.5 : 5);
    if (Math.abs(go - c.up) < 0.002) c.up = go;
    if (c !== raised && time > c.until && !still.matches) c.lit = false;
    c.light += ((c.lit ? 1 : 0) - c.light) * ease(c.lit ? 8 : 1.4);
    c.fade += ((!raised || c === raised || raised.near.some(t => t.a === c || t.b === c) ? 1 : 0.32) - c.fade) * ease(5.5);
    // Cells next to a standing lamp step aside, for the lamp and for its name.
    let ax = 0, ay = 0;
    if (raised && c !== raised) for (const [x, y, w, h] of raised.room) {
      const dx = c.x + ax - Math.max(x - w, Math.min(x + w, c.x + ax)), dy = c.y + ay - Math.max(y - h, Math.min(y + h, c.y + ay));
      const d = Math.hypot(dx, dy) || 1, want = c.R + 10;
      if (d < want) { ax += dx / d * (want - d); ay += dy / d * (want - d); }
      ax = Math.max(c.R + 4 - c.x, Math.min(W - c.R - 4 - c.x, ax));
      ay = Math.max(c.R + 4 - c.y, Math.min(H - c.R - 4 - c.y, ay));
    }
    c.ax += (ax - c.ax) * ease(6);
    c.ay += (ay - c.ay) * ease(6);
    c.px = c.x + c.ax;
    c.py = c.y + c.ay;
    if (still.matches) { if (c.up) c.turn = 0.5; continue; }
    c.turn += dt * (c.spin + 0.55 * c.up * Math.sign(c.spin));
    c.px += 5 * Math.sin(time * 0.17 + c.phase[0]);
    c.py += 5 * Math.sin(time * 0.13 + c.phase[1]);
  }
  for (let i = sparks.length - 1; i >= 0; i--) {
    const k = sparks[i];
    k.at += dt;
    if (k.at < k.takes) continue;
    sparks.splice(i, 1);
    const to = k.back ? k.t.a : k.t.b;
    shine(to, 5 + 3 * to.rnd());
    if (k.walk) walker = to;
  }
  if (!still.matches && time > next) {
    next = time + (ink.dark ? 1.7 : 2.6);
    walker ??= cells[0];
    const ways = walker.near.filter(t => t !== walker.came), t = ways[Math.floor(walker.rnd() * ways.length)] ?? walker.near[0];
    if (t && !sparks.some(k => k.walk)) {
      shine(walker, 5);
      send(t, walker);
      sparks.at(-1).walk = true;
      (t.a === walker ? t.b : t.a).came = t;
    }
  }
}
function place() {
  for (const c of cells) {
    c.link.style.transform = `translate(${(c.px - c.R).toFixed(1)}px, ${(c.py - c.R).toFixed(1)}px)`;
    if (c !== raised) continue;
    const tag = c.link.firstChild, half = tag.offsetWidth / 2, x = Math.max(half + 4, Math.min(W - half - 4, c.px));
    tag.style.transform = `translate(${(x - c.px + c.R - half).toFixed(1)}px, ${(c.foot + 10 - c.py + c.R).toFixed(1)}px)`;
  }
}
function tick(now) {
  frame = 0;
  const dt = last ? Math.min(0.06, (now - last) / 1000) : 0.016, rests = !raised && now - stirred > 3400;
  last = now;
  pace += ((rests ? 0 : 1) - pace) * (1 - Math.exp(-dt * (rests ? 2.6 : 9)));
  if (rests && pace < 0.02) pace = 0;
  step(still.matches ? dt : dt * pace);
  paint();
  place();
  if (!still.matches && pace) wake();
}
for (const sign of ['pointermove', 'pointerdown', 'keydown', 'scroll', 'lights']) {
  addEventListener(sign, () => { stirred = performance.now(); if (!pace) rest(); }, { passive: true });
}
function wake() {
  if (!frame && seen && !document.hidden && W) frame = requestAnimationFrame(tick);
}
function rest() { last = 0; wake(); }

ink = inks();
new ResizeObserver(() => { settle(); rest(); }).observe(canvas);
new IntersectionObserver(([e]) => { seen = e.isIntersecting; rest(); }).observe(plate);
document.addEventListener('visibilitychange', rest);
still.addEventListener('change', rest);
addEventListener('lights', e => {
  const was = ink.dark;
  ink = inks();
  if (still.matches) cells.forEach((c, i) => { c.lit = ink.dark && i % 2 === 0; });
  else if (ink.dark && !was) {
    // Someone turned the lights off: the lamps come on one after another, from the switch outwards.
    for (const c of cells) {
      const d = Math.hypot(c.x - W, c.y);
      setTimeout(() => { shine(c, 5 + 6 * c.rnd()); wake(); }, 180 + d * 0.9);
    }
  }
  wake();
});
if (still.matches) cells.forEach((c, i) => { c.lit = ink.dark ? i % 2 === 0 : i % 4 === 0; });
else for (const c of cells) if (c.rnd() < (ink.dark ? 0.6 : 0.2)) shine(c, 4 + 6 * c.rnd());
plate.classList.add('ready');
