# -*- coding: utf-8 -*-
"""Khung Wedding · Lover (A, 1 ảnh, tờ ngang 1800×1200) — GHÉP từ ảnh mẫu chủ app (29/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/lover-nha-nhu-goc.png (1536×1024 RGB)
  nền đỏ đô phủ kín, ô ảnh trắng bo góc + chỉ trắng, nhánh lá / tim / đường cong nét trắng,
  tên viết tay ở góc trên trái (tên 1), góc trên phải (tên 2) và dưới ô ("Tên 1 ♥ Tên 2"), ngày + "Forever together".

Rule luồng Wedding (memory wedding-frame-rules):
  - Nhánh lá, tim, đường cong, chỉ trắng, chữ "Forever together", tim giữa 2 tên: giữ nguyên pixel (đúng màu).
  - Xoá 4 chỗ tên + ngày (lấp màu đỏ xung quanh) → app vẽ tên / ngày CHUNG của luồng Wedding (name1 / name2, dateFmt 'dd.mm.yyyy').
  - Lòng ô trắng → trong suốt (mép ô lẫn chỉ trắng / đỏ → tách trắng ra cho mép mượt).
  - Ô mẫu rất dẹt 1364×670 → nhân đôi 1 hàng trơn giữa ô cho đúng 3:2. Tờ cũng 3:2 → bề ngang bù ở 2 mép nền đỏ
    (cột sát mép tờ: chỉ có đường cong mảnh ở dải dưới đi qua → đường cong kéo dài phẳng ra mép).
Chạy: python -I scripts/make-frame-wd-lover-nha-nhu.py
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import inpaint, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'lover-nha-nhu-goc.png')
FILE = 'lover-nha-nhu'
ID, NAME = 'WD-A-lover-nha-nhu', 'Lover – Đỏ Đô Nhánh Lá Forever'
SCRIPT = '"Great Vibes", "YB Script", cursive'
SERIF = '"Noto Serif", Georgia, serif'
INK = '#fdf8f3'

WIN = (86, 130, 1450, 800)           # lòng ô trắng (x0, y0, x1, y1)
ERASE = [
    (55, 10, 278, 100), (55, 100, 250, 124),   # "Nhà" trên trái (né cuống nhánh lá x ≥ 255 ở y > 100)
    (1212, 15, 1396, 122),                     # "Như" trên phải (nhánh lá từ x 1400)
    (500, 812, 712, 930),                      # "Nhà" dưới (lá trái tới x 460 · tim 762–797 giữ nguyên)
    (845, 812, 1045, 930),                     # "Như" dưới (lá phải từ x 1070)
    (684, 912, 852, 944),                      # "04.07.2026" (2 gạch y 957 + "Forever together" y ≥ 950 giữ nguyên)
]
Y_INS = 460                          # hàng trơn giữa ô
X_INS = (10, 1525)                   # cột nền đỏ sát 2 mép tờ (không tim / lá; chỉ đường cong dải dưới đi qua)
TOP1 = dict(x=65, base=92, align='left', fit=205, size=104)     # tên 1 góc trên trái
TOP2 = dict(x=1215, base=92, align='left', fit=180, size=104)   # tên 2 góc trên phải
BOT1 = dict(x=705, base=898, align='right', fit=245, size=108)   # tên 1 trái tim
BOT2 = dict(x=852, base=898, align='left', fit=215, size=108)    # tên 2 phải tim
DATE = dict(cx=769, base=938, size=28, fit=170)                  # chữ số cao 20 px (919→938), giãn chữ


def erase(a, boxes):
    lum = a.mean(2)
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in boxes:
        m[y0:y1, x0:x1] |= lum[y0:y1, x0:x1] > 62           # nét trắng + viền mờ (nền đỏ ≈ 49)
    m = ndi.binary_dilation(m, iterations=3)
    known = np.zeros_like(m)
    for x0, y0, x1, y1 in boxes:
        known[max(0, y0 - 12):y1 + 12, max(0, x0 - 12):x1 + 12] = True
    known &= ~m & (lum < 60)
    out = inpaint(a, m, known=known)
    sm = np.dstack([ndi.gaussian_filter(out[..., c], 3) for c in range(3)])
    mm = ndi.binary_dilation(m, iterations=2)
    out[mm] = sm[mm]
    return out.clip(0, 255).astype(np.uint8)


def main():
    a = np.asarray(Image.open(SRC).convert('RGB')).copy()
    a = erase(a, ERASE)
    H0, W0 = a.shape[:2]
    af = a.astype(np.float32)
    lum = af.mean(2)
    lab, _ = ndi.label(lum >= 150)                          # cả vân giấy nhạt trong ô (khe đỏ ngăn ô với chỉ trắng bên ngoài)
    hole = ndi.binary_fill_holes(lab == lab[450, 768])
    # mép ô: 1 px giáp khe đỏ (chỉ trắng ở ngoài cách ô ~3 px) → pha giữa đỏ và trắng → đỏ trong suốt theo độ sáng
    near = ndi.binary_dilation(hole, iterations=1) & ~hole
    red = np.median(af[440:480, 30:60].reshape(-1, 3), 0)
    al = np.clip((252 - lum) / (252 - red.mean()), 0, 1)
    alpha = np.full((H0, W0), 255, np.float32)
    alpha[hole] = 0
    alpha[near] = al[near] * 255
    rgb = af.copy()
    rgb[near] = red
    full = np.dstack([rgb, alpha])

    x0, y0, x1, y1 = WIN
    N = round((x1 - x0) / 1.5) - (y1 - y0)
    rows = list(range(0, Y_INS)) + [Y_INS] * N + list(range(Y_INS, H0))
    full = full[rows]
    H = full.shape[0]
    dc = round(H * 1.5) - W0
    add = [dc // 2, dc - dc // 2]
    cols = []
    for x in range(W0):
        cols.append(x)
        if x in X_INS:
            cols += [x] * add[X_INS.index(x)]
    out = full[:, cols].clip(0, 255).astype(np.uint8)
    Wn = out.shape[1]
    sx, sy = 1800 / Wn, 1200 / H
    im = Image.fromarray(out, 'RGBA').convert('RGBa').resize((1800, 1200), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    X = lambda x: (x + (add[0] if x > X_INS[0] else 0) + (add[1] if x > X_INS[1] else 0)) * sx
    Y = lambda y: (y + (N if y >= Y_INS else 0)) * sy
    R = round
    x, y, w, h = X(x0), Y(y0), (x1 - x0) * sx, (y1 - y0 + N) * sy
    sw = int(np.ceil(max(w, h * 1.5) / 3)) * 3          # 3:2 nhỏ nhất phủ kín ô (góc bo che góc ảnh như mẫu)
    sh = sw * 2 // 3
    slot = dict(x=R(x + (w - sw) / 2), y=R(y + (h - sh) / 2), w=sw, h=sh, radius=0)
    s = (sx + sy) / 2
    name = lambda tid, label, val, P: dict(id=tid, label=label, value=val, x=R(X(P['x'])), y=R(Y(P['base'])), size=R(P['size'] * s),
                                           ff=SCRIPT, color=INK, align=P['align'], fit=R(P['fit'] * s))
    texts = [
        name('name1', 'Tên thứ nhất', 'Nhà', TOP1),
        name('name2', 'Tên thứ hai', 'Như', TOP2),
        name('name1', 'Tên thứ nhất', 'Nhà', BOT1),
        name('name2', 'Tên thứ hai', 'Như', BOT2),
        dict(id='date', label='Ngày cưới', value='04.07.2026', dateFmt='dd.mm.yyyy', x=R(X(DATE['cx'])), y=R(Y(DATE['base'])),
             size=R(DATE['size'] * s), ff=SERIF, weight='400', color=INK, align='center', ls=R(3 * s), fit=R(DATE['fit'] * s)),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'A', 'photos': 1,
        'canvas': {'w': 1800, 'h': 1200}, 'slots': [slot],
        'background': '#7e0214', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': R(X(1500)), 'y': R(Y(1010)), 'size': 15},
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD-A-lover-no-do-tim')   # đứng đầu → khung mặc định của Lover
    print(ID, 'N', N, 'dc', add, 'size', Wn, 'x', H, 'slot', slot, file=sys.stderr)


if __name__ == '__main__':
    main()
