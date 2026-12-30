# -*- coding: utf-8 -*-
"""Wedding 2 · TrueLove (C, dải 3 ảnh): 3 khung mẫu chủ app gửi 30/12/2026 (mỗi mẫu 1 dải 591×1772).
Ảnh gốc: C:/YoungBooth-Frames/frame-src/wedding2/truelove-{3,4,5}-goc.jpg
  3 = "Đỏ Tươi" (nền đỏ, ô kem)         4 = "Ruy Băng Đỏ" (nền kem, ruy băng góc)
  5 = "Bướm Trắng" (nền đỏ rượu, 2 bướm, "The JOURNEY of hearts BEGINS HERE")

Quy tắc khung cưới (memory wedding-frame-rules, frame-rule-use-owner-art-as-is, frame-rule-full-guide-photo):
  - Chỉ CẮT / GHÉP pixel gốc. Xoá tên + ngày mẫu → app vẽ tên / ngày CHUNG của luồng Wedding 2.
  - Ô phải đúng 3:2. Mẫu 3 + 4: ô 476×391 (gần vuông) → bỏ hàng GIỮA mỗi ô (né ruy băng), phần chiều cao dư
    chèn hàng nền trơn vào đỉnh / các khe / trước khối chữ / đáy (như khung TrueLove "Nơ Đỏ" của luồng Wedding).
    Mẫu 4: nơ góc trái chạm mép trên tờ → không chèn ở đỉnh. Ruy băng đi theo góc ô.
  - Mẫu 5: ô đã 3:2. Bướm trái đè góc ô 1 như mẫu → tách bướm (giữ đục), phần còn lại của ô trong suốt.
Tờ 4×6 = 2 dải 600×1800 giống hệt nhau (in xong cắt ở x = 600). Không QR; app in chữ thương hiệu nhỏ ở góc.
Chạy: python -I scripts/make-frame-wd2-truelove.py
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import save_entry, slot32

SRCDIR = r'C:\YoungBooth-Frames\frame-src\wedding2'
DIR = r'C:\YoungBooth-Frames\flows\wedding2'
SW, SH = 600, 1800
SERIF = '"Noto Serif", Georgia, serif'

FRAMES = [
    dict(n=3, id='WD2-C-truelove-do-tuoi', file='truelove-do-tuoi', name='TrueLove – Đỏ Tươi',
         bg=(166, 4, 25), wins=[(45, 74, 521, 464), (45, 494, 521, 885), (45, 915, 521, 1304)],
         cut=[None, None, None],                       # bỏ hàng giữa ô
         ins=dict(top=44, gaps=44, text=44, bottom=None),   # None = phần còn lại
         text_y=1380,                                   # khối chữ bắt đầu (chèn hàng trước y này)
         erase=[(10, 1395, 582, 1468), (165, 1528, 405, 1572)],
         ink='#ffffff',
         texts=[dict(id='names', base=1452, size=50, ff=SERIF, weight='400', fit=560, ls=0),
                dict(id='date', base=1567, size=42, ff=SERIF, weight='400', fit=260, ls=0)]),
    dict(n=4, id='WD2-C-truelove-ruy-bang', file='truelove-ruy-bang', name='TrueLove – Ruy Băng Đỏ',
         bg=(251, 247, 238), wins=[(57, 53, 532, 442), (61, 486, 535, 873), (61, 918, 535, 1306)],
         cut=[300, None, 935],                          # ô 1: dưới ruy băng trái (≤ 290) · ô 3: trên ruy băng phải (≥ 1070)
         ins=dict(top=0, gaps=55, text=55, bottom=None),
         text_y=1385,                                   # sau ruy băng dưới (≤ 1369), trước tên (1410)
         erase=[(40, 1404, 560, 1466), (195, 1503, 395, 1540)],
         ink='#a6143f',
         texts=[dict(id='names', base=1451, size=41, ff=SERIF, weight='400', fit=520, ls=3),
                dict(id='date', base=1534, size=35, ff=SERIF, weight='400', fit=220, ls=1)]),
    dict(n=5, id='WD2-C-truelove-buom', file='truelove-buom', name='TrueLove – Bướm Trắng',
         bg=(99, 13, 16), wins=[(44, 227, 546, 562), (44, 652, 546, 987), (44, 1077, 546, 1412)],
         cut=None, erase=[(60, 70, 535, 165), (195, 1652, 400, 1700)],
         butterfly=(0, 160, 120, 290),                  # vùng bướm trái đè góc ô 1 (x0, y0, x1, y1)
         ink='#fdf7f1',
         texts=[dict(id='names', base=138, size=80, ff='"Great Vibes", "YB Script", cursive', weight='400', fit=470, ls=0),
                dict(id='date', base=1690, size=50, ff='"Cormorant Garamond", "YB Serif", Georgia, serif', weight='500', fit=220, ls=1)]),
]
FRAMES[2]['texts'][1]['weight'] = '400'


def flatten_bg(a, bg, tol=40):
    """Nền JPG lốm đốm → đúng 1 màu (chỉ điểm gần màu nền; nét chữ / hoạ tiết giữ nguyên)."""
    near = np.abs(a.astype(int) - bg).sum(2) < tol
    a[near] = bg
    return a


def build(F):
    src = np.asarray(Image.open(os.path.join(SRCDIR, 'truelove-%d-goc.jpg' % F['n'])).convert('RGB')).copy()
    H0, W0 = src.shape[:2]
    bg = np.array(F['bg'], np.uint8)
    keep = np.zeros((H0, W0), bool)                    # điểm ảnh luôn đục trong lòng ô (bướm)
    if F.get('butterfly'):
        x0, y0, x1, y1 = F['butterfly']
        reg = src[y0:y1, x0:x1].astype(int)
        wx0, wy0, wx1, wy1 = F['wins'][0]
        inwin = np.zeros(reg.shape[:2], bool)
        inwin[max(0, wy0 - y0):wy1 - y0 + 1, max(0, wx0 - x0):wx1 - x0 + 1] = True
        cream = src[400, 300].astype(int)
        ring = ndi.binary_dilation(inwin, iterations=4) & ~inwin        # mép ngoài ô (dải chuyển kem → đỏ của JPG)
        light = (np.abs(reg - F['bg']).sum(2) > 120) & ~inwin & ~ring    # bướm trắng trên nền đỏ
        light = ndi.binary_opening(light, iterations=1)
        # cột / hàng của mép ô có bướm đè: phần bướm ngoài ô chạm vòng mép → nối qua mép
        light |= ndi.binary_dilation(light, iterations=5) & ring & (np.abs(reg - F['bg']).sum(2) > 120)
        core = ndi.binary_erosion(inwin, iterations=4)                  # bỏ mép ô (dải chuyển đỏ → kem của JPG)
        dark = (np.abs(reg - cream).sum(2) > 90) & core                 # nét bướm trong lòng ô
        # mép ô: nối nét bướm trong ô với phần bướm ngoài ô (chỉ ở cột / hàng có bướm ngoài ô kề sát)
        bridge = ndi.binary_dilation(light, iterations=5) & inwin & ~core
        shape = ndi.binary_fill_holes(ndi.binary_closing(light | dark | bridge, iterations=4))
        shape = ndi.binary_dilation(shape, iterations=1)
        keep[y0:y1, x0:x1] = shape & inwin
    for bx0, by0, bx1, by1 in F['erase']:
        src[by0:by1, bx0:bx1] = bg
    src = flatten_bg(src, bg)
    win_mask = np.zeros((H0, W0), bool)
    for wx0, wy0, wx1, wy1 in F['wins']:
        win_mask[wy0 - 2:wy1 + 3, wx0 - 2:wx1 + 3] = True
    win_mask &= ~keep
    src[win_mask] = bg                                  # lòng ô (sẽ đục trong suốt) → màu nền, khỏi viền màu ô cũ

    # ---- dựng lại theo chiều dọc: bỏ hàng giữa ô, chèn hàng nền trơn ----
    rows, wins_new = [], []                             # rows: list chỉ số hàng nguồn (−1 = hàng nền chèn)
    if F.get('cut'):
        need = []
        for (wx0, wy0, wx1, wy1), c in zip(F['wins'], F['cut']):
            h = wy1 - wy0 + 1
            nh = round((wx1 - wx0 + 1) / 1.5)
            r0 = c if c is not None else wy0 + (h - (h - nh)) // 2
            need.append((r0, r0 + (h - nh)))            # [r0, r1) bỏ
        freed = sum(b - a for a, b in need)
        ins = F['ins']
        add_top, add_gap, add_text = ins['top'], ins['gaps'], ins['text']
        add_bottom = freed - add_top - 2 * add_gap - add_text
        assert add_bottom >= 0, add_bottom
        drop = np.zeros(H0, bool)
        for a, b in need:
            drop[a:b] = True
        gap_at = [(F['wins'][0][3] + F['wins'][1][1]) // 2, (F['wins'][1][3] + F['wins'][2][1]) // 2]
        rows += [-1] * add_top
        for y in range(H0):
            if y in gap_at:
                rows += [-1] * add_gap
            if y == F['text_y']:
                rows += [-1] * add_text
            if not drop[y]:
                rows.append(y)
        rows += [-1] * add_bottom
    else:
        rows = list(range(H0))
    assert len(rows) == H0, (len(rows), H0)
    idx = np.array(rows)
    out = np.where((idx >= 0)[:, None, None], src[np.clip(idx, 0, None)], bg)
    alpha_keep = np.where((idx >= 0)[:, None], keep[np.clip(idx, 0, None)], False)
    ymap = {y: i for i, y in enumerate(rows) if y >= 0}   # hàng nguồn → hàng mới
    for wx0, wy0, wx1, wy1 in F['wins']:
        top = ymap[wy0]
        h = round((wx1 - wx0 + 1) / 1.5) if F.get('cut') else (wy1 - wy0 + 1)
        wins_new.append((wx0, top, wx1, top + h - 1))

    # ---- thu/phóng đều ra 600×1800, đục ô 3:2 ----
    strip = Image.fromarray(out.astype(np.uint8)).resize((SW, SH), Image.LANCZOS).convert('RGBA')
    kmask = Image.fromarray((alpha_keep * 255).astype(np.uint8)).resize((SW, SH), Image.LANCZOS)
    sx, sy = SW / W0, SH / H0
    slots = []
    for wx0, wy0, wx1, wy1 in wins_new:
        X0, Y0 = wx0 * sx, wy0 * sy
        sl = slot32(X0, Y0, (wx1 + 1) * sx - X0, (wy1 + 1) * sy - Y0)
        sl['radius'] = 0
        slots.append(sl)
    a = np.asarray(strip).copy()
    k = np.asarray(kmask) > 127
    for sl in slots:
        sub = a[sl['y']:sl['y'] + sl['h'], sl['x']:sl['x'] + sl['w'], 3]
        sub[~k[sl['y']:sl['y'] + sl['h'], sl['x']:sl['x'] + sl['w']]] = 0
    strip = Image.fromarray(a, 'RGBA')
    sheet = Image.new('RGBA', (1200, 1800))
    sheet.paste(strip, (0, 0))
    sheet.paste(strip, (600, 0))
    sheet.save(os.path.join(DIR, F['file'] + '.png'))

    # tọa độ chữ: chân chữ mẫu → hàng mới
    def newy(y):
        y2 = min(ymap, key=lambda v: abs(v - y))
        return round((ymap[y2] + (y - y2)) * sy)
    texts = []
    for t in F['texts']:
        d = dict(id=t['id'], label='Tên cô dâu & chú rể' if t['id'] == 'names' else 'Ngày cưới',
                 value='Cô Dâu & Chú Rể' if t['id'] == 'names' else '01.01.2027',
                 xs=[300, 900], y=newy(t['base']), size=t['size'], ff=t['ff'], weight=t['weight'],
                 color=F['ink'], align='center', ls=t['ls'], fit=t['fit'])
        if t['id'] == 'date':
            d['dateFmt'] = 'dd.mm.yyyy'
        texts.append(d)
    entry = {
        'id': F['id'], 'name': F['name'], 'mode': 'C', 'photos': 3,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots + [dict(s, x=s['x'] + 600) for s in slots],
        'background': '#%02x%02x%02x' % F['bg'], 'overlay': F['file'] + '.png', 'thumb': F['file'] + '-thumb.png',
        'qr': False, 'brand': {'x': 1150, 'y': 1788, 'size': 14,
                               'color': '#8a7f78' if sum(F['bg']) > 500 else '#e9d9d2'},
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry)
    print(F['id'], 'slots', slots, [round(s['w'] / s['h'], 3) for s in slots], file=sys.stderr)


if __name__ == '__main__':
    only = sys.argv[1:]
    for F in FRAMES:
        if not only or str(F['n']) in only:
            build(F)
