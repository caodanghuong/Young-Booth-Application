// ================== Young Booth configuration ==================
// Sửa file này để đổi thương hiệu, màu, filter, kiểu chụp, chế độ kiosk.
// LƯU Ý: file nằm trong app.asar → sửa xong phải đóng gói lại (build/cài lại) mới có hiệu lực.
// Ô chữ id 'date' để trống ('') = tự in ngày hôm nay.

// ---- Công thức ô ảnh dùng chung cho các bộ khung (bản Python tương đương trong scripts/make-frames.py) ----
// Nhật Ký: canvas 1200×1800, 2 dải 600 giống nhau (cắt x=600), 4 ảnh/dải → 8 ô (dải phải lặp i % 4).
function stripSlots({ top, bottom, side, gap, radius = 0, n = 4 }) {   // n = số ảnh mỗi dải
  const w = 600 - 2 * side, h = Math.floor((1800 - top - bottom - (n - 1) * gap) / n);
  const out = [];
  for (const ox of [0, 600]) for (let i = 0; i < n; i++) out.push({ x: ox + side, y: top + i * (h + gap), w, h, radius });
  return out;
}
// Dịu Dàng: canvas 1200×1800, lưới 2×2.
function grid2x2Slots({ top, bottom, side, gap, radius = 0 }) {
  const w = Math.floor((1200 - 2 * side - gap) / 2), h = Math.floor((1800 - top - bottom - gap) / 2);
  return [[0, 0], [1, 0], [0, 1], [1, 1]].map(([c, r]) => ({ x: side + c * (w + gap), y: top + r * (h + gap), w, h, radius }));
}

