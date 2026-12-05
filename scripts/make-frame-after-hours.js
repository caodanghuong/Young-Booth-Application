#!/usr/bin/env node
// Khung Nhật Ký "After Hours – Nơ Bạc" (#25, gốc: ảnh khung dải "AFTER hours" chủ app gửi 12/11/2026).
// Ảnh gốc là 1 dải 5 ô (nghiêng, ô ảnh không đúng 3:2) → VẼ LẠI dạng vector trên bố cục chuẩn Nhật Ký (4 ô / dải):
//   tờ 4×6 dọc 1200×1800 = 2 dải 2×6 giống nhau, cắt ở x = 600; ô ảnh / dải dưới lấy từ PRINT_STD.layouts.C (frame-svg-kit.js).
// PNG chứa: giấy ngà có chữ viết tay mờ, viền ô ảnh, 2 nơ bạc, tim bạc phồng, tim nâu nét mảnh, sao 4 cánh bạc (sticker)
//   + sao đen hai bên dòng chữ, đường chỉ khâu nét đứt dọc lề trái, chữ "AFTER hours" (viết tay) giữa logo và QR.
//   Dòng chính + ngày, logo, QR, viền dải do APP vẽ (drawStdBand).
// Chạy:  node scripts/make-frame-after-hours.js            → C:/YoungBooth-Frames/std/C-after-hours.png + -thumb.png
//        node scripts/make-frame-after-hours.js --preview  → thêm docs/previews/khung-25-after-hours.png
// Khai báo khung: scripts/frame_sets.py (external) + scripts/print_std.py (màu, nhóm chữ 'after-hours').
const { L, W, H, SANS, today, rr, build } = require('./frame-svg-kit');

// PHẢI khớp C-after-hours trong scripts/print_std.py (COLORS) / renderer/config.js
const PAPER = '#f1e9da', INK = '#2b2520', BROWN = '#7a5444', SCRIPT_INK = '#9c8c76';
const SCRIPT = '"Great Vibes", "YB Script", cursive';
const SAMPLE = { ink: INK, title: 'After Hours', sub: today() };

let seed = 25112026;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);

// ---------------------------------------------------------------- giấy: chữ viết tay mờ khắp tờ
const WORDS = 'my dear love always yours tonight under the moon after hours we danced slowly forever and ever with you darling sweet letters remember'.split(' ');
function paper() {
  let t = '';
  for (let y = 40; y < H; y += 46) {
    let line = '', len = 0;
    while (len < 95) { const w = WORDS[Math.floor(rnd() * WORDS.length)]; line += w + ' '; len += w.length + 1; }
    t += `<text x="${-20 + rnd() * 30}" y="${y}" font-family='${SCRIPT}' font-size="30" fill="${SCRIPT_INK}" transform="rotate(-4 600 ${y})">${line}</text>`;
  }
  return `<rect width="${W}" height="${H}" fill="${PAPER}"/><g opacity=".2">${t}</g>`;
}

// ---------------------------------------------------------------- hoạ tiết bạc (dùng gradient kim loại)
const DEFS = `<linearGradient id="silver" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#fbfbfb"/><stop offset=".35" stop-color="#c9c9c9"/><stop offset=".55" stop-color="#8d8d8d"/>
    <stop offset=".75" stop-color="#e2e2e2"/><stop offset="1" stop-color="#a5a5a5"/></linearGradient>
  <radialGradient id="puff" cx=".38" cy=".32" r=".75"><stop offset="0" stop-color="#ffffff"/><stop offset=".4" stop-color="#d4d4d4"/>
    <stop offset=".8" stop-color="#8a8a8a"/><stop offset="1" stop-color="#bdbdbd"/></radialGradient>
  <filter id="drop" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="2" dy="4" stdDeviation="3" flood-color="#000" flood-opacity=".28"/></filter>`;

