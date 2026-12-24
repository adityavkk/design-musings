// A still life: objects standing together on one table, all at one scale, seen from a little above.
// Every lamp is a link and carries its own light; the lines on the table join the spots that get the same light.
import { prepare, draw, nameTag } from './rings.js';
import { inks } from './lights.js';
import { pools } from './pools.js';

const RISE = Math.sin(0.26), LIFT = Math.cos(0.26); // the eye of the side view in rings.js
const scene = document.querySelector('.scene'), canvas = scene.querySelector('canvas'), nav = scene.querySelector('.cells');
const table = document.createElement('canvas');
table.className = 'table';
table.setAttribute('aria-hidden', 'true');
canvas.before(table);
const pour = pools(table, () => wake()), ctx = canvas.getContext('2d'), calm = matchMedia('(prefers-reduced-motion: reduce)');
const home = new URL('.', new URL(scene.dataset.rings, location));
const objects = new Map((await (await fetch(scene.dataset.rings)).json()).map(o => [o.key, prepare(o)]));

// "key across deep turn, key across deep turn": where each one stands, in millimetres, and which way it looks, in degrees.
// `data-narrow` is the setting for a phone.
const read = text => (text ?? '').trim().split(/\s*,\s*/).map(t => t.split(/\s+/)).filter(([key]) => objects.has(key))
  .map(([key, x, y, turn]) => ({ key, x: Number(x), deep: Number(y), turn: Number(turn ?? 28) * Math.PI / 180 }));
const settings = { wide: read(scene.dataset.wide), narrow: read(scene.dataset.narrow) };

// Half the width of a lamp from the side, on 24 lines from top to bottom, in millimetres from its middle. It turns, so
// every outline counts as a full circle.
function outline(o) {
  const along = l => l.points.flatMap((p, i) => {
    const q = l.points[i + 1] ?? (l.round ? p : l.points[0]); // a sheet comes back to its first point
    return [0, 0.25, 0.5, 0.75].map(t => [p.z + (q.z - p.z) * t, Math.hypot(p.x + (q.x - p.x) * t, p.y + (q.y - p.y) * t) + l.round]);
  });
  const discs = [...o.rings.map(r => [r.z, r.reach]), ...o.lines.flatMap(along)]
    .map(([z, r]) => [z * LIFT, r, r * RISE + 0.01]);
  const top = Math.max(...discs.map(([y, , deep]) => y + deep)), low = Math.min(...discs.map(([y, , deep]) => y - deep));
  return Array.from({ length: 25 }, (_, i) => {
    const at = top + (low - top) * i / 24;
    return [Math.max(...discs.map(([y, r, deep]) => r * Math.sqrt(Math.max(0, 1 - ((at - y) / deep) ** 2)))), at];
  });
}

const lamps = [...objects.values()].map(o => {
  const link = document.createElement('a'), l = { o, link, shape: outline(o), turn: 0, on: false, light: 0, hot: false, shown: false };
  link.href = `${home.pathname}#${o.key}`;
  link.innerHTML = `${nameTag(o)}<i></i><i></i>`; // the name, its place on the table, and the lamp itself
  let touched = false;
  link.addEventListener('pointerenter', e => e.pointerType === 'mouse' && point(l));
  link.addEventListener('pointerleave', e => e.pointerType === 'mouse' && !link.matches(':focus-visible') && point(null));
  link.addEventListener('pointerdown', e => { touched = e.pointerType !== 'mouse'; });
  link.addEventListener('click', e => {
    if (touched && hot !== l) { e.preventDefault(); point(l); }
    touched = false;
  });
  link.addEventListener('focus', () => link.matches(':focus-visible') && point(l));
  link.addEventListener('blur', () => hot === l && point(null));
  link.addEventListener('keydown', e => {
    const way = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!way) return;
    e.preventDefault();
    const row = lamps.filter(q => q.shown).sort((a, b) => a.x - b.x), next = row[(row.indexOf(l) + way + row.length) % row.length];
    link.tabIndex = -1;
    next.link.tabIndex = 0;
    next.link.focus();
  });
  return l;
});
document.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse' && !e.target.closest?.('.cells a')) point(null); });

