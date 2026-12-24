// Shelves of objects drawn from the side, each shelf at one scale. A button switches the light of its object, a link
// leads to it. On a shelf with labels each object stands at the left, above its text, or hangs from the top.
import { prepare, draw } from './rings.js';
import { inks } from './lights.js';

const still = matchMedia('(prefers-reduced-motion: reduce)'), LIFT = Math.cos(0.26), RISE = Math.sin(0.26);
const files = new Map(), load = url => files.get(url) ?? files.set(url, fetch(url).then(r => r.json())).get(url);
let ink = inks(), frame = 0, last = 0;

const shelves = await Promise.all([...document.querySelectorAll('.shelf')].map(async shelf => {
  const list = await load(shelf.dataset.rings), labels = shelf.matches('.labels'), items = [...shelf.querySelectorAll('[data-key]')].flatMap((button, i) => {
    const found = list.find(o => o.key === button.dataset.key), canvas = button.querySelector('canvas');
    if (!found) return [];
    // The page gives the turn of the 3D model, which goes round the other way.
    const o = prepare(found), side = button.dataset.turn ? -button.dataset.turn : o.turn, rest = side === undefined ? 0.5 + i * 0.7 : side * Math.PI / 180;
    const it = { o, i, button, canvas, labels, ctx: canvas.getContext('2d'), rest, turn: rest, swing: 0, on: false, light: 0, seen: false, over: false, done: false };
    if (labels) Object.assign(it, edges(o, rest));
    if (button.matches('button')) button.addEventListener('click', () => turnOn(it, !it.on));
    for (const [name, over] of [['pointerenter', true], ['pointerleave', false]]) {
      button.addEventListener(name, e => { if (e.pointerType === 'mouse') { it.over = over; wake(it); } });
    }
    if (labels) for (const name of ['focus', 'blur']) button.addEventListener(name, () => { it.over = name === 'focus' && button.matches(':focus-visible'); wake(it); });
    return [it];
  });
  const tall = Math.max(...items.map(it => it.o.height)), broad = Math.max(...items.map(it => it.o.span));
  // --high says how many units the page keeps free above the shelf.
  return { items, broad, high: +getComputedStyle(shelf).getPropertyValue('--high') || tall * 1.02 + broad * 0.56, scale: 1 };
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

// A press alone decides about a button. A link also lights while you point at it.
const lit = it => it.on || (it.over && !it.button.matches('button'));
function turnOn(it, on) {
  it.on = on;
  if (it.button.matches('button')) it.button.setAttribute('aria-pressed', on);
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
    const { o, ctx } = it, goal = lit(it) ? 1 : 0, w = it.canvas.width / it.k, h = it.canvas.height / it.k, s = it.shelf.scale;
    it.light = still.matches || Math.abs(goal - it.light) < 0.004 ? goal : it.light + (goal - it.light) * (1 - Math.exp(-dt * 7));
    // An object you point at turns. With a label it only sways, and comes back to its best side.
    let moves = it.over && !still.matches;
    if (!it.labels) it.turn += moves ? dt * 0.5 : 0;
    else if (moves || it.swing) {
      const full = 2 * Math.PI, next = it.swing + dt * 1.6;
      it.swing = moves || Math.floor(next / Math.PI) === Math.floor(it.swing / Math.PI) ? next % full : 0;
      it.turn = it.rest - 0.3 * Math.sin(it.swing);
      moves ||= it.swing > 0;
    }
    ctx.setTransform(it.k, 0, 0, it.k, 0, 0);
    ctx.clearRect(0, 0, w, h);
    // Every foot stands on the same line, and every cord starts at the top.
    const half = o.height / 2 * LIFT * s, y = o.hangs ? half : h - 6 - (it.labels ? it.foot * s : half + o.reach * RISE * 0.9 * s);
    draw(ctx, o, { x: it.labels ? it.inset + 1 + it.left * s : w / 2, y, s, turn: it.turn, up: 1, light: it.light, alpha: 1 }, ink);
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
    it.inset = -parseFloat(getComputedStyle(target).marginLeft) || 0; // room for an object that turns
    it.fits = Math.min((r.width - 2 * it.inset) / (2.12 * it.shelf.broad), r.height / it.shelf.high);
  }
  for (const shelf of shelves) shelf.scale = Math.min(...shelf.items.map(it => it.fits ?? Infinity));
  wake();
});
const eye = new IntersectionObserver(list => {
  for (const e of list) { const it = items.find(i => i.canvas === e.target); it.seen = e.isIntersecting; if (it.seen) wake(it); }
}, { rootMargin: '100px' });
for (const it of items) { size.observe(it.canvas); eye.observe(it.canvas); }

// Without a mouse, the lamps on a shelf with labels light up while they pass the middle of the screen.
if (matchMedia('(hover: none)').matches) {
  const middle = new IntersectionObserver(list => {
    for (const e of list) { const it = items.find(i => i.canvas === e.target); it.over = e.isIntersecting && !ink.dark; wake(it); }
  }, { rootMargin: '-40% 0px -40% 0px' });
  for (const it of items) if (it.labels) middle.observe(it.canvas);
}

// With the room lights off every lamp comes on; a press still switches one.
function room(dark, slow) {
  for (const it of items) {
    if (dark && it.labels && matchMedia('(hover: none)').matches) it.over = false;
    if (slow && !still.matches) setTimeout(turnOn, 120 + it.i * 90, it, dark); else turnOn(it, dark);
  }
}
room(ink.dark, false);
addEventListener('lights', e => {
  const was = ink.dark;
  ink = inks();
  if (was !== ink.dark) room(ink.dark, true);
  wake();
});
// The address can name one lamp: arriving from the cover, it is lit.
function arrive() {
  const it = items.find(i => i.o.key === decodeURIComponent(location.hash.slice(1)));
  if (it) turnOn(it, true);
}
addEventListener('hashchange', arrive);
arrive();
