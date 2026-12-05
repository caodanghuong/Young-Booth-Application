// Dùng chung cho các khung Nhật Ký vẽ bằng SVG + Chrome headless (make-frame-music-strip.js, make-frame-meow.js…).
// Toạ độ ô ảnh / dải dưới đọc từ PRINT_STD.layouts.C trong renderer/config.js (sinh bởi scripts/print_std.py) → luôn khớp app.
const fs = require('fs'), path = require('path'), os = require('os'), { execFileSync } = require('child_process');

const CFG = require(path.join(__dirname, '..', 'renderer', 'config.js'));
const P = CFG.printStd, L = P.layouts.C;
const W = L.canvas.w, H = L.canvas.h;
const OUT_DIR = 'C:/YoungBooth-Frames/std';
const FONTS_CSS = 'file:///' + path.join(__dirname, '..', 'renderer', 'fonts', 'fonts.css').replace(/\\/g, '/');
const LOGO = 'C:/YoungBooth-Frames/logo.png';
const SANS = '"Be Vietnam Pro", Arial, sans-serif';

const p2 = (n) => String(n).padStart(2, '0');
function today() { const d = new Date(); return `${p2(d.getDate())} . ${p2(d.getMonth() + 1)} . ${d.getFullYear()}`; }

// Đường bo góc (dùng làm lỗ ô ảnh với fill-rule evenodd)
const rr = (x, y, w, h, r) => `M${x + r} ${y}H${x + w - r}A${r} ${r} 0 0 1 ${x + w} ${y + r}V${y + h - r}A${r} ${r} 0 0 1 ${x + w - r} ${y + h}`
  + `H${x + r}A${r} ${r} 0 0 1 ${x} ${y + h - r}V${y + r}A${r} ${r} 0 0 1 ${x + r} ${y}Z`;

// Ô ảnh giả (người mẫu xám) — giống make_thumb của print_std.py
function photoLayer() {
  return `<defs><linearGradient id="ph" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9d9d9"/><stop offset="1" stop-color="#bdbdbd"/></linearGradient></defs>`
    + L.slots.map((s) => {
      const u = Math.min(s.w, s.h), cx = s.w / 2, cy = s.h * 0.62;
      return `<svg x="${s.x}" y="${s.y}" width="${s.w}" height="${s.h}" overflow="hidden"><rect width="${s.w}" height="${s.h}" fill="url(#ph)"/>
        <circle cx="${cx}" cy="${cy - u * 0.2}" r="${u * 0.16}" fill="#a6a6a6"/>
        <rect x="${cx - u * 0.3}" y="${cy}" width="${u * 0.6}" height="${u * 0.6}" rx="${u * 0.2}" fill="#a6a6a6"/></svg>`;
    }).join('');
}

// Phần app vẽ lúc in (drawStdBand): viền dải, logo, 2 dòng chữ, QR — chỉ cho thumb / preview
function sampleLayer({ ink, stripInk, title, sub }) {
  const strips = L.strips.map((s) => `<rect x="${s.x + s.border / 2}" y="${s.y + s.border / 2}" width="${s.w - s.border}" height="${s.h - s.border}"
    rx="10" fill="none" stroke="${stripInk || ink}" stroke-width="${s.border}"/>`).join('');
  const logoOk = fs.existsSync(LOGO);
  const bands = L.bands.map((b) => {
    const t = b.text, block = t.title + (sub ? P.lineGap + t.sub : 0), y0 = t.cy - block / 2;
    const tile = b.qr.size + 2 * b.qr.pad;
    const logo = logoOk ? `<image href="file:///${LOGO}" x="${b.logo.x}" y="${b.logo.y}" height="${b.logo.h}" width="${b.logo.h * P.logoAR}"/>` : '';
    return logo
      + `<text x="${t.cx}" y="${y0 + t.title * 0.78}" text-anchor="middle" font-family='${P.titleFont}' font-weight="600" font-size="${t.title}" fill="${ink}">${title}</text>`
      + (sub ? `<text x="${t.cx}" y="${y0 + t.title + P.lineGap + t.sub * 0.8}" text-anchor="middle" font-family='${P.subFont}' font-weight="600" font-size="${t.sub}" letter-spacing="2" fill="${ink}">${sub}</text>` : '')
      + `<rect x="${b.qr.x}" y="${b.qr.y}" width="${tile}" height="${tile}" rx="8" fill="#fff" stroke="rgba(0,0,0,.15)" stroke-width="2"/>`
      + `<text x="${b.qr.x + tile / 2}" y="${b.qr.y + tile / 2 + 10}" text-anchor="middle" font-family='${SANS}' font-weight="800" font-size="28" fill="#111">QR</text>`;
  }).join('');
  return strips + bands;
}

function page(layers, outW) {
  const outH = outW * H / W;
  return `<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="${FONTS_CSS}">
<style>html,body{margin:0;background:transparent;overflow:hidden}svg{display:block}</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" width="${outW}" height="${outH}" viewBox="0 0 ${W} ${H}">${layers}</svg>
<script>/* tham chiếu font để Chrome tải trước khi chụp */document.fonts.load("600 22px 'Be Vietnam Pro'", "ăâêôơưđ");
document.fonts.load("800 22px 'Be Vietnam Pro'");document.fonts.load("600 22px 'YB Serif'", "ăâêôơưđ");
document.fonts.load("400 22px 'Patrick Hand'");</script></body></html>`;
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
  if (fs.existsSync(outFile)) fs.rmSync(outFile);
  execFileSync(findBrowser(), ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
    '--force-device-scale-factor=1', '--default-background-color=00000000', '--virtual-time-budget=5000',
    `--user-data-dir=${path.join(tmp, 'profile')}`, `--window-size=${outW},${Math.round(outW * H / W)}`,
    `--screenshot=${path.resolve(outFile)}`, 'file:///' + src.replace(/\\/g, '/')], { stdio: 'ignore' });
  fs.rmSync(tmp, { recursive: true, force: true });
  if (!fs.existsSync(outFile)) throw new Error('Chụp thất bại: ' + outFile);
}

// Ghi PNG khung (in thật) + thumb 300px + (--preview) ảnh xem trước cỡ thật vào docs/previews.
// frame = SVG lớp khung; underlay = SVG vẽ dưới ảnh giả trên thumb/preview (vd nền); sample = chữ mẫu cho thumb.
function build({ id, frame, underlay = '', sample, preview }) {
  const full = underlay + photoLayer() + frame + sampleLayer(sample);
  shoot(page(frame, W), path.join(OUT_DIR, id + '.png'), W);
  shoot(page(full, 300), path.join(OUT_DIR, id + '-thumb.png'), 300);
  if (preview && process.argv.includes('--preview')) {
    const out = path.join(__dirname, '..', 'docs', 'previews', preview);
    shoot(page(full, W), out, W);
    console.log('preview →', path.resolve(out));
  }
  console.log('frame →', OUT_DIR + '/' + id + '.png');
}

module.exports = { P, L, W, H, SANS, LOGO, rr, today, page, shoot, build };
