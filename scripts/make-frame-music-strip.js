#!/usr/bin/env node
// Khung Nhật Ký "Music Player – Than Chì" (#21, gốc: D:\03.Analytics\photo-strip-demo.html của chủ app).
// Bản gốc là 1 dải 2×6 (280px CSS) → bản in: tờ 4×6 dọc 1200×1800 = 2 dải 2×6 giống nhau, cắt ở x = 600 (bố cục chuẩn Nhật Ký).
// Toạ độ ô ảnh / dải dưới đọc thẳng từ PRINT_STD.layouts.C trong renderer/config.js (sinh bởi scripts/print_std.py) → luôn khớp app.
// PNG chỉ chứa: nền than chì, bo góc ô ảnh, huy hiệu sóng âm xanh trong góc ô, ♥, thanh tiến trình + giờ, nút ⏮ ⏸ ⏭.
//   Logo · tên bài (dòng chính) · nghệ sĩ + ngày (dòng phụ) · QR do APP vẽ (drawStdBand) — không nằm trong PNG.
// Chạy:  node scripts/make-frame-music-strip.js            → C:/YoungBooth-Frames/std/C-music-strip.png + -thumb.png
//        node scripts/make-frame-music-strip.js --preview  → thêm docs/previews/khung-21-music-strip.png (ảnh giả + chữ mẫu + QR mẫu)
// Khai báo khung: scripts/frame_sets.py (external) + scripts/print_std.py (màu, nhóm chữ 'music-strip', stripInk).
const { P, L, W, H, SANS, rr, today, build } = require('./frame-svg-kit');

// PHẢI khớp C-music-strip trong scripts/print_std.py (COLORS, STRIP_INK) / renderer/config.js
const BG = '#343538', INK = '#ffffff', STRIP_INK = '#4a4b4f';
const GREEN = '#1DB954', SUBTLE = '#A7A7A7', BAR = '#535353';
const RADIUS = 24;                     // bo góc ô ảnh (bản gốc 12px CSS × 2)
// Chữ mẫu cho thumb / preview — giống texts[] nhóm 'music-strip' (ô ngày trống = hôm nay)
const SAMPLE = { ink: INK, stripInk: STRIP_INK, title: 'Khoảnh khắc của chúng ta', sub: `YoungBooth · ${today()}` };

// ---------------------------------------------------------------- lớp khung (in thật)
function badge(s) {                    // huy hiệu sóng âm: viên xanh 52×28, 5 vạch đen, cách góc dưới-phải ô 16px
  const bw = 52, bh = 28, x = s.x + s.w - 16 - bw, y = s.y + s.h - 16 - bh, cy = y + bh / 2;
  const bars = [8, 16, 12, 18, 10].map((h, i) => `<rect x="${x + 8 + i * 8}" y="${cy - h / 2}" width="4" height="${h}" rx="2" fill="#000"/>`).join('');
  return `<rect x="${x}" y="${y}" width="${bw}" height="${bh}" rx="${bh / 2}" fill="${GREEN}"/>${bars}`;
}

function player(b) {                   // phần trình phát trong 1 dải: ♥ · thanh tiến trình + giờ · nút điều khiển
  const [x, , w] = b.rect, t = b.text;
  // ♥ bên phải hàng tên bài (chữ app căn giữa dải)
  const hs = 30, hx = x + w - hs, hy = t.cy - 20 - hs / 2;
  const heart = `<path transform="translate(${hx} ${hy}) scale(${hs / 24})" fill="${GREEN}"
    d="M12 21 C5 15.5, 2 12, 2 8 A5 5 0 0 1 12 6 A5 5 0 0 1 22 8 C22 12, 19 15.5, 12 21 Z"/>`;
  // thanh tiến trình nằm giữa dòng phụ và hàng logo/QR, giờ 2 đầu
  const py = b.qr.y - 15, bx0 = x + 52, bx1 = x + w - 52, fx = bx0 + (bx1 - bx0) * 0.38;
  const time = (s, tx, anchor) => `<text x="${tx}" y="${py + 6}" text-anchor="${anchor}" font-family='${SANS}' font-weight="600" font-size="17" fill="${SUBTLE}">${s}</text>`;
  const bar = `<rect x="${bx0}" y="${py - 3}" width="${bx1 - bx0}" height="6" rx="3" fill="${BAR}"/>
    <rect x="${bx0}" y="${py - 3}" width="${fx - bx0}" height="6" rx="3" fill="${INK}"/><circle cx="${fx}" cy="${py}" r="8" fill="${INK}"/>`
    + time('1:24', x, 'start') + time('3:45', x + w, 'end');
  // ⏮ ⏸ ⏭ ở khoảng trống giữa logo (trái) và QR (phải)
  const logoEnd = b.logo.x + b.logo.h * P.logoAR, cx = (logoEnd + b.qr.x) / 2, cy = b.qr.y + (b.qr.size + 2 * b.qr.pad) / 2;
  const k = 9;                          // nửa chiều cao icon ⏮ / ⏭
  const prev = `<rect x="${cx - 52}" y="${cy - k}" width="4" height="${2 * k}" fill="${INK}"/><path d="M${cx - 34} ${cy - k}V${cy + k}L${cx - 48} ${cy}Z" fill="${INK}"/>`;
  const next = `<rect x="${cx + 48}" y="${cy - k}" width="4" height="${2 * k}" fill="${INK}"/><path d="M${cx + 34} ${cy - k}V${cy + k}L${cx + 48} ${cy}Z" fill="${INK}"/>`;
  const play = `<circle cx="${cx}" cy="${cy}" r="22" fill="${INK}"/>
    <rect x="${cx - 8}" y="${cy - 9}" width="5" height="18" fill="#000"/><rect x="${cx + 3}" y="${cy - 9}" width="5" height="18" fill="#000"/>`;
  return heart + bar + prev + play + next;
}

function frameLayer() {
  // nền than chì có lỗ bo góc đúng ô ảnh (evenodd) → ảnh khách in đủ, góc ô bo tròn như bản gốc
  const holes = L.slots.map((s) => rr(s.x, s.y, s.w, s.h, RADIUS)).join(' ');
  const paper = `<path fill="${BG}" fill-rule="evenodd" d="M0 0H${W}V${H}H0Z ${holes}"/>`;
  return paper + L.slots.map(badge).join('') + L.bands.map(player).join('');
}

const BGR = `<rect width="${W}" height="${H}" fill="${BG}"/>`;
build({ id: 'C-music-strip', frame: frameLayer(), underlay: BGR, sample: SAMPLE, preview: 'khung-21-music-strip.png' });
