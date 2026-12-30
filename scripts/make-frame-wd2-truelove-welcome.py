# -*- coding: utf-8 -*-
"""Wedding 2 · TrueLove (C, dải 3 ảnh): 2 khung "Welcome to our Wedding" — mẫu chủ app gửi 30/12/2026.
Ảnh gốc (PNG 1200×3600, ô ảnh đã trong suốt): C:/YoungBooth-Frames/frame-src/wedding2/truelove-{6,7}-goc.png
  6 = "Welcome Đỏ Nhung" (nền đỏ hạt, nơ trắng, 2 tay móc chỉ đỏ)
  7 = "Welcome Ruy Băng Linen" (nền vải linen, ruy băng đỏ ôm ô 1, tiệc ký hoạ đỏ)

Quy tắc khung cưới (memory wedding-frame-rules, frame-rule-use-owner-art-as-is, frame-rule-full-guide-photo):
  - Giữ NGUYÊN pixel mẫu, thu đều 0.5 → dải 600×1800; tờ 4×6 = 2 dải giống hệt nhau.
  - Ô mẫu 1076×695 (rộng hơn 3:2 ~3%) → ô 3:2 cùng bề rộng, cao thêm 11 px mẫu mỗi phía (lấn vào khe nền giữa
    các ô, khe còn 45 px). Ruy băng (mẫu 7) đè lên phần lấn đó giữ đục như mẫu.
  - Mẫu không có tên / ngày → đặt tên + ngày CHUNG của luồng Wedding 2 vào khoảng nền trống dưới ô 3
    (trên chữ "Welcome to our Wedding"), giữa dải.
Chạy: python -I scripts/make-frame-wd2-truelove-welcome.py
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import save_entry, slot32

SRCDIR = r'C:\YoungBooth-Frames\frame-src\wedding2'
DIR = r'C:\YoungBooth-Frames\flows\wedding2'
S = 0.5                                     # 1200×3600 → 600×1800
WX0, WX1 = 62, 1137                          # mép trái / phải ô (mẫu)
WINS = [(78, 772), (840, 1534), (1602, 2296)]
EXT = 11                                     # px mẫu kéo thêm trên / dưới mỗi ô
CORM = '"Cormorant Garamond", "YB Serif", Georgia, serif'

FRAMES = [
    dict(n=6, id='WD2-C-truelove-welcome-do', file='truelove-welcome-do', name='TrueLove – Welcome Đỏ Nhung',
         bg='#7a0c14', ink='#fff6f2', names_base=2545, date_base=2625, brand='#f1d9d6',
         deco=lambda rgb: np.zeros(rgb.shape[:2], bool)),
    dict(n=7, id='WD2-C-truelove-welcome-linen', file='truelove-welcome-linen', name='TrueLove – Welcome Ruy Băng Linen',
         bg='#ecebe6', ink='#850000', names_base=2560, date_base=2640, brand='#8a7f78',
         # ruy băng: đỏ / bóng đen / phần sáng hồng của ruy băng (lệch đỏ so với nền linen xám be)
         deco=lambda rgb: (rgb[:, :, 0] - rgb[:, :, 2] > 18) | (rgb.max(2) < 150)),
]


def build(F):
    src = np.asarray(Image.open(os.path.join(SRCDIR, 'truelove-%d-goc.png' % F['n'])).convert('RGBA')).copy()
    H0, W0 = src.shape[:2]
    rgb = src[:, :, :3].astype(int)
    # phần lấn vào khe nền: chỉ giữ ruy băng (đục), nền → trong suốt
    deco = F['deco'](rgb)
    deco = ndi.binary_fill_holes(ndi.binary_closing(deco, iterations=2))
    lab, n = ndi.label(deco)                                    # bỏ đốm nhỏ (hạt vải linen hơi ngả đỏ)
    if n:
        size = ndi.sum(deco, lab, range(1, n + 1))
        deco = np.isin(lab, 1 + np.where(size >= 60)[0])
    deco = ndi.binary_dilation(deco, iterations=1)
    for y0, y1 in WINS:
        for a, b in ((y0 - EXT, y0), (y1 + 1, y1 + 1 + EXT)):
            band = src[a:b, WX0:WX1 + 1]
            band[..., 3] = np.where(deco[a:b, WX0:WX1 + 1], band[..., 3], 0)
    # thu nhỏ theo alpha nhân sẵn: điểm trong suốt của mẫu mang màu trắng → không lem viền trắng quanh ruy băng
    strip = Image.fromarray(src, 'RGBA').convert('RGBa').reduce(2).convert('RGBA')   # đúng ½: gộp 2×2, không vệt sáng (ringing) như LANCZOS
    slots = []
    for y0, y1 in WINS:
        X0, Y0 = WX0 * S, (y0 - EXT) * S
        sl = slot32(X0, Y0, (WX1 + 1 - WX0) * S, (y1 + 1 + EXT - (y0 - EXT)) * S)
        sl['radius'] = 0
        slots.append(sl)
    # ô 3:2 hụt ≤ 1–2 px so với vùng trong suốt → hàng / cột hở đó lấy lại điểm ảnh nền ngay bên ngoài (đục)
    a = np.asarray(strip).copy()
    for sl in slots:
        x0, y0, x1, y1 = sl['x'], sl['y'], sl['x'] + sl['w'], sl['y'] + sl['h']
        for y in list(range(y0 - 3, y0)) + list(range(y1, y1 + 3)):
            out = y0 - 4 if y < y0 else y1 + 3
            m = a[y, x0 - 3:x1 + 3, 3] < 250
            a[y, x0 - 3:x1 + 3][m] = a[out, x0 - 3:x1 + 3][m]
        for x in list(range(x0 - 3, x0)) + list(range(x1, x1 + 3)):
            out = x0 - 4 if x < x0 else x1 + 3
            m = a[y0:y1, x, 3] < 250
            a[y0:y1, x][m] = a[y0:y1, out][m]
    strip = Image.fromarray(a, 'RGBA')
    sheet = Image.new('RGBA', (1200, 1800))
    sheet.paste(strip, (0, 0))
    sheet.paste(strip, (600, 0))
    sheet.save(os.path.join(DIR, F['file'] + '.png'))
    texts = [
        dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', xs=[300, 900], y=round(F['names_base'] * S),
             size=44, ff=CORM, weight='600', color=F['ink'], align='center', ls=1, fit=520),
        dict(id='date', label='Ngày cưới', value='01.01.2027', dateFmt='dd . mm . yyyy', xs=[300, 900], y=round(F['date_base'] * S),
             size=26, ff=CORM, weight='500', color=F['ink'], align='center', ls=2, fit=260),
    ]
    entry = {
        'id': F['id'], 'name': F['name'], 'mode': 'C', 'photos': 3,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots + [dict(s, x=s['x'] + 600) for s in slots],
        'background': F['bg'], 'overlay': F['file'] + '.png', 'thumb': F['file'] + '-thumb.png',
        'qr': False, 'brand': {'x': 1150, 'y': 1788, 'size': 14, 'color': F['brand']},
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD2-C-truelove-do-tuoi')   # đứng đầu TrueLove
    print(F['id'], slots, [round(s['w'] / s['h'], 3) for s in slots], file=sys.stderr)


if __name__ == '__main__':
    for F in FRAMES:
        build(F)
