/* Youngbooth · trình dựng khung TrueLove (luồng Wedding, kiểu chụp C)
 *
 * Bố cục giống bản in thật của app: tờ 4×6 dọc 1200×1800 px (300 DPI) = 2 dải 2×6 GIỐNG NHAU,
 * máy DNP cắt ở x = 600. Mỗi dải 558×1728 bắt đầu ở (36,36) và (606,36) — đúng PRINT_STD.layouts.C.
 * Mọi layer dùng toạ độ CỤC BỘ của 1 dải (0..558 × 0..1728) và được vẽ lặp ở cả 2 dải, cắt gọn trong dải
 * (hoạ tiết không bao giờ tràn qua đường cắt).
 *
 * Luật in (chủ app 15/11/2026): mọi ô ảnh đúng 3:2 → ô ảnh khoá tỉ lệ, không bao giờ cắt ảnh khách.
 * App lắp ảnh theo slots[i] ← ảnh (i % 3), nên JSON xuất ra xếp ô dải trái 1-2-3 rồi dải phải 1-2-3.
 */
'use strict';

const SHEET = { w: 1200, h: 1800 };
const STRIPS = [{ x: 36, y: 36 }, { x: 606, y: 36 }];
const STRIP = { w: 558, h: 1728 };
const RATIO = 1.5;
const STORE_KEY = 'yb-frame-designer-truelove-v1';
const APP_LOGO = 'file:///C:/YoungBooth-Frames/logo.png';
const FONT_SCRIPT = '"Great Vibes", cursive';
const FONT_SANS = '"Be Vietnam Pro", Arial, sans-serif';

// ---------- bố cục mặc định (theo mẫu: nền kem hồng, viền mảnh, ảnh viền trắng, hoa 2 góc, nơ champagne, tên đỏ rượu) ----------
function defaultLayers() {
  const photo = (i, y) => ({ id: 'photo' + (i + 1), type: 'photo', name: 'Ảnh ' + (i + 1), photo: i,
    x: 30, y, w: 498, h: 332, radius: 4, mat: 8, matColor: '#fffdf9' });
  return [
    { id: 'paper', type: 'paper', name: 'Nền giấy', x: 0, y: 0, w: STRIP.w, h: STRIP.h, color: '#fffaf5', color2: '#f1e2dc', locked: true },
    { id: 'border', type: 'line', name: 'Viền mảnh', x: 12, y: 12, w: 534, h: 1704, color: '#a77b72', lw: 2 },
    photo(0, 52), photo(1, 406), photo(2, 760),
    { id: 'flower-right', type: 'image', name: 'Hoa góc phải', src: 'assets/flower-cluster-right.png', x: 420, y: -26, w: 168, h: 168 },
    { id: 'flower-left', type: 'image', name: 'Hoa góc trái', src: 'assets/flower-cluster-left.png', x: -30, y: 1040, w: 210, h: 240 },
    { id: 'leaves', type: 'image', name: 'Lá đỏ rượu', src: 'assets/burgundy-leaves.png', x: 410, y: 1150, w: 150, h: 170 },
    { id: 'bow', type: 'image', name: 'Nơ champagne', src: 'assets/champagne-bow.png', x: 164, y: 1118, w: 230, h: 150 },
    { id: 'names', type: 'text', name: 'Tên cô dâu & chú rể', text: 'Hương & Đạt', x: 279, y: 1400, w: 470, size: 76,
      ff: FONT_SCRIPT, weight: '400', color: '#651b27', ls: 0 },
    { id: 'date', type: 'text', name: 'Ngày cưới', text: '02.08.2026', x: 279, y: 1462, w: 420, size: 26,
      ff: FONT_SANS, weight: '600', color: '#76564f', ls: 5 },
    // Logo + QR do APP vẽ (chỉ là chỗ giữ trên khung để không đặt hoạ tiết đè lên) — đúng vị trí bản in chuẩn
    { id: 'logo', type: 'logo', name: 'Logo (app vẽ)', x: 18, y: 1632, w: 157, h: 50 },
    { id: 'qr', type: 'qr', name: 'QR (app vẽ)', x: 434, y: 1604, w: 96, h: 96 },
  ];
}

