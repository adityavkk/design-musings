// The drawing in four steps: marks (which part, how it faces, how far), shade (the burin work on every
// surface), compose (edges inked over it) and wire (thin lines in space).
// "Sheet" is the large picture the first two steps draw on; compose brings it down to the canvas.

const head = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp usampler2D;
uniform vec3 lens;  // scale across and up, and how far the scene reaches towards the eye and away from it
uniform vec2 shift; // where the middle of the scene lies on the sheet
vec4 project(vec3 p) { return vec4(p.xy * lens.xy + shift, -p.z / lens.z, 1); } // no perspective: a plate, not a photograph
`;

const page = head + 'void main() { gl_Position = vec4(gl_VertexID == 1 ? 3. : -1., gl_VertexID == 2 ? 3. : -1., 0, 1); }';

export const marks = [head + `
layout(location = 0) in vec3 at;
layout(location = 1) in vec3 facing;
layout(location = 2) in int surface;
uniform mat4 pose;
out vec3 n;
out float high;
flat out int side;
void main() {
  vec3 p = at * .01;
  side = surface;
  high = p.z;
  n = mat3(pose) * facing;
  gl_Position = project((pose * vec4(p, 1)).xyz);
}`, head + `
in vec3 n;
in float high;
flat in int side;
uniform uint id;
uniform float cut;
out uvec2 mark;
void main() {
#ifdef CUT
  if (high > cut) discard;
#endif
  vec3 m = normalize(n);
  vec2 o = m.xy / (abs(m.x) + abs(m.y) + abs(m.z));
  if (m.z < 0.) o = (1. - abs(o.yx)) * vec2(o.x < 0. ? -1 : 1, o.y < 0. ? -1 : 1);
  uvec2 q = uvec2((o * .5 + .5) * 4095. + .5);
  float steep = length(vec2(dFdx(high), dFdy(high)));
  mark = uvec2(id << 24 | q.x << 12 | q.y, packHalf2x16(vec2(steep, 0)) << 16 | uint(side) << 1 | (gl_FrontFacing ? 0u : 1u));
}`];

// What the flame sees: for every direction the distance to the nearest black and to the nearest white wall.
export const glance = [`#version 300 es
layout(location = 0) in vec3 at;
uniform mat4 pose;   // print bed to the flame
uniform mat3 facing; // across, up and ahead on one side of a cube around it
out vec3 ray;
void main() {
  ray = (pose * vec4(at * .01, 1)).xyz;
  vec3 q = ray * facing;
  gl_Position = vec4(q.xy, q.z - 1., q.z);
}`, `#version 300 es
precision highp float;
in vec3 ray;
uniform float black;
out vec4 o;
void main() { o = mix(vec4(1e3, length(ray), 0, 0), vec4(length(ray), 1e3, 0, 0), black); }`];

export const shade = [page, head + `
uniform usampler2D marks;
uniform sampler2D near, far, copies;
uniform highp samplerCube walls;
uniform mat3 view;     // turns a direction on the paper into one in the room
uniform vec2 size;
uniform float fine;    // sheet pixels in one css pixel
uniform float layer;   // height of a printed layer
uniform float cut;     // height printed so far
uniform float print;   // 1 while the parts lie on the bed
uniform vec4 flame;    // where the light sits and how bright it is
uniform vec3 stem;     // from its foot to its flame, in the room
uniform float reach;   // how far the walls are from it, roughly
uniform float grain;   // changes from frame to frame, so that soft shadows average out
uniform vec3 paper, ink, lamp;
uniform float dusk;    // 1 on dark paper, where the ink is the lighter of the two
layout(location = 0) out vec4 sheet;
layout(location = 1) out vec4 lines; // widths of the edges: ink, paper, signal

const vec3 SUN = vec3(-.50, .62, .60); // upper left, over the reader's shoulder
const float GAP = 5., WIDEST = 1.9;

struct Spot { uint id, face; vec3 p, n, kind; float steep; bool inside; }; // kind: black, scatter, named

