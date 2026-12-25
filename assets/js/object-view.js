// <object-view src="web/lamp.json"></object-view>
//
// A printed object, drawn as a living line engraving. It has no buttons: the page makes its own.
//
// Attributes, all of them also properties. Every change glides, except for readers who prefer less motion.
//   src        the description of the object; a new one takes the place of the old
//   light      the lamp is on
//   apart      0 to 1: together or taken apart
//   layer      how many layers are printed; the parts then lie on the print bed. Remove it to put them back
//   move       "0 0.5": the first thing the object can do, half way. Several: "0 0.5, 1 1"
//   turn, pitch, zoom   where the eye stands, in degrees, and how close
// Events
//   ready      detail: the description
//   view       detail: { turn, pitch, zoom }, while a reader moves the object
//   part       detail: the name of the part under the pointer or chosen with Enter, or null; clear() lets go of it
import { read, pose, eye, fit, joints, rails, clamp, mix } from './view/scene.js';
import { Engraver } from './view/engraver.js';

const HOME = { turn: 24, pitch: 15, zoom: 1 };
const NUMBERS = ['apart', 'layer', 'turn', 'pitch', 'zoom'], WORDS = ['src', 'move'];
const HELP = 'Arrow keys turn it. Plus and minus go closer and further away. Enter goes from part to part. Zero goes back to the first view.';
const calm = matchMedia('(prefers-reduced-motion: reduce)');

// While nothing moves, a few more frames, each nudged by part of a pixel, are averaged into one smooth print.
const SETTLE = 16;
// A move of more than five turns is a spin. In the eye a bright spot is half gone after about LINGER seconds, so the dots
// of a top run into rings. Readers who prefer less motion get the rings as a still picture: one turn in SETTLE steps.
const LINGER = 0.13, spins = move => Math.abs(move?.turn ?? 0) > 1800;
const spread = (i, base) => { let f = 1, v = 0; for (; i; i = Math.floor(i / base)) v += (f /= base) * (i % base); return v - 0.5; };

// A value that glides to its goal and can change its mind on the way.
class Glide {
  constructor(value, rate) { this.rate = rate; this.jump(value); }
  jump(value) { this.now = this.goal = value; this.speed = 0; }
  step(dt) {
    if (this.now === this.goal) return false;
    const off = this.now - this.goal, push = this.speed + this.rate * off, fade = Math.exp(-this.rate * dt);
    this.now = this.goal + (off + push * dt) * fade;
    this.speed = (this.speed - this.rate * push * dt) * fade;
    if (calm.matches || (Math.abs(this.now - this.goal) < 1e-3 && Math.abs(this.speed) < 1e-2)) this.jump(this.goal);
    return true;
  }
}

