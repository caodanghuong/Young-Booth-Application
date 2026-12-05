#!/usr/bin/env node
// Khung Nhật Ký "Báo Cũ – The Daily Moments" (#23, gốc: ảnh khung dải báo cũ chủ app gửi 12/11/2026).
// Ảnh gốc là 1 dải 2×6 (nghiêng, nền ca-rô dính sẵn, ô ảnh không đúng 3:2) → VẼ LẠI dạng vector trên bố cục chuẩn Nhật Ký:
//   tờ 4×6 dọc 1200×1800 = 2 dải 2×6 giống nhau, cắt ở x = 600; ô ảnh / dải dưới lấy từ PRINT_STD.layouts.C (frame-svg-kit.js).
// PNG chứa: giấy báo ngà có vết ố + chữ báo mờ, viền ô ảnh nổi màu kem, 2 mảnh băng dính giấy, kẹp giấy, cành hoa trắng,
//   cuộn phim, khung "măng-sét" (2 vạch kép) ở dải dưới, mã vạch + "VOL : 01" giữa logo và QR.
//   Tên báo "THE DAILY MOMENTS" (dòng chính) + "special edition · ngày" (dòng phụ), logo, QR, viền dải do APP vẽ (drawStdBand).
// Chạy:  node scripts/make-frame-daily.js            → C:/YoungBooth-Frames/std/C-daily.png + -thumb.png
//        node scripts/make-frame-daily.js --preview  → thêm docs/previews/khung-23-daily-moments.png
// Khai báo khung: scripts/frame_sets.py (external) + scripts/print_std.py (màu, nhóm chữ 'daily').
const { L, W, H, today, rr, build } = require('./frame-svg-kit');

// PHẢI khớp C-daily trong scripts/print_std.py (COLORS) / renderer/config.js
const PAPER = '#efe6d2', INK = '#1f1a14', NEWS = '#6f6656', RIM = '#fbf8ef', RIM_EDGE = '#b8ab92';
const SERIF = '"Noto Serif", "YB Serif", Georgia, serif';
const SAMPLE = { ink: INK, title: 'THE DAILY MOMENTS', sub: `special edition · ${today()}` };

// số ngẫu nhiên có hạt giống → lần chạy nào cũng ra cùng 1 hình
let seed = 20261112;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);

// ---------------------------------------------------------------- giấy báo: nền ngà, vết ố, chữ báo mờ
const WORDS = ('the moment of a day when we laughed and the city slept under quiet rain news from every '
  + 'corner adain other edition morning gazette photo story letters weekly spring summer special old times '
  + 'remember us together film memory page column herald daily notes').split(' ');
function newsText(x0, y0, x1, y1, size) {
  let out = '';
  for (let y = y0 + size; y < y1; y += size * 1.25) {
    let line = '', len = 0;
    while (len < (x1 - x0) / (size * 0.52)) { const w = WORDS[Math.floor(rnd() * WORDS.length)]; line += w + ' '; len += w.length + 1; }
    out += `<text x="${x0}" y="${y.toFixed(1)}" font-family='${SERIF}' font-size="${size}" fill="${NEWS}">${line}</text>`;
  }
  return out;
}
function paper() {
  const stains = Array.from({ length: 26 }, () => {
    const x = rnd() * W, y = rnd() * H, r = 40 + rnd() * 120;
    return `<circle cx="${x.toFixed(0)}" cy="${y.toFixed(0)}" r="${r.toFixed(0)}" fill="#c9a86e" opacity="${(0.05 + rnd() * 0.08).toFixed(2)}" filter="url(#blur)"/>`;
  }).join('');
  // chữ báo: cỡ nhỏ khắp tờ, thêm vài "tít" to nằm nghiêng ở lề
  const heads = [['ient', 40, 700, 90], ['Spe', 58, 1260, -90], ['On', 1150, 520, 90], ['ther', 640, 980, -90]]
    .map(([t, x, y, r]) => `<text transform="translate(${x} ${y}) rotate(${r})" font-family='${SERIF}' font-weight="700" font-size="44" fill="${NEWS}" opacity=".55">${t}</text>`).join('');
  return `<rect width="${W}" height="${H}" fill="${PAPER}"/>${stains}
    <g opacity=".26">${newsText(0, 0, W, H, 17)}</g>${heads}`;
}

