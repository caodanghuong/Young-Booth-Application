/* YoungBooth — chỉnh màu ảnh bằng WebGL (spec mục 15) theo quy tắc chất lượng R7 (mục 16).
 *
 *   ảnh gốc → làm mịn da (mặt nạ khuôn mặt, lọc giữ cạnh) → khử nhiễu → Màu chuẩn của luồng
 *           → Bộ lọc khách chọn → Sáng/Ấm của khách → ảnh xuất
 *
 * R7: KHÔNG có bước làm mờ ảnh nào. Mịn da / khử nhiễu dùng lọc bilateral (giữ cạnh); điểm ảnh ngoài mặt nạ da
 * giữ nguyên 100%. Ảnh trung gian nằm ở texture float 16-bit (không vỡ dải màu), chỉ lượng tử 8-bit MỘT lần ở cuối.
 * Ảnh ra cùng kích thước điểm ảnh với ảnh vào (không thu nhỏ / phóng to). Mọi bán kính tính theo tỉ lệ cạnh ảnh
 * → bản xem trước (ảnh nhỏ) và bản in (ảnh gốc) ra cùng một kiểu màu.
 *
 * API (window.YBColor):
 *   KEYS, GROUPS            — 15 thanh
 *   process(src, look, faces) → canvas mới (hoặc chính src nếu không có gì để chỉnh / WebGL lỗi)
 *        look = { stages: [base, filter, guest], smooth: 0|1|2 }  (mỗi stage = { exposure: -100…100, … })
 *   preload()               — nạp sẵn MediaPipe Face Landmarker
 *   faces(src) → Promise<faces|null> · facesCached(src) → faces|null|undefined (undefined = chưa dò xong)
 */
