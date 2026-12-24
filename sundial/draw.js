// The dial from above, in the sun. North is up, and the pin stays in the middle: the sun, the pin and the end of its
// shadow always lie on one line. Lengths are millimetres until the last step.
const R = Math.PI / 180, { sin, cos, tan, atan2, hypot, abs, min, max } = Math;

const polyline = (path, pts, closed) => { pts.forEach(([x, y], i) => (i ? path.lineTo(x, -y) : path.moveTo(x, -y))); if (closed) path.closePath(); };

/** The drawing of one design, ready to be painted at any size. The pin is at 0, 0. */
export function prepare(d) {
  const [px, py] = d.at, at = pts => pts.map(([x, y]) => [x - px, y - py]);
  const plate = new Path2D(), solid = new Path2D(), lines = new Map();
  polyline(plate, at(d.outline), true);
  polyline(solid, at(d.core), true);
  const stroke = (pts, width, closed) => { if (!lines.has(width)) lines.set(width, new Path2D()); polyline(lines.get(width), at(pts), closed); };
  for (const r of d.rings) stroke(r.points, r.width, r.closed);
  for (const t of [...d.ticks, ...d.months]) stroke([t.from, t.to], t.width ?? 0.84);
  const letters = new Path2D();
  for (const m of d.months) for (const o of m.letter) polyline(letters, at(o), true);
  const rings = d.rings.map(r => { const path = new Path2D(); polyline(path, at(r.points), r.closed); return { hour: r.hour, width: r.width, path }; });
  const outline = at(d.outline), far = max(...outline.map(([x, y]) => hypot(x, y)));
  // From where to where the line of a day runs: from its tick to the edge of the plate.
  const rim = longitude => { const { from } = d.ticks[Math.round(longitude / 5) % 72]; return [hypot(from[0] - px, from[1] - py) - 1.2, edge(outline, longitude) - 0.8]; };
  return { d, plate, solid, lines, letters, rings, far, outline, rim, edge: longitude => edge(outline, longitude) };
}
/** How far the rim of the plate is from the pin in the direction of a day. */
function edge(outline, longitude) {
  const u = sin((longitude - 270) * R), v = cos((longitude - 270) * R);
  for (let i = 0; i < outline.length; i++) {
    const [ax, ay] = outline[i], [bx, by] = outline[(i + 1) % outline.length], dx = bx - ax, dy = by - ay, det = dx * v - dy * u;
    if (!det) continue;
    const far = (dx * ay - dy * ax) / det, t = (u * ay - v * ax) / det;
    if (far > 0 && t >= 0 && t <= 1) return far;
  }
  return 0;
}

const css = (c, a = 1) => `rgb(${c.map(Math.round).join(' ')} / ${a})`;
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);

/**
 * v: x, y the pin on the sheet; s pixels per mm; turn of the plate in degrees, clockwise; sun { bearing, up } or null;
 * reach of the shadow in mm; today, the longitude to aim at; hit 0 to 1 how well it is aimed; hour of the ring that is
 * touched, or null; inner and outer radius of the sky in mm; tracks, the sun's paths as [[bearing, up], ...]; label, the
 * words at today's line, and font.
 */
