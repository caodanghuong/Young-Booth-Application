# -*- coding: utf-8 -*-
"""2 khung Wedding · TrueLove (C) tối giản — GHÉP từ ảnh mẫu chủ app (28/11/2026), không vẽ lại chi tiết:
  - WD-C-vien-manh : Downloads/"Khung ảnh cưới Hồng Hạnh & Ngọc Cường.png"   (thiệp trắng, viền đen mảnh)
  - WD-C-the-trang : Downloads/"Khung ảnh cưới tối giản sang trọng.png"        (thiệp trắng đổ bóng, ô ảnh có bóng chìm)
Cả hai: 1024×1536 RGB, ô ảnh là nền ca-rô in sẵn.

Chỉ cắt / ghép pixel gốc (luật frame-rule-use-owner-art-as-is):
  - Viền thiệp, viền ô, bóng đổ, chữ "SAVE THE DATE" (+ 2 gạch ở khung 2): giữ nguyên pixel.
  - Ô mẫu rất dẹt (1.75–2.05) → lòng ô đổi cao cho đúng 3:2 (lòng ô đục trong suốt nên chỉ đổi số hàng ca-rô).
  - Dải 2×6 (600×1800) cao hơn thiệp nhiều → phần dư chia ĐỀU vào 5 khoảng trắng có sẵn của thiệp
    (trên ô 1, 2 khe giữa ô, trên tên, dưới ngày) bằng cách nhân đôi 1 hàng trắng của chính khoảng đó (viền dọc liền mạch).
  - Xoá tên "Hồng Hạnh & Ngọc Cường" + ngày "20 September 2025" (lấp màu giấy) → app vẽ tên / ngày CHUNG của luồng
    Wedding (names + dateFmt 'dd Month yyyy').
Tờ 4×6 = 2 dải giống nhau (cắt ở x = 600). Không QR; app in 1 chữ thương hiệu nhỏ trong góc phải dưới thiệp dải phải.
Chạy: python scripts/make-frame-wd-ghep-thiep-trang.py
"""
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
from frame_ghep import inpaint, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SCRIPT = '"Great Vibes", "YB Script", cursive'

FRAMES = [
    dict(id='WD-C-vien-manh', name='Viền Mảnh – Save The Date', file='vien-manh', src='vien-manh-goc.png',
         card=(130, 18, 894, 1498),                  # mép ngoài viền thiệp (x0, y0, x1, y1)
         margin=16,                                   # px in: viền thiệp cách mép dải
         inner=[(44, 452), (479, 872), (899, 1292)],  # lòng ô (trong viền đen) theo hàng
         inner_x=(155, 869),
         pads=[30, 465, 885, 1306, 1485],             # hàng trắng nhân đôi: trên ô 1 · khe 1 · khe 2 · trên tên · dưới ngày
         names_box=(140, 1308, 885, 1440), date_box=(522, 1440, 770, 1478),
         names=dict(cx=512, base=None, size=104, fit=720, color='#111111'),
         date=dict(x=530, base=1471, size=36, ff='"Be Vietnam Pro", "Segoe UI", sans-serif', weight='400', color='#1a1a1a', ls=1, fit=232)),   # fit = bề rộng ngày mẫu (530→759)
    dict(id='WD-C-the-trang', name='Thiệp Trắng – Save The Date', file='the-trang', src='the-trang-goc.png',
         card=(56, 0, 970, 1514),                     # thiệp + bóng đổ quanh thiệp
         margin=4,
         inner=[(41, 428), (453, 840), (864, 1260)],
         inner_x=(107, 915),
         pads=[25, 440, 852, 1280, 1477],
         names_box=(100, 1290, 935, 1424), date_box=(524, 1424, 778, 1466),
         names=dict(cx=512, base=None, size=112, fit=800, color='#111111'),
         date=dict(x=532, base=1458, size=34, ff='"Noto Serif", Georgia, serif', weight='400', color='#1a1a1a', ls=0, fit=236)),   # fit = bề rộng ngày mẫu (532→768), không đè gạch phải
]


def erase(a, boxes):
    """Xoá chữ trên giấy trắng: điểm tối trong hộp → lấp bằng màu giấy xung quanh."""
    lum = a.mean(2)
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in boxes:
        m[y0:y1, x0:x1] |= lum[y0:y1, x0:x1] < 252        # cả viền chữ rất nhạt (giấy ≈ 253–255)
    m = ndi.binary_dilation(m, iterations=3)
    return inpaint(a, m, known=lum >= 252).clip(0, 255).astype(np.uint8)


