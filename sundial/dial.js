// A pocket sundial for one latitude: the sums, the drawing on its plate, and the solids to print.
//
// A pin stands on a level plate. The way around the pin is the year: the angle is the sun's ecliptic longitude.
// The distance from the pin is the length of the shadow, so every hour becomes a ring. The hours are the old
// Japanese ones, six from dawn to dusk: noon is 0, dusk is 3, and in summer they are longer than in winter.
//
// Lengths are millimetres and angles degrees. On the plate x runs to the right and y to the December corner,
// and the year runs clockwise.
import { write } from './letters.js';
import { area, circle, band, inside, face, wall } from './solid.js';
export { stl } from './solid.js';

const { PI, abs, min, max, hypot } = Math, RAD = PI / 180;
const sin = a => Math.sin(a * RAD), cos = a => Math.cos(a * RAD), tan = a => Math.tan(a * RAD);
const asin = v => Math.asin(v) / RAD, acos = v => Math.acos(max(-1, min(1, v))) / RAD, atan2 = (y, x) => Math.atan2(y, x) / RAD;
const turn = a => ((a % 360) + 360) % 360;

// ---- the sun ----

const TILT = 23.4365; // of the earth's axis
const DUSK = 7 + 21 / 60 + 40 / 3600; // how deep the sun is below the horizon at dawn and at dusk

/** The sun at a moment (a Date): ecliptic longitude and declination in degrees, equation of time in minutes. */
export function sun(date) {
  const t = (date / 86400000 - 10957.5) / 36525; // centuries since noon on 1 January 2000
  const mean = 280.46646 + 36000.76983 * t, anomaly = 357.52911 + 35999.05029 * t, node = 125.04 - 1934.136 * t;
  const centre = (1.914602 - 0.004817 * t) * sin(anomaly) + 0.019993 * sin(2 * anomaly) + 0.000289 * sin(3 * anomaly);
  const longitude = turn(mean + centre - 0.00569 - 0.00478 * sin(node)), tilt = 23.439291 - 0.013004 * t + 0.00256 * cos(node);
  const ascension = atan2(cos(tilt) * sin(longitude), cos(longitude));
  const late = turn(mean - 0.00572 - ascension - 0.00478 * sin(node) * cos(tilt) + 180) - 180;
  return { longitude, declination: asin(sin(tilt) * sin(longitude)), equation: 4 * late };
}

const declination = longitude => asin(sin(TILT) * sin(longitude));

// In the far north the sun does not sink that deep in summer. There dusk comes sooner, so that every day has one.
const dusk = latitude => -min(DUSK, 0.8 * (90 - TILT - abs(latitude)));

/** How far the sun has turned from noon, k old hours before or after it. */
export function hourAngle(latitude, longitude, k) {
  const d = declination(longitude);
  return acos((sin(dusk(latitude)) - sin(latitude) * sin(d)) / (cos(latitude) * cos(d))) * k / 3;
}

/** Height of the sun above the horizon, k old hours from noon. */
export function altitude(latitude, longitude, k) {
  const d = declination(longitude);
  return asin(sin(latitude) * sin(d) + cos(latitude) * cos(d) * cos(hourAngle(latitude, longitude, k)));
}

/** From the pin's axis to the end of its shadow, k old hours from noon. Infinity when the sun is down. */
export function shadow(latitude, longitude, k, pin) {
  const a = altitude(latitude, longitude, k);
  return a > 0 ? pin.height / tan(a) + pin.tip : Infinity;
}

/** The pin as the rings see it. The end of its shadow lies partly on the white and partly on a black line, which is
 * higher and catches it sooner, so the rings are drawn for the middle between the two. */
export const seen = pin => ({ ...pin, height: pin.height - PLATE.relief / 2 });

/** The way back: how many old hours from noon it is when the shadow ends that far from the pin's axis. */
export function hourOf(latitude, longitude, reach, pin) {
  const d = declination(longitude), a = atan2(pin.height, reach - pin.tip);
  const angle = acos((sin(a) - sin(latitude) * sin(d)) / (cos(latitude) * cos(d)));
  return angle * 3 / hourAngle(latitude, longitude, 3);
}

/** The point on the plate that lies that far from the pin, in the direction of a day. */
export const place = (at, longitude, reach) => [at[0] + reach * cos(longitude), at[1] - reach * sin(longitude)];

// ---- the plate ----

