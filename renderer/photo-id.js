/* ================= Ảnh thẻ (luồng PhotoID) — tách nền + bố cục in =================
   - Tách người khỏi nền bằng MediaPipe Image Segmenter (model selfie_multiclass_256x256, chạy trên máy, không cần mạng),
     rồi đặt lên nền màu trơn (trắng / xanh).
   - Bố cục in: 4 ảnh 4 × 6 cm (2 cột × 2 hàng) trên tờ 4 × 6 inch DỌC, đúng kích thước thật theo dpi của máy in,
     có dấu cắt ở góc mỗi ảnh + 1 dòng chữ nhỏ dưới cùng.
   window.YBPhotoId = { preload, replaceBg, layout, drawMarks } */
(function () {
  'use strict';

  /* ---------------- tách nền ---------------- */
  let _seg = null;
  function preload() {
    if (_seg) return _seg;
    _seg = (async () => {
      const base = new URL('vendor/mediapipe/', document.baseURI).href;
      const mod = await import(base + 'vision_bundle.mjs');
      const fileset = await mod.FilesetResolver.forVisionTasks(base + 'wasm');
      return mod.ImageSegmenter.createFromOptions(fileset, {
        baseOptions: { modelAssetPath: base + 'selfie_multiclass_256x256.tflite', delegate: 'CPU' },
        runningMode: 'IMAGE', outputConfidenceMasks: true, outputCategoryMask: false,
      });
    })().catch((e) => { console.warn('[ảnh thẻ] không nạp được bộ tách nền:', e && e.message); _seg = null; return null; });
    return _seg;
  }

  const SEG_DIM = 768;   // cạnh dài ảnh đưa vào bộ tách (model chạy ở 256×256; lớn hơn chỉ tốn thời gian)
  const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
  function scaled(src, maxDim) {
    const k = Math.min(1, maxDim / Math.max(src.width, src.height));
    if (k >= 1) return src;
    // thu nhỏ từng nấc ½ cho mịn
    let cur = src, w = src.width, h = src.height;
    const tw = Math.round(src.width * k), th = Math.round(src.height * k);
    while (w / 2 >= tw && h / 2 >= th) {
      const c = canvas(w / 2, h / 2), g = c.getContext('2d');
      g.imageSmoothingQuality = 'high'; g.drawImage(cur, 0, 0, c.width, c.height);
      cur = c; w = c.width; h = c.height;
    }
    const out = canvas(tw, th), g = out.getContext('2d');
    g.imageSmoothingQuality = 'high'; g.drawImage(cur, 0, 0, tw, th);
    return out;
  }

  // Mặt nạ người (kênh alpha) ở cỡ ảnh dò. Lớp 0 của model = nền → alpha = 1 − độ tin cậy nền,
  // rồi kéo gắt mép (0.25…0.75 → 0…1) cho viền gọn, không lem quầng nền cũ.
  async function personMask(src) {
    const seg = await preload();
    if (!seg) return null;
    const small = scaled(src, SEG_DIM);
    const r = seg.segment(small);
    try {
      const m = r && r.confidenceMasks && r.confidenceMasks[0];
      if (!m) return null;
      const w = m.width, h = m.height, bg = m.getAsFloat32Array();
      const mc = canvas(w, h), g = mc.getContext('2d'), img = g.createImageData(w, h), d = img.data;
      for (let i = 0; i < w * h; i++) {
        let a = (1 - bg[i] - 0.25) / 0.5;
        a = a < 0 ? 0 : a > 1 ? 1 : a;
        d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = 255;
        d[i * 4 + 3] = Math.round(a * 255);
      }
      g.putImageData(img, 0, 0);
      return mc;
    } finally {
      if (r && r.close) r.close();
    }
  }

  // Ảnh người trên nền màu trơn. maxDim = cạnh dài ảnh trả về (bản xem trước nhỏ · bản in lớn).
  // Không tách được (thiếu model, lỗi) → trả về null để app báo và dùng ảnh gốc.
  async function replaceBg(src, color, maxDim = 2000) {
    if (!src) return null;
    const mask = await personMask(src);
    if (!mask) return null;
    const base = scaled(src, maxDim), W = base.width, H = base.height;
    // người: ảnh gốc giữ phần trong mặt nạ (mặt nạ phóng lên cỡ ảnh, làm mềm mép 1 chút)
    const person = canvas(W, H), pg = person.getContext('2d');
    pg.drawImage(base, 0, 0);
    pg.globalCompositeOperation = 'destination-in';
    pg.imageSmoothingQuality = 'high';
    pg.filter = 'blur(' + Math.max(0.6, W / 1400).toFixed(2) + 'px)';
    pg.drawImage(mask, 0, 0, W, H);
    pg.filter = 'none';
    const out = canvas(W, H), og = out.getContext('2d');
    og.fillStyle = color || '#FFFFFF';
    og.fillRect(0, 0, W, H);
    og.drawImage(person, 0, 0);
    return out;
  }

  /* ---------------- bố cục in ---------------- */
  const PAPER_MM = { w: 101.6, h: 152.4 };   // tờ 4 × 6 inch
  const PHOTO_MM = { w: 40, h: 60 }, GAP_MM = 6, CAPTION_MM = 12;
  // Bố cục cho trang W × H điểm ảnh (dọc) ở dpi cho trước. Ảnh căn giữa trang; trang của driver có lề tràn (bleed)
  // lớn hơn tờ thật một chút → ảnh vẫn đúng 40 × 60 mm và nằm giữa tờ.
  function layout(W = 1200, H = 1800, dpi = 300) {
    const k = dpi / 25.4;
    const pw = Math.round(PHOTO_MM.w * k), ph = Math.round(PHOTO_MM.h * k), gap = Math.round(GAP_MM * k);
    const blockW = pw * 2 + gap, blockH = ph * 2 + gap;
    const x0 = Math.round((W - blockW) / 2), y0 = Math.round((H - blockH - CAPTION_MM * k) / 2);
    const slots = [];
    for (let r = 0; r < 2; r++) for (let c = 0; c < 2; c++) slots.push({ x: x0 + c * (pw + gap), y: y0 + r * (ph + gap), w: pw, h: ph });
    return { canvas: { w: W, h: H }, slots, dpi, mm: k, caption: { x: W / 2, y: y0 + blockH + Math.round(7.5 * k) } };
  }

  // Dấu cắt ở 4 góc mỗi ảnh (cách mép 0,8 mm, dài 1,8 mm — 2 dấu ở khe 6 mm không chạm nhau) + dòng chữ nhỏ dưới cùng.
  function drawMarks(ctx, m, text) {
    const k = m.mm || 300 / 25.4, off = 0.8 * k, len = 1.8 * k;
    ctx.save();
    ctx.strokeStyle = '#9C95A8'; ctx.lineWidth = Math.max(1, Math.round(0.2 * k)); ctx.lineCap = 'butt';
    ctx.beginPath();
    m.slots.forEach((s) => {
      [[s.x, s.y, -1, -1], [s.x + s.w, s.y, 1, -1], [s.x, s.y + s.h, -1, 1], [s.x + s.w, s.y + s.h, 1, 1]].forEach(([x, y, dx, dy]) => {
        ctx.moveTo(x + dx * off, y); ctx.lineTo(x + dx * (off + len), y);
        ctx.moveTo(x, y + dy * off); ctx.lineTo(x, y + dy * (off + len));
      });
    });
    ctx.stroke();
    if (text && m.caption) {
      ctx.fillStyle = '#7A7287';
      ctx.font = '600 ' + Math.round(2.4 * k) + 'px "Be Vietnam Pro", "Segoe UI", Arial, sans-serif';
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(text, m.caption.x, m.caption.y);
    }
    ctx.restore();
  }

  window.YBPhotoId = { preload, replaceBg, layout, drawMarks, PAPER_MM, PHOTO_MM };
})();
