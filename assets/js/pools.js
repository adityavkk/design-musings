// Light on the table, seen from above. Each line joins the points that all lit lamps together light equally well:
// circles around one lamp, and one common ring where two pools meet. Drawn by the graphics card, under the cells.
const LAMPS = 32;
const page = `#version 300 es
void main() { gl_Position = vec4(gl_VertexID == 1 ? 3. : -1., gl_VertexID == 2 ? 3. : -1., 0, 1); }`;
const light = `#version 300 es
precision highp float;
uniform vec4 lamps[${LAMPS}]; // x, y, height of the flame, brightness
uniform float tilt[${LAMPS}]; // 1 for a table seen from above, more when it tips away from us
uniform int count;
uniform float px, tall;       // canvas pixels per css pixel, height of the canvas
uniform vec3 ink;
uniform vec2 weight;          // width of the lines far away and close by
uniform float strength;
out vec4 colour;
const float STEP = 0.2;       // the light falls by a fifth from line to line
void main() {
  vec2 at = vec2(gl_FragCoord.x, tall - gl_FragCoord.y) / px, fall = vec2(0);
  float e = 0.;
  for (int i = 0; i < count; i++) {
    vec2 k = vec2(1, tilt[i]), d = (at - lamps[i].xy) * k;
    float h = lamps[i].z, r = h * h + dot(d, d), one = lamps[i].w * h * h * h / (r * sqrt(r)); // inverse squares, times the slant
    e += one;
    fall += 3. * one * d * k / r;
  }
  if (e < 1e-4) discard;
  float line = -log(e) / STEP, gap = STEP * e / max(length(fall), 1e-6); // which line, and css pixels between two
  float off = abs(fract(line - .5) - .5) * gap * px, w = mix(weight.x, weight.y, sqrt(min(e, 1.))) * px;
  float a = 1. - smoothstep(max(w, 1.) * .5 - .7, max(w, 1.) * .5 + .7, off);
  a *= min(w, 1.) * smoothstep(3., 5., gap) * smoothstep(.012, .06, e) * strength;
  colour = vec4(ink * a, a);
}`;

// `again` is called when the browser has taken the graphics card away and given it back.
export function pools(canvas, again) {
  const gl = canvas.getContext('webgl2', { antialias: false });
  if (!gl) return () => {};
  const data = new Float32Array(4 * LAMPS), tilts = new Float32Array(LAMPS);
  let program;
  function begin() {
    program = gl.createProgram();
    for (const [kind, text] of [[gl.VERTEX_SHADER, page], [gl.FRAGMENT_SHADER, light]]) {
      const shader = gl.createShader(kind);
      gl.shaderSource(shader, text);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    gl.useProgram(program);
    gl.bindVertexArray(gl.createVertexArray());
  }
  begin();
  canvas.addEventListener('webglcontextlost', e => e.preventDefault());
  canvas.addEventListener('webglcontextrestored', () => { begin(); again(); });
  const spot = name => gl.getUniformLocation(program, name);
  // lamps: [x, y, height, brightness, tilt] in css pixels; ink as [r, g, b] from 0 to 255
  return (lamps, { width, height, px, ink, weight, strength }) => {
    if (gl.isContextLost()) return;
    const lit = lamps.filter(l => l[3] > 0.01).slice(0, LAMPS), w = Math.round(width * px), h = Math.round(height * px);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, w, h);
    gl.clear(gl.COLOR_BUFFER_BIT);
    if (!lit.length) return;
    lit.forEach(([x, y, high, bright, tilt = 1], i) => { data.set([x, y, high, bright], 4 * i); tilts[i] = tilt; });
    gl.uniform4fv(spot('lamps'), data);
    gl.uniform1fv(spot('tilt'), tilts);
    gl.uniform1i(spot('count'), lit.length);
    gl.uniform1f(spot('px'), px);
    gl.uniform1f(spot('tall'), h);
    gl.uniform3f(spot('ink'), ...ink.map(v => v / 255));
    gl.uniform2f(spot('weight'), ...weight);
    gl.uniform1f(spot('strength'), strength);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
}