// ---------- trạng thái ----------
let layers = load() || defaultLayers();
let selId = null;
const photos = [null, null, null];          // dataURL ảnh khách (chỉ để xem/xuất bản in, không lưu)
const assetOverride = {};                   // tên file → blob URL (nút "Nạp thư mục assets")
const missing = new Set();                  // id layer PNG không tải được
const imgCache = new Map();
let scale = 1;

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const sheet = $('#sheet');
const stripEls = $$('.strip', sheet);
const byId = (id) => layers.find((l) => l.id === id);
const base = (p) => String(p || '').split(/[\\/]/).pop();
const srcOf = (L) => assetOverride[base(L.src)] || L.src;
const isText = (L) => L.type === 'text';

function load() {
  try { const v = JSON.parse(localStorage.getItem(STORE_KEY)); return Array.isArray(v) && v.length ? v : null; } catch (_) { return null; }
}
let saveTimer = 0;
function save() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(layers)); } catch (_) { toast('Không lưu được bố cục vào trình duyệt (bộ nhớ đầy?) — hãy dùng "Lưu bố cục".'); }
  }, 250);
}
function toast(msg, ms = 3200) {
  const t = $('#toast'); t.textContent = msg; t.classList.add('show');
  clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('show'), ms);
}

// ---------- đo chữ giống app (từng ký tự + giãn chữ, tự giảm cỡ tới 60% cho vừa bề rộng) ----------
const measureCtx = document.createElement('canvas').getContext('2d');
const fontOf = (L, px) => `${L.weight || '400'} ${px}px ${L.ff}`;
function lineWidth(ctx, L, str) {
  const ch = [...str];
  return ch.reduce((a, c) => a + ctx.measureText(c).width, 0) + (L.ls || 0) * Math.max(0, ch.length - 1);
}
function fitSize(ctx, L) {
  let size = L.size; const min = Math.max(8, Math.round(L.size * 0.6));
  ctx.font = fontOf(L, size);
  while (size > min && lineWidth(ctx, L, L.text || '') > L.w) { size -= 2; ctx.font = fontOf(L, size); }
  return size;
}

// ---------- dựng DOM ----------
function boxOf(L) {        // khung bao để vẽ / kéo (chữ: x = tâm, y = đường chân chữ)
  if (isText(L)) return { x: L.x - L.w / 2, y: L.y - L.size * 0.95, w: L.w, h: L.size * 1.25 };
  return { x: L.x, y: L.y, w: L.w, h: L.h };
}
function styleEl(el, L, z) {
  const b = boxOf(L);
  Object.assign(el.style, { left: b.x + 'px', top: b.y + 'px', width: b.w + 'px', height: b.h + 'px', zIndex: z,
    transform: L.rot ? `rotate(${L.rot}deg)` : '', opacity: L.opacity == null ? '' : L.opacity / 100 });
  el.classList.toggle('hidden-layer', !!L.hidden);
  el.classList.toggle('sel', L.id === selId);
  el.classList.toggle('flip', !!L.flip);
  if (L.type === 'paper') el.style.background = `linear-gradient(145deg, ${L.color}, ${L.color2 || L.color})`;
  if (L.type === 'line') el.style.border = `${L.lw}px solid ${L.color}`;
  if (L.type === 'photo') {
    el.style.borderRadius = L.radius + 'px';
    el.style.boxShadow = `0 0 0 ${L.mat}px ${L.matColor}, 0 2px 12px ${L.mat + 2}px rgba(74,33,28,.14)`;
  }
  if (isText(L)) {
    const size = (document.fonts.check(fontOf(L, L.size)) ? fitSize(measureCtx, L) : L.size);
    Object.assign(el.style, { font: fontOf(L, size), color: L.color, letterSpacing: (L.ls || 0) + 'px',
      lineHeight: b.h + 'px', paddingTop: (L.size * 0.1) + 'px' });
    el.textContent = L.text || '';
  }
}
function makeEl(L, strip) {
  const el = document.createElement('div');
  el.className = 'layer ' + L.type;
  el.dataset.id = L.id;
  if (L.type === 'image') {
    const img = new Image();
    img.onload = () => { missing.delete(L.id); el.classList.remove('missing'); renderList(); };
    img.onerror = () => { missing.add(L.id); el.classList.add('missing'); el.dataset.label = base(L.src); el.insertAdjacentText('beforeend', base(L.src)); renderList(); };
    img.src = srcOf(L);
    el.appendChild(img);
  } else if (L.type === 'photo') {
    if (photos[L.photo]) { const img = new Image(); img.src = photos[L.photo]; el.appendChild(img); }
    else el.innerHTML = `<span class="ph">PHOTO 0${L.photo + 1}</span>`;
  } else if (L.type === 'logo' || L.type === 'qr') {
    el.classList.add('box'); el.textContent = L.type === 'logo' ? 'LOGO' : 'QR';
  }
  if (strip === 0 && L.id === selId && !L.locked) {
    const h = document.createElement('div'); h.className = 'handle'; h.dataset.handle = '1'; el.appendChild(h);
  }
  return el;
}
function render() {
  sheet.style.background = byId('paper')?.color || '#fff';   // lề ngoài 2 dải = màu giấy (giống bản xuất)
  stripEls.forEach((s, si) => {
    s.innerHTML = '';
    layers.forEach((L, z) => { const el = makeEl(L, si); styleEl(el, L, z + 1); s.appendChild(el); });
  });
  renderList(); renderInspector(); checkRatio();
}
function restyle(L) {   // cập nhật nhanh khi kéo (không dựng lại ảnh)
  const z = layers.indexOf(L) + 1;
  $$(`.layer[data-id="${L.id}"]`, sheet).forEach((el) => styleEl(el, L, z));
}

