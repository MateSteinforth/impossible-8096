// WebGL P39 green phosphor CRT renderer for 384x176 PET 8096 display

const VERT_SRC = `
attribute vec2 aPos;
varying vec2 vUv;
void main() {
  vUv = aPos * 0.5 + 0.5;
  vUv.y = 1.0 - vUv.y;
  gl_Position = vec4(aPos, 0.0, 1.0);
}
`;

const FRAG_SRC = `
precision mediump float;
uniform sampler2D uTex;
uniform float uCrt;
uniform vec2 uSize;
varying vec2 vUv;

void main() {
  vec2 uv = vUv;
  if (uCrt > 0.5) {
    vec2 cc = uv - 0.5;
    float d2 = dot(cc, cc);
    uv = uv + cc * d2 * 0.12;
  }

  if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
    gl_FragColor = vec4(0.01, 0.02, 0.01, 1.0);
    return;
  }

  float px = texture2D(uTex, uv).r;

  // Subtle horizontal & vertical neighbor glow on CRT mode
  vec3 col;
  if (uCrt > 0.5) {
    vec2 tx = 1.0 / uSize;
    float g = (
      texture2D(uTex, uv + vec2(tx.x, 0.0)).r +
      texture2D(uTex, uv - vec2(tx.x, 0.0)).r +
      texture2D(uTex, uv + vec2(0.0, tx.y)).r +
      texture2D(uTex, uv - vec2(0.0, tx.y)).r
    ) * 0.25;

    float scan = 0.84 + 0.16 * sin(uv.y * uSize.y * 3.14159265 * 2.0);
    float vig = 1.0 - dot(uv - 0.5, uv - 0.5) * 0.45;

    float lum = (px * 0.95 + g * 0.22) * scan * vig;
    // P39 phosphor green
    col = vec3(lum * 0.18, lum * 1.0, lum * 0.42) + vec3(0.008, 0.025, 0.012);
  } else {
    col = vec3(px * 0.20, px * 1.0, px * 0.42) + vec3(0.01, 0.025, 0.012);
  }

  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
`;

export class CrtRenderer {
  constructor(canvas, width = 384, height = 176) {
    this.canvas = canvas;
    this.width = width;
    this.height = height;
    this.crtEnabled = true;

    const gl = canvas.getContext('webgl', { alpha: false, antialias: false, preserveDrawingBuffer: false });
    if (!gl) {
      this.ctx2d = canvas.getContext('2d');
      this.imgData = this.ctx2d.createImageData(width, height);
      canvas.width = width;
      canvas.height = height;
      return;
    }

    this.gl = gl;
    const vs = this.compile(gl.VERTEX_SHADER, VERT_SRC);
    const fs = this.compile(gl.FRAGMENT_SHADER, FRAG_SRC);
    const prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    gl.useProgram(prog);

    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'aPos');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

    this.tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.tex);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, width, height, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, null);

    this.uCrt = gl.getUniformLocation(prog, 'uCrt');
    this.uSize = gl.getUniformLocation(prog, 'uSize');
    gl.uniform2f(this.uSize, width, height);
  }

  compile(type, src) {
    const gl = this.gl;
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(s));
    }
    return s;
  }

  resize(cssWidth, cssHeight, dpr = window.devicePixelRatio || 1) {
    if (!this.gl) return;
    const w = Math.max(384, Math.round(cssWidth * dpr));
    const h = Math.max(176, Math.round(cssHeight * dpr));
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w;
      this.canvas.height = h;
    }
    this.gl.viewport(0, 0, this.canvas.width, this.canvas.height);
  }

  draw(pixels) {
    if (this.gl) {
      const gl = this.gl;
      gl.bindTexture(gl.TEXTURE_2D, this.tex);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, this.width, this.height, gl.LUMINANCE, gl.UNSIGNED_BYTE, pixels);
      gl.uniform1f(this.uCrt, this.crtEnabled ? 1.0 : 0.0);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    } else if (this.ctx2d) {
      const d = this.imgData.data;
      for (let i = 0; i < pixels.length; i++) {
        const v = pixels[i];
        const o = i * 4;
        d[o] = v ? 50 : 3;
        d[o + 1] = v ? 255 : 8;
        d[o + 2] = v ? 105 : 4;
        d[o + 3] = 255;
      }
      this.ctx2d.putImageData(this.imgData, 0, 0);
    }
  }
}
