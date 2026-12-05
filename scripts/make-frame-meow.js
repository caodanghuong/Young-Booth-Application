#!/usr/bin/env node
// Khung Nhật Ký "Mèo Đen – Giấy Kẻ" (#22, gốc: ảnh khung dải "MEOW" chủ app gửi 12/11/2026).
// Ảnh gốc là 1 dải 2×6 (nghiêng, nền ca-rô dính sẵn, ô ảnh không đúng 3:2) → VẼ LẠI dạng vector trên bố cục chuẩn Nhật Ký:
//   tờ 4×6 dọc 1200×1800 = 2 dải 2×6 giống nhau, cắt ở x = 600; ô ảnh / dải dưới lấy từ PRINT_STD.layouts.C (frame-svg-kit.js).
// PNG chứa: giấy kem kẻ ô, viền đen ô ảnh, 3 chú mèo đen (nằm trên mép dải · ló đầu · nằm ngửa), 2 sao chấm bi, thẻ "CATS",
//   cá + vệt chấm (giữa logo và QR), 2 dấu chân mèo hai bên dòng chữ. Logo · chữ · QR · viền dải do APP vẽ (drawStdBand).
// Hoạ tiết đè nhẹ lên GÓC ô ảnh y như bản gốc (mèo nằm trên mép ô, sao ở góc ô).
// Chạy:  node scripts/make-frame-meow.js            → C:/YoungBooth-Frames/std/C-meow.png + -thumb.png
//        node scripts/make-frame-meow.js --preview  → thêm docs/previews/khung-22-meow.png
// Khai báo khung: scripts/frame_sets.py (external) + scripts/print_std.py (màu, nhóm chữ 'meow').
const { L, W, H, today, rr, build } = require('./frame-svg-kit');

// PHẢI khớp C-meow trong scripts/print_std.py (COLORS) / renderer/config.js
const PAPER = '#faf7ee', GRID = '#e4dfcf', INK = '#1a1a1a', CAT = '#141414';
const HAND = '"Patrick Hand", "Baloo 2", cursive';
const SAMPLE = { ink: INK, title: 'Meow Meow', sub: today() };

// ---------------------------------------------------------------- sticker: viền đen ngoài → viền trắng → hình đen (hợp nhất các khối)
// parts: [{ t: 'ellipse'|'circle'|'path'|'poly', a: {...thuộc tính}, w?: bề dày nét (khối dạng nét như đuôi, chân) }]
function el(p, extra) {
  const a = Object.entries(p.a).map(([k, v]) => `${k}="${v}"`).join(' ');
  const tag = p.t === 'poly' ? 'polygon' : p.t;
  return `<${tag} ${a} ${extra}/>`;
}
function sticker(parts, fill = CAT) {
  const pass = (color, grow, fillIt) => parts.map((p) => p.w
    ? el(p, `fill="none" stroke="${color}" stroke-width="${p.w + grow}" stroke-linecap="round" stroke-linejoin="round"`)
    : el(p, `fill="${fillIt ? color : 'none'}" stroke="${color}" stroke-width="${grow || 0.01}" stroke-linejoin="round"`)).join('');
  return pass(INK, 16, true) + pass('#ffffff', 11, true) + pass(fill, 0, true);
}
const eye = (x, y, r) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#fff"/><circle cx="${x + r * .15}" cy="${y + r * .1}" r="${r * .55}" fill="${CAT}"/>`
  + `<circle cx="${x + r * .35}" cy="${y - r * .25}" r="${r * .2}" fill="#fff"/>`;

// Mèo nằm sấp trên mép, nhìn phải, chân trước duỗi, đuôi buông xuống (hộp ~ -10..225 × 0..190)
function catLoaf() {
  return sticker([
    { t: 'path', a: { d: 'M30 78 C0 84 -6 120 4 186' }, w: 18 },           // đuôi buông
    { t: 'ellipse', a: { cx: 92, cy: 74, rx: 72, ry: 36 } },              // thân
    { t: 'circle', a: { cx: 160, cy: 58, r: 34 } },                       // đầu
    { t: 'poly', a: { points: '132,40 136,4 160,26' } },                  // tai
    { t: 'poly', a: { points: '164,26 190,6 192,44' } },
    { t: 'path', a: { d: 'M150 96 L218 98' }, w: 15 },                    // chân trước
  ]) + eye(150, 58, 8) + eye(173, 58, 8)
    + `<path d="M58 66 q24 -26 50 -2" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round"/>`
    + `<path d="M158 74 q3 4 6 0 q3 4 6 0" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"/>`;
}

