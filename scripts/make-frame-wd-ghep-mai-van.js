#!/usr/bin/env node
// Bước 1 của khung "Mai & Văn": chụp CHÍNH file HTML chủ app gửi (flows/wedding/src/mai-van-goc.html) ở 1200×1800,
// 2 lần — lòng ô ảnh đen (mv-k.png) và trắng (mv-w.png) — để make-frame-wd-ghep-mai-van.py tính độ trong suốt.
// Chỉ chèn CSS: ẩn toolbar / tên / ngày / QR mẫu, khung 1200×1800, ô ảnh rộng 858 (đúng 3:2 với chiều cao gốc).
// Chạy: node scripts/make-frame-wd-ghep-mai-van.js [thư mục ra]   (mặc định: thư mục tạm của hệ điều hành)
const fs = require('fs'), os = require('os'), path = require('path'), cp = require('child_process');
const SRC = 'C:/YoungBooth-Frames/flows/wedding/src/mai-van-goc.html';
const OUT = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), 'mai-van-'));
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const css = (bg) => `<style>body{padding:0!important;margin:0!important;background:transparent!important;display:block!important;min-height:0!important}
.toolbar{display:none!important}.frame{width:1200px!important;height:1800px!important;aspect-ratio:auto!important;box-shadow:none!important;border:0!important}
.photo{left:171px!important;width:858px!important;background:${bg}!important}.photo .hint{display:none!important}
.names,.date,.qr{visibility:hidden!important}</style>`;
const html = fs.readFileSync(SRC, 'utf8');
for (const [k, bg] of [['k', '#000'], ['w', '#fff']]) {
  const f = path.join(OUT, `mv-${k}.html`);
  fs.writeFileSync(f, html.replace('</head>', css(bg) + '</head>'));
  cp.spawnSync(CHROME, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1',
    '--default-background-color=00000000', '--virtual-time-budget=4000', '--window-size=1200,1800',
    '--screenshot=' + path.join(OUT, `mv-${k}.png`), 'file:///' + f.split(path.sep).join('/')]);
}
console.log(OUT);
