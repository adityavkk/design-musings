// Shelves of lamps by other people, drawn from the side, each shelf at one scale. A lamp stands at the left, above its label,
// or hangs from the top. Every drawing is a link. It lights and sways while you point at it.
import { load, draw } from './rings.js';
import { inks } from './lights.js';

const still = matchMedia('(prefers-reduced-motion: reduce)'), touch = matchMedia('(hover: none)').matches, LIFT = Math.cos(0.26), RISE = Math.sin(0.26);
let ink = inks(), frame = 0, last = 0;

const shelves = await Promise.all([...document.querySelectorAll('.shelf')].map(async shelf => {
  const list = await load(shelf.dataset.rings), items = [...shelf.querySelectorAll('[data-key]')].flatMap((link, i) => {
    const o = list.find(o => o.key === link.dataset.key), canvas = link.querySelector('canvas');
    if (!o) return [];
    const rest = o.turn * Math.PI / 180, it = { o, i, canvas, ctx: canvas.getContext('2d'), rest, turn: rest, swing: 0, on: false, light: 0, seen: false, over: false, done: false, ...edges(o, rest) };
    for (const [name, over] of [['pointerenter', true], ['pointerleave', false]]) {
      link.addEventListener(name, e => { if (e.pointerType === 'mouse') { it.over = over; wake(it); } });
    }
    for (const name of ['focus', 'blur']) link.addEventListener(name, () => { it.over = name === 'focus' && link.matches(':focus-visible'); wake(it); });
    return [it];
  });
  // --high says how many units the page keeps free above the shelf.
  return { items, broad: Math.max(...items.map(it => it.o.span)), high: +getComputedStyle(shelf).getPropertyValue('--high'), scale: 1 };
}));
const items = shelves.flatMap(shelf => shelf.items.map(it => Object.assign(it, { shelf })));

// How far a drawing reaches to the left of its axis and below its middle, in its own units.
function edges(o, turn) {
  const cos = Math.cos(turn), sin = Math.sin(turn);
  let left = 0, foot = -Infinity;
  const at = (x, y, z, r) => { left = Math.max(left, y * sin - x * cos + r); foot = Math.max(foot, r - (x * sin + y * cos) * RISE - z * LIFT); };
  for (const r of o.rings) for (let i = 0; i < r.points.length; i += 2) at(r.points[i], r.points[i + 1], r.z, 0);
  for (const l of o.lines) for (const p of l.points) at(p.x, p.y, p.z, l.round);
  return { left, foot };
}

function turnOn(it, on) {
  it.on = on;
  wake(it);
}

function wake(it) {
  if (it) it.done = false; else for (const q of items) q.done = false;
  frame ||= requestAnimationFrame(tick);
}
function tick(now) {
  const dt = last ? Math.min(0.05, (now - last) / 1000) : 0.016;
  frame = 0;
  last = now;
  let busy = false;
  for (const it of items) {
    if (!it.seen || it.done) continue;
    const { o, ctx } = it, goal = it.on || it.over ? 1 : 0, w = it.canvas.width / it.k, h = it.canvas.height / it.k, s = it.shelf.scale;
    it.light = still.matches || Math.abs(goal - it.light) < 0.004 ? goal : it.light + (goal - it.light) * (1 - Math.exp(-dt * 7));
    // A lamp you point at sways, and comes back to its best side.
    let moves = it.over && !still.matches;
    if (moves || it.swing) {
      const full = 2 * Math.PI, next = it.swing + dt * 1.6;
      it.swing = moves || Math.floor(next / Math.PI) === Math.floor(it.swing / Math.PI) ? next % full : 0;
      it.turn = it.rest - 0.3 * Math.sin(it.swing);
      moves ||= it.swing > 0;
    }
    ctx.setTransform(it.k, 0, 0, it.k, 0, 0);
    ctx.clearRect(0, 0, w, h);
    // Every foot stands on the same line, and every cord starts at the top.
    const y = o.hangs ? o.height / 2 * LIFT * s : h - 6 - it.foot * s;
    draw(ctx, o, { x: it.inset + 1 + it.left * s, y, s, turn: it.turn, up: 1, light: it.light, alpha: 1 }, ink);
    it.done = it.light === goal && !moves;
    busy ||= !it.done;
  }
  if (busy) frame = requestAnimationFrame(tick); else last = 0;
}

const size = new ResizeObserver(list => {
  for (const { target, contentRect: r } of list) {
    const it = items.find(i => i.canvas === target);
    it.k = Math.min(devicePixelRatio || 1, 2.5);
    target.width = Math.round(r.width * it.k);
    target.height = Math.round(r.height * it.k);
    it.inset = -parseFloat(getComputedStyle(target).marginLeft) || 0; // room for a lamp that sways
    it.fits = Math.min((r.width - 2 * it.inset) / (2.12 * it.shelf.broad), r.height / it.shelf.high);
  }
  for (const shelf of shelves) shelf.scale = Math.min(...shelf.items.map(it => it.fits ?? Infinity));
  wake();
});
const eye = new IntersectionObserver(list => {
  for (const e of list) { const it = items.find(i => i.canvas === e.target); it.seen = e.isIntersecting; if (it.seen) wake(it); }
}, { rootMargin: '100px' });
for (const it of items) { size.observe(it.canvas); eye.observe(it.canvas); }

// Without a mouse, the lamps light up while they pass the middle of the screen.
if (touch) {
  const middle = new IntersectionObserver(list => {
    for (const e of list) { const it = items.find(i => i.canvas === e.target); it.over = e.isIntersecting && !ink.dark; wake(it); }
  }, { rootMargin: '-35% 0px -35% 0px' });
  for (const it of items) middle.observe(it.canvas);
}

// With the room lights off every lamp comes on.
function room(dark, slow) {
  for (const it of items) {
    if (dark && touch) it.over = false;
    if (slow && !still.matches) setTimeout(turnOn, 120 + it.i * 90, it, dark); else turnOn(it, dark);
  }
}
room(ink.dark, false);
addEventListener('lights', () => {
  const was = ink.dark;
  ink = inks();
  if (was !== ink.dark) room(ink.dark, true);
  wake();
});