let ink = inks(), hot = null, W = 0, H = 0, s = 1, k = 1, frame = 0, last = 0, seen = false; // k: canvas pixels for each pixel of the page

function point(l) {
  if (hot === l) return;
  hot?.link.classList.remove('up');
  hot = l;
  l?.link.classList.add('up');
  wake();
}
const wants = l => (l === hot || l.on ? 1 : 0);

function settle() {
  const box = canvas.getBoundingClientRect();
  if (!box.width) return;
  k = Math.min(devicePixelRatio || 1, 2.5);
  W = box.width; H = box.height;
  canvas.width = Math.round(W * k); canvas.height = Math.round(H * k);
  ctx.setTransform(k, 0, 0, k, 0, 0);
  const set = W < 700 && settings.narrow.length ? settings.narrow : settings.wide;
  // The group's box on the paper, in millimetres, with the front edge of the table at 0.
  let left = Infinity, right = -Infinity, top = 0, low = Infinity;
  for (const { key, x, deep } of set) {
    const o = objects.get(key);
    left = Math.min(left, x - o.span); right = Math.max(right, x + o.span);
    top = Math.max(top, deep * RISE + o.height * LIFT + o.reach * RISE); low = Math.min(low, deep * RISE - o.reach * RISE);
  }
  const foot = 56; // room for a name under the front row
  s = Math.min((W - 8) / (right - left), (H - foot - 8) / (top - low));
  const spare = H - foot - 8 - (top - low) * s, x0 = (W - (left + right) * s) / 2, y0 = H - foot + low * s - spare / 2;
  for (const l of lamps) {
    const at = set.find(p => p.key === l.o.key);
    l.shown = !!at;
    l.link.hidden = !at;
    if (!at) continue;
    Object.assign(l, { deep: at.deep, x: x0 + at.x * s, y: y0 - at.deep * RISE * s, turn: l.turn || at.turn });
  }
  // The far ones first, so that the near ones stand in front of them, on the paper and under the pointer.
  lamps.sort((a, b) => (b.deep ?? 0) - (a.deep ?? 0));
  // Moving a link takes the keyboard away from it, so they move only when their order has changed.
  const links = lamps.map(l => l.link), held = document.activeElement;
  if (links.some((link, i) => nav.children[i] !== link)) nav.append(...links);
  if (links.includes(held) && !held.hidden) held.focus({ preventScroll: true });
  for (const l of lamps) {
    if (!l.shown) continue;
    const { o, link } = l, high = o.height * LIFT * s, half = o.reach * s, edge = o.reach * RISE * s, tag = link.firstChild;
    link.style.cssText = `left: ${l.x - half}px; top: ${l.y - high - edge * 0.4}px; width: ${2 * half}px; height: ${high + edge * 1.4}px`;
    // The lamp itself, with a little to spare around it, inside a box that is as wide as the widest part.
    const span = o.span * s + 3, spot = ([r, y], side) => `${span + side * (r * s + 2)}px ${high / 2 + edge * 0.4 + 20 - y * s}px`;
    link.lastChild.style.cssText = `inset: -20px ${half - span}px; clip-path: polygon(${[...l.shape.map(p => spot(p, 1)), ...[...l.shape].reverse().map(p => spot(p, -1))]})`;
    const wide = tag.offsetWidth / 2, mid = Math.max(wide + 4, Math.min(W - wide - 4, l.x));
    tag.style.transform = `translate(${mid - l.x + half - wide}px, ${high + edge * 1.4 + 6}px)`;
  }
  const row = lamps.filter(l => l.shown).sort((a, b) => a.x - b.x), first = row.find(l => l.link === document.activeElement) ?? row[0];
  for (const l of lamps) l.link.tabIndex = l === first ? 0 : -1;
  if (hot && !hot.shown) point(null);
}

