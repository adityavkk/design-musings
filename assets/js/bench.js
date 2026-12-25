// A page of objects to handle, one or many at a time. There is one viewer: it moves to the object you are looking at.
// Every object keeps its own state (lit, turned, apart, half printed). A word pulls the bead on the thread, which shows
// only then, and you can pull the bead yourself. An object without a model is a line drawing to light and to turn.
import './object-view.js';
import { load, draw } from './rings.js';
import { inks } from './lights.js';

const calm = matchMedia('(prefers-reduced-motion: reduce)'), touch = matchMedia('(hover: none)');
const view = document.createElement('object-view');
// Without WebGL2 the line drawings stay, and a light is all there is to switch.
const flat = !document.createElement('canvas').getContext('webgl2');
document.documentElement.classList.toggle('flat', flat);
const SECONDS = { apart: 1.6, print: 9 };
let here = null, ink = inks(), late = 0, keys = false, moving = false, drawings = new Map();

const benches = [...document.querySelectorAll('.bench[data-key]')].map(el => {
  const b = {
    el, slot: el.querySelector('.slot'), sketch: el.querySelector('canvas'), thread: el.querySelector('.thread'),
    say: el.querySelector('.caption'), light: el.querySelector('[data-do="light"]'), words: [...el.querySelectorAll('[data-pull]')],
    lit: false, at: 0, goal: 0, info: null, over: null, wait: '', failed: false, area: 0, home: { turn: Number(el.dataset.turn ?? 24), pitch: Number(el.dataset.pitch ?? 15), zoom: 1 },
  };
  b.eye = b.home;
  b.word = b.words[0];
  b.solid = !flat && !!el.dataset.src;
  if (b.solid) {
    vacate(b);
    b.slot.addEventListener('focus', () => { if (!moving) { host(b); view.focus({ preventScroll: true }); } });
  } else hand(b);
  b.light?.addEventListener('click', () => { b.lit = !b.lit; show(b); hold(b); });
  if (!b.thread) return b;
  for (const word of b.words) word.addEventListener('click', () => press(b, word));
  b.thread.addEventListener('input', () => {
    call(b);
    b.at = b.goal = b.thread.value / b.thread.max;
    show(b);
  });
  // A finger that only scrolls past may come down on the thread. Then the browser takes over, and nothing has happened.
  let before;
  b.thread.addEventListener('pointerdown', () => { before = { word: b.word, at: b.at, goal: b.goal }; });
  b.thread.addEventListener('pointercancel', () => {
    Object.assign(b, before);
    show(b);
    if (b.at !== b.goal) run(b);
  });
  return b;
});
const pull = b => b.word.dataset.pull, live = b => b.slot.classList.contains('live');

