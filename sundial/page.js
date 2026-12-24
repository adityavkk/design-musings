// The page of the sundial: turn the dial, move the sun, choose a place, take the files home. Nothing leaves the page.
import { sun, hourAngle, shadow, design, parts, stl } from './dial.js';
import { PLACES, here } from './places.js';
import { DAY, near, sky, setting, moment, when, right, reach, tracks } from './sky.js';
import { prepare, draw } from './draw.js';
import { inks } from '../assets/js/lights.js';

const calm = matchMedia('(prefers-reduced-motion: reduce)'), touch = matchMedia('(hover: none)');
const $ = s => document.querySelector(s), bench = $('.dial'), canvas = bench.querySelector('canvas'), ctx = canvas.getContext('2d');
const thread = bench.querySelector('.thread'), say = bench.querySelector('.caption'), select = $('#place'), words = [...bench.querySelectorAll('[data-pull]')];

// `latitude` is the place's own, except while the dial glides from one place to the next.
let ink = inks(), place = here(), latitude = place.latitude, dial, box = null, view = null, frame = 0, run = null, live = true;
// The bead is `at` 0 to 1 on its way to `goal`, and `word` says what it pulls, starting from the time `base` and the turn `start`.
let time = Date.now(), turn = 0, start = 0, word = words[0], at = 0, goal = 0, hour = 1.5, base = time;
const now = (t = time) => moment(place, t, latitude), aim = m => Math.abs(near(turn - right(m)));

// ---- what it says ----

const WHOLE = ['', 'one', 'two', 'three'], PART = ['', 'a quarter', 'half', 'three quarters'];
const BELL = { '-2': 'five', '-1': 'four', 0: 'nine', 1: 'eight', 2: 'seven' };
function told(k, bells = true) {
  const q = Math.round(k * 4), n = Math.abs(q) >> 2, r = Math.abs(q) & 3;
  const length = !n ? (r === 2 ? 'half an old hour' : `${PART[r]} of an old hour`) : `${WHOLE[n]}${r ? ` and ${r === 2 ? 'a half' : PART[r]}` : ''} old hour${n > 1 || r ? 's' : ''}`;
  const text = q ? `${length[0].toUpperCase()}${length.slice(1)} ${q < 0 ? 'before' : 'after'} noon` : 'Noon';
  return bells && !r && BELL[q / 4] ? `${text}, when the bells struck ${BELL[q / 4]}` : text;
}
const clock = t => new Intl.DateTimeFormat('en-GB', { timeZone: place.zone, hour: '2-digit', minute: '2-digit' }).format(t);
const date = t => new Intl.DateTimeFormat('en-GB', { timeZone: place.zone, day: 'numeric', month: 'long' }).format(t);

function caption(m) {
  if (m.up <= 0) return `The sun is down in ${place.name}. Let the day pass to bring it back.`;
  if (aim(m) > 2) return `Turn the dial ${touch.matches ? 'with your finger ' : ''}until the shadow points at the long line, today.`;
  if (reach(m, dial.d.pin) > dial.rim(m.longitude)[0]) return `${date(time)}, ${clock(time)}. The sun is so low that the shadow runs off the dial.`;
  if (word.dataset.pull === 'year' && goal) return `${date(time)}, ${told(m.k, false).toLowerCase()}. It is the same ring all year.`;
  const text = told(m.k);
  return `${text}. The clock ${text.includes('bells') ? '' : `in ${place.name} `}says ${clock(time)}.`;
}

// ---- drawing ----

