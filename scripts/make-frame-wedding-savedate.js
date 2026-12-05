#!/usr/bin/env node
// ĐÃ THAY (28/11/2026): khung này giờ GHÉP từ ảnh mẫu của chủ app — chạy scripts/make-frame-wd-ghep-save-date.py. Script vẽ lại này bị chặn để không ghi đè.
if (!process.argv.includes('--cu')) { console.error('Đã thay bằng scripts/make-frame-wd-ghep-save-date.py (khung ghép từ ảnh mẫu). Thêm --cu nếu thật sự muốn dựng lại bản vẽ cũ.'); process.exit(1); }
// Khung luồng WEDDING "Save the Date – Kim Sa Đỏ" (gốc: ảnh khung Phương Linh & Quốc An chủ app gửi 18/11/2026).
// LoveSick (B) tờ 4×6 dọc 1200×1800, 2 ảnh 3:2 xếp chồng, viền kim sa (sequin) đỏ, nền trắng.
// Ô ảnh của ảnh gốc ~1.68:1 → chỉnh về ĐÚNG 3:2 (990×660) để in đủ ảnh trong viền nét đứt, không cắt (quy tắc khung).
// "SAVE the DATE" vẽ sẵn trong PNG. Tên + ngày là Ô CHỮ RIÊNG (texts[] trong frames.json) — đổi chữ: sửa "value" trong
//   C:\YoungBooth-Frames\flows\wedding\frames.json rồi mở lại app (hoặc sửa TEXTS dưới đây rồi chạy lại script).
// QR góc dưới-trái do app vẽ (qr.at). Không có logo (giống bản gốc).
// Chạy:  node scripts/make-frame-wedding-savedate.js            → PNG + thumb + ghi/cập nhật mục khung trong flows/wedding/frames.json
//        node scripts/make-frame-wedding-savedate.js --preview  → thêm docs/previews/wedding-save-the-date.png
const fs = require('fs'), path = require('path');
const { W, H, SANS, rr, page, shoot } = require('./frame-svg-kit');

const ID = 'WD-B-save-date';
const DIR = 'C:/YoungBooth-Frames/flows/wedding';
const FILE = 'save-date';
const PAPER = '#ffffff';
const SERIF = '"YB Serif", Georgia, serif', SCRIPT = '"Great Vibes", cursive';
const WINE = '#9a1626';
const DATE_FF = '"Noto Serif", Georgia, serif';   // số thẳng hàng (YB Serif dùng số kiểu cũ lên xuống)

// ---------------------------------------------------------------- bố cục (px in thật, 300 dpi)
const SW = 990, SH = 660, SX = (W - SW) / 2, BORDER = 24;                  // ô 3:2 · viền kim sa dày 24
const SLOTS = [{ x: SX, y: 196, w: SW, h: SH, radius: 10 }, { x: SX, y: 196 + SH + 2 * BORDER + 18, w: SW, h: SH, radius: 10 }];
const QR = { size: 110, label: false, at: [{ x: 36, y: 1632 }] };          // ô trắng 132×132, cách mép trái/dưới 36
const TEXTS = [
  { id: 'names', label: 'Tên cô dâu & chú rể', value: 'Phương Linh & Quốc An', x: 600, y: 1694, size: 84, ff: SCRIPT, color: WINE, align: 'center', fit: 700 },
  { id: 'date', label: 'Ngày cưới', value: '19.10.2026', x: 600, y: 1766, size: 40, ff: DATE_FF, weight: '400', color: WINE, align: 'center', ls: 12, fit: 360 },
];

// ---------------------------------------------------------------- hoạ tiết
let seed = 19102026;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);

