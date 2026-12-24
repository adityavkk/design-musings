// Runs the shaders: one context, one sheet that is larger than the canvas, one frame at a time.
import * as shaders from './shaders.js';
import { seen, bedLines, UP } from './scene.js';

const ROOM = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];

// Across, up and ahead on the six sides of a cube map.
const SIDES = [
  [0, 0, -1, 0, -1, 0, 1, 0, 0], [0, 0, 1, 0, -1, 0, -1, 0, 0], [1, 0, 0, 0, 0, 1, 0, 1, 0],
  [1, 0, 0, 0, 0, -1, 0, -1, 0], [1, 0, 0, 0, -1, 0, 0, 0, 1], [-1, 0, 0, 0, -1, 0, 0, 0, -1]];

export class Engraver {
  constructor(canvas) {
    const gl = this.gl = canvas.getContext('webgl2', { antialias: false, depth: false });
    if (!gl) throw new Error('this browser has no WebGL2');
    if (!gl.getExtension('EXT_color_buffer_float')) gl.getExtension('EXT_color_buffer_half_float');
    this.canvas = canvas;
    this.glance = program(gl, shaders.glance);
    this.marks = program(gl, shaders.marks);
    this.cutMarks = program(gl, shaders.marks, 'CUT');
    this.shade = program(gl, shaders.shade);
    this.compose = program(gl, shaders.compose);
    this.wire = program(gl, shaders.wire);
    this.show = program(gl, shaders.show);
    this.blank = gl.createVertexArray();
    this.wires = gl.createVertexArray();
    this.wireData = gl.createBuffer();
    gl.bindVertexArray(this.wires);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.wireData);
    for (const i of [0, 1]) {
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 24, 12 * i);
      gl.vertexAttribDivisor(i, 1);
    }
    this.copies = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.copies);
    nearest(gl);
    this.walls = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_CUBE_MAP, this.walls);
    gl.texStorage2D(gl.TEXTURE_CUBE_MAP, 1, gl.RG16F, 512, 512);
    this.sides = SIDES.map((_, i) => {
      const f = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_CUBE_MAP_POSITIVE_X + i, this.walls, 0);
      return f;
    });
  }

  // Puts an object's triangles on the graphics card.
  hold(object) {
    const { gl } = this, { bytes } = object, points = gl.createBuffer(), corners = gl.createBuffer();
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ARRAY_BUFFER, points);
    gl.bufferData(gl.ARRAY_BUFFER, bytes, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, corners);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, bytes, gl.STATIC_DRAW);
    const arrays = object.parts.map(p => {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, corners);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.SHORT, false, 12, p.at[0]);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1, 3, gl.BYTE, true, 12, p.at[0] + 8);
      gl.enableVertexAttribArray(2);
      gl.vertexAttribIPointer(2, 1, gl.SHORT, 12, p.at[0] + 6);
      return vao;
    });
    return { points, corners, arrays };
  }
  drop({ points, corners, arrays }) {
    const { gl } = this;
    gl.deleteBuffer(points);
    gl.deleteBuffer(corners);
    for (const a of arrays) gl.deleteVertexArray(a);
  }

  // width and height in css pixels, px canvas pixels and fine sheet pixels per css pixel
  resize(width, height, px, fine) {
    const { gl, canvas } = this, w = Math.round(width * px), h = Math.round(height * px);
    const W = Math.round(width * fine), H = Math.round(height * fine);
    if (this.size?.join() === [w, h, W, H].join()) return;
    // A finer or coarser sheet changes nothing on the canvas: the picture so far stays.
    const kept = this.size?.[0] === w && this.size[1] === h && this.textures.pop();
    this.size = [w, h, W, H];
    if (!kept) {
      canvas.width = w;
      canvas.height = h;
    }
    for (const t of this.textures ?? []) gl.deleteTexture(t);
    for (const f of this.frames ?? []) gl.deleteFramebuffer(f);
    const texture = (format, levels = 1, wide = W, high = H) => {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texStorage2D(gl.TEXTURE_2D, levels, format, 8 * Math.ceil(wide / 8), 8 * Math.ceil(high / 8));
      nearest(gl);
      return t;
    };
    const frame = (depth, ...colours) => {
      const f = gl.createFramebuffer(), spots = colours.map((_, i) => gl.COLOR_ATTACHMENT0 + i);
      gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      colours.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, spots[i], gl.TEXTURE_2D, t, 0));
      if (depth) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, depth, 0);
      gl.drawBuffers(spots.length ? spots : [gl.NONE]);
      return f;
    };
    // Whole blocks of 8, so that the coarser copies of the edges lie exactly over the fine one.
    const mark = texture(gl.RG32UI), near = texture(gl.DEPTH_COMPONENT24), far = texture(gl.DEPTH_COMPONENT24);
    const sheet = texture(gl.RGBA8), lines = texture(gl.RGBA8, 4);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_NEAREST);
    gl.bindTexture(gl.TEXTURE_2D, sheet);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    const mean = kept || texture(gl.RGBA16F, 1, w, h);
    this.textures = [mark, near, far, sheet, lines, mean];
    this.frames = [frame(near, mark), frame(far), frame(null, sheet, lines), frame(null, sheet), frame(null, mean)];
  }

  // Looks around from the flame, but only when a part has moved.
  #look(object, held, flame) {
    const { gl } = this, key = [object.info.key, ...object.copies.flatMap(c => [...c.at, ...c.turn])].join();
    if (this.looked === key) return;
    this.looked = key;
    gl.viewport(0, 0, 512, 512);
    gl.disable(gl.DEPTH_TEST);
    gl.enable(gl.CULL_FACE);
    gl.cullFace(gl.BACK);
    gl.enable(gl.BLEND);
    gl.blendEquation(gl.MIN);
    this.glance.use({});
    SIDES.forEach((facing, i) => {
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.sides[i]);
      gl.clearBufferfv(gl.COLOR, 0, [1e3, 1e3, 0, 0]);
      this.glance.set({ facing });
      for (const c of object.copies) {
        this.glance.set({ pose: seen(c, ROOM, flame).matrix, black: c.part.black });
        this.#part(object, held, c.part);
      }
    });
    gl.blendEquation(gl.FUNC_ADD);
  }
  #part(object, held, part) {
    const { gl } = this;
    gl.bindVertexArray(held.arrays[object.parts.indexOf(part)]);
    gl.drawElements(gl.TRIANGLES, 3 * part.triangles, part.index === 2 ? gl.UNSIGNED_SHORT : gl.UNSIGNED_INT, part.at[1]);
  }

  // Which copy lies under a point, in css pixels from the left and from the bottom: its number, or 0.
  // The graphics card answers a moment later, so the page does not have to wait for it.
  async pick(x, y) {
    const { gl } = this, k = this.size[2] / this.canvas.clientWidth, buffer = gl.createBuffer(), answer = new Uint32Array(4);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.frames[0]);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, buffer);
    gl.bufferData(gl.PIXEL_PACK_BUFFER, 16, gl.STREAM_READ);
    gl.readPixels(x * k, y * k, 1, 1, gl.RGBA_INTEGER, gl.UNSIGNED_INT, 0);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    const fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
    while (gl.clientWaitSync(fence, 0, 0) === gl.TIMEOUT_EXPIRED) await new Promise(requestAnimationFrame);
    gl.deleteSync(fence);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, buffer);
    gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, answer);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    gl.deleteBuffer(buffer);
    return answer[0] >>> 24;
  }

  draw(object, held, s) {
    const { gl } = this, [w, h, W, H] = this.size, [mark, near, far, sheet, lines, mean] = this.textures;
    const fine = W / s.width, px = w / s.width, print = s.print > 0;
    const lens = [2 * s.scale / s.width, 2 * s.scale / s.height, s.reach];
    const shift = [2 * s.pan[0] / s.width + 2 * s.nudge[0] / W, 2 * s.pan[1] / s.height + 2 * s.nudge[1] / H];
    const poses = object.copies.map(c => seen(c, s.view, [0, s.middle, 0]));

    const data = new Float32Array(8 * (object.copies.length + 1));
    object.copies.forEach((c, i) => data.set([...poses[i].up, c.part.black, c.part.scatter ?? 0, s.part === c.part.name], 8 * (i + 1)));
    gl.bindTexture(gl.TEXTURE_2D, this.copies);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, 2, data.length / 8, 0, gl.RGBA, gl.FLOAT, data);

    const parts = () => {
      const p = print ? this.cutMarks : this.marks;
      p.use({ lens, shift, cut: s.cut });
      object.copies.forEach((c, i) => {
        p.set({ pose: poses[i].matrix, id: c.id });
        this.#part(object, held, c.part);
      });
    };
    if (s.light > 0) this.#look(object, held, object.info.flame);
    gl.viewport(0, 0, W, H);
    gl.disable(gl.BLEND);
    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.frames[0]);
    gl.clearBufferuiv(gl.COLOR, 0, [0, 0, 0, 0]);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    if (print) gl.disable(gl.CULL_FACE); else gl.enable(gl.CULL_FACE);
    gl.cullFace(gl.BACK);
    parts();
    if (s.light > 0) { // the far side of the walls, to know how thick they are
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.frames[1]);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.CULL_FACE);
      gl.cullFace(gl.FRONT);
      parts();
    }
    gl.disable(gl.CULL_FACE);
    gl.disable(gl.DEPTH_TEST);

    gl.bindVertexArray(this.blank);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.frames[2]);
    const { paper, ink, lamp, signal, dusk } = s.inks, room = dusk * s.light;
    this.shade.use({
      lens, shift, size: [W, H], fine, layer: s.layer, cut: s.cut, print: s.print, reach: s.walls, grain: s.grain,
      flame: [...s.flame, s.light], stem: object.info.stem ?? UP, view: s.view.flat(), paper, ink, lamp, dusk,
      marks: mark, near, far, copies: this.copies, walls: this.walls,
    });
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.bindTexture(gl.TEXTURE_2D, lines);
    gl.generateMipmap(gl.TEXTURE_2D);

    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.frames[3]);
    const wires = (list, width, dots, alpha) => {
      if (!list.length || alpha <= 0) return;
      const flat = list.flatMap(l => [0, 3].flatMap(i => s.view.map((r, k) => r[0] * l[i] + r[1] * l[i + 1] + r[2] * l[i + 2] - (k === 1 ? s.middle : 0))));
      gl.bindVertexArray(this.wires);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.wireData);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(flat), gl.STREAM_DRAW);
      this.wire.use({ lens, shift, size: [W, H], px: fine, width, dots, near, colour: [...ink.map(v => v * alpha), alpha] });
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, list.length);
    };
    wires(s.rails, 1.1, 4, s.apart);
    if (print) wires(bedLines(object.bed), 0.8, 0, 0.8 * s.print);

    gl.bindVertexArray(this.blank);
    gl.viewport(0, 0, w, h);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.frames[4]);
    if (s.linger) { // the last pictures fade a little, and whatever is brighter stays
      gl.blendColor(0, 0, 0, s.linger);
      gl.blendFunc(gl.ZERO, gl.CONSTANT_ALPHA);
      this.show.use({ mean: sheet });
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.blendEquation(gl.MAX);
    } else {
      gl.blendColor(0, 0, 0, s.weight);
      gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE_MINUS_CONSTANT_ALPHA);
    }
    const edge = ink.map((v, i) => v + (paper[i] - v) * 0.55 * room); // with the room dark, the ink steps back
    this.compose.use({ fine, ratio: fine / px, paper: paper.map(v => v * (1 - 0.5 * room)), ink: edge, signal, sheet, lines });
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.blendEquation(gl.FUNC_ADD);
    gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    this.show.use({ mean });
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}