(function () {
  'use strict';

  const GROUPS = [
    ['Ánh sáng', [['exposure', 'Phơi sáng', -100, 100], ['brilliance', 'Độ chói', -100, 100], ['highlights', 'Vùng sáng', -100, 100], ['shadows', 'Vùng tối', -100, 100], ['contrast', 'Tương phản', -100, 100], ['brightness', 'Độ sáng', -100, 100], ['blackPoint', 'Điểm đen', -100, 100]]],
    ['Màu', [['saturation', 'Độ bão hòa', -100, 100], ['vibrance', 'Độ tươi', -100, 100], ['warmth', 'Độ ấm', -100, 100], ['tint', 'Tông màu', -100, 100]]],
    ['Chi tiết', [['sharpness', 'Độ sắc nét', 0, 100], ['definition', 'Nét', 0, 100], ['noise', 'Khử nhiễu', 0, 100]]],
    ['Hiệu ứng', [['vignette', 'Viền', -100, 100]]],
  ];
  const KEYS = GROUPS.reduce((a, g) => a.concat(g[1].map((it) => it[0])), []);
  const TONE = ['exposure', 'brilliance', 'highlights', 'shadows', 'contrast', 'brightness', 'blackPoint', 'saturation', 'vibrance', 'warmth', 'tint'];
  const SMOOTH_AMT = [0, 0.35, 0.60];   // Tắt · Nhẹ · Vừa (spec 15.3) — phần còn lại là kết cấu da được giữ

  const VS = `#version 300 es
in vec2 aPos; out vec2 vUv;
void main() { vUv = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }`;

  // Chép (dùng để thu ảnh dẫn hướng độ sáng vùng — KHÔNG phải ảnh xuất).
  const FS_COPY = `#version 300 es
precision highp float;
in vec2 vUv; out vec4 o; uniform sampler2D uSrc;
void main() { o = texture(uSrc, vUv); }`;

  // Trung bình vùng (chỉ chạy trên ảnh dẫn hướng cỡ nhỏ, dùng cho Độ chói / Nét — ảnh xuất không đi qua đây).
  const FS_AVG = `#version 300 es
precision highp float;
in vec2 vUv; out vec4 o; uniform sampler2D uSrc; uniform vec2 uDir;
void main() {
  vec4 c = texture(uSrc, vUv) * 0.2270270270;
  c += (texture(uSrc, vUv + uDir * 1.3846153846) + texture(uSrc, vUv - uDir * 1.3846153846)) * 0.3162162162;
  c += (texture(uSrc, vUv + uDir * 3.2307692308) + texture(uSrc, vUv - uDir * 3.2307692308)) * 0.0702702703;
  o = c;
}`;

  // Lọc bilateral (giữ cạnh) 7×7: điểm lân cận chỉ được tính khi độ sáng gần bằng điểm giữa → cạnh (mắt, mi, tóc,
  // viền mặt) không bị kéo nhoè. uMask = mặt nạ khuôn mặt (đã khoét mắt, lông mày, môi) × độ "giống màu da" của điểm ảnh.
  const FS_BIL = `#version 300 es
precision highp float;
in vec2 vUv; out vec4 o;
uniform sampler2D uSrc, uMask;
uniform vec2 uPx; uniform float uStep, uSigma, uLuma, uChroma, uUseMask;
const vec3 W = vec3(0.299, 0.587, 0.114);
float skinLike(vec3 c) {
  float y = dot(c, W);
  float cb = 0.5 - 0.1687 * c.r - 0.3313 * c.g + 0.5 * c.b;
  float cr = 0.5 + 0.5 * c.r - 0.4187 * c.g - 0.0813 * c.b;
  float a = (cb - 0.408) / 0.102, b = (cr - 0.588) / 0.086;
  return clamp((1.0 - a * a - b * b) * 2.2, 0.0, 1.0) * smoothstep(0.0, 0.18, y);
}
void main() {
  vec4 s = texture(uSrc, vUv);
  float m = 1.0;
  if (uUseMask > 0.5) {
    m = texture(uMask, vUv).r * skinLike(s.rgb);
    if (m < 0.004) { o = s; return; }   // ngoài vùng da: giữ nguyên điểm ảnh
  }
  float y0 = dot(s.rgb, W), wsum = 0.0;
  vec3 acc = vec3(0.0);
  float k = 1.0 / (2.0 * uSigma * uSigma);
  for (int j = -3; j <= 3; j++) {
    for (int i = -3; i <= 3; i++) {
      vec2 d = vec2(float(i), float(j));
      vec3 c = texture(uSrc, vUv + d * uStep * uPx).rgb;
      float dy = dot(c, W) - y0;
      float w = exp(-dot(d, d) / 9.0 - dy * dy * k);
      acc += c * w; wsum += w;
    }
  }
  vec3 b = acc / wsum;
  float yb = dot(b, W);
  // tách độ sáng / màu: mịn da trộn cả hai; khử nhiễu trộn mạnh ở màu, rất nhẹ ở độ sáng
  vec3 outc = s.rgb + vec3(yb - y0) * (uLuma * m) + ((b - vec3(yb)) - (s.rgb - vec3(y0))) * (uChroma * m);
  o = vec4(outc, s.a);
}`;

  // Bước màu: làm nét (có chặn viền sáng) → 3 lớp chỉnh tông (Màu chuẩn → Bộ lọc → Sáng/Ấm của khách) → viền.
  // Mỗi phép chỉnh bỏ qua khi thanh = 0 → ảnh không chỉnh thì điểm ảnh y nguyên.
  const FS_GRADE = `#version 300 es
precision highp float;
in vec2 vUv; out vec4 o;
uniform sampler2D uImg, uLowS, uLowL;
uniform vec2 uPx;
uniform float uSharp, uSharpStep, uDef, uVig;
uniform float uP[33];
const vec3 W = vec3(0.299, 0.587, 0.114);
float skinHueKeep(vec3 c) {   // 1 = không phải tông da · 0.35 = tông da (hue 10–50°) → Độ tươi không làm da đỏ/cam
  float mx = max(c.r, max(c.g, c.b)), mn = min(c.r, min(c.g, c.b)), d = mx - mn;
  if (d < 0.0001) return 1.0;
  float h = mx == c.r ? mod((c.g - c.b) / d, 6.0) : (mx == c.g ? (c.b - c.r) / d + 2.0 : (c.r - c.g) / d + 4.0);
  h *= 60.0;
  return 1.0 - 0.65 * smoothstep(0.0, 10.0, h) * (1.0 - smoothstep(50.0, 62.0, h));
}
vec3 grade(vec3 c, int k, float L) {
  float ex = uP[k], br = uP[k + 1], hi = uP[k + 2], sh = uP[k + 3], co = uP[k + 4], bt = uP[k + 5], bp = uP[k + 6],
        sa = uP[k + 7], vi = uP[k + 8], wa = uP[k + 9], ti = uP[k + 10];
  float y;
  if (ex != 0.0) c = pow(pow(max(c, 0.0), vec3(2.2)) * exp2(ex), vec3(1.0 / 2.2));          // phơi sáng: ±1 stop, tuyến tính
  if (br != 0.0) c = pow(max(c, 0.0), vec3(exp2(br * 1.2 * (L - 0.5))));                      // độ chói: nâng vùng tối, nén vùng sáng
  if (hi != 0.0) { y = dot(c, W); float w = smoothstep(0.5, 1.0, y); c = hi > 0.0 ? c + (1.0 - c) * (hi * w * 0.5) : c * (1.0 + hi * w * 0.35); }
  if (sh != 0.0) { y = dot(c, W); float w = 1.0 - smoothstep(0.0, 0.5, y); c = pow(max(c, 0.0), vec3(1.0 - 0.4 * sh * w)); }
  if (co != 0.0) { c = clamp(c, 0.0, 1.0); c = co > 0.0 ? mix(c, c * c * (3.0 - 2.0 * c), co * 0.8) : mix(c, vec3(0.5), -co * 0.5); }
  if (bt != 0.0) c = pow(max(c, 0.0), vec3(exp2(-bt * 0.8)));                                 // độ sáng: dịch trung tông, giữ đen/trắng
  if (bp != 0.0) c = bp > 0.0 ? c * (1.0 - 0.15 * bp) + 0.15 * bp : max(c + 0.12 * bp, 0.0) / (1.0 + 0.12 * bp);
  if (sa != 0.0) { y = dot(c, W); c = mix(vec3(y), c, 1.0 + sa); }
  if (vi != 0.0) {
    y = dot(c, W);
    float s = max(c.r, max(c.g, c.b)) - min(c.r, min(c.g, c.b));
    c = mix(vec3(y), c, 1.0 + (vi > 0.0 ? vi * (1.0 - s) * skinHueKeep(c) : vi * 0.7));
  }
  if (wa != 0.0) { y = dot(c, W); c.r *= 1.0 + 0.16 * wa; c.b *= 1.0 - 0.16 * wa; c *= y / max(dot(c, W), 0.0001); }
  if (ti != 0.0) { y = dot(c, W); c.g *= 1.0 - 0.14 * ti; c.r *= 1.0 + 0.04 * ti; c.b *= 1.0 + 0.04 * ti; c *= y / max(dot(c, W), 0.0001); }
  return c;
}
void main() {
  vec3 c = texture(uImg, vUv).rgb;
  if (uSharp > 0.0) {   // unsharp bán kính nhỏ; kết quả bị chặn trong khoảng sáng/tối của 4 điểm kề → không có viền sáng
    vec2 d = uPx * uSharpStep;
    vec3 n = texture(uImg, vUv + vec2(0.0, d.y)).rgb, s = texture(uImg, vUv - vec2(0.0, d.y)).rgb,
         e = texture(uImg, vUv + vec2(d.x, 0.0)).rgb, w = texture(uImg, vUv - vec2(d.x, 0.0)).rgb;
    vec3 avg = (c * 4.0 + n + s + e + w) / 8.0;
    vec3 mn = min(c, min(min(n, s), min(e, w))), mx = max(c, max(max(n, s), max(e, w)));
    c = clamp(c + (c - avg) * uSharp, mn - 0.02, mx + 0.02);
  }
  if (uDef > 0.0) {     // nét (tương phản cục bộ): chênh lệch với trung bình vùng, có chặn biên độ → không viền sáng
    vec3 d = clamp(c - texture(uLowS, vUv).rgb, -0.15, 0.15);
    c += d * uDef;
  }
  float L = dot(texture(uLowL, vUv).rgb, W);
  c = grade(c, 0, L); c = grade(c, 11, L); c = grade(c, 22, L);
  if (uVig != 0.0) {
    float w = smoothstep(0.45, 1.0, length((vUv - 0.5) * 2.0) / 1.41421356);
    c = uVig > 0.0 ? c * (1.0 - 0.6 * uVig * w) : c + (1.0 - c) * (-uVig * 0.5 * w);
  }
  o = vec4(clamp(c, 0.0, 1.0), 1.0);
}`;

  let G = null;   // { canvas, gl, progs, vao, float, maxTex }
  function init() {
    if (G) return G;
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, premultipliedAlpha: false, preserveDrawingBuffer: true });
    if (!gl) throw new Error('máy không có WebGL2');
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); G = null; });
    const sh = (type, src) => {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('shader: ' + gl.getShaderInfoLog(s));
      return s;
    };
    const vs = sh(gl.VERTEX_SHADER, VS);
    const prog = (fs) => {
      const p = gl.createProgram(); gl.attachShader(p, vs); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs));
      gl.bindAttribLocation(p, 0, 'aPos'); gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('program: ' + gl.getProgramInfoLog(p));
      const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
      for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i), name = a.name.replace(/\[0\]$/, ''); u[name] = gl.getUniformLocation(p, name); }
      return { p, u };
    };
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    G = {
      canvas, gl, vao,
      float: !!gl.getExtension('EXT_color_buffer_float'),   // texture trung gian 16-bit float (không vỡ dải màu)
      maxTex: gl.getParameter(gl.MAX_TEXTURE_SIZE),
      progs: { copy: prog(FS_COPY), avg: prog(FS_AVG), bil: prog(FS_BIL), grade: prog(FS_GRADE) },
    };
    return G;
  }

  const num = (o, k) => { const v = o ? +o[k] : 0; return isFinite(v) ? v : 0; };
  const clampN = (v, a, b) => Math.max(a, Math.min(b, v));

  // Gom thông số của 3 lớp chỉnh; trả null nếu không có gì để làm (ảnh giữ nguyên, không đụng tới điểm ảnh nào).
  function plan(look) {
    const st = (look && look.stages) || [];
    const P = new Float32Array(33);
    let tone = false;
    for (let s = 0; s < 3; s++) TONE.forEach((k, i) => { const v = clampN(num(st[s], k), -100, 100) / 100; P[s * 11 + i] = v; if (v) tone = true; });
    const sum = (k, lo) => clampN(st.reduce((a, o) => a + num(o, k), 0), lo, 100) / 100;
    const sharp = sum('sharpness', 0), def = sum('definition', 0), noise = sum('noise', 0), vig = sum('vignette', -100);
    // mức mịn da 0…2 (số lẻ được: thanh của khách kéo liên tục) → nội suy giữa Tắt · Nhẹ · Vừa
    const sl = clampN(+((look && look.smooth) || 0) || 0, 0, 2), si = Math.min(1, Math.floor(sl));
    const smooth = SMOOTH_AMT[si] + (SMOOTH_AMT[si + 1] - SMOOTH_AMT[si]) * (sl - si);
    const brill = P[1] || P[12] || P[23];
    if (!tone && !sharp && !def && !noise && !vig && !smooth) return null;
    return { P, sharp, def, noise, vig, smooth, needLow: !!(def || brill) };
  }
  const isIdentity = (look) => !plan(look);

  function process(src, look, faces) {
    const pl = plan(look);
    if (!pl || !src || !src.width || !src.height) return src;
    const mask = pl.smooth ? faceMask(faces, src.width, src.height) : null;
    if (!mask) pl.smooth = 0;   // không dò được khuôn mặt → KHÔNG làm mịn (không bao giờ thay bằng làm mờ)
    if (!plan({ stages: look.stages, smooth: 0 }) && !pl.smooth) return src;
    let g;
    try { g = init(); } catch (e) { console.warn('[màu ảnh]', e.message); return src; }
    const gl = g.gl, w = src.width, h = src.height;
    if (Math.max(w, h) > g.maxTex) { console.warn('[màu ảnh] ảnh lớn hơn giới hạn GPU', w, h, g.maxTex); return src; }
    const trash = { tex: [], fbo: [] };
    try {
      if (g.canvas.width !== w || g.canvas.height !== h) { g.canvas.width = w; g.canvas.height = h; }
      gl.bindVertexArray(g.vao);
      gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);

      const upload = (el, mip) => {
        const t = gl.createTexture(); trash.tex.push(t);
        gl.bindTexture(gl.TEXTURE_2D, t);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, el);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        if (mip) gl.generateMipmap(gl.TEXTURE_2D);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
        return t;
      };
      const target = (tw, th) => {
        const t = gl.createTexture(); trash.tex.push(t);
        gl.bindTexture(gl.TEXTURE_2D, t);
        if (g.float) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, tw, th, 0, gl.RGBA, gl.HALF_FLOAT, null);
        else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, tw, th, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        const f = gl.createFramebuffer(); trash.fbo.push(f);
        gl.bindFramebuffer(gl.FRAMEBUFFER, f);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
        if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('framebuffer không dùng được');
        return { t, f, w: tw, h: th };
      };
      const bind = (unit, tex, loc) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(loc, unit); };
      const draw = (dst) => {
        gl.bindFramebuffer(gl.FRAMEBUFFER, dst ? dst.f : null);
        gl.viewport(0, 0, dst ? dst.w : w, dst ? dst.h : h);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      };

      const srcTex = upload(src, pl.needLow);
      let img = srcTex;

      // --- ảnh dẫn hướng độ sáng vùng (nhỏ) cho Nét / Độ chói ---
      let lowS = srcTex, lowL = srcTex;
      if (pl.needLow) {
        const mk = (from, long) => {
          const k = long / Math.max(w, h), tw = Math.max(8, Math.round(w * k)), th = Math.max(8, Math.round(h * k));
          const a = target(tw, th), b = target(tw, th);
          gl.useProgram(g.progs.copy.p); bind(0, from, g.progs.copy.u.uSrc); draw(a);
          gl.useProgram(g.progs.avg.p);
          for (let it = 0; it < 2; it++) {
            bind(0, a.t, g.progs.avg.u.uSrc); gl.uniform2f(g.progs.avg.u.uDir, 1 / tw, 0); draw(b);
            bind(0, b.t, g.progs.avg.u.uSrc); gl.uniform2f(g.progs.avg.u.uDir, 0, 1 / th); draw(a);
          }
          return a.t;
        };
        lowS = mk(srcTex, 384);   // bán kính ≈ 1% cạnh dài  → thanh Nét
        lowL = mk(lowS, 96);      // bán kính ≈ 4% cạnh dài  → thanh Độ chói
        gl.bindTexture(gl.TEXTURE_2D, srcTex);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      }

      // --- lọc giữ cạnh: mịn da (trên mặt nạ) rồi khử nhiễu (toàn ảnh, chủ yếu kênh màu) ---
      const bil = (from, o) => {
        const dst = target(w, h), P = g.progs.bil;
        gl.useProgram(P.p);
        bind(0, from, P.u.uSrc);
        bind(1, o.mask || from, P.u.uMask);
        gl.uniform2f(P.u.uPx, 1 / w, 1 / h);
        gl.uniform1f(P.u.uStep, o.step); gl.uniform1f(P.u.uSigma, o.sigma);
        gl.uniform1f(P.u.uLuma, o.luma); gl.uniform1f(P.u.uChroma, o.chroma);
        gl.uniform1f(P.u.uUseMask, o.mask ? 1 : 0);
        draw(dst);
        return dst.t;
      };
      if (pl.smooth) {
        const r = Math.max(2, Math.min(w, h) * 0.006);   // cỡ lỗ chân lông / mụn nhỏ
        img = bil(img, { mask: upload(mask, false), step: r / 3, sigma: 0.05, luma: pl.smooth, chroma: pl.smooth });
      }
      if (pl.noise) {
        img = bil(img, { step: Math.max(1, Math.max(w, h) / 2400), sigma: 0.07, luma: 0.2 * pl.noise, chroma: 0.9 * pl.noise });
      }

      // --- bước màu → canvas ---
      const P = g.progs.grade;
      gl.useProgram(P.p);
      bind(0, img, P.u.uImg); bind(1, lowS, P.u.uLowS); bind(2, lowL, P.u.uLowL);
      gl.uniform2f(P.u.uPx, 1 / w, 1 / h);
      gl.uniform1f(P.u.uSharp, pl.sharp * 1.5);
      gl.uniform1f(P.u.uSharpStep, Math.max(1, Math.max(w, h) / 2400));
      gl.uniform1f(P.u.uDef, pl.def * 0.6);
      gl.uniform1f(P.u.uVig, pl.vig);
      gl.uniform1fv(P.u.uP, pl.P);
      draw(null);

      const out = document.createElement('canvas');
      out.width = w; out.height = h;
      out.getContext('2d').drawImage(g.canvas, 0, 0);
      return out;
    } catch (e) {
      console.warn('[màu ảnh] lỗi xử lý → dùng ảnh gốc:', e.message);
      return src;
    } finally {
      trash.fbo.forEach((f) => gl.deleteFramebuffer(f));
      trash.tex.forEach((t) => gl.deleteTexture(t));
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    }
  }

  /* ---------------- khuôn mặt (MediaPipe Face Landmarker, chạy trên máy) ---------------- */
  // Thứ tự điểm mốc (468 điểm) của từng vùng.
  const OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109];
  const CUT = [   // vùng KHÔNG làm mịn: [điểm, độ nới viền theo bề ngang mặt]
    [[263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466], 0.035],   // mắt trái + mi
    [[33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246], 0.035],       // mắt phải + mi
    [[276, 283, 282, 295, 285, 336, 296, 334, 293, 300], 0.03],                                   // lông mày trái
    [[46, 53, 52, 65, 55, 107, 66, 105, 63, 70], 0.03],                                           // lông mày phải
    [[61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185], 0.025],   // môi
  ];
  let _lm = null;
  function preload() {
    if (_lm) return _lm;
    _lm = (async () => {
      const base = new URL('vendor/mediapipe/', document.baseURI).href;
      const mod = await import(base + 'vision_bundle.mjs');
      const fileset = await mod.FilesetResolver.forVisionTasks(base + 'wasm');
      return mod.FaceLandmarker.createFromOptions(fileset, {
        baseOptions: { modelAssetPath: base + 'face_landmarker.task', delegate: 'CPU' },
        runningMode: 'IMAGE', numFaces: 10, minFaceDetectionConfidence: 0.4, minFacePresenceConfidence: 0.4,
      });
    })().catch((e) => { console.warn('[mịn da] không nạp được bộ dò khuôn mặt:', e && e.message); return null; });
    return _lm;
  }
  const _facesP = new WeakMap(), _facesV = new WeakMap(), _maskOf = new WeakMap();
  function faces(src) {
    if (!src) return Promise.resolve(null);
    let p = _facesP.get(src);
    if (!p) {
      p = (async () => {
        let out = null;
        try {
          const lm = await preload();
          if (lm) {
            // Chỉ để DÒ điểm mốc: bản sao nhỏ ≤ 1280px (ảnh gốc không bị đụng tới).
            const k = Math.min(1, 1280 / Math.max(src.width, src.height));
            const c = document.createElement('canvas');
            c.width = Math.max(1, Math.round(src.width * k)); c.height = Math.max(1, Math.round(src.height * k));
            c.getContext('2d').drawImage(src, 0, 0, c.width, c.height);
            const r = lm.detect(c);
            const list = (r && r.faceLandmarks) || [];
            out = list.length ? list.map((f) => f.map((p2) => ({ x: p2.x, y: p2.y }))) : null;
          }
        } catch (e) { console.warn('[mịn da] dò khuôn mặt lỗi:', e && e.message); }
        _facesV.set(src, out);
        return out;
      })();
      _facesP.set(src, p);
    }
    return p;
  }
  const facesCached = (src) => (src && _facesV.has(src) ? _facesV.get(src) : undefined);

  // Mặt nạ da (kênh đỏ): trong viền mặt = sáng, mắt / lông mày / môi = đen. Mép mặt nạ chuyển dần (không lộ ranh giới).
  function faceMask(list, w, h) {
    if (!list || !list.length) return null;
    let m = _maskOf.get(list);
    if (m) return m;
    const k = 768 / Math.max(w, h), mw = Math.max(8, Math.round(w * k)), mh = Math.max(8, Math.round(h * k));
    m = document.createElement('canvas'); m.width = mw; m.height = mh;
    const g = m.getContext('2d');
    g.fillStyle = '#000'; g.fillRect(0, 0, mw, mh);
    const path = (f, idx, cx, cy, s) => {
      g.beginPath();
      idx.forEach((i, n) => { const p = f[i]; if (!p) return; const x = (cx + (p.x - cx) * s) * mw, y = (cy + (p.y - cy) * s) * mh; if (n) g.lineTo(x, y); else g.moveTo(x, y); });
      g.closePath();
    };
    list.forEach((f) => {
      let cx = 0, cy = 0, x0 = 1, x1 = 0;
      OVAL.forEach((i) => { const p = f[i] || { x: 0, y: 0 }; cx += p.x; cy += p.y; x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); });
      cx /= OVAL.length; cy /= OVAL.length;
      const fw = Math.max(0.001, x1 - x0) * mw;   // bề ngang mặt (px mặt nạ)
      // viền mặt: co dần vào trong 6 nấc, mỗi nấc sáng thêm → mép mềm, viền mặt / tóc mai không bị đụng
      g.globalCompositeOperation = 'lighter';
      g.fillStyle = 'rgb(43,43,43)';
      for (let t = 0; t < 6; t++) { path(f, OVAL, cx, cy, 0.97 - t * 0.022); g.fill(); }
      g.globalCompositeOperation = 'source-over';
      g.fillStyle = '#000'; g.strokeStyle = '#000'; g.lineJoin = 'round';
      CUT.forEach(([idx, grow]) => { path(f, idx, 0, 0, 1); g.lineWidth = Math.max(1, fw * grow * 2); g.fill(); g.stroke(); });
    });
    _maskOf.set(list, m);
    return m;
  }

  window.YBColor = { GROUPS, KEYS, SMOOTH_AMT, process, isIdentity, preload, faces, facesCached, faceMask };
})();