// Viền kim sa: nền đỏ + nhiều hạt tròn đỏ/hồng có điểm sáng, phủ dày dải viền quanh ô ảnh
const SEQ = ['#8c0d1f', '#a8142a', '#c41f38', '#d8384f', '#e8657a', '#f29aa8'];
function sequinBorder(s) {
  const x0 = s.x - BORDER, y0 = s.y - BORDER, w = s.w + 2 * BORDER, h = s.h + 2 * BORDER;
  let dots = '';
  const inBand = (x, y) => x >= x0 && x <= x0 + w && y >= y0 && y <= y0 + h && !(x > s.x + 2 && x < s.x + s.w - 2 && y > s.y + 2 && y < s.y + s.h - 2);
  const n = Math.round(2 * (w + h) * BORDER / 40);
  for (let i = 0; i < n; i++) {
    let x, y;
    do { x = x0 + rnd() * w; y = y0 + rnd() * h; } while (!inBand(x, y));
    const r = 4.2 + rnd() * 4.2, c = SEQ[Math.floor(rnd() * SEQ.length)];
    dots += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r.toFixed(1)}" fill="${c}"/>`;
    if (rnd() < .55) dots += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(r * .55).toFixed(1)}" fill="none" stroke="#ffd9df" stroke-width="${(r * .28).toFixed(1)}" opacity="${(.45 + rnd() * .5).toFixed(2)}"/>`;
    if (rnd() < .18) dots += `<circle cx="${(x - r * .3).toFixed(1)}" cy="${(y - r * .3).toFixed(1)}" r="${(r * .3).toFixed(1)}" fill="#fff" opacity=".85"/>`;
  }
  const band = `<path d="${rr(x0, y0, w, h, 6)} ${rr(s.x, s.y, s.w, s.h, s.radius)}" fill="#b51a30" fill-rule="evenodd"/>`;
  return `<g clip-path="url(#band${s.y})">${band}${dots}</g>
    <defs><clipPath id="band${s.y}"><path d="${rr(x0, y0, w, h, 6)} ${rr(s.x, s.y, s.w, s.h, s.radius)}" clip-rule="evenodd"/></clipPath></defs>
    <rect x="${s.x - 1.5}" y="${s.y - 1.5}" width="${s.w + 3}" height="${s.h + 3}" rx="${s.radius + 1}" fill="none" stroke="#fff" stroke-width="3"/>`;
}

// "SAVE the DATE": SAVE · DATE chữ serif in hoa, "the" chữ viết tay nằm giữa + nét lượn phía trên
function title() {
  return `<text x="510" y="148" text-anchor="end" font-family='${SERIF}' font-weight="400" font-size="118" letter-spacing="-2" fill="${WINE}">SAVE</text>
    <text x="690" y="148" text-anchor="start" font-family='${SERIF}' font-weight="400" font-size="118" letter-spacing="-2" fill="${WINE}">DATE</text>
    <text x="600" y="156" text-anchor="middle" font-family='${SCRIPT}' font-size="120" fill="${WINE}">the</text>
    <path d="M582 74 C606 20 676 8 728 22 C764 32 774 60 748 68 C726 74 716 50 736 40 C776 22 838 30 872 52"
      fill="none" stroke="${WINE}" stroke-width="3.2" stroke-linecap="round"/>`;
}

// 2 vạch mảnh 2 bên ngày cưới
const dateRules = () => `<path d="M236 1752 H404 M796 1752 H964" stroke="${WINE}" stroke-width="2.4" stroke-linecap="round"/>`;

function frameLayer() {
  const holes = SLOTS.map((s) => rr(s.x, s.y, s.w, s.h, s.radius)).join(' ');
  return `<defs><mask id="m"><rect width="${W}" height="${H}" fill="#fff"/><path d="${holes}" fill="#000"/></mask></defs>
    <g mask="url(#m)"><rect width="${W}" height="${H}" fill="${PAPER}"/>${title()}${SLOTS.map(sequinBorder).join('')}${dateRules()}</g>`;
}

