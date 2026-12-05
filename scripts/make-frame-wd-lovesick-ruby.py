# -*- coding: utf-8 -*-
"""Khung Wedding · LoveSick (B, 2 ảnh, tờ đứng 1200×1800) — GHÉP từ ảnh mẫu chủ app (29/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/ruby-ribbon-goc.png (1024×1536, "Khung ảnh cưới burgundy và kem lãng mạn")
  thẻ đỏ đô bo góc trên nền kem, 2 ô trắng viền chỉ kem, nơ + ruy băng (góc trên trái), hoa hồng + hoa baby + ruy băng
  (mép phải giữa 2 ô), hoa hồng + ruy băng (góc dưới trái), tim + ruy băng (góc dưới phải), tim đôi (góc trên phải ô trên),
  "SAVE THE DATE" + tên + ngày ở dải dưới.

Rule luồng Wedding (memory wedding-frame-rules):
  - Nơ, ruy băng, hoa, tim, "SAVE THE DATE", 4 đường kẻ: giữ nguyên pixel.
  - Xoá tên ("Thu Anh & Hải Anh") + số ngày → app vẽ tên / ngày CHUNG của luồng Wedding (names, dateFmt 'dd . mm . yyyy').
  - Lòng ô trắng → trong suốt (hình đè lên ô vẫn nằm trên ảnh như mẫu).
  - Ô mẫu dẹt (916×527 / 916×585) → nhân 1 hàng trơn giữa mỗi ô cho đúng 3:2.
    Tờ giữ 2:3 → bề ngang bù ở dải đỏ trơn của thẻ 2 bên (cột giữa dải đỏ, ngoài góc bo).
    4 cụm trang trí chạm mép tờ: tách ra (pixel gốc), nới nền, dán lại đúng chỗ cũ so với MÉP TỜ;
    phần nền lộ ra sau cụm (lòng ô / dải đỏ / chỉ kem) lấy lại từ chính nền mẫu cùng hàng / cùng cột.
Chạy: python -I scripts/make-frame-wd-lovesick-ruby.py
"""
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import inpaint, save_entry
from importlib import import_module

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'ruby-ribbon-goc.png')
FILE = 'lovesick-ruby'
ID, NAME = 'WD-B-lovesick-ruby', 'LoveSick – Đỏ Đô Nơ Ruy Băng'
SCRIPT = '"Great Vibes", "YB Script", cursive'
SERIF = '"Noto Serif", Georgia, serif'
INK = '#fbeee6'
BG = '#8a0a1c'

ERASE = [
    (217, 1293, 872, 1394),      # "Thu Anh & Hải Anh" (tim nhỏ ♡ x 190–215, y 1305–1332 giữ nguyên)
    (194, 1335, 226, 1394),      # nét cong đuôi chữ T thò sang trái, dưới tim nhỏ
    (396, 1410, 634, 1444),      # "03 . 06 . 2026" (2 đường kẻ x < 365 / > 662 giữ nguyên)
]
WINS = [(55, 50, 969, 576), (55, 626, 969, 1210)]   # lòng ô (x0, y0, x1, y1)
RAD = 24                                             # bán kính bo góc lòng ô
Y_INS = [462, 1010]                                  # hàng trơn giữa ô trên (dưới đuôi ruy băng trái, trên hoa baby phải) / ô dưới
X_INS = (30, 994)                                    # cột giữa dải đỏ trơn 2 bên (ngoài góc bo của thẻ)
# 4 cụm chạm mép: (x0, y0, x1, y1, bên)
GROUPS = [
    (0, 0, 240, 452, 'L'),       # nơ + ruy băng trái
    (0, 1138, 345, 1536, 'L'),   # hoa hồng + ruy băng góc dưới trái
    (776, 470, 1024, 915, 'R'),  # hoa hồng + hoa baby + ruy băng mép phải
    (728, 1368, 1024, 1536, 'R'),  # tim + ruy băng góc dưới phải
]
# nét thuộc dải dưới (đứng yên cùng chữ), không theo cụm trang trí: 4 đường kẻ + tim nhỏ trước tên
KEEP = [(222, 1254, 368, 1270), (222, 1418, 368, 1434), (658, 1254, 804, 1270), (658, 1418, 804, 1434), (186, 1298, 219, 1334)]
NAMES = dict(cx=532, base=1368, size=86, fit=650, ls=3)
DATE = dict(cx=515, base=1435, size=30, fit=250, ls=6)