/** The plate: across the flats, radius of its corners, height of the white and of the black on it, chamfer, depth of the groove and of the letters underneath. */
export const PLATE = { flat: 88, corner: 14, thick: 4, relief: 0.4, chamfer: 0.6, groove: 3, letters: 0.6 };
const THIN = 0.84, STRONG = 1.68; // two and four printed lines
const GAP = 0.82; // white between two lines, at least
const SHORT = 40; // a shorter piece of a ring looks like a crumb and is left out
// Half an hour from noon the shadow is still too close to the core for a ring of its own. Later it runs faster and
// faster, so there the quarters have one too.
const HOURS = [1, 1.5, 1.75, 2, 2.25];
// How deep inside the edge things lie: the middle of the letters, the ticks from their outer to their inner ends, the outermost ring.
const RIM = { month: 4.05, tick: 7.6, short: 9.2, long: 10.4, ring: 11.5 };
const STEP = 2, DAYS = Array.from({ length: 360 / STEP }, (_, i) => STEP * i); // one degree is about one day

/** The edge of the plate, or a line that runs so deep inside it. Anticlockwise. */
export function hexagon(depth = 0, steps = 10) {
  const r = PLATE.corner - depth, far = (PLATE.flat / 2 - PLATE.corner) / cos(30);
  return Array.from({ length: 6 * (steps + 1) }, (_, i) => {
    const corner = 60 * Math.floor(i / (steps + 1)) + 90, a = corner - 30 + 60 * (i % (steps + 1)) / steps;
    return [far * cos(corner) + r * cos(a), far * sin(corner) + r * sin(a)];
  });
}

// How deep a point lies inside the edge.
function depth([x, y]) {
  const r = PLATE.flat / 2 - PLATE.corner, fold = 2 * min(0, abs(x) / 2 - abs(y) * cos(30));
  const u = abs(y) + fold * cos(30), v = abs(x) - fold / 2, side = max(-r * tan(30), min(r * tan(30), u));
  return PLATE.corner - Math.sign(v - r) * hypot(u - side, v - r);
}

// From the pin outwards, in the direction of a day, to where the plate is so deep.
function until(at, longitude, deep) {
  let a = 0, b = PLATE.flat;
  while (b - a > 1e-4) { const m = (a + b) / 2; if (depth(place(at, longitude, m)) > deep) a = m; else b = m; }
  return a;
}

// The first ring is thin too: the shadow is so slow there that a broad one would hide its end for an hour.
const widthOf = hour => (hour === 2 ? STRONG : THIN);

// Where the pin stands and how tall it is. It stands lower the further north the place is, and it is as tall as the
// rings allow. Near the equator the outermost ring closes. Further north it is whole from March to September and opens
// towards winter, when the shadows run away. From about 43 degrees on that ring is the one of two hours.
function stand(latitude, step) {
  const at = [0, -0.155 * latitude], tip = 0.8;
  const year = DAYS.filter(a => a % 6 === 0), summer = year.filter(a => sin(a) * latitude >= -1e-9);
  const tallest = (hour, days) => min(...days.map(a =>
    (until(at, a, RIM.ring + 0.15 + widthOf(hour) / 2) - tip) / shadow(latitude, a, hour, { height: 1, tip: 0 })));
  const height = max(tallest(2.25, year), min(tallest(2.25, summer), tallest(2, year), 6.8), min(tallest(2, summer), 5.7));
  return { at, pin: { height: step ? +(step * Math.floor(height / step + 1e-6)).toFixed(3) : height, tip } };
}