// Mèo ló đầu qua mép (2 chân bám mép), đáy y = 80 (hộp ~ -22..172 × 0..92)
function catPeek() {
  return sticker([
    { t: 'path', a: { d: 'M10 80 C10 34 40 24 75 24 C110 24 140 34 140 80 Z' } },
    { t: 'poly', a: { points: '16,48 20,0 56,28' } },
    { t: 'poly', a: { points: '94,28 130,0 134,48' } },
    { t: 'ellipse', a: { cx: 0, cy: 82, rx: 20, ry: 11 } },
    { t: 'ellipse', a: { cx: 150, cy: 82, rx: 20, ry: 11 } },
  ]) + eye(52, 54, 12) + eye(98, 54, 12)
    + `<path d="M69 68 q3 4 6 0 q3 4 6 0" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"/>`
    + [[-8, 82], [8, 82], [142, 82], [158, 82]].map(([x, y]) => `<path d="M${x} ${y - 6} v8" stroke="#fff" stroke-width="2" stroke-linecap="round"/>`).join('');
}

// Mèo nằm ngửa, đầu bên trái, 2 chân giơ lên, đáy y ≈ 110 (hộp ~ -8..235 × 0..118)
function catBack() {
  return sticker([
    { t: 'path', a: { d: 'M160 74 C170 40 176 20 186 6' }, w: 18 },        // chân sau giơ
    { t: 'path', a: { d: 'M120 70 C126 50 130 40 136 32' }, w: 14 },       // chân trước giơ
    { t: 'path', a: { d: 'M200 92 C226 94 236 76 222 64' }, w: 12 },       // đuôi cong
    { t: 'ellipse', a: { cx: 124, cy: 84, rx: 86, ry: 28 } },             // thân
    { t: 'circle', a: { cx: 34, cy: 86, r: 28 } },                        // đầu
    { t: 'poly', a: { points: '10,72 -6,98 18,104' } },                   // tai (chĩa trái-xuống)
    { t: 'poly', a: { points: '22,110 14,118 42,114' } },
  ]) + `<path d="M22 82 q6 6 12 0 M40 82 q6 6 12 0" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round"/>`
    + `<path d="M150 82 a12 12 0 1 0 14 -10" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round"/>`;
}

// Sao chấm bi kiểu sticker
function star(cx, cy, r, rot = 0) {
  const pts = [];
  for (let i = 0; i < 10; i++) {
    const a = (rot - 90 + i * 36) * Math.PI / 180, rad = i % 2 ? r * .5 : r;
    pts.push(`${(cx + rad * Math.cos(a)).toFixed(1)},${(cy + rad * Math.sin(a)).toFixed(1)}`);
  }
  const P = pts.join(' ');
  const dots = [[-.3, -.15], [.15, -.3], [.3, .1], [-.1, .2], [0, -.02], [-.38, .22], [.12, .38]]
    .map(([dx, dy]) => `<circle cx="${cx + dx * r}" cy="${cy + dy * r}" r="${r * .05}" fill="${INK}"/>`).join('');
  return `<polygon points="${P}" fill="#fff" stroke="${INK}" stroke-width="18" stroke-linejoin="round"/>`
    + `<polygon points="${P}" fill="#fff" stroke="#fff" stroke-width="12" stroke-linejoin="round"/>`
    + `<polygon points="${P}" fill="${PAPER}" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/>` + dots;
}

// Thẻ "♥ CATS ♥" nghiêng
function catsTag(cx, cy) {
  return `<g transform="translate(${cx} ${cy}) rotate(-8)">
    <path d="M-40 -40 h60 M-30 -33 h70" stroke="${INK}" stroke-width="2.5" stroke-linecap="round"/>
    <rect x="-70" y="-24" width="140" height="48" rx="10" fill="#fff" stroke="${INK}" stroke-width="4"/>
    <rect x="-64" y="-18" width="128" height="36" rx="7" fill="none" stroke="${INK}" stroke-width="1.5"/>
    <text x="0" y="11" text-anchor="middle" font-family='${HAND}' font-size="32" fill="${INK}" letter-spacing="2">CATS</text>
    ${[-52, 52].map((x) => `<path transform="translate(${x} 0) scale(.42)" d="M0 10 C-12 2 -14 -8 -6 -10 C-2 -11 0 -8 0 -6 C0 -8 2 -11 6 -10 C14 -8 12 2 0 10Z" fill="${INK}"/>`).join('')}
  </g>`;
}