def erase(a, boxes):
    lum = a.mean(2)
    out = a.copy()
    for x0, y0, x1, y1 in boxes:
        m = np.zeros(lum.shape, bool)
        m[y0:y1, x0:x1] = lum[y0:y1, x0:x1] > 68            # nét kem + quầng sáng trên nền đỏ (đỏ ≈ 50)
        m = ndi.binary_dilation(m, iterations=4)
        m[:y0 - 2] = False; m[y1 + 2:] = False; m[:, :x0 - 2] = False; m[:, x1 + 2:] = False
        known = np.zeros_like(m)
        known[max(0, y0 - 8):y1 + 8, max(0, x0 - 8):x1 + 8] = True
        known &= ~m & (lum < 64)
        out = inpaint(out, m, known=known)
        sm = np.dstack([ndi.gaussian_filter(out[..., c], 3) for c in range(3)])
        mm = ndi.binary_dilation(m, iterations=2)
        out[mm] = sm[mm]
    return out


def rrect(H, W, x0, y0, x1, y1, r):
    yy, xx = np.mgrid[:H, :W]
    m = (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        cor = (np.abs(xx - cx) <= r) & (np.abs(yy - cy) <= r) & (((xx < cx) == (cx == x0 + r)) & ((yy < cy) == (cy == y0 + r)))
        m &= ~(cor & ((xx - cx) ** 2 + (yy - cy) ** 2 > r * r))
    return m


def predict(a):
    """Nền mẫu KHÔNG trang trí, dựng từ chính ảnh: lòng ô = trắng; dải trên / khe giữa 2 ô / dải dưới = lấy cùng hàng ở cột 500;
    2 lề = lấy cùng cột ở hàng sạch; dải đỏ dưới = đỏ trơn (lấp sau)."""
    H, W = a.shape[:2]
    P = np.full_like(a, np.nan)
    win = np.zeros((H, W), bool)
    for w in WINS:
        win |= rrect(H, W, *w, RAD)
    col500 = a[:, 500]
    band = np.zeros((H, W), bool)
    band[:WINS[0][1]] = True                                   # dải trên
    band[WINS[0][3]:WINS[1][1] + 1, 50:975] = True             # khe giữa 2 ô
    band[WINS[1][3]:1226] = True                               # chỉ viền dưới ô dưới
    band[1500:] = True                                         # mép dưới thẻ + nền kem
    P[band] = np.broadcast_to(col500[:, None, :], a.shape)[band]
    side = np.zeros((H, W), bool)
    side[WINS[0][1]:WINS[1][3] + 1, :56] = True
    side[WINS[0][1]:WINS[1][3] + 1, 969:] = True
    side &= ~band
    profL = np.median(a[450:1140, :56], 0)
    profR = np.median(a[920:1110, 969:], 0)
    P[:, :56][side[:, :56]] = np.broadcast_to(profL[None], (H, 56, 3))[side[:, :56]]
    P[:, 969:][side[:, 969:]] = np.broadcast_to(profR[None], (H, W - 969, 3))[side[:, 969:]]
    P[win] = 255
    red = np.isnan(P[..., 0])                                  # còn lại: dải đỏ trơn của thẻ (dưới) → so với đỏ cùng hàng giữa dải
    rowred = np.median(a[:, 400:640], 1)
    P[red] = np.broadcast_to(rowred[:, None, :], a.shape)[red]
    return P, win, red


def main():
    a = erase(np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32), ERASE)
    H0, W0 = a.shape[:2]
    P, win, red = predict(a)

    # 1) mặt nạ trang trí trong 4 vùng: khác nền dự đoán (cho lệch ±2 px vì nét mẫu hơi nghiêng)
    Pf = np.where(np.isnan(P), a, P)
    best = np.full((H0, W0), 1e9, np.float32)
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            best = np.minimum(best, np.abs(a - np.roll(Pf, (dy, dx), (0, 1))).max(2))
    lum = a.mean(2)
    deco_raw = np.where(win, (best > 14) | (lum < 246), best > 28)
    page = np.zeros((H0, W0), bool); page[:11] = True; page[1519:] = True        # nền kem ngoài thẻ: bóng mờ của nơ không tính
    deco_raw &= ~page | (best > 70)
    side_of = np.zeros((H0, W0), np.int8)                       # 1 = trái, 2 = phải
    for x0, y0, x1, y1, s in GROUPS:
        sub = np.zeros((H0, W0), bool)
        sub[y0:y1, x0:x1] = True
        m = deco_raw & sub
        enc = ndi.binary_fill_holes(m) & ~m                     # chỉ lấp lỗ nhỏ (không nuốt nền bị ruy băng bao quanh)
        le, ne = ndi.label(enc)
        se = ndi.sum(enc, le, range(1, ne + 1))
        m |= np.isin(le, [i + 1 for i, v in enumerate(se) if v < 300])
        for kx0, ky0, kx1, ky1 in KEEP:
            m[ky0:ky1, kx0:kx1] = False
        # chỉ viền kem dọc 2 bên ô (R≈G≈B sáng) không theo ruy băng → ở yên với ô
        creamy = (lum > 185) & ((a.max(2) - a.min(2)) < 70)
        m[:, 40:60] &= ~creamy[:, 40:60]
        m[:, 964:986] &= ~creamy[:, 964:986]
        lab, n = ndi.label(m)
        sz = ndi.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, [i + 1 for i, v in enumerate(sz) if v >= 25])
        side_of[m] = 1 if s == 'L' else 2

    # 2) nền sạch: chỗ có trang trí → nền dự đoán (dải đỏ dưới: lấp từ đỏ xung quanh)
    M = ndi.binary_dilation(side_of > 0, iterations=3)
    M[:, :X_INS[0]] = False                                     # ngoài 2 cột chèn: nền + cụm cùng dịch như nhau → giữ ảnh gốc
    M[:, X_INS[1] + 1:] = False
    base = a.copy()
    fillP = M & ~red
    base[fillP] = Pf[fillP]
    mr = M & red
    if mr.any():
        known = red & ~M & (best <= 28)
        base = inpaint(base, mr, known=known)

    # 3) chèn hàng (ảnh, nền, mặt nạ cùng lúc)
    ins = []
    for (x0, y0, x1, y1), yi in zip(WINS, Y_INS):
        ins.append((yi, round((x1 - x0 + 1) / 1.5) - (y1 - y0 + 1)))
    rows = []
    for y in range(H0):
        for yi, n in ins:
            if y == yi:
                rows += [y] * n
        rows.append(y)
    a, base, side_of, win = a[rows], base[rows], side_of[rows], win[rows]
    H = a.shape[0]
    Ymap = lambda y: y + sum(n for yi, n in ins if y >= yi)

    # 4) nới 2 dải đỏ: phần giữa dịch addL, phần phải dịch addL + addR; cụm trang trí giữ vị trí so với mép tờ
    Wn = round(H * 2 / 3)
    addL = (Wn - W0) // 2
    addR = Wn - W0 - addL
    cols = list(range(0, X_INS[0])) + [X_INS[0]] * addL + list(range(X_INS[0], X_INS[1])) + [X_INS[1]] * addR + list(range(X_INS[1], W0))
    bw = base[:, cols]
    winw = win[:, cols]
    Xmap = lambda x: x + (addL if x >= X_INS[0] else 0) + (addR if x >= X_INS[1] else 0)
    out = bw.copy()
    alpha_deco = np.zeros((H, Wn), np.float32)
    for s, off in ((1, 0), (2, addL + addR)):
        m = ndi.gaussian_filter((side_of == s).astype(np.float32), 0.8)
        m = np.clip(m * 1.6, 0, 1)
        lay = np.zeros((H, Wn), np.float32); rgb = np.zeros((H, Wn, 3), np.float32)
        lay[:, off:off + W0] = m
        rgb[:, off:off + W0] = a
        out = out * (1 - lay[..., None]) + rgb * lay[..., None]
        alpha_deco = np.maximum(alpha_deco, lay)

    # 5) lòng ô → trong suốt (trừ chỗ hình đè lên; đốm sáng nằm trong hình giữ nguyên)
    lumo = out.mean(2)
    inner = ndi.binary_erosion(winw, iterations=1)
    hole = inner & (alpha_deco < 0.35) & (lumo >= 228)
    objs = inner & ~hole
    lab, n = ndi.label(objs)
    sz = ndi.sum(objs, lab, range(1, n + 1))
    hole |= np.isin(lab, [i + 1 for i, v in enumerate(sz) if v < 12]) & (alpha_deco < 0.35)   # vân giấy lấm tấm
    enc = ndi.binary_fill_holes(~hole & inner) & hole
    near = ndi.binary_dilation(hole, iterations=1) & ~hole
    alpha = np.full((H, Wn), 255, np.float32)
    alpha[hole] = 0
    alpha[near] = np.clip((255 - lumo[near]) / (255 - 120), 0.35, 1)[...] * 255
    full = np.dstack([out, alpha]).clip(0, 255).astype(np.uint8)
    sx, sy = 1200 / Wn, 1800 / H
    im = Image.fromarray(full, 'RGBA').convert('RGBa').resize((1200, 1800), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    R = round
    slots = []
    for (x0, y0, x1, y1) in WINS:
        X0, X1, Y0, Y1 = Xmap(x0), Xmap(x1), Ymap(y0), Ymap(y1)
        x, y, w, h = X0 * sx, Y0 * sy, (X1 - X0 + 1) * sx, (Y1 - Y0 + 1) * sy
        sw = int(np.ceil(max(w, h * 1.5) / 3)) * 3
        sh = sw * 2 // 3
        slots.append(dict(x=R(x + (w - sw) / 2), y=R(y + (h - sh) / 2), w=sw, h=sh, radius=0))
    s = (sx + sy) / 2
    X = lambda x: Xmap(x) * sx
    Y = lambda y: Ymap(y) * sy
    texts = [
        dict(id='names', label='Tên cô dâu & chú rể', value='Thu Anh & Hải Anh', x=R(X(NAMES['cx'])), y=R(Y(NAMES['base'])),
             size=R(NAMES['size'] * s), ff=SCRIPT, color=INK, align='center', ls=R(NAMES['ls'] * s), fit=R(NAMES['fit'] * s)),
        dict(id='date', label='Ngày cưới', value='03 . 06 . 2026', dateFmt='dd . mm . yyyy', x=R(X(DATE['cx'])), y=R(Y(DATE['base'])),
             size=R(DATE['size'] * s), ff=SERIF, weight='500', color=INK, align='center', ls=R(DATE['ls'] * s), fit=R(DATE['fit'] * s)),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'B', 'photos': 2,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots,
        'background': BG, 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': 1130, 'y': 1790, 'size': 15, 'color': '#8a0a1c'},
        'texts': texts,
    }
    first_b = next(f['id'] for f in json.load(open(os.path.join(DIR, 'frames.json'), encoding='utf-8'))
                   if f['mode'] == 'B' and f['id'] != ID)
    save_entry(os.path.join(DIR, 'frames.json'), entry, before=first_b)   # đứng đầu → khung mặc định của LoveSick
    import_module('make-frame-wd-lovesick-olive').make_thumb(entry)
    print(ID, 'ins', ins, 'add', addL, addR, 'sheet', Wn, 'x', H, 'slots', slots, file=sys.stderr)


if __name__ == '__main__':
    main()