function bow(cx, cy, s, rot = 0, flip = 1) {   // nơ ruy băng bạc: 2 quai + nút + 2 đuôi buông dài
  const st = `fill="url(#silver)" stroke="#6f6f6f" stroke-width="${1.6 / s}" stroke-linejoin="round"`;
  return `<g transform="translate(${cx} ${cy}) rotate(${rot}) scale(${s * flip} ${s})" filter="url(#drop)">
    <path ${st} d="M-4 2 C-30 -30 -62 -26 -58 -6 C-55 10 -30 12 -4 2Z"/>
    <path ${st} d="M4 2 C30 -30 62 -26 58 -6 C55 10 30 12 4 2Z"/>
    <path d="M-10 -2 C-26 -14 -44 -14 -48 -6" fill="none" stroke="#7d7d7d" stroke-width="${1.4 / s}"/>
    <path d="M10 -2 C26 -14 44 -14 48 -6" fill="none" stroke="#7d7d7d" stroke-width="${1.4 / s}"/>
    <path ${st} d="M-4 6 C-14 30 -10 60 -26 96 L-16 100 C-2 66 -2 34 2 8Z"/>
    <path ${st} d="M4 6 C18 34 26 64 30 104 L40 100 C34 62 24 30 8 4Z"/>
    <ellipse ${st} cx="0" cy="2" rx="9" ry="8"/></g>`;
}
function puffHeart(cx, cy, s) {
  return `<path transform="translate(${cx} ${cy}) scale(${s})" filter="url(#drop)" fill="url(#puff)" stroke="#7a7a7a" stroke-width="${1.2 / s}"
    d="M0 9 C-11 1 -13 -7 -6 -9 C-3 -10 0 -7 0 -5 C0 -7 3 -10 6 -9 C13 -7 11 1 0 9Z"/>`;
}
function lineHeart(cx, cy, s, rot = 0) {
  return `<path transform="translate(${cx} ${cy}) rotate(${rot}) scale(${s})" fill="none" stroke="${BROWN}" stroke-width="${1.8 / s}" stroke-linejoin="round"
    d="M0 9 C-11 1 -13 -7 -6 -9 C-3 -10 0 -7 0 -5 C0 -7 3 -10 6 -9 C13 -7 11 1 0 9Z"/>`;
}
const SPARK = (rx, ry) => `M0 ${-ry} C${rx * .12} ${-ry * .2} ${rx * .2} ${-ry * .12} ${rx} 0 C${rx * .2} ${ry * .12} ${rx * .12} ${ry * .2} 0 ${ry}`
  + ` C${-rx * .12} ${ry * .2} ${-rx * .2} ${ry * .12} ${-rx} 0 C${-rx * .2} ${-ry * .12} ${-rx * .12} ${-ry * .2} 0 ${-ry}Z`;
function silverSpark(cx, cy, rx, ry) {   // sao 4 cánh bạc kiểu sticker (viền trắng)
  return `<g transform="translate(${cx} ${cy})"><path d="${SPARK(rx, ry)}" fill="#fff" stroke="#fff" stroke-width="10" stroke-linejoin="round" filter="url(#drop)"/>
    <path d="${SPARK(rx, ry)}" fill="url(#silver)" stroke="#6f6f6f" stroke-width="1.4"/></g>`;
}
const darkSpark = (cx, cy, r) => `<path transform="translate(${cx} ${cy})" d="${SPARK(r, r)}" fill="${INK}"/>`;