// The rings from the inside out. A ring ends where it comes too close to one further in, the way an engraver stops a
// line before it touches the next, and where it comes to the rim.
function hours(latitude, at, pin, core) {
  const rings = [], black = []; // pieces of line so far: a point, the way to the next one, its square, half the width
  const ink = (line, half, closed) => line.forEach(([x, y], i) => {
    const [u, v] = line.at(i - 1);
    if (i || closed) black.push([x, y, u - x, v - y, (u - x) ** 2 + (v - y) ** 2, half]);
  });
  ink(core, 0, true);
  for (const hour of HOURS) {
    const width = widthOf(hour), point = a => place(at, a, min(200, shadow(latitude, a, hour, seen(pin))));
    const fits = a => {
      const [x, y] = point(a);
      return depth([x, y]) >= RIM.ring + width / 2 && black.every(([u, v, dx, dy, long, half]) => {
        const t = max(0, min(1, ((x - u) * dx + (y - v) * dy) / long));
        return (x - u - t * dx) ** 2 + (y - v - t * dy) ** 2 >= (half + width / 2 + GAP) ** 2;
      });
    };
    // The last day between a and b that still fits, so that a line ends exactly where it has to.
    const last = (a, b) => { for (let i = 0; i < 10; i++) { const m = (a + b) / 2; if (fits(m)) a = m; else b = m; } return a; };
    const good = DAYS.map(fits), found = [];
    if (good.every(Boolean)) found.push({ hour, width, closed: true, points: DAYS.map(point) });
    else good.forEach((ok, i) => {
      if (!ok || good.at(i - 1)) return;
      const days = new Set([last(STEP * i, STEP * (i - 1)), STEP * i]);
      while (good[(i + 1) % good.length]) days.add(STEP * ++i);
      days.add(last(STEP * i, STEP * (i + 1)));
      // A day of the grid that all but lies on an end of the line would fold its edge there, so it goes.
      const from = min(...days), to = max(...days), all = [...days].filter(a => a === from || a === to || (a - from > 0.1 && to - a > 0.1));
      const points = all.map(point);
      const long = points.slice(1).reduce((sum, [x, y], k) => sum + hypot(x - points[k][0], y - points[k][1]), 0);
      if (long >= SHORT) found.push({ hour, width, closed: false, points, days: [from, to] });
    });
    for (const ring of found) ink(ring.points, width / 2, ring.closed);
    rings.push(...found);
  }
  return rings;
}

// In a pocket the pin lies in a keyhole underneath. The slot has room for its foot but for two small bumps that hold it,
// and at its tip there is room for a fingernail. `more` makes everything that much wider.
function keyhole(long, more = 0) {
  const l = long / 2 + 0.4 + more, w = 1.55 + more, r = 3.2 + more, bump = 2.2 - long / 2;
  const side = [[-l, w - 0.45], [0.45 - l, w], [bump - 1, w], [bump - 0.4, w - 0.2], [bump + 0.4, w - 0.2], [bump + 1, w]];
  for (let i = 0, a = 180 - asin(w / r); i <= 17; i++) side.push([l - r + r * cos(a * (1 - i / 17)), r * sin(a * (1 - i / 17))]);
  return [...side, ...side.slice(0, -1).reverse().map(([x, y]) => [x, -y])].map(([x, y]) => [x, y + 17]);
}

/**
 * Everything on the plate for a latitude between 60 south and 60 north, as lines and outlines ready to draw: pin
 * { height, tip }, at (where it stands), foot { radius, hole, deep }, outline, core, rings [{ hour, width, closed, points }],
 * ticks [{ longitude, from, to, width }] and months [{ month, longitude, from, to, width, letter }], both from the rim
 * inwards, and under { groove, mouth, digits }, the underside as it lies below the drawing. An open ring also says from
 * which day to which it runs, days [from, to].
 * `step` is the layer of the printer: the pin is a whole number of layers tall. With 0 it changes smoothly with the latitude.
 */
export function design(latitude, step = 0.2) {
  if (!(abs(latitude) <= 60)) throw new RangeError('The dial works between 60 degrees south and 60 degrees north.');
  const { at, pin } = stand(latitude, step), foot = { radius: 1.4, hole: 1.46, deep: 3.2 };

  // Noon is the shortest shadow of a day, so nothing ever falls inside its ring: the core is black. Around the foot of
  // the pin it stays wide enough to hold it.
  const least = foot.hole + THIN;
  const core = DAYS.map(a => place(at, a, (shadow(latitude, a, 0, pin) ** 6 + least ** 6) ** (1 / 6))).reverse();

  // 72 ticks for the seasons of five days, every third one longer: the 24 solar terms.
  const end = (longitude, deep) => place(at, longitude, until(at, longitude, deep));
  const ticks = Array.from({ length: 72 }, (_, i) => (
    { longitude: 5 * i, from: end(5 * i, RIM.tick + THIN / 2), to: end(5 * i, (i % 3 ? RIM.short : RIM.long) - THIN / 2), width: THIN }));
  // A month begins at a round dot, and its letter stands in its middle. Numbers would make it look like a clock.
  const starts = Array.from({ length: 13 }, (_, m) => sun(Date.UTC(2026, m, 1)).longitude); // 2026 is halfway between two leap years
  const months = starts.slice(0, 12).map((longitude, m) => ({
    month: m + 1, longitude, from: end(longitude, RIM.month - 0.02), to: end(longitude, RIM.month + 0.02), width: STRONG,
    letter: write('JFMAMJJASOND'[m], end(longitude + turn(starts[m + 1] - longitude) / 2, RIM.month), 1.21),
  }));

  // The letters underneath run backwards, so that they read well when the plate is turned over.
  const degrees = +abs(latitude).toFixed(1), name = degrees ? degrees + (latitude < 0 ? 'S' : 'N') : '0';
  const long = foot.deep + pin.height, under = { groove: keyhole(long), mouth: keyhole(long, 0.15), digits: write(name, [0, -17], 2).map(line => line.map(([x, y]) => [-x, y])) };
  return { latitude, pin, at, foot, outline: hexagon(), core, rings: hours(latitude, at, pin, core), ticks, months, under };
}