function renderList() {
  const ul = $('#layers');
  const KIND = { paper: 'nền', line: 'viền', photo: 'ô ảnh 3:2', image: 'png', text: 'chữ', logo: 'app vẽ', qr: 'app vẽ' };
  ul.innerHTML = layers.slice().reverse().map((L) => {
    const warn = missing.has(L.id);
    return `<li data-id="${L.id}" class="${L.id === selId ? 'sel' : ''} ${L.hidden ? 'off' : ''} ${warn ? 'warn' : ''}">
      <span class="nm">${esc(L.name)}</span><span class="kind">${warn ? 'thiếu file' : KIND[L.type]}</span>
      <button class="eye" data-eye="${L.id}" title="Ẩn / hiện">${L.hidden ? '◌' : '●'}</button></li>`;
  }).join('');
}
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function renderInspector() {
  const L = byId(selId), box = $('#inspector');
  box.classList.toggle('off', !L);
  $('#insp-name').textContent = L ? '— ' + L.name : '— chưa chọn layer';
  $$('input[data-k]', box).forEach((inp) => {
    const k = inp.dataset.k;
    let v = L ? L[k] : '';
    if (L && k === 'opacity' && v == null) v = 100;
    if (L && k === 'rot' && v == null) v = 0;
    const relevant = L && (k === 'size' ? isText(L) : k === 'color' ? ('color' in L) : k === 'h' ? !isText(L) : true);
    inp.disabled = !relevant;
    inp.value = relevant ? (typeof v === 'number' ? Math.round(v * 10) / 10 : v) : '';
  });
  const note = $('#insp-note');
  note.textContent = !L ? '' : L.type === 'photo' ? 'Ô ảnh khoá tỉ lệ 3:2 (luật in toàn bộ khung chụp). Chạm lại vào ô đang chọn để thay ảnh.'
    : isText(L) ? 'X = tâm chữ, Y = đường chân chữ, Rộng = bề rộng tối đa (tên dài tự thu nhỏ giống app).'
    : (L.type === 'logo' || L.type === 'qr') ? 'App tự vẽ logo/QR ở đây — giữ trống, đừng đặt hoạ tiết đè lên.'
    : overlapNote(L);
}
// Hoạ tiết đè lên ô ảnh = che mất một phần ảnh khách → cảnh báo
function overlapNote(L) {
  if (L.type !== 'image' || L.hidden) return '';
  let worst = 0, which = '';
  layers.filter((p) => p.type === 'photo').forEach((p) => {
    const ix = Math.max(0, Math.min(L.x + L.w, p.x + p.w) - Math.max(L.x, p.x));
    const iy = Math.max(0, Math.min(L.y + L.h, p.y + p.h) - Math.max(L.y, p.y));
    const r = ix * iy / (p.w * p.h);
    if (r > worst) { worst = r; which = p.name; }
  });
  return worst > 0.005 ? `⚠ Đè lên ${which} ~${(worst * 100).toFixed(1)}% (phần PNG trong suốt không che).` : '';
}
function checkRatio() {
  const ps = layers.filter((l) => l.type === 'photo');
  const ok = ps.length === 3 && ps.every((p) => Math.abs(p.w / p.h - RATIO) / RATIO <= 0.02
    && p.x >= 0 && p.y >= 0 && p.x + p.w <= STRIP.w && p.y + p.h <= STRIP.h);
  const b = $('#ratio-badge'); b.textContent = ok ? '3 ô · 3:2 ✓' : 'Ô ảnh sai ✗'; b.classList.toggle('bad', !ok);
  return ok;
}

