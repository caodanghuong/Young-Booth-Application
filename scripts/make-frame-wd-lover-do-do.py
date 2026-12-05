# -*- coding: utf-8 -*-
"""Khung Wedding · Lover (A, 1 ảnh, tờ ngang 1800×1200) — GHÉP từ ảnh mẫu chủ app (28/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/lover-do-do-goc.png (1536×1024 RGB, ô ảnh + lề ngoài là nền ca-rô in sẵn)
  viền đỏ đô quanh ô ảnh, dải đỏ dưới: tên 2 dòng (chữ HOA) · "SAVE the DATE" · "25 | 10 | 2025".

Chỉ cắt / ghép pixel gốc:
  - Viền đỏ, dải đỏ, chữ "SAVE the DATE": giữ nguyên pixel. Bỏ lề ca-rô ngoài viền (nền trong suốt của ảnh mẫu).
  - Xoá 2 dòng tên + ngày (lấp màu đỏ xung quanh) → app vẽ tên / ngày CHUNG của luồng Wedding
    (name1 / name2 viết HOA, dateFmt 'dd | mm | yyyy'), đổi 1 lần trong ⚙️ Cài đặt là mọi khung Wedding ăn theo.
  - Ô mẫu dẹt 1466×799 (1.83) → lòng ô thêm hàng (trong suốt) cho đúng 3:2. Tờ 4×6 cũng 3:2 nên phần cao thêm
    bù bằng bề ngang: nhân đôi 1 cột đỏ của viền trái + viền phải (viền đỏ phẳng, không hoa văn).
Chạy: python -I scripts/make-frame-wd-lover-do-do.py
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import inpaint, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'lover-do-do-goc.png')
FILE = 'lover-do-do'
ID, NAME = 'WD-A-lover-do-do', 'Lover – Save The Date Đỏ Đô'
SERIF = '"Cormorant Garamond", "YB Serif", Georgia, serif'
INK = '#fbf4f0'

CROP = (12, 13, 1524, 999)           # mép ngoài viền đỏ (bỏ lề ca-rô)
INNER = (35, 37, 1501, 836)          # lòng ô — đục trong suốt (toạ độ ảnh gốc)
NAMES_BOX = (112, 870, 375, 968)     # 2 dòng tên mẫu (xoá, gồm bóng chữ)
DATE_BOX = (1188, 878, 1440, 932)    # "25 | 10 | 2025" (xoá)
PAD_COLS = (23, 1512)                # cột đỏ giữa viền trái / phải
NAME1 = dict(x=127, base=909)        # chữ HOA cao 27 px (882→908)
NAME2 = dict(x=127, base=954)        # (927→953)
NAME_SIZE, NAME_FIT = 45, 330        # fit: tới trước chữ "SAVE" (x 472)
DATE = dict(x=1200, base=918, size=38, fit=300)   # chữ số cao 29 px (889→917) ≈ Noto Serif 40


def erase(a, boxes):
    """Xoá chữ sáng (và bóng tối) trên nền đỏ phẳng → lấp bằng màu đỏ xung quanh."""
    lum = a.mean(2)
    red = np.median(lum[850:870, 40:110])   # mẫu nền đỏ của dải dưới, trái chữ tên
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in boxes:
        d = np.abs(lum[y0:y1, x0:x1] - red)
        m[y0:y1, x0:x1] |= d > 6
    m = ndi.binary_dilation(m, iterations=4)
    return inpaint(a, m, known=np.abs(lum - red) <= 6).clip(0, 255).astype(np.uint8)


def main():
    a = np.asarray(Image.open(SRC).convert('RGB')).copy()
    a = erase(a, [NAMES_BOX, DATE_BOX])
    H0, W0 = a.shape[:2]
    ix0, iy0, ix1, iy1 = INNER
    alpha = np.full((H0, W0), 255, np.uint8)
    alpha[iy0:iy1, ix0:ix1] = 0
    rgba = np.dstack([a, alpha])
    cx0, cy0, cx1, cy1 = CROP

    # 1) thêm hàng giữa lòng ô cho đúng 3:2
    dr = round((ix1 - ix0) / 1.5) - (iy1 - iy0)
    mid = (iy0 + iy1) // 2
    rows = list(range(cy0, mid)) + [mid] * dr + list(range(mid, cy1))
    rgba = rgba[rows]
    H = rgba.shape[0]
    # 2) bề ngang bù để cả tờ = 3:2 — chia đều 2 viền đỏ trái / phải
    dc = round(H * 1.5) - (cx1 - cx0)
    add = [dc // 2, dc - dc // 2]
    cols, ins = [], []
    for x in range(cx0, cx1):
        cols.append(x)
        if x in PAD_COLS:
            k = add[PAD_COLS.index(x)]
            ins.append((len(cols), k, x))
            cols += [x] * k
    out = rgba[:, cols].copy()
    for p, k, x in ins:   # cột chèn: trung vị 7 cột quanh (viền đỏ phẳng) → không kéo hạt nhiễu thành sọc
        out[:, p:p + k] = np.median(rgba[:, x - 3:x + 4], 1).astype(np.uint8)[:, None]
    Wn = out.shape[1]
    sx, sy = 1800 / Wn, 1200 / H
    im = Image.fromarray(out, 'RGBA').convert('RGBa').resize((1800, 1200), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    X = lambda x: (x - cx0 + (add[0] if x > PAD_COLS[0] else 0) + (add[1] if x > PAD_COLS[1] else 0)) * sx
    Y = lambda y: (y - cy0 + (dr if y >= mid else 0)) * sy
    R = round
    x, y, w, h = X(ix0), Y(iy0), (ix1 - ix0) * sx, (iy1 - iy0 + dr) * sy
    sw = int(np.ceil(max(w, h * 1.5) / 3)) * 3          # ô 3:2 nhỏ nhất phủ kín lòng ô
    sh = sw * 2 // 3
    slot = dict(x=R(x + (w - sw) / 2), y=R(y + (h - sh) / 2), w=sw, h=sh, radius=0)
    s = (sx + sy) / 2
    name = lambda tid, label, val, P: dict(id=tid, label=label, value=val, x=R(X(P['x'])), y=R(Y(P['base'])), size=R(NAME_SIZE * s),
                                           ff=SERIF, weight='600', color=INK, align='left', ls=R(1 * s), upper=True, fit=R(NAME_FIT * s))
    texts = [
        name('name1', 'Tên thứ nhất', 'Thiên Ân', NAME1),
        name('name2', 'Tên thứ hai', 'Quỳnh Anh', NAME2),
        dict(id='date', label='Ngày cưới', value='25 | 10 | 2025', dateFmt='dd | mm | yyyy', x=R(X(DATE['x'])), y=R(Y(DATE['base'])),
             size=R(DATE['size'] * s), ff='"Noto Serif", Georgia, serif', weight='400', color=INK, align='left', ls=-1,
             fit=R(DATE['fit'] * s)),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'A', 'photos': 1,
        'canvas': {'w': 1800, 'h': 1200}, 'slots': [slot],
        'background': '#841020', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': R(X(1490)), 'y': R(Y(988)), 'size': 17},   # chữ thương hiệu nhỏ góc phải dưới dải đỏ (tự chọn màu sáng)
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD-A-lover-save-date')   # đứng đầu → khung mặc định của Lover
    print(ID, 'dr', dr, 'dc', add, 'size', Wn, 'x', H, 'slot', slot, file=sys.stderr)


if __name__ == '__main__':
    main()
