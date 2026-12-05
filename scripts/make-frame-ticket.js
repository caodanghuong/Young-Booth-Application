#!/usr/bin/env node
// Khung Nhật Ký "Vé Hạnh Phúc – Ticket To Happiness" (#24, gốc: ảnh khung dải vé máy bay chủ app gửi 12/11/2026).
// Ảnh gốc là 1 dải 2×6 (nghiêng, ô ảnh không đúng 3:2) → VẼ LẠI dạng vector trên bố cục chuẩn Nhật Ký:
//   tờ 4×6 dọc 1200×1800 = 2 dải 2×6 giống nhau, cắt ở x = 600; ô ảnh / dải dưới lấy từ PRINT_STD.layouts.C (frame-svg-kit.js).
// PNG chứa: giấy vé màu kem, viền xám ô ảnh, tim nét mảnh ở góc ô, chữ dọc "A MOMENT IN TRANSIT" ở lề phải,
//   đường bay nét đứt (tim + máy bay) phía trên dòng chữ, ô "VALID FOR :" (4 lựa chọn) giữa logo và QR.
//   "TICKET TO HAPPINESS" (dòng chính) + ngày (dòng phụ), logo, QR, viền dải xám do APP vẽ (drawStdBand, stripInk).
// Chạy:  node scripts/make-frame-ticket.js            → C:/YoungBooth-Frames/std/C-ticket.png + -thumb.png
//        node scripts/make-frame-ticket.js --preview  → thêm docs/previews/khung-24-ticket.png
// Khai báo khung: scripts/frame_sets.py (external) + scripts/print_std.py (màu, STRIP_INK, nhóm chữ 'ticket').
const { L, W, H, SANS, today, rr, build } = require('./frame-svg-kit');

// PHẢI khớp C-ticket trong scripts/print_std.py (COLORS, STRIP_INK) / renderer/config.js
const PAPER = '#f4efe4', INK = '#1c1c1c', RIM = '#8f8a82', STRIP_INK = '#8f8a82';
const SAMPLE = { ink: INK, stripInk: STRIP_INK, title: 'TICKET TO HAPPINESS', sub: today() };

// ---------------------------------------------------------------- hoạ tiết
const HEART = 'M0 9 C-11 1 -13 -7 -6 -9 C-3 -10 0 -7 0 -5 C0 -7 3 -10 6 -9 C13 -7 11 1 0 9Z';
function heart(cx, cy, s, rot = 0) {      // tim nét mảnh, nền giấy (đè lên góc ô vẫn đọc được)
  return `<path transform="translate(${cx} ${cy}) rotate(${rot}) scale(${s})" d="${HEART}" fill="${PAPER}" stroke="${INK}" stroke-width="${1.6 / s}" stroke-linejoin="round"/>`;
}
function plane(cx, cy, s, rot) {          // máy bay nhìn từ trên, mũi hướng phải
  return `<path transform="translate(${cx} ${cy}) rotate(${rot}) scale(${s})" fill="${INK}"
    d="M14 0 C14 -2 12 -3 10 -3 L3 -3 L-5 -14 L-8 -14 L-3 -3 L-10 -3 L-13 -7 L-15 -7 L-13 0 L-15 7 L-13 7 L-10 3 L-3 3 L-8 14 L-5 14 L3 3 L10 3 C12 3 14 2 14 0Z"/>`;
}
function flightPath(x0, x1, y) {          // nét đứt lượn qua 1 vòng tim rồi tới máy bay
  const hx = x0 + (x1 - x0) * 0.55;
  return `<path d="M${x0} ${y + 6} C${x0 + 60} ${y + 12} ${hx - 60} ${y + 10} ${hx - 6} ${y + 2}
      C${hx - 24} ${y - 12} ${hx - 8} ${y - 22} ${hx} ${y - 10} C${hx + 8} ${y - 22} ${hx + 24} ${y - 12} ${hx + 6} ${y + 2}
      C${hx + 50} ${y + 8} ${x1 - 70} ${y + 4} ${x1 - 26} ${y - 2}"
    fill="none" stroke="${INK}" stroke-width="2" stroke-dasharray="7 6" stroke-linecap="round"/>` + plane(x1 - 12, y - 6, 1.1, -20);
}
function validFor(x0, x1, top) {          // ô chọn "VALID FOR :" — tick ô đầu
  const items = ['GOOD PEOPLE', 'GOOD FOOD', 'GOOD MEMORIES', 'ALL OF THE ABOVE'];
  const box = 11, lh = 21;
  let out = `<text x="${x0}" y="${top + 14}" font-family='${SANS}' font-weight="800" font-size="15" letter-spacing=".5" fill="${INK}">VALID FOR :</text>`;
  items.forEach((t, i) => {
    const y = top + 36 + i * lh;
    out += `<rect x="${x0 + 1}" y="${y - box + 1}" width="${box}" height="${box}" fill="none" stroke="${INK}" stroke-width="1.4"/>`
      + `<text x="${x0 + box + 7}" y="${y}" font-family='${SANS}' font-weight="500" font-size="12" fill="${INK}" textLength="${Math.min(x1 - x0 - box - 7, t.length * 7.6)}" lengthAdjust="spacingAndGlyphs">${t}</text>`;
  });
  const y = top + 36;
  return out + `<path d="M${x0 + 2} ${y - 5} L${x0 + 6} ${y} L${x0 + 15} ${y - 13}" fill="none" stroke="${INK}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>`;
}
function transit(x, y0, y1) {             // chữ dọc giữa 2 vạch ở lề phải
  const cy = (y0 + y1) / 2, half = 118;
  return `<path d="M${x} ${y0} V${cy - half - 16} M${x} ${cy + half + 16} V${y1}" stroke="${INK}" stroke-width="1.6"/>
    <text transform="translate(${x - 5} ${cy}) rotate(90)" text-anchor="middle" font-family='${SANS}' font-weight="600" font-size="14" letter-spacing="3" fill="${INK}">A MOMENT IN TRANSIT</text>`;
}

