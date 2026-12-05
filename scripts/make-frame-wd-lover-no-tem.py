# -*- coding: utf-8 -*-
"""Khung Wedding · Lover (A, 1 ảnh, tờ ngang 1800×1200) — GHÉP từ ảnh mẫu chủ app (28/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/lover-no-tem-goc.png (1536×1024 RGB)
  thiệp đỏ đô viền kem, ô ảnh trắng viền răng cưa (kiểu tem), 2 nơ satin + tim ở góc trên,
  dải dưới: tên 1 · tim ngọc trai · tên 2, ngày giữa 2 gạch, nơ / tim nhỏ rải 2 bên.

Rule luồng Wedding (memory wedding-frame-rules) — chỉ cắt / ghép pixel gốc:
  - Nơ, tim, viền răng cưa, nơ nhỏ, 2 gạch: giữ nguyên pixel.
  - Xoá 2 tên + ngày (lấp màu đỏ xung quanh) → app vẽ tên / ngày CHUNG của luồng Wedding (name1 / name2, dateFmt 'dd-mm-yyyy').
  - Lòng ô trắng (theo đúng đường răng cưa) → trong suốt; bóng nơ đổ lên ô → bóng trong suốt (đè lên ảnh vẫn là bóng).
  - 29/11: thiệp PHỦ KÍN tờ 4×6 (cắt sát mép thiệp, bỏ lề kem) và ẢNH LẤP KÍN Ô:
      · ô mẫu dẹt 1350×716 → nhân đôi đúng 3 nhịp răng cưa ở 2 cạnh bên → ô cao đúng 3:2;
      · tờ cũng 3:2 → nới cột đỏ ở viền trái / phải của thiệp. 2 nơ đè lên viền → tách nơ ra (nền sạch dựng lại theo
        nhịp răng cưa: ngang 244 px = 4 răng, dọc 230 px = 4 răng), nới viền, rồi ghép nơ lại BÁM GÓC Ô ẢNH như mẫu
        (nơ dời vào trong cùng góc ô, không còn tràn ra mép tờ).
  - Ô ảnh = khung 3:2 lớn nhất nằm TRỌN trong đường răng cưa (không mất phần ảnh nào; góc trên có nơ đè như mẫu).
Chạy: python -I scripts/make-frame-wd-lover-no-tem.py
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import inpaint, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'lover-no-tem-goc.png')
FILE = 'lover-no-tem'
ID, NAME = 'WD-A-lover-no-tem', 'Lover – Nơ Kem Tem Đỏ'
SCRIPT = '"Great Vibes", "YB Script", cursive'
INK = '#f7f1e8'

CARD = (28, 26, 1511, 984)           # mép thiệp (x0, y0, x1, y1) — cắt sát, bỏ lề kem
ENV = (93, 86, 1443, 802)            # đường trong cùng của răng cưa (x0, y0, x1, y1): mọi điểm bên trong đều là giấy trắng
NAME1_BOX = (420, 840, 716, 936)     # "Trương Minh" (xoá)
NAME2_BOX = (862, 840, 1114, 936)    # "Thùy Tên" (xoá)
DATE_BOX = (636, 932, 902, 972)      # "08-08-2026" (xoá) — không đụng 2 gạch (x ≤ 627 · ≥ 912)
Y_INS = 400                          # chỗ nhân đôi nhịp răng cưa (giữa cạnh bên)
X_INS = (31, 1507)                   # cột đỏ viền trái / phải (sạch sau khi tách nơ; dải dưới không có nơ nhỏ ở 2 cột này)
SHIFT_H, SHIFT_V = 244, 230          # nhịp răng cưa: ngang 4 răng · dọc 4 răng (đo: lệch trung bình < 3)
TOP_RIM_Y = 60                       # y < 60: viền đỏ trên (trên răng cưa)
BOWS = dict(tl=(0, 0, 300, 262), tr=(1180, 0, 1536, 262))   # (x0, y0, x1, y1) vùng nơ + tim + bóng
NAME1 = dict(x=702, base=902, align='right', fit=300)    # trước tim ngọc trai
NAME2 = dict(x=877, base=902, align='left', fit=270)     # sau tim
NAME_SIZE = 66
DATE = dict(cx=768, base=965, size=44, fit=260)          # Noto Serif đậm, chữ số cao 29 px (937→965)


def erase(a, boxes):
    """Xoá chữ kem trên nền đỏ → lấp bằng màu đỏ xung quanh."""
    lum = a.mean(2)
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in boxes:
        red = np.median(lum[y0:y1, x0:x1])
        m[y0:y1, x0:x1] |= np.abs(lum[y0:y1, x0:x1] - red) > 8
    m = ndi.binary_dilation(m, iterations=3)
    known = np.zeros_like(m)
    for x0, y0, x1, y1 in boxes:
        known[y0 - 12:y1 + 12, x0 - 12:x1 + 12] = True
    known &= np.abs(lum - 53) < 10                             # chỉ lấy màu đỏ nền
    return inpaint(a, m, known=known).clip(0, 255).astype(np.uint8)


def best_period(a):
    """Bội 3 nhịp răng cưa ở 2 cạnh bên: số hàng N (≈ 3 × 57.5) mà hàng y và y+N trùng nhau nhất."""
    bands = np.concatenate([a[:, 55:115], a[:, 1425:1485]], 1).astype(int)
    return min(range(165, 181), key=lambda n: np.abs(bands[250:560] - bands[250 + n:560 + n]).mean())


def clean_bg(a, key):
    """Nền KHÔNG nơ ở 1 góc trên: viền trên + răng cưa trên = chép ngang 4 răng; viền bên + răng cưa bên = chép dọc 4 răng;
    ngoài thiệp = màu lề kem."""
    x0, y0, x1, y1 = BOWS[key]
    side = (lambda x: x < 100) if key == 'tl' else (lambda x: x >= 1436)
    dx = SHIFT_H if key == 'tl' else -SHIFT_H
    cream = np.median(a[2:12, 600:900].reshape(-1, 3), 0)
    B = np.empty((y1 - y0, x1 - x0, 3), np.float32)
    for y in range(y0, y1):
        for x in range(x0, x1):
            if y < CARD[1] or x < CARD[0] or x >= CARD[2]:
                B[y - y0, x - x0] = cream
            elif y >= TOP_RIM_Y and side(x):
                B[y - y0, x - x0] = a[y + SHIFT_V, x]
            else:
                B[y - y0, x - x0] = a[y, x + dx]
    return B


def over(dst, src):
    sa, da = src[..., 3:4], dst[..., 3:4]
    oa = sa + da * (1 - sa)
    oc = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    return np.concatenate([oc, oa], -1)


def main():
    a = np.asarray(Image.open(SRC).convert('RGB')).copy()
    a = erase(a, [NAME1_BOX, NAME2_BOX, DATE_BOX])
    H0, W0 = a.shape[:2]
    af = a.astype(np.float32)

    # 1) tách 2 nơ: alpha theo độ lệch so với nền sạch; chỗ nơ đè lên răng cưa / lề kem (cùng màu kem) → lấp kín trong
    #    đường bao của nơ để không thủng
    sprites, clean = {}, af.copy()
    for key, (x0, y0, x1, y1) in BOWS.items():
        B = clean_bg(af, key)
        I = af[y0:y1, x0:x1]
        D = np.abs(I - B).max(2)
        al = np.clip((D - 10) / 40, 0, 1)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        rim = (np.abs(yy - CARD[1]) <= 4) | (np.abs(xx - CARD[0]) <= 4) | (np.abs(xx - (CARD[2] - 1)) <= 4)   # vạch mép thiệp gốc
        outside = (yy < CARD[1]) | (xx < CARD[0]) | (xx >= CARD[2])
        al[rim] = 0                                            # mép thiệp không phải nơ (tính thân nơ không có nó)
        core = ndi.binary_fill_holes(ndi.binary_closing(al > 0.5, structure=np.ones((3, 3)), iterations=9))
        creamy = (B.max(2) - B.min(2) < 60) & (B.mean(2) > 170) & (B.mean(2) < 250)    # nền kem: răng cưa / lề kem
        al = np.where(core & creamy, 1, al)
        # nơ đè lên giấy trắng của ô: satin kem (có ánh màu) → đặc hẳn; chỉ bóng xám (không màu) mới trong suốt dần
        chroma = I.max(2) - I.min(2)
        on_paper = B.mean(2) > 245
        al = np.where(on_paper & (chroma >= 6) & (D > 3), 1, al)
        # mép thiệp gốc (vạch tối ở x≈1510 / y≈25) + lề kem ngoài thiệp: không phải nơ → không theo nơ (trừ phần nằm trong thân nơ)
        al = np.where((rim | outside) & ~core, 0, al)
        al = np.where((rim | outside) & core, 1, al)           # đuôi nơ vắt qua mép thiệp / tràn ra lề: giữ trọn
        lab, n = ndi.label(al > 0.05)                          # bỏ đốm lẻ
        if n:
            sz = ndi.sum(np.ones_like(al), lab, range(1, n + 1))
            al[np.isin(lab, np.nonzero(sz < 80)[0] + 1)] = 0
        F = B + (I - B) / np.maximum(al, 1e-3)[..., None]
        F = np.where(al[..., None] > 0.02, F, B).clip(0, 255)
        sprites[key] = (x0, y0, np.dstack([F, al * 255]))
        cover = ndi.binary_dilation(al > 0.02, iterations=3) | rim   # dải mép thiệp trong vùng nơ cũng lấy nền sạch (cột chèn chép từ đây)
        clean[y0:y1, x0:x1] = np.where(cover[..., None], B, I)

    # 2) nền thiệp không nơ: lòng ô trong suốt, mép viền ô lẫn giấy trắng → tách trắng
    lum = clean.mean(2)
    lab, _ = ndi.label(lum >= 246)
    paper = lab == lab[450, 768]
    alpha = np.where(paper, 0, 255).astype(np.float32)
    near = ndi.binary_dilation(paper, iterations=4) & ~paper
    edge = near & (lum >= 232)
    al = np.clip((252 - lum[edge]) / (252 - 215), 0.05, 1)
    clean[edge] = np.clip((clean[edge] - 252 * (1 - al[:, None])) / al[:, None], 0, 255)
    alpha[edge] = al * 255
    full = np.dstack([clean, alpha])

    # 3) cắt sát thiệp · thêm 3 nhịp răng cưa giữa ô · thêm cột đỏ 2 bên
    cx0, cy0, cx1, cy1 = CARD
    N = best_period(a)
    rows = list(range(cy0, Y_INS + N)) + list(range(Y_INS, cy1))
    H = len(rows)
    dc = round(H * 1.5) - (cx1 - cx0)
    add = [dc // 2, dc - dc // 2]
    cols = []
    for x in range(cx0, cx1):
        cols.append(x)
        if x in X_INS:
            cols += [x] * add[X_INS.index(x)]
    out = full[rows][:, cols]
    for x, k in zip(X_INS, add):                              # cột chèn: trung vị 5 cột quanh → không kéo hạt nhiễu thành sọc
        p = cols.index(x) + 1
        out[:, p:p + k] = np.median(full[rows][:, x - 2:x + 3], 1)[:, None]
    Wn = out.shape[1]
    X = lambda x: x - cx0 + (add[0] if x > X_INS[0] else 0) + (add[1] if x > X_INS[1] else 0)
    Y = lambda y: y - cy0 + (N if y >= Y_INS else 0)

    # 4) ghép 2 nơ bám góc ô ảnh (dời theo ô: + cột chèn trái)
    o = out.copy()
    o[..., 3] /= 255
    for key, (x0, y0, sp) in sprites.items():
        sp = sp.copy()
        sp[..., 3] /= 255
        dx, dy = x0 - cx0 + add[0], y0 - cy0
        h, w = sp.shape[:2]
        sx0, sy0 = max(0, -dx), max(0, -dy)
        ex, ey = min(w, Wn - dx), min(h, H - dy)
        o[dy + sy0:dy + ey, dx + sx0:dx + ex] = over(o[dy + sy0:dy + ey, dx + sx0:dx + ex], sp[sy0:ey, sx0:ex])
    o[..., 3] *= 255
    o = o.clip(0, 255).astype(np.uint8)
    sx, sy = 1800 / Wn, 1200 / H
    im = Image.fromarray(o, 'RGBA').convert('RGBa').resize((1800, 1200), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    R = round
    ex0, ey0, ex1, ey1 = X(ENV[0]) * sx, Y(ENV[1]) * sy, X(ENV[2]) * sx, Y(ENV[3]) * sy
    w, h = ex1 - ex0, ey1 - ey0
    sh = int(min(h, w / 1.5) // 2) * 2 - 2                   # 3:2 lớn nhất nằm trọn trong răng cưa
    sw = sh * 3 // 2
    slot = dict(x=R(ex0 + (w - sw) / 2), y=R(ey0 + (h - sh) / 2), w=sw, h=sh, radius=0)
    s = (sx + sy) / 2
    name = lambda tid, label, val, P: dict(id=tid, label=label, value=val, x=R(X(P['x']) * sx), y=R(Y(P['base']) * sy),
                                           size=R(NAME_SIZE * s), ff=SCRIPT, color=INK, align=P['align'], fit=R(P['fit'] * s))
    texts = [
        name('name1', 'Tên thứ nhất', 'Trương Minh', NAME1),
        name('name2', 'Tên thứ hai', 'Thùy Tiên', NAME2),
        dict(id='date', label='Ngày cưới', value='08-08-2026', dateFmt='dd-mm-yyyy', x=R(X(DATE['cx']) * sx), y=R(Y(DATE['base']) * sy),
             size=R(DATE['size'] * s), ff='"Noto Serif", Georgia, serif', weight='700', color=INK, align='center', ls=R(2 * s),
             fit=R(DATE['fit'] * s)),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'A', 'photos': 1,
        'canvas': {'w': 1800, 'h': 1200}, 'slots': [slot],
        'background': '#ffffff', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': R(X(1496) * sx), 'y': R(Y(979) * sy), 'size': 15},   # chữ thương hiệu nhỏ sát mép dưới dải, góc phải
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD-A-lover-do-do')
    print(ID, 'N', N, 'dc', add, 'size', Wn, 'x', H, 'slot', slot, file=sys.stderr)


if __name__ == '__main__':
    main()
