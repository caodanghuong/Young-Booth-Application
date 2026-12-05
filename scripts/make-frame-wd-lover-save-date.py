# -*- coding: utf-8 -*-
"""Khung Wedding · Lover (A, 1 ảnh, tờ ngang 1800×1200) — GHÉP từ ảnh mẫu chủ app (28/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/lover-save-date-goc.png (1536×1024 RGB, ô ảnh là nền ca-rô in sẵn)
  thiệp trắng đổ bóng, ô ảnh viền xám mảnh, dưới ô: tên (chữ viết tay) + "—— SAVE THE DATE   20 September 2025 ——".

Chỉ cắt / ghép pixel gốc:
  - Viền thiệp, bóng đổ, viền ô, chữ "SAVE THE DATE" và 2 gạch ngang: giữ nguyên pixel.
  - Xoá tên "Hồng Hạnh & Ngọc Cường" + ngày "20 September 2025" (lấp màu giấy) → app vẽ tên / ngày CHUNG
    của luồng Wedding (names + dateFmt 'dd Month yyyy'), đổi trong ⚙️ Cài đặt.
  - Ô mẫu dẹt 1437×751 (1.91) → lòng ô thêm hàng (trong suốt) cho đúng 3:2. Tờ 4×6 cũng 3:2 nên phần cao
    thêm phải bù bằng bề ngang: nhân đôi 1 cột giấy trắng có sẵn ở lề trái + lề phải bên trong thiệp
    (giữa mép thiệp và viền ô) — viền trên/dưới thiệp, bóng đổ chạy liền mạch.
Chạy: python -I scripts/make-frame-wd-lover-save-date.py
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import inpaint, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'lover-save-date-goc.png')
FILE = 'lover-save-date'
ID, NAME = 'WD-A-lover-save-date', 'Lover – Save The Date'
SCRIPT = '"Great Vibes", "YB Script", cursive'

INNER = (50, 40, 1487, 791)          # lòng ô (trong viền xám) x0, y0, x1, y1 — đục trong suốt
NAMES_BOX = (250, 800, 1300, 942)    # dòng tên mẫu (xoá)
DATE_BOX = (782, 942, 1095, 982)     # "20 September 2025" (xoá) — không đụng gạch phải (x ≥ 1109)
PAD_COLS = (33, 1503)                # cột giấy trắng trong thiệp, giữa mép thiệp và viền ô
NAMES = dict(cx=776, base=897, size=110, fit=1030)       # cx = giữa dòng tên mẫu (263→1289)
DATE = dict(x=788, base=968, size=34, fit=300)           # chữ số cao 24 px (945→968) ≈ Noto Serif 34; fit: tới trước gạch phải


def erase(a, boxes):
    lum = a.mean(2)
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in boxes:
        m[y0:y1, x0:x1] |= lum[y0:y1, x0:x1] < 252
    m = ndi.binary_dilation(m, iterations=3)
    return inpaint(a, m, known=lum >= 252).clip(0, 255).astype(np.uint8)


def main():
    a = np.asarray(Image.open(SRC).convert('RGB')).copy()
    H0, W0 = a.shape[:2]
    a = erase(a, [NAMES_BOX, DATE_BOX])
    ix0, iy0, ix1, iy1 = INNER
    alpha = np.full((H0, W0), 255, np.uint8)
    alpha[iy0:iy1, ix0:ix1] = 0
    rgba = np.dstack([a, alpha])

    # 1) thêm hàng giữa lòng ô cho đúng 3:2
    dr = round((ix1 - ix0) / 1.5) - (iy1 - iy0)
    mid = (iy0 + iy1) // 2
    rows = list(range(0, mid)) + [mid] * dr + list(range(mid, H0))
    rgba = rgba[rows]
    H = rgba.shape[0]
    # 2) bề ngang bù để cả tờ = 3:2 — chia đều 2 lề trong thiệp
    dc = round(H * 1.5) - W0
    add = [dc // 2, dc - dc // 2]
    cols, ins = [], []
    for x in range(W0):
        cols.append(x)
        if x in PAD_COLS:
            k = add[PAD_COLS.index(x)]
            ins.append((len(cols), k, x))
            cols += [x] * k
    out = rgba[:, cols].copy()
    for p, k, x in ins:   # cột chèn: trung vị 11 cột quanh → không kéo hạt nhiễu giấy thành sọc ngang
        out[:, p:p + k] = np.median(rgba[:, x - 5:x + 6], 1).astype(np.uint8)[:, None]
    Wn = out.shape[1]
    sx, sy = 1800 / Wn, 1200 / H
    im = Image.fromarray(out, 'RGBA').convert('RGBa').resize((1800, 1200), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    shift_x = lambda x: x + (add[0] if x > PAD_COLS[0] else 0) + (add[1] if x > PAD_COLS[1] else 0)
    X = lambda x: shift_x(x) * sx
    Y = lambda y: (y + (dr if y >= mid else 0)) * sy
    R = round
    # ô 3:2 nhỏ nhất phủ kín lòng ô
    x, y, w, h = X(ix0), Y(iy0), (ix1 - ix0) * sx, (iy1 - iy0 + dr) * sy
    sw = int(np.ceil(max(w, h * 1.5) / 3)) * 3
    sh = sw * 2 // 3
    slot = dict(x=R(x + (w - sw) / 2), y=R(y + (h - sh) / 2), w=sw, h=sh, radius=0)
    s = (sx + sy) / 2
    texts = [
        dict(id='names', label='Tên cô dâu & chú rể', value='Hồng Hạnh & Ngọc Cường', x=R(X(NAMES['cx'])), y=R(Y(NAMES['base'])),
             size=R(NAMES['size'] * s), ff=SCRIPT, color='#111111', align='center', fit=R(NAMES['fit'] * s)),
        dict(id='date', label='Ngày cưới', value='20 September 2025', dateFmt='dd Month yyyy', x=R(X(DATE['x'])), y=R(Y(DATE['base'])),
             size=R(DATE['size'] * s), ff='"Noto Serif", Georgia, serif', weight='400', color='#1a1a1a', align='left', ls=0,
             fit=R(DATE['fit'] * s)),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'A', 'photos': 1,
        'canvas': {'w': 1800, 'h': 1200}, 'slots': [slot],
        'background': '#ffffff', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': R(X(1519) - 24), 'y': R(Y(999) - 22), 'size': 17},   # chữ thương hiệu nhỏ góc phải dưới thiệp
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD-A-tmp-lover')   # đứng đầu → khung mặc định của Lover
    print(ID, 'dr', dr, 'dc', add, 'size', Wn, 'x', H, 'slot', slot, file=sys.stderr)


if __name__ == '__main__':
    main()