// ---- the solids ----

const back = line => line.toReversed();

// Outlines as figures: an edge and the holes that follow it.
function figures(lines) {
  const all = [];
  for (const line of lines) if (all.length && (area(line) > 0) !== (area(lines[0]) > 0)) all.at(-1).push(line); else all.push([line]);
  return all;
}

/**
 * What is printed, as meshes: `plate` (white) and `lines` (black) in the same coordinates, one on top of the other,
 * `pin` (black) standing on its foot, and `whole`, the plate with its lines in one body for a change of colour at z = 4.
 */
export function parts({ at, pin, foot, outline, core, rings, ticks, months, under }) {
  const { thick, relief, chamfer, groove, letters } = PLATE, top = thick + relief, edge = hexagon(chamfer);
  // The pin stands on a ledge at the bottom of its hole, so its height above the white is right without measuring. The
  // narrow hole below the ledge is for pushing it out.
  const ledge = thick - foot.deep, hole = back(circle(at, foot.hole)), narrow = back(circle(at, foot.hole - 0.7));

  // the plate up to its face
  const body = [], name = figures(under.digits);
  wall(body, edge, 0, chamfer, outline);
  wall(body, outline, chamfer, thick - chamfer);
  wall(body, outline, thick - chamfer, thick, edge);
  face(body, [edge, narrow, under.mouth, ...name.map(letter => letter[0])], 0, false);
  wall(body, narrow, 0, ledge);
  face(body, [back(hole), narrow], ledge, true);
  wall(body, under.mouth, 0, 0.3, under.groove); // the first layer spreads, so the groove opens a little wider
  wall(body, under.groove, 0.3, groove);
  face(body, [back(under.groove)], groove, false);
  for (const letter of name) {
    for (const line of letter) wall(body, line, 0, letters);
    for (const island of letter.slice(1)) face(body, [island], 0, false);
    face(body, letter.map(back), letters, false);
  }
  const plate = [...body];
  wall(plate, hole, ledge, thick);
  face(plate, [edge, hole], thick, true);

  // the lines, once on their own and once as part of the plate
  const black = [[core, hole], ...rings.map(r => band(r.points, r.width, r.closed)),
    ...[...ticks, ...months].map(t => band([t.from, t.to], t.width)), ...months.flatMap(m => figures(m.letter))];
  const lines = [], whole = [...body], tops = [];
  for (const shape of black) {
    face(lines, shape, thick, false);
    face(tops, shape, top, true);
    for (const line of shape) { wall(lines, line, thick, top); if (line !== hole) wall(whole, line, thick, top); }
  }
  wall(whole, hole, ledge, top);
  // Between the lines the white lies open: the face of the plate, and whatever a black shape surrounds. Every black
  // shape is a hole in the smallest of these.
  const white = [edge, ...black.flatMap(shape => shape.slice(1)).filter(line => line !== hole).map(back)].map(line => [line]);
  for (const [line] of black) white.filter(w => inside(w[0], line[0])).reduce((a, b) => (area(b[0]) < area(a[0]) ? b : a)).push(back(line));
  for (const w of white) face(whole, w, thick, true);

  // the pin, slice by slice
  const upright = [], slices = [[0, foot.radius - 0.2], [0.2, foot.radius], [foot.deep + relief, foot.radius], [foot.deep + pin.height, pin.tip]];
  const rounds = slices.map(([z, r]) => [z, circle([0, 0], r)]);
  face(upright, [rounds[0][1]], 0, false);
  rounds.slice(1).forEach(([z, line], i) => wall(upright, rounds[i][1], rounds[i][0], z, line));
  face(upright, [rounds[3][1]], rounds[3][0], true);
  return { plate, lines: [...lines, ...tops], pin: upright, whole: [...whole, ...tops] };
}
