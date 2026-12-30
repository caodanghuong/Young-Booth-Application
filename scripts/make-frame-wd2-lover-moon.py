# -*- coding: utf-8 -*-
"""Wedding 2 · Lover (1 ảnh): khung "To The Moon And Back" — mẫu chủ app gửi 30/12/2026.
Ảnh gốc: C:/YoungBooth-Frames/frame-src/wedding2/lover-moon-goc.jpg (1181×1771, tờ dọc).

Quy tắc khung cưới (memory wedding-frame-rules, frame-rule-use-owner-art-as-is, frame-rule-full-guide-photo):
  - Chỉ CẮT / GHÉP pixel gốc: viền đen ô ảnh, câu "TO THE MOON AND BACK", lời cảm ơn giữ nguyên.
  - Xoá tên mẫu (Linh Trang & Hữu Bằng) + ngày mẫu (06.12.2026) → app vẽ tên / ngày CHUNG của luồng
    (Cài đặt → Luồng chụp → Wedding 2).
  - Ô ảnh mẫu gần vuông (1103×1228) → ô 3:2: giữ bề rộng, bỏ bớt hàng giữa ô (nhân hàng viền trơn).
    Chủ app chọn (30/12): giữ tờ DỌC, khối ô ảnh + chữ đặt GIỮA tờ, khoảng cách ô → chữ như mẫu.
Chạy: python -I scripts/make-frame-wd2-lover-moon.py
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

# Toạ độ đo trên ảnh gốc 1181×1771
BOX = (36, 50, 1144, 1283)          # viền đen ngoài ô ảnh (x0, y0, x1, y1), dày 3 px
BT = 3                              # độ dày viền
NAMES = (180, 1305, 1000, 1395)     # dòng tên mẫu (xoá)
TAG = (340, 1418, 840, 1462)        # "TO THE MOON AND BACK" (giữ)
DATE = (440, 1505, 670, 1552)       # ngày mẫu (xoá)
THANKS = (630, 1600, 1150, 1700)    # lời cảm ơn (giữ)
NAMES_BASE, DATE_BASE = 1370, 1543  # chân chữ tên / ngày trên mẫu


def main():
    src = np.asarray(Image.open(SRC).convert('RGB')).copy()
    x0, y0, x1, y1 = BOX
    iw = (x1 - x0 + 1) - 2 * BT                      # bề rộng trong ô (gốc)
    # Dựng trên toạ độ gốc rồi thu/phóng đều 1 lần ra 1200×1800.
    s = W / src.shape[1]
    ih_final = round(iw * s / 1.5)                   # chiều cao trong ô sau thu/phóng, đúng 3:2
    ih = round(ih_final / s)                         # quy về toạ độ gốc
    box_h = ih + 2 * BT
    gap = NAMES[1] - y1                              # ô → dòng tên (như mẫu)
    text_top, text_bot = NAMES[1], THANKS[3]
    total = box_h + gap + (text_bot - text_top)
    H0 = src.shape[0]
    top = (H0 - total) // 2

    out = np.full_like(src, 255)
    # ô ảnh: viền trên + hàng giữa (nhân 1 hàng trơn của mẫu) + viền dưới
    out[top:top + BT + 2, x0 - 2:x1 + 3] = src[y0:y0 + BT + 2, x0 - 2:x1 + 3]
    mid = src[(y0 + y1) // 2, x0 - 2:x1 + 3]
    out[top + BT + 2:top + box_h - BT - 2, x0 - 2:x1 + 3] = mid
    out[top + box_h - BT - 2:top + box_h, x0 - 2:x1 + 3] = src[y1 - BT - 1:y1 + 1, x0 - 2:x1 + 3]
    # khối chữ: dời nguyên khối, xoá tên + ngày mẫu
    blk = src[text_top:text_bot].copy()
    for bx0, by0, bx1, by1 in (NAMES, DATE):
        blk[by0 - text_top:by1 - text_top, bx0:bx1] = 255
    # nền ảnh JPG mẫu quanh chữ hơi ngả xám (≈ 250) → về trắng tuyệt đối, kẻo in ra thành mảng xám
    blk[(blk.min(2) >= 236)] = 255
    ty = top + box_h + gap
    out[ty:ty + blk.shape[0]] = blk
    dy = ty - text_top                               # độ dời của khối chữ (gốc)

    im = Image.fromarray(out).resize((W, H), Image.LANCZOS).convert('RGBA')
    sy = H / H0
    slot = dict(x=round((x0 + BT) * s), y=round((top + BT) * sy), w=0, h=0, radius=0)
    slot['w'] = round(iw * s) // 3 * 3
    slot['h'] = slot['w'] * 2 // 3
    # đục ô trong suốt (phủ kín phần trong viền, ô 3:2 ≤ phần trong)
    a = np.asarray(im).copy()
    inner = (round((x0 + BT) * s), round((top + BT) * sy), round((x1 - BT + 1) * s), round((top + box_h - BT) * sy))
    a[inner[1]:inner[3], inner[0]:inner[2], 3] = 0
    Image.fromarray(a, 'RGBA').save(os.path.join(DIR, 'lover-moon.png'))
    # ô ảnh = đúng phần trong viền (căn giữa nếu lệch 1–2 px)
    slot['x'] = inner[0] + ((inner[2] - inner[0]) - slot['w']) // 2
    slot['y'] = inner[1] + ((inner[3] - inner[1]) - slot['h']) // 2

    ink = '#1a1a1a'
    entry = {
        'id': 'WD2-A-lover-moon', 'name': 'Lover – To The Moon And Back', 'mode': 'A', 'photos': 1,
        'canvas': {'w': W, 'h': H}, 'slots': [slot],
        'background': '#ffffff', 'overlay': 'lover-moon.png', 'thumb': 'lover-moon-thumb.png',
        'qr': False, 'brand': {'x': 1150, 'y': 1780, 'size': 15},
        'texts': [
            dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', x=600, y=round((NAMES_BASE + dy) * sy),
                 size=60, ff='"Great Vibes", "YB Script", cursive', color=ink, align='center', ls=3, fit=840),
            dict(id='date', label='Ngày cưới', value='01.01.2027', dateFmt='dd.mm.yyyy', x=600, y=round((DATE_BASE + dy) * sy),
                 size=33, ff='"Be Vietnam Pro", "Noto Serif", sans-serif', weight='400', color=ink, align='center', ls=0, fit=300),
        ],
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry)
    print('slot', slot, 'ratio', slot['w'] / slot['h'], 'inner', inner, 'dy', dy, file=sys.stderr)


if __name__ == '__main__':
    main()
