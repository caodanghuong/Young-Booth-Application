# -*- coding: utf-8 -*-
"""Wedding 2 · LoveSick (2 ảnh): khung "Save The Date" hồng đất — mẫu chủ app gửi 30/12/2026.
Ảnh gốc: C:/YoungBooth-Frames/frame-src/wedding2/lovesick-save-date-goc.jpg (1181×1771, tờ dọc).

Quy tắc khung cưới (memory wedding-frame-rules, frame-rule-use-owner-art-as-is, frame-rule-full-guide-photo):
  - Thu/phóng ĐỀU cả mẫu ra 1200×1800. Giữ nguyên pixel: "Save The Date", tim đỏ, "Thank You",
    đường kẻ mảnh, câu cảm ơn, chữ "#weddingday #".
  - Xoá tên mẫu (Linh Trang & Hữu Bằng), ngày mẫu (06.12.2026) và phần ngày trong hashtag (#06.12.2026)
    → app vẽ tên / ngày CHUNG của luồng (Cài đặt → Luồng chụp → Wedding 2). Tên + ngày đặt GIỮA tờ.
  - 2 ô ảnh của mẫu đã gần đúng 3:2 (1012×676) → ô 3:2 lớn nhất nằm giữa mỗi ô, phần dư (≤ 2 px) trắng.
Chạy: python -I scripts/make-frame-wd2-lovesick-save-date.py
"""
import os
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import save_entry, slot32

SRC = r'C:\YoungBooth-Frames\frame-src\wedding2\lovesick-save-date-goc.jpg'
DIR = r'C:\YoungBooth-Frames\flows\wedding2'
W, H = 1200, 1800

# Toạ độ đo trên ảnh gốc 1181×1771
WINS = [(92, 119, 1103, 794), (92, 815, 1103, 1491)]   # 2 ô hồng (x0, y0, x1, y1)
NAMES = (336, 1512, 886, 1580)      # dòng tên mẫu (xoá; né chữ "Thank" từ x 880 — chỉ xoá phần trắng)
DATE = (518, 1596, 704, 1630)       # ngày mẫu (xoá)
HASH_DATE = (614, 1717, 726, 1748)  # "06.12.2026" trong "#weddingday #06.12.2026" (xoá, giữ "#weddingday #")
NAMES_BASE = 1566                   # chân chữ hoa của tên
DATE_BASE = 1625
HASH_BASE, HASH_X = 1738, 615       # chân số + mép trái phần ngày trong hashtag


def main():
    src = np.asarray(Image.open(SRC).convert('RGB')).copy()
    H0, W0 = src.shape[:2]
    # xoá tên (dừng ở x 881: từ đó là chữ "Thank" của mẫu)
    x0, y0, x1, y1 = NAMES
    src[y0:y1, x0:min(x1, 881)] = 255
    for bx0, by0, bx1, by1 in (DATE, HASH_DATE):
        src[by0:by1, bx0:bx1] = 255
    for wx0, wy0, wx1, wy1 in WINS:
        src[wy0 - 3:wy1 + 4, wx0 - 3:wx1 + 4] = 255   # +3 px: mép ô JPG nhoè hồng → không để lại viền hồng
    # nền JPG ngả xám quanh chữ → trắng tuyệt đối
    src[src.min(2) >= 236] = 255

    im = Image.fromarray(src).resize((W, H), Image.LANCZOS).convert('RGBA')
    sx, sy = W / W0, H / H0
    slots = []
    for wx0, wy0, wx1, wy1 in WINS:
        X0, Y0, X1, Y1 = wx0 * sx, wy0 * sy, (wx1 + 1) * sx, (wy1 + 1) * sy
        sl = slot32(X0, Y0, X1 - X0, Y1 - Y0)
        sl['radius'] = 0
        slots.append(sl)
    a = np.asarray(im).copy()
    for sl in slots:
        a[sl['y']:sl['y'] + sl['h'], sl['x']:sl['x'] + sl['w'], 3] = 0
    Image.fromarray(a, 'RGBA').save(os.path.join(DIR, 'lovesick-save-date.png'))

    ink = '#7f1d27'
    entry = {
        'id': 'WD2-B-lovesick-save-date', 'name': 'LoveSick – Save The Date Hồng Đất', 'mode': 'B', 'photos': 2,
        'canvas': {'w': W, 'h': H}, 'slots': slots,
        'background': '#ffffff', 'overlay': 'lovesick-save-date.png', 'thumb': 'lovesick-save-date-thumb.png',
        'qr': False, 'brand': {'x': 1150, 'y': 1788, 'size': 14},
        'texts': [
            dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', x=600, y=round(NAMES_BASE * sy),
                 size=45, ff='"Noto Serif", Georgia, serif', weight='400', color=ink, align='center', ls=3, fit=560),
            dict(id='date', label='Ngày cưới', value='01.01.2027', dateFmt='dd.mm.yyyy', x=600, y=round(DATE_BASE * sy),
                 size=33, ff='"Be Vietnam Pro", "Noto Serif", sans-serif', weight='400', color=ink, align='center', ls=1, fit=220),
            dict(id='date', label='Ngày cưới (hashtag)', value='01.01.2027', dateFmt='dd.mm.yyyy', x=round(HASH_X * sx),
                 y=round(HASH_BASE * sy), size=23, ff='"Be Vietnam Pro", "Noto Serif", sans-serif', weight='400',
                 color='#86343b', align='left', ls=0, fit=130),
        ],
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry)
    print('slots', slots, [s['w'] / s['h'] for s in slots], file=sys.stderr)


if __name__ == '__main__':
    main()
