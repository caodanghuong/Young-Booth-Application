# -*- coding: utf-8 -*-
"""Khung Wedding · Lover (A, 1 ảnh, tờ ngang 1800×1200) — GHÉP từ ảnh mẫu chủ app (29/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/lover-no-do-tim-goc.png (1536×1024 RGB, ô ảnh tô đen)
  giấy kem, ô ảnh bo góc viền chỉ đỏ, 4 nơ ruy băng đỏ ở 4 góc, tim hồng / đỏ, trên: ♥ ngày ♥ giữa 2 gạch,
  dưới: "all for love" (chữ viết tay) + "Tên 1 ♥ Tên 2".

Rule luồng Wedding (memory wedding-frame-rules):
  - Nơ, tim, chỉ đỏ, gạch, chữ "all for love", tim giữa 2 tên: giữ nguyên pixel.
  - Xoá ngày + 2 tên (lấp màu giấy) → app vẽ ngày / tên CHUNG của luồng Wedding (name1 trái tim, name2 phải tim,
    dateFmt 'dd.mm.yyyy'), nhập 1 lần ở Cài đặt → Luồng chụp → Wedding.
  - Ô đen → trong suốt (mép đen lẫn chỉ đỏ / giấy → tách đen ra cho mép mượt).
  - Ô mẫu dẹt 1358×703 → nhân đôi 1 hàng trơn giữa ô (2 cạnh bên chỉ là sọc dọc) cho ô đúng 3:2.
    Tờ cũng 3:2 → bề ngang bù bằng giấy kem GIỮA NƠ VÀ Ô (29/11: chủ app muốn tờ in gọn trong 4 nơ, không thừa lề ngoài):
    4 nơ tách ra rồi ghép lại sát 4 góc tờ; đường chỉ trên + đường lượn dưới kéo dài ở đoạn phẳng nên vẫn nối vào nơ.
Chạy: python -I scripts/make-frame-wd-lover-no-do-tim.py
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import inpaint, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'lover-no-do-tim-goc.png')
FILE = 'lover-no-do-tim'
ID, NAME = 'WD-A-lover-no-do-tim', 'Lover – Nơ Đỏ All For Love'
SERIF_NAME = '"Cormorant Garamond", "YB Serif", Georgia, serif'
SERIF_DATE = '"Noto Serif", Georgia, serif'
INK = '#931c1f'                      # màu chữ đỏ của mẫu (147, 28, 31)

WIN = (89, 87, 1447, 790)            # ô đen (x0, y0, x1, y1)
DATE_BOX = (668, 32, 868, 72)        # "04.07.2026" — 2 tim (615–640 · 895–921) và 2 gạch giữ nguyên
NAME1_BOX = (404, 895, 710, 975)     # "Kim Ngân" — từ y 895: không đụng đuôi chữ "f" của "for" (y ≤ 890)
NAME2_BOX = (824, 895, 1140, 975)    # "Khắc Bình" — tim giữa (742–792) giữ nguyên
Y_INS = 440                          # hàng trơn giữa ô
BANDS = [(0, 72), (72, 806), (806, 1024)]           # dải trên · giữa · dưới (ranh giới: hàng giấy kem trơn ngoài nơ)
BAND_X = [(300, 1236), (76, 1460), (248, 1288)]     # cột chèn trái / phải của từng dải
C_WIN = 568                          # 29/11: ảnh to hơn (≈1440×960 trên tờ 1800) — thêm cột giữa ô; hoạ tiết in ra nhỏ lại ≈ 77%
X_MID = 768                          # cột giữa ô (dải giữa)
BOWS = dict(tl=(10, 10, 245, 290), bl=(10, 760, 245, 1012), tr=(1291, 10, 1526, 290), br=(1291, 760, 1526, 1012))
NAME1 = dict(x=702, base=954, align='right', fit=440)    # chữ hoa cao 48 px (906→953)
NAME2 = dict(x=831, base=954, align='left', fit=460)
NAME_SIZE = 76
DATE = dict(cx=768, base=66, size=40, fit=230)           # chữ số cao 29 px (38→66)


def erase(a, boxes):
    lum = a.mean(2)
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in boxes:
        m[y0:y1, x0:x1] |= lum[y0:y1, x0:x1] < 238          # chữ đỏ + viền mờ (giấy ≈ 249)
    m = ndi.binary_dilation(m, iterations=3)
    known = np.zeros_like(m)
    for x0, y0, x1, y1 in boxes:
        known[y0 - 12:y1 + 12, x0 - 12:x1 + 12] = True
    known &= ~m & (lum >= 240)
    out = inpaint(a, m, known=known)
    sm = np.dstack([ndi.gaussian_filter(out[..., c], 4) for c in range(3)])   # làm mịn chỗ đã lấp → không còn vệt chữ mờ
    mm = ndi.binary_dilation(m, iterations=3)
    out[mm] = sm[mm]
    return out.clip(0, 255).astype(np.uint8)


def main():
    a = np.asarray(Image.open(SRC).convert('RGB')).copy()
    a = erase(a, [DATE_BOX, NAME1_BOX, NAME2_BOX])
    H0, W0 = a.shape[:2]
    af = a.astype(np.float32)
    lum = af.mean(2)
    lab, _ = ndi.label(lum < 40)
    hole = lab == lab[440, 768]
    near = ndi.binary_dilation(hole, iterations=3) & ~hole
    # mép ô: điểm lẫn đen → màu = điểm sạch gần nhất bên ngoài, alpha = tỉ lệ màu đó còn lại
    _, (iy, ix) = ndi.distance_transform_edt(hole | near, return_indices=True)
    Fc = af[iy, ix]
    al = np.clip((af * Fc).sum(2) / np.maximum((Fc * Fc).sum(2), 1), 0, 1)
    alpha = np.full((H0, W0), 255, np.float32)
    alpha[hole] = 0
    alpha[near] = al[near] * 255
    rgb = af.copy()
    rgb[near] = Fc[near]
    # 4 nơ (kèm tim nhỏ sát nơ) → tách ra (nền kem phẳng → alpha theo độ lệch khỏi màu kem), để ghép lại SÁT 4 GÓC TỜ.
    # Không lấy ô / chỉ viền ô / quầng hồng quanh ô (vùng 16 px quanh ô đen).
    cream = np.median(af[440:480, 20:60].reshape(-1, 3), 0)
    side = np.zeros_like(hole)                                # chỉ viền mảnh của ô chỉ có ở 2 cạnh bên (x 78 / 1456)
    side[:, :WIN[0] + 6] = True
    side[:, WIN[2] - 6:] = True
    winzone = ndi.binary_dilation(hole, iterations=4) | (ndi.binary_dilation(hole, iterations=16) & side)   # đuôi ruy băng sát mép trên ô vẫn theo nơ
    sprites = {}
    for key, (bx0, by0, bx1, by1) in BOWS.items():
        I = af[by0:by1, bx0:bx1]
        D = np.abs(I - cream).max(2)
        sa = np.clip((D - 8) / 50, 0, 1)
        sa[winzone[by0:by1, bx0:bx1]] = 0
        lab2, n2 = ndi.label(sa > 0.05)
        if n2:
            sz = ndi.sum(np.ones_like(sa), lab2, range(1, n2 + 1))
            sa[np.isin(lab2, np.nonzero(sz < 30)[0] + 1)] = 0
        F = np.where(sa[..., None] > 0.02, cream + (I - cream) / np.maximum(sa, 1e-3)[..., None], cream).clip(0, 255)
        sprites[key] = (bx0, by0, np.dstack([F, sa]))
        cov = ndi.binary_dilation(sa > 0.02, iterations=2)
        rgb[by0:by1, bx0:bx1][cov] = cream
    full = np.dstack([rgb, alpha])

    # ô cao thêm (3:2) · tờ 3:2 → nới GIẤY KEM GIỮA NƠ VÀ Ô (nơ ở sát mép tờ, không thừa lề ngoài nơ):
    #   dải trên (y < 72): chèn cột trên đường chỉ ngang (x 300 / 1236) → đường chỉ dài ra, vẫn nối vào nơ
    #   dải giữa (72 ≤ y < 806): chèn cột giấy kem sát ngoài viền ô (x 76 / 1460)
    #   dải dưới (y ≥ 806): chèn cột ở đoạn đường lượn nằm phẳng (x 248 / 1288)
    x0, y0, x1, y1 = WIN
    N = round((x1 - x0 + C_WIN) / 1.5) - (y1 - y0)          # ô rộng thêm C_WIN cột giữa ô → cao thêm cho đúng 3:2
    H = H0 + N
    dc = round(H * 1.5) - W0 - C_WIN                          # phần còn lại: giấy kem giữa nơ và ô (2 bên)
    add = [dc // 2, dc - dc // 2]
    half = [C_WIN // 2, C_WIN - C_WIN // 2]
    def band_cols(ins):
        cols, marks = [], []
        for x in range(W0):
            cols.append(x)
            k = ins.get(x, 0)
            if k:
                marks.append((len(cols), k, x))
                cols += [x] * k
        return cols, marks
    parts = []
    for bi, ((ya, yb), (xl, xr)) in enumerate(zip(BANDS, BAND_X)):
        rows = [y for y in range(ya, yb) if y < Y_INS] + ([Y_INS] * N if ya <= Y_INS < yb else []) + [y for y in range(ya, yb) if y >= Y_INS]
        if bi == 1:   # dải giữa: giấy kem 2 bên + C_WIN cột ở giữa ô (chỉ lòng ô trong suốt + mép ô nằm ngang)
            ins = {xl: add[0], X_MID: C_WIN, xr: add[1]}
        else:         # dải trên / dưới: dồn cả phần rộng thêm vào đoạn đường chỉ / đường lượn nằm phẳng → chữ giữa vẫn giữa ô
            ins = {xl: add[0] + half[0], xr: add[1] + half[1]}
        cols, marks = band_cols(ins)
        src = full[rows]
        blk = src[:, cols]
        for p0, k, xc in marks:                                   # cột chèn: trung vị 5 cột quanh → không sọc
            blk[:, p0:p0 + k] = np.median(src[:, xc - 2:xc + 3], 1)[:, None]
        parts.append(blk)
    out = np.concatenate(parts, 0)
    Wn = out.shape[1]
    # ghép 4 nơ: bên trái giữ nguyên chỗ (sát mép trái) · bên phải dời theo mép phải (+ cả 2 phần chèn)
    o = out.copy()
    o[..., 3] /= 255
    for key, (bx0, by0, sp) in sprites.items():
        dx = bx0 + (add[0] + add[1] + C_WIN if key in ('tr', 'br') else 0)
        dy = by0 + (N if by0 >= Y_INS else 0)
        h_, w_ = sp.shape[:2]
        tgt = o[dy:dy + h_, dx:dx + w_]
        sa_ = sp[..., 3:4]
        oa = sa_ + tgt[..., 3:4] * (1 - sa_)
        oc = (sp[..., :3] * sa_ + tgt[..., :3] * tgt[..., 3:4] * (1 - sa_)) / np.maximum(oa, 1e-6)
        o[dy:dy + h_, dx:dx + w_] = np.concatenate([oc, oa], -1)
    o[..., 3] *= 255
    out = o.clip(0, 255).astype(np.uint8)
    sx, sy = 1800 / Wn, 1200 / H
    im = Image.fromarray(out, 'RGBA').convert('RGBa').resize((1800, 1200), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    X = lambda x: (x + add[0] + half[0]) * sx   # chữ ở dải trên / dưới (giữa 2 cột chèn): + giấy kem trái + nửa phần rộng thêm
    Y = lambda y: (y + (N if y >= Y_INS else 0)) * sy
    R = round
    x, y, w, h = (x0 + add[0]) * sx, Y(y0), (x1 - x0 + C_WIN) * sx, (y1 - y0 + N) * sy
    sw = int(np.ceil(max(w, h * 1.5) / 3)) * 3          # 3:2 nhỏ nhất phủ kín ô (góc bo của ô che góc ảnh như mẫu)
    sh = sw * 2 // 3
    slot = dict(x=R(x + (w - sw) / 2), y=R(y + (h - sh) / 2), w=sw, h=sh, radius=0)
    s = (sx + sy) / 2
    name = lambda tid, label, val, P: dict(id=tid, label=label, value=val, x=R(X(P['x'])), y=R(Y(P['base'])), size=R(NAME_SIZE * s),
                                           ff=SERIF_NAME, weight='700', color=INK, align=P['align'], fit=R(P['fit'] * s))
    texts = [
        dict(id='date', label='Ngày cưới', value='04.07.2026', dateFmt='dd.mm.yyyy', x=R(X(DATE['cx'])), y=R(Y(DATE['base'])),
             size=R(DATE['size'] * s), ff=SERIF_DATE, weight='400', color=INK, align='center', ls=R(1 * s), fit=R(DATE['fit'] * s)),
        name('name1', 'Tên thứ nhất', 'Kim Ngân', NAME1),
        name('name2', 'Tên thứ hai', 'Khắc Bình', NAME2),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'A', 'photos': 1,
        'canvas': {'w': 1800, 'h': 1200}, 'slots': [slot],
        'background': '#fdfaf3', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': R(X(1250)), 'y': R(Y(1012)), 'size': 15},   # dưới tên, trước nơ góc phải
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD-A-lover-la-xanh')   # đứng đầu → khung mặc định của Lover
    print(ID, 'N', N, 'dc', add, 'size', Wn, 'x', H, 'slot', slot, file=sys.stderr)


if __name__ == '__main__':
    main()