// ---------------------------------------------------------------- hoạ tiết
function tape(cx, cy, w, h, rot) {      // băng dính giấy: mép răng cưa 2 đầu, hơi trong
  const j = (x, side) => Array.from({ length: 7 }, (_, i) => `${x + (i % 2 ? side * 5 : 0)},${-h / 2 + i * h / 6}`).join(' ');
  const pts = `${j(-w / 2, -1)} ${j(w / 2, 1).split(' ').reverse().join(' ')}`;
  return `<g transform="translate(${cx} ${cy}) rotate(${rot})"><polygon points="${pts}" fill="#c8b48e" opacity=".88"/>
    <polygon points="${pts}" fill="none" stroke="#a8936b" stroke-width="1.5" opacity=".6"/>
    <path d="M${-w / 2 + 10} ${-h / 4} H${w / 2 - 14}" stroke="#fff" stroke-width="3" opacity=".25"/></g>`;
}
function clip(cx, cy) {                 // kẹp giấy dọc
  return `<g transform="translate(${cx} ${cy})" fill="none" stroke-linecap="round">
    <path d="M-6 30 V-34 A10 10 0 0 1 14 -34 V36 A14 14 0 0 1 -14 36 V-24" stroke="#5c5c5c" stroke-width="5"/>
    <path d="M-6 30 V-34 A10 10 0 0 1 14 -34 V36 A14 14 0 0 1 -14 36 V-24" stroke="#d9d9d9" stroke-width="2"/></g>`;
}
function flower(cx, cy, r) {            // hoa trắng 5 cánh, nhuỵ vàng nhạt
  const petals = Array.from({ length: 5 }, (_, i) => `<ellipse cx="0" cy="${-r * .55}" rx="${r * .42}" ry="${r * .6}" transform="rotate(${i * 72 + 10})"/>`).join('');
  return `<g transform="translate(${cx} ${cy})"><g fill="#fffdf6" stroke="#cfc6b1" stroke-width="1.5">${petals}</g>
    <circle r="${r * .22}" fill="#e8d79a"/><circle r="${r * .1}" fill="#b89b4a"/></g>`;
}
function sprig(x, y) {                  // cành hoa mọc từ đáy lên, nghiêng sang phải
  const stem = `<path d="M${x} ${y} C${x + 10} ${y - 120} ${x - 10} ${y - 220} ${x + 6} ${y - 330}" fill="none" stroke="#4f6b3a" stroke-width="4" stroke-linecap="round"/>
    <path d="M${x + 4} ${y - 150} C${x + 30} ${y - 190} ${x + 40} ${y - 220} ${x + 44} ${y - 250}" fill="none" stroke="#4f6b3a" stroke-width="3" stroke-linecap="round"/>`;
  const leaves = [[0, -60, -35], [6, -110, 30], [-4, -200, -40], [8, -260, 35], [30, -200, 50]]
    .map(([dx, dy, r]) => `<ellipse cx="${x + dx}" cy="${y + dy}" rx="7" ry="20" transform="rotate(${r} ${x + dx} ${y + dy})" fill="#6c8a4f"/>`).join('');
  const fl = [[6, -330, 26], [44, -252, 22], [-4, -210, 20], [18, -150, 22], [-10, -95, 18], [12, -40, 20]]
    .map(([dx, dy, r]) => flower(x + dx, y + dy, r)).join('');
  const buds = [[22, -300], [-14, -270], [30, -110]].map(([dx, dy]) => `<circle cx="${x + dx}" cy="${y + dy}" r="5" fill="#fffdf6" stroke="#cfc6b1"/>`).join('');
  return stem + leaves + buds + fl;
}
function film(cx, cy, rot, n = 4) {     // đoạn phim âm bản nghiêng
  const fw = 62, w = n * fw + 10, h = 66;
  const holes = Array.from({ length: n * 3 }, (_, i) => [-w / 2 + 8 + i * (w - 16) / (n * 3)])
    .map(([x]) => `<rect x="${x}" y="${-h / 2 + 5}" width="9" height="7" rx="1.5" fill="#fff"/><rect x="${x}" y="${h / 2 - 12}" width="9" height="7" rx="1.5" fill="#fff"/>`).join('');
  const frames = Array.from({ length: n }, (_, i) => `<rect x="${-w / 2 + 8 + i * fw}" y="${-h / 2 + 16}" width="${fw - 8}" height="${h - 32}" fill="#3a3a3a"/>`).join('');
  return `<g transform="translate(${cx} ${cy}) rotate(${rot})"><rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}" fill="#151515"/>${holes}${frames}</g>`;
}
function barcode(x0, x1, y, h) {
  let x = x0, out = '';
  while (x < x1 - 2) { const bw = [2, 2, 3, 4, 2, 5][Math.floor(rnd() * 6)]; out += `<rect x="${x}" y="${y}" width="${bw}" height="${h}" fill="${INK}"/>`; x += bw + [2, 3, 2, 4][Math.floor(rnd() * 4)]; }
  return out;
}

