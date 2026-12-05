# -*- coding: utf-8 -*-
"""Khung Wedding · TrueLove (kiểu C) "Hoa Đỏ Rượu" — GHÉP từ ảnh mẫu của chủ app, KHÔNG vẽ lại chi tiết.

Chủ app (28/11/2026): hoa, lá, chữ tên, ngày, gạch… phải là pixel CẮT từ ảnh mẫu, ghép lại giống mẫu.
Chỉ đổi những gì bắt buộc để in được:
  - Ảnh mẫu (762×2064, RGB) có nền ca-rô "trong suốt" in thẳng vào ảnh → phần hoa ló ra NGOÀI tấm thiệp
    (đè lên ô ảnh 3 và lòi ra mép trái) được tách khỏi ô ca-rô. Phần nằm trên tấm thiệp trắng giữ nguyên 100%.
  - Ô ảnh mẫu 4:3 → ô 3:2 (luật in toàn bộ khung chụp), cùng mép trái/phải, cùng bề dày viền trắng như mẫu.
  - Toàn bộ thiết kế thu cùng một tỉ lệ (0.79) để vừa dải 2×6 (558 px) mà hoa không lấn qua đường cắt x = 600.
Bố cục tờ: 1200×1800 = 2 dải 558×1728 ở (36,36) và (606,36) (PRINT_STD.layouts.C). Logo + QR do app vẽ ở đáy dải.

Chạy:  python scripts/make-frame-wd-truelove-hoa.py
Đầu vào: C:\\YoungBooth-Frames\\flows\\wedding\\src\\truelove-hoa-goc.png
Đầu ra:  C:\\YoungBooth-Frames\\flows\\wedding\\truelove-hoa.png (overlay) + in ra khối JSON cho frames.json
"""
import json
import os
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from frame_ghep import inpaint

ROOT = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(ROOT, 'src', 'truelove-hoa-goc.png')
OUT = os.path.join(ROOT, 'truelove-hoa.png')

SHEET = (1200, 1800)
STRIPS = [(36, 36), (606, 36)]
STRIP = (558, 1728)

# ---- số đo trên ảnh mẫu (px gốc) ----
X0 = 18                          # mép trái xa nhất của hoa (lòi ra ngoài khung)
FRAME_TOP = 35                   # mép trên khung trắng
WIN_X0, WIN_X1 = 80, 681         # mép trái / phải ô ảnh
WIN_TOP, WIN_GAP = 76, 30        # mép trên ô 1, khe giữa 2 ô
CARD = (39, 1503, 721, 2011)     # tấm thiệp dưới (x0, y0, x1, y1) — trắng, góc bo ~5px (bỏ hàng mép lẫn bóng)
PIECE = (X0, 1420, 724, 2018)    # mảng cắt: hoa hồng ló lên ô 3 (từ y≈1425) + cả tấm thiệp

TEXT_BOXES = [(250, 1515, 702, 1832),   # "Hương" · "NAM" · "Dat" (chữ mẫu)
              (296, 1930, 480, 1982)]   # số ngày "02.08.2026" (2 gạch hai bên ở x 233–290 / 487–542 giữ nguyên)
SWASH_BOXES = [(232, 1520, 252, 1700)]  # đầu nét móc chữ "H" nằm sát lá
INK = '#560f24'                         # đỏ rượu của chữ mẫu
S = 558 / (724 - X0)             # 0.79 — một tỉ lệ cho tất cả
TOP = 70                         # khung bắt đầu cách đỉnh dải (cân với hàng logo/QR ở đáy)

# ---- ô ảnh 3:2 trong dải ----
SLOT_X = round((WIN_X0 - X0) * S)                    # 49
SLOT_W = round((WIN_X1 - WIN_X0) * S) // 3 * 3       # 474 (chia hết 3 để đúng 3:2)
SLOT_H = SLOT_W * 2 // 3                             # 316
GAP = round(WIN_GAP * S)
SLOT_YS = [TOP + round((WIN_TOP - FRAME_TOP) * S) + i * (SLOT_H + GAP) for i in range(3)]
CARD_TOP = SLOT_YS[2] + SLOT_H                       # thiệp dính sát đáy ô 3 như mẫu


