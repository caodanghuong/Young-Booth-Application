# -*- coding: utf-8 -*-
"""Khung Wedding · TrueLove (C) "Xanh Lá Xô Thơm – Happy Wedding" — GHÉP từ ảnh mẫu chủ app
(Downloads/"Khung ảnh cưới xanh thảo mộc sang trọng.png", 1224×1285; bộ vector kèm theo chỉ là bản "phỏng theo").

Chỉ cắt / ghép pixel gốc (frame_ghep.py). Tờ 4×6 = 2 dải 2×6 (cắt x = 600):
  dải trái cắt từ tấm xanh TRÁI của mẫu, dải phải từ tấm xanh PHẢI (giữ đúng hoạ tiết hai bên như mẫu).
  - Mẫu có 4 ô 2.2:1 → giữ 3 ô (chủ app chọn 28/11/2026), bỏ ô 4; nối dài thân viền kem CÓ SẴN của mỗi ô cho lòng ô đúng 3:2.
  - "Happy wedding", tim, nét lượn, hoa hồng, hoa nhỏ, đường vàng: giữ nguyên.
  - Xoá chữ lồng M&N + ngày (lấp bằng nền xanh xung quanh) → app vẽ chữ CHUNG của luồng Wedding.
  - QR đặt vào khoảng xanh trống cạnh chữ lồng (dải trái: bên phải · dải phải: bên trái — đối xứng với hoa).
Chạy: python scripts/make-frame-wd-ghep-sage.py   (đầu vào: flows/wedding/src/sage-goc.png)
"""
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
from frame_ghep import slot32, punch, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'sage-goc.png')
ID, FILE = 'WD-C-sage', 'sage'
CREAM = '#f8f3e3'
MONO_FF, DATE_FF = '"Cormorant Garamond", "YB Serif", Georgia, serif', '"Noto Serif", Georgia, serif'
MAT_TOP, MAT_BOT = 9, 8                      # viền kem ngoài lòng trắng (trên / dưới)

PANELS = [   # số đo trên ảnh mẫu
    dict(crop=(160, 593), inner_x=(199, 556), inner=[(279, 439), (464, 624), (649, 811), (837, 998)],
         erase=[(328, 1028, 454, 1138), (334, 1143, 468, 1170)],
         qr=(489, 1071, 74), mono=dict(cx=392, m=1097, amp=1110, n=1135, size=93), date=dict(cx=401, y=1165)),
    dict(crop=(638, 1071), inner_x=(674, 1035), inner=[(242, 410), (436, 603), (631, 798), (825, 991)],
         erase=[(800, 1020, 925, 1132), (802, 1141, 941, 1168)],
         qr=(655, 1012, 74), mono=dict(cx=862, m=1082, amp=1098, n=1127, size=93), date=dict(cx=870, y=1162)),
]


def fill(a, mask):
    """Lấp chữ bằng nền xanh xung quanh (tích chập chuẩn hoá); chỉ lấy màu từ điểm nền tối (bỏ nét kem/sáng)."""
    out = a.astype(np.float32).copy()
    lum = out[..., :3].mean(2)
    known = (~mask & (lum < 160)).astype(np.float32)
    for sig in (1.5, 3, 6, 12, 24):
        w = ndi.gaussian_filter(known, sig)
        for c in range(3):
            v = ndi.gaussian_filter(out[..., c] * known, sig) / np.maximum(w, 1e-6)
            out[..., c] = np.where(mask & (w > 1e-3), v, out[..., c])
        known = np.maximum(known, (w > 0.2).astype(np.float32) * mask)
    return out.clip(0, 255).astype(np.uint8)


