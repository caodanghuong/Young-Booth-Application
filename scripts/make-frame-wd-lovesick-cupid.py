# -*- coding: utf-8 -*-
"""Khung Wedding · LoveSick (B, 2 ảnh, tờ đứng 1200×1800) — GHÉP từ ảnh mẫu chủ app (29/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/cupid-disco-goc.png (1024×1536, "Khung ảnh cưới Thanh Nhàn Thiện Kim")
  nền caro hồng kem, 2 ô trắng bo góc viền đỏ đô, quả cầu disco + sao (góc trên phải), Cupid (giữa trái),
  nhãn ngày đỏ đô "03-06-2026 ♥" (mép dưới ô trên), hoa hồng + đĩa than (góc dưới phải), 2 tên + 2 ly rượu + đường lượn.

Rule luồng Wedding (memory wedding-frame-rules):
  - Mọi hình trang trí, nhãn ngày (nền đỏ + tim), đường lượn + tim 2 bên: giữ nguyên pixel.
  - Xoá 2 tên + số ngày trong nhãn → app vẽ tên / ngày CHUNG của luồng Wedding (name1 / name2, dateFmt 'dd-mm-yyyy').
  - Lòng ô trắng → trong suốt (Cupid / disco / tim đè lên ô vẫn nằm trên ảnh như mẫu).
  - Ô mẫu dẹt → nhân 1 KHỐI hàng giữa mỗi ô (khối, không phải 1 hàng: caro nhạt không bị kéo thành vệt).
    Tờ giữ 2:3 → bề ngang bù ở lề caro ngoài cùng 2 bên (soi gương dải caro sát mép; không hình trang trí nào chạm mép).
Chạy: python -I scripts/make-frame-wd-lovesick-cupid.py
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import inpaint, save_entry
from importlib import import_module

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'cupid-disco-goc.png')
FILE = 'lovesick-cupid'
ID, NAME = 'WD-B-lovesick-cupid', 'LoveSick – Cupid Disco Đĩa Than'
SCRIPT = '"Great Vibes", "YB Script", cursive'
DATEF = '"Noto Serif", Georgia, serif'   # số lining như mẫu (Cormorant dùng số kiểu cũ)
INK = '#7a0b12'
BG = '#fbeee4'

# (x0, y0, x1, y1, ngưỡng): xoá nét tối hơn nền
ERASE = [
    (95, 1338, 442, 1434, 'dark'),     # "Thanh Nhàn" (thân chữ T chạm đường lượn ở y ≈ 1440 → dừng ở 1434)
    (640, 1345, 938, 1432, 'dark'),    # "Thiện Kim" (lá hồng phía trên y < 1345)
    (742, 603, 941, 645, 'light'),     # "03-06-2026" trắng trên nhãn đỏ (tim x ≥ 948 giữ nguyên)
]
WIN_X = (64, 963)                  # lòng ô theo chiều ngang (cả 2 ô)
WIN_Y = [(68, 626), (683, 1256)]   # lòng ô trên / dưới
Y_INS = [400, 900]                 # chèn khối hàng ngay trên y này (lề trơn: dưới disco, trên đĩa than)
NAME1 = dict(cx=268, base=1412, size=102, fit=372)
NAME2 = dict(cx=790, base=1412, size=96, fit=310)
DISCO = (916, 106, 82)           # tâm x, tâm y, bán kính quả cầu disco (đo trên mẫu: x 833–999, y 23–190)
DATE = dict(cx=842, base=639, size=38, fit=196, ls=0)


def erase(a, boxes):
    lum = a.mean(2)
    out = a.copy()
    for x0, y0, x1, y1, kind in boxes:
        sub = lum[y0:y1, x0:x1]
        m = np.zeros(lum.shape, bool)
        m[y0:y1, x0:x1] = (sub < 200) if kind == 'dark' else (sub > 150)
        m = ndi.binary_dilation(m, iterations=3)
        m[:y0 - 2] = False; m[y1 + 2:] = False; m[:, :x0 - 2] = False; m[:, x1 + 2:] = False
        known = np.zeros_like(m)
        known[max(0, y0 - 8):y1 + 8, max(0, x0 - 8):x1 + 8] = True
        known &= ~m & ((lum > 215) if kind == 'dark' else (lum < 110))
        out = inpaint(out, m, known=known)
    return out


def main():
    a = erase(np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32), ERASE)
    H0, W0 = a.shape[:2]
    lum = a.mean(2)
    deco0 = lum < 215                                       # mọi nét không phải caro / trắng

    # 1) chèn khối hàng giữa mỗi ô → ô đúng 3:2
    w = WIN_X[1] - WIN_X[0] + 1
    ins = [(yi, round(w / 1.5) - (y1 - y0 + 1)) for yi, (y0, y1) in zip(Y_INS, WIN_Y)]
    rows = []
    for y in range(H0):
        for yi, n in ins:
            if y == yi:
                rows += list(range(yi - n, yi))
        rows.append(y)
    a = a[rows]; deco = deco0[rows]
    H = a.shape[0]
    Ymap = lambda y: y + sum(n for yi, n in ins if y >= yi)

    # 2) lề caro 2 bên: soi gương dải sát mép (hàng nào dải đó có hình → lấy dải mép bên kia / hàng sạch gần nhất)
    Wn = round(H * 2 / 3)
    kL = (Wn - W0) // 2
    kR = Wn - W0 - kL
    stripL = a[:, :kL][:, ::-1]
    stripR = a[:, W0 - kR:][:, ::-1]
    dL = deco[:, :kL].any(1)
    dR = deco[:, W0 - kR:].any(1)
    okL, okR = ~dL, ~dR
    def fix(strip, ok, other, ok_other):
        s = strip.copy()
        for y in np.where(~ok)[0]:
            if ok_other[y] and other.shape[1] >= s.shape[1]:
                s[y] = other[y, :s.shape[1]]
            else:
                ys = np.where(ok)[0]
                s[y] = strip[ys[np.argmin(np.abs(ys - y))]]
        return s
    stripL = fix(stripL, okL, a[:, W0 - kL:], okR)
    stripR = fix(stripR, okR, a[:, :kR], okL)
    out = np.concatenate([stripL, a, stripR], 1)

    # 3) lòng ô → trong suốt: trong khung chữ nhật bo góc của ô, nền trắng, trừ hình trang trí (và đốm sáng bên trong chúng)
    lum = out.mean(2)
    alpha = np.full((H, Wn), 255, np.float32)
    slots = []
    sx, sy = 1200 / Wn, 1800 / H
    for (y0, y1) in WIN_Y:
        Y0, Y1 = Ymap(y0), Ymap(y1)
        X0, X1 = WIN_X[0] + kL, WIN_X[1] + kL
        rect = np.zeros((H, Wn), bool)
        rect[Y0:Y1 + 1, X0:X1 + 1] = True
        dark = rect & (lum < 236)
        labd, nd = ndi.label(dark)
        szd = ndi.sum(dark, labd, range(1, nd + 1))
        dark = np.isin(labd, [i + 1 for i, s in enumerate(szd) if s >= 15])   # bỏ vân giấy lấm tấm
        objs = ndi.binary_dilation(dark, iterations=1)                   # hình đè lên ô + viền bo góc
        enc = ndi.binary_fill_holes(objs) & ~objs                        # vùng trắng bị hình bao kín
        lab3, n3 = ndi.label(enc)
        sz3 = ndi.sum(enc, lab3, range(1, n3 + 1))
        objs |= np.isin(lab3, [i + 1 for i, s in enumerate(sz3) if s < 250])   # chỉ đốm sáng nhỏ; khe cung–dây cung vẫn trong suốt
        # quả cầu disco: mặt gương sáng lớn → lấp kín cả quả cầu (hình tròn tâm/bán kính đo trên mẫu)
        yy, xx = np.ogrid[:H, :Wn]
        objs |= rect & ((xx - (DISCO[0] + kL)) ** 2 + (yy - Ymap(DISCO[1])) ** 2 <= DISCO[2] ** 2)
        hole = rect & ~objs
        near = ndi.binary_dilation(hole, iterations=1) & ~hole & rect
        alpha[hole] = 0
        alpha[near] = np.clip((255 - lum[near]) / (255 - 60), 0, 1) * 255
        x, y, ww, hh = X0 * sx, Y0 * sy, (X1 - X0 + 1) * sx, (Y1 - Y0 + 1) * sy
        sw = int(np.ceil(max(ww, hh * 1.5) / 3)) * 3
        sh = sw * 2 // 3
        slots.append(dict(x=round(x + (ww - sw) / 2), y=round(y + (hh - sh) / 2), w=sw, h=sh, radius=0))
    full = np.dstack([out, alpha]).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(full, 'RGBA').convert('RGBa').resize((1200, 1800), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    X = lambda x: (x + kL) * sx
    Y = lambda y: Ymap(y) * sy
    R = round
    s = (sx + sy) / 2
    name = lambda tid, label, val, P: dict(id=tid, label=label, value=val, x=R(X(P['cx'])), y=R(Y(P['base'])), size=R(P['size'] * s),
                                           ff=SCRIPT, color=INK, align='center', fit=R(P['fit'] * s))
    texts = [
        name('name1', 'Tên cô dâu', 'Thanh Nhàn', NAME1),
        name('name2', 'Tên chú rể', 'Thiện Kim', NAME2),
        dict(id='date', label='Ngày cưới', value='03-06-2026', dateFmt='dd-mm-yyyy', x=R(X(DATE['cx'])), y=R(Y(DATE['base'])),
             size=R(DATE['size'] * s), ff=DATEF, italic=True, weight='400', color='#ffffff', align='center',
             ls=R(DATE['ls'] * s), fit=R(DATE['fit'] * s)),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'B', 'photos': 2,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots,
        'background': BG, 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': 1130, 'y': 1787, 'size': 15, 'color': '#7a0b12'},
        'texts': texts,
    }
    import json
    first_b = next(f['id'] for f in json.load(open(os.path.join(DIR, 'frames.json'), encoding='utf-8'))
                   if f['mode'] == 'B' and f['id'] != ID)
    save_entry(os.path.join(DIR, 'frames.json'), entry, before=first_b)
    import_module('make-frame-wd-lovesick-olive').make_thumb(entry)
    print(ID, 'ins', ins, 'add', kL, kR, 'sheet', Wn, 'x', H, 'slots', slots, file=sys.stderr)


if __name__ == '__main__':
    main()
