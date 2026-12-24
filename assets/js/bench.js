// A page of objects to handle. There is one viewer: it moves to the object you are looking at. Every object keeps
// its own state (lit, turned, apart, half printed). The words choose what the thread pulls; the bead pulls it.
import './object-view.js';
import { prepare, draw } from './rings.js';
import { inks } from './lights.js';

const calm = matchMedia('(prefers-reduced-motion: reduce)'), touch = matchMedia('(hover: none)');
const view = document.createElement('object-view');
// Without WebGL2 the line drawings stay, and a light is all there is to switch.
const flat = !document.createElement('canvas').getContext('webgl2');
document.documentElement.classList.toggle('flat', flat);
const SECONDS = { apart: 1.6, print: 9 };
let here = null, ink = inks();

const benches = [...document.querySelectorAll('.bench[data-src]')].map(el => {
  const b = {
    el, slot: el.querySelector('.slot'), sketch: el.querySelector('canvas'), thread: el.querySelector('.thread'),
    say: el.querySelector('.caption'), light: el.querySelector('[data-do="light"]'), words: [...el.querySelectorAll('[data-pull]')],
    lit: false, at: 0, goal: 0, info: null, over: null, area: 0, home: { turn: Number(el.dataset.turn ?? 24), pitch: Number(el.dataset.pitch ?? 15), zoom: 1 },
  };
  b.eye = b.home;
  b.word = b.words[0];
  b.light?.addEventListener('click', () => { b.lit = !b.lit; show(b); if (flat) sketch(b); });
  for (const word of b.words) word.addEventListener('click', () => press(b, word));
  b.thread.addEventListener('input', () => {
    b.at = b.goal = b.thread.value / b.thread.max;
    show(b);
  });
  return b;
});
const pull = b => b.word.dataset.pull;

// A press pulls the bead to the far end, a second press lets it go back.
function press(b, word) {
  if (word !== b.word) { b.word = word; b.at = b.goal = 0; }
  b.goal = b.goal ? 0 : 1;
  if (pull(b) === 'print') {
    // Going back from the print bed means putting the object together again, not melting it down.
    if (!b.goal) b.at = 0;
    // Without motion, stop halfway: that is where there is something to see.
    else if (calm.matches) b.goal = 0.5;
  }
  if (calm.matches) b.at = b.goal;
  show(b);
  if (b.at !== b.goal) run(b);
}
function run(b) {
  const from = b.at, to = b.goal, what = pull(b), start = performance.now();
  const ms = 1000 * (SECONDS[what] ?? Number(b.word.dataset.seconds ?? 1.8)) * Math.abs(to - from);
  const wait = what === 'print' ? 700 : 0; // the parts lie down on the bed first
  const mine = b.run = {};
  requestAnimationFrame(function tick(now) {
    if (b.run !== mine || b.goal !== to || pull(b) !== what) return;
    const t = Math.max(0, Math.min(1, (now - start - wait) / ms));
    b.at = from + (to - from) * (what === 'print' ? t : t * t * (3 - 2 * t));
    show(b);
    if (t < 1) requestAnimationFrame(tick);
  });
}

const layers = b => Math.max(...b.info.parts.map(p => p.layers));
const lower = s => s[0].toLowerCase() + s.slice(1);
const COUNT = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve'];

