# -*- coding: utf-8 -*-
"""Khung Wedding · LoveSick (B, 2 ảnh, tờ đứng 1200×1800) — GHÉP từ ảnh mẫu chủ app (29/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/olive-goc.png (1024×1536 RGB, "Khung ảnh cưới xanh ô liu thanh lịch")
  nền xanh ô liu, 2 ô trắng bo góc viền kem, nhánh lá + hoa baby 2 góc trên, hoa hồng kem + hoa baby 2 góc dưới,
  "—✦ ♡♡ ✦—" trên cùng, ngày giữa 2 ô, "The Bride / The Groom" + tên viết tay + cặp nhẫn ở dải dưới.

Rule luồng Wedding (memory wedding-frame-rules):
  - Hoa lá, nhẫn, đường kẻ, sao, "The Bride" / "The Groom": giữ nguyên pixel.
  - Xoá 2 tên + ngày → app vẽ tên / ngày CHUNG của luồng Wedding (name1 / name2, dateFmt 'dd. mm. yyyy').
  - Lòng ô trắng → trong suốt.
  - Ô mẫu dẹt (≈936×525 / 936×543) → nhân 1 hàng trơn giữa mỗi ô cho đúng 3:2. Tờ phải giữ 2:3 → bề ngang bù
    ở 2 lề nền xanh. Nhánh lá góc trên áp sát viền ô nên không có cột trơn chạy suốt: tách 4 cụm hoa lá góc
    (pixel gốc, kèm bóng mờ) ra, nới nền xanh 2 bên, rồi dán 4 cụm lại SÁT MÉP TỜ như mẫu.
Chạy: python -I scripts/make-frame-wd-lovesick-olive.py
"""
import os
import re
import subprocess
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import inpaint, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'olive-goc.png')
FILE = 'lovesick-olive'
ID, NAME = 'WD-B-lovesick-olive', 'LoveSick – Xanh Ô Liu Nhẫn Cưới'
SCRIPT = '"Great Vibes", "YB Script", cursive'
SERIF = '"Cormorant Garamond", "Noto Serif", Georgia, serif'
INK = '#fbf6e0'
BG = '#848d6d'

ERASE = [
    (90, 1319, 393, 1409),      # "Như Quỳnh" ("The Bride" y ≤ 1316 · lá hồng trái x < 88)
    (668, 1319, 949, 1387),     # "Quang Thọ" ("The Groom" y ≤ 1316 · lá hồng phải từ y 1390)
    (668, 1386, 860, 1410),     # đuôi chữ Q + chân chữ g của "Quang"
    (348, 616, 682, 680),       # "06. 06. 2026" (2 sao ✦ x≈305 / 715 + 2 đường kẻ giữ nguyên)
]
SEED = [(500, 340), (500, 960)]   # điểm trong ô trên / ô dưới
BORDER = 12                       # viền kem + khe xanh quanh lòng ô (px nguồn)
# chữ (toạ độ ảnh nguồn): tâm, đường chân chữ, cỡ, bề ngang tối đa
NAME1 = dict(cx=243, base=1385, size=74, fit=300)
NAME2 = dict(cx=808, base=1385, size=74, fit=290)
DATE = dict(cx=514, base=668, size=68, fit=345, ls=3)


def erase(a, boxes):
    lum = a.mean(2)
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in boxes:
        m[y0:y1, x0:x1] |= lum[y0:y1, x0:x1] > 152          # nét kem (nền xanh ≈ 127, quầng sáng quanh chữ ≈ 140)
    m = ndi.binary_dilation(m, iterations=4)
    known = np.zeros_like(m)
    for x0, y0, x1, y1 in boxes:
        known[max(0, y0 - 10):y1 + 10, max(0, x0 - 10):x1 + 10] = True
    known &= ~m & (lum < 150)
    out = inpaint(a.astype(np.float32), m, known=known)
    sm = np.dstack([ndi.gaussian_filter(out[..., c], 2.5) for c in range(3)])
    mm = ndi.binary_dilation(m, iterations=2)
    out[mm] = sm[mm]
    return out.clip(0, 255)


