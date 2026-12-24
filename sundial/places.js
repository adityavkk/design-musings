// Places to choose from: name, latitude, longitude, time zone. The zone also gives the first guess, so nothing is
// asked and nothing is sent anywhere.
export const PLACES = [
  ['Accra', 5.55, -0.22, 'Africa/Accra'],
  ['Addis Ababa', 9.03, 38.7, 'Africa/Addis_Ababa'],
  ['Adelaide', -34.92, 138.58, 'Australia/Adelaide'],
  ['Amsterdam', 52.37, 4.9, 'Europe/Amsterdam'],
  ['Athens', 37.97, 23.72, 'Europe/Athens'],
  ['Auckland', -36.87, 174.77, 'Pacific/Auckland'],
  ['Bangkok', 13.75, 100.52, 'Asia/Bangkok'],
  ['Barcelona', 41.39, 2.17, 'Europe/Madrid'],
  ['Bengaluru', 12.97, 77.59, 'Asia/Kolkata'],
  ['Berlin', 52.5, 13.37, 'Europe/Berlin'],
  ['Bogotá', 4.6, -74.08, 'America/Bogota'],
  ['Boston', 42.36, -71.06, 'America/New_York'],
  ['Brasília', -15.78, -47.93, 'America/Sao_Paulo'],
  ['Brisbane', -27.47, 153.03, 'Australia/Brisbane'],
  ['Brussels', 50.83, 4.33, 'Europe/Brussels'],
  ['Bucharest', 44.43, 26.1, 'Europe/Bucharest'],
  ['Budapest', 47.5, 19.08, 'Europe/Budapest'],
  ['Buenos Aires', -34.6, -58.45, 'America/Argentina/Buenos_Aires'],
  ['Cairo', 30.05, 31.25, 'Africa/Cairo'],
  ['Cape Town', -33.92, 18.42, 'Africa/Johannesburg'],
  ['Casablanca', 33.65, -7.58, 'Africa/Casablanca'],
  ['Chennai', 13.08, 80.27, 'Asia/Kolkata'],
  ['Chicago', 41.85, -87.65, 'America/Chicago'],
  ['Colombo', 6.93, 79.85, 'Asia/Colombo'],
  ['Copenhagen', 55.67, 12.58, 'Europe/Copenhagen'],
  ['Delhi', 28.61, 77.21, 'Asia/Kolkata'],
  ['Denver', 39.74, -104.98, 'America/Denver'],
  ['Dhaka', 23.72, 90.42, 'Asia/Dhaka'],
  ['Dubai', 25.3, 55.3, 'Asia/Dubai'],
  ['Dublin', 53.33, -6.25, 'Europe/Dublin'],
  ['Edinburgh', 55.95, -3.19, 'Europe/London'],
  ['Hanoi', 21.03, 105.85, 'Asia/Bangkok'],
  ['Harare', -17.83, 31.05, 'Africa/Harare'],
  ['Ho Chi Minh City', 10.75, 106.67, 'Asia/Ho_Chi_Minh'],
  ['Hobart', -42.88, 147.33, 'Australia/Hobart'],
  ['Hong Kong', 22.28, 114.15, 'Asia/Hong_Kong'],
  ['Honolulu', 21.31, -157.86, 'Pacific/Honolulu'],
  ['Istanbul', 41.02, 28.97, 'Europe/Istanbul'],
  ['Jaipur', 26.92, 75.79, 'Asia/Kolkata'],
  ['Jakarta', -6.17, 106.8, 'Asia/Jakarta'],
  ['Jerusalem', 31.78, 35.22, 'Asia/Jerusalem'],
  ['Johannesburg', -26.25, 28.0, 'Africa/Johannesburg'],
  ['Karachi', 24.87, 67.05, 'Asia/Karachi'],
  ['Kathmandu', 27.72, 85.32, 'Asia/Kathmandu'],
  ['Kolkata', 22.53, 88.37, 'Asia/Kolkata'],
  ['Kuala Lumpur', 3.17, 101.7, 'Asia/Kuala_Lumpur'],
  ['Kyiv', 50.43, 30.52, 'Europe/Kyiv'],
  ['Kyoto', 35.01, 135.77, 'Asia/Tokyo'],
  ['Lagos', 6.45, 3.4, 'Africa/Lagos'],
  ['Lima', -12.05, -77.05, 'America/Lima'],
  ['Lisbon', 38.72, -9.13, 'Europe/Lisbon'],
  ['London', 51.51, -0.13, 'Europe/London'],
  ['Los Angeles', 34.05, -118.24, 'America/Los_Angeles'],
  ['Madrid', 40.4, -3.68, 'Europe/Madrid'],
  ['Manila', 14.59, 120.97, 'Asia/Manila'],
  ['Melbourne', -37.82, 144.97, 'Australia/Melbourne'],
  ['Mexico City', 19.4, -99.15, 'America/Mexico_City'],
  ['Montreal', 45.5, -73.57, 'America/Toronto'],
  ['Moscow', 55.76, 37.62, 'Europe/Moscow'],
  ['Mumbai', 19.08, 72.88, 'Asia/Kolkata'],
  ['Munich', 48.14, 11.58, 'Europe/Berlin'],
  ['Nairobi', -1.28, 36.82, 'Africa/Nairobi'],
  ['New York', 40.71, -74.01, 'America/New_York'],
  ['Oslo', 59.92, 10.75, 'Europe/Oslo'],
  ['Paris', 48.87, 2.33, 'Europe/Paris'],
  ['Perth', -31.95, 115.85, 'Australia/Perth'],
  ['Phoenix', 33.45, -112.07, 'America/Phoenix'],
  ['Prague', 50.08, 14.43, 'Europe/Prague'],
  ['Riyadh', 24.63, 46.72, 'Asia/Riyadh'],
  ['Rome', 41.9, 12.48, 'Europe/Rome'],
  ['San Francisco', 37.77, -122.42, 'America/Los_Angeles'],
  ['Santiago', -33.45, -70.67, 'America/Santiago'],
  ['São Paulo', -23.53, -46.62, 'America/Sao_Paulo'],
  ['Sapporo', 43.06, 141.35, 'Asia/Tokyo'],
  ['Seattle', 47.61, -122.33, 'America/Los_Angeles'],
  ['Seoul', 37.55, 126.97, 'Asia/Seoul'],
  ['Shanghai', 31.23, 121.47, 'Asia/Shanghai'],
  ['Singapore', 1.28, 103.85, 'Asia/Singapore'],
  ['Stockholm', 59.33, 18.05, 'Europe/Stockholm'],
  ['Sydney', -33.87, 151.22, 'Australia/Sydney'],
  ['Taipei', 25.05, 121.5, 'Asia/Taipei'],
  ['Tehran', 35.67, 51.43, 'Asia/Tehran'],
  ['Tokyo', 35.65, 139.74, 'Asia/Tokyo'],
  ['Toronto', 43.65, -79.38, 'America/Toronto'],
  ['Vancouver', 49.27, -123.12, 'America/Vancouver'],
  ['Vienna', 48.22, 16.33, 'Europe/Vienna'],
  ['Warsaw', 52.25, 21.0, 'Europe/Warsaw'],
  ['Wellington', -41.29, 174.78, 'Pacific/Auckland'],
  ['Zurich', 47.38, 8.53, 'Europe/Zurich'],
].map(([name, latitude, longitude, zone]) => ({ name, latitude, longitude, zone }))