// ---------------------------------------------------------------- lớp khung (in thật)
function stripPaper(k) {                  // phần nằm dưới mặt nạ: viền ô, chỉ khâu, chữ "AFTER hours" ở hàng logo/QR
  const s = L.slots.slice(k * 4, k * 4 + 4), b = L.bands[k], x0 = s[0].x;
  const rims = s.map((o) => `<rect x="${o.x - 5}" y="${o.y - 5}" width="${o.w + 10}" height="${o.h + 10}" rx="8" fill="none" stroke="#fbf7ee" stroke-width="9"/>`
    + `<rect x="${o.x - 1}" y="${o.y - 1}" width="${o.w + 2}" height="${o.h + 2}" rx="6" fill="none" stroke="${INK}" stroke-width="2.5"/>`).join('');
  const gx = x0 - 14, gy0 = (s[0].y + s[0].h + s[1].y) / 2 + 30, gy1 = (s[2].y + s[2].h + s[3].y) / 2 - 20;
  const stitch = `<path d="M${gx} ${gy0} C${gx - 6} ${gy0 + 200} ${gx + 6} ${gy1 - 300} ${gx} ${gy1}" fill="none" stroke="${BROWN}" stroke-width="2" stroke-dasharray="8 7" opacity=".7"/>`;
  const logoEnd = b.logo.x + b.logo.h * 3.13, mx = (logoEnd + b.qr.x) / 2, cy = b.qr.y + (b.qr.size + 2 * b.qr.pad) / 2;
  const word = `<text x="${mx - 30}" y="${cy - 14}" text-anchor="middle" font-family='${SANS}' font-weight="700" font-size="15" letter-spacing="5" fill="${INK}">AFTER</text>
    <text x="${mx + 8}" y="${cy + 30}" text-anchor="middle" font-family='${SCRIPT}' font-size="52" fill="${BROWN}">hours</text>`;
  const [bx, by, bw, bh] = b.rect;                                  // giấy trơn sau dải chữ cho dễ đọc
  const patch = `<rect x="${bx - 10}" y="${by + 4}" width="${bw + 20}" height="${bh + 4}" rx="6" fill="${PAPER}" opacity=".85"/>`;
  return rims + stitch + patch + word;
}
function stripDeco(k) {                   // hoạ tiết nổi, đè nhẹ lên mép / góc ô như bản gốc
  const s = L.slots.slice(k * 4, k * 4 + 4), b = L.bands[k], x0 = s[0].x, x1 = s[0].x + s[0].w;
  const gap = (i) => (s[i].y + s[i].h + s[i + 1].y) / 2;
  return silverSpark(x1 - 20, s[0].y + 28, 22, 44)                    // sao bạc góc trên-phải ô 1
    + bow(x0 + 42, gap(0) - 6, 0.95, -6)                              // nơ bạc mép trái, khe ô 1–2
    + lineHeart(x1 + 2, s[1].y + s[1].h - 40, 1.25, 12)               // tim nâu góc dưới-phải ô 2
    + puffHeart(x0 + 2, gap(1), 1.7)                                  // tim bạc mép trái, khe ô 2–3
    + bow(x1 - 44, gap(2) - 6, 0.85, 8, -1)                           // nơ bạc mép phải, khe ô 3–4
    + lineHeart(x0 + 6, s[3].y + 60, 1, -10) + lineHeart(x0 + 4, s[3].y + s[3].h - 70, 1.2, 8)
    + silverSpark(x1 - 26, s[3].y + s[3].h - 40, 20, 40) + silverSpark(x1 - 2, s[3].y + s[3].h - 6, 9, 16)
    + darkSpark(b.rect[0] + 22, b.text.cy - 14, 15) + darkSpark(b.rect[0] + b.rect[2] - 22, b.text.cy - 14, 15)
    + darkSpark(b.rect[0] + b.rect[2] - 46, b.text.cy - 36, 8);
}

function frameLayer() {
  const holes = L.slots.map((s) => rr(s.x, s.y, s.w, s.h, 6)).join(' ');
  const defs = `<defs>${DEFS}<mask id="paperMask"><rect width="${W}" height="${H}" fill="#fff"/><path d="${holes}" fill="#000"/></mask></defs>`;
  return defs + `<g mask="url(#paperMask)">${paper()}${[0, 1].map(stripPaper).join('')}</g>` + [0, 1].map(stripDeco).join('');
}

build({ id: 'C-after-hours', frame: frameLayer(), sample: SAMPLE, preview: 'khung-25-after-hours.png' });
