# -*- coding: utf-8 -*-
"""Khung Wedding · Lover (A, 1 ảnh, tờ ngang 1800×1200) — GHÉP từ ảnh mẫu chủ app (28/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/lover-la-xanh-goc.png (1592×988 RGB)
  thiệp xanh xô thơm, ô ảnh trắng bo góc + chỉ trắng, lá monstera / cỏ 4 lá màu nước ở 3 góc,
  dải dưới: "Tên 1  +  Tên 2", ngày giữa 2 gạch.

Rule luồng Wedding (memory wedding-frame-rules):
  - Lá, viền, chỉ trắng, dấu "+", 2 gạch: giữ nguyên pixel. Xoá 2 tên + ngày (lấp màu dải) → app vẽ tên / ngày CHUNG
    của luồng Wedding (name1 bên trái dấu +, name2 bên phải, dateFmt 'dd.mm.yyyy').
  - 29/11: chủ app muốn thiệp PHỦ KÍN tờ 4×6 (bỏ lề nền nhạt ngoài thiệp) → cắt sát mép thiệp; phần lá thò ra ngoài thiệp
    bị mép tờ cắt (tràn lề).
  - Ô mẫu dẹt 1454×717 → nhân đôi 1 hàng trơn giữa ô cho đúng 3:2. Tờ cũng 3:2 → bề ngang bù bằng cột VIỀN XANH 2 bên
    thiệp. 3 cụm lá đè lên viền → tách lá ra (nền sạch dựng lại theo sọc dọc của viền / sọc ngang của dải), nới viền,
    rồi ghép lá về đúng góc (bám mép trái / phải / dưới của thiệp).
Chạy: python -I scripts/make-frame-wd-lover-la-xanh.py
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import inpaint, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'lover-la-xanh-goc.png')
FILE = 'lover-la-xanh'
ID, NAME = 'WD-A-lover-la-xanh', 'Lover – Lá Xanh Màu Nước'
SERIF = '"Noto Serif", Georgia, serif'
INK = '#fbfcfa'

CARD = (30, 24, 1565, 962)           # mép thiệp (x0, y0, x1, y1) — cắt sát, bỏ lề nền nhạt
PAPER = (72, 64, 1526, 781)          # lòng ô trắng (x0, y0, x1, y1)
NAME1_BOX = (368, 803, 696, 893)     # "Tấn Nhã" (xoá)
NAME2_BOX = (806, 803, 1230, 895)    # "Huỳnh Như" (xoá)
DATE_BOX = (690, 896, 902, 932)      # "05.07.2026" (xoá) — 2 gạch: x ≤ 677 · ≥ 915
Y_INS = 400                          # hàng trơn giữa ô
X_INS = (45, 1550)                   # cột viền xanh trái (giữa mép thiệp và chỉ trắng x 63) · phải (giữa chỉ 1533 và mép 1564)
TOP_ROWS, BAND_Y = 64, 781           # viền trên: y < 64 · dải dưới: y ≥ 781
BAND_BODY = (790, 953)               # thân dải (giữa 2 chỉ trắng y 787 / 954)
REF_COL = dict(left=710, right=710)  # cột giữa dải dưới (không lá, không quầng sáng của lá, giữa ngày đã xoá và dấu +)
LEAVES = dict(tl=(0, 0, 360, 340), bl=(0, 700, 450, 988), br=(1160, 580, 1592, 988))   # (x0, y0, x1, y1) — gồm quầng sáng màu nước quanh lá trên dải
NAME1 = dict(x=687, base=875, align='right', fit=430)    # trái dấu "+" (x 740→766)
NAME2 = dict(x=816, base=875, align='left', fit=530)     # phải dấu "+"
NAME_SIZE = 70                                            # chữ HOA cao 50 px (825→874) ≈ Noto Serif 70
DATE = dict(cx=796, base=926, size=36, fit=210)


def erase(a, boxes):
    lum = a.mean(2)
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in boxes:
        sub = lum[y0:y1, x0:x1]
        bg = ndi.grey_opening(sub, size=(21, 21))           # nền dải (bỏ nét chữ sáng, giữ chuyển màu ngang)
        m[y0:y1, x0:x1] |= (sub - bg) > 5                    # cả viền mờ / quầng sáng quanh chữ
    m = ndi.binary_dilation(m, iterations=4)
    known = np.zeros_like(m)
    for x0, y0, x1, y1 in boxes:
        known[y0 - 10:y1 + 10, x0 - 10:x1 + 10] = True
    known &= ~m
    out = inpaint(a, m, known=known)
    sm = np.dstack([ndi.gaussian_filter(out[..., c], 5) for c in range(3)])   # làm mịn vùng đã lấp → không còn vệt chữ mờ
    mm = ndi.binary_dilation(m, iterations=4)
    out[mm] = sm[mm]
    return out.clip(0, 255).astype(np.uint8)


def clean_bg(a, key):
    """Nền thiệp KHÔNG lá trong 1 vùng góc: viền trên = sọc ngang (cột x 800) · viền bên / ô = sọc dọc (hàng 400) ·
    dải dưới = sọc ngang (cột sạch REF_COL)."""
    x0, y0, x1, y1 = LEAVES[key]
    ref = REF_COL['right' if key == 'br' else 'left']
    out = np.empty((y1 - y0, x1 - x0, 3), np.float32)
    for y in range(y0, y1):
        if y < TOP_ROWS:
            out[y - y0] = a[y, 800]
        elif y >= BAND_Y:
            out[y - y0] = a[y, ref]
        else:
            out[y - y0] = a[400, x0:x1]
    return out


def over(dst, src):
    """Đè lớp src (RGBA float 0..1 alpha) lên dst (RGBA float), cùng cỡ."""
    sa, da = src[..., 3:4], dst[..., 3:4]
    oa = sa + da * (1 - sa)
    oc = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    return np.concatenate([oc, oa], -1)


def main():
    a = np.asarray(Image.open(SRC).convert('RGB')).copy()
    a = erase(a, [NAME1_BOX, NAME2_BOX, DATE_BOX])
    H0, W0 = a.shape[:2]
    af = a.astype(np.float32)

    # 1) tách 3 cụm lá: alpha theo độ lệch so với nền sạch, màu lá = gỡ nền ra
    base = af.copy()
    sprites = {}
    for key, (x0, y0, x1, y1) in LEAVES.items():
        B = clean_bg(af, key)
        I = af[y0:y1, x0:x1]
        D = np.abs(I - B).max(2)
        chroma = I.max(2) - I.min(2)
        al = np.clip((D - 10) / 45, 0, 1) * np.clip((chroma - 34) / 16, 0, 1)   # chỉ màu lá (xanh đậm / xanh nõn) — viền xô thơm, giấy trắng, góc bo ô không tính
        body = slice(max(0, BAND_BODY[0] - y0), max(0, BAND_BODY[1] - y0))
        if key != 'tl':                                        # trên thân dải: quầng sáng quanh lá cũng là hoạ tiết → đi theo lá
            al[body] = np.maximum(al[body], np.clip((D[body] - 6) / 50, 0, 1))
        al = ndi.grey_closing(al, size=3)                      # lấp lỗ nhỏ trong lá
        lab, n = ndi.label(al > 0.05)                          # bỏ đốm lẻ (< 60 px) không thuộc cụm lá
        if n:
            sz = ndi.sum(np.ones_like(al), lab, range(1, n + 1))
            al[np.isin(lab, np.nonzero(sz < 60)[0] + 1)] = 0
        F = B + (I - B) / np.maximum(al, 1e-3)[..., None]
        F = np.where(al[..., None] > 0.02, F, B).clip(0, 255)
        sprites[key] = (x0, y0, np.dstack([F, al * 255]))
        cover = ndi.binary_dilation(al > 0.02, iterations=3)
        if key != 'tl':
            cover[body] = True                                 # thân dải trong vùng góc = màu dải giữa (quầng sáng đã theo lá)
        base[y0:y1, x0:x1] = np.where(cover[..., None], B, I)   # nền dưới lá = nền sạch (không để bóng lá cũ)

    # 2) nền thiệp (không lá): lòng ô trong suốt
    lum = base.mean(2)
    lab, _ = ndi.label(lum >= 248)
    paper = lab == lab[400, 800]
    alpha = np.where(paper, 0, 255).astype(np.float32)
    near = ndi.binary_dilation(paper, iterations=4) & ~paper   # mép viền ô lẫn giấy trắng → tách trắng
    edge = near & (lum >= 232)
    al = np.clip((252 - lum[edge]) / (252 - 215), 0.05, 1)
    base[edge] = np.clip((base[edge] - 252 * (1 - al[:, None])) / al[:, None], 0, 255)
    alpha[edge] = al * 255
    # lòng ô chắc chắn trong suốt (mẩu viền lá nhạt sót lại không thành đốm trên ảnh) — chừa 4 góc bo
    ix0, iy0, ix1, iy1 = PAPER[0] + 4, PAPER[1] + 4, PAPER[2] - 4, PAPER[3] - 4
    inside = np.zeros_like(paper)
    inside[iy0:iy1, ix0:ix1] = True
    for yy, xx in ((iy0, ix0), (iy0, ix1 - 16), (iy1 - 16, ix0), (iy1 - 16, ix1 - 16)):
        inside[yy:yy + 16, xx:xx + 16] = False
    alpha[inside] = 0
    full = np.dstack([base, alpha])

    # 3) cắt sát thiệp, thêm hàng giữa ô (3:2), thêm cột ở viền xanh 2 bên (tờ 3:2)
    cx0, cy0, cx1, cy1 = CARD
    px0, py0, px1, py1 = PAPER
    N = round((px1 - px0) / 1.5) - (py1 - py0)
    rows = list(range(cy0, Y_INS)) + [Y_INS] * N + list(range(Y_INS, cy1))
    H = len(rows)
    dc = round(H * 1.5) - (cx1 - cx0)
    add = [dc // 2, dc - dc // 2]
    cols = []
    for x in range(cx0, cx1):
        cols.append(x)
        if x in X_INS:
            cols += [x] * add[X_INS.index(x)]
    out = full[rows][:, cols]
    Wn = out.shape[1]
    # góc bo của thiệp ở 4 góc tờ (lọt nền nhạt) → màu viền
    for ys, xs in ((slice(0, 22), slice(0, 22)), (slice(0, 22), slice(Wn - 22, Wn)), (slice(H - 22, H), slice(0, 22)), (slice(H - 22, H), slice(Wn - 22, Wn))):
        blk = out[ys, xs]
        pale = blk[..., :3].mean(2) > 205
        inner = (H // 2 if ys.start == 0 else H // 2, 12 if xs.start == 0 else Wn - 12)
        ref = out[ys.start + 11 if ys.start == 0 else ys.stop - 11, xs.start + 11 if xs.start == 0 else xs.stop - 11]
        blk[pale] = ref
    X = lambda x: x - cx0 + (add[0] if x > X_INS[0] else 0) + (add[1] if x > X_INS[1] else 0)
    Y = lambda y: y - cy0 + (N if y >= Y_INS else 0)

    # 4) ghép lá về góc: trên-trái bám mép trái + trên · dưới-trái bám mép trái + dưới · dưới-phải bám mép phải + dưới
    o = out.copy()
    o[..., 3] /= 255
    for key, (x0, y0, sp) in sprites.items():
        sp = sp.copy()
        sp[..., 3] /= 255
        dx = x0 - cx0 + (add[0] + add[1] if key == 'br' else 0)
        dy = y0 - cy0 + (N if key != 'tl' else 0)
        h, w = sp.shape[:2]
        # phần lá nằm ngoài tờ bị cắt (tràn lề)
        sx0, sy0 = max(0, -dx), max(0, -dy)
        ex, ey = min(w, Wn - dx), min(h, H - dy)
        tgt = o[dy + sy0:dy + ey, dx + sx0:dx + ex]
        o[dy + sy0:dy + ey, dx + sx0:dx + ex] = over(tgt, sp[sy0:ey, sx0:ex])
    o[..., 3] *= 255
    o = o.clip(0, 255).astype(np.uint8)

    sx, sy = 1800 / Wn, 1200 / H
    im = Image.fromarray(o, 'RGBA').convert('RGBa').resize((1800, 1200), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    R = round
    x, y, w, h = X(px0) * sx, Y(py0) * sy, (px1 - px0) * sx, (py1 - py0 + N) * sy
    sw = int(np.ceil(max(w, h * 1.5) / 3)) * 3          # 3:2 nhỏ nhất phủ kín lòng ô (mép lấn ≤ 2 px dưới viền)
    sh = sw * 2 // 3
    slot = dict(x=R(x + (w - sw) / 2), y=R(y + (h - sh) / 2), w=sw, h=sh, radius=0)
    s = (sx + sy) / 2
    name = lambda tid, label, val, P: dict(id=tid, label=label, value=val, x=R(X(P['x']) * sx), y=R(Y(P['base']) * sy),
                                           size=R(NAME_SIZE * s), ff=SERIF, weight='400', color=INK, align=P['align'],
                                           fit=R(P['fit'] * s))
    texts = [
        name('name1', 'Tên thứ nhất', 'Tấn Nhã', NAME1),
        name('name2', 'Tên thứ hai', 'Huỳnh Như', NAME2),
        dict(id='date', label='Ngày cưới', value='05.07.2026', dateFmt='dd.mm.yyyy', x=R(X(DATE['cx']) * sx), y=R(Y(DATE['base']) * sy),
             size=R(DATE['size'] * s), ff='"Noto Serif", Georgia, serif', weight='400', color=INK, align='center', ls=R(1 * s),
             fit=R(DATE['fit'] * s)),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'A', 'photos': 1,
        'canvas': {'w': 1800, 'h': 1200}, 'slots': [slot],
        'background': '#ffffff', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': R(X(1335) * sx), 'y': R(Y(946) * sy), 'size': 17},   # dải dưới, trước cỏ 4 lá
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD-A-lover-no-tem')
    print(ID, 'N', N, 'dc', add, 'size', Wn, 'x', H, 'slot', slot, file=sys.stderr)


if __name__ == '__main__':
    main()
