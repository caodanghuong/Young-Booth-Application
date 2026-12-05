# -*- coding: utf-8 -*-
"""Khung Wedding · LoveSick (B) "Cưới Hoa Hồng – L&N" — GHÉP từ ảnh mẫu chủ app (Downloads/"Khung ảnh cưới L&N lãng mạn.png",
1086×1448, nền trong suốt thật; chủ app chọn bản này 28/11/2026 vì bản dán chat chỉ 316×453).

Chỉ cắt / ghép pixel gốc (frame_ghep.py):
  - Giữ nguyên tấm thiệp giấy vân nổi, hoa hồng các góc, quầng mờ trắng ở mép ô ảnh.
  - Ô 2 của mẫu cao hơn 3:2 → CẮT BỚT 31 hàng ở đoạn viền trơn cạnh ô 2 (hai bên không có hoa). Ô 1 ≈ 3:2 sẵn.
  - Xoá nét chữ L&N, "Hoàng Long", "&", "Ngọc Nhi", ngày (chỉ đúng nét chữ, lấp bằng nền giấy xung quanh)
    → app vẽ chữ CHUNG của luồng Wedding (Cài đặt → Luồng chụp). Đường kẻ + ngôi sao cạnh ngày: giữ.
  - QR (mẫu không có) đặt ở khoảng giấy trống góc dưới-phải của thiệp.
Chạy: python scripts/make-frame-wd-ghep-rose-ln.py   (đầu vào: flows/wedding/src/rose-ln-goc.png)
"""
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
from frame_ghep import load, place, slot32, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'rose-ln-goc.png')
ID, FILE = 'WD-B-rose-ln', 'rose-ln'
CARD = (90, 17, 995, 1423)                     # khung bao tấm thiệp (x0, y0, x1, y1)
WIN1, WIN2 = (182, 177, 905, 653), (183, 680, 905, 1193)
CUT = (840, 31)                                # bỏ 31 hàng từ y = 840 (viền trơn cạnh ô 2)
WINE, AMP, INK = '#981b2a', '#dfcabb', '#2e2b26'
SERIF, SCRIPT = '"YB Serif", Georgia, serif', '"Great Vibes", cursive'