// Cá xám + vệt chấm
function fish(cx, cy) {
  return `<g transform="translate(${cx} ${cy})" stroke="${INK}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">
    <path d="M-34 0 C-20 -20 14 -20 26 0 C14 20 -20 20 -34 0Z" fill="#cfcfcf"/>
    <path d="M26 0 L44 -14 L42 0 L44 14Z" fill="#cfcfcf"/>
    <path d="M-12 -12 l14 24 M2 -14 l12 22 M-12 12 l14 -24 M2 14 l12 -22" stroke-width="1.5" fill="none"/>
    <circle cx="-22" cy="-3" r="3" fill="${INK}" stroke="none"/>
    ${[56, 66, 76, 86].map((x, i) => `<circle cx="${x}" cy="${[-2, 4, -4, 2][i]}" r="2.4" fill="${INK}" stroke="none"/>`).join('')}
  </g>`;
}

// Dấu chân mèo
function paw(cx, cy, s = 1) {
  return `<g transform="translate(${cx} ${cy}) scale(${s})" fill="${INK}">
    <ellipse cx="0" cy="6" rx="10" ry="8"/><ellipse cx="-11" cy="-6" rx="4" ry="5"/><ellipse cx="-4" cy="-12" rx="4" ry="5"/>
    <ellipse cx="4" cy="-12" rx="4" ry="5"/><ellipse cx="11" cy="-6" rx="4" ry="5"/></g>`;
}

// ---------------------------------------------------------------- lớp khung (in thật)
function stripDeco(k) {
  const s = L.slots.slice(k * 4, k * 4 + 4), b = L.bands[k], st = L.strips[k];
  const x0 = s[0].x, x1 = s[0].x + s[0].w;
  const outline = s.map((o) => `<rect x="${o.x - 2}" y="${o.y - 2}" width="${o.w + 4}" height="${o.h + 4}" rx="14" fill="none" stroke="${INK}" stroke-width="4"/>`).join('');
  const gap = (i) => (s[i].y + s[i].h + s[i + 1].y) / 2;           // tâm khe giữa ô i và i+1
  const logoEnd = b.logo.x + b.logo.h * 3.13, rowCy = b.qr.y + (b.qr.size + 2 * b.qr.pad) / 2;
  return outline
    + `<g transform="translate(${st.x + 10} 8) scale(.85)">${catLoaf()}</g>`              // mèo nằm mép trên, đuôi buông dọc viền trái
    + star(x1 - 42, s[0].y + s[0].h - 16, 42, 8)                                         // sao góc dưới-phải ô 1
    + `<g transform="translate(${x1 - 178} ${gap(1) - 82})">${catPeek()}</g>`             // mèo ló đầu, chân bám khe ô 2–3
    + star(x0 + 22, s[2].y + 10, 36, -12)                                                 // sao góc trên-trái ô 3
    + `<g transform="translate(${x0 - 8} ${gap(2) - 104})">${catBack()}</g>`              // mèo nằm ngửa trên khe ô 3–4
    + catsTag(x1 - 74, s[3].y + s[3].h - 22)                                              // thẻ CATS góc dưới-phải ô 4
    + fish((logoEnd + b.qr.x) / 2 - 22, rowCy)                                            // cá giữa logo và QR
    + paw(b.rect[0] + 18, b.text.cy - 10, 1.1) + paw(b.rect[0] + b.rect[2] - 18, b.text.cy - 10, 1.1);
}

function frameLayer() {
  const holes = L.slots.map((s) => rr(s.x, s.y, s.w, s.h, 12)).join(' ');
  const grid = `<defs><pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">
    <path d="M24 0H0V24" fill="none" stroke="${GRID}" stroke-width="1.5"/></pattern>
    <mask id="paperMask"><rect width="${W}" height="${H}" fill="#fff"/><path d="${holes}" fill="#000"/></mask></defs>`;
  const paper = `<g mask="url(#paperMask)"><rect width="${W}" height="${H}" fill="${PAPER}"/><rect width="${W}" height="${H}" fill="url(#grid)"/></g>`;
  return grid + paper + [0, 1].map(stripDeco).join('');
}

build({ id: 'C-meow', frame: frameLayer(), sample: SAMPLE, preview: 'khung-22-meow.png' });
