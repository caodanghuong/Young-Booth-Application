# -*- coding: utf-8 -*-
"""Khung Wedding · LoveSick (B) "Save the Date – Kim Sa Đỏ" — GHÉP từ ảnh mẫu chủ app gửi 18/11/2026 (1024×1536).

Chỉ cắt / ghép pixel gốc (frame_ghep.py):
  - Viền kim sa: ô mẫu 1.68:1 → nối dài thân viền bằng đoạn kim sa CÓ SẴN của chính ô đó cho ô thành đúng 3:2.
  - Xoá tên + ngày + QR mẫu (nền trắng) → app vẽ tên/ngày CHUNG của luồng Wedding (Cài đặt → Luồng chụp) + QR thật.
  - "SAVE the DATE", 2 gạch hai bên ngày: giữ nguyên.
Chạy: python scripts/make-frame-wd-ghep-save-date.py   (đầu vào: flows/wedding/src/save-date-goc.png)
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from frame_ghep import load, erase, stretch_rows, place, slot32, punch, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'save-date-goc.png')
ID, FILE = 'WD-B-save-date', 'save-date'

# ---- số đo trên ảnh mẫu ----
INNER_X = (53, 971)                          # mép trong viền kim sa (trái, phải) — rộng 918
BOX1_IN, BOX2_IN = (181, 727), (787, 1303)   # mép trong trên / dưới của 2 ô (cao 546 / 516)
ERASE = [(150, 1326, 900, 1452),             # tên "Phương Linh & Quốc An"
         (338, 1455, 712, 1506),             # ngày (giữ 2 gạch hai bên)
         (30, 1410, 128, 1508),              # QR mẫu
         (0, 0, 1024, 2), (0, 1534, 1024, 1536), (0, 0, 2, 1536), (1022, 0, 1024, 1536)]   # viền xám 1px của mép ảnh
WINE = '#8d0909'


def build():
    im = erase(load(SRC), ERASE, color=(255, 255, 255, 255))
    need = round((INNER_X[1] - INNER_X[0]) / 1.5)                    # 612
    add1, add2 = need - (BOX1_IN[1] - BOX1_IN[0]), need - (BOX2_IN[1] - BOX2_IN[0])
    im, Y = stretch_rows(im, [(450, add1), (1044, add2)])              # nhân đôi thân viền giữa mỗi ô
    out, s, ox, oy = place(im)
    X = lambda x: ox + x * s
    P = lambda y: oy + Y(y) * s
    slots = []
    for y0, y1 in (BOX1_IN, BOX2_IN):
        top, bot = P(y0), oy + (Y(y1 - 1) + 1) * s
        sl = slot32(X(INNER_X[0]), top, X(INNER_X[1]) - X(INNER_X[0]), bot - top)
        slots.append(dict(sl, radius=0))
    out = punch(out, slots)
    out.save(os.path.join(DIR, FILE + '.png'), optimize=True)
    cx = round(X(512))
    entry = {
        'id': ID, 'name': 'Save the Date – Kim Sa Đỏ', 'mode': 'B', 'photos': 2,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots, 'paper': '4x6', 'noRotate': False,
        'background': '#ffffff', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': {'size': round(86 * s), 'label': False, 'at': [{'x': round(X(36)), 'y': round(P(1416))}]},
        'texts': [
            {'id': 'names', 'label': 'Tên cô dâu & chú rể', 'value': 'Phương Linh & Quốc An', 'x': cx, 'y': round(P(1416)),
             'size': round(104 * s), 'ff': '"Great Vibes", cursive', 'color': WINE, 'align': 'center', 'fit': round(700 * s)},
            {'id': 'date', 'label': 'Ngày cưới', 'value': '19.10.2026', 'dateFmt': 'dd.mm.yyyy', 'x': cx, 'y': round(P(1497)),
             'size': round(50 * s), 'ff': '"Noto Serif", Georgia, serif', 'weight': '400', 'color': WINE, 'align': 'center',
             'ls': round(14 * s), 'fit': round(350 * s)},
        ],
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry)
    return entry


if __name__ == '__main__':
    print(json.dumps(build(), ensure_ascii=False))