def piece():
    """Cắt mảng hoa + thiệp. Trong tấm thiệp: giữ nguyên pixel (đục). Ngoài thiệp: bỏ ô ca-rô xám."""
    im = Image.open(SRC).convert('RGB')
    a = np.asarray(im.crop(PIECE)).astype(np.float32)
    # Xoá chữ tên + ngày mẫu trên tấm thiệp TRẮNG (chủ app 28/11: tên/ngày dùng chung cho mọi khung Wedding, app tự vẽ).
    # Trong các hộp này chỉ có chữ trên nền trắng → điểm không trắng = nét chữ → tô trắng như nền thiệp. 2 gạch ngang: giữ.
    lum0 = a.mean(2)
    m = np.zeros(lum0.shape, bool)
    for x0, y0, x1, y1 in TEXT_BOXES:
        b = (slice(y0 - PIECE[1], y1 - PIECE[1]), slice(x0 - PIECE[0], x1 - PIECE[0]))
        m[b] |= lum0[b] < 252                                # nét chữ + quầng mờ quanh nét (nền thiệp ≈ 254)
    for x0, y0, x1, y1 in SWASH_BOXES:                       # nét móc chữ "H" sát lá: chỉ điểm đỏ rượu (lá xanh giữ nguyên)
        b = (slice(y0 - PIECE[1], y1 - PIECE[1]), slice(x0 - PIECE[0], x1 - PIECE[0]))
        m[b] |= (a[..., 0] - a[..., 1] > 40)[b]
    from scipy import ndimage as ndi
    m = ndi.binary_dilation(m, iterations=3)
    a = inpaint(a, m, known=lum0 >= 252)                      # lấp bằng màu thiệp sạch xung quanh
    mx, mn = a.max(2), a.min(2)
    sat, lum = mx - mn, a.mean(2)
    # Ô ca-rô: 2 tông xám ~160 / ~218, gần như không màu (sat ≤ 5). Hoa/lá: có màu, hoặc rất đậm, hoặc trắng sáng hơn ô ca-rô.
    alpha = np.clip(np.maximum.reduce([(sat - 5) / 12, (110 - lum) / 30, (lum - 232) / 8]), 0, 1)
    h, w = alpha.shape
    yy, xx = np.mgrid[0:h, 0:w]
    gx, gy = xx + PIECE[0], yy + PIECE[1]
    cx0, cy0, cx1, cy1 = CARD
    card = (gx >= cx0) & (gx < cx1) & (gy >= cy0) & (gy < cy1)
    r = 6                                                # góc bo của thiệp → góc dùng cách tách nền
    for qx, qy in ((cx0, cy0), (cx1 - 1, cy0), (cx0, cy1 - 1), (cx1 - 1, cy1 - 1)):
        card &= ~((abs(gx - qx) < r) & (abs(gy - qy) < r))
    # Ngoài thiệp và ngoài ô ảnh (chỗ sẽ là nền trắng của dải): điểm xám không màu = bóng mép khung / bóng thiệp
    # in trên ô ca-rô → bỏ, kẻo in ra thành vệt xám mờ. Pixel hoa/lá có màu (sat ≥ 12) giữ nguyên.
    window = (gx >= WIN_X0) & (gx < WIN_X1) & (gy < cy0)
    grey = (sat < 12) & (lum > 70)           # bóng thiệp tối tới ~96; xám rất sáng (trắng trên nền trắng) bỏ cũng không đổi gì
    alpha = np.where(~card & ~window & grey, 0.0, alpha)
    alpha = np.where(card, 1.0, alpha)
    rgba = Image.fromarray(np.dstack([a, alpha * 255]).astype(np.uint8), 'RGBA')
    # thu nhỏ trên ảnh nhân sẵn alpha (không loang viền xám)
    small = rgba.convert('RGBa').resize((round(w * S), round(h * S)), Image.LANCZOS).convert('RGBA')
    return small


def build():
    pc = piece()
    at = (round((PIECE[0] - X0) * S), CARD_TOP - round((CARD[1] - PIECE[1]) * S))
    sheet = Image.new('RGBA', SHEET, (255, 255, 255, 255))
    for sx, sy in STRIPS:
        strip = Image.new('RGBA', STRIP, (255, 255, 255, 255))
        hole = Image.new('RGBA', (SLOT_W, SLOT_H), (0, 0, 0, 0))
        for y in SLOT_YS:
            strip.paste(hole, (SLOT_X, y))                   # ô ảnh trong suốt (góc vuông như mẫu)
        strip.alpha_composite(pc, at)
        sheet.paste(strip, (sx, sy))
    sheet.save(OUT, optimize=True)


def entry():
    slots = [dict(x=STRIPS[si][0] + SLOT_X, y=STRIPS[si][1] + y, w=SLOT_W, h=SLOT_H, radius=0)
             for si in (0, 1) for y in SLOT_YS]              # dải trái 1-2-3 rồi dải phải (app: ô i ← ảnh i % 3)
    return {
        'id': 'WD-C-truelove-hoa', 'name': 'TrueLove – Hoa Đỏ Rượu', 'mode': 'C', 'photos': 3,
        'canvas': dict(w=SHEET[0], h=SHEET[1]), 'slots': slots,
        'background': '#ffffff', 'overlay': 'truelove-hoa.png', 'thumb': 'truelove-hoa-thumb.png',
        'logo': dict(src='file:///C:/YoungBooth-Frames/logo.png', xs=[133, 703], y=1668, h=50),
        'qr': dict(size=96, label=False, at=[dict(x=470, y=1640), dict(x=1040, y=1640)]),
        'texts': texts(),                                    # tên + ngày CHUNG của luồng Wedding, đúng chỗ chữ mẫu
    }


def texts():
    """Toạ độ chữ mẫu (px gốc) → toạ độ in của 2 dải. Chữ viết tay mẫu ≈ Great Vibes; ngày ≈ serif."""
    X = lambda x: [round(sx + (x - X0) * S) for sx, _ in STRIPS]
    Y = lambda y: round(STRIPS[0][1] + CARD_TOP + (y - CARD[1]) * S)
    script = '"Great Vibes", cursive'
    return [
        dict(id='name1', label='Tên thứ nhất', value='Hương', xs=X(462), y=Y(1665), size=round(190 * S), ff=script,
             color=INK, align='center', fit=round(440 * S)),
        dict(id='name2', label='Tên thứ hai', value='Đạt', xs=X(500), y=Y(1805), size=round(190 * S), ff=script,
             color=INK, align='center', fit=round(330 * S)),
        dict(id='date', label='Ngày cưới', value='02.08.2026', dateFmt='dd.mm.yyyy', xs=X(389), y=Y(1972), size=round(40 * S),
             ff='"Noto Serif", Georgia, serif', weight='400', color=INK, align='center', ls=round(1 * S), fit=round(185 * S)),
    ]


if __name__ == '__main__':
    build()
    print(json.dumps(entry(), ensure_ascii=False, indent=2))