// A lamp that has not changed since the last frame gets a sheet of its own, and from then on it is only copied from there.
function stand(l) {
  const { o } = l, view = { x: l.x, y: l.y - o.height / 2 * LIFT * s, s, turn: l.turn, up: 1, light: l.light, alpha: 1 };
  const now = [k, s, l.x, l.y, l.turn, l.light].join(' '), same = l.now === now && l.ink === ink;
  Object.assign(l, { now, ink, kept: same && l.kept });
  if (!same) return draw(ctx, o, view, ink);
  const wide = o.span * s + 6, high = (o.height / 2 * LIFT + o.span * RISE) * s + 6;
  const left = Math.floor((view.x - wide) * k), top = Math.floor((view.y - high) * k), sheet = l.sheet ??= document.createElement('canvas');
  if (!l.kept) {
    sheet.width = Math.ceil(2 * wide * k) + 1;
    sheet.height = Math.ceil(2 * high * k) + 1;
    const pen = sheet.getContext('2d');
    pen.setTransform(k, 0, 0, k, -left, -top);
    draw(pen, o, view, ink);
    l.kept = true;
  }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.drawImage(sheet, left, top);
  ctx.setTransform(k, 0, 0, k, 0, 0);
}

function paint() {
  ctx.clearRect(0, 0, W, H);
  const box = table.getBoundingClientRect(), shift = canvas.getBoundingClientRect().left - box.left, shed = [];
  for (const l of lamps) {
    if (!l.shown) continue;
    stand(l);
    shed.push([shift + l.x, l.y, (l.o.flame + l.o.height / 2) * s, l.light, 1 / RISE]);
  }
  pour(shed, {
    width: box.width, height: H, px: Math.min(devicePixelRatio || 1, 2), ink: ink.dark ? ink.lamp : ink.ink,
    weight: ink.dark ? [0.7, 1.7] : [0.5, 0.9], strength: ink.dark ? 0.75 : 0.5,
  });
}

function tick(now) {
  frame = 0;
  const dt = last ? Math.min(0.05, (now - last) / 1000) : 0.016;
  last = now;
  let busy = false;
  for (const l of lamps) {
    if (!l.shown) continue;
    const goal = wants(l);
    l.light = calm.matches || Math.abs(goal - l.light) < 0.004 ? goal : l.light + (goal - l.light) * (1 - Math.exp(-dt * (goal ? 7 : 3)));
    busy ||= l.light !== goal;
    if (l === hot && !calm.matches) { l.turn += dt * 0.6; busy = true; }
  }
  paint();
  if (busy) wake(); else last = 0;
}
function wake() {
  if (!frame && seen && !document.hidden && W) frame = requestAnimationFrame(tick);
}

// By day a few lamps are on. When the room goes dark they all come on, one after another, from the switch outwards.
function room(slow) {
  const by = l => Math.hypot(W - l.x, l.y);
  const row = lamps.filter(l => l.shown).sort((a, b) => by(a) - by(b));
  row.forEach((l, i) => {
    const set = () => { l.on = ink.dark || i % 4 === 1; wake(); };
    slow && !calm.matches ? setTimeout(set, 160 + by(l) * 0.9) : set();
  });
}
new ResizeObserver(() => { settle(); room(false); wake(); }).observe(canvas);
new IntersectionObserver(([e]) => { seen = e.isIntersecting; wake(); }).observe(scene);
document.addEventListener('visibilitychange', wake);
document.fonts.ready.then(() => { settle(); wake(); });
addEventListener('lights', () => {
  const was = ink.dark;
  ink = inks();
  if (was !== ink.dark) room(true);
  wake();
});
scene.classList.add('ready');
