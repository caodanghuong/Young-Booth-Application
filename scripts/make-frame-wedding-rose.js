#!/usr/bin/env node
// ĐÃ THAY (28/11/2026): khung này giờ GHÉP từ ảnh mẫu của chủ app — chạy scripts/make-frame-wd-ghep-rose-ln.py. Script vẽ lại này bị chặn để không ghi đè.
if (!process.argv.includes('--cu')) { console.error('Đã thay bằng scripts/make-frame-wd-ghep-rose-ln.py (khung ghép từ ảnh mẫu). Thêm --cu nếu thật sự muốn dựng lại bản vẽ cũ.'); process.exit(1); }
// Khung luồng WEDDING "Cưới Hoa Hồng – L&N" (gốc: ảnh khung cưới Hoàng Long & Ngọc Nhi chủ app gửi 12/11/2026).
// Ngọt Ngào (B) tờ 4×6 dọc 1200×1800, 2 ảnh 3:2 xếp chồng. Vẽ lại vector: giấy trắng vân nổi + hoa hồng màu nước ở các góc.
// MỌI CHỮ LÀ Ô CHỮ RIÊNG trong frames.json (texts[]), PNG không chứa chữ nào:
//   chữ lồng (L · & · N), tên thứ nhất, chữ nối "&", tên thứ hai, ngày. Đổi chữ: sửa "value" trong
//   C:\YoungBooth-Frames\flows\wedding\frames.json rồi mở lại app (hoặc sửa TEXTS dưới đây rồi chạy lại script).
// Logo (góc dưới-trái) + QR (góc dưới-phải) do app vẽ theo logo / qr của khung.
// Chạy:  node scripts/make-frame-wedding-rose.js            → PNG + thumb + ghi/cập nhật mục khung trong flows/wedding/frames.json
//        node scripts/make-frame-wedding-rose.js --preview  → thêm docs/previews/wedding-rose-ln.png
const fs = require('fs'), path = require('path');
const { W, H, SANS, LOGO, rr, page, shoot } = require('./frame-svg-kit');

const ID = 'WD-B-rose-ln';
const DIR = 'C:/YoungBooth-Frames/flows/wedding';
const FILE = 'rose-ln';
const PAPER = '#f8f6f3';
const SERIF = '"YB Serif", Georgia, serif', SCRIPT = '"Great Vibes", cursive';
const WINE = '#8e1f2f';

// ---------------------------------------------------------------- bố cục (px in thật, 300 dpi)
const SLOTS = [{ x: 120, y: 170, w: 960, h: 640, radius: 16 }, { x: 120, y: 834, w: 960, h: 640, radius: 16 }];
const LOGO_BOX = { src: 'file:///C:/YoungBooth-Frames/logo.png', x: 40, y: 1700, h: 64 };
const QR = { size: 110, label: false, at: [{ x: 1032, y: 1632 }] };   // ô trắng 132×132, cách mép 36
// Ô chữ (thứ tự = thứ tự vẽ; chữ nối "&" mờ vẽ trước để 2 tên đè lên)
const TEXTS = [
  { id: 'mono1', label: 'Chữ lồng – chữ cái 1', value: 'L', x: 588, y: 128, size: 124, ff: SERIF, weight: '600', color: WINE, align: 'right' },
  { id: 'monoConn', label: 'Chữ lồng – chữ nối', value: '&', x: 603, y: 112, size: 50, ff: SERIF, weight: '600', color: WINE, align: 'center' },
  { id: 'mono2', label: 'Chữ lồng – chữ cái 2', value: 'N', x: 612, y: 150, size: 124, ff: SERIF, weight: '600', color: WINE, align: 'left' },
  { id: 'conn', label: 'Chữ nối 2 tên', value: '&', x: 600, y: 1655, size: 170, ff: SCRIPT, color: '#e4c7c2', align: 'center' },
  { id: 'name1', label: 'Tên thứ nhất', value: 'Hoàng Long', x: 140, y: 1585, size: 96, ff: SCRIPT, color: '#9b2335', align: 'left', fit: 560 },
  { id: 'name2', label: 'Tên thứ hai', value: 'Ngọc Nhi', x: 540, y: 1700, size: 96, ff: SCRIPT, color: '#9b2335', align: 'left', fit: 470 },
  { id: 'date', label: 'Ngày cưới', value: '10.11.2026', x: 1164, y: 1606, size: 30, ff: SANS, weight: '600', color: '#6e4b4b', align: 'right', ls: 2, fit: 300 },
];

// ---------------------------------------------------------------- hoạ tiết
let seed = 10112026;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);