function paint() {
  frame = 0;
  if (!box) return;
  const m = now(), small = box.width < 480, rim = dial.rim(m.longitude), long = reach(m, dial.d.pin);
  const inner = dial.far + (small ? 4 : 5), outer = inner + (small ? 13 : 20), s = Math.min(box.width / 2, box.height / 2) / (outer + 5);
  view = {
    x: box.width / 2, y: box.height / 2, s, turn, sun: m, reach: long, today: m.longitude, rim, inner, outer, tracks: tracks(latitude, m.longitude),
    hit: long < rim[0] ? Math.max(0, 1 - Math.max(0, aim(m) - 1) / 2) : 0, hour: dial.rings.map(r => r.hour).find(h => Math.abs(h - Math.abs(m.k)) < 0.07) ?? null,
    disc: small ? 3.4 : 3.8, label: date(time), font,
  };
  ctx.setTransform(box.k, 0, 0, box.k, 0, 0);
  ctx.clearRect(0, 0, box.width, box.height);
  draw(ctx, dial, view, ink);
  const text = caption(m);
  if (say.textContent !== text) say.textContent = text;
  for (const w of words) w.setAttribute('aria-pressed', w === word && goal > 0);
  thread.value = Math.round(at * thread.max);
  thread.style.setProperty('--at', at);
  thread.setAttribute('aria-label', word.textContent);
  thread.setAttribute('aria-valuetext', text);
}
const font = `390 16px ${getComputedStyle(document.body).fontFamily}`;
const show = () => { frame ||= requestAnimationFrame(paint); };

// ---- the words and the bead ----

function follow() {
  const pull = word.dataset.pull;
  if (pull === 'turn') turn = start + near(right(now()) - start) * at;
  else {
    if (pull === 'day') {
      const h = setting(latitude, sun(new Date(base)).declination) * 0.97;
      time = when(place, base, -h + 2 * h * at);
    } else {
      const t = base + 365.2422 * DAY * at;
      time = when(place, t, hourAngle(latitude, sun(new Date(t)).longitude, Math.abs(hour)) * Math.sign(hour));
    }
    turn = right(now());
  }
  show();
}
function begin(w) {
  word = w; at = 0; goal = 1; base = time; start = turn;
  const { k } = now();
  hour = Math.abs(k) > 0.4 && Math.abs(k) < 2.1 ? k : 1;
}
function press(w) {
  live = false;
  if (w === word && goal) goal = 0; else begin(w);
  const pull = w.dataset.pull, from = at, to = goal;
  if (calm.matches) { at = pull === 'turn' ? to : to / 2; return follow(); }
  const ms = { turn: 1100, day: 9000, year: 12000 }[pull] * Math.abs(to - from), t0 = performance.now(), mine = run = {};
  requestAnimationFrame(function tick(t1) {
    if (run !== mine) return;
    const t = ms ? Math.max(0, Math.min(1, (t1 - t0) / ms)) : 1;
    at = from + (to - from) * (pull === 'turn' ? t * t * (3 - 2 * t) : t);
    follow();
    if (t < 1) requestAnimationFrame(tick);
  });
}
for (const w of words) w.addEventListener('click', () => press(w));
thread.addEventListener('input', () => {
  const to = thread.value / thread.max;
  run = null; live = false;
  if (!goal) begin(word);
  at = to;
  if (!at) goal = 0; // back at the start, nothing is pulled any more
  follow();
});
// A finger that only scrolls past may come down on the thread. Then the browser takes over, and nothing has happened.
let before;
thread.addEventListener('pointerdown', () => { before = { time, turn, start, word, at, goal, hour, base, live }; });
thread.addEventListener('pointercancel', () => {
  run = null;
  ({ time, turn, start, word, at, goal, hour, base, live } = before);
  show();
});
$('[data-do="now"]').addEventListener('click', () => { run = null; goal = at = 0; live = true; time = Date.now(); settle(); });

// ---- by hand: turn the dial, or move the sun along its way ----

