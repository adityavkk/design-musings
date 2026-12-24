// The sun over one place: where it stands, which old hour it is, and how long the shadow of the pin is.
// Angles are degrees, times are milliseconds, lengths are millimetres.
import { sun, hourAngle, seen } from './dial.js';

export const DAY = 864e5, TILT = 23.4365;
const R = Math.PI / 180, { sin, cos, tan, asin, acos, atan2, max, min } = Math;
const mod = (a, n) => ((a % n) + n) % n;
/** The same angle, between -180 and 180. */
export const near = a => mod(a + 180, 360) - 180;

/** Where the sun stands: its bearing from north and its height, for an hour angle and a declination. */
export function sky(latitude, declination, angle) {
  const f = latitude * R, d = declination * R, h = angle * R;
  const up = asin(sin(f) * sin(d) + cos(f) * cos(d) * cos(h));
  return { bearing: mod(atan2(-sin(h) * cos(d), cos(f) * sin(d) - sin(f) * cos(d) * cos(h)) / R, 360), up: up / R };
}

/** The hour angle at which the middle of the sun touches the horizon. 180 where it does not set. */
export const setting = (latitude, declination) => acos(max(-1, min(1, -tan(latitude * R) * tan(declination * R)))) / R;

/** Everything about one moment: the sun's year, its place in the sky, and k, the old hours from noon. */
export function moment(place, t, latitude = place.latitude) {
  const s = sun(new Date(t)), angle = near((t / 6e4 + 4 * place.longitude + s.equation) / 4 - 180);
  return { ...s, ...sky(latitude, s.declination, angle), angle, k: 3 * angle / hourAngle(latitude, s.longitude, 3) };
}

/** The moment on the day of t at which the sun has this hour angle. */
export function when(place, t, angle) {
  const noon = Math.floor((t + place.longitude * 240e3) / DAY) * DAY + DAY / 2 - place.longitude * 240e3;
  return noon - sun(new Date(noon)).equation * 6e4 + angle * 240e3;
}

/** The turn of the dial, clockwise, that puts the shadow on the day. */
export const right = m => near(m.bearing + 90 - m.longitude);

/** From the axis of the pin to the end of its shadow, as the rings see it. */
export const reach = (m, pin) => (m.up > 0.3 ? seen(pin).height / tan(m.up * R) + pin.tip : Infinity);

/** The way of the sun over the sky on the day of this longitude, and on the longest and the shortest day. */
export const tracks = (latitude, longitude) => [longitude, 90, 270].map(l => {
  const d = asin(sin(TILT * R) * sin(l * R)) / R, h = setting(latitude, d);
  return Array.from({ length: 97 }, (_, i) => { const p = sky(latitude, d, h * (i - 48) / 48); return [p.bearing, p.up]; });
});