// Bring the words, the bead, the caption and the viewer in line with the state.
function show(b) {
  const what = pull(b), active = b.goal > 0, title = b.word.textContent;
  b.light?.setAttribute('aria-pressed', b.lit);
  for (const w of b.words) w.setAttribute('aria-pressed', active && w === b.word);
  b.thread.value = Math.round(b.at * b.thread.max);
  b.thread.style.setProperty('--at', b.at);
  b.thread.classList.toggle('lit', b.lit);
  b.thread.setAttribute('aria-label', title);
  let text;
  if (b.over) {
    const p = b.info.parts.find(p => p.name === b.over), many = p.places.length;
    text = `${p.title}${many > 1 ? `, ${COUNT[many]?.toLowerCase() ?? many} of them` : ''}. ${p.colour === 'black' ? 'Black' : 'White'}.`;
  } else if (what === 'print' && active && b.info) {
    const n = Math.max(1, Math.round(b.at * layers(b)));
    text = `Layer ${n} of ${layers(b)}, ${(n * b.info.layer).toFixed(1)} mm up.`;
  } else if (what === 'apart' && active && b.info) {
    const n = b.info.parts.reduce((a, p) => a + p.places.length, 0);
    text = `${COUNT[n] ?? n} parts. ${touch.matches ? 'Tap' : 'Point at'} one to see its name.`;
  } else if (flat) {
    text = '';
  } else {
    text = `Drag ${touch.matches ? 'sideways ' : ''}to look around. Pull the bead to ${lower(title)}.`;
  }
  if (b.say.textContent !== text) b.say.textContent = text;
  b.thread.setAttribute('aria-valuetext', what === 'print' && active ? text : `${Math.round(b.at * 100)} per cent`);
  if (b === here) pose(b);
}
function pose(b) {
  const what = pull(b), [kind, index] = what.split(' ');
  view.light = b.lit;
  view.apart = kind === 'apart' ? b.at : 0;
  view.move = kind === 'move' ? `${index} ${b.at}` : null;
  view.layer = kind === 'print' && b.goal > 0 && b.info ? Math.max(1, Math.round(b.at * layers(b))) : null;
}

// ---- the viewer goes where you look ----

function host(b) {
  if (b === here) return;
  if (here) { here.over = null; here.slot.classList.remove('live'); sketch(here); show(here); }
  here = b;
  view.setAttribute('aria-label', b.el.getAttribute('aria-label'));
  b.slot.append(view);
  Object.assign(view, b.eye, { home: b.home, src: b.el.dataset.src });
  pose(b);
}
view.addEventListener('ready', e => {
  if (e.detail.key !== here.el.dataset.key) return;
  here.info = e.detail;
  here.slot.classList.add('live');
  show(here);
});
view.addEventListener('view', e => { here.eye = e.detail; });
view.addEventListener('part', e => { if (here?.slot.classList.contains('live')) { here.over = e.detail ?? null; show(here); } });

const eye = new IntersectionObserver(list => {
  for (const e of list) benches.find(b => b.slot === e.target).area = e.intersectionRect.height * e.intersectionRect.width;
  const best = benches.reduce((a, b) => (b.area > a.area ? b : a));
  if (best.area && best.area > (here?.area ?? 0) * 1.15) host(best);
}, { threshold: Array.from({ length: 21 }, (_, i) => i / 20) });
if (!flat) for (const b of benches) eye.observe(b.slot);

// ---- a line drawing holds the place until the viewer comes ----

const drawings = new Map((await (await fetch(document.querySelector('[data-rings]').dataset.rings)).json()).map(o => [o.key, prepare(o)]));
function sketch(b) {
  const o = drawings.get(b.el.dataset.key), box = b.sketch.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, 2);
  if (!o || !box.width) return;
  b.sketch.width = Math.round(box.width * k);
  b.sketch.height = Math.round(box.height * k);
  const ctx = b.sketch.getContext('2d'), high = o.height * 0.966 + o.reach * 0.515;
  const s = Math.min((box.width - 16) / (2.04 * o.span), (box.height - 16) / high);
  ctx.scale(k, k);
  draw(ctx, o, { x: box.width / 2, y: box.height / 2, s, turn: b.eye.turn * Math.PI / 180, up: 1, light: b.lit ? 1 : 0, alpha: 1 }, ink);
}
new ResizeObserver(list => {
  for (const e of list) sketch(benches.find(b => b.sketch === e.target));
}).observe(benches[0].sketch);
for (const b of benches) sketch(b);

// ---- the lights of the room ----

function room(dark) {
  for (const b of benches) { b.lit = dark && !!b.light; show(b); if (b !== here) sketch(b); }
}
addEventListener('lights', () => {
  const was = ink.dark;
  ink = inks();
  if (was !== ink.dark) room(ink.dark);
  else for (const b of benches) sketch(b);
});
room(ink.dark);
function arrive() {
  const b = benches.find(b => b.el.dataset.key === decodeURIComponent(location.hash.slice(1)));
  if (b?.light) { b.lit = true; show(b); }
}
addEventListener('hashchange', arrive);
arrive();
