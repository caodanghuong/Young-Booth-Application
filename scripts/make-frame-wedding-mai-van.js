#!/usr/bin/env node
// ĐÃ THAY (28/11/2026): khung này giờ GHÉP từ ảnh mẫu của chủ app — chạy scripts/make-frame-wd-ghep-mai-van.py. Script vẽ lại này bị chặn để không ghi đè.
if (!process.argv.includes('--cu')) { console.error('Đã thay bằng scripts/make-frame-wd-ghep-mai-van.py (khung ghép từ ảnh mẫu). Thêm --cu nếu thật sự muốn dựng lại bản vẽ cũ.'); process.exit(1); }
// Khung luồng WEDDING "Hoa Kem Lá Xanh – Mai & Văn" (gốc: youngbooth_wedding_frame_mai_van.html chủ app gửi 18/11/2026).
// LoveSick (B) tờ 4×6 dọc 1200×1800, 2 ảnh xếp chồng viền vàng mảnh, nền ngà; hoa kem + lá xanh ở góc trên-trái và
// dưới-phải, nét lượn + trái tim vàng góc trên-phải, ruy băng vàng mảnh chân khung.
// Khác bản HTML (quy tắc khung — in TRỌN vùng nét đứt):
//   · ô ảnh HTML ~1.93:1 → chỉnh về ĐÚNG 3:2 (990×660);
//   · hoa KHÔNG đè lên ảnh (bản HTML hoa phủ góc ảnh) → hoa nép sau ô ảnh (mask lỗ ô).
// Tên + ngày là Ô CHỮ RIÊNG (texts[] trong frames.json) — đổi chữ: sửa "value" trong
//   C:\YoungBooth-Frames\flows\wedding\frames.json rồi mở lại app (hoặc sửa TEXTS dưới đây rồi chạy lại script).
// QR góc dưới-trái do app vẽ (qr.at). Chữ "YOUNGBOOTH" nhỏ góc dưới-phải vẽ sẵn trong PNG (như bản gốc).
// Chạy:  node scripts/make-frame-wedding-mai-van.js            → PNG + thumb + ghi/cập nhật mục khung trong flows/wedding/frames.json
//        node scripts/make-frame-wedding-mai-van.js --preview  → thêm docs/previews/wedding-mai-van.png
const fs = require('fs'), path = require('path');
const { W, H, SANS, rr, page, shoot } = require('./frame-svg-kit');

const ID = 'WD-B-mai-van';
const DIR = 'C:/YoungBooth-Frames/flows/wedding';
const FILE = 'mai-van';
const PAPER = '#fffefa';
const SERIF = '"YB Serif", Georgia, serif';
const GREEN = '#173b2b', GOLD = '#c99535', GOLD2 = '#d5a13f', LEAF = '#71865d', STEM = '#637d50';

// ---------------------------------------------------------------- bố cục (px in thật, 300 dpi)
const SW = 990, SH = 660, SX = (W - SW) / 2;
const SLOTS = [{ x: SX, y: 140, w: SW, h: SH, radius: 2 }, { x: SX, y: 140 + SH + 30, w: SW, h: SH, radius: 2 }];
const QR = { size: 100, label: false, at: [{ x: 38, y: 1640 }] };          // ô trắng 120×120, cách mép trái/dưới ~40
const TEXTS = [
  { id: 'names', label: 'Tên cô dâu & chú rể', value: 'Mai & Văn', x: 600, y: 1586, size: 96, ff: SERIF, weight: '400', color: GREEN, align: 'center', ls: 2, fit: 860 },
  { id: 'date', label: 'Ngày cưới', value: '19/09/2026', x: 600, y: 1708, size: 46, ff: SERIF, weight: '400', color: GREEN, align: 'center', ls: 4, fit: 420 },
];