def text_mask(a):
    rgb = a[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lum = rgb.mean(2)
    m = np.zeros(lum.shape, bool)
    box = lambda x0, y0, x1, y1: (slice(y0, y1), slice(x0, x1))
    wine = (r - g > 45) & (r > 90)
    for bx in [box(195, 1178, 565, 1300), box(213, 1178, 565, 1312), box(280, 1178, 565, 1348),
               box(615, 1250, 905, 1400), box(465, 25, 630, 165)]:   # 2 tên (cả nét móc) + chữ lồng
        m[bx] |= wine[bx]
    bx = box(550, 1215, 640, 1330); m[bx] |= ((r - b > 27) & (lum < 232))[bx]                   # "&" nhạt
    bx = box(850, 1352, 985, 1389); m[bx] |= (lum < 150)[bx]                                     # ngày
    # chữ mẫu có quầng sáng nổi (emboss) quanh nét → nới vùng xoá 8px; không lấn sang đường kẻ + ngôi sao dưới ngày
    m = ndi.binary_dilation(m, iterations=8)
    m[1387:1398, 712:992] = False                                 # đường kẻ + ngôi sao dưới ngày: giữ nguyên
    return m


def fill(a, mask):
    """Lấp vùng chữ bằng màu nền giấy xung quanh (tích chập chuẩn hoá, từ gần ra xa) — không đụng pixel ngoài vùng chữ."""
    out = a.astype(np.float32).copy()
    # chỉ lấy màu từ giấy thường quanh chữ (bỏ vệt sáng emboss, mép thiệp, nét tối) → chỗ lấp cùng tông giấy
    lum = out[..., :3].mean(2)
    paper = np.median(lum[~mask & (a[..., 3] > 240)])
    known = (~mask & (np.abs(lum - paper) < 14) & (a[..., 3] > 240)).astype(np.float32)
    mask = mask | ((~mask) & (known == 0) & ndi.binary_dilation(mask, iterations=1) & (np.abs(lum - paper) >= 14) & (lum > paper))
    for sig in (1.5, 3, 6, 12, 24):
        w = ndi.gaussian_filter(known, sig)
        for c in range(4):
            v = ndi.gaussian_filter(out[..., c] * known, sig) / np.maximum(w, 1e-6)
            out[..., c] = np.where(mask & (w > 1e-3), v, out[..., c])
        known = np.maximum(known, (w > 0.2).astype(np.float32) * mask)
    return out.clip(0, 255).astype(np.uint8)


def build():
    a = np.asarray(load(SRC)).copy()
    a = fill(a, text_mask(a))
    y, n = CUT
    a = np.concatenate([a[:y], a[y + n:]], 0)                     # cắt bớt đoạn viền trơn
    Y = lambda yy: yy - n if yy >= y + n else yy
    x0, y0, x1, y1 = CARD
    card = Image.fromarray(a[y0:Y(y1), x0:x1], 'RGBA')
    out, s, ox, oy = place(card, bg=(255, 255, 255, 0))           # giữ trong suốt (ô ảnh, bóng thiệp) — app tô nền trắng dưới
    X = lambda x: ox + (x - x0) * s
    P = lambda yy: oy + (Y(yy) - y0) * s
    slots = []
    for wx0, wy0, wx1, wy1 in (WIN1, WIN2):
        sl = slot32(X(wx0), P(wy0), X(wx1) - X(wx0), P(wy1) - P(wy0))
        slots.append(dict(sl, radius=14))
    # Ô ảnh: giữ đúng độ trong suốt của mẫu (quầng mờ ở mép ô là thiết kế); chỉ bảo đảm lõi ô trong suốt hẳn
    out.save(os.path.join(DIR, FILE + '.png'), optimize=True)
    R = lambda v: round(v)
    t = lambda **k: k
    entry = {
        'id': ID, 'name': 'Cưới Hoa Hồng – L&N', 'mode': 'B', 'photos': 2,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots, 'paper': '4x6', 'noRotate': False,
        'background': '#ffffff', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': {'size': R(78 * s), 'label': False, 'at': [{'x': R(X(902)), 'y': R(P(1212))}]},
        'brand': {'x': R(X(902) + 78 * s), 'y': R(P(1212) + 78 * s * 0.75)},   # luồng Wedding (không QR): chữ thương hiệu vào chỗ QR, không đè ngày
        'texts': [
            t(id='mono1', label='Chữ lồng – chữ cái 1', value='L', x=R(X(549)), y=R(P(125)), size=R(124 * s), ff=SERIF, weight='600', color=WINE, align='right'),
            t(id='monoConn', label='Chữ lồng – chữ nối', value='&', x=R(X(551)), y=R(P(150)), size=R(52 * s), ff=SERIF, weight='600', color=WINE, align='center'),
            t(id='mono2', label='Chữ lồng – chữ cái 2', value='N', x=R(X(553)), y=R(P(152)), size=R(124 * s), ff=SERIF, weight='600', color=WINE, align='left'),
            t(id='conn', label='Chữ nối 2 tên', value='&', x=R(X(596)), y=R(P(1322)), size=R(150 * s), ff=SCRIPT, color=AMP, align='center'),
            t(id='name1', label='Tên thứ nhất', value='Hoàng Long', x=R(X(216)), y=R(P(1300)), size=R(112 * s), ff=SCRIPT, color=WINE, align='left', fit=R(345 * s)),
            t(id='name2', label='Tên thứ hai', value='Ngọc Nhi', x=R(X(632)), y=R(P(1360)), size=R(112 * s), ff=SCRIPT, color=WINE, align='left', fit=R(212 * s)),
            t(id='date', label='Ngày cưới', value='10.11.2026', dateFmt='dd.mm.yyyy', x=R(X(982)), y=R(P(1385)), size=R(31 * s), ff='"Noto Serif", Georgia, serif', weight='400', color=INK, align='right', fit=R(130 * s)),
        ],
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry)
    return entry


if __name__ == '__main__':
    print(json.dumps(build(), ensure_ascii=False))