// From a pixel and its depth back to millimetres.
vec3 place(ivec2 c, float d) {
  return vec3(((vec2(c) + .5) / size * 2. - 1. - shift) / lens.xy, (1. - 2. * d) * lens.z);
}

Spot look(ivec2 c) {
  c = clamp(c, ivec2(0), ivec2(size) - 1);
  uvec2 m = texelFetch(marks, c, 0).xy;
  Spot s;
  s.id = m.x >> 24;
  if (s.id == 0u) return s;
  vec2 o = vec2(m.x >> 12 & 4095u, m.x & 4095u) / 4095. * 2. - 1.;
  s.n = vec3(o, 1. - abs(o.x) - abs(o.y));
  if (s.n.z < 0.) s.n.xy = (1. - abs(s.n.yx)) * vec2(o.x < 0. ? -1 : 1, o.y < 0. ? -1 : 1);
  s.n = normalize(s.n);
  s.kind = texelFetch(copies, ivec2(1, s.id), 0).xyz;
  s.steep = max(unpackHalf2x16(m.y >> 16).x, 1e-6);
  s.face = m.y >> 1 & 32767u;
  s.inside = (m.y & 1u) == 1u;
  s.p = place(c, texelFetch(near, c, 0).r);
  return s;
}

// How much of a pixel a line covers. Distance and width in css pixels.
float stroke(float d, float w) {
  w *= fine;
  return clamp(w * .5 + .5 - d * fine, 0., min(w, 1.));
}

// The real layers of the print, every 2nd, 4th, 8th ... so that lines stay 5 to 10 pixels apart.
float layers(float high, float steep, float w) {
  float gap = layer / (steep * fine), every = exp2(max(0., ceil(log2(GAP / gap))));
  gap *= every;
  float k = high / (layer * every), i = round(k);
  if (mod(i, 2.) > .5) w *= smoothstep(GAP, GAP * 1.35, gap);
  return stroke(abs(k - i) * gap, w * smoothstep(60., 24., gap));
}

// How much light arrives: through the wall from behind (x), and straight on the face (y).
vec2 lit(Spot me, vec3 ray, float r) {
  vec3 a = normalize(cross(ray, vec3(.3, .5, .8))), b = cross(ray / r, a);
  vec2 sum = vec2(0);
  float spin = 6.2832 * fract(grain + 52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))));
  for (float i = 0.; i < 8.; i++) {
    float t = spin + i * 2.39996;
    vec2 d = texture(walls, view * (ray + 1.7 * sqrt((mod(i * 3., 8.) + .5) / 8.) * (a * cos(t) + b * sin(t)))).xy;
    d = vec2(step(r - max(.9, me.kind.y), d.x) * (d.y < r - 3. ? .5 : 1.), step(r - .8, min(d.x, d.y)));
    sum += d;
    if (i == 3. && sum == d * 4.) { sum *= 2.; break; } // no edge of a shadow near
  }
  // The body of the tea light, a wide drum just under the flame, keeps light from the lowest part.
  float low = smoothstep(-.6, -.1, dot(view * ray, stem) / r);
  return sum / 8. * vec2(mix(.6, 1., low), low);
}

// 1 on veins, slats and wires too thin to carry lines of their own: they stay solid.
float thin(ivec2 c, Spot me) {
  for (int k = 0; k < 4; k++) {
    vec2 way = vec2[](vec2(1, 0), vec2(0, 1), vec2(.7), vec2(.7, -.7))[k] * 8. * fine;
    bool narrow = true;
    for (int side = -1; side < 2 && narrow; side += 2) {
      ivec2 b = clamp(c + ivec2(way) * side, ivec2(0), ivec2(size) - 1);
      narrow = texelFetch(marks, b, 0).x >> 24 != me.id || abs(dot(place(b, texelFetch(near, b, 0).r) - me.p, me.n)) > 1.;
    }
    if (narrow) return 1.;
  }
  return 0.;
}