// What there is to hold at this spot of the drawing, counted from the middle: the sun, the dial or nothing.
function grip(x, y, finger) {
  const far = Math.hypot(x, y) / view.s, b = view.sun.bearing * Math.PI / 180;
  const u = view.outer - (view.outer - view.inner) * Math.max(0, view.sun.up) / 90;
  if (Math.hypot(x / view.s - Math.sin(b) * u, y / view.s + Math.cos(b) * u) < Math.max(view.disc + 2, 24 / view.s)) return 'sun';
  // A finger turns the dial by its outer part. In the middle, where a dial is hard to turn, it scrolls the page.
  return far <= dial.far + 2 && !(finger && far < dial.far * 0.35) ? 'dial' : null;
}
// The browser must not scroll with a finger that turns the dial.
canvas.addEventListener('touchstart', e => {
  const box = canvas.getBoundingClientRect(), [t] = e.changedTouches;
  if (view && e.cancelable && e.touches.length === 1 && grip(t.clientX - box.x - view.x, t.clientY - box.y - view.y, true)) e.preventDefault();
}, { passive: false });
canvas.addEventListener('pointerdown', e => {
  if (!view || (e.pointerType === 'mouse' && e.button)) return;
  const spot = q => [q.offsetX - view.x, q.offsetY - view.y], [x, y] = spot(e), held = grip(x, y, e.pointerType === 'touch'), onSun = held === 'sun';
  if (!held) return;
  canvas.setPointerCapture(e.pointerId);
  run = null; live = false; goal = at = 0; word = words[0];
  bench.classList.add('held');
  let last = Math.atan2(y, x);
  const move = q => {
    const [x, y] = spot(q), a = Math.atan2(y, x);
    if (onSun) {
      // the moment of this day at which the bearing of the sun is closest to that of the pointer
      const want = a * 180 / Math.PI + 90, h = setting(latitude, now().declination);
      let best = Infinity, found = time;
      for (let i = -120; i <= 120; i++) { const t = when(place, time, h * i / 120), d = Math.abs(near(now(t).bearing - want)); if (d < best) { best = d; found = t; } }
      time = found;
    } else turn += near((a - last) * 180 / Math.PI);
    last = a;
    show();
  };
  const stop = () => {
    canvas.removeEventListener('pointermove', move);
    for (const name of ['pointerup', 'pointercancel']) canvas.removeEventListener(name, stop);
    bench.classList.remove('held');
    if (aim(now()) < 4) turn = right(now()); // close enough: it settles on the day
    show();
  };
  canvas.addEventListener('pointermove', move);
  for (const name of ['pointerup', 'pointercancel']) canvas.addEventListener(name, stop);
});

// ---- the place ----