function paperTexture() {                 // vân giấy nổi: đường cong mờ + viền sáng lệch 2px
  let out = '';
  for (let i = 0; i < 26; i++) {
    const y = rnd() * H, a = 40 + rnd() * 90, x0 = -50, x1 = W + 50;
    const d = `M${x0} ${y.toFixed(0)} C${(W * .3).toFixed(0)} ${(y - a).toFixed(0)} ${(W * .6).toFixed(0)} ${(y + a).toFixed(0)} ${x1} ${(y - a * .4).toFixed(0)}`;
    out += `<path d="${d}" fill="none" stroke="#e6e0d8" stroke-width="3"/><path d="${d}" transform="translate(0 3)" fill="none" stroke="#ffffff" stroke-width="2"/>`;
  }
  return `<rect width="${W}" height="${H}" fill="${PAPER}"/><g opacity=".55">${out}</g>`;
}

const PAL = {
  red: ['#c23a4a', '#8e1f2f', '#e57b85'], pink: ['#f2b6bd', '#d9808c', '#fbdde0'], blush: ['#f6d3d3', '#e6aab0', '#fdeceb'],
};
function rose(cx, cy, r, tone = 'red', op = 1) {   // hoa hồng màu nước: cánh ngoài + nụ xoáy
  const [mid, dark, light] = PAL[tone];
  const id = `rg${Math.round(cx)}_${Math.round(cy)}`;
  const outer = Array.from({ length: 6 }, (_, i) => {
    const a = i * 60 + rnd() * 20;
    return `<ellipse cx="0" cy="${-r * .52}" rx="${r * .55}" ry="${r * .5}" transform="rotate(${a.toFixed(0)})" fill="url(#${id})"/>`;
  }).join('');
  const swirl = `<path d="M${r * .05} 0 C${r * .3} ${-r * .35} ${-r * .38} ${-r * .38} ${-r * .3} ${r * .05} C${-r * .22} ${r * .4} ${r * .4} ${r * .36} ${r * .42} ${-r * .05}
      C${r * .44} ${-r * .5} ${-r * .5} ${-r * .58} ${-r * .55} 0" fill="none" stroke="${dark}" stroke-width="${r * .07}" stroke-linecap="round" opacity=".75"/>`;
  return `<defs><radialGradient id="${id}" cx=".5" cy=".7" r=".8"><stop offset="0" stop-color="${mid}"/><stop offset="1" stop-color="${light}"/></radialGradient></defs>
    <g transform="translate(${cx} ${cy})" opacity="${op}">${outer}<circle r="${r * .5}" fill="${mid}"/><circle r="${r * .32}" fill="${dark}" opacity=".55"/>${swirl}</g>`;
}
function leaf(x, y, len, rot, op = 1, col = '#6f8a5a') {
  return `<g transform="translate(${x} ${y}) rotate(${rot})" opacity="${op}"><path d="M0 0 C${len * .3} ${-len * .28} ${len * .75} ${-len * .22} ${len} 0 C${len * .75} ${len * .22} ${len * .3} ${len * .28} 0 0Z" fill="${col}"/>
    <path d="M2 0 H${len * .9}" stroke="#4f6a3e" stroke-width="1.5" opacity=".6"/></g>`;
}
function fern(x, y, len, rot, op) {      // lá dương xỉ hồng mờ (góc trái trên)
  const leaves = Array.from({ length: 9 }, (_, i) => leaf(len * (i + 1) / 10, 0, len * .22, (i % 2 ? 50 : -50), 1, '#e9b9bf')).join('');
  return `<g transform="translate(${x} ${y}) rotate(${rot})" opacity="${op}"><path d="M0 0 H${len}" stroke="#e1a7ae" stroke-width="3"/>${leaves}</g>`;
}

function flowers() {
  return `<g filter="url(#soft)">`
    // góc trên-trái: chùm hồng phấn mờ + dương xỉ
    + fern(150, 30, 260, 70, .55) + leaf(40, 210, 90, -60, .35, '#c9a0a6')
    + rose(70, 70, 95, 'blush', .55) + rose(175, 40, 60, 'blush', .45) + rose(30, 190, 55, 'pink', .4)
    // góc trên-phải: bó hồng đỏ + hồng, lá xanh
    + leaf(1010, 90, 90, 160) + leaf(1120, 210, 80, 100) + leaf(1170, 40, 70, -30) + leaf(990, 30, 70, 200, .8)
    + rose(1045, 70, 52, 'pink') + rose(1135, 115, 62, 'red') + rose(1170, 210, 40, 'pink', .9) + rose(1085, 30, 38, 'red', .9)
    // mép phải giữa: hồng mờ
    + rose(1170, 980, 70, 'blush', .4) + leaf(1140, 1060, 70, 120, .3, '#c9a0a6')
    // mép trái dưới + góc dưới-trái: hồng đỏ + lá
    + rose(40, 1300, 60, 'blush', .4)
    + leaf(95, 1650, 80, -10) + leaf(20, 1530, 80, -80) + leaf(60, 1690, 60, 40, .8) + fern(10, 1500, 160, -40, .45)
    + rose(48, 1610, 54, 'red') + rose(18, 1675, 34, 'pink') + rose(95, 1560, 30, 'pink', .9)
    + `</g>`;
}