// ---------- vừa khung màn hình ----------
function fit() {
  const wrap = $('#stage-wrap'), W = wrap.clientWidth - 40, H = wrap.clientHeight - 64;
  scale = Math.min(W / SHEET.w, H / SHEET.h);
  const left = (wrap.clientWidth - SHEET.w * scale) / 2, top = 20 + (H - SHEET.h * scale) / 2;
  sheet.style.transform = `translate(${left}px, ${top}px) scale(${scale})`;
}
window.addEventListener('resize', fit);

// ---------- chạm / kéo / đổi kích thước ----------
let drag = null;
sheet.addEventListener('pointerdown', (e) => {
  const el = e.target.closest('.layer');
  if (!el) { select(null); return; }
  const L = byId(el.dataset.id);
  const wasSel = selId === L.id;
  if (!wasSel) select(L.id);
  if (L.locked) return;
  e.preventDefault();
  sheet.setPointerCapture(e.pointerId);
  drag = { L, mode: e.target.dataset.handle ? 'resize' : 'move', x0: e.clientX, y0: e.clientY, wasSel, moved: false,
    start: { x: L.x, y: L.y, w: L.w, h: L.h, size: L.size } };
});
sheet.addEventListener('pointermove', (e) => {
  if (!drag) return;
  const dx = (e.clientX - drag.x0) / scale, dy = (e.clientY - drag.y0) / scale, s = drag.start, L = drag.L;
  if (Math.hypot(dx, dy) * scale > 6) drag.moved = true;
  if (!drag.moved) return;
  if (drag.mode === 'move') { L.x = Math.round(s.x + dx); L.y = Math.round(s.y + dy); }
  else if (isText(L)) { L.size = Math.max(10, Math.round(s.size + dy * 0.6)); L.w = Math.max(60, Math.round(s.w + dx * 2)); }
  else if (L.type === 'photo') { L.w = Math.max(120, Math.round(s.w + dx)); L.h = Math.round(L.w / RATIO); }   // khoá 3:2
  else if (L.type === 'image' || L.type === 'logo' || L.type === 'qr') { const k = Math.max(0.1, (s.w + dx) / s.w); L.w = Math.round(s.w * k); L.h = Math.round(s.h * k); }
  else { L.w = Math.max(20, Math.round(s.w + dx)); L.h = Math.max(20, Math.round(s.h + dy)); }
  restyle(L); renderInspector(); checkRatio();
});
const endDrag = () => {
  if (!drag) return;
  const { L, moved, wasSel } = drag; drag = null;
  if (moved) { save(); render(); return; }
  if (wasSel && L.type === 'photo') pickPhoto(L.photo);    // chạm lại vào ô đang chọn → thay ảnh
};
sheet.addEventListener('pointerup', endDrag);
sheet.addEventListener('pointercancel', () => { drag = null; render(); });

// Kéo thả file ảnh thẳng vào ô ảnh
sheet.addEventListener('dragover', (e) => e.preventDefault());
sheet.addEventListener('drop', (e) => {
  e.preventDefault();
  const el = e.target.closest('.layer.photo'), f = e.dataTransfer.files[0];
  if (el && f) readPhoto(f, byId(el.dataset.id).photo);
});

function select(id) { selId = id; render(); }

// Phím mũi tên dịch 1px (Shift = 10px), Delete xoá
document.addEventListener('keydown', (e) => {
  if (e.target.matches('input')) return;
  const L = byId(selId); if (!L || L.locked) return;
  const st = e.shiftKey ? 10 : 1, mv = { ArrowLeft: [-st, 0], ArrowRight: [st, 0], ArrowUp: [0, -st], ArrowDown: [0, st] }[e.key];
  if (mv) { e.preventDefault(); L.x += mv[0]; L.y += mv[1]; restyle(L); renderInspector(); save(); }
  if (e.key === 'Delete') act('del');
});

