#!/usr/bin/env node
// ĐÃ THAY (28/11/2026): khung này giờ GHÉP từ ảnh mẫu của chủ app — chạy scripts/make-frame-wd-ghep-sage.py. Script vẽ lại này bị chặn để không ghi đè.
if (!process.argv.includes('--cu')) { console.error('Đã thay bằng scripts/make-frame-wd-ghep-sage.py (khung ghép từ ảnh mẫu). Thêm --cu nếu thật sự muốn dựng lại bản vẽ cũ.'); process.exit(1); }
// Khung luồng WEDDING "Xanh Lá Xô Thơm – Happy Wedding" (gốc: bộ vector youngbooth_green_botanical_vector_pack chủ app gửi 25/11/2026,
// bản lưu: scripts/frame-src/wedding-sage-pack/). TrueLove (C, 3 ảnh) — tờ 4×6 dọc 1200×1800 = 2 dải 2×6, máy in cắt đôi ở x=600.
// Mỗi dải: tấm nền xanh lá xô thơm (gradient như two_strip_frames.svg) viền chỉ mảnh, "Happy / wedding" chữ viết tay kem,
// 3 ô ảnh viền kem + chỉ vàng, hoa hồng champagne + hoa trắng + cành lá (assets/*.svg) ở góc, tên + ngày cưới, logo + QR đáy dải.
// Khác bản mẫu (quy tắc khung — in TRỌN vùng nét đứt):
//   · ô ảnh mẫu là ô DỌC 192×340 (×2 = 384×680) → đổi thành ô NGANG đúng 3:2 (480×320);
//   · mẫu có 4 ô và ô thứ 4 bị tên/ngày đè → 3 ô (đúng số ảnh TrueLove ở luồng Wedding), tên/ngày có chỗ riêng.
// Tên + ngày là Ô CHỮ RIÊNG (texts[] trong frames.json) — đổi chữ: sửa "value" trong
//   C:\YoungBooth-Frames\flows\wedding\frames.json rồi mở lại app (hoặc sửa TEXTS dưới đây rồi chạy lại script).
// Logo + QR do app vẽ (logo / qr.at). Khung mới đứng ĐẦU kiểu C (làm khung mặc định thay "TrueLove (khung tạm)").
// Chạy:  node scripts/make-frame-wedding-sage.js            → PNG + thumb + ghi/cập nhật mục khung trong flows/wedding/frames.json
//        node scripts/make-frame-wedding-sage.js --preview  → thêm docs/previews/wedding-sage.png
const fs = require('fs'), path = require('path');
const { W, H, SANS, rr, page, shoot } = require('./frame-svg-kit');

const ID = 'WD-C-sage';
const NAME = 'Xanh Lá Xô Thơm – Happy Wedding';
const DIR = 'C:/YoungBooth-Frames/flows/wedding';
const FILE = 'sage';
const PAPER = '#f8f5ec', CREAM = '#f5f0df', MAT = '#fffdf8', GOLD = '#d6c89b', GOLD_IN = '#b9a878', LINE = '#a9b38e';
const SCRIPT = '"Great Vibes", cursive';
const XS = [0, 600];                                   // gốc trái của 2 dải

// ---------------------------------------------------------------- bố cục (px in thật, 300 dpi)
const PANEL = { x: 28, y: 28, w: 544, h: 1744 };       // tấm xanh trong mỗi dải (cách mép cắt ≥ 28px)
const SW = 480, SH = 320, SX = 60;                     // ô ảnh 3:2
const SY = [352, 708, 1064];
const SLOTS = XS.flatMap((x0) => SY.map((y) => ({ x: x0 + SX, y, w: SW, h: SH, radius: 4 })));
const LOGO = { src: 'file:///C:/YoungBooth-Frames/logo.png', xs: XS.map((x0) => x0 + 66), y: 1664, h: 52 };
const QR = { size: 96, label: false, at: XS.map((x0) => ({ x: x0 + 418, y: 1630 })) };
const TEXTS = [
  { id: 'names', label: 'Tên cô dâu & chú rể', value: 'Long & Nhi', xs: XS.map((x0) => x0 + 300), y: 1500, size: 92, ff: SCRIPT,
    color: '#fff9e9', align: 'center', fit: 400 },
  { id: 'date', label: 'Ngày cưới', value: '10.11.2026', xs: XS.map((x0) => x0 + 300), y: 1580, size: 30,
    ff: '"Noto Serif", Georgia, serif', weight: '400', color: CREAM, align: 'center', ls: 6, fit: 320 },   // Noto Serif: số thẳng hàng (Cormorant có số kiểu cổ → "Io.II")
];

