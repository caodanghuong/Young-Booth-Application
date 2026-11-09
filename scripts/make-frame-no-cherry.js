#!/usr/bin/env node
// Khung sự kiện cưới "Nơ Cherry" (khung #20, gốc: "Khung Khoảnh Khắc" của chủ app): tờ 6×4 NGANG 1800×1200, 1 ảnh lớn.
// Bản gốc là HTML/SVG 1500×1000 (SPEC-KHUNG-20-CUOI-NO-CHERRY.md) → ở đây nhân ×1.2 (1cqw = 18px), giữ nguyên nét SVG.
// Vẽ: dựng trang SVG 1800×1200 rồi chụp bằng Chrome/Edge headless (nền trong suốt) — nét nơ / cherry / chữ cong y bản gốc.
//      Giấy kem + ô ảnh khoét TRONG SUỐT (bo góc 54) → nơ 4 góc đè lên góc ô ảnh → cherry, "all for love", ruy băng, tim.
//      Ngày + 2 tên (config.js texts[]), logo + QR do app vẽ — không nằm trong PNG.
// Chạy:  node scripts/make-frame-no-cherry.js            → C:/YoungBooth-Frames/events/no-cherry/nc-n1.png + -thumb.png
//        node scripts/make-frame-no-cherry.js --preview  → thêm docs/previews/khung-20-no-cherry.png (ảnh giả + chữ mẫu + QR mẫu)
const fs = require('fs'), path = require('path'), os = require('os'), { execFileSync } = require('child_process');

const W = 1800, H = 1200;
const OUT_DIR = 'C:/YoungBooth-Frames/events/no-cherry';
const PREVIEW = path.join(__dirname, '..', 'docs', 'previews', 'khung-20-no-cherry.png');
const FONTS_CSS = 'file:///' + path.join(__dirname, '..', 'renderer', 'fonts', 'fonts.css').replace(/\\/g, '/');

const PAPER = '#F8F2E7', INK = '#7A1E22';
// PHẢI khớp EV-A-nc-n1 trong scripts/frame_sets.py / renderer/config.js
const SLOT = { x: 43, y: 60, w: 1714, h: 978, radius: 54 };
const QR = { x: 1576, y: 1058, size: 100 };            // ô trắng = size + 2×10% → 120×120, nằm dưới nơ góc phải
// logo.png (354×113) do APP vẽ lúc in (config.js logo) — góc dưới-trái, cùng tâm dọc với ô QR; PNG khung không chứa logo
const LOGO = { src: 'file:///C:/YoungBooth-Frames/logo.png', x: 50, y: 1076, h: 84 };
const SERIF = '"Cormorant Garamond", "YB Serif", Georgia, serif';
// Chữ ĐỘNG — giống hệt texts[] trong config.js (chỉ dùng để vẽ preview / thumb)
const TEXTS = [
  { id: 'date', value: '04.07.2026', x: 900, y: 35, size: 26, fit: 150, ls: 3, weight: '600' },
  { id: 'name1', value: 'Kim Ngân', x: 861, y: 1175, size: 50, fit: 215, weight: '600', align: 'right' },
  { id: 'name2', value: 'Khắc Bình', x: 939, y: 1175, size: 50, fit: 215, weight: '600', align: 'left' },
];