// ---------------------------------------------------------------- hoạ tiết (vẽ lại từ SVG của bản HTML)
function topFlower() {     // viewBox 420×300 của bản HTML, phóng 1.37 → rộng ~576 (48% khung), lệch ra ngoài mép như bản gốc
  return `<g transform="translate(-18 -22) scale(1.371)">
    <g fill="none" stroke="${STEM}" stroke-width="3"><path d="M5 5 Q110 80 190 190 T390 280"/>
      <path d="M60 10 Q95 100 45 190 M150 60 Q220 95 250 20 M230 145 Q310 170 350 100"/></g>
    <g fill="${LEAF}"><ellipse cx="82" cy="100" rx="22" ry="48" transform="rotate(-42 82 100)"/>
      <ellipse cx="145" cy="142" rx="18" ry="42" transform="rotate(55 145 142)"/>
      <ellipse cx="245" cy="75" rx="18" ry="43" transform="rotate(42 245 75)"/>
      <ellipse cx="300" cy="180" rx="18" ry="40" transform="rotate(-45 300 180)"/></g>
    <g fill="#fffdf6" stroke="#eadfc9" stroke-width="2"><circle cx="82" cy="55" r="35"/><circle cx="82" cy="55" r="23" fill="#f6ead0"/>
      <circle cx="30" cy="125" r="23"/><circle cx="30" cy="125" r="13" fill="#f6ead0"/>
      <circle cx="155" cy="35" r="27"/><circle cx="155" cy="35" r="16" fill="#f6ead0"/></g>
    <g fill="#e4d4b3"><circle cx="82" cy="55" r="8"/><circle cx="30" cy="125" r="5"/><circle cx="155" cy="35" r="6"/></g>
    <g fill="#fff" stroke="#efe6d3" stroke-width="1"><circle cx="190" cy="20" r="8"/><circle cx="210" cy="33" r="6"/><circle cx="230" cy="17" r="7"/>
      <circle cx="180" cy="48" r="5"/><circle cx="250" cy="42" r="5"/></g></g>`;
}
function bottomFlower() {  // viewBox 420×330, phóng 1.286 → rộng ~540 (45% khung), góc dưới-phải
  return `<g transform="translate(742 1452) scale(1.18)">
    <g fill="none" stroke="${STEM}" stroke-width="3"><path d="M410 320 Q300 250 260 160 T90 10"/>
      <path d="M300 245 Q230 210 190 270 M240 165 Q320 120 365 155"/></g>
    <g fill="${LEAF}"><ellipse cx="285" cy="225" rx="20" ry="48" transform="rotate(-48 285 225)"/>
      <ellipse cx="200" cy="175" rx="18" ry="43" transform="rotate(50 200 175)"/>
</g>
    <g fill="#fffdf6" stroke="#eadfc9" stroke-width="2"><circle cx="315" cy="265" r="48"/><circle cx="315" cy="265" r="32" fill="#f6ead0"/>
      <circle cx="365" cy="205" r="30"/><circle cx="365" cy="205" r="18" fill="#f6ead0"/>
      <circle cx="255" cy="300" r="26"/><circle cx="255" cy="300" r="15" fill="#f6ead0"/></g>
    <g fill="#e4d4b3"><circle cx="315" cy="265" r="10"/><circle cx="365" cy="205" r="7"/><circle cx="255" cy="300" r="6"/></g>
    <g fill="#fff" stroke="#efe6d3" stroke-width="1"><circle cx="210" cy="255" r="6"/><circle cx="230" cy="235" r="7"/><circle cx="245" cy="255" r="5"/><circle cx="190" cy="280" r="5"/></g></g>`;
}
// nét lượn vàng + trái tim góc trên-phải (viewBox 500×90 của bản HTML)
const heartLine = () => `<g transform="translate(560 30) scale(1.24 1.2)" fill="none" stroke="${GOLD2}">
  <path d="M0 65 C110 10 180 100 275 45 C325 15 360 15 390 42" stroke-width="2"/>
  <path d="M420 44 C385 13 415 -5 440 20 C465 -5 495 14 462 46 L440 66 Z" stroke-width="3"/></g>`;
// ruy băng vàng mảnh chân khung (viewBox 600×150, kéo giãn như preserveAspectRatio="none")
const ribbon = () => `<g transform="translate(-24 1566) scale(1.32 1.68)" fill="none">
  <path d="M0 18 C150 65 260 145 420 110 S540 95 600 135" stroke="#d9ad55" stroke-width="1.6"/>
  <path d="M0 55 C140 92 250 160 400 132 S520 110 600 145" stroke="#ead39e" stroke-width="1.2"/></g>`;
// vạch vàng có trái tim giữa tên và ngày
const divider = () => `<path d="M330 1630 H566 M634 1630 H870" stroke="${GOLD}" stroke-width="2.6"/>
  <path d="M600 1644 l-15 -14 a8.5 8.5 0 0 1 15 -11 a8.5 8.5 0 0 1 15 11 Z" fill="${GOLD}"/>`;