// ---------------------------------------------------------------- thumb / preview: ảnh giả + chữ + QR mẫu (giống app vẽ)
function sample() {
  const ph = SLOTS.map((s) => `<rect x="${s.x}" y="${s.y}" width="${s.w}" height="${s.h}" rx="${s.radius}" fill="url(#ph)"/>
    <circle cx="${s.x + s.w / 2}" cy="${s.y + s.h * .42}" r="${s.h * .16}" fill="#a6a6a6"/>
    <path d="M${s.x + s.w / 2 - s.h * .3} ${s.y + s.h} V${s.y + s.h * .78} a${s.h * .2} ${s.h * .2} 0 0 1 ${s.h * .2} ${-s.h * .2} H${s.x + s.w / 2 + s.h * .1} a${s.h * .2} ${s.h * .2} 0 0 1 ${s.h * .2} ${s.h * .2} V${s.y + s.h}Z" fill="#a6a6a6"/>`).join('');
  const txt = TEXTS.map((t) => `<text x="${t.x}" y="${t.y}" text-anchor="${{ left: 'start', right: 'end' }[t.align] || 'middle'}" font-family='${t.ff}'
    font-weight="${t.weight || 400}" font-size="${t.size}" letter-spacing="${t.ls || 0}" fill="${t.color}">${t.value}</text>`).join('');
  const q = QR.at[0], tile = QR.size + 2 * Math.round(QR.size * .1);
  const qr = `<rect x="${q.x}" y="${q.y}" width="${tile}" height="${tile}" rx="16" fill="#fff" stroke="rgba(0,0,0,.12)" stroke-width="2"/>
    <text x="${q.x + tile / 2}" y="${q.y + tile / 2 + 10}" text-anchor="middle" font-family='${SANS}' font-weight="800" font-size="28" fill="#111">QR</text>`;
  return { under: `<defs><linearGradient id="ph" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9d9d9"/><stop offset="1" stop-color="#bdbdbd"/></linearGradient></defs>${ph}`, over: txt + qr };
}

// ---------------------------------------------------------------- ghi PNG + frames.json
const frame = frameLayer(), S = sample();
shoot(page(frame, W), path.join(DIR, FILE + '.png'), W);
shoot(page(S.under + frame + S.over, 300), path.join(DIR, FILE + '-thumb.png'), 300);
if (process.argv.includes('--preview')) {
  const out = path.join(__dirname, '..', 'docs', 'previews', 'wedding-save-the-date.png');
  shoot(page(S.under + frame + S.over, W), out, W);
  console.log('preview →', path.resolve(out));
}

const entry = {
  id: ID, name: 'Save the Date – Kim Sa Đỏ', mode: 'B', photos: 2,
  canvas: { w: W, h: H }, slots: SLOTS, paper: '4x6', noRotate: false,
  background: PAPER, overlay: FILE + '.png', thumb: FILE + '-thumb.png',
  qr: QR, textGroup: 'wd-save-date',
  texts: TEXTS,
};
const jf = path.join(DIR, 'frames.json');
let list = [];
if (fs.existsSync(jf)) {
  const cur = JSON.parse(fs.readFileSync(jf, 'utf8'));
  list = Array.isArray(cur) ? cur : (cur.frames || []);
}
const i = list.findIndex((f) => f.id === ID);
if (i >= 0) {   // giữ chữ nhân viên đã sửa trong frames.json, chỉ cập nhật bố cục / hình
  const old = list[i];
  entry.texts = TEXTS.map((t) => { const o = (old.texts || []).find((x) => x.id === t.id); return o ? Object.assign({}, t, { value: o.value }) : t; });
  list[i] = entry;
} else {   // khung mới của kiểu B: xếp ngay sau khung B đang có (thứ tự trong danh sách chọn khung)
  const lastB = list.map((f) => f.mode).lastIndexOf('B');
  list.splice(lastB >= 0 ? lastB + 1 : list.length, 0, entry);
}
fs.writeFileSync(jf, JSON.stringify(list, null, 2));
console.log('frame →', DIR, '(' + list.length + ' khung trong frames.json)');
