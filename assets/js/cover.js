// The web: every object is a cell on a thread, seen from above. Point at one and it pops up, lit and with its name, while
// the others make room. The light then walks along the threads to its neighbours. A click opens the object.
import { load, draw, wall, random, smooth, css, nameTag } from './rings.js';
import { inks } from './lights.js';
import { pools } from './pools.js';

const plate = document.querySelector('.plate'), canvas = plate.querySelector('canvas'), nav = plate.querySelector('.cells');
const table = document.createElement('canvas');
table.className = 'table';
table.setAttribute('aria-hidden', 'true');
canvas.before(table);
const pour = pools(table, () => wake());
const ctx = canvas.getContext('2d'), still = matchMedia('(prefers-reduced-motion: reduce)');
const cells = [], sparks = [], within = (low, v, high) => Math.max(low, Math.min(high, v));
let threads = [], ink, W = 0, H = 0, big = 1, time = 0, last = 0, frame = 0, seen = false, raised = null, soon = 0, walker = null, next = 2;
let finger = false, pace = 1, stirred = performance.now(); // the drawing slows down and stops when nobody has moved for a while

// The outlines to draw. A page can have the links already. An object alone in its file has a page to itself.
const files = plate.dataset.rings.trim().split(/\s+/), lists = await Promise.all(files.map(f => load(f))).catch(e => {
  plate.classList.add('bare'); // the names stay
  throw e;
});
for (const [i, list] of lists.entries()) {
  const home = new URL('.', new URL(files[i], location));
  for (const o of list) {
    const rnd = random('cell ' + o.key), link = nav.querySelector(`[href="#${o.key}"]`) ?? document.createElement('a');
    if (!link.isConnected) {
      link.href = home.pathname + (list.length > 1 ? '#' + o.key : '');
      link.innerHTML = nameTag(o);
      nav.append(link);
    }
    link.tabIndex = link === nav.firstElementChild ? 0 : -1;
    link.draggable = false;
    // A flat thing rises only half way, so that its face stays in view. `lift` and `tilt`: what its height and its breadth then add to the drawing.
    const rise = o.height < o.reach / 2 ? 0.55 : 1, pitch = Math.PI / 2 - rise * (Math.PI / 2 - 0.26);
    const c = {
      o, link, rnd, size: 0.86 + 0.34 * rnd(), turn: rnd() * 6.28, spin: (rnd() < 0.5 ? -1 : 1) * (0.02 + 0.02 * rnd()),
      phase: [rnd() * 6.28, rnd() * 6.28], up: 0, light: 0, until: 0, fade: 1, near: [], twin: cells.find(q => q.o.name === o.name),
      x: 0, y: 0, ax: 0, ay: 0, gx: 0, gy: 0, // its home, how far it has stepped aside, and how far it is going to
      rise, lift: o.height * Math.cos(pitch) / 2, tilt: o.reach * Math.sin(pitch),
    };
    cells.push(c);
    listen(c);
  }
}