// ==== KHUNG MỚI cho nút "Chọn khung" — TỰ SINH bởi: py scripts/make-frames.py std config
// BẢN IN CHUẨN (YoungBooth_UI_Redesign_Spec.md mục 6, 11–13): mọi khung chung 1 bố cục — ô ảnh 3:2, dải dưới logo · chữ · QR.
// Nguồn: scripts/print_std.py (thông số, toạ độ, danh mục khung, nhóm chữ). Sửa ở đó rồi chạy lại, KHÔNG sửa tay khối này.
const PRINT_STD = { ratio: 1.5, pad: 36, gap: 12, band: 108, logoH: 59, qr: 96, qrPad: 5, title: 48, sub: 26, lineGap: 8, nk: { border: 6, inner: 12, logoH: 50, title: 40, sub: 22 }, logo: 'file:///C:/YoungBooth-Frames/logo.png', logoAR: 3.13, titleFont: '"YB Serif", Georgia, serif', subFont: '"Be Vietnam Pro", Arial, sans-serif', layouts: { A: { canvas: { w: 1800, h: 1200 }, slots: [{ x: 144, y: 36, w: 1512, h: 1008 }], bands: [{ logo: { x: 36, y: 1082, h: 59 }, qr: { x: 1658, y: 1058, size: 96, pad: 5 }, text: { cx: 900, cy: 1110, w: 1310, title: 48, sub: 26 }, rect: [36, 1056, 1728, 108] }], strips: [] }, B: { canvas: { w: 1200, h: 1800 }, slots: [{ x: 36, y: 59, w: 1128, h: 752 }, { x: 36, y: 869, w: 1128, h: 752 }], bands: [{ logo: { x: 36, y: 1682, h: 59 }, qr: { x: 1058, y: 1658, size: 96, pad: 5 }, text: { cx: 600, cy: 1710, w: 710, title: 48, sub: 26 }, rect: [36, 1656, 1128, 108] }], strips: [] }, C: { canvas: { w: 1200, h: 1800 }, slots: [{ x: 54, y: 54, w: 522, h: 348 }, { x: 54, y: 414, w: 522, h: 348 }, { x: 54, y: 774, w: 522, h: 348 }, { x: 54, y: 1134, w: 522, h: 348 }, { x: 624, y: 54, w: 522, h: 348 }, { x: 624, y: 414, w: 522, h: 348 }, { x: 624, y: 774, w: 522, h: 348 }, { x: 624, y: 1134, w: 522, h: 348 }], bands: [{ logo: { x: 54, y: 1668, h: 50 }, qr: { x: 470, y: 1640, size: 96, pad: 5 }, text: { cx: 315, cy: 1563, w: 522, title: 40, sub: 22 }, rect: [54, 1494, 522, 252] }, { logo: { x: 624, y: 1668, h: 50 }, qr: { x: 1040, y: 1640, size: 96, pad: 5 }, text: { cx: 885, cy: 1563, w: 522, title: 40, sub: 22 }, rect: [624, 1494, 522, 252] }], strips: [{ x: 36, y: 36, w: 558, h: 1728, border: 6 }, { x: 606, y: 36, w: 558, h: 1728, border: 6 }] }, F: { canvas: { w: 1800, h: 1200 }, slots: [{ x: 92, y: 36, w: 747, h: 498 }, { x: 962, y: 36, w: 747, h: 498 }, { x: 92, y: 546, w: 747, h: 498 }, { x: 962, y: 546, w: 747, h: 498 }], bands: [{ logo: { x: 36, y: 1082, h: 59 }, qr: { x: 1658, y: 1058, size: 96, pad: 5 }, text: { cx: 900, cy: 1110, w: 1310, title: 48, sub: 26 }, rect: [36, 1056, 1728, 108] }], strips: [] } } };
const FRAME_SETS = {
  A: [
      { id: 'A-default', name: 'Gallery Navy', std: 'A', textGroup: 'chung', background: '#1c2541', ink: '#c9a961', thumb: 'file:///C:/YoungBooth-Frames/std/A-default-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'A-clover-sage', name: 'Cỏ Bốn Lá – Sage', std: 'A', textGroup: 'clover-sage', background: '#c3d1ba', ink: '#3f5a36', overlay: 'file:///C:/YoungBooth-Frames/std/A-clover-sage.png', thumb: 'file:///C:/YoungBooth-Frames/std/A-clover-sage-thumb.png', texts: [{ id: 'line1', label: 'Chữ trước dấu nối', value: 'Yêu Thương', role: 'title' }, { id: 'sep', label: 'Ký tự nối', value: '+', role: 'title', conn: true }, { id: 'line2', label: 'Chữ sau dấu nối', value: 'Hạnh Phúc', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'A-cosmos', name: 'Cosmos – Tạp Chí', std: 'A', textGroup: 'cosmos', background: '#f4eefb', ink: '#3b2d4f', thumb: 'file:///C:/YoungBooth-Frames/std/A-cosmos-thumb.png', texts: [{ id: 'line1', label: 'Dòng chính – phần 1', value: 'Khoảnh khắc', role: 'title' }, { id: 'line2', label: 'Dòng chính – phần 2', value: 'có cá tính', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'A-cosmos-hero', name: 'Cosmos – Thả Nổi', std: 'A', textGroup: 'cosmos', background: '#f4f3f1', ink: '#111111', thumb: 'file:///C:/YoungBooth-Frames/std/A-cosmos-hero-thumb.png', texts: [{ id: 'line1', label: 'Dòng chính – phần 1', value: 'Khoảnh khắc', role: 'title' }, { id: 'line2', label: 'Dòng chính – phần 2', value: 'có cá tính', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'A-music-gray', name: 'Music Player – Xám', std: 'A', textGroup: 'music', background: '#6a6a6a', ink: '#ffffff', thumb: 'file:///C:/YoungBooth-Frames/std/A-music-gray-thumb.png', texts: [{ id: 'title', label: 'Tên bài hát', value: 'Khoảnh Khắc', role: 'title' }, { id: 'artist', label: 'Nghệ sĩ', value: 'Young Booth', role: 'sub' }] },
      { id: 'A-music-night', name: 'Music Player – Đêm Tím', std: 'A', textGroup: 'music', background: '#2a2238', ink: '#e8ddf0', thumb: 'file:///C:/YoungBooth-Frames/std/A-music-night-thumb.png', texts: [{ id: 'title', label: 'Tên bài hát', value: 'Khoảnh Khắc', role: 'title' }, { id: 'artist', label: 'Nghệ sĩ', value: 'Young Booth', role: 'sub' }] },
      { id: 'A-polaroid-love', name: 'Polaroid – I Love You', std: 'A', textGroup: 'polaroid-love', background: '#ffffff', ink: '#c8557a', thumb: 'file:///C:/YoungBooth-Frames/std/A-polaroid-love-thumb.png', texts: [{ id: 'caption', label: 'Dòng chính', value: 'i love you <3', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
  ],
  B: [
      { id: 'B-default', name: 'Ngọt Ngào Hồng', std: 'B', textGroup: 'chung', background: '#fbf1ee', ink: '#8c4a5a', thumb: 'file:///C:/YoungBooth-Frames/std/B-default-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'B-scrapbook', name: 'Scrapbook', std: 'B', textGroup: 'chung', background: '#faf6ef', ink: '#333333', thumb: 'file:///C:/YoungBooth-Frames/std/B-scrapbook-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'B-std-white', name: 'Save The Date – Trắng', std: 'B', textGroup: 'std-white', background: '#ffffff', ink: '#5a3a2e', thumb: 'file:///C:/YoungBooth-Frames/std/B-std-white-thumb.png', texts: [{ id: 'line1', label: 'Dòng chính – phần 1', value: 'Khoảnh Khắc', role: 'title' }, { id: 'line2', label: 'Dòng chính – phần 2', value: 'Đáng Nhớ', role: 'title' }, { id: 'tagline', label: 'Dòng phụ', value: 'SAVE THE DATE', role: 'sub' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
  ],
  C: [
      { id: 'C-default', name: 'Chocolate YoungBooth', std: 'C', textGroup: 'chung', background: '#f3ebdd', ink: '#5a3a2e', thumb: 'file:///C:/YoungBooth-Frames/std/C-default-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-std-white', name: 'Save The Date – Trắng', std: 'C', textGroup: 'std-white', background: '#ffffff', ink: '#5a3a2e', thumb: 'file:///C:/YoungBooth-Frames/std/C-std-white-thumb.png', texts: [{ id: 'line1', label: 'Dòng chính – phần 1', value: 'Khoảnh Khắc', role: 'title' }, { id: 'line2', label: 'Dòng chính – phần 2', value: 'Đáng Nhớ', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-clover-sage', name: 'Cỏ Bốn Lá – Sage', std: 'C', textGroup: 'clover-sage', background: '#c3d1ba', ink: '#3f5a36', overlay: 'file:///C:/YoungBooth-Frames/std/C-clover-sage.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-clover-sage-thumb.png', texts: [{ id: 'line1', label: 'Chữ trước dấu nối', value: 'Yêu Thương', role: 'title' }, { id: 'sep', label: 'Ký tự nối', value: '+', role: 'title', conn: true }, { id: 'line2', label: 'Chữ sau dấu nối', value: 'Hạnh Phúc', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-crystal-white', name: 'Pha Lê Trắng', std: 'C', textGroup: 'chung', background: '#ffffff', ink: '#3b2d4f', overlay: 'file:///C:/YoungBooth-Frames/std/C-crystal-white.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-crystal-white-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-black-stars', name: 'Ngôi Sao Đen', std: 'C', textGroup: 'chung', background: '#ffffff', ink: '#3b2d4f', overlay: 'file:///C:/YoungBooth-Frames/std/C-black-stars.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-black-stars-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-gold-stars', name: 'Sao Kim Tuyến', std: 'C', textGroup: 'chung', background: '#ffffff', ink: '#3b2d4f', overlay: 'file:///C:/YoungBooth-Frames/std/C-gold-stars.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-gold-stars-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-night-sky', name: 'Bầu Trời Sao', std: 'C', textGroup: 'chung', background: '#0b0b0d', ink: '#f7d774', overlay: 'file:///C:/YoungBooth-Frames/std/C-night-sky.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-night-sky-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-sunburst', name: 'Tia Nắng Pháo Hoa', std: 'C', textGroup: 'chung', background: '#f8eedb', ink: '#c8252b', overlay: 'file:///C:/YoungBooth-Frames/std/C-sunburst.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-sunburst-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-cosmos', name: 'Cosmos – Ngà', std: 'C', textGroup: 'cosmos', background: '#fbf3e9', ink: '#7a5a48', thumb: 'file:///C:/YoungBooth-Frames/std/C-cosmos-thumb.png', texts: [{ id: 'line1', label: 'Dòng chính – phần 1', value: 'Khoảnh khắc', role: 'title' }, { id: 'line2', label: 'Dòng chính – phần 2', value: 'có cá tính', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-cosmos-noir', name: 'Cosmos – Noir', std: 'C', textGroup: 'cosmos', background: '#0f0f0f', ink: '#f4f3f1', thumb: 'file:///C:/YoungBooth-Frames/std/C-cosmos-noir-thumb.png', texts: [{ id: 'line1', label: 'Dòng chính – phần 1', value: 'Khoảnh khắc', role: 'title' }, { id: 'line2', label: 'Dòng chính – phần 2', value: 'có cá tính', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-music-strip', name: 'Music Player – Than Chì', std: 'C', textGroup: 'music-strip', background: '#343538', ink: '#ffffff', stripInk: '#4a4b4f', overlay: 'file:///C:/YoungBooth-Frames/std/C-music-strip.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-music-strip-thumb.png', texts: [{ id: 'title', label: 'Tên bài hát', value: 'Khoảnh khắc của chúng ta', role: 'title' }, { id: 'artist', label: 'Nghệ sĩ', value: 'YoungBooth', role: 'sub' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-meow', name: 'Mèo Đen – Giấy Kẻ', std: 'C', textGroup: 'meow', background: '#faf7ee', ink: '#1a1a1a', overlay: 'file:///C:/YoungBooth-Frames/std/C-meow.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-meow-thumb.png', texts: [{ id: 'title', label: 'Dòng chính', value: 'Meow Meow', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-daily', name: 'Báo Cũ – The Daily Moments', std: 'C', textGroup: 'daily', background: '#efe6d2', ink: '#1f1a14', overlay: 'file:///C:/YoungBooth-Frames/std/C-daily.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-daily-thumb.png', texts: [{ id: 'title', label: 'Tên báo', value: 'THE DAILY MOMENTS', role: 'title' }, { id: 'tagline', label: 'Dòng phụ', value: 'special edition', role: 'sub' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-ticket', name: 'Vé Hạnh Phúc – Ticket To Happiness', std: 'C', textGroup: 'ticket', background: '#f4efe4', ink: '#1c1c1c', stripInk: '#8f8a82', overlay: 'file:///C:/YoungBooth-Frames/std/C-ticket.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-ticket-thumb.png', texts: [{ id: 'title', label: 'Dòng chính', value: 'TICKET TO HAPPINESS', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'C-after-hours', name: 'After Hours – Nơ Bạc', std: 'C', textGroup: 'after-hours', background: '#f1e9da', ink: '#2b2520', overlay: 'file:///C:/YoungBooth-Frames/std/C-after-hours.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-after-hours-thumb.png', texts: [{ id: 'title', label: 'Dòng chính', value: 'After Hours', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
  ],
  D: [
  ],
  F: [
      { id: 'F-default', name: 'Pastel Hàn Quốc', std: 'F', textGroup: 'chung', background: '#fbf3e9', ink: '#d86a8a', thumb: 'file:///C:/YoungBooth-Frames/std/F-default-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'F-crystal-white', name: 'Pha Lê Trắng', std: 'F', textGroup: 'chung', background: '#ffffff', ink: '#3b2d4f', overlay: 'file:///C:/YoungBooth-Frames/std/F-crystal-white.png', thumb: 'file:///C:/YoungBooth-Frames/std/F-crystal-white-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'F-crystal-pink', name: 'Pha Lê Hồng', std: 'F', textGroup: 'chung', background: '#ffffff', ink: '#8c4a5a', overlay: 'file:///C:/YoungBooth-Frames/std/F-crystal-pink.png', thumb: 'file:///C:/YoungBooth-Frames/std/F-crystal-pink-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'F-black-stars', name: 'Ngôi Sao Đen', std: 'F', textGroup: 'chung', background: '#ffffff', ink: '#3b2d4f', overlay: 'file:///C:/YoungBooth-Frames/std/F-black-stars.png', thumb: 'file:///C:/YoungBooth-Frames/std/F-black-stars-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'F-black-stars-dense', name: 'Ngôi Sao Dày', std: 'F', textGroup: 'chung', background: '#ffffff', ink: '#3b2d4f', overlay: 'file:///C:/YoungBooth-Frames/std/F-black-stars-dense.png', thumb: 'file:///C:/YoungBooth-Frames/std/F-black-stars-dense-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'F-gold-stars', name: 'Sao Kim Tuyến', std: 'F', textGroup: 'chung', background: '#ffffff', ink: '#3b2d4f', overlay: 'file:///C:/YoungBooth-Frames/std/F-gold-stars.png', thumb: 'file:///C:/YoungBooth-Frames/std/F-gold-stars-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'F-gold-stars-blush', name: 'Sao Kim Tuyến Hồng', std: 'F', textGroup: 'chung', background: '#fdeef0', ink: '#8c4a5a', overlay: 'file:///C:/YoungBooth-Frames/std/F-gold-stars-blush.png', thumb: 'file:///C:/YoungBooth-Frames/std/F-gold-stars-blush-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'F-night-sky', name: 'Bầu Trời Sao', std: 'F', textGroup: 'chung', background: '#0b0b0d', ink: '#f7d774', overlay: 'file:///C:/YoungBooth-Frames/std/F-night-sky.png', thumb: 'file:///C:/YoungBooth-Frames/std/F-night-sky-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'F-night-sky-violet', name: 'Bầu Trời Sao – Tím Đêm', std: 'F', textGroup: 'chung', background: '#140d2a', ink: '#e8ddf0', overlay: 'file:///C:/YoungBooth-Frames/std/F-night-sky-violet.png', thumb: 'file:///C:/YoungBooth-Frames/std/F-night-sky-violet-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'F-cosmos', name: 'Cosmos – Lưới', std: 'F', textGroup: 'cosmos', background: '#f4eefb', ink: '#3b2d4f', thumb: 'file:///C:/YoungBooth-Frames/std/F-cosmos-thumb.png', texts: [{ id: 'line1', label: 'Dòng chính – phần 1', value: 'Khoảnh khắc', role: 'title' }, { id: 'line2', label: 'Dòng chính – phần 2', value: 'có cá tính', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
  ],
};
// Thư viện khung SỰ KIỆN (có thêm trường mode). Chỉ hiện trong Luồng sự kiện khi sự kiện đang chạy chọn khung đó.
const EVENT_FRAMES = [
      { id: 'EV-C-orientation', mode: 'C', name: 'Orientation Day', std: 'C', textGroup: 'event-orientation', background: '#3fb6e8', ink: '#ffffff', overlay: 'file:///C:/YoungBooth-Frames/std/events/orientation/C-orientation.png', thumb: 'file:///C:/YoungBooth-Frames/std/events/orientation/C-orientation-thumb.png', texts: [{ id: 'title', label: 'Tên sự kiện', value: 'ORIENTATION', role: 'title' }, { id: 'title2', label: 'Chữ phụ tên sự kiện', value: 'day', role: 'title' }, { id: 'tagline', label: 'Khẩu hiệu', value: 'Future Starts Here', role: 'sub' }] },
      { id: 'EV-B-orientation', mode: 'B', name: 'Orientation Day', std: 'B', textGroup: 'event-orientation', background: '#3fb6e8', ink: '#ffffff', overlay: 'file:///C:/YoungBooth-Frames/std/events/orientation/B-orientation.png', thumb: 'file:///C:/YoungBooth-Frames/std/events/orientation/B-orientation-thumb.png', texts: [{ id: 'title', label: 'Tên sự kiện', value: 'ORIENTATION', role: 'title' }, { id: 'title2', label: 'Chữ phụ tên sự kiện', value: 'day', role: 'title' }, { id: 'tagline', label: 'Khẩu hiệu', value: 'Future Starts Here', role: 'sub' }] },
      { id: 'EV-A-cs-n1', mode: 'A', name: 'Cỏ Bốn Lá', std: 'A', textGroup: 'clover-sage', background: '#c3d1ba', ink: '#3f5a36', overlay: 'file:///C:/YoungBooth-Frames/std/events/co-bon-la/cs-n1.png', thumb: 'file:///C:/YoungBooth-Frames/std/events/co-bon-la/cs-n1-thumb.png', texts: [{ id: 'line1', label: 'Chữ trước dấu nối', value: 'Yêu Thương', role: 'title' }, { id: 'sep', label: 'Ký tự nối', value: '+', role: 'title', conn: true }, { id: 'line2', label: 'Chữ sau dấu nối', value: 'Hạnh Phúc', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'EV-B-rv-d2', mode: 'B', name: 'Đỏ Rượu Vang – 2 ảnh', std: 'B', textGroup: 'rv', background: '#6e0b16', ink: '#f5efe6', thumb: 'file:///C:/YoungBooth-Frames/std/events/ruou-vang/rv-d2-thumb.png', texts: [{ id: 'line1', label: 'Chữ 1', value: 'Love', role: 'title' }, { id: 'line2', label: 'Chữ 2', value: 'Forever', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }, { id: 'thanks', label: 'Lời cảm ơn', value: 'Thank You', role: 'sub' }] },
      { id: 'EV-A-rv-n1', mode: 'A', name: 'Đỏ Rượu Vang – 1 ảnh', std: 'A', textGroup: 'rv', background: '#6e0b16', ink: '#f5efe6', thumb: 'file:///C:/YoungBooth-Frames/std/events/ruou-vang/rv-n1-thumb.png', texts: [{ id: 'line1', label: 'Chữ 1', value: 'Love', role: 'title' }, { id: 'line2', label: 'Chữ 2', value: 'Forever', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }, { id: 'thanks', label: 'Lời cảm ơn', value: 'Thank You', role: 'sub' }] },
      { id: 'EV-A-lc-n1', mode: 'A', name: 'Chanh Vàng', std: 'A', textGroup: 'lc', background: '#fffdf7', ink: '#7a5a1e', overlay: 'file:///C:/YoungBooth-Frames/std/events/chanh-vang/lc-n1.png', thumb: 'file:///C:/YoungBooth-Frames/std/events/chanh-vang/lc-n1-thumb.png', texts: [{ id: 'mono', label: 'Dòng chính (vd chữ cái đầu)', value: 'Love', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'EV-F-lc-n3', mode: 'F', name: 'Chanh Vàng – 4 ảnh', std: 'F', textGroup: 'lc', background: '#fffdf7', ink: '#7a5a1e', overlay: 'file:///C:/YoungBooth-Frames/std/events/chanh-vang/lc-n3.png', thumb: 'file:///C:/YoungBooth-Frames/std/events/chanh-vang/lc-n3-thumb.png', texts: [{ id: 'mono', label: 'Dòng chính (vd chữ cái đầu)', value: 'Love', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'EV-A-bc-d1', mode: 'A', name: 'Báo Cũ – The Daily', std: 'A', textGroup: 'bc', background: '#efe7d3', ink: '#4e4434', thumb: 'file:///C:/YoungBooth-Frames/std/events/bao-cu/bc-d1-thumb.png', texts: [{ id: 'title', label: 'Tên báo', value: 'THE DAILY', role: 'title' }, { id: 'dateline', label: 'Dòng phụ', value: 'Ấn bản đặc biệt', role: 'sub' }] },
      { id: 'EV-B-pl-n2', mode: 'B', name: 'Polaroid Băng Dính', std: 'B', textGroup: 'pl', background: '#ffffff', ink: '#8c8680', thumb: 'file:///C:/YoungBooth-Frames/std/events/polaroid/pl-n2-thumb.png', texts: [{ id: 'caption', label: 'Dòng chính', value: 'Young Booth', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'EV-A-sv-n1', mode: 'A', name: 'Sao Vàng Nền Đen', std: 'A', textGroup: 'chung', background: '#0b0b0b', ink: '#f2c94c', overlay: 'file:///C:/YoungBooth-Frames/std/events/sao-vang/sv-n1.png', thumb: 'file:///C:/YoungBooth-Frames/std/events/sao-vang/sv-n1-thumb.png', texts: [{ id: 'title', label: 'Dòng chính (trống = tên khung)', value: '', role: 'title' }, { id: 'date', label: 'Dòng phụ: ngày (trống = hôm nay)', value: '', role: 'sub' }] },
      { id: 'EV-B-ht-d2', mode: 'B', name: 'Cưới Hoa Trắng – 2 ảnh dọc', std: 'B', textGroup: 'ht', background: '#f6f1e6', ink: '#3f5446', thumb: 'file:///C:/YoungBooth-Frames/std/events/hoa-trang/ht-d2-thumb.png', texts: [{ id: 'name1', label: 'Tên chú rể', value: 'MINH VIỆT', role: 'title' }, { id: 'conn', label: 'Chữ nối 2 tên', value: '&', role: 'title', conn: true }, { id: 'name2', label: 'Tên cô dâu', value: 'HÀ VY', role: 'title' }, { id: 'dd', label: 'Ngày (2 số)', value: '20', role: 'sub' }, { id: 'mm', label: 'Tháng (2 số)', value: '09', role: 'sub', sep: '.' }, { id: 'yy', label: 'Năm (2 số)', value: '26', role: 'sub', sep: '.' }, { id: 'thanks', label: 'Lời cảm ơn', value: 'Thank you for being part of our special day', role: 'sub' }] },
      { id: 'EV-A-nc-n1', mode: 'A', name: 'Cưới Nơ Cherry – 1 ảnh', std: 'A', textGroup: 'nc', background: '#f8f2e7', ink: '#7a1e22', thumb: 'file:///C:/YoungBooth-Frames/std/events/no-cherry/nc-n1-thumb.png', texts: [{ id: 'name1', label: 'Tên thứ nhất', value: 'Kim Ngân', role: 'title' }, { id: 'conn', label: 'Chữ nối 2 tên', value: '&', role: 'title', conn: true }, { id: 'name2', label: 'Tên thứ hai', value: 'Khắc Bình', role: 'title' }, { id: 'date', label: 'Ngày (trống = hôm nay)', value: '04.07.2026', role: 'sub' }] },
];
const FRAME_TEXT_GROUPS = {
  'chung': 'Khung thường (không có nhóm chữ riêng) (Khoảnh Khắc · Ngọt Ngào · Nhật Ký · Dịu Dàng)',
  'std-white': 'Khung Save The Date (Nhật Ký · Ngọt Ngào)',
  'clover-sage': 'Khung Cỏ Bốn Lá (Nhật Ký · Khoảnh Khắc)',
  'event-orientation': 'Khung Orientation Day (khung sự kiện)',
  'rv': 'Khung Đỏ Rượu Vang (khung sự kiện)',
  'lc': 'Khung Chanh Vàng (khung sự kiện)',
  'bc': 'Khung Báo Cũ (khung sự kiện)',
  'pl': 'Khung Polaroid (khung sự kiện)',
  'ht': 'Khung Cưới Hoa Trắng (khung sự kiện)',
  'nc': 'Khung Cưới Nơ Cherry (khung sự kiện)',
  'cosmos': 'Khung Cosmos (Khoảnh Khắc · Nhật Ký · Dịu Dàng)',
  'music': 'Khung Music Player (Khoảnh Khắc)',
  'music-strip': 'Khung Music Player dải (Nhật Ký)',
  'meow': 'Khung Mèo Đen (Nhật Ký)',
  'daily': 'Khung Báo Cũ The Daily Moments (Nhật Ký)',
  'ticket': 'Khung Vé Hạnh Phúc (Nhật Ký)',
  'after-hours': 'Khung After Hours (Nhật Ký)',
  'polaroid-love': 'Khung Polaroid Giấy Cũ (Khoảnh Khắc)',
};
// Chia Đôi đã gộp vào bản in chuẩn của Ngọt Ngào (tờ dọc) → id khung cũ trỏ sang khung mới.
const STD_ALIASES = { 'D-default': 'B-scrapbook', 'D-std-white': 'B-std-white' };
// ==== HẾT KHUNG MỚI (tự sinh)

// ==== KHUNG VẼ TAY — bố cục riêng (toạ độ ô ảnh / logo / QR của chính khung, KHÔNG theo bản in chuẩn).
// Nằm ngoài khối tự sinh nên chạy lại print_std.py không mất. Mỗi khung có script dựng PNG + in toạ độ ô ảnh.
// Nhật Ký: 8 ô = 4 ô dải trái rồi 4 ô dải phải (ảnh thứ i % 4), cắt đôi ở x = 600.
const CUSTOM_FRAMES = {
  A: [
    // Sao Xanh — scripts/make-frame-blue-stars.py (nguồn scripts/frame-src/blue-stars.png, đã xoá chữ giữ chỗ "Name Booth").
    // Ô ảnh ~1.68 (dẹt hơn 3:2) → ảnh cắt ~5% trên + dưới. Logo trái (chỗ chữ cũ) · QR giữa 2 ngôi sao nhỏ bên phải.
    { id: 'A-blue-stars', name: 'Sao Xanh', textGroup: 'chung', background: '#dbe8f7', showBrand: false, texts: [],
      canvas: { w: 1800, h: 1200 },
      slots: [{ x: 216, y: 121, w: 1366, h: 911, radius: 16 }],
      logo: { src: 'file:///C:/YoungBooth-Frames/logo.png', xs: [268], y: 1073, h: 59 },
      qr: { size: 96, label: false, at: [{ x: 1040, y: 1044 }] },
      overlay: 'file:///C:/YoungBooth-Frames/std/A-blue-stars.png', thumb: 'file:///C:/YoungBooth-Frames/std/A-blue-stars-thumb.png' },
    // Hoa Hồng Xanh — scripts/make-frame-blue-roses.py: DỰNG LẠI thành khung ngang từ thiết kế polaroid vuông
    // (scripts/frame-src/blue-roses.png), ô ảnh đúng 3:2. Logo · QR ở 2 khoảng trống của dải dưới.
    { id: 'A-blue-roses', name: 'Hoa Hồng Xanh', textGroup: 'chung', background: '#fbfaf9', showBrand: false, texts: [],
      canvas: { w: 1800, h: 1200 },
      slots: [{ x: 210, y: 115, w: 1380, h: 920 }],
      logo: { src: 'file:///C:/YoungBooth-Frames/logo.png', xs: [540], y: 1078, h: 59 },
      qr: { size: 96, label: false, at: [{ x: 1240, y: 1048 }] },
      overlay: 'file:///C:/YoungBooth-Frames/std/A-blue-roses.png', thumb: 'file:///C:/YoungBooth-Frames/std/A-blue-roses-thumb.png' },
  ],
  B: [
    // Old But Gold — scripts/make-frame-old-but-gold.py (nguồn scripts/frame-src/old-but-gold.png, đã xoá chữ giữ chỗ
    // "Name Booth"). 2 ô cao bằng nhau ~3:2; logo · QR ở vùng giấy dưới, giữa băng dính ca-rô và huy hiệu.
    { id: 'B-old-but-gold', name: 'Old But Gold', textGroup: 'chung', background: '#ead8bb', showBrand: false, texts: [],
      canvas: { w: 1200, h: 1800 },
      slots: [{ x: 105, y: 120, w: 989, h: 659, radius: 16 }, { x: 105, y: 878, w: 990, h: 660, radius: 16 }],
      logo: { src: 'file:///C:/YoungBooth-Frames/logo.png', xs: [470], y: 1641, h: 59 },
      qr: { size: 96, label: false, at: [{ x: 712, y: 1613 }] },
      overlay: 'file:///C:/YoungBooth-Frames/std/B-old-but-gold.png', thumb: 'file:///C:/YoungBooth-Frames/std/B-old-but-gold-thumb.png' },
    // Good Vibes (xanh chấm bi) — scripts/make-frame-good-vibes.py (nguồn scripts/frame-src/good-vibes.png, đã đúng 2:3).
    // Logo · QR giữa dải dưới, giữa ngôi sao (trái) và đám mây "Good Vibes" (phải).
    { id: 'B-good-vibes', name: 'Good Vibes – Xanh Chấm Bi', textGroup: 'chung', background: '#f7f7f5', showBrand: false, texts: [],
      canvas: { w: 1200, h: 1800 },
      slots: [{ x: 121, y: 141, w: 971, h: 647, radius: 16 }, { x: 118, y: 890, w: 975, h: 650, radius: 16 }],
      logo: { src: 'file:///C:/YoungBooth-Frames/logo.png', xs: [462], y: 1636, h: 59 },
      qr: { size: 96, label: false, at: [{ x: 675, y: 1607 }] },
      overlay: 'file:///C:/YoungBooth-Frames/std/B-good-vibes.png', thumb: 'file:///C:/YoungBooth-Frames/std/B-good-vibes-thumb.png' },
    // Love Me – Đỏ Rượu — scripts/make-frame-love-me-red.py (nguồn scripts/frame-src/love-me-red.png, đã đúng 2:3).
    // Dải dưới hẹp (~138px) → logo 50px + QR 92px (≈7.8 mm) để QR còn trong lề an toàn 36px; đặt ở 2 khoảng trống
    // giữa các ngôi sao / trái tim trên đường nét đứt.
    { id: 'B-love-me-red', name: 'Love Me – Đỏ Rượu', textGroup: 'chung', background: '#8e1b1f', showBrand: false, texts: [],
      canvas: { w: 1200, h: 1800 },
      slots: [{ x: 120, y: 252, w: 962, h: 641, radius: 16 }, { x: 96, y: 973, w: 1010, h: 675 }],
      logo: { src: 'file:///C:/YoungBooth-Frames/logo.png', xs: [290], y: 1682, h: 50 },
      qr: { size: 92, label: false, at: [{ x: 720, y: 1652 }] },
      overlay: 'file:///C:/YoungBooth-Frames/std/B-love-me-red.png', thumb: 'file:///C:/YoungBooth-Frames/std/B-love-me-red-thumb.png' },
  ],
  C: [
    // Valentine Ca-rô — scripts/make-frame-valentine.py (nguồn scripts/frame-src/valentine-gingham.png, đã xoá chữ
    // "Happy Valentine's Day!" + tên ở ô dưới). Logo trái · QR phải ở ô dưới, phía trên chiếc nơ.
    { id: 'C-valentine', name: 'Valentine Ca-rô', textGroup: 'chung', background: '#f7ebe2', showBrand: false, texts: [],
      canvas: { w: 1200, h: 1800 },
      slots: [
        { x: 74, y: 77, w: 450, h: 300, radius: 12 }, { x: 74, y: 433, w: 450, h: 300, radius: 12 },
        { x: 86, y: 788, w: 426, h: 284, radius: 12 }, { x: 68, y: 1129, w: 464, h: 309, radius: 12 },
        { x: 674, y: 77, w: 450, h: 300, radius: 12 }, { x: 674, y: 433, w: 450, h: 300, radius: 12 },
        { x: 686, y: 788, w: 426, h: 284, radius: 12 }, { x: 668, y: 1129, w: 464, h: 309, radius: 12 },
      ],
      logo: { src: 'file:///C:/YoungBooth-Frames/logo.png', xs: [140, 740], y: 1548, h: 50 },
      qr: { size: 96, label: false, at: [{ x: 418, y: 1515 }, { x: 1018, y: 1515 }] },
      overlay: 'file:///C:/YoungBooth-Frames/std/C-valentine.png', thumb: 'file:///C:/YoungBooth-Frames/std/C-valentine-thumb.png' },
  ],
  F: [
    // Âm Nhạc – Good Vibes — scripts/make-frame-music-vibes.py (nguồn scripts/frame-src/music-vibes.png, đã đúng 3:2).
    // Viền hẹp → QR nằm trên nhãn dán góc dưới phải (đã bỏ hộp cassette); logo 46px trên đường nét đứt giữa dải dưới.
    { id: 'F-music-vibes', name: 'Âm Nhạc – Good Vibes', textGroup: 'chung', background: '#e9d8bb', showBrand: false, texts: [],
      canvas: { w: 1800, h: 1200 },
      slots: [
        { x: 116, y: 58, w: 771, h: 513 }, { x: 913, y: 58, w: 771, h: 513 },
        { x: 115, y: 597, w: 772, h: 515, radius: 16 }, { x: 913, y: 598, w: 770, h: 513, radius: 16 },
      ],
      logo: { src: 'file:///C:/YoungBooth-Frames/logo.png', xs: [930], y: 1118, h: 46 },
      qr: { size: 96, label: false, at: [{ x: 1643, y: 1046 }] },
      overlay: 'file:///C:/YoungBooth-Frames/std/F-music-vibes.png', thumb: 'file:///C:/YoungBooth-Frames/std/F-music-vibes-thumb.png' },
    // Tem Thư Đỏ — scripts/make-frame-stamps-red.py (nguồn scripts/frame-src/stamps-red.png, đã xoá chữ giữ chỗ
    // "Name Booth"). Ô tem được nới cao (~1.65) + khe giữa 2 cột tem rộng ra: QR ở tâm khe, logo ở dải trên.
    { id: 'F-stamps-red', name: 'Tem Thư Đỏ', textGroup: 'chung', background: '#f3dcc6', showBrand: false, texts: [],
      canvas: { w: 1800, h: 1200 },
      slots: [
        { x: 143, y: 182, w: 616, h: 411, radius: 16 }, { x: 1041, y: 183, w: 615, h: 410, radius: 16 },
        { x: 143, y: 648, w: 615, h: 410, radius: 16 }, { x: 1041, y: 648, w: 615, h: 410, radius: 16 },
      ],
      logo: { src: 'file:///C:/YoungBooth-Frames/logo.png', xs: [900], y: 62, h: 59 },
      qr: { size: 96, label: false, at: [{ x: 850, y: 562 }] },
      overlay: 'file:///C:/YoungBooth-Frames/std/F-stamps-red.png', thumb: 'file:///C:/YoungBooth-Frames/std/F-stamps-red-thumb.png' },
  ],
};

// Khung đã bỏ (28/10/2026: mọi khung tờ ngang + ảnh ngang, Nhật Ký giữ dải dọc) → id thay thế.
// Cài đặt / sự kiện đã lưu id cũ vẫn mở đúng khung mới, không rơi về khung mặc định.
const FRAME_ALIASES = {
  'A-clover-sage-wide': 'A-clover-sage',
  'C-crystal-white-wide': 'C-crystal-white',
  'C-black-stars-wide': 'C-black-stars',
  'C-gold-stars-wide': 'C-gold-stars',
  'C-night-sky-wide': 'C-night-sky',
  'EV-A-cs-d1': 'EV-A-cs-n1',
  'EV-A-rv-d1': 'EV-A-rv-n1',
  'EV-A-lc-d1': 'EV-A-lc-n1',
  ...STD_ALIASES,
};

// Giá trị bản in chuẩn của 1 kiểu chụp (khung mặc định frames[0] cũng là khung chuẩn, nên đây chỉ để vẽ khung nét đứt
// ở màn Chụp và cho đoạn code đọc thẳng m.slots / m.canvas).
function stdMode(kind) {
  const L = PRINT_STD.layouts[kind];
  return { canvas: L.canvas, slots: L.slots, background: '#ffffff', showBrand: false, texts: [] };
}

const BOOTH_CONFIG = {
  brand: {
    title: 'YOUNG BOOTH',
    footer: 'YOUNG BOOTH',      // chữ in dưới khung ảnh
    tagline: 'Chụp ảnh theo phong cách của bạn', // dòng nhỏ dưới ngày
    subFooter: '',              // dòng phụ (vd: tên sự kiện). Trống = tự điền ngày.
    logoEmoji: '📸',
    accent1: '#8B5CF6',         // tím tươi
    accent2: '#EC4899',         // hồng
    accent3: '#FB923C',         // cam ấm (điểm cuối gradient)
    gold: '#F7D774',            // vàng gold cho nét sang
    brandTextColor: '#1665D8',  // màu xanh thương hiệu cho chữ YOUNG BOOTH (sửa đúng mã của anh)
    frameStyle: 'gradient',     // 'gradient' = nền khung gradient tươi | 'white' = nền trắng cổ điển
    photoRadius: 26,            // bo góc ảnh (px)
  },

  camera: {
    // 'webcam' = webcam/laptop cam | 'canon' = máy ảnh Canon (DSLR/mirrorless)
    source: 'canon',
    mirror: true,               // gương như selfie (chỉ áp cho webcam)
    width: 1920,
    height: 1080,
    canon: {
      provider: 'edsdk',        // 'dcc' = digiCamControl | 'edsdk' = native EDSDK (khuyên cho R50)
      dccUrl: 'http://127.0.0.1:5513', // webserver digiCamControl (IPv4)
      liveViewFps: 12,          // số khung liveview/giây
      fullResPhoto: true,       // ảnh (A/B/C/D/F) chụp FULL-RES bằng màn trập; GIF/Boom lấy liveview
      maxDim: 0,                // 0 = giữ độ phân giải GỐC của máy ảnh (R7). Máy kiosk yếu / thiếu RAM: đặt 3000–4500 (cạnh dài, px)
      dccAutoLaunch: true,      // app tự mở digiCamControl khi khởi động (nếu chưa chạy)
      dccExe: '',               // đường dẫn CameraControl.exe (để trống = tự dò vị trí cài phổ biến)
    },
  },

  // Dải hiển thị ở màn hình chờ: thẻ Ưu đãi (HTML) + ảnh mẫu khung.
  home: {
    // Thẻ "Ưu đãi & Chính sách" (Khung 1). Sửa nội dung ở đây.
    promo: {
      enabled: true,
      title: 'ƯU ĐÃI & CHÍNH SÁCH',
      brand: 'YOUNG BOOTH',
      offersTitle: 'Ưu đãi',
      // Dải ưu đãi chạy chữ ở màn chờ: tự chọn theo THÁNG hiện tại (tiêu đề "Ưu đãi tháng N").
      // Tháng không có trong byMonth → dùng offers mặc định bên dưới. Sửa nội dung từng tháng ở đây.
      byMonth: {
        11: [
          'Mỗi lượt tặng 01 bản in thêm',
          'Nhóm từ 4 người: giảm 10%',
          'Tặng ảnh GIF khi check-in Fanpage',
          'Khách cũ quay lại: giảm 15.000đ',
        ],
        12: [
          'Mỗi lượt tặng 01 bản in thêm',
          'Nhóm từ 4 người: giảm 10%',
          'Tặng ảnh GIF khi check-in Fanpage',
          'Khách cũ quay lại: giảm 15.000đ',
        ],
      },
      offers: [
        'Mỗi lượt tặng 01 bản in thêm',
        'Nhóm từ 4 người: giảm 10%',
        'Tặng ảnh GIF khi check-in Fanpage',
        'Khách cũ quay lại: giảm 15.000đ',
      ],
      policiesTitle: 'Chính sách',
      policies: [
        'Nhiều kiểu khung để chọn',
        'Ảnh lưu cloud, quét QR tải về',
        'Giữ gìn đạo cụ, không mang ra ngoài',
        'Mỗi lượt tối đa 6 người',
      ],
    },
    // Thẻ "Bảng giá" (Khung giữa). Sửa giá/nội dung ở đây.
    pricing: {
      enabled: true,
      title: 'BẢNG GIÁ',
      brand: 'YOUNG BOOTH',
      packages: [
        { name: 'GÓI MINI',     price: '3.000.000đ', color: '#2f8fd0', note: '2 giờ · in 120 ảnh · 1 nhân sự' },
        { name: 'GÓI BASIC',    price: '3.500.000đ', color: '#2bbd7e', note: '2.5 giờ · in 200 ảnh · phụ kiện + sổ dán' },
        { name: 'GÓI PRO',      price: '4.200.000đ', color: '#f3a52a', popular: true, note: '3 giờ · in không giới hạn · tranh 40×60' },
        { name: 'GÓI PREMIUM',  price: '5.000.000đ', color: '#e84c9a', note: '3.5 giờ · in không giới hạn · đồ VIP' },
      ],
    },
    // Thẻ "Sự kiện khung fanclub" (Khung 3) — phong cách poster giấy.
    event: {
      enabled: true,
      month: 'Tháng 10',
      brandLeft: 'FANCLUB\nFRAME EVENT',
      brandRight: 'YOUNG BOOTH\nVIỆT NAM',
      // TODO: thay danh sách khung fanclub tháng 10 (đang giữ tạm danh sách tháng 9).
      periods: [
        { range: '01.10 ~ 15.10', items: ['Jungkook', 'NCT Haechan', 'StrayKids Han', 'Jimmy & Sea', 'Sungho'] },
        { range: '16.10 ~ 31.10', items: ['Faker & Peanut', 'Keria', 'BLG Bin', 'Thiều Bảo Trâm', 'Doran'] },
      ],
      note: '(*) Áp dụng tại các cửa hàng YOUNG BOOTH Việt Nam',
    },
    showcase: {
      enabled: true,
      title: 'MẪU KHUNG ẢNH',
      images: [],
    },
  },

  countdownSeconds: 10,  // đếm ngược cho kiểu GIF/Boomerang (29/11: chủ app trả lại 10s sau đợt test 1s)
  prepSeconds: 10,       // thời gian chuẩn bị + đếm ngược trước MỖI ảnh (kiểu ảnh) (29/11: 1s test → 10s)
  showCaptureGuide: true, // khung nét đứt trên màn chụp = vùng sẽ được in (tránh cắt mất người)
  reviewShots: true,      // sau khi chụp loạt ảnh → cho XEM LẠI + CHỤP LẠI từng tấm trước khi ghép

  // Công tắc chung của bước chỉnh màu + mịn da (mục "color" bên dưới). false = ảnh ra đúng như máy ảnh chụp.
  beauty: {
    enabled: true,
  },

  // Sticker dán lên ảnh (màn kết quả). emojis = mặc định; images = PNG trong renderer/stickers/.
  stickers: {
    // Bộ sticker ĐÁNG YÊU (PNG viền trắng cắt dán, scripts/make-stickers.py) — hiện trước; sau đó prop chữ tiệc cũ, rồi emoji.
    images: [
      // Bộ WEDDING (10 sticker cô dâu – chú rể nét que, ảnh chủ app gửi 25/11/2026 — scripts/make-stickers-wedding.py)
      // Hiện ở MỌI luồng (29/11/2026); luồng Wedding đứng đầu danh sách, luồng khác sau bộ Journal (app.js stickerImages).
      ...['tay-trong-tay', 'be-co-dau', 'ma-ke-ma', 'cau-hon', 'cau-hon-bat-ngo', 'hon-tim', 'nam-tay-cam-hoa',
          'hon-nhau', 'chay-cung-nhau', 'bong-bay-tim'].map((n) => `stickers/wedding/${n}.png`),
      // Bộ LOVE (25 sticker, cắt từ ảnh chủ app gửi 14/11/2026 — scripts/make-stickers-love.py)
      ...['cheers-tim', 'i-love-you', 'vuong-mien-love-you', 'love-hong', 'love-you-ruy-bang',
          'tim-sac-mau', 'tim-qua-no', 'love-chu-mau', 'love-net-chu', 'bong-bay-qua',
          'love-do', 'bong-den-tim', 'hop-qua-tim', 'phong-thu-tim', 'i-love-you-buom',
          'tim-i-love-you', 'kinh-tim-love', 'tim-cau-vong', 'hu-love', 'love-you-den',
          'tim-ruy-bang', 'hu-keo-tim', 'vong-hoa-love', 'gau-om-tim', 'bong-bay-i-love-you'].map((n) => `stickers/love/${n}.png`),
      // Bộ MIMI & NEKO (20 sticker thỏ + mèo, cùng ảnh 14/11/2026 — scripts/make-stickers-mimi-neko.py)
      ...['mimi-neko-coc', 'mimi-neko-banh', 'mimi-thia', 'neko-yeahhh',
          'neko-ca', 'mimi-long-be-ar', 'mimi-go-for-it', 'mimi-ngoi-sao',
          'neko-thank-you', 'mimi-neko-cung-nhau', 'mimi-fighting', 'neko-day-di',
          'mimi-good-night', 'neko-ngoi', 'mimi-tra-sua', 'mimi-tra-sua-cham',
          'mimi-neko-om', 'mimi-hello', 'neko-mu-vang', 'mimi-neko-bat-ngo'].map((n) => `stickers/mimi-neko/${n}.png`),
      // Bộ JOURNAL (22 sticker scrapbook, ảnh 14/11/2026 — scripts/make-stickers-journal.py)
      ...['tim-thien-than', 'no-caro-xanh', 'tem-love', 'bang-dinh-caro', 'hoa-nut-hong', 'sao-vang',
          'cherry', 'sao-hong-cham-bi', 'bias', 'moi-son', 'phong-bi-tim', 'love-you-giay',
          'kep-giay', 'sao-k-pop', 'bang-cassette', 'hop-sua-gau', 'hoa-trang', 'vai-ngoi-sao',
          'gau-bong', 'nut-sao-hong', 'dia-cd', 'gau-xanh'].map((n) => `stickers/journal/${n}.png`),

      'stickers/cute/xinh-xiu.png',
      'stickers/cute/tai-meo.png',
      'stickers/cute/tai-tho.png',
      'stickers/cute/kinh-tim.png',
      'stickers/cute/vuong-mien-hoa.png',
      'stickers/cute/ma-hong.png',
      'stickers/cute/no.png',
      'stickers/cute/vuong-mien.png',
      'stickers/cute/gau.png',
      'stickers/cute/meo.png',
      'stickers/cute/tho.png',
      'stickers/cute/tim.png',
      'stickers/cute/sao.png',
      'stickers/cute/may.png',
      'stickers/cute/dau.png',
      'stickers/cute/kem.png',
      'stickers/cute/banh-kem.png',
      'stickers/cute/hoa-cuc.png',
      'stickers/cute/yeu-qua.png',
      'stickers/cute/dang-yeu.png',
      'stickers/cute/best-friend.png',
      'stickers/cute/happy.png',
      'stickers/cute/tim-nho.png',
      'stickers/cute/lap-lanh.png',
      'stickers/cute/bong-bay.png',
      'stickers/cute/cau-vong.png',

      'stickers/trai-tim-doodle.svg',
      'stickers/sparkle-doodle.svg',
      'stickers/umbala.svg',
      'stickers/quay-len-nao.svg',
      'stickers/quay-kho-mau.svg',
      'stickers/mai-ben-nhau.svg',
      'stickers/cheers.svg',
      'stickers/123-dzo.svg',
      'stickers/kinh-trai-tim.svg',
      'stickers/bien-10-diem.svg',
      'stickers/vuong-mien.svg',
      'stickers/ria-mep.svg',
      'stickers/bom-tai-tho.svg',
      'stickers/ngoi-sao.svg',
    ],
    emojis: ['😎', '🥳', '😍', '🤩', '😂', '❤️', '🔥', '⭐', '🎉', '🎂', '👑', '🕶️', '💯', '🦄', '🌈', '✨', '💖', '🎈', '🍾', '💋', '🌸', '🐶'],
  },

  // Bộ lọc màu (CSS filter). Áp cho ảnh & GIF, đổi được cả sau khi chụp.
  // Bộ lọc (thử trên ảnh thật 13/10/2026): css = bộ lọc màu; tint = lớp ánh màu phủ lên ảnh (soft-light: ấm / mát mà KHÔNG đổi màu da).
  // "Tự nhiên" làm sáng + trong nhẹ vì máy in nhiệt DNP in tối / nhạt hơn màn hình.
  filters: [
    { id: 'none',    name: 'Tự nhiên',  css: 'brightness(1.04) contrast(1.06) saturate(1.06)' },
    { id: 'bw',      name: 'Đen trắng', css: 'grayscale(1) contrast(1.15) brightness(1.05)' },
    { id: 'sepia',   name: 'Nâu',       css: 'sepia(0.55) saturate(1.05) contrast(1.06) brightness(1.04)' },
    { id: 'warm',    name: 'Ấm',        css: 'brightness(1.05) contrast(1.04) saturate(1.08)', tint: { color: '#ff9a3c', alpha: 0.14, mode: 'soft-light' } },
    { id: 'cool',    name: 'Lạnh',      css: 'brightness(1.05) contrast(1.04) saturate(1.02)', tint: { color: '#3c8cff', alpha: 0.14, mode: 'soft-light' } },
    { id: 'vivid',   name: 'Rực rỡ',    css: 'saturate(1.28) contrast(1.1) brightness(1.03)' },
    { id: 'vintage', name: 'Cổ điển',   css: 'sepia(0.25) saturate(0.85) contrast(0.92) brightness(1.06)', tint: { color: '#3a2a1a', alpha: 0.22, mode: 'lighten' } },
    { id: 'clear',   name: 'Trong trẻo', css: 'brightness(1.06) contrast(1.08) saturate(1.12)' },
    { id: 'korean',  name: 'Hàn Quốc',  css: 'brightness(1.08) contrast(0.94) saturate(0.92)', tint: { color: '#ffc8d8', alpha: 0.14, mode: 'soft-light' } },
    { id: 'film',    name: 'Film',      css: 'contrast(1.06) saturate(0.86) sepia(0.12) brightness(1.03)', tint: { color: '#2a6f6a', alpha: 0.12, mode: 'soft-light' } },
    { id: 'moody',   name: 'Trầm',      css: 'contrast(1.12) saturate(0.78) brightness(0.97)', tint: { color: '#1d2a44', alpha: 0.14, mode: 'soft-light' } },
    { id: 'bwsoft',  name: 'Đen trắng mềm', css: 'grayscale(1) contrast(0.95) brightness(1.08)' },
  ],
  // ---- Màu ảnh (YoungBooth_UI_Redesign_Spec_v2.md mục 15 + 16) ----
  // Thứ tự xử lý: ảnh gốc → mịn da → Màu chuẩn của luồng → Bộ lọc khách chọn → Sáng/Ấm của khách → ảnh xuất.
  // Mỗi bộ lọc = một bộ giá trị cho 15 thanh (−100…100; sharpness/definition/noise 0…100), dựng bằng WebGL (color-engine.js).
  // Đây là giá trị GỐC; nhân viên chỉnh riêng từng luồng ở ⚙️ Cài đặt → Màu ảnh (lưu vào booth-settings.json → color).
  // ("filters" kiểu CSS ở trên là bản cũ, không còn áp lên ảnh.)
  color: {
    filters: [   // chip khách thấy ở tab Bộ lọc; notIn = luồng không có bộ lọc này
      { id: 'original', name: 'Gốc' },
      { id: 'bright',   name: 'Trắng sáng' },
      { id: 'warm',     name: 'Ấm' },
      { id: 'film',     name: 'Film' },
      { id: 'bw',       name: 'Đen trắng', notIn: ['wedding', 'wedding2', 'event'] },
    ],
    presets: {
      original: {},
      bright: { exposure: 6, brightness: 14, shadows: 10, contrast: 4, saturation: -8 },
      warm:   { warmth: 30, brightness: 4, saturation: 4 },
      film:   { contrast: 14, saturation: -22, blackPoint: 12, warmth: 6, tint: -4, vignette: 12 },
      bw:     { saturation: -100, contrast: 10, brightness: 4 },
    },
    smoothDefault: { normal: 1, birthday: 1, event: 1, wedding: 2, wedding2: 2, students: 1 },   // mịn da mặc định: 0 Tắt · 1 Nhẹ · 2 Vừa
    // bộ lọc khách thấy được chọn sẵn đầu mỗi lượt (luồng không có ở đây = Gốc). Nhân viên đổi ở Cài đặt → Màu ảnh (chủ app 30/12/2026)
    defaultFilter: { wedding2: 'film' },
    previewMaxDim: 1600,   // cạnh dài của bản dùng để XEM TRƯỚC (bản in luôn xử lý trên ảnh gốc)
  },
  printReturnSeconds: 60,  // màn In: in xong → tự về màn chờ sau N giây (spec 4.6: 30–60)
  printMoreGapSeconds: 3,
  // Luồng cưới (Wedding, Wedding 2 — chủ app 28/12/2026): in nhiều bản thì gửi TỪNG BẢN MỘT, chống quá tải máy in:
  // gửi 1 bản → chờ printSeconds (thời gian máy in ra 1 tờ) → nghỉ thêm restSeconds → gửi bản tiếp. Nút In thêm cũng khoá đủ chừng đó.
  weddingSeqPrint: { printSeconds: 5, restSeconds: 3 },  // màn In: nút "In thêm 1 bản" khoá N giây sau mỗi lần in (chủ app 28/12/2026)
  maxCopies: 10,           // màn Trang trí: số bản in khách chọn được tối đa (mặc định 1, bấm + / −)

  // Kiểu chụp.
  //  captureCount = số ảnh CHỤP; select = số ảnh user CHỌN để ghép (captureCount > select → hiện màn hình chọn ảnh).
  // BẢN IN CHUẨN (YoungBooth_UI_Redesign_Spec.md mục 6): mọi khung của 1 kiểu chung 1 bố cục — ô ảnh 3:2,
  // dải dưới logo · chữ · QR. Toạ độ ở PRINT_STD.layouts (sinh bởi scripts/print_std.py), khung chỉ góp màu + PNG hoạ tiết.
  // frames[0] = khung mặc định. Thêm khung: xem mục 14 của spec.
  modes: [
    // Khoảnh Khắc: tờ 6×4 ngang, 1 ảnh lớn + dải dưới.
    { id: 'A', name: 'Khoảnh Khắc', icon: '🖼️', desc: '6×4" · 1 ảnh (ngang)', kind: 'photo',
      captureCount: 1, select: 1, paper: '6x4', noRotate: true, ...stdMode('A'),
      frames: FRAME_SETS.A.concat(CUSTOM_FRAMES.A) },
    // Ngọt Ngào: tờ 4×6 DỌC (không cắt), ảnh 1 trên, ảnh 2 dưới + dải dưới. Máy in tự xoay theo driver.
    { id: 'B', name: 'Ngọt Ngào', icon: '💞', desc: '4×6" · 2 ảnh (dọc)', kind: 'photo',
      captureCount: 2, select: 2, paper: '4x6', noRotate: false, ...stdMode('B'),
      frames: FRAME_SETS.B.concat(CUSTOM_FRAMES.B) },
    // Nhật Ký: 2 dải 2×6 giống nhau trên tờ 4×6 dọc, cắt ở x=600 (máy in 2inch cut). Chụp đúng 4 ảnh (chủ app 15/11/2026, mọi luồng) — không còn chụp dư để chọn; dải phải lặp (i % 4).
    { id: 'C', name: 'Nhật Ký', icon: '🍫', desc: '2×6" · 4 ảnh (2 dải)', kind: 'photo',
      captureCount: 4, select: 4, stripCut: true, ...stdMode('C'),
      frames: FRAME_SETS.C.concat(CUSTOM_FRAMES.C) },
    // Chia Đôi: ĐÃ BỎ khỏi bản in chuẩn (Ngọt Ngào giờ là tờ dọc). Giữ khai báo để cài đặt / sự kiện cũ có kiểu D
    // tự gộp sang Ngọt Ngào (mergeInto); khung cũ D-* trỏ sang khung B-* qua STD_ALIASES.
    { id: 'D', name: 'Chia Đôi', icon: '✂️', desc: 'Đã gộp vào Ngọt Ngào', kind: 'photo',
      captureCount: 2, select: 2, mergeInto: 'B', ...stdMode('B'),
      frames: [] },
    // Dịu Dàng: tờ 6×4 ngang, lưới 2×2 + dải dưới.
    { id: 'F', name: 'Dịu Dàng', icon: '🎀', desc: '6×4" · 4 ảnh (ngang)', kind: 'photo',
      captureCount: 4, select: 4, paper: '6x4', noRotate: true, ...stdMode('F'),
      frames: FRAME_SETS.F.concat(CUSTOM_FRAMES.F) },

    // ---- Kiểu ĐỘNG: GIF / Boomerang / Video (khách chọn ở màn "Chọn kiểu chụp") ----
    { id: 'GIF',  name: 'Ảnh động GIF', icon: '🎞️', desc: 'Chụp loạt → GIF chuyển động', kind: 'gif',
      frames: 12, frameDelay: 120 },
    { id: 'BOOM', name: 'Boomerang',    icon: '🔁', desc: 'Tới–lui lặp vui nhộn',       kind: 'boomerang',
      frames: 12, frameDelay: 90 },
  ],

  // QR in ở góc ảnh.
  //  mode:'session' = QR RIÊNG từng lượt → khách quét ra ảnh + GIF + Boomerang của mình (lưu 3 ngày).
  //  mode:'gallery' = QR TĨNH về trang gallery chung.
  galleryQR: {
    enabled: true,
    mode: 'session',
    galleryBase: 'https://caodanghuong.github.io/Young-Booth-Gallery/',
    label: 'Quét lấy ảnh + GIF',
    width: 168,     // cạnh ô QR (px trên canvas ảnh)
    margin: 34,     // cách mép ảnh
    corner: 'br',   // 'br' | 'bl' | 'tr' | 'tl'
  },

  // Với các kiểu ẢNH: tự tạo thêm GIF + Boomerang từ loạt ảnh đã chụp,
  // để khi quét QR khách nhận được cả ảnh tĩnh + GIF + Boomerang.
  session: {
    includeAnimation: true,
    includeMp4: true,         // kèm bản MP4 chất lượng cao của GIF / Boomerang (tải lên sau, không làm chậm mã QR)
    animationFrameDelay: 450, // ms mỗi khung của GIF/Boomerang tạo từ ảnh chụp
  },

  // Tên hiển thị trong ⚙️ Cài đặt cho nhóm khung dịp lễ / sự kiện (frames[].holiday / frames[].event) — mặc định ẨN.
  frameGroups: {
  },
  // Tên nhóm chữ (frames[].textGroup) trong Cài đặt → admin nhập 1 lần cho cả bộ khung.
  textGroups: FRAME_TEXT_GROUPS,
  // Thư viện khung SỰ KIỆN (Luồng sự kiện — bật/tắt + hồ sơ sự kiện trong webadmin). Mỗi phần tử = 1 khung + trường mode.
  // Thêm khung sự kiện mới: PNG vào C:\YoungBooth-Frames\events\<bộ>\ + 1 dòng ở đây (id 'EV-<mode>-<tên>'), xem FRAMES_GUIDE.md.
  eventFrames: EVENT_FRAMES,
  frameAliases: FRAME_ALIASES,   // id khung cũ → id mới
  printStd: PRINT_STD,           // bản in chuẩn: thông số + toạ độ ô ảnh / dải dưới từng kiểu (tự sinh ở đầu file)
  // Logo · QR ở dải dưới MỌI khung bản in chuẩn (mọi luồng). Cỡ gốc nằm trong bố cục (scripts/print_std.py, 13/11/2026:
  // logo 59px, Nhật Ký 50px, QR 96px). Đây chỉ để thu nhỏ THÊM lúc in, không cần vẽ lại PNG: logoScale < 1, qrSize < 96.
  // QR in 300 dpi: 96px ≈ 8 mm — KHÔNG nên nhỏ hơn ~90px, điện thoại khó quét.
  printBand: { logoScale: 1 },

  // Kích thước xuất ảnh (px). 300dpi: 4×6 = 1200×1800.
  output: {
    photoW: 1200,
    photoH: 1800,
    wideW: 1800,   // ảnh sự kiện NGANG (6×4 = 4R ngang) — chụp nhóm đông người
    wideH: 1200,
    stripW: 600,
    stripH: 1800,
    gifSize: 600,
    sharpen: 0.8,  // làm nét cho bản in (0 = tắt, 0.5–1 tự nhiên) — áp sau khi ảnh về đúng kích thước ô in
    gifBrandBar: 104,
    // Bản MP4 (H.264) của GIF / Boomerang cho trang tải QR (spec 16.2) — GIF chỉ có 256 màu nên ảnh kém hơn.
    mp4Size: 1080,      // cạnh khung hình tối đa (px); ảnh chụp nhỏ hơn thì lấy theo ảnh, không phóng to
    mp4Mbps: 8,         // bitrate tối đa (Mbps)
    mp4MinSeconds: 4,   // lặp ảnh động tới khi video dài ít nhất chừng này giây (dễ đăng / chia sẻ)
  },

  // ---- In ấn ----
  print: {
    printerName: '',          // máy in cho ảnh/lưới 4×6 (bản thường, 2inch cut = Disable)
    stripPrinterName: '',     // máy in cho DẢI 2×6 (bản có 2inch cut = Enable). Trống = dùng printerName
    copies: 1,                // số bản mỗi lần in
    silent: true,             // in thẳng, KHÔNG hiện hộp thoại chọn máy in (booth)
    stripDoubleOn4x6: true,   // DẢI: app ghép 2 dải trên 1 tờ 4×6 để DNP 2inch-cut cắt đôi
    paper: 'auto',            // 'auto': dải = 4×6 (2 dải, máy cắt); ảnh/lưới = 4×6
    rotate: false,            // IN DỌC đúng thiết kế khung 4×6 (KHÔNG xoay) → driver DNP để Portrait, hết cắt ảnh
  },

  // ---- Upload gallery online ----
  // Khi bật, ảnh/GIF được đẩy lên internet và QR trỏ tới link cloud
  // (khách tải được MỌI NƠI, không cần chung Wi-Fi). Nếu tắt/lỗi → tự dùng link LAN.
  gallery: {
    enabled: true,
    provider: 'cloudinary',   // 'cloudinary' | 'custom'

    // provider = 'cloudinary' (KHÔNG cần server riêng):
    // Tạo tài khoản cloudinary.com → Settings → Upload → thêm 1 "Upload preset"
    // đặt Signing Mode = Unsigned → điền tên preset + cloud name vào đây.
    cloudinary: {
      cloudName: 'ynewakqm',      // Cloud name của anh
      uploadPreset: 'YoungBooth', // preset unsigned
      folder: 'young-booth',      // thư mục trên Cloudinary
    },

    // provider = 'custom' (endpoint tự dựng):
    uploadUrl: '',            // POST JSON { filename, kind, dataBase64 } → trả { url }
    apiKey: '',               // (tuỳ chọn) header Authorization: Bearer <apiKey>
    publicBaseUrl: '',        // (tuỳ chọn) ghép publicBaseUrl + '/' + filename nếu endpoint không trả url

    // Quyền riêng tư: khách chọn ĐĂNG CÔNG KHAI lên gallery hay chỉ tải riêng.
    publicDefault: true,      // mặc định của ô tick ở màn kết quả (true = công khai)
    consentNote: 'Đồng ý đăng ảnh lên gallery công khai (tự xoá sau 3 ngày).',
  },

  // ---- Chế độ vận hành booth trên mini PC ----
  kiosk: {
    enabled: false,          // true = toàn màn hình, ẩn taskbar, KHÓA thoát (dành cho booth thật)
    autoStart: true,         // true = tự chạy khi Windows khởi động (đăng ký ở login)
    preventSleep: true,      // giữ màn hình luôn thức khi app mở (chỉ tác dụng khi kiosk bật)
    exitShortcut: 'CommandOrControl+Shift+Q', // phím bí mật cho nhân viên thoát app
    idleResetSeconds: 90,    // để trống không thao tác X giây → tự về màn chờ (0 = tắt)
  },
};

// Cho phép cả giao diện (renderer) lẫn tiến trình chính (main) đọc chung config này.
if (typeof window !== 'undefined') window.BOOTH_CONFIG = BOOTH_CONFIG;
if (typeof module !== 'undefined' && module.exports) module.exports = BOOTH_CONFIG;