void main() {
  ivec2 c = ivec2(gl_FragCoord);
  Spot me = look(c);
  sheet = lines = vec4(0);
  if (me.id == 0u) return;
  bool black = me.kind.x > .5;
  float on = flame.w, off = dusk * on; // on dark paper the lamp is the only light in the room
  vec4 up = texelFetch(copies, ivec2(0, me.id), 0);
  float high = dot(up.xyz, me.p) + up.w, even = smoothstep(.990, .998, abs(dot(me.n, up.xyz)));
  bool now = print > 0. && (me.inside || (even > .5 && high > cut - layer));
  if (me.inside) { // looking into the cut: draw the layer that was printed last
    me.p.z += (cut - high) / up.z;
    me.n = up.xyz;
    me.face = 32767u;
    even = 1.;
  }

  // Tone is the weight of the line: dark lines swell in the shade, light lines where the light falls.
  // On dark paper white is a dim grey and black is darker than the room. The lines are pale on both.
  bool pale = black || dusk > .5;
  float light = smoothstep(-.4, .95, dot(me.n, SUN)), tone = pale ? light : 1. - light;
  vec3 body = black ? mix(ink, paper * .5, dusk) : mix(paper, ink, .2 * dusk), line = black ? mix(paper, ink, .45 * dusk) : ink;
  float w = black ? mix(.35, 1.1, tone * tone) : mix(.5, 2.2, tone * tone);

  if (on > 0.) {
    vec3 ray = me.p - flame.xyz;
    float r = max(length(ray), 4.), facing = dot(me.n, ray) / r, close = pow(reach / r, 1.5);
    vec2 got = lit(me, ray, r);
    if (black) {
      float warm = got.y * close * max(-facing, 0.);
      body = mix(body, lamp, .4 * warm * on);
      line = mix(mix(line, mix(paper, ink, .3), off), lamp, warm * on);
      w = mix(w * (1. - .2 * off), 1.2, warm * on);
    } else {
      float thick = clamp(me.p.z - place(c, texelFetch(far, c, 0).r).z, .2, 30.);
      float glow = facing > 0. ? 2.6 * exp(-.95 * thick) * (.35 + .65 * facing) * got.x : mix(.25, 1.9, got.y) * (.35 - .65 * facing);
      glow *= close;
      vec3 night = 1. - (1. - paper) * pow(1. - lamp * .97, vec3(glow)), day = paper * pow(lamp, vec3(mix(2.1, .32, 1. - exp(-1.5 * glow))));
      body = mix(body, mix(day, night, dusk), on);
      line = mix(line, mix(line, body, .45) * mix(1., .4, dusk), on);
      w *= 1. - .35 * on;
    }
  }
  if (black) w *= 1. - thin(c, me);
  sheet = vec4(mix(body, line, layers(high, me.steep, w * (1. - even))), 1);

  // Edges. The surface in front carries the line. First by day, then with the room dark.
  float fold = 1. + 4. / (lens.x * size.x), heavy = mix(1.6, 1., light), mark = 0., deep = texelFetch(near, c, 0).r;
  vec2 day = vec2(0), night = vec2(0);
  for (int k = 0; k < 4; k++) {
    ivec2 way = ivec2(k == 0 ? 1 : k == 1 ? -1 : 0, k == 2 ? 1 : k == 3 ? -1 : 0), b = clamp(c + way, ivec2(0), ivec2(size) - 1);
    // Most neighbours lie on the same surface, a hair away.
    uvec2 m = texelFetch(marks, b, 0).xy;
    if (m.x >> 24 == me.id && (m.y >> 1 & 32767u) == me.face && abs(texelFetch(near, b, 0).r - deep) * 2. * lens.z < fold) continue;
    Spot it = look(c + way);
    float jump = max(abs(dot(it.p - me.p, me.n)), abs(dot(it.p - me.p, it.n)));
    bool none = it.id == 0u;
    if (none || it.id != me.id || jump > fold) {
      if (!none && me.p.z < it.p.z) continue;
      bool both = black && !none && it.kind.x > .5;
      day = max(day, both && dusk < .5 ? vec2(0, .7) : vec2(1.15 * heavy, 0));
      night = max(night, black && (none || both) ? vec2(.9, 0) : vec2(0, .8));
      mark = max(mark, 1.3 * me.kind.z);
    } else if ((k & 1) == 0 && it.face != me.face) {
      // Where the walls on both sides run on without a step or a bend, the crease melts away with its line.
      Spot low = look(c - way), up = look(c + 2 * way);
      float sharp = low.id != up.id ? 1. : max(smoothstep(.06, .24, abs(dot(up.p - low.p, low.n))), smoothstep(.95, .8, dot(low.n, up.n)));
      day = max(day, sharp * (black && dusk < .5 ? vec2(0, .7) : vec2(.7 * heavy, 0)));
      night = max(night, sharp * (black ? vec2(.7, 0) : vec2(0, .5)));
      if (it.inside) mark = 1.3;
    }
  }
  if (now && day.x + day.y > 0.) mark = 1.3;
  lines = vec4(mix(day, night, off), mark, 0) / WIDEST;
}`];

export const compose = [page, head + `
uniform sampler2D sheet, lines;
uniform float fine, ratio; // sheet pixels in one css pixel and in one canvas pixel
uniform vec3 paper, ink, signal;
out vec4 o;
const float WIDEST = 1.9;
void main() {
  vec2 at = gl_FragCoord.xy * ratio, one = 1. / vec2(textureSize(sheet, 0)), q = .25 * ratio * one;
  o = (texture(sheet, at * one + q) + texture(sheet, at * one - q)
    + texture(sheet, at * one + vec2(q.x, -q.y)) + texture(sheet, at * one + vec2(-q.x, q.y))) * .25;
  if (textureLod(lines, at * one, 3.).rgb == vec3(0)) return;
  vec3 cover = vec3(0);
  int r = int(WIDEST * .5 * fine + ratio * .5 + .5);
  ivec2 c = ivec2(at);
  for (int y = -r; y <= r; y++) for (int x = -r; x <= r; x++) {
    vec3 w = texelFetch(lines, c + ivec2(x, y), 0).rgb * WIDEST * fine / ratio;
    float d = distance(at, vec2(c + ivec2(x, y)) + .5) / ratio;
    cover = max(cover, clamp(w * .5 + .5 - d, vec3(0), min(w, 1.)));
  }
  o = mix(o, vec4(paper, 1), cover.g);
  o = mix(o, vec4(ink, 1), cover.r);
  o = mix(o, vec4(signal, 1), cover.b);
}`];

// The canvas shows the average of the last frames. A grain finer than one step of grey keeps soft light from banding.
export const show = [page, head + `
uniform sampler2D mean;
out vec4 o;
void main() {
  o = texelFetch(mean, ivec2(gl_FragCoord), 0);
  o += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5) / 255. * o.a;
}`];

export const wire = [head + `
layout(location = 0) in vec3 a;
layout(location = 1) in vec3 b;
uniform vec2 size;    // of the sheet
uniform float px;     // sheet pixels in one css pixel
uniform float width;
out vec3 at;          // along, across, length: css pixels
out float deep;
void main() {
  vec4 p = project(a), q = project(b);
  vec2 s = p.xy * size * .5 / px, t = q.xy * size * .5 / px, way = t - s;
  float l = max(length(way), 1e-4), side = float(gl_VertexID & 1) * 2. - 1., end = float(gl_VertexID >> 1);
  way /= l;
  float room = width * .5 + 1.;
  vec2 corner = mix(s, t, end) + way * (end * 2. - 1.) * room + vec2(-way.y, way.x) * side * room;
  at = vec3(mix(-room, l + room, end), side * room, l);
  deep = mix(p.z, q.z, end);
  gl_Position = vec4(corner * px / size * 2., 0, 1);
}`, head + `
in vec3 at;
in float deep;
uniform sampler2D near;
uniform float px, width, dots;
uniform vec4 colour;
out vec4 o;
void main() {
  if (texelFetch(near, ivec2(gl_FragCoord), 0).r * 2. - 1. < deep - .002) discard;
  float along = dots > 0. ? at.x - dots * clamp(round(at.x / dots), 0., floor(at.z / dots)) : max(max(-at.x, at.x - at.z), 0.);
  o = colour * clamp((width * .5 - length(vec2(along, at.y))) * px + .5, 0., min(1., width * px));
}`];