// A press pulls the bead to the far end, a second press lets it go back.
function press(b, word) {
  call(b);
  if (b === here) view.clear();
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
  if (b === here && !live(b)) return; // it starts when the model is there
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
const COUNT = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve'];

// Bring the words, the bead, the caption and the viewer in line with the state.
function show(b) {
  b.light?.setAttribute('aria-pressed', b.lit);
  if (!b.thread) return;
  const what = pull(b), active = b.goal > 0, title = b.word.textContent;
  b.el.classList.toggle('pulled', active || b.at > 0 || b.thread.matches(':active, :focus'));
  for (const w of b.words) w.setAttribute('aria-pressed', active && w === b.word);
  b.thread.value = Math.round(b.at * b.thread.max);
  b.thread.style.setProperty('--at', b.at);
  b.thread.classList.toggle('lit', b.lit);
  b.thread.setAttribute('aria-label', title);
  let text = '';
  if (b.over) {
    const p = b.info.parts.find(p => p.name === b.over), many = p.places.length;
    text = `${p.title}${many > 1 ? `, ${COUNT[many]?.toLowerCase() ?? many} of them` : ''}. ${p.colour === 'black' ? 'Black' : 'White'}.`;
  } else if (what === 'print' && active && b.info) {
    const n = Math.max(1, Math.round(b.at * layers(b)));
    text = `Layer ${n} of ${layers(b)}, ${(n * b.info.layer).toFixed(1)} mm up.`;
  } else if (what === 'apart' && active && b.info) {
    const n = b.info.parts.reduce((a, p) => a + p.places.length, 0);
    text = `${COUNT[n] ?? n} parts. ${touch.matches ? 'Tap' : 'Point at'} one to see its name.`;
  } else if (b.wait && b === here && !live(b)) {
    text = b.wait;
  } else if (keys && b === here) {
    text = 'The arrow keys turn it, plus and minus zoom, and Enter names the parts.';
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

// The Tab key finds a lamp that waits for the viewer too. It calls the viewer and hands it the keyboard.
function vacate(b) {
  b.slot.tabIndex = 0;
  b.slot.setAttribute('role', 'img');
  b.slot.setAttribute('aria-label', b.el.getAttribute('aria-label'));
}
function host(b) {
  if (b === here) return;
  const was = here, held = keys, back = document.activeElement === b.slot;
  here = b;
  keys = false;
  if (was) {
    was.over = null;
    was.slot.classList.remove('live');
    vacate(was);
    sketch(was);
    show(was);
  }
  for (const name of ['tabindex', 'role', 'aria-label']) b.slot.removeAttribute(name);
  view.setAttribute('aria-label', b.el.getAttribute('aria-label'));
  // Whoever scrolls on keeps their place among the keyboard's stops, and finds the viewer there on coming back.
  moving = true;
  if (held) was.slot.focus({ preventScroll: true });
  b.slot.append(view);
  moving = false;
  if (back) view.focus({ preventScroll: true });
  Object.assign(view, b.eye, { home: b.home, src: b.el.dataset.src });
  pose(b);
  b.wait = '';
  clearTimeout(late);
  late = setTimeout(() => tell(b, 'The model is loading.'), 900);
}
function tell(b, text) {
  if (b !== here || live(b)) return;
  b.wait = text;
  show(b);
}
// Pulling something calls the viewer, if any of the lamp is in sight. Until the model is there, the caption says so.
function call(b) {
  if (flat) return;
  if (b.area) host(b);
  if (b === here && b.failed) { b.failed = false; view.removeAttribute('src'); view.setAttribute('src', b.el.dataset.src); }
  tell(b, 'The model is loading.');
}
view.addEventListener('ready', e => {
  if (e.detail.key !== here.el.dataset.key) return;
  here.info = e.detail;
  here.slot.classList.add('live');
  show(here);
  if (here.at !== here.goal) run(here);
});
view.addEventListener('fail', () => { here.failed = true; tell(here, 'The model didn’t load. Press one of the words to try again.'); });
view.addEventListener('view', e => { here.eye = e.detail; });
for (const name of ['focusin', 'focusout']) view.addEventListener(name, () => {
  keys = name === 'focusin' && !!view.shadowRoot.activeElement?.matches(':focus-visible');
  show(here);
});
view.addEventListener('part', e => { if (here && live(here)) { here.over = e.detail ?? null; show(here); } });

const eye = new IntersectionObserver(list => {
  for (const e of list) benches.find(b => b.slot === e.target).area = e.intersectionRect.height * e.intersectionRect.width;
  const best = benches.reduce((a, b) => (b.area > a.area ? b : a));
  if (keys && here.area) return; // it stays with whoever is using the keyboard
  if (best.area && best.area > (here?.area ?? 0) * 1.15) host(best);
}, { threshold: Array.from({ length: 21 }, (_, i) => i / 20) });
for (const b of benches) if (b.solid) eye.observe(b.slot);

// ---- a line drawing holds the place until the viewer comes ----

function sketch(b) {
  const o = drawings.get(b.el.dataset.key), box = b.sketch.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, 2);
  if (!o || !box.width) return; // also before the drawings have come
  b.sketch.width = Math.round(box.width * k);
  b.sketch.height = Math.round(box.height * k);
  const ctx = b.sketch.getContext('2d'), high = o.height * 0.966 + o.reach * 0.515;
  const s = Math.min((box.width - 16) / (2.04 * o.span), (box.height - 16) / high);
  ctx.scale(k, k);
  // The viewer walks round the lamp and the drawing turns the lamp, hence the minus.
  draw(ctx, o, { x: box.width / 2, y: box.height / 2, s, turn: -b.eye.turn * Math.PI / 180, up: 1, light: b.lit ? 1 : 0, alpha: 1 }, ink);
}
function hold(b) { if (!live(b)) sketch(b); }
// Where no viewer comes, the drawing itself turns when it is pulled sideways.
function hand(b) {
  let from = null;
  b.el.classList.add('drawn');
  b.sketch.addEventListener('pointerdown', e => { from = e.clientX; b.sketch.setPointerCapture(e.pointerId); b.el.classList.add('held'); });
  b.sketch.addEventListener('pointermove', e => {
    if (from === null) return;
    b.eye = { ...b.eye, turn: b.eye.turn - (e.clientX - from) * 0.6 };
    from = e.clientX;
    sketch(b);
  });
  for (const end of ['pointerup', 'pointercancel']) b.sketch.addEventListener(end, () => { from = null; b.el.classList.remove('held'); });
}

// ---- the lights of the room ----

function room(dark) {
  for (const b of benches) { b.lit = dark && !!b.light; show(b); hold(b); }
}
addEventListener('lights', () => {
  const was = ink.dark;
  ink = inks();
  if (was !== ink.dark) room(ink.dark);
  else for (const b of benches) sketch(b);
});
room(ink.dark);
// The address can name one object: it is lit, whole and seen from its best side.
const plain = document.title;
function arrive() {
  const b = benches.find(b => b.el.dataset.key === decodeURIComponent(location.hash.slice(1)));
  document.title = b ? `${b.el.getAttribute('aria-label')}, ${plain}` : plain;
  if (!b?.light) return;
  Object.assign(b, { lit: true, word: b.words[0], at: 0, goal: 0, eye: b.home });
  if (b === here) Object.assign(view, b.home);
  show(b);
  hold(b);
}
addEventListener('hashchange', arrive);
arrive();

const files = document.querySelector('[data-rings]').dataset.rings.trim().split(/\s+/);
drawings = new Map((await Promise.all(files.map(f => load(f)))).flat().map(o => [o.key, o]));
// Also when one that was hidden comes up. While a window is being pulled, wait until it rests.
let later;
const size = new ResizeObserver(() => {
  clearTimeout(later);
  later = setTimeout(() => benches.forEach(hold), later ? 120 : 0);
});
for (const b of benches) size.observe(b.sketch);
