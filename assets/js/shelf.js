// A shelf of objects drawn from the side, all at one scale. A button switches the light of its object,
// a link leads to it.
import { prepare, draw } from './rings.js';
import { inks } from './lights.js';

const shelf = document.querySelector('.shelf'), still = matchMedia('(prefers-reduced-motion: reduce)');
const list = (await (await fetch(shelf.dataset.rings)).json()).filter(o => shelf.querySelector(`[data-key="${o.key}"]`)).map(prepare);
const tall = Math.max(...list.map(o => o.height)), broad = Math.max(...list.map(o => o.span));
let ink = inks(), frame = 0, last = 0;

const items = list.map((o, i) => {
  const button = shelf.querySelector(`[data-key="${o.key}"]`), canvas = button.querySelector('canvas');
  const it = { o, button, canvas, ctx: canvas.getContext('2d'), turn: 0.5 + i * 0.7, on: false, light: 0, seen: false, over: false, done: false };
  if (button.matches('button')) button.addEventListener('click', () => turnOn(it, !it.on));
  for (const [name, over] of [['pointerenter', true], ['pointerleave', false]]) {
    button.addEventListener(name, e => { if (e.pointerType === 'mouse') { it.over = over; wake(it); } });
  }
  return it;
});
const lit = it => it.on !== it.over;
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
    const goal = lit(it) ? 1 : 0, w = it.canvas.width, h = it.canvas.height, k = it.k;
    it.light = still.matches || Math.abs(goal - it.light) < 0.004 ? goal : it.light + (goal - it.light) * (1 - Math.exp(-dt * 7));
    if (it.over && !still.matches) it.turn += dt * 0.5;
    const s = Math.min(w / k / (2.12 * broad), h / k / (tall * 1.02 + broad * 0.56));
    it.ctx.setTransform(k, 0, 0, k, 0, 0);
    it.ctx.clearRect(0, 0, w, h);
    // Every foot stands on the same line.
    const y = h / k - 6 - (it.o.height / 2 * 0.966 + it.o.reach * 0.257 * 0.9) * s;
    draw(it.ctx, it.o, { x: w / k / 2, y, s, turn: it.turn, up: 1, light: it.light, alpha: 1 }, ink);
    it.done = it.light === goal && !it.over;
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
    wake(it);
  }
});
const eye = new IntersectionObserver(list => {
  for (const e of list) { const it = items.find(i => i.canvas === e.target); it.seen = e.isIntersecting; if (it.seen) wake(it); }
}, { rootMargin: '100px' });
for (const it of items) { size.observe(it.canvas); eye.observe(it.canvas); }

// With the room lights off every lamp comes on; a press still switches one.
function room(dark, slow) {
  items.forEach((it, i) => (slow && !still.matches ? setTimeout(turnOn, 120 + i * 90, it, dark) : turnOn(it, dark)));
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