function nearest(gl) {
  for (const k of ['MIN', 'MAG']) gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_${k}_FILTER`], gl.NEAREST);
  for (const k of ['S', 'T']) gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_WRAP_${k}`], gl.CLAMP_TO_EDGE);
}

function program(gl, sources, flag) {
  const p = gl.createProgram();
  [gl.VERTEX_SHADER, gl.FRAGMENT_SHADER].forEach((kind, i) => {
    const s = gl.createShader(kind);
    gl.shaderSource(s, flag ? sources[i].replace('\n', `\n#define ${flag}\n`) : sources[i]);
    gl.compileShader(s);
    gl.attachShader(p, s);
  });
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) {
    throw new Error(gl.getProgramInfoLog(p) + gl.getAttachedShaders(p).map(s => gl.getShaderInfoLog(s)).join(''));
  }
  const spots = {};
  for (let i = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) - 1; i >= 0; i--) {
    const { name, type } = gl.getActiveUniform(p, i);
    spots[name] = { at: gl.getUniformLocation(p, name), type };
  }
  const set = values => {
    let unit = 0;
    for (const name in values) {
      const spot = spots[name], v = values[name];
      if (!spot) continue;
      if (v instanceof WebGLTexture) {
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(spot.type === gl.SAMPLER_CUBE ? gl.TEXTURE_CUBE_MAP : gl.TEXTURE_2D, v);
        gl.uniform1i(spot.at, unit++);
      } else if (spot.type === gl.FLOAT_MAT4) gl.uniformMatrix4fv(spot.at, false, v);
      else if (spot.type === gl.FLOAT_MAT3) gl.uniformMatrix3fv(spot.at, false, v);
      else if (spot.type === gl.UNSIGNED_INT) gl.uniform1ui(spot.at, v);
      else if (Array.isArray(v)) gl[`uniform${v.length}fv`](spot.at, v);
      else gl.uniform1f(spot.at, v);
    }
    gl.activeTexture(gl.TEXTURE0);
  };
  return { set, use(values) { gl.useProgram(p); set(values); } };
}