// ---------------------------------------------------------------- hoạ tiết (lấy từ assets/*.svg của bộ vector)
const rose = (x, y, s, rot = 0) => `<g transform="translate(${x} ${y}) rotate(${rot}) scale(${s})" stroke="#b7a07a" stroke-width="2">
  ${[0, 45, 90, 135, 180, 225, 270, 315].map((a) => `<ellipse cx="0" cy="-35" rx="34" ry="48" transform="rotate(${a})" fill="#f3e5c9"/>`).join('')}
  <circle r="35" fill="#e8d4b0"/><path d="M-25 5 Q-8-30 15-20 Q32 5 0 25 Q-22 15-25 5" fill="#d8b68b"/></g>`;
const flower = (x, y, s) => `<g transform="translate(${x} ${y}) scale(${s})" fill="#fff8e8" stroke="#dfcfaa" stroke-width="2">
  ${[0, 60, 120, 180, 240, 300].map((a) => `<ellipse cx="0" cy="-55" rx="27" ry="48" transform="rotate(${a})"/>`).join('')}
  <circle r="25" fill="#e4c88b"/><circle r="10" fill="#b79b61"/></g>`;
// cành lá: gốc (0,0) chạy theo hướng (1,-1) dài ~470·s — xoay / lật bằng transform
function leafSpray(x, y, s, rot = 0, flip = false) {
  const leaves = [];
  for (let i = 0; i < 12; i++) {
    const cx = 25 + 28 * i, cy = 280 - 22 * i, a = -35 - 5 * i, c = ['#687e57', '#81936b', '#526b49'][i % 3];
    leaves.push(`<ellipse cx="${cx}" cy="${cy}" rx="32" ry="16" transform="rotate(${a} ${cx} ${cy})" fill="${c}" stroke="#42563a" stroke-width="2"/>`);
  }
  return `<g transform="translate(${x} ${y}) rotate(${rot}) scale(${flip ? -s : s} ${s}) translate(-20 -300)">
    <path d="M20 300 Q170 190 350 25" fill="none" stroke="#485e42" stroke-width="5"/>${leaves.join('')}
    <g fill="#fff8e8" stroke="#d7c98f"><circle cx="330" cy="45" r="7"/><circle cx="345" cy="55" r="6"/><circle cx="320" cy="65" r="5"/><circle cx="360" cy="32" r="6"/></g></g>`;
}
function blossoms(x, y, s) {   // chùm hoa baby 5 cánh
  const pts = [[60, 80], [130, 130], [80, 180], [180, 65], [200, 170], [135, 220], [30, 250]];
  return `<g transform="translate(${x} ${y}) scale(${s})" fill="#fffaf0" stroke="#d9cba2" stroke-width="1.5">${pts.map(([cx, cy]) =>
    [0, 72, 144, 216, 288].map((a) => `<ellipse cx="${cx}" cy="${cy - 10}" rx="8" ry="15" transform="rotate(${a} ${cx} ${cy})"/>`).join('')
    + `<circle cx="${cx}" cy="${cy}" r="5" fill="#d8b96e"/>`).join('')}</g>`;
}

function strip(x0) {
  const p = PANEL, X = x0 + p.x, cx = x0 + 300;
  const mats = SY.map((y) => `<rect x="${x0 + SX - 12}" y="${y - 12}" width="${SW + 24}" height="${SH + 24}" rx="6" fill="${MAT}" stroke="${GOLD}" stroke-width="4"/>
    <rect x="${x0 + SX - 3}" y="${y - 3}" width="${SW + 6}" height="${SH + 6}" rx="5" fill="none" stroke="${GOLD_IN}" stroke-width="1.6"/>`).join('');
  return `<rect x="${X}" y="${p.y}" width="${p.w}" height="${p.h}" rx="6" fill="url(#sage)"/>
    <rect x="${X + 12}" y="${p.y + 12}" width="${p.w - 24}" height="${p.h - 24}" rx="4" fill="none" stroke="${LINE}" stroke-width="1.6"/>
    <g clip-path="url(#clip${x0})">
      ${blossoms(X + 2, p.y + 6, .5)}${rose(X + 52, p.y + 56, .62, -12)}${flower(X + 128, p.y + 34, .34)}
      ${blossoms(X + p.w - 122, p.y + 6, .5)}${rose(X + p.w - 52, p.y + 56, .62, 12)}${flower(X + p.w - 128, p.y + 34, .34)}
      ${leafSpray(X + 8, 1606, .34, 16)}${leafSpray(X + p.w - 8, 1606, .34, -16, true)}
    </g>
    <text x="${cx}" y="${p.y + 196}" text-anchor="middle" font-family='${SCRIPT}' font-size="124" fill="${CREAM}">Happy</text>
    <text x="${cx}" y="${p.y + 282}" text-anchor="middle" font-family='${SCRIPT}' font-size="88" fill="${CREAM}">wedding</text>
    ${mats}
    <path d="M${cx - 150} 1528 H${cx - 22} M${cx + 22} 1528 H${cx + 150}" stroke="${GOLD}" stroke-width="2"/>
    <path d="M${cx} 1539 l-12 -11 a7 7 0 0 1 12 -9 a7 7 0 0 1 12 9 Z" fill="${GOLD}"/>`;
}