class ObjectView extends HTMLElement {
  static observedAttributes = [...NUMBERS, ...WORDS, 'light'];
  #glide = {
    light: new Glide(0, 5), apart: new Glide(0, 6), print: new Glide(0, 4.5), layer: new Glide(0, 14),
    turn: new Glide(HOME.turn, 7), pitch: new Glide(HOME.pitch, 9), zoom: new Glide(1, 10), x: new Glide(0, 10), y: new Glide(0, 10),
  };
  #moves = [];
  #object = null;
  #canvas;
  #engraver = null;
  #held = null;
  #inks = null;
  #frame = 0;
  #last = 0;
  #still = 0; // frames since the last change
  #whirl = false; // something spins
  #seen = false;
  #spin = [0, 0]; // degrees per second, after letting go
  #hands = new Map(); // pointers that are down
  #loading = null;
  #watch = null;
  #closest = 12; // the zoom at which every single layer has a line of its own
  #slow = 0; // slow frames in a row
  #ease = 1; // a slow graphics card gets a smaller sheet to draw on

  constructor() {
    super();
    const root = this.attachShadow({ mode: 'open', delegatesFocus: true });
    root.innerHTML = `<style>
      :host { display: block; position: relative; }
      :host([hidden]) { display: none; }
      canvas { position: absolute; inset: 0; width: 100%; height: 100%; touch-action: pan-y; cursor: grab; -webkit-user-select: none; user-select: none; -webkit-tap-highlight-color: transparent; }
      canvas:active { cursor: grabbing; }
      canvas:focus { outline: none; }
      canvas:focus-visible { outline: 2px solid var(--signal, currentColor); outline-offset: 3px; }
      p, i { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
      i { forced-color-adjust: none; }
    </style><canvas tabindex="0" role="application" aria-describedby="help"></canvas>
    <p id="help">${HELP}</p><p aria-live="polite"></p><i></i>`;
    this.#canvas = root.querySelector('canvas');
    this.#listen();
  }

  // A page may move the element from place to place: it keeps its object and its drawing table.
  connectedCallback() {
    this.#watch = new AbortController();
    const { signal } = this.#watch, repaint = () => { this.#inks = null; this.#wake(); };
    const size = new ResizeObserver(() => this.#wake()), sight = new IntersectionObserver(([e]) => { this.#seen = e.isIntersecting; this.#wake(); });
    const theme = new MutationObserver(repaint);
    size.observe(this);
    sight.observe(this);
    theme.observe(document.documentElement, { attributeFilter: ['data-theme'] });
    signal.addEventListener('abort', () => { for (const o of [size, sight, theme]) o.disconnect(); cancelAnimationFrame(this.#frame); this.#frame = 0; });
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', repaint, { signal });
    document.addEventListener('visibilitychange', () => this.#wake(), { signal });
    if (!this.#engraver) this.#begin();
    if (!this.#object) this.#load();
  }
  disconnectedCallback() { this.#watch.abort(); }

  #begin() {
    this.#engraver = new Engraver(this.#canvas);
    if (this.#object) this.#held = this.#engraver.hold(this.#object);
    this.#wake();
  }

  attributeChangedCallback(name, was, value) {
    const g = this.#glide, number = Number(value);
    if (name === 'src') { if (this.isConnected && value !== was) this.#load(); }
    else if (name === 'light') g.light.goal = value === null ? 0 : 1;
    else if (name === 'apart') g.apart.goal = clamp(number, 0, 1);
    else if (name === 'layer') {
      g.print.goal = value === null ? 0 : 1;
      if (value !== null) g.layer.goal = Math.max(0, number);
    } else if (name === 'move') {
      const goals = [];
      for (const pair of (value ?? '').split(',')) {
        const [i, amount] = pair.trim().split(/\s+/).map(Number);
        if (amount) goals[i] = amount;
      }
      for (let i = 0; i < Math.max(goals.length, this.#moves.length); i++) (this.#moves[i] ??= new Glide(0, 9)).goal = goals[i] ?? 0;
    } else this.#aim({ [name]: value === null ? HOME[name] : number });
    this.#wake();
  }

  // Sends the eye somewhere, the short way round.
  #aim({ turn, pitch, zoom }) {
    const g = this.#glide;
    if (turn !== undefined) g.turn.goal = turn + 360 * Math.round((g.turn.goal - turn) / 360);
    if (pitch !== undefined) g.pitch.goal = clamp(pitch, -20, 90);
    if (zoom !== undefined) {
      g.zoom.goal = clamp(zoom, 1, this.#closest);
      if (g.zoom.goal === 1) g.x.goal = g.y.goal = 0;
    }
    this.#spin = [0, 0];
    this.#wake();
  }
  // The view the attributes ask for.
  #asked() { return Object.fromEntries(Object.keys(HOME).map(k => [k, Number(this.getAttribute(k) ?? HOME[k])])); }
  // A double tap goes back to `home`, for a page that has kept the last view in the attributes, or else to the attributes.
  home = null;
  #home() { this.#aim(this.home ?? this.#asked()); }

  async #load() {
    if (!this.src) return;
    this.#loading?.abort();
    const { signal } = this.#loading = new AbortController(), g = this.#glide;
    try {
      const url = new URL(this.src, document.baseURI), info = await (await fetch(url, { signal })).json();
      const bytes = await (await fetch(new URL(info.bin, url), { signal })).arrayBuffer();
      if (signal.aborted) return;
      if (this.#held) this.#engraver.drop(this.#held);
      this.#object = read(info, bytes);
      this.#held = this.#engraver?.hold(this.#object);
      this.#name(null);
      this.#aim(this.#asked());
      for (const v of [...Object.values(g), ...this.#moves]) v.jump(v.goal);
      g.turn.now -= 40; // it comes in with a small turn, so that you see it can be turned
      this.#canvas.setAttribute('aria-label', this.getAttribute('aria-label') ?? info.name);
      this.dispatchEvent(new CustomEvent('ready', { detail: info }));
      this.#wake();
    } catch (e) {
      if (signal.aborted) return;
      this.dispatchEvent(new CustomEvent('fail'));
      throw e;
    }
  }

  // ---- hands and keys ----

  #listen() {
    const canvas = this.#canvas, g = this.#glide, hands = this.#hands;
    let last = 0, tap = { timeStamp: -1e3 }, moved = 0;
    const middle = () => { const p = [...hands.values()]; return p.reduce((a, q) => [a[0] + q.x / p.length, a[1] + q.y / p.length], [0, 0]); };
    const width = () => { const [a, b] = hands.values(); return Math.hypot(a.x - b.x, a.y - b.y); };

    canvas.addEventListener('pointerdown', e => {
      if (e.button) return;
      this.#spin = [0, 0];
      hands.set(e.pointerId, { x: e.clientX, y: e.clientY });
      canvas.setPointerCapture(e.pointerId);
      for (const k of ['turn', 'pitch']) g[k].jump(g[k].now);
      moved = 0;
      last = e.timeStamp;
    });
    canvas.addEventListener('pointermove', e => {
      const hand = hands.get(e.pointerId);
      if (!hand) return this.#point(e);
      const dx = e.clientX - hand.x, dy = e.clientY - hand.y, was = middle(), wide = hands.size > 1 && width();
      Object.assign(hand, { x: e.clientX, y: e.clientY });
      moved += Math.abs(dx) + Math.abs(dy);
      if (hands.size > 1) {
        const [x, y] = middle();
        return this.#closer(width() / wide, x, y, x - was[0], y - was[1]);
      }
      const dt = Math.max(1, e.timeStamp - last) / 1000, k = 200 / Math.min(this.clientWidth, 700) / Math.sqrt(g.zoom.now);
      last = e.timeStamp;
      [[g.turn, -dx * k], [g.pitch, dy * k * 0.7]].forEach(([glide, by], i) => {
        const to = i ? clamp(glide.now + by, -20, 90) : glide.now + by;
        this.#spin[i] += (clamp((to - glide.now) / dt, -400, 400) - this.#spin[i]) * 0.35;
        glide.jump(to);
      });
      this.#tell();
    });
    const release = e => {
      if (!hands.delete(e.pointerId)) return;
      if (e.type === 'pointercancel' || e.timeStamp - last > 60 || calm.matches || hands.size) this.#spin = [0, 0];
      if (e.type === 'pointerup' && moved < 6) { // a tap, or the second half of a double one
        if (e.timeStamp - tap.timeStamp < 350 && Math.hypot(e.clientX - tap.clientX, e.clientY - tap.clientY) < 24) { this.#home(); this.#tell(); } else this.#point(e);
        tap = e;
      }
      this.#wake();
    };
    canvas.addEventListener('pointerup', release);
    canvas.addEventListener('pointercancel', release);
    canvas.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse' && !hands.size) this.clear(); });

    // A wheel scrolls the page. Only a pinch, or the wheel with ctrl held, comes closer.
    canvas.addEventListener('wheel', e => {
      if (!e.ctrlKey) return;
      e.preventDefault();
      this.#closer(Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : 0.01)), e.clientX, e.clientY);
    }, { passive: false });
    let scale = 1;
    canvas.addEventListener('gesturestart', e => { e.preventDefault(); scale = 1; });
    canvas.addEventListener('gesturechange', e => { // the pinch of Safari on a Mac
      e.preventDefault();
      if (!hands.size) this.#closer(e.scale / scale, e.clientX, e.clientY);
      scale = e.scale;
    });

    canvas.addEventListener('keydown', e => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const { turn, pitch, zoom } = g, keys = {
        ArrowLeft: () => this.#aim({ turn: turn.goal + 15 }), ArrowRight: () => this.#aim({ turn: turn.goal - 15 }),
        ArrowUp: () => this.#aim({ pitch: pitch.goal - 10 }), ArrowDown: () => this.#aim({ pitch: pitch.goal + 10 }),
        '+': () => this.#aim({ zoom: zoom.goal * 1.4 }), '-': () => this.#aim({ zoom: zoom.goal / 1.4 }), 0: () => this.#home(), Enter: () => this.#next(e.shiftKey ? -1 : 1),
      };
      const act = keys[e.key === '=' ? '+' : e.key];
      if (!act || !this.#object) return;
      e.preventDefault();
      act();
      this.#tell();
    });

    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); this.#engraver = this.#held = this.#finger = null; });
    canvas.addEventListener('webglcontextrestored', () => this.#begin());
  }

  // Zooms by a factor and keeps the place under the hand where it is.
  #closer(by, clientX, clientY, dx = 0, dy = 0) {
    const g = this.#glide, box = this.getBoundingClientRect(), was = g.zoom.goal;
    const x = clientX - box.x - box.width / 2, y = box.y + box.height / 2 - clientY;
    const zoom = clamp(was * by, 1, this.#closest), room = (zoom - 1) / 2;
    g.zoom.goal = zoom;
    g.x.goal = clamp(x + (g.x.goal - x) * zoom / was + dx, -room * box.width, room * box.width);
    g.y.goal = clamp(y + (g.y.goal - y) * zoom / was - dy, -room * box.height, room * box.height);
    this.#tell();
  }

  #tell() {
    const { turn, pitch, zoom } = this.#glide;
    this.dispatchEvent(new CustomEvent('view', { detail: { turn: turn.goal, pitch: pitch.goal, zoom: zoom.goal } }));
    this.#wake();
  }

  // ---- parts ----

  #named = null;
  #finger = null; // where the pointer is, while the graphics card is still looking what lies under it
  #name(part) {
    if (part === this.#named) return;
    this.#named = part;
    this.dispatchEvent(new CustomEvent('part', { detail: part }));
    this.#wake();
  }
  // Forgets the part that was chosen last.
  clear() {
    this.#finger = null;
    this.#name(null);
  }
  async #point(e) {
    if (!this.#object || !this.#engraver?.size) return;
    const asking = this.#finger;
    this.#finger = e;
    if (asking) return;
    for (let at; this.#finger && at !== this.#finger;) {
      at = this.#finger;
      const { left, bottom } = this.getBoundingClientRect(), id = await this.#engraver.pick(at.clientX - left, bottom - at.clientY);
      if (this.#finger) this.#name(this.#object.copies[id - 1]?.part.name ?? null);
    }
    this.#finger = null;
  }
  #next(way) {
    const { parts } = this.#object.info, all = [null, ...parts.map(p => p.name)];
    this.#name(all[(all.indexOf(this.#named) + way + all.length) % all.length]);
    this.shadowRoot.querySelector('[aria-live]').textContent = parts.find(p => p.name === this.#named)?.title ?? 'The whole object';
  }

  // ---- drawing ----

  // The page's colours, as numbers.
  #colours() {
    const probe = this.shadowRoot.querySelector('i'), out = {};
    for (const [name, spare] of [['paper', '#fafafa'], ['ink', '#14201a'], ['signal', '#116044'], ['lamp', '#ffcd54']]) {
      probe.style.color = `var(--${name}, ${spare})`;
      out[name] = getComputedStyle(probe).color.match(/[\d.]+/g).slice(0, 3).map(v => v / 255);
    }
    out.dusk = Number(out.ink[1] > out.paper[1]); // on dark paper the ink is the lighter of the two
    return out;
  }

  #wake() {
    this.#still = 0;
    this.#ask();
  }
  #ask() {
    if (!this.#frame && this.#object && this.#engraver && this.#seen && !document.hidden) this.#frame = requestAnimationFrame(now => this.#tick(now));
  }

  #tick(now) {
    this.#frame = 0;
    if (!this.#engraver) return;
    const g = this.#glide, dt = clamp((now - (this.#last || now - 16)) / 1000, 0.001, 0.05);
    this.#last = now;
    let moving = false;
    for (const v of Object.values(g)) moving = v.step(dt) || moving;
    const moved = this.#moves.map(v => v.step(dt));
    this.#whirl = moved.some((yes, i) => yes && spins(this.#object.info.moves[i]));
    moving ||= moved.includes(true);
    if (!this.#hands.size && Math.hypot(...this.#spin) > 1) {
      g.turn.jump(g.turn.now + this.#spin[0] * dt);
      g.pitch.jump(clamp(g.pitch.now + this.#spin[1] * dt, -20, 90));
      this.#spin = this.#spin.map(v => v * Math.exp(-3.2 * dt));
      this.#tell();
      moving = true;
    }
    this.#still = moving ? 0 : this.#still + 1;
    this.#slow = moving && dt > 0.04 ? this.#slow + 1 : 0;
    if (this.#slow > 6 && this.#ease > 0.5) { this.#ease *= 0.75; this.#slow = 0; }
    this.#draw(dt);
    if (moving || this.#still < SETTLE) this.#ask(); else this.#last = 0;
  }

  #draw(dt) {
    const g = this.#glide, object = this.#object, { info } = object, width = this.clientWidth, height = this.clientHeight;
    if (!width || !height) return;
    // Never more than five million points on the sheet.
    const most = Math.sqrt(5e6 / width / height), px = Math.min(devicePixelRatio, 3, most), fine = this.#ease * Math.min(Math.max(2, Math.min(3, px * 1.5)), most);
    this.#engraver.resize(width, height, px, fine);
    const print = g.print.now, apart = g.apart.now, pitch = clamp(g.pitch.now + 22 * print, -20, 90), view = eye(g.turn.now, pitch);
    const moves = this.#moves.map(m => m.now), top = calm.matches ? moves.findIndex((m, i) => m && spins(info.moves[i])) : -1;
    if (top >= 0) moves[top] += 360 / info.moves[top].turn * this.#still / SETTLE;
    const frame = this.#whirl || top >= 0 ? 0 : this.#still;
    pose(object, { apart, print, moves });
    const a = fit(object, 0, pitch, width - 16, height - 16), b = print ? fit(object, 1, pitch, width - 16, height - 16) : a;
    const scale = Math.exp(mix(Math.log(a.scale), Math.log(b.scale), print)), middle = mix(a.middle, b.middle, print), { flame, layer } = info;
    this.#closest = Math.max(1, 9 / layer / scale);
    this.#engraver.draw(object, this.#held, {
      width, height, view, middle, scale: scale * g.zoom.now, pan: [g.x.now, g.y.now], reach: Math.max(a.reach, b.reach) * 1.2,
      print, layer, cut: Math.floor(g.layer.now + 1e-3) * layer + Math.max(0, 1 - print * 1.2) * 1e3,
      light: g.light.now, apart, part: this.#named, inks: this.#inks ??= this.#colours(),
      flame: view.map((r, k) => r[0] * flame[0] + r[1] * flame[1] + r[2] * flame[2] - (k === 1 ? middle : 0)), walls: object.walls,
      rails: apart > 0.01 && print < 1 ? rails(object.joints ??= joints(object), view, apart) : [],
      weight: 1 / Math.max(1, this.#still), linger: this.#whirl ? 0.5 ** (dt / LINGER) : Number(top >= 0 && this.#still > 1),
      grain: frame * 0.618 % 1, nudge: [spread(frame % SETTLE + 1, 2), spread(frame % SETTLE + 1, 3)],
    });
  }
}

for (const name of ObjectView.observedAttributes) {
  Object.defineProperty(ObjectView.prototype, name, {
    get() { return this.getAttribute(name); },
    set(v) { v === null || v === undefined || v === false ? this.removeAttribute(name) : this.setAttribute(name, v === true ? '' : v); },
  });
}
customElements.define('object-view', ObjectView);