// ---------------------------------------------------------------- hình dùng lại (y nguyên index.html gốc)
const DEFS = `
  <symbol id="bow" viewBox="0 0 120 120" overflow="visible">
    <g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
      <path stroke-width="2.4" d="M26 22 C14 4, -2 8, 3 20 C7 30, 18 29, 26 22 Z"/>
      <path stroke-width="1.4" d="M7 15 C12 18, 19 20, 24 22"/>
      <path stroke-width="2.4" d="M30 22 C40 2, 58 6, 53 19 C49 29, 38 29, 30 22 Z"/>
      <path stroke-width="1.4" d="M49 13 C43 17, 36 20, 32 22"/>
      <ellipse cx="28" cy="23" rx="4.2" ry="5" fill="currentColor" stroke="none"/>
      <path stroke-width="2.4" d="M26 26 C18 38, 6 40, 8 54 C10 66, 2 72, 4 86 C6 98, 1 106, 3 118"/>
      <path stroke-width="1.4" d="M29 27 C22 40, 11 43, 12 55 C13 66, 6 73, 8 86 C9 96, 5 104, 6 112"/>
      <path stroke-width="2.4" d="M31 26 C42 34, 52 26, 64 28 C76 30, 82 22, 96 24 C106 26, 112 21, 120 22"/>
      <path stroke-width="1.4" d="M32 29 C43 38, 54 30, 65 31 C76 33, 84 26, 96 28 C104 29, 109 25, 114 26"/>
    </g>
  </symbol>
  <symbol id="cherry" viewBox="0 0 24 24">
    <path d="M12 3 C11 8, 8 11, 7 15 M12 3 C13 8, 16 11, 17 15" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
    <path d="M12 3 C15 1, 19 2, 20 4 C17 5, 14 5, 12 3 Z" fill="currentColor"/>
    <circle cx="7" cy="17.5" r="3.6" fill="currentColor"/>
    <circle cx="17" cy="17.5" r="3.6" fill="currentColor"/>
  </symbol>
  <symbol id="heart" viewBox="0 0 24 24">
    <path d="M12 21 C5 15.5, 2 12, 2 8 A5 5 0 0 1 12 6 A5 5 0 0 1 22 8 C22 12, 19 15.5, 12 21 Z" fill="currentColor"/>
  </symbol>
  <symbol id="ribbon" viewBox="0 0 64 44" overflow="visible">
    <g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
      <path stroke-width="1.8" d="M42 16 C34 2, 20 4, 24 14 C27 21, 36 21, 42 16 Z"/>
      <path stroke-width="1.1" d="M28 11 C33 13, 37 15, 40 16"/>
      <path stroke-width="1.8" d="M46 16 C54 3, 66 8, 62 17 C59 23, 51 21, 46 16 Z"/>
      <path stroke-width="1.1" d="M59 12 C55 14, 51 15, 48 16"/>
      <ellipse cx="44" cy="17" rx="2.6" ry="3.2" fill="currentColor" stroke="none"/>
      <path stroke-width="1.8" d="M42 20 C36 30, 26 24, 18 30 C10 36, 8 28, 1 34 C4 38, 8 38, 10 36"/>
      <path stroke-width="1.8" d="M46 20 C48 30, 42 34, 34 38 C30 40, 28 44, 30 46"/>
    </g>
  </symbol>`;

// ---------------------------------------------------------------- lớp khung (giấy + họa tiết cố định)
function frameLayer() {
  const { x, y, w, h, radius: r } = SLOT;
  // giấy kem có lỗ bo góc (evenodd) → ô ảnh trong suốt
  const paper = `<path fill="${PAPER}" fill-rule="evenodd" d="M0 0H${W}V${H}H0Z
    M${x + r} ${y}H${x + w - r}A${r} ${r} 0 0 1 ${x + w} ${y + r}V${y + h - r}A${r} ${r} 0 0 1 ${x + w - r} ${y + h}
    H${x + r}A${r} ${r} 0 0 1 ${x} ${y + h - r}V${y + r}A${r} ${r} 0 0 1 ${x + r} ${y}Z"/>`;
  // nơ 4 góc 180px (10cqw); nơ dưới cách đáy 10% → hộp nơ y 900..1080; 3 góc còn lại lật gương
  const B = 180, bb = H - 120;
  const bows = [`translate(0 0)`, `translate(${W} 0) scale(-1 1)`, `translate(0 ${bb}) scale(1 -1)`, `translate(${W} ${bb}) scale(-1 -1)`]
    .map((t) => `<use href="#bow" transform="${t}" width="${B}" height="${B}"/>`).join('');
  // cặp cherry 2 bên ngày (25px, tâm y = 26)
  const cs = 25, cy = 26 - cs / 2;
  const dateCherries = [900 - 104, 900 + 104].map((cx) => `<use href="#cherry" x="${cx - cs / 2}" y="${cy}" width="${cs}" height="${cs}"/>`).join('');
  // "all for love" chạy theo cung, rộng 25cqw = 450px, đáy cách mép dưới 5.4% → hộp 675..1125 × 1029..1135
  const sw = 450, sh = sw * 80 / 340, sk = sw / 340;
  const slogan = `<g transform="translate(${900 - sw / 2} ${H - 64.8 - sh}) scale(${sk})">
    <path id="arc" d="M62 74 Q170 14 278 74" fill="none"/>
    <use href="#cherry" x="30" y="40" width="28" height="28"/>
    <use href="#cherry" x="282" y="40" width="28" height="28"/>
    <text font-family="Great Vibes" font-size="44" fill="currentColor" stroke="currentColor" stroke-width=".9" text-anchor="middle" letter-spacing="1">
      <textPath href="#arc" startOffset="50%">all for love</textPath></text></g>`;
  // hàng tên (tâm y = 1159.5): [ruy băng] tên 1 ♥ tên 2 [ruy băng lật]; tên là chữ động, tim + ruy băng cố định
  const ry = 1159.5, rw = 97, rh = 66.6, hs = 34;
  const nameRow = `<use href="#heart" x="${900 - hs / 2}" y="${ry - hs / 2}" width="${hs}" height="${hs}"/>
    <use href="#ribbon" x="527" y="${ry - rh / 2}" width="${rw}" height="${rh}"/>
    <use href="#ribbon" transform="translate(${W} 0) scale(-1 1)" x="527" y="${ry - rh / 2}" width="${rw}" height="${rh}"/>`;
  // góc dưới-trái để trống cho LOGO (app vẽ logo.png lúc in), góc dưới-phải cho QR
  return paper + `<g color="${INK}">${bows}${dateCherries}${slogan}${nameRow}</g>`;
}