// ---------------------------------------------------------------- lớp khung (in thật)
function stripDeco(k) {
  const s = L.slots.slice(k * 4, k * 4 + 4), b = L.bands[k], st = L.strips[k];
  const x0 = s[0].x, x1 = s[0].x + s[0].w;
  const rims = s.map((o) => `<rect x="${o.x - 3}" y="${o.y - 3}" width="${o.w + 6}" height="${o.h + 6}" rx="9" fill="none" stroke="${RIM}" stroke-width="6"/>`
    + `<rect x="${o.x - 6}" y="${o.y - 6}" width="${o.w + 12}" height="${o.h + 12}" rx="11" fill="none" stroke="${INK}" stroke-width="1.2" opacity=".55"/>`).join('');
  const logoEnd = b.logo.x + b.logo.h * 3.13, mx0 = logoEnd + 12, mx1 = b.qr.x - 8;
  const rightMargin = (x1 + st.x + st.w - st.border) / 2;          // giữa mép ô và viền dải
  return rims
    + transit(rightMargin, s[2].y + 10, s[3].y + s[3].h - 10)
    + flightPath(x0 + 150, x1 - 6, b.rect[1] + 12)                   // đường bay ngay dưới ô 4, trên dòng chữ
    + validFor(mx0, mx1, b.qr.y + 8);
}
function cornerHearts(k) {                // tim ở góc ô (như bản gốc) — đè nhẹ lên mép ô
  const s = L.slots.slice(k * 4, k * 4 + 4), x0 = s[0].x, x1 = s[0].x + s[0].w;
  return heart(x0 - 4, s[0].y + s[0].h + 4, 1.6, -12) + heart(x1 + 2, s[1].y + s[1].h - 30, 1.3, 10)
    + heart(x0 - 2, s[2].y + s[2].h + 6, 1.8, -8) + heart(x0 - 6, s[3].y + s[3].h - 26, 1.4, -14);
}

function frameLayer() {
  const holes = L.slots.map((s) => rr(s.x, s.y, s.w, s.h, 6)).join(' ');
  const defs = `<defs><mask id="paperMask"><rect width="${W}" height="${H}" fill="#fff"/><path d="${holes}" fill="#000"/></mask></defs>`;
  return defs + `<g mask="url(#paperMask)"><rect width="${W}" height="${H}" fill="${PAPER}"/>${[0, 1].map(stripDeco).join('')}</g>`
    + [0, 1].map(cornerHearts).join('');
}

build({ id: 'C-ticket', frame: frameLayer(), sample: SAMPLE, preview: 'khung-24-ticket.png' });