def names_baseline(a, box):
    """Chân chữ của dòng tên mẫu: hàng có nhiều điểm mực nhất ở nửa dưới dòng."""
    x0, y0, x1, y1 = box
    cnt = (a[y0:y1, x0:x1].mean(2) < 150).sum(1)
    h = len(cnt)
    k = int(np.argmax(cnt[h // 3:])) + h // 3
    return y0 + k


def build(F):
    a = np.asarray(Image.open(os.path.join(DIR, 'src', F['src'])).convert('RGB')).copy()
    base_names = F['names']['base'] or names_baseline(a, F['names_box'])
    a = erase(a, [F['names_box'], F['date_box']])
    H0 = a.shape[0]
    cx0, cy0, cx1, cy1 = F['card']
    W = cx1 - cx0
    s = (600 - 2 * F['margin']) / W                       # một tỉ lệ cho cả thiệp
    mx = round(F['margin'] / s)                            # lề trắng (px gốc) quanh thiệp
    ix0, ix1 = F['inner_x']
    need = round((ix1 - ix0) / 1.5)
    # --- danh sách hàng gốc tạo nên dải (trước khi chèn khoảng trắng)
    rows = list(range(cy0 - mx, cy0))                      # lề trên (ngoài ảnh gốc → kẹp về hàng 0: giấy trắng)
    cur = cy0
    for t, b in F['inner']:
        rows += list(range(cur, t))
        n = b - t
        if need >= n:                                       # lòng ô: thêm hàng giữa (sẽ đục trong suốt)
            mid = (t + b) // 2
            rows += list(range(t, mid)) + [mid] * (need - n) + list(range(mid, b))
        else:
            drop = n - need
            mid = (t + b) // 2 - drop // 2
            rows += list(range(t, mid)) + list(range(mid + drop, b))
        cur = b
    rows += list(range(cur, cy1)) + list(range(cy1, cy1 + mx))
    target = round(1800 / s)
    extra = target - len(rows)
    pads = F['pads']
    add = [extra // len(pads) + (1 if i < extra % len(pads) else 0) for i in range(len(pads))]
    out, ins = [], []
    for r in rows:
        out.append(r)
        if r in pads:
            k = pads.index(r)
            ins += [(len(out) + j, r) for j in range(add[k])]
            out += [r] * add[k]
            pads = pads[:k] + [None] + pads[k + 1:]            # chỉ chèn ở lần gặp đầu
    idx = np.clip(np.array(out), 0, H0 - 1)
    first = {}
    for o, r in enumerate(out):
        first.setdefault(r, o)
    # alpha: lòng ô trong suốt
    alpha = np.full(a.shape[:2], 255, np.uint8)
    for t, b in F['inner']:
        alpha[t:b, ix0:ix1] = 0
    full = np.dstack([a, alpha])[idx]
    # hàng chèn: trung vị 11 hàng quanh hàng gốc → bỏ hạt nhiễu của giấy (chép 1 hàng 130 lần sẽ kéo hạt nhiễu thành sọc dọc)
    smooth = {r: np.median(np.dstack([a, alpha])[r - 5:r + 6], 0).astype(np.uint8) for r in set(r for _, r in ins)}
    for p, r in ins:
        full[p] = smooth[r]
    rgba = full[:, cx0 - mx:cx1 + mx]
    # lòng ô (hàng ở dải) — tìm theo alpha của cột giữa
    col = rgba[:, (ix0 + ix1) // 2 - (cx0 - mx), 3] == 0
    wins, y = [], 0
    while y < len(col):
        if col[y]:
            y0 = y
            while y < len(col) and col[y]:
                y += 1
            wins.append((y0, y))
        y += 1
    assert len(wins) == 3, wins
    sx, sy = 600 / rgba.shape[1], 1800 / rgba.shape[0]
    im = Image.fromarray(rgba, 'RGBA').convert('RGBa').resize((600, 1800), Image.LANCZOS).convert('RGBA')
    sheet = Image.new('RGBA', (1200, 1800), (0, 0, 0, 0))
    sheet.alpha_composite(im, (0, 0))
    sheet.alpha_composite(im, (600, 0))
    sheet.save(os.path.join(DIR, F['file'] + '.png'), optimize=True)

    R = round
    X = lambda x: (x - (cx0 - mx)) * sx
    Y = lambda yy: first[yy] * sy
    slot1 = []
    for t, b in wins:                                       # 3:2 nhỏ nhất PHỦ kín lòng ô (mép ảnh lấn ≤ 2 px dưới viền)
        x, y, w, h = X(ix0), t * sy, (ix1 - ix0) * sx, (b - t) * sy
        sw = int(np.ceil(max(w, h * 1.5) / 3)) * 3
        sh = sw * 2 // 3
        slot1.append(dict(x=R(x + (w - sw) / 2), y=R(y + (h - sh) / 2), w=sw, h=sh, radius=0))
    slots = slot1 + [dict(d, x=d['x'] + 600) for d in slot1]   # dải trái 1-2-3 rồi dải phải
    N, D = F['names'], F['date']
    texts = [
        dict(id='names', label='Tên cô dâu & chú rể', value='Hồng Hạnh & Ngọc Cường', xs=[R(X(N['cx'])), R(X(N['cx']) + 600)],
             y=R(Y(base_names)), size=R(N['size'] * s), ff=SCRIPT, color=N['color'], align='center', fit=R(N['fit'] * s)),
        dict(id='date', label='Ngày cưới', value='20 September 2025', dateFmt='dd Month yyyy',
             xs=[R(X(D['x'])), R(X(D['x']) + 600)], y=R(Y(D['base'])), size=R(D['size'] * s), ff=D['ff'], weight=D['weight'],
             color=D['color'], align='left', ls=R(D['ls'] * s), fit=R(D['fit'] * s)),
    ]
    card_r, card_b = X(cx1), Y(cy1 - 1)
    entry = {
        'id': F['id'], 'name': F['name'], 'mode': 'C', 'photos': 3,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots,
        'background': '#ffffff', 'overlay': F['file'] + '.png', 'thumb': F['file'] + '-thumb.png',
        'qr': False, 'brand': {'x': R(600 + card_r - 24), 'y': R(card_b - 22), 'size': 17},   # chữ thương hiệu trong góc thiệp dải phải
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD-C-tmp-truelove')
    print(F['id'], 's=%.4f' % s, 'need', need, 'extra', extra, 'per pad', add, 'slot', slot1[0]['w'], 'x', slot1[0]['h'],
          'names base', base_names, file=sys.stderr)
    return entry


if __name__ == '__main__':
    for F in FRAMES:
        build(F)