def strip(src, P):
    a = src.copy()
    lum = a[..., :3].astype(int).mean(2)
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in P['erase']:
        m[y0:y1, x0:x1] |= lum[y0:y1, x0:x1] > 150          # nét chữ kem trên nền xanh
    a = fill(a, ndi.binary_dilation(m, iterations=2))
    inner = P['inner']
    W = P['inner_x'][1] - P['inner_x'][0]
    need = round(W / 1.5)
    # đoạn hàng: 3 ô đầu, mỗi ô nhân đôi đoạn giữa (viền kem 2 bên + lòng trắng) cho đủ cao; bỏ ô 4
    segs, y = [], 0
    for t, b in inner[:3]:
        n = need - (b - t)
        mid = (t + b) // 2
        segs += [(y, mid), (mid - n, mid)]
        y = mid
    cut0, cut1 = inner[3][0] - MAT_TOP - 1, inner[3][1] + MAT_BOT + 3   # bỏ trọn ô 4: viền kem + hàng bóng đổ trên / dưới
    segs += [(y, cut0), (cut1, a.shape[0])]
    rows = np.concatenate([a[s:e] for s, e in segs], 0)
    x0, x1 = P['crop']

    def Y(yy):                                             # y gốc → y sau ghép (bỏ qua các đoạn nhân đôi: chỉ số lẻ < 6)
        acc = 0
        for i, (s, e) in enumerate(segs):
            if not (i % 2 == 1 and i < 6) and s <= yy < e:
                return acc + (yy - s)
            acc += e - s
        return acc
    return Image.fromarray(rows[:, x0:x1], 'RGBA'), Y


def build():
    src = np.asarray(Image.open(SRC).convert('RGBA'))
    built = [strip(src, P) for P in PANELS]
    s = min(600 / built[0][0].width, 1800 / max(im.height for im, _ in built))
    sheet = Image.new('RGBA', (1200, 1800), (0, 0, 0, 0))
    slots_by_strip, texts, qrs = [], [], []
    R = round
    for k, ((im, Y), P) in enumerate(zip(built, PANELS)):
        w, h = R(im.width * s), R(im.height * s)
        ox, oy = 600 * k + (600 - w) // 2, (1800 - h) // 2
        sheet.alpha_composite(im.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA'), (ox, oy))
        X = lambda x: ox + (x - P['crop'][0]) * s
        YY = lambda y: oy + Y(y) * s
        lst = []
        for t, b in P['inner'][:3]:
            top, bot = YY(t), YY(b - 1) + s
            lst.append(dict(slot32(X(P['inner_x'][0]), top, X(P['inner_x'][1]) - X(P['inner_x'][0]), bot - top), radius=0))
        slots_by_strip.append(lst)
        qx, qy, qs = P['qr']
        qrs.append({'x': R(X(qx)), 'y': R(YY(qy))})
        mo, dt = P['mono'], P['date']
        texts += [
            {'id': 'mono1', 'label': 'Chữ lồng – chữ cái 1', 'value': 'M', 'x': R(X(mo['cx'] + 6)), 'y': R(YY(mo['m'])), 'size': R(mo['size'] * s), 'ff': MONO_FF, 'weight': '500', 'color': CREAM, 'align': 'right'},
            {'id': 'monoConn', 'label': 'Chữ lồng – chữ nối', 'value': '&', 'x': R(X(mo['cx'])), 'y': R(YY(mo['amp'])), 'size': R(mo['size'] * 0.48 * s), 'ff': MONO_FF, 'weight': '500', 'color': CREAM, 'align': 'center'},
            {'id': 'mono2', 'label': 'Chữ lồng – chữ cái 2', 'value': 'N', 'x': R(X(mo['cx'] - 4)), 'y': R(YY(mo['n'])), 'size': R(mo['size'] * s), 'ff': MONO_FF, 'weight': '500', 'color': CREAM, 'align': 'left'},
            {'id': 'date', 'label': 'Ngày cưới', 'value': '25.10.2026', 'dateFmt': 'dd.mm.yyyy', 'x': R(X(dt['cx'])), 'y': R(YY(dt['y'])), 'size': R(25 * s), 'ff': DATE_FF, 'weight': '400', 'color': CREAM, 'align': 'center', 'ls': R(5 * s), 'fit': R(140 * s)},
        ]
    slots = slots_by_strip[0] + slots_by_strip[1]          # dải trái 1-2-3 rồi dải phải (app: ô i ← ảnh i % 3)
    sheet = punch(sheet, slots)                            # lòng ô trong suốt (viền kem + chỉ vàng giữ nguyên)
    sheet.save(os.path.join(DIR, FILE + '.png'), optimize=True)
    entry = {
        'id': ID, 'name': 'Xanh Lá Xô Thơm – Happy Wedding', 'mode': 'C', 'photos': 3,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots,
        'background': '#f8f5ec', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': {'size': R(PANELS[0]['qr'][2] * s), 'label': False, 'at': qrs},
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry)
    return entry


if __name__ == '__main__':
    print(json.dumps(build(), ensure_ascii=False))
