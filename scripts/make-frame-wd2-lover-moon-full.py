# -*- coding: utf-8 -*-
"""Wedding 2 · Lover (1 ảnh): "To The Moon And Back" — ô ảnh GẦN VUÔNG đúng như mẫu (chủ app 31/12/2026).
Ảnh gốc: C:/YoungBooth-Frames/frame-src/wedding2/lover-moon-goc.jpg (1181×1771, tờ dọc) — cùng mẫu với
make-frame-wd2-lover-moon.py (bản cũ ép ô 3:2).

Khác bản cũ: GIỮ NGUYÊN bố cục mẫu (ô ảnh ≈ 0.9 dọc). Khung khai "guideRatio" = tỉ lệ ô → màn Chụp vẽ viền
nét đứt đúng hình ô này, ảnh in ra trọn phần trong viền (vẫn đúng quy tắc "in trọn vùng nét đứt", không cắt ảnh).
Chỉ cắt / ghép pixel gốc: xoá tên mẫu (Linh Trang & Hữu Bằng) + ngày mẫu (06.12.2026) → app vẽ tên / ngày CHUNG.
Chạy: python -I scripts/make-frame-wd2-lover-moon-full.py
"""
import os
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import save_entry

SRC = r'C:\YoungBooth-Frames\frame-src\wedding2\lover-moon-goc.jpg'
DIR = r'C:\YoungBooth-Frames\flows\wedding2'
W, H = 1200, 1800

# Toạ độ đo trên ảnh gốc 1181×1771 (như make-frame-wd2-lover-moon.py)
BOX = (36, 50, 1144, 1283)          # viền đen ngoài ô ảnh (x0, y0, x1, y1), dày 3 px
BT = 3
NAMES = (180, 1305, 1000, 1395)     # dòng tên mẫu (xoá)
DATE = (440, 1505, 670, 1552)       # ngày mẫu (xoá)
NAMES_BASE, DATE_BASE = 1370, 1543  # chân chữ tên / ngày trên mẫu


def main():
    src = np.asarray(Image.open(SRC).convert('RGB')).copy()
    H0, W0 = src.shape[:2]
    for bx0, by0, bx1, by1 in (NAMES, DATE):
        src[by0:by1, bx0:bx1] = 255
    # nền JPG ngả xám nhẹ (≈ 250) ngoài ô → trắng tuyệt đối (trong ô sẽ đục trong suốt)
    m = src.min(2) >= 236
    src[m] = 255

    sx, sy = W / W0, H / H0
    im = Image.fromarray(src).resize((W, H), Image.LANCZOS).convert('RGBA')
    x0, y0, x1, y1 = BOX
    inner = (round((x0 + BT) * sx), round((y0 + BT) * sy), round((x1 - BT + 1) * sx), round((y1 - BT + 1) * sy))
    a = np.asarray(im).copy()
    a[inner[1]:inner[3], inner[0]:inner[2], 3] = 0
    Image.fromarray(a, 'RGBA').save(os.path.join(DIR, 'lover-moon-full.png'))
    slot = dict(x=inner[0], y=inner[1], w=inner[2] - inner[0], h=inner[3] - inner[1], radius=0)
    ratio = round(slot['w'] / slot['h'], 4)

    ink = '#1a1a1a'
    entry = {
        'id': 'WD2-A-lover-moon-full', 'name': 'Lover – To The Moon And Back (ô gần vuông)', 'mode': 'A', 'photos': 1,
        'guideRatio': ratio,
        'canvas': {'w': W, 'h': H}, 'slots': [slot],
        'background': '#ffffff', 'overlay': 'lover-moon-full.png', 'thumb': 'lover-moon-full-thumb.png',
        'qr': False, 'brand': {'x': 1150, 'y': 1780, 'size': 15},
        'texts': [
            dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', x=600, y=round(NAMES_BASE * sy),
                 size=60, ff='"Great Vibes", "YB Script", cursive', color=ink, align='center', ls=3, fit=840),
            dict(id='date', label='Ngày cưới', value='01.01.2027', dateFmt='dd.mm.yyyy', x=600, y=round(DATE_BASE * sy),
                 size=33, ff='"Be Vietnam Pro", "Noto Serif", sans-serif', weight='400', color=ink, align='center', ls=0, fit=300),
        ],
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD2-A-lover-moon')
    print('slot', slot, 'guideRatio', ratio, file=sys.stderr)


if __name__ == '__main__':
    main()