// Where several places share a clock, the largest one is the guess.
const MAIN = { 'America/New_York': 'New York', 'America/Los_Angeles': 'Los Angeles', 'America/Toronto': 'Toronto', 'Asia/Tokyo': 'Tokyo', 'Asia/Kolkata': 'Delhi', 'Asia/Bangkok': 'Bangkok', 'Africa/Johannesburg': 'Johannesburg', 'Europe/Berlin': 'Berlin', 'Europe/London': 'London', 'Europe/Madrid': 'Madrid', 'America/Sao_Paulo': 'São Paulo', 'Pacific/Auckland': 'Auckland' }
const OLD = { 'Asia/Calcutta': 'Asia/Kolkata', 'Europe/Kiev': 'Europe/Kyiv', 'Asia/Katmandu': 'Asia/Kathmandu', 'Asia/Saigon': 'Asia/Ho_Chi_Minh', 'America/Buenos_Aires': 'America/Argentina/Buenos_Aires' }

/** The place in the list that shares the visitor's clock, or else the one whose clock is closest to it. */
export function here(zone = Intl.DateTimeFormat().resolvedOptions().timeZone, now = new Date()) {
  zone = OLD[zone] ?? zone
  const same = PLACES.filter(p => p.zone === zone)
  if (same.length) return same.find(p => p.name === MAIN[zone]) ?? same[0]
  const minutes = z => { try { return offset(z, now) } catch { return -now.getTimezoneOffset() } }
  const mine = minutes(zone)
  return PLACES.reduce((a, b) => Math.abs(minutes(b.zone) - mine) < Math.abs(minutes(a.zone) - mine) ? b : a)
}

/** Minutes that the clock of a zone is ahead of UTC at a moment. */
export function offset(zone, date) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: zone, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric' }).formatToParts(date).map(x => [x.type, +x.value]))
  return Math.round((Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute) - Math.floor(date / 6e4) * 6e4) / 6e4)
}
