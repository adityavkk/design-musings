// The words that turn the lights off and on. The choice is kept, and shared with the main site. With a high contrast
// theme the colours belong to the system, and the words are not there.
const root = document.documentElement, dark = matchMedia('(prefers-color-scheme: dark)'), forced = matchMedia('(forced-colors: active)');
export const isDark = () => (root.dataset.theme && !forced.matches ? root.dataset.theme === 'dark' : dark.matches);

const words = document.querySelectorAll('.lights');
function say() {
  for (const word of words) word.textContent = isDark() ? 'Lights on' : 'Lights off';
  root.classList.toggle('night', isDark());
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', isDark() ? '#121b18' : '#fafafa');
  dispatchEvent(new CustomEvent('lights', { detail: { dark: isDark() } }));
}
function turn() {
  const next = isDark() ? 'light' : 'dark';
  root.classList.add('switching');
  root.dataset.theme = next;
  try { localStorage.theme = next; } catch { /* private window: the choice lasts for this page */ }
  setTimeout(() => root.classList.remove('switching'), 700);
  say();
}
for (const word of words) {
  word.hidden = false;
  word.addEventListener('click', turn);
}
for (const query of [dark, forced]) query.addEventListener('change', say);
addEventListener('storage', e => {
  if (e.key !== 'theme') return;
  if (e.newValue === 'dark' || e.newValue === 'light') root.dataset.theme = e.newValue;
  say();
});
say();

// The colours a drawing needs, as numbers.
export function inks(el = root) {
  const probe = document.createElement('i'), css = getComputedStyle(probe), out = { dark: isDark() };
  probe.hidden = true;
  probe.style.forcedColorAdjust = 'none'; // or every ink comes back as the colour of the text
  el.append(probe);
  for (const name of ['ink', 'paper', 'lamp', 'signal']) {
    probe.style.color = `var(--${name})`;
    out[name] = css.color.match(/[\d.]+/g).slice(0, 3).map(Number);
  }
  probe.remove();
  return out;
}