for (const p of PLACES) select.add(new Option(p.name, p.name));
select.value = place.name;
const write = (s, text) => { for (const el of document.querySelectorAll(s)) el.textContent = text; };
const draft = (l, step) => { latitude = l; dial = prepare(design(l, step)); };
function settle(first) {
  const m = now(), long = reach(m, dial.d.pin);
  // At night and around noon there is no end of a shadow to see: then the dial opens on the middle of the afternoon.
  if (first && (m.up <= 0 || long > dial.rim(m.longitude)[0] || long < shadow(latitude, m.longitude, 0.9, dial.d.pin))) {
    live = false;
    time = when(place, time, hourAngle(latitude, m.longitude, 1.5));
  }
  turn = right(now()) - 38;
  show();
}
function tell() {
  const old = l => Math.round(hourAngle(place.latitude, l, 3) * 4 / 3);
  write('.town', place.name);
  write('.where', `${Math.abs(place.latitude).toFixed(1)} degrees ${place.latitude < 0 ? 'south' : 'north'}`);
  write('.june', old(90));
  write('.december', old(270));
  const today = Date.now(), { longitude } = moment(place, today), { rings } = design(place.latitude);
  // The clock times of the rings that the shadow can reach today.
  const met = rings.filter(r => meets(r, longitude));
  $('.times').hidden = !met.length;
  $('.times tbody').innerHTML = met.map(({ hour }) => {
    const [before, after] = [-hour, hour].map(k => clock(when(place, today, hourAngle(place.latitude, longitude, k))));
    return `<tr><th scope="row">${NAMES[hour]}</th><td>${before}</td><td>${after}</td></tr>`;
  }).join('');
  write('.noon', clock(when(place, today, 0)));
  // In the far north the winter sun is too low for some rings, or for all of them.
  const few = n => { const days = Array.from({ length: 180 }, (_, i) => 2 * i + 90).filter(l => rings.filter(r => meets(r, l)).length <= n); return days.length ? [days[0], days.at(-1)].map(l => date(around(l))).join(' to ') : ''; };
  const none = few(0), one = few(1);
  $('.rest').hidden = !none && !one;
  write('.rest', none ? `From ${none} the sun stays too low in ${place.name} for any ring, and the dial has time off.` : one ? `From ${one} the sun in ${place.name} is so low that only the first ring is within reach.` : '');
}
const NAMES = { 1: 'One, the first ring', 1.5: 'One and a half', 1.75: 'One and three quarters', 2: 'Two, the broad ring', 2.25: 'Two and a quarter' };
const meets = (ring, l) => ring.closed || [l, l + 360].some(a => a >= ring.days[0] && a <= ring.days[1]);
/** The day nearest to now on which the sun is at this longitude. */
function around(l) { let t = Date.now(); for (let i = 0; i < 6; i++) t += near(l - sun(new Date(t)).longitude) * 365.2422 / 360 * DAY; return t; }
select.addEventListener('change', () => {
  const from = latitude, t0 = performance.now(), mine = run = {};
  place = PLACES.find(p => p.name === select.value);
  goal = at = 0; time = Date.now(); live = true;
  tell();
  requestAnimationFrame(function tick(t1) {
    if (run !== mine) return;
    const t = calm.matches ? 1 : Math.max(0, Math.min(1, (t1 - t0) / 900));
    if (t < 1) draft(from + (place.latitude - from) * t * t * (3 - 2 * t), 0); else draft(place.latitude);
    settle(true);
    if (t < 1) requestAnimationFrame(tick);
  });
});

// ---- the season of today, one of 72 ----

fetch('seasons.json').then(r => r.json()).then(seasons => {
  const today = sun(new Date()).longitude, name = s => `<span lang="ja">${s.ja}</span>`;
  const mine = seasons.find(s => s.from === Math.floor(today / 5) * 5);
  $('.season').innerHTML = `Today belongs to “${mine.en}”, ${name(mine)}. The next one, “${seasons[(seasons.indexOf(mine) + 1) % 72].en}”, begins on ${date(around(mine.from + 5))}.`;
  $('.seasons').innerHTML = seasons.map(s => `<li${s === mine ? ' aria-current="date"' : ''}><span class="when">${date(around(s.from))}</span> <span class="what">${s.en} ${name(s)}</span></li>`).join('');
});

// ---- files to print, made here ----

for (const b of document.querySelectorAll('[data-file]')) b.addEventListener('click', () => {
  const what = b.dataset.file, all = parts(design(place.latitude)), town = place.name.normalize('NFD').replace(/[^a-z ]/gi, '').toLowerCase().replaceAll(' ', '-');
  const url = URL.createObjectURL(new Blob([stl([all[what === 'one-colour' ? 'whole' : what]], `sundial ${town} ${what}, millimetres`)], { type: 'model/stl' }));
  Object.assign(document.createElement('a'), { href: url, download: `sundial-${town}-${what}.stl` }).click();
  setTimeout(() => URL.revokeObjectURL(url), 2e4);
});

// ---- start ----

draft(place.latitude);
tell();
settle(true);
new ResizeObserver(([e]) => {
  const k = Math.min(devicePixelRatio || 1, 2.5);
  box = { width: e.contentRect.width, height: e.contentRect.height, k };
  canvas.width = Math.round(box.width * k);
  canvas.height = Math.round(box.height * k);
  paint();
}).observe(canvas);
addEventListener('lights', () => { ink = inks(); show(); });
document.fonts.ready.then(show);
setInterval(() => { if (live && !document.hidden) { time = Date.now(); show(); } }, 2e4);
