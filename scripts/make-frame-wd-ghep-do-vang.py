# -*- coding: utf-8 -*-
"""Khung Wedding · TrueLove (C) "Đỏ Vàng – Welcome To Our Wedding" — GHÉP từ ảnh mẫu chủ app
(Downloads/"Khung ảnh cưới đỏ vàng sang trọng.png", 724×2172, RGB, ô ảnh là nền ca-rô in sẵn).

Chỉ cắt / ghép pixel gốc (frame_ghep.py, luật frame-rule-use-owner-art-as-is):
  - Nền gấm đỏ, viền vàng, "Welcome To Our Wedding", trái tim, 2 gạch vàng hai bên ngày: GIỮ NGUYÊN.
  - Ô mẫu 649×461 (1.41) → bỏ bớt hàng ca-rô GIỮA mỗi ô cho lòng ô đúng 3:2 (lòng ô đục trong suốt nên không mất gì).
  - Cho tờ đủ tỉ lệ 1:3: nhân đôi 1 dải nền gấm có sẵn ở đỉnh và ở đáy (mép nối trộn mềm 10 hàng), cắt 6 px nền đỏ mỗi bên.
  - Xoá tên "Kiều & Hằng" + "OCTOBER 24 , 2026" (lấp bằng chính nền gấm, chép từ chỗ bên cạnh) → app vẽ tên / ngày
    CHUNG của luồng Wedding (weddingTexts + dateFmt 'MONTH dd , yyyy').
Tờ 4×6 = 2 dải 600×1800 giống hệt nhau (cắt ở x = 600). Không QR; app in 1 chữ thương hiệu nhỏ ở góc phải dưới tờ.
Chạy: python scripts/make-frame-wd-ghep-do-vang.py   (đầu vào: flows/wedding/src/do-vang-goc.png)
"""
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
from frame_ghep import save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'do-vang-goc.png')
ID, FILE = 'WD-C-do-vang', 'do-vang'
GOLD = '#ecc77c'
SIDE_CROP = 6                                # px nền đỏ cắt bỏ mỗi bên (ảnh gốc)
NAME_BOX = (14, 1742, 716, 2012)             # "Kiều & Hằng"
DATE_BOX = (178, 2016, 542, 2064)            # "OCTOBER 24 , 2026" (gạch vàng 2 bên ở ngoài hộp: giữ)
TOP_BAND, BOT_BAND = (30, 120), (2080, 2165)   # dải nền gấm trơn (không chữ) dùng để nối dài