// ---------- bảng: danh sách layer, thuộc tính ----------
$('#layers').addEventListener('click', (e) => {
  const eye = e.target.closest('[data-eye]');
  if (eye) { const L = byId(eye.dataset.eye); L.hidden = !L.hidden; save(); render(); return; }
  const li = e.target.closest('li'); if (li) select(li.dataset.id);
});
$$('#inspector input[data-k]').forEach((inp) => inp.addEventListener('input', () => {
  const L = byId(selId); if (!L) return;
  const k = inp.dataset.k;
  if (k === 'color') { L.color = inp.value; }
  else {
    const v = Number(inp.value); if (!Number.isFinite(v)) return;
    L[k] = v;
    if (L.type === 'photo' && k === 'w') L.h = Math.round(v / RATIO);
    if (L.type === 'photo' && k === 'h') L.w = Math.round(v * RATIO);
  }
  restyle(L); checkRatio(); save();
  if (L.type === 'photo' && (k === 'w' || k === 'h')) renderInspector();
}));
$$('#inspector [data-act]').forEach((b) => b.addEventListener('click', () => act(b.dataset.act)));
function act(a) {
  const L = byId(selId); if (!L) return;
  const i = layers.indexOf(L);
  if (a === 'up' && i < layers.length - 1) { layers.splice(i, 1); layers.splice(i + 1, 0, L); }
  if (a === 'down' && i > 1) { layers.splice(i, 1); layers.splice(i - 1, 0, L); }   // nền giấy luôn dưới cùng
  if (a === 'flip') { if (L.type !== 'image') return toast('Chỉ lật được layer PNG.'); L.flip = !L.flip; }
  if (a === 'del') {
    if (['photo', 'paper', 'logo', 'qr'].includes(L.type) || isText(L)) return toast('Layer này bắt buộc — có thể bấm ● để ẩn.');
    layers.splice(i, 1); selId = null;
  }
  save(); render();
}

// Tên + ngày
const nameIn = $('#in-names'), dateIn = $('#in-date');
function syncTextInputs() { nameIn.value = byId('names')?.text || ''; dateIn.value = byId('date')?.text || ''; }
nameIn.addEventListener('input', () => { const L = byId('names'); L.text = nameIn.value; restyle(L); save(); });
dateIn.addEventListener('input', () => { const L = byId('date'); L.text = dateIn.value; restyle(L); save(); });

// ---------- ảnh khách ----------
let pickIdx = 0;
function pickPhoto(i) { pickIdx = i; $('#file-photo').value = ''; $('#file-photo').click(); }
$$('[data-pick]').forEach((b) => b.addEventListener('click', () => pickPhoto(Number(b.dataset.pick))));
$('#file-photo').addEventListener('change', (e) => { const f = e.target.files[0]; if (f) readPhoto(f, pickIdx); });
function readPhoto(f, i) {
  const r = new FileReader();
  r.onload = () => { photos[i] = r.result; render(); };
  r.readAsDataURL(f);
}

// ---------- PNG trang trí ----------
$('#btn-add-png').addEventListener('click', () => { $('#file-png').value = ''; $('#file-png').click(); });
$('#file-png').addEventListener('change', (e) => {
  const f = e.target.files[0]; if (!f) return;
  const r = new FileReader();
  r.onload = () => {
    const img = new Image();
    img.onload = () => {
      const w = Math.min(260, img.naturalWidth), h = Math.round(w * img.naturalHeight / img.naturalWidth);
      const L = { id: 'png-' + Date.now().toString(36), type: 'image', name: f.name.replace(/\.png$/i, ''), src: r.result,
        x: Math.round((STRIP.w - w) / 2), y: Math.round((STRIP.h - h) / 2), w, h };
      layers.splice(layers.findIndex((l) => l.type === 'text'), 0, L);   // dưới lớp chữ
      selId = L.id; save(); render();
    };
    img.src = r.result;
  };
  r.readAsDataURL(f);
});
// Mở file trực tiếp (file://) thì trình duyệt cấm xuất canvas có ảnh từ thư mục → nạp cả thư mục assets thành blob
$('#btn-load-assets').addEventListener('click', () => $('#file-assets').click());
$('#file-assets').addEventListener('change', (e) => {
  let n = 0;
  for (const f of e.target.files) if (/\.png$/i.test(f.name)) { assetOverride[f.name] = URL.createObjectURL(f); n++; }
  imgCache.clear(); missing.clear(); render();
  toast(`Đã nạp ${n} file PNG từ thư mục.`);
});