def holes_of(a):
    lab, _ = ndi.label(a.mean(2) >= 170)
    return [ndi.binary_fill_holes(lab == lab[y, x]) for x, y in SEED]


def main():
    a = erase(np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32), ERASE)
    H0, W0 = a.shape[:2]

    # 1) chèn hàng trơn giữa mỗi ô → ô đúng 3:2
    hs = holes_of(a)
    ins = []
    for h in hs:
        ys, xs = np.where(h)
        w, hh = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        ins.append(((ys.min() + ys.max()) // 2, round(w / 1.5) - hh))
    rows = []
    for y in range(H0):
        rows.append(y)
        for yi, n in ins:
            if y == yi:
                rows += [y] * n
    a = a[rows]
    H = a.shape[0]
    Ymap = lambda y: y + sum(n for yi, n in ins if y > yi)

    # 2) tách 4 cụm hoa lá góc (thành phần chạm mép tờ) khỏi nền
    hs = holes_of(a)
    hole = hs[0] | hs[1]
    # viền ô = khe xanh sát lòng ô + chỉ kem (R ≥ G, khác lá xanh nhạt G > R) trong 12 px quanh ô
    near12 = ndi.binary_dilation(hole, iterations=BORDER) & ~hole
    cream = (a[..., 0] >= a[..., 1] - 3) & (a.mean(2) > 150)
    ring = ndi.binary_dilation((near12 & cream) | (ndi.binary_dilation(hole, iterations=4) & ~hole), iterations=1) & ~hole
    bg = np.median(a[300:400, 5:30].reshape(-1, 3), 0)
    dev = np.abs(a - bg).max(2)
    deco = (dev > 9) & ~ring & ~hole
    grp, n = ndi.label(ndi.binary_dilation(deco, iterations=4))
    edge_ids = set(np.unique(np.r_[grp[0], grp[-1], grp[:, 0], grp[:, -1]])) - {0}
    for i, sl in enumerate(ndi.find_objects(grp), 1):     # mảnh lá rời ở 2 góc trên (cạnh viền ô, không chạm mép)
        if sl[0].stop < 160 and (sl[1].stop < 180 or sl[1].start > W0 - 180):
            edge_ids.add(i)
    left = np.zeros((H, W0), bool)
    right = np.zeros((H, W0), bool)
    for i in edge_ids:
        ys, xs = np.where(grp == i)
        (left if xs.mean() < W0 / 2 else right)[grp == i] = True
    keep = ndi.binary_dilation((grp > 0) & ~left & ~right, iterations=2) | ring | hole   # phần đứng yên (chữ, nhẫn, đường kẻ, viền)
    # mặt nạ mềm rộng: lấy cả bóng mờ quanh hoa lá (dán theo độ lệch so với nền → bóng đi theo cụm, mép không lộ)
    def soft(m):
        m = ndi.binary_dilation(m, iterations=16) & ~keep
        return np.clip(ndi.gaussian_filter(m.astype(np.float32), 4) * 1.6, 0, 1)[..., None] * (~keep)[..., None]
    mL, mR = soft(left), soft(right)
    base = a * (1 - np.maximum(mL, mR)) + bg * np.maximum(mL, mR)

    # 3) nới nền 2 bên: tờ 2:3
    Wn = round(H * 2 / 3)
    addL = (Wn - W0) // 2
    addR = Wn - W0 - addL
    out = np.empty((H, Wn, 3), np.float32)
    out[:, addL:addL + W0] = base
    out[:, :addL] = base[:, :1] * 0 + bg
    out[:, addL + W0:] = bg
    # cụm góc trái giữ sát mép trái (x gốc), cụm phải sát mép phải (x + addL + addR)
    dl = (a - bg) * mL
    dr = (a - bg) * mR
    out[:, :W0] += dl
    out[:, addL + addR:] += dr
    out = out.clip(0, 255)

    # 4) lòng ô → trong suốt (mép 1 px pha trắng/khe xanh → alpha theo độ sáng)
    hole_n = np.zeros((H, Wn), bool)
    hole_n[:, addL:addL + W0] = hole
    near = ndi.binary_dilation(hole_n, iterations=1) & ~hole_n
    lum = out.mean(2)
    gap = np.median(out[ins[0][0], addL + 41:addL + 43].reshape(-1, 3), 0)
    al = np.clip((252 - lum) / (252 - gap.mean()), 0, 1)
    alpha = np.full((H, Wn), 255, np.float32)
    alpha[hole_n] = 0
    alpha[near] = al[near] * 255
    rgb = out.copy()
    rgb[near] = gap
    full = np.dstack([rgb, alpha]).clip(0, 255).astype(np.uint8)
    sx, sy = 1200 / Wn, 1800 / H
    im = Image.fromarray(full, 'RGBA').convert('RGBa').resize((1200, 1800), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    X = lambda x: (x + addL) * sx
    Y = lambda y: Ymap(y) * sy
    R = round
    slots = []
    for h in hs:
        ys, xs = np.where(h)
        x, y = X(xs.min()), ys.min() * sy
        w, hh = (xs.max() - xs.min() + 1) * sx, (ys.max() - ys.min() + 1) * sy
        sw = int(np.ceil(max(w, hh * 1.5) / 3)) * 3     # 3:2 nhỏ nhất phủ kín ô (góc bo che góc ảnh như mẫu)
        sh = sw * 2 // 3
        slots.append(dict(x=R(x + (w - sw) / 2), y=R(y + (hh - sh) / 2), w=sw, h=sh, radius=0))
    s = (sx + sy) / 2
    name = lambda tid, label, val, P: dict(id=tid, label=label, value=val, x=R(X(P['cx'])), y=R(Y(P['base'])), size=R(P['size'] * s),
                                           ff=SCRIPT, color=INK, align='center', fit=R(P['fit'] * s))
    texts = [
        name('name1', 'Tên cô dâu', 'Như Quỳnh', NAME1),
        name('name2', 'Tên chú rể', 'Quang Thọ', NAME2),
        dict(id='date', label='Ngày cưới', value='06. 06. 2026', dateFmt='dd. mm. yyyy', x=R(X(DATE['cx'])), y=R(Y(DATE['base'])),
             size=R(DATE['size'] * s), ff=SCRIPT, color=INK, align='center',
             ls=R(DATE['ls'] * s), fit=R(DATE['fit'] * s)),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'B', 'photos': 2,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots,
        'background': BG, 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': R(Wn * sx - 70), 'y': 1787, 'size': 15},
        'texts': texts,
    }
    first_b = next(f['id'] for f in __import__('json').load(open(os.path.join(DIR, 'frames.json'), encoding='utf-8'))
                   if f['mode'] == 'B' and f['id'] != ID)
    save_entry(os.path.join(DIR, 'frames.json'), entry, before=first_b)   # đứng đầu → khung mặc định của LoveSick
    make_thumb(entry)
    print(ID, 'ins', ins, 'add', addL, addR, 'sheet', Wn, 'x', H, 'slots', slots, file=sys.stderr)


def make_thumb(entry):
    import json
    tpl = open(os.path.join(DIR, 'r-WD-B-rose-ln-thumb.html'), encoding='utf-8').read()
    i = tpl.index('const E=') + len('const E=')
    j = tpl.index(',thumb=true', i)
    html = tpl[:i] + json.dumps(entry, ensure_ascii=False) + tpl[j:]
    hp = os.path.join(DIR, 'r-' + entry['id'] + '-thumb.html')
    open(hp, 'w', encoding='utf-8').write(html)
    edge = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
    png = os.path.join(DIR, entry['thumb'])
    subprocess.run([edge, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                    '--force-device-scale-factor=1', '--window-size=300,450', '--virtual-time-budget=4000',
                    '--screenshot=' + png, 'file:///' + hp.replace('\\', '/')], check=True, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()