const brand = () => `<text x="600" y="1772" text-anchor="middle" font-family='${SANS}' font-size="15" letter-spacing="5" fill="#a58a56">YOUNGBOOTH</text>`;

function frameLayer() {
  const holes = SLOTS.map((s) => rr(s.x, s.y, s.w, s.h, s.radius)).join(' ');
  const goldEdge = SLOTS.map((s) => `<rect x="${s.x - 2}" y="${s.y - 2}" width="${s.w + 4}" height="${s.h + 4}" rx="${s.radius + 1}" fill="none" stroke="${GOLD}" stroke-width="4"/>`).join('');
  return `<defs><mask id="m"><rect width="${W}" height="${H}" fill="#fff"/><path d="${holes}" fill="#000"/></mask></defs>
    <g mask="url(#m)"><rect width="${W}" height="${H}" fill="${PAPER}"/>
      <rect x="13" y="20" width="${W - 26}" height="${H - 40}" fill="none" stroke="rgba(201,149,53,.22)" stroke-width="1.6"/>
      ${heartLine()}${ribbon()}${topFlower()}${bottomFlower()}${goldEdge}${divider()}${brand()}</g>`;
}

// ---------------------------------------------------------------- thumb / preview: ảnh giả + chữ + QR mẫu (giống app vẽ)
function sample() {
  const ph = SLOTS.map((s) => `<rect x="${s.x}" y="${s.y}" width="${s.w}" height="${s.h}" fill="url(#ph)"/>
    <circle cx="${s.x + s.w / 2}" cy="${s.y + s.h * .42}" r="${s.h * .16}" fill="#a6a6a6"/>
    <path d="M${s.x + s.w / 2 - s.h * .3} ${s.y + s.h} V${s.y + s.h * .78} a${s.h * .2} ${s.h * .2} 0 0 1 ${s.h * .2} ${-s.h * .2} H${s.x + s.w / 2 + s.h * .1} a${s.h * .2} ${s.h * .2} 0 0 1 ${s.h * .2} ${s.h * .2} V${s.y + s.h}Z" fill="#a6a6a6"/>`).join('');
  const txt = TEXTS.map((t) => `<text x="${t.x}" y="${t.y}" text-anchor="${{ left: 'start', right: 'end' }[t.align] || 'middle'}" font-family='${t.ff}'
    font-weight="${t.weight || 400}" font-size="${t.size}" letter-spacing="${t.ls || 0}" fill="${t.color}">${t.value}</text>`).join('');
  const q = QR.at[0], tile = QR.size + 2 * Math.round(QR.size * .1);
  const qr = `<rect x="${q.x}" y="${q.y}" width="${tile}" height="${tile}" rx="16" fill="#fff" stroke="rgba(0,0,0,.12)" stroke-width="2"/>
    <text x="${q.x + tile / 2}" y="${q.y + tile / 2 + 10}" text-anchor="middle" font-family='${SANS}' font-weight="800" font-size="26" fill="#111">QR</text>`;
  return { under: `<defs><linearGradient id="ph" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9d9d9"/><stop offset="1" stop-color="#bdbdbd"/></linearGradient></defs>${ph}`, over: txt + qr };
}

// ---------------------------------------------------------------- ghi PNG + frames.json
const frame = frameLayer(), S = sample();
shoot(page(frame, W), path.join(DIR, FILE + '.png'), W);
shoot(page(S.under + frame + S.over, 300), path.join(DIR, FILE + '-thumb.png'), 300);
if (process.argv.includes('--preview')) {
  const out = path.join(__dirname, '..', 'docs', 'previews', 'wedding-mai-van.png');
  shoot(page(S.under + frame + S.over, W), out, W);
  console.log('preview →', path.resolve(out));
}

const entry = {
  id: ID, name: 'Hoa Kem Lá Xanh – Mai & Văn', mode: 'B', photos: 2,
  canvas: { w: W, h: H }, slots: SLOTS, paper: '4x6', noRotate: false,
  background: PAPER, overlay: FILE + '.png', thumb: FILE + '-thumb.png',
  qr: QR, textGroup: 'wd-mai-van',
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