function frameLayer() {
  const holes = SLOTS.map((s) => rr(s.x, s.y, s.w, s.h, s.radius)).join(' ');
  const shadow = SLOTS.map((s) => `<rect x="${s.x - 4}" y="${s.y - 2}" width="${s.w + 8}" height="${s.h + 10}" rx="${s.radius + 4}" fill="#000" opacity=".22" filter="url(#sh)"/>`).join('');
  const edge = SLOTS.map((s) => `<rect x="${s.x - 1.5}" y="${s.y - 1.5}" width="${s.w + 3}" height="${s.h + 3}" rx="${s.radius + 1}" fill="none" stroke="#ffffff" stroke-width="3"/>`).join('');
  return `<defs><filter id="sh" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="9"/></filter>
      <filter id="soft"><feGaussianBlur stdDeviation=".8"/></filter>
      <mask id="m"><rect width="${W}" height="${H}" fill="#fff"/><path d="${holes}" fill="#000"/></mask></defs>
    <g mask="url(#m)">${paperTexture()}${shadow}${edge}${flowers()}</g>`;
}

// ---------------------------------------------------------------- thumb / preview: ảnh giả + chữ + logo + QR mẫu (giống app vẽ)
function sample() {
  const ph = SLOTS.map((s) => `<rect x="${s.x}" y="${s.y}" width="${s.w}" height="${s.h}" rx="${s.radius}" fill="url(#ph)"/>
    <circle cx="${s.x + s.w / 2}" cy="${s.y + s.h * .42}" r="${s.h * .16}" fill="#a6a6a6"/>
    <path d="M${s.x + s.w / 2 - s.h * .3} ${s.y + s.h} V${s.y + s.h * .78} a${s.h * .2} ${s.h * .2} 0 0 1 ${s.h * .2} ${-s.h * .2} H${s.x + s.w / 2 + s.h * .1} a${s.h * .2} ${s.h * .2} 0 0 1 ${s.h * .2} ${s.h * .2} V${s.y + s.h}Z" fill="#a6a6a6"/>`).join('');
  const txt = TEXTS.map((t) => `<text x="${t.x}" y="${t.y}" text-anchor="${{ left: 'start', right: 'end' }[t.align] || 'middle'}" font-family='${t.ff}'
    font-weight="${t.weight || 400}" font-size="${t.size}" letter-spacing="${t.ls || 0}" fill="${t.color}">${t.value}</text>`).join('');
  const logo = fs.existsSync(LOGO) ? `<image href="file:///${LOGO}" x="${LOGO_BOX.x}" y="${LOGO_BOX.y}" height="${LOGO_BOX.h}" width="${LOGO_BOX.h * 3.13}"/>` : '';
  const q = QR.at[0], tile = QR.size + 2 * Math.round(QR.size * .1);
  const qr = `<rect x="${q.x}" y="${q.y}" width="${tile}" height="${tile}" rx="16" fill="#fff" stroke="rgba(0,0,0,.12)" stroke-width="2"/>
    <text x="${q.x + tile / 2}" y="${q.y + tile / 2 + 10}" text-anchor="middle" font-family='${SANS}' font-weight="800" font-size="28" fill="#111">QR</text>`;
  return { under: `<defs><linearGradient id="ph" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9d9d9"/><stop offset="1" stop-color="#bdbdbd"/></linearGradient></defs>${ph}`, over: txt + logo + qr };
}

// ---------------------------------------------------------------- ghi PNG + frames.json
const frame = frameLayer(), S = sample();
shoot(page(frame, W), path.join(DIR, FILE + '.png'), W);
shoot(page(S.under + frame + S.over, 300), path.join(DIR, FILE + '-thumb.png'), 300);
if (process.argv.includes('--preview')) {
  const out = path.join(__dirname, '..', 'docs', 'previews', 'wedding-rose-ln.png');
  shoot(page(S.under + frame + S.over, W), out, W);
  console.log('preview →', path.resolve(out));
}

const entry = {
  id: ID, name: 'Cưới Hoa Hồng – L&N', mode: 'B', photos: 2,
  canvas: { w: W, h: H }, slots: SLOTS, paper: '4x6', noRotate: false,
  background: PAPER, overlay: FILE + '.png', thumb: FILE + '-thumb.png',
  logo: LOGO_BOX, qr: QR, textGroup: 'wd-rose-ln',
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
} else list.push(entry);
fs.writeFileSync(jf, JSON.stringify(list, null, 2));
console.log('frame →', DIR, '(' + list.length + ' khung trong frames.json)');