// ---------- lưu / mở / đặt lại ----------
$('#btn-save').addEventListener('click', () => download(new Blob([JSON.stringify({ kind: 'yb-truelove-layout', version: 1, layers }, null, 2)], { type: 'application/json' }), 'truelove-bo-cuc.json'));
$('#btn-open').addEventListener('click', () => { $('#file-layout').value = ''; $('#file-layout').click(); });
$('#file-layout').addEventListener('change', async (e) => {
  const f = e.target.files[0]; if (!f) return;
  try {
    const d = JSON.parse(await f.text());
    if (!Array.isArray(d.layers)) throw new Error('thiếu layers');
    layers = d.layers; selId = null; missing.clear(); save(); syncTextInputs(); render(); toast('Đã mở bố cục.');
  } catch (err) { toast('File bố cục không hợp lệ: ' + err.message); }
});
$('#btn-reset').addEventListener('click', () => {
  if (!confirm('Đặt lại bố cục mặc định? Mọi chỉnh sửa vị trí sẽ mất.')) return;
  layers = defaultLayers(); selId = null; missing.clear(); save(); syncTextInputs(); render();
});

// ---------- vẽ ra canvas (xuất) ----------
function loadImg(url) {
  if (!imgCache.has(url)) imgCache.set(url, new Promise((res) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = url; }));
  return imgCache.get(url);
}
function rr(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.roundRect ? ctx.roundRect(x, y, w, h, r) : ctx.rect(x, y, w, h); }
function drawQrSample(ctx, x, y, s) {   // QR giả cho bản in thử (app thay bằng QR thật của từng lượt)
  ctx.fillStyle = '#fff'; ctx.fillRect(x - 5, y - 5, s + 10, s + 10);
  const n = 21, c = s / n; ctx.fillStyle = '#28283c';
  let seed = 7; const rnd = () => (seed = (seed * 9301 + 49297) % 233280) / 233280;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) if (rnd() > 0.55) ctx.fillRect(x + i * c, y + j * c, c, c);
  for (const [fx, fy] of [[0, 0], [n - 7, 0], [0, n - 7]]) {
    ctx.fillStyle = '#fff'; ctx.fillRect(x + fx * c - c, y + fy * c - c, 9 * c, 9 * c);
    ctx.fillStyle = '#28283c'; ctx.fillRect(x + fx * c, y + fy * c, 7 * c, 7 * c);
    ctx.fillStyle = '#fff'; ctx.fillRect(x + (fx + 1) * c, y + (fy + 1) * c, 5 * c, 5 * c);
    ctx.fillStyle = '#28283c'; ctx.fillRect(x + (fx + 2) * c, y + (fy + 2) * c, 3 * c, 3 * c);
  }
}
/** mode: 'print' = bản in thử đầy đủ · 'overlay' = PNG khung cho app (ô ảnh trong suốt, không chữ/logo/QR) · 'thumb' */
async function renderSheet(mode) {
  const texts = layers.filter((l) => isText(l) && !l.hidden);
  await Promise.all(texts.map((t) => document.fonts.load(fontOf(t, t.size), t.text || 'A')));
  const imgs = {};
  for (const L of layers) {
    if (L.type === 'image') imgs[L.id] = await loadImg(srcOf(L));
    if (L.type === 'photo' && photos[L.photo]) imgs[L.id] = await loadImg(photos[L.photo]);
  }
  const logoImg = mode === 'print' ? await loadImg('assets/logo.png') : null;
  const cv = document.createElement('canvas'); cv.width = SHEET.w; cv.height = SHEET.h;
  const ctx = cv.getContext('2d');
  const paper = byId('paper');
  ctx.fillStyle = paper ? paper.color : '#fff'; ctx.fillRect(0, 0, SHEET.w, SHEET.h);
  for (const S of STRIPS) {
    ctx.save();
    ctx.beginPath(); ctx.rect(S.x, S.y, STRIP.w, STRIP.h); ctx.clip();
    ctx.translate(S.x, S.y);
    for (const L of layers) {
      if (L.hidden) continue;
      ctx.save();
      ctx.globalAlpha = L.opacity == null ? 1 : L.opacity / 100;
      const b = boxOf(L);
      if (L.rot) { ctx.translate(b.x + b.w / 2, b.y + b.h / 2); ctx.rotate(L.rot * Math.PI / 180); ctx.translate(-(b.x + b.w / 2), -(b.y + b.h / 2)); }
      if (L.type === 'paper') {
        const g = ctx.createLinearGradient(0, 0, L.w, L.h); g.addColorStop(0, L.color); g.addColorStop(1, L.color2 || L.color);
        ctx.fillStyle = g; ctx.fillRect(L.x, L.y, L.w, L.h);
      } else if (L.type === 'line') {
        ctx.strokeStyle = L.color; ctx.lineWidth = L.lw; ctx.strokeRect(L.x + L.lw / 2, L.y + L.lw / 2, L.w - L.lw, L.h - L.lw);
      } else if (L.type === 'photo') {
        ctx.save();
        ctx.shadowColor = 'rgba(74,33,28,.22)'; ctx.shadowBlur = 10; ctx.shadowOffsetY = 2;
        ctx.fillStyle = L.matColor; rr(ctx, L.x - L.mat, L.y - L.mat, L.w + 2 * L.mat, L.h + 2 * L.mat, L.radius + L.mat * 0.5); ctx.fill();
        ctx.restore();
        rr(ctx, L.x, L.y, L.w, L.h, L.radius);
        if (mode === 'overlay') { ctx.globalCompositeOperation = 'destination-out'; ctx.globalAlpha = 1; ctx.fill(); }
        else if (imgs[L.id]) {
          const im = imgs[L.id], k = Math.max(L.w / im.naturalWidth, L.h / im.naturalHeight);
          const sw = L.w / k, sh = L.h / k;
          ctx.clip(); ctx.drawImage(im, (im.naturalWidth - sw) / 2, (im.naturalHeight - sh) / 2, sw, sh, L.x, L.y, L.w, L.h);
        } else {
          ctx.fillStyle = mode === 'thumb' ? '#ddd2cc' : '#eee5df'; ctx.fill();
        }
      } else if (L.type === 'image') {
        const im = imgs[L.id];
        if (im) {
          if (L.flip) { ctx.translate(L.x * 2 + L.w, 0); ctx.scale(-1, 1); }
          ctx.drawImage(im, L.x, L.y, L.w, L.h);
        }
      } else if (isText(L) && mode !== 'overlay' && L.text) {
        const size = fitSize(ctx, L);
        ctx.font = fontOf(L, size); ctx.fillStyle = L.color; ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
        let cx = L.x - lineWidth(ctx, L, L.text) / 2;
        for (const c of [...L.text]) { ctx.fillText(c, cx, L.y); cx += ctx.measureText(c).width + (L.ls || 0); }
      } else if (L.type === 'logo' && mode === 'print' && logoImg) {
        const w = L.h * logoImg.naturalWidth / logoImg.naturalHeight;
        ctx.drawImage(logoImg, L.x + (L.w - w) / 2, L.y, w, L.h);
      } else if (L.type === 'qr' && mode === 'print') {
        drawQrSample(ctx, L.x, L.y, L.w);
      }
      ctx.restore();
    }
    ctx.restore();
  }
  return cv;
}
function toBlob(cv) {
  return new Promise((res, rej) => {
    try { cv.toBlob((b) => (b ? res(b) : rej(new Error('toBlob rỗng'))), 'image/png'); }
    catch (e) { rej(e); }
  });
}
function download(blob, name) {
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
const slug = (s) => String(s || 'khung').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd')
  .toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'khung';
function exportGuard() {
  if (!checkRatio()) { toast('Ô ảnh chưa đúng 3:2 hoặc tràn khỏi dải — sửa trước khi xuất.'); return false; }
  if (missing.size) toast(`Thiếu ${missing.size} file PNG (${[...missing].map((id) => byId(id)?.name).join(', ')}) — bản xuất sẽ không có các layer này.`, 5000);
  return true;
}
function taintHelp(err) {
  console.error(err);
  toast('Trình duyệt chặn xuất ảnh vì mở file trực tiếp. Mở bằng Live Server, hoặc bấm "Nạp thư mục assets" rồi xuất lại.', 6500);
}

$('#btn-export-print').addEventListener('click', async () => {
  if (!exportGuard()) return;
  try { download(await toBlob(await renderSheet('print')), `truelove-${slug(byId('names')?.text)}-in-thu-1200x1800.png`); toast('Đã xuất bản in thử 1200×1800 (4×6" · 300 DPI).'); }
  catch (e) { taintHelp(e); }
});

$('#btn-export-app').addEventListener('click', async () => {
  if (!exportGuard()) return;
  const key = 'truelove-' + slug(byId('names')?.text);
  try {
    const overlay = await renderSheet('overlay');
    const full = await renderSheet('thumb');
    const th = document.createElement('canvas'); th.width = 300; th.height = 450;
    const tc = th.getContext('2d'); tc.imageSmoothingQuality = 'high';
    const half = document.createElement('canvas'); half.width = 600; half.height = 900;   // thu 2 bước cho nét
    const hc = half.getContext('2d'); hc.imageSmoothingQuality = 'high'; hc.drawImage(full, 0, 0, 600, 900);
    tc.drawImage(half, 0, 0, 300, 450);
    download(await toBlob(overlay), key + '.png');
    setTimeout(async () => download(await toBlob(th), key + '-thumb.png'), 400);
    const json = JSON.stringify(appEntry(key), null, 2);
    setTimeout(() => download(new Blob([json], { type: 'application/json' }), key + '.frame.json'), 800);
    try { await navigator.clipboard.writeText(json); } catch (_) {}
    toast(`Đã xuất ${key}.png, ${key}-thumb.png và ${key}.frame.json (JSON cũng đã chép vào clipboard). Chép 2 PNG vào C:\\YoungBooth-Frames\\flows\\wedding\\ rồi dán JSON vào frames.json.`, 9000);
  } catch (e) { taintHelp(e); }
});

/** Khối khung cho C:\YoungBooth-Frames\flows\wedding\frames.json — cùng định dạng với WD-B-rose-ln / WD-C-tmp-truelove. */
function appEntry(key) {
  const G = (si, x, y) => ({ x: Math.round(STRIPS[si].x + x), y: Math.round(STRIPS[si].y + y) });
  const ph = layers.filter((l) => l.type === 'photo').sort((a, b) => a.photo - b.photo);
  const slots = [];
  for (const si of [0, 1]) for (const p of ph) slots.push({ ...G(si, p.x, p.y), w: Math.round(p.w), h: Math.round(p.h), radius: p.radius });
  const logo = byId('logo'), qr = byId('qr');
  const names = byId('names'), date = byId('date');
  const txt = (L, extra) => (!L || L.hidden ? null : Object.assign({
    id: L.id, label: extra.label, value: L.text || '',
    xs: [0, 1].map((si) => Math.round(STRIPS[si].x + L.x)), y: Math.round(STRIPS[0].y + L.y),
    size: L.size, ff: L.ff, weight: L.weight, color: L.color, align: 'center', fit: Math.round(L.w),
  }, L.ls ? { ls: L.ls } : {}, L.rot ? { rotate: L.rot } : {}));
  const out = {
    id: 'WD-C-' + key, name: 'TrueLove – ' + (names?.text || 'Wedding'), mode: 'C', photos: 3,
    canvas: { ...SHEET }, slots,
    background: byId('paper')?.color || '#ffffff', overlay: key + '.png', thumb: key + '-thumb.png',
    textGroup: 'wd-' + key,
  };
  if (logo && !logo.hidden) out.logo = { src: APP_LOGO, xs: [0, 1].map((si) => Math.round(STRIPS[si].x + logo.x + logo.w / 2)), y: Math.round(STRIPS[0].y + logo.y), h: Math.round(logo.h) };
  if (qr && !qr.hidden) out.qr = { size: Math.round(qr.w), label: false, at: [0, 1].map((si) => G(si, qr.x, qr.y)) };
  out.texts = [txt(names, { label: 'Tên cô dâu & chú rể' }), txt(date, { label: 'Ngày cưới' })].filter(Boolean);
  return out;
}

// ---------- khởi động ----------
syncTextInputs();
render();
fit();
document.fonts.ready.then(() => render());   // đo lại chữ khi font tải xong