// A pointer that only passes over a cell leaves the web in peace. And while it crosses the paper to a neighbour, the lamp stays up.
function aim(c, ms) {
  clearTimeout(soon);
  soon = setTimeout(raise, ms, c);
}
function listen(c) {
  const { link } = c;
  link.addEventListener('pointerenter', e => e.pointerType === 'mouse' && aim(c, 60));
  link.addEventListener('pointerleave', e => e.pointerType === 'mouse' && !link.matches(':focus-visible') && aim(null, 220));
  link.addEventListener('click', e => { if (finger && raised !== c) { e.preventDefault(); raise(c); } });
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
// A finger raises a lamp with the first tap and opens it with the second. A tap beside a cell can still become a click on it.
document.addEventListener('pointerdown', e => {
  finger = e.pointerType !== 'mouse';
  if (finger && !e.target.closest?.('.cells a')) raise(null);
});
// Who comes back to the web finds it as it was before the click.
for (const back of ['hashchange', 'pageshow']) addEventListener(back, () => raise(null));

function raise(c) {
  clearTimeout(soon);
  if (raised === c) return;
  if (raised) {
    raised.link.classList.remove('up');
    raised.link.style.width = raised.link.style.height = `${2 * raised.touch}px`;
    if (!still.matches) for (const t of raised.near) send(t, raised);
  }
  raised = c;
  if (c) {
    c.link.classList.add('up');
    c.tag = c.link.querySelector('.tag').offsetWidth / 2;
    shine(c, 8);
  }
  part();
  wake();
}
// A lamp that stands: its size, and where its middle has to be for all of it and its name to stay on the plate.
function standing(c) {
  const s = Math.max(big, 1.22 * c.s), wide = c.o.span * s + 3, tall = (c.lift + c.tilt) * s;
  return { s, wide, tall, x: within(wide, c.x + c.ax, W - wide), y: within(tall + 6, c.y + c.ay, H - tall - 54) };
}
// Where everybody goes while one lamp stands. It grows out of its cell together with its name and pushes the cells beside it,
// and those push the next ones. The lamp itself stays where it is, under the pointer.
function part() {
  const c = raised, others = cells.filter(q => q !== c);
  for (const q of cells) { q.gx = q === c ? c.ax : 0; q.gy = q === c ? c.ay : 0; }
  if (!c) return;
  const to = standing(c), X = c.x + c.ax, Y = c.y + c.ay;
  for (let n = 1; n <= 120; n++) {
    const t = smooth(0, 80, n), mix = (a, b) => a + (b - a) * t, x = mix(X, to.x), y = mix(Y, to.y), h = mix(c.R, to.tall);
    const rooms = [[x, y, mix(c.R, to.wide), h], [within(c.tag + 4, x, W - c.tag - 4), y + h + 30 * t, c.tag * t, 22 * t]];
    for (const q of others) {
      q.gx *= 0.992;
      q.gy *= 0.992;
      for (const [x, y, w, h] of rooms) {
        const dx = q.x + q.gx - x, dy = q.y + q.gy - y, d = Math.hypot(dx, dy) || 1, u = Math.abs(dx) / d / w, v = Math.abs(dy) / d / h;
        const push = (Math.min(1 / Math.max(u, v), 1.15 / Math.hypot(u, v)) + q.R + 6 - d) * 0.6 / d; // out of a box with round corners
        if (push > 0) { q.gx += dx * push; q.gy += dy * push; }
      }
    }
    for (let twice = 0; twice < 2; twice++) {
      others.forEach((a, i) => {
        for (let j = 0; j < i; j++) {
          const b = others[j], dx = a.x + a.gx - b.x - b.gx, dy = a.y + a.gy - b.y - b.gy, d = Math.hypot(dx, dy) || 1, push = (a.R + b.R + 7 - d) * 0.5 / d;
          if (push > 0) { a.gx += dx * push; a.gy += dy * push; b.gx -= dx * push; b.gy -= dy * push; }
        }
      });
      for (const q of others) {
        q.gx = within(q.R + 8, q.x + q.gx, W - q.R - 8) - q.x;
        q.gy = within(q.R + 8, q.y + q.gy, H - q.R - 8) - q.y;
      }
    }
  }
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
  const s = Math.min(Math.sqrt(W * H * (W > 700 ? 0.2 : 0.23) / sum), 2.1), gap = Math.min(30, W * 0.035);
  big = Math.min(H * 0.28, 185) / 110; // most lamps are 110 mm high
  // Spread out evenly to begin with, but a lamp with the name of another starts beside it.
  let n = 0;
  for (const c of cells) {
    c.s = s * c.size; c.R = c.o.reach * c.s; c.touch = Math.max(c.R + 6, 14);
    c.ax = c.ay = c.gx = c.gy = 0;
    if (c.twin) [c.hx, c.hy] = [c.twin.hx + 6, c.twin.hy + 4];
    else { n++; [c.hx, c.hy] = [(0.5 + n * 0.75488) % 1 * W, (0.5 + n * 0.56984) % 1 * H]; }
    c.x = c.hx; c.y = c.hy;
  }
  const low = 30; // room for a name under the lowest cell
  for (let n = 0; n < 420; n++) {
    for (const c of cells) { c.x += (c.hx - c.x) * 0.006; c.y += (c.hy - c.y) * 0.006; }
    for (let i = 0; i < cells.length; i++) for (let j = 0; j < i; j++) {
      const a = cells[i], b = cells[j], dx = a.x - b.x, dy = a.y - b.y, d = Math.hypot(dx, dy) || 1;
      const want = a.R + b.R + gap * 1.9, push = d < want ? (want - d) * 0.32 / d : 0;
      a.x += dx * push; a.y += dy * push; b.x -= dx * push; b.y -= dy * push;
    }
    for (const c of cells) {
      c.x = within(c.R + 8, c.x, W - c.R - 8);
      c.y = within(c.R + 8, c.y, H - c.R - low);
    }
  }
  // Pull the web out to the edges of the plate.
  for (const [at, first, end] of [['x', 8, W - 8], ['y', 8, H - low]]) {
    const row = cells.toSorted((a, b) => a[at] - b[at]), a = row[0], b = row.at(-1), from = a[at], more = (end - b.R - first - a.R) / (b[at] - from);
    if (more > 1) for (const c of cells) c[at] = within(first + c.R, first + a.R + (c[at] - from) * more, end - c.R);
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
    c.link.style.width = c.link.style.height = `${2 * c.touch}px`;
  }
  sparks.length = 0;
  part();
}

// ---- drawing ----

// A thread runs from edge to edge. It lies on the table, so under a lamp that stands it ends at the foot.
const foot = c => c.cy + c.lift * c.cs * c.up;
function ends(t) {
  const { a, b } = t, dx = b.cx - a.cx, dy = foot(b) - foot(a), d = Math.hypot(dx, dy) || 1, sag = Math.min(26, d * 0.09);
  const port = (c, x, y) => {
    const g = Math.atan2(-y, x), r = wall(c.o, g - c.turn) * c.cs * (1 - smooth(0, 0.4, c.up));
    return [c.cx + r * Math.cos(g), foot(c) - r * Math.sin(g)];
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
  const lamps = cells.map(c => [
    left + c.cx, foot(c), (c.o.flame + c.o.height / 2) * c.cs * 0.9, c.light * c.fade, 1 + 2.8 * c.up,
  ]);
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
  const one = c => draw(ctx, c.o, { x: c.cx, y: c.cy, s: c.cs, turn: c.turn, up: c.up * c.rise, light: c.light, alpha: c.fade }, ink);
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

// ---- time ----

function step(dt) {
  time += dt;
  const ease = r => still.matches ? 1 : 1 - Math.exp(-dt * r);
  for (const c of cells) {
    const go = c === raised ? 1 : 0;
    c.up += (go - c.up) * ease(go ? 7.5 : 5);
    if (Math.abs(go - c.up) < 0.002) c.up = go;
    if (c !== raised && time > c.until && !still.matches) c.lit = false;
    c.light += ((c.lit ? 1 : 0) - c.light) * ease(c.lit ? 8 : 1.4);
    c.fade += ((!raised || c === raised || raised.near.some(t => t.a === c || t.b === c) ? 1 : 0.32) - c.fade) * ease(5.5);
    c.ax += (c.gx - c.ax) * ease(6);
    c.ay += (c.gy - c.ay) * ease(6);
    c.cx = c.x + c.ax;
    c.cy = c.y + c.ay;
    c.cs = c.s;
    if (still.matches) { if (c.up) c.turn = 0.5; }
    else {
      c.turn += dt * (c.spin + 0.55 * c.up * Math.sign(c.spin));
      c.cx += 5 * Math.sin(time * 0.17 + c.phase[0]);
      c.cy += 5 * Math.sin(time * 0.13 + c.phase[1]);
    }
    if (!c.up) continue;
    const to = standing(c), t = smooth(0, 1, c.up);
    c.cx += (to.x - c.cx) * t;
    c.cy += (to.y - c.cy) * t;
    c.cs += (to.s - c.cs) * t;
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
// Every link lies on its cell, with a little paper around it. The link of a lamp that stands covers the lamp and its name too.
function place() {
  for (const c of cells) {
    const { link, touch: R } = c, x = c.x + c.ax, y = c.y + c.ay;
    if (c !== raised) { link.style.transform = `translate(${(c.cx - R).toFixed(1)}px, ${(c.cy - R).toFixed(1)}px)`; continue; }
    const to = standing(c), foot = to.y + to.tall + 10, mid = within(c.tag + 4, to.x, W - c.tag - 4);
    const left = Math.min(x - R, to.x - to.wide), right = Math.max(x + R, to.x + to.wide), top = Math.min(y - R, to.y - to.tall), low = Math.max(y + R, foot + 40);
    link.style.width = `${(right - left).toFixed(1)}px`;
    link.style.height = `${(low - top).toFixed(1)}px`;
    link.style.transform = `translate(${left.toFixed(1)}px, ${top.toFixed(1)}px)`;
    link.querySelector('.tag').style.transform = `translate(${(mid - left - c.tag).toFixed(1)}px, ${(foot - top).toFixed(1)}px)`;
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
