// A small dial that shows this moment, for the place that the visitor's clock suggests. It is already turned the right way.
import { design } from './dial.js';
import { here } from './places.js';
import { moment, right, reach, tracks } from './sky.js';
import { prepare, draw } from './draw.js';
import { inks } from '../assets/js/lights.js';

const canvas = document.querySelector('.now canvas'), ctx = canvas.getContext('2d'), words = document.querySelector('.now figcaption');
const place = here(), dial = prepare(design(place.latitude)), k = Math.min(devicePixelRatio || 1, 2.5);
const clock = new Intl.DateTimeFormat('en-GB', { timeZone: place.zone, hour: '2-digit', minute: '2-digit' });
let ink = inks(), width = 0;

function paint() {
  if (!width) return;
  const time = Date.now(), m = moment(place, time), rim = dial.rim(m.longitude), long = reach(m, dial.d.pin), inner = dial.far + 4, outer = inner + 13;
  ctx.setTransform(k, 0, 0, k, 0, 0);
  ctx.clearRect(0, 0, width, width);
  draw(ctx, dial, {
    x: width / 2, y: width / 2, s: width / 2 / (outer + 5), turn: right(m), sun: m, reach: long, today: m.longitude, rim, inner, outer,
    tracks: tracks(place.latitude, m.longitude), hit: long < rim[0] ? 1 : 0, hour: dial.rings.map(r => r.hour).find(h => Math.abs(h - Math.abs(m.k)) < 0.07) ?? null, disc: 3.4,
  }, ink);
  words.textContent = `The dial for ${place.name} at ${clock.format(time)}${m.up > 0 ? '' : ', with the sun below the horizon'}.`;
}
new ResizeObserver(([e]) => {
  width = e.contentRect.width;
  canvas.width = canvas.height = Math.round(width * k);
  paint();
}).observe(canvas);
addEventListener('lights', () => { ink = inks(); paint(); });
setInterval(() => { if (!document.hidden) paint(); }, 2e4);