// ---------------------------------------------------------------- lớp xem trước (ảnh giả, chữ mẫu, QR mẫu) — chỉ cho preview / thumb
function photoLayer() {
  const { x, y, w, h, radius: r } = SLOT;
  return `<defs><linearGradient id="ph" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#cfc6bd"/><stop offset="1" stop-color="#9c8f86"/></linearGradient></defs>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="url(#ph)"/>
    <text x="${x + w / 2}" y="${y + h / 2 + 16}" text-anchor="middle" font-family="Be Vietnam Pro" font-weight="700" font-size="44" fill="rgba(0,0,0,.45)">ẢNH</text>`;
}

function sampleLayer() {
  const texts = TEXTS.map((t) => `<text x="${t.x}" y="${t.y}" text-anchor="${{ left: 'start', right: 'end' }[t.align] || 'middle'}"
    font-family='${SERIF}' font-weight="${t.weight}" font-size="${t.size}" letter-spacing="${t.ls || 0}" fill="${INK}">${t.value}</text>`).join('');
  const pad = Math.round(QR.size * 0.1), box = QR.size + pad * 2;
  const qr = `<rect x="${QR.x}" y="${QR.y}" width="${box}" height="${box}" rx="16" fill="#fff" stroke="rgba(0,0,0,.12)" stroke-width="2"/>
    <text x="${QR.x + box / 2}" y="${QR.y + box / 2 + 9}" text-anchor="middle" font-family="Be Vietnam Pro" font-weight="800" font-size="26" fill="#111">QR</text>`;
  const logo = `<image href="${LOGO.src}" x="${LOGO.x}" y="${LOGO.y}" height="${LOGO.h}" width="${LOGO.h * 354 / 113}"/>`;
  return texts + qr + logo;
}

function page(layers, outW) {
  const outH = outW * H / W;
  return `<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="${FONTS_CSS}">
<style>html,body{margin:0;background:transparent;overflow:hidden}svg{display:block}</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" width="${outW}" height="${outH}" viewBox="0 0 ${W} ${H}"><defs>${DEFS}</defs>${layers}</svg>
<script>/* tham chiếu mọi font để Chrome tải trước khi chụp */document.fonts.load("22px 'Great Vibes'");document.fonts.load("800 22px 'Be Vietnam Pro'");
document.fonts.load("600 22px 'Cormorant Garamond'", "ăâêôơưđ");</script></body></html>`;
}

function findBrowser() {
  const c = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'];
  const b = c.find((p) => fs.existsSync(p));
  if (!b) throw new Error('Không thấy Chrome / Edge để chụp khung');
  return b;
}

function shoot(html, outFile, outW) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'yb-frame-'));
  const src = path.join(tmp, 'frame.html');
  fs.writeFileSync(src, html);
  fs.mkdirSync(path.dirname(outFile), { recursive: true });
  execFileSync(findBrowser(), ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
    '--force-device-scale-factor=1', '--default-background-color=00000000', '--virtual-time-budget=5000',
    `--user-data-dir=${path.join(tmp, 'profile')}`, `--window-size=${outW},${Math.round(outW * H / W)}`,
    `--screenshot=${path.resolve(outFile)}`, 'file:///' + src.replace(/\\/g, '/')], { stdio: 'ignore' });
  fs.rmSync(tmp, { recursive: true, force: true });
  if (!fs.existsSync(outFile)) throw new Error('Chụp thất bại: ' + outFile);
}

const frame = frameLayer();
shoot(page(frame, W), path.join(OUT_DIR, 'nc-n1.png'), W);
shoot(page(photoLayer() + frame + sampleLayer(), 300), path.join(OUT_DIR, 'nc-n1-thumb.png'), 300);
if (process.argv.includes('--preview')) {
  shoot(page(photoLayer() + frame + sampleLayer(), W), PREVIEW, W);
  console.log('preview →', path.resolve(PREVIEW));
}
console.log('frame →', OUT_DIR);