function frameLayer() {
  const holes = SLOTS.map((s) => rr(s.x, s.y, s.w, s.h, s.radius)).join(' ');
  const clips = XS.map((x0) => `<clipPath id="clip${x0}"><rect x="${x0 + PANEL.x}" y="${PANEL.y}" width="${PANEL.w}" height="${PANEL.h}" rx="6"/></clipPath>`).join('');
  return `<defs><linearGradient id="sage"><stop stop-color="#788b5d"/><stop offset=".5" stop-color="#526b43"/><stop offset="1" stop-color="#71865a"/></linearGradient>
    ${clips}<mask id="m"><rect width="${W}" height="${H}" fill="#fff"/><path d="${holes}" fill="#000"/></mask></defs>
    <g mask="url(#m)"><rect width="${W}" height="${H}" fill="${PAPER}"/>${XS.map(strip).join('')}</g>`;
}

// ---------------------------------------------------------------- thumb / preview: ảnh giả + chữ + logo + QR mẫu (giống app vẽ)
function sample() {
  const ph = SLOTS.map((s) => `<svg x="${s.x}" y="${s.y}" width="${s.w}" height="${s.h}" overflow="hidden"><rect width="${s.w}" height="${s.h}" fill="url(#ph)"/>
    <circle cx="${s.w / 2}" cy="${s.h * .42}" r="${s.h * .16}" fill="#a6a6a6"/>
    <rect x="${s.w / 2 - s.h * .3}" y="${s.h * .62}" width="${s.h * .6}" height="${s.h * .6}" rx="${s.h * .2}" fill="#a6a6a6"/></svg>`).join('');
  const txt = TEXTS.flatMap((t) => t.xs.map((x) => `<text x="${x}" y="${t.y}" text-anchor="middle" font-family='${t.ff}'
    font-weight="${t.weight || 400}" font-size="${t.size}" letter-spacing="${t.ls || 0}" fill="${t.color}">${t.value.replace('&', '&amp;')}</text>`)).join('');
  const tile = QR.size + 2 * Math.round(QR.size * .1);
  const qr = QR.at.map((q) => `<rect x="${q.x}" y="${q.y}" width="${tile}" height="${tile}" rx="12" fill="#fff" stroke="rgba(0,0,0,.12)" stroke-width="2"/>
    <text x="${q.x + tile / 2}" y="${q.y + tile / 2 + 10}" text-anchor="middle" font-family='${SANS}' font-weight="800" font-size="26" fill="#111">QR</text>`).join('');
  const lg = 'C:/YoungBooth-Frames/logo.png';
  const logo = fs.existsSync(lg) ? LOGO.xs.map((x) => `<image href="file:///${lg}" x="${x}" y="${LOGO.y}" height="${LOGO.h}" width="${LOGO.h * 354 / 113}"/>`).join('') : '';
  return { under: `<defs><linearGradient id="ph" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9d9d9"/><stop offset="1" stop-color="#bdbdbd"/></linearGradient></defs>${ph}`,
    over: txt + logo + qr };
}

// ---------------------------------------------------------------- ghi PNG + frames.json
const frame = frameLayer(), S = sample();
shoot(page(frame, W), path.join(DIR, FILE + '.png'), W);
shoot(page(S.under + frame + S.over, 300), path.join(DIR, FILE + '-thumb.png'), 300);
if (process.argv.includes('--preview')) {
  const out = path.join(__dirname, '..', 'docs', 'previews', 'wedding-sage.png');
  shoot(page(S.under + frame + S.over, W), out, W);
  console.log('preview ->', path.resolve(out));
}

const entry = {
  id: ID, name: NAME, mode: 'C', photos: 3,
  canvas: { w: W, h: H }, slots: SLOTS, paper: '4x6', noRotate: false,
  background: PAPER, overlay: FILE + '.png', thumb: FILE + '-thumb.png',
  logo: LOGO, qr: QR, textGroup: 'wd-sage',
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
} else {   // khung mới đứng ĐẦU kiểu C → thành khung mặc định của TrueLove
  const firstC = list.findIndex((f) => f.mode === 'C');
  list.splice(firstC >= 0 ? firstC : list.length, 0, entry);
}
fs.writeFileSync(jf, JSON.stringify(list, null, 2));
console.log('frame ->', DIR, '(' + list.length + ' khung trong frames.json)');