def windows(a):
    """Lòng 3 ô (trong viền vàng): điểm xám/trắng không màu của nền ca-rô + lớp gấm trắng mờ."""
    sat = a.max(2) - a.min(2)
    grey = (sat < 28) & (a.mean(2) > 150)
    col = grey[:, 300:420].mean(1) > 0.9
    runs, y = [], 0
    while y < len(col):
        if col[y]:
            y0 = y
            while y < len(col) and col[y]:
                y += 1
            if y - y0 > 100:
                runs.append((y0, y))
        y += 1
    xs = []
    for t, b in runs:
        row = grey[(t + b) // 2]
        x0 = next(x for x in range(row.size) if row[x])
        x1 = row.size - next(x for x in range(row.size) if row[::-1][x])
        xs.append((x0, x1))
    return runs, (min(x for x, _ in xs), max(x for _, x in xs))


def erase_text(a):
    """Xoá chữ vàng trên nền gấm đỏ: điểm chữ lấy lại từ chỗ nền gấm bên cạnh (dịch nguyên mảng → hoa văn liền)."""
    g, r = a[..., 1].astype(int), a[..., 0].astype(int)
    m = np.zeros(g.shape, bool)
    for x0, y0, x1, y1 in (NAME_BOX, DATE_BOX):
        m[y0:y1, x0:x1] |= g[y0:y1, x0:x1] > 14            # nền gấm đỏ: kênh xanh lá ≤ 9 · chữ vàng + quầng mờ: > 14
        m[y0:y1, x0:x1] |= r[y0:y1, x0:x1] < 100           # bóng đổ tối quanh nét chữ (nền gấm: đỏ ≥ 104)
    m = ndi.binary_dilation(m, iterations=3)
    out, todo = a.copy(), m.copy()
    H, W = m.shape
    for d in (24, 40, 56, 72, 96, 120, 150):
        for dy, dx in ((0, d), (0, -d), (d, 0), (-d, 0), (d, d), (-d, -d), (d, -d), (-d, d)):
            ys, xs = np.nonzero(todo)
            sy, sx = ys + dy, xs + dx
            ok = (sy >= 0) & (sy < H) & (sx >= 0) & (sx < W)
            ys, xs, sy, sx = ys[ok], xs[ok], sy[ok], sx[ok]
            good = ~m[sy, sx] & (sy < 2172) & ((sy > 1735) | (sy < 230))   # chỉ lấy nền gấm ngoài ô ảnh
            out[ys[good], xs[good]] = a[sy[good], sx[good]]
            todo[ys[good], xs[good]] = False
    # mép vùng chép: làm mềm 1 lớp để không lộ đường nối
    edge = ndi.binary_dilation(m, iterations=1) & ~ndi.binary_erosion(m, iterations=1)
    blur = ndi.uniform_filter(out.astype(np.float32), size=(3, 3, 1))
    out[edge] = blur[edge].astype(np.uint8)
    return out, int(todo.sum())


def grow(a, band, n):
    """Nối dài nền gấm: chèn n hàng chép từ dải `band` vào giữa dải, trộn mềm 10 hàng ở 2 mép nối."""
    y0, y1 = band
    mid = (y0 + y1) // 2
    src = a[mid - n:mid].astype(np.float32)
    F = 10
    ins = src.copy()
    # hàng cuối đoạn chèn = a[mid-1], nối thẳng vào a[mid] → mép dưới liền sẵn. Mép trên (a[mid-1] → a[mid-n]):
    # trộn dần từ hàng "lẽ ra đi tiếp" a[mid+i] sang đoạn chèn.
    for i in range(F):
        w = (i + 1) / (F + 1)
        ins[i] = ins[i] * w + a[mid + i].astype(np.float32) * (1 - w)
    return np.concatenate([a[:mid], ins.clip(0, 255).astype(np.uint8), a[mid:]], 0)


def build():
    a = np.asarray(Image.open(SRC).convert('RGB')).copy()
    runs, (ix0, ix1) = windows(a)
    assert len(runs) == 3, runs
    W = ix1 - ix0
    need = round(W / 1.5)
    a, left = erase_text(a)
    # alpha: lòng ô trong suốt (vẽ trên ảnh gốc trước khi cắt hàng)
    alpha = np.full(a.shape[:2], 255, np.uint8)
    for t, b in runs:
        alpha[t:b, ix0:ix1] = 0
    rgba = np.dstack([a, alpha])
    # bỏ hàng giữa mỗi ô (lòng ô đã trong suốt) cho cao lòng ô = need
    keep = np.ones(rgba.shape[0], bool)
    new_runs, removed = [], 0
    for t, b in runs:
        n = (b - t) - need
        mid = (t + b) // 2
        keep[mid - n // 2: mid - n // 2 + n] = False
        new_runs.append((t - removed, t - removed + need))
        removed += n
    rgba = rgba[keep]
    H1 = rgba.shape[0]
    target_h = round((a.shape[1] - 2 * SIDE_CROP) * 3)     # tỉ lệ 1:3 sau khi cắt 2 bên
    extra = target_h - H1
    nt = extra // 2
    nb = extra - nt
    # nối dài đáy trước (toạ độ dải đáy dịch theo số hàng đã bỏ), rồi đỉnh
    bb = (BOT_BAND[0] - removed, BOT_BAND[1] - removed)
    rgba = grow(rgba, bb, nb)
    rgba = grow(rgba, TOP_BAND, nt)
    new_runs = [(t + nt, b + nt) for t, b in new_runs]
    rgba = rgba[:, SIDE_CROP:a.shape[1] - SIDE_CROP]
    ix0, ix1 = ix0 - SIDE_CROP, ix1 - SIDE_CROP
    s = 600 / rgba.shape[1]
    im = Image.fromarray(rgba, 'RGBA').convert('RGBa').resize((600, 1800), Image.LANCZOS).convert('RGBA')
    sheet = Image.new('RGBA', (1200, 1800), (0, 0, 0, 0))
    sheet.alpha_composite(im, (0, 0))
    sheet.alpha_composite(im, (600, 0))
    sheet.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    R = round
    # ô ảnh: hình 3:2 nhỏ nhất PHỦ kín lòng ô (mép ảnh lấn ≤ 2 px dưới viền vàng → không hở khe)
    slot1 = []
    for t, b in new_runs:
        x, y, w, h = ix0 * s, t * s, W * s, need * s
        sw = int(np.ceil(max(w, h * 1.5) / 3)) * 3
        sh = sw * 2 // 3
        slot1.append(dict(x=R(x + (w - sw) / 2), y=R(y + (h - sh) / 2), w=sw, h=sh, radius=0))
    slots = slot1 + [dict(d, x=d['x'] + 600) for d in slot1]   # dải trái 1-2-3 rồi dải phải
    Y = lambda yy: R((yy - removed + nt) * s)               # y gốc (phần dưới ô 3) → y in
    X = lambda xx: (xx - SIDE_CROP) * s
    xs = lambda xx: [R(X(xx)), R(X(xx) + 600)]
    script = '"Great Vibes", "YB Script", cursive'
    serif = '"Noto Serif", Georgia, serif'
    texts = [
        dict(id='name1', label='Tên thứ nhất', value='Kiều', xs=xs(30), y=Y(1880), size=R(132 * s), ff=script,
             color=GOLD, align='left', fit=R(330 * s)),            # căn trái như mẫu → tên dài không tràn mép
        dict(id='conn', label='Chữ nối', value='&', xs=xs(338), y=Y(1940), size=R(62 * s), ff=script,
             color=GOLD, align='center'),
        dict(id='name2', label='Tên thứ hai', value='Hằng', xs=xs(690), y=Y(1960), size=R(132 * s), ff=script,
             color=GOLD, align='right', fit=R(330 * s)),           # căn phải như mẫu
        dict(id='date', label='Ngày cưới', value='OCTOBER 24 , 2026', dateFmt='MONTH dd , yyyy', xs=xs(358), y=Y(2051),
             size=R(33 * s), ff=serif, weight='700', color=GOLD, align='center', ls=R(1 * s), fit=R(350 * s)),
    ]
    entry = {
        'id': ID, 'name': 'Đỏ Vàng – Welcome To Our Wedding', 'mode': 'C', 'photos': 3,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots,
        'background': '#e6c27a', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'color': GOLD},                    # luồng Wedding: không QR · 1 chữ thương hiệu nhỏ góc phải (app vẽ)
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD-C-tmp-truelove')
    print('windows', runs, (ix0 + SIDE_CROP, ix1 + SIDE_CROP), 'need', need, 'unfilled', left, 'extra', extra, 's', s)
    return entry


if __name__ == '__main__':
    print(json.dumps(build(), ensure_ascii=False))