// ---------------------------------------------------------------- lớp khung (in thật)
function stripDeco(k) {
  const s = L.slots.slice(k * 4, k * 4 + 4), b = L.bands[k];
  const x0 = s[0].x, x1 = s[0].x + s[0].w, [bx, by, bw, bh] = b.rect;
  // viền ô ảnh nổi (kem sáng + mép nâu xám) — nằm hẳn ngoài ô, không che ảnh
  const rims = s.map((o) => `<rect x="${o.x - 6}" y="${o.y - 6}" width="${o.w + 12}" height="${o.h + 12}" rx="8" fill="none" stroke="${RIM}" stroke-width="11"/>`
    + `<rect x="${o.x - 12}" y="${o.y - 12}" width="${o.w + 24}" height="${o.h + 24}" rx="11" fill="none" stroke="${RIM_EDGE}" stroke-width="1.5"/>`).join('');
  // măng-sét: miếng giấy sáng sau dòng chữ, vạch kép trên + dưới
  const rowY = b.qr.y, tile = b.qr.size + 2 * b.qr.pad;
  const mast = `<rect x="${bx - 8}" y="${by + 2}" width="${bw + 16}" height="${bh + 6}" fill="#f6efdf"/>
    <path d="M${bx} ${by + 8} H${bx + bw} M${bx} ${by + 13} H${bx + bw}" stroke="${INK}" stroke-width="2"/>
    <path d="M${bx} ${rowY - 12} H${bx + bw}" stroke="${INK}" stroke-width="2"/>`;
  const logoEnd = b.logo.x + b.logo.h * 3.13, mx0 = logoEnd + 14, mx1 = b.qr.x - 14;
  seed = 4242;                                                      // cùng mã vạch ở 2 dải
  const code = barcode(mx0, mx1, rowY + 26, 62)
    + `<text x="${(mx0 + mx1) / 2}" y="${rowY + 112}" text-anchor="middle" font-family='${SERIF}' font-size="16" letter-spacing="1" fill="${INK}">VOL : 01</text>`;
  return rims + mast + code;
}

// Hoạ tiết đè lên góc ô ảnh (giống bản gốc) — vẽ NGOÀI mặt nạ giấy
function cornerDeco(k) {
  const s = L.slots.slice(k * 4, k * 4 + 4), x0 = s[0].x, x1 = s[0].x + s[0].w;
  return tape(x0 + 22, s[0].y + 4, 120, 40, -24)                      // băng dính góc trên-trái ô 1
    + clip(x0 - 6, (s[1].y + s[1].h + s[2].y) / 2)                    // kẹp giấy mép trái, khe ô 2–3
    + tape(x1 - 38, s[2].y + s[2].h + 4, 110, 38, -28)                // băng dính góc dưới-phải ô 3
    + sprig(x0 + 26, s[3].y + s[3].h + 14)                            // cành hoa góc dưới-trái ô 4
    + film(x1 - 84, s[3].y + s[3].h - 52, -20, 3);                        // cuộn phim góc dưới-phải ô 4
}

function frameLayer() {
  const holes = L.slots.map((s) => rr(s.x, s.y, s.w, s.h, 6)).join(' ');
  const defs = `<defs><filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="30"/></filter>
    <mask id="paperMask"><rect width="${W}" height="${H}" fill="#fff"/><path d="${holes}" fill="#000"/></mask></defs>`;
  return defs + `<g mask="url(#paperMask)">${paper()}${[0, 1].map(stripDeco).join('')}</g>`
    + [0, 1].map(cornerDeco).join('');
}

build({ id: 'C-daily', frame: frameLayer(), sample: SAMPLE, preview: 'khung-23-daily-moments.png' });