export function draw(ctx, p, v, ink) {
  const { s } = v, up = v.sun ? v.sun.up : -10, day = max(0, min(1, (up + 1) / 7));
  const dir = b => [sin(b * R), -cos(b * R)], hair = 1 / s;
  // On dark paper the plate is what the sun lights up: white with black lines by day, dim at night.
  const white = ink.dark ? mix(mix(ink.paper, ink.ink, 0.2), mix(ink.ink, ink.lamp, 0.12), day) : ink.paper;
  const black = ink.dark ? ink.paper.map(c => c * 0.5) : ink.ink;
  const high = u => v.outer - (v.outer - v.inner) * max(0, u) / 90;
  ctx.save();
  ctx.translate(v.x, v.y);
  ctx.scale(s, s);
  ctx.lineCap = ctx.lineJoin = 'round';

  // the sky: the horizon, and the sun's way today and on the longest and the shortest day
  ctx.lineWidth = hair;
  ctx.strokeStyle = css(ink.ink, 0.34);
  ctx.beginPath(); ctx.arc(0, 0, v.outer, 0, 7); ctx.stroke();
  v.tracks.forEach((track, i) => {
    ctx.strokeStyle = css(ink.ink, i ? 0.2 : 0.75);
    ctx.beginPath();
    track.forEach(([b, u], j) => { const [x, y] = dir(b), r = high(u); if (j) ctx.lineTo(x * r, y * r); else ctx.moveTo(x * r, y * r); });
    ctx.stroke();
  });

  // the plate throws a shadow on the table
  const away = v.sun ? dir(v.sun.bearing + 180) : [0, 0], long = up > 0.5 ? min(4 / tan(up * R), 40) : 0;
  if (day > 0) {
    ctx.save();
    ctx.fillStyle = css(ink.dark ? ink.paper.map(c => c * 0.35) : ink.ink, (ink.dark ? 0.75 : 0.13) * day);
    ctx.beginPath();
    const turned = p.outline.map(([x, y]) => [x * cos(v.turn * R) + y * sin(v.turn * R), x * sin(v.turn * R) - y * cos(v.turn * R)]);
    const lead = turned.map(([x, y]) => x * away[1] - y * away[0]), a = lead.indexOf(max(...lead)), b = lead.indexOf(min(...lead)), n = turned.length;
    // between its two edges the outline is swept along the shadow
    for (let i = a; ; i = (i + 1) % n) { ctx.lineTo(...turned[i]); if (i === b) break; }
    for (let i = b; ; i = (i + 1) % n) { ctx.lineTo(turned[i][0] + away[0] * long, turned[i][1] + away[1] * long); if (i === a) break; }
    ctx.closePath(); ctx.fill();
    ctx.beginPath();
    for (let i = b; ; i = (i + 1) % n) { ctx.lineTo(...turned[i]); if (i === a) break; }
    for (let i = a; ; i = (i + 1) % n) { ctx.lineTo(turned[i][0] + away[0] * long, turned[i][1] + away[1] * long); if (i === b) break; }
    ctx.closePath(); ctx.fill();
    ctx.restore();
  }

  ctx.save();
  ctx.rotate(v.turn * R);
  ctx.fillStyle = css(white);
  ctx.fill(p.plate);
  ctx.strokeStyle = css(ink.dark ? mix(ink.paper, ink.ink, 0.55) : ink.ink);
  ctx.lineWidth = 1.2 * hair;
  ctx.stroke(p.plate);
  // the ring and the day that the shadow touches light up
  if (v.hit > 0) {
    ctx.globalAlpha = v.hit;
    ctx.strokeStyle = css(ink.lamp);
    const [x, y] = dir(v.today - 270);
    ctx.lineWidth = 3.4;
    ctx.beginPath(); ctx.moveTo(x * v.rim[0], y * v.rim[0]); ctx.lineTo(x * v.rim[1], y * v.rim[1]); ctx.stroke();
    for (const r of p.rings) if (r.hour === v.hour) { ctx.lineWidth = r.width + 2.4; ctx.stroke(r.path); }
    ctx.globalAlpha = 1;
  }
  ctx.fillStyle = ctx.strokeStyle = css(black);
  ctx.fill(p.solid);
  ctx.fill(p.letters, 'evenodd');
  for (const [width, path] of p.lines) { ctx.lineWidth = width; ctx.stroke(path); }
  // today, a longer line than the others
  const [tx, ty] = dir(v.today - 270);
  ctx.lineWidth = 1.3;
  ctx.beginPath(); ctx.moveTo(tx * v.rim[0], ty * v.rim[0]); ctx.lineTo(tx * v.rim[1], ty * v.rim[1]); ctx.stroke();
  ctx.restore();

  // the pin and its shadow; on black only its edge shows
  if (day > 0 && up > 0.5) {
    const [x, y] = away, reach = min(v.reach, v.outer - 1), tip = p.d.pin.tip, foot = tip + 0.5, a = atan2(y, x), shade = new Path2D();
    shade.arc(0, 0, foot, a + Math.PI / 2, a - Math.PI / 2);
    shade.arc(x * (reach - tip), y * (reach - tip), tip, a - Math.PI / 2, a + Math.PI / 2);
    shade.closePath();
    ctx.save();
    ctx.fillStyle = css(mix(white, black, 0.62), day);
    ctx.globalCompositeOperation = ink.dark ? 'darken' : 'multiply';
    ctx.fill(shade);
    ctx.restore();
    ctx.save();
    ctx.rotate(v.turn * R);
    ctx.clip(p.solid);
    ctx.rotate(-v.turn * R);
    ctx.lineWidth = 1.2 * hair;
    ctx.strokeStyle = css(white, 0.6 * day);
    ctx.stroke(shade);
    ctx.restore();
  }
  ctx.fillStyle = css(white);
  ctx.beginPath(); ctx.arc(0, 0, p.d.pin.tip, 0, 7); ctx.fill();

  if (v.sun) {
    const [x, y] = dir(v.sun.bearing), r = up > 0 ? high(up) : v.outer + 3 - max(up, -6) * 0.6, size = v.disc;
    ctx.fillStyle = css(up > 0 ? ink.lamp : ink.paper);
    ctx.strokeStyle = css(ink.ink, up > 0 && !ink.dark ? 1 : 0.6);
    ctx.lineWidth = 1.2 * hair;
    ctx.beginPath(); ctx.arc(x * r, y * r, size, 0, 7); ctx.fill();
    if (!ink.dark || up <= 0) ctx.stroke();
  }
  ctx.restore();
  if (v.label) name(ctx, p, v, ink);
}

/** The date stands outside the plate, at the end of today's line. */
function name(ctx, p, v, ink) {
  const a = (v.today - 270 + v.turn) * R, x = sin(a), y = -cos(a);
  ctx.save();
  ctx.font = v.font;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  const w = ctx.measureText(v.label).width / 2, far = p.edge(v.today) * v.s + 7 + abs(x) * w + abs(y) * 8;
  ctx.lineWidth = 7;
  ctx.lineJoin = 'round';
  ctx.strokeStyle = css(ink.paper, 0.9);
  ctx.strokeText(v.label, v.x + x * far, v.y + y * far);
  ctx.fillStyle = css(ink.ink);
  ctx.fillText(v.label, v.x + x * far, v.y + y * far);
  ctx.restore();
}
