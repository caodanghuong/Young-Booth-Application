# -*- coding: utf-8 -*-
"""Khung Wedding · TrueLove (C) "Nơ Đỏ – Cô Dâu Chú Rể" — GHÉP từ ảnh mẫu chủ app (07/12/2026, 743×2117, RGB).

Chỉ cắt / ghép pixel gốc (frame_ghep.py, luật frame-rule-use-owner-art-as-is + wedding-frame-rules):
  - Nơ + dải ruy-băng góc trái, nét lượn dưới tên, 2 trái tim, cô dâu chú rể + thảm hoa hồng: GIỮ NGUYÊN pixel.
  - Nơ đè góc ô 1 và tóc chú rể đè góc ô 3 như mẫu: tách khỏi nền đỏ rượu của ô (giữ đục), phần còn lại của ô → trong suốt.
  - Ô mẫu 581×~500 (gần vuông) → bỏ bớt hàng GIỮA mỗi ô cho lòng ô đúng 3:2 (luật in toàn bộ khung chụp).
    Ô 1 cắt ở đoạn dưới đuôi ruy-băng (y > 440) để không đụng ruy-băng.
  - Ô thấp đi → tờ dư chiều cao: chèn hàng nền trắng trơn ở đỉnh, 2 khe giữa các ô và đáy (không qua hoạ tiết).
  - Xoá "NGỌC NGA & TIẾN HƯNG" + "25 . 11 . 2026" (nền trắng) → app vẽ tên / ngày CHUNG của luồng Wedding
    (weddingTexts: name1 · conn · name2 · date, chữ HOA như mẫu, dateFmt 'dd . mm . yyyy').
Tờ 4×6 = 2 dải 600×1800 giống hệt nhau (cắt ở x = 600; mẫu rộng 743 → thu đều 0.8075, lề giữ như mẫu).
Không QR; app in 1 chữ thương hiệu nhỏ ở góc phải dưới tờ.
Chạy: python scripts/make-frame-wd-truelove-no-do.py   (đầu vào: flows/wedding/src/truelove-no-do-goc.png)
"""
import json
import os
import shutil
import subprocess
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
from frame_ghep import save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'truelove-no-do-goc.png')
ID, FILE, NAME = 'WD-C-truelove-no-do', 'truelove-no-do', 'TrueLove – Nơ Đỏ Cô Dâu Chú Rể'
INK = '#5c0a1c'                              # đỏ rượu của chữ mẫu
WIN_C = np.array([95, 2.5, 18.4])            # màu lòng ô mẫu (đỏ rượu phẳng, lệch ≤ 4)
WX0, WX1 = 82, 663                           # mép trái / phải ô (gồm 1 px mép răng cưa)
CUT = [(455, 0), (None, 1), (None, 2)]       # ô 1: bỏ hàng từ y=455 (dưới đuôi ruy-băng); ô 2, 3: bỏ giữa ô
NAME_BOX = (58, 1700, 492, 1920)             # "NGỌC NGA" · "&" · "TIẾN HƯNG" (nét lượn dưới tên giữ nguyên)
DATE_BOX = (414, 40, 672, 88)                # "25 . 11 . 2026"
SW = 600                                     # bề rộng dải
TOP, GAP = 125, 90                # hàng trắng chèn thêm (px mẫu): đỉnh · mỗi khe giữa 2 ô · đáy


def window_runs(a):
    win = (np.abs(a - WIN_C).max(2) < 12)
    col = win[:, 370]
    runs, y = [], 0
    while y < len(col):
        if col[y]:
            y0 = y
            while y < len(col) and col[y]:
                y += 1
            if y - y0 > 200:
                runs.append((y0, y))
        y += 1
    return runs


def erase_texts(a):
    """Tên + ngày mẫu nằm trên nền trắng → tô trắng như nền. Nét lượn dưới "NGỌC NGA" (mảnh liền dài) giữ nguyên."""
    ink = a.min(2) < 236
    m = np.zeros(ink.shape, bool)
    x0, y0, x1, y1 = NAME_BOX
    lab, _ = ndi.label(ink[y0:y1, x0:x1])
    keep = np.zeros_like(lab, bool)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        if sl[1].stop - sl[1].start > 150:          # nét lượn (rộng ~225 px) — chữ cái nào cũng hẹp hơn nhiều
            keep |= lab == i
    m[y0:y1, x0:x1] = ~keep                                  # hộp chữ toàn nền trắng phẳng → tô trắng cả hộp (sạch quầng mờ)
    x0, y0, x1, y1 = DATE_BOX
    m[y0:y1, x0:x1] = True
    keep_full = np.zeros_like(m)
    keep_full[NAME_BOX[1]:NAME_BOX[3], NAME_BOX[0]:NAME_BOX[2]] = keep
    m &= ~ndi.binary_dilation(keep_full, iterations=3)
    out = a.copy()
    out[m] = 254
    return out, keep_full


def build():
    rgb = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
    runs = window_runs(rgb)
    assert len(runs) == 3, runs
    W = WX1 - WX0
    need = round((W - 2) / 1.5)                     # lòng ô (bỏ 2 px mép) đúng 3:2
    rgb, _ = erase_texts(rgb)

    # ---- alpha: lòng ô trong suốt, trừ hoạ tiết đè lên ô (nơ ô 1, tóc chú rể ô 3) ----
    H = rgb.shape[0]
    alpha = np.ones(rgb.shape[:2], np.float32)
    inwin = np.zeros(rgb.shape[:2], bool)
    for t, b in runs:
        inwin[t - 1:b + 1, WX0:WX1] = True                    # gồm hàng / cột mép răng cưa
    dist = np.abs(rgb - WIN_C).max(2)
    # lõi hoạ tiết (nơ, đầu chú rể): mảng lớn khác hẳn màu ô → đục, lấp lỗ (tóc tối, bóng nếp nơ)
    # ô 1 (đầu nơ mờ dần): ngưỡng cao + tách màu · ô 3 (tóc chú rể tối, sát màu ô): ngưỡng thấp, đục hẳn
    low = np.zeros_like(inwin)
    low[runs[2][0] - 1:runs[2][1] + 1, WX0:WX1] = True
    core = inwin & (dist > np.where(low, 22, 45))
    core = ndi.binary_opening(core, iterations=1)
    lab, n = ndi.label(core)
    sizes = ndi.sum(core, lab, range(1, n + 1))
    core = np.isin(lab, 1 + np.nonzero(sizes > 200)[0])     # bỏ vệt mép ô
    core = ndi.binary_fill_holes(ndi.binary_closing(core, iterations=2))
    near = ndi.binary_dilation(core, iterations=12) & inwin
    # quanh lõi: tách màu hoạ tiết khỏi nền đỏ rượu (đầu nơ mờ dần vào ô như mẫu) — P = a·D + (1-a)·nền
    matte = np.clip((dist - 10) / 60, 0, 1) * near * ~low
    a_win = np.maximum(ndi.binary_erosion(core, iterations=1).astype(np.float32), matte)
    a_win = np.maximum(a_win, ndi.gaussian_filter(core.astype(np.float32), 0.6) * near)
    un = WIN_C + (rgb - WIN_C) / np.maximum(a_win, 1e-3)[..., None]
    sel = inwin & (a_win > 0.02) & (a_win < 1)
    rgb[sel] = un[sel].clip(0, 255)
    alpha[inwin] = a_win[inwin]
    deco = core
    # mép răng cưa ngoài lòng ô = pha trộn trắng + đỏ rượu → về trắng (không đụng tóc / nơ)
    ring = ndi.binary_dilation(inwin, iterations=2) & ~inwin & ~ndi.binary_dilation(deco, iterations=3)
    k = (254 - rgb[..., 1]) / 251.5
    on_line = (np.abs(rgb[..., 0] - (254 - 159 * k)) < 14) & (np.abs(rgb[..., 2] - (254 - 235.6 * k)) < 14)
    blend = ring & (rgb.min(2) < 252) & on_line
    rgb[blend] = 254
    rgba = np.dstack([rgb, alpha * 255]).clip(0, 255).astype(np.uint8)

    # ---- bỏ hàng giữa mỗi ô cho cao lòng ô = need ----
    keep = np.ones(H, bool)
    new_runs, removed = [], 0
    for (t, b), (y_cut, _) in zip(runs, CUT):
        n = (b - t) - need
        y = y_cut if y_cut is not None else (t + b) // 2 - n // 2
        assert t + 20 < y and y + n < b - 20
        keep[y:y + n] = False
        new_runs.append((t - removed, t - removed + need))
        removed += n
    rgba = rgba[keep]

    # ---- chèn hàng trắng trơn: đỉnh, 2 khe, đáy ----
    white = np.full((1, rgba.shape[1], 4), 254, np.uint8)
    white[..., 3] = 255
    rows = lambda k: np.repeat(white, k, 0)
    (t1, b1), (t2, b2), (t3, b3) = new_runs
    g1, g2 = (b1 + t2) // 2, (b2 + t3) // 2                   # giữa khe trắng
    target = round(1800 * rgba.shape[1] / SW)
    bot = target - (rgba.shape[0] + TOP + 2 * GAP)
    rgba = np.concatenate([rows(TOP), rgba[:g1], rows(GAP), rgba[g1:g2], rows(GAP), rgba[g2:], rows(bot)], 0)
    new_runs = [(t1 + TOP, b1 + TOP), (t2 + TOP + GAP, b2 + TOP + GAP), (t3 + TOP + 2 * GAP, b3 + TOP + 2 * GAP)]
    assert rgba.shape[0] == target, (rgba.shape, target)

    s = SW / rgba.shape[1]
    im = Image.fromarray(rgba, 'RGBA').convert('RGBa').resize((SW, 1800), Image.LANCZOS).convert('RGBA')
    sheet = Image.new('RGBA', (1200, 1800), (0, 0, 0, 0))
    sheet.alpha_composite(im, (0, 0))
    sheet.alpha_composite(im, (600, 0))
    sheet.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    R = round
    slot1 = []
    for t, b in new_runs:                                   # ô 3:2 nhỏ nhất phủ kín lòng ô (mép lấn ≤ 1 px)
        x, y, w, h = (WX0 + 1) * s, t * s, (W - 2) * s, need * s
        sw = int(np.ceil(max(w, h * 1.5) / 3)) * 3
        sh = sw * 2 // 3
        slot1.append(dict(x=R(x + (w - sw) / 2), y=R(y + (h - sh) / 2), w=sw, h=sh, radius=0))
    slots = slot1 + [dict(d, x=d['x'] + 600) for d in slot1]   # dải trái 1-2-3 rồi dải phải
    Yt = lambda yy: R((yy + TOP) * s)                          # y mẫu phía trên ô 1 → y in
    Yb = lambda yy: R((yy - removed + TOP + 2 * GAP) * s)      # y mẫu phía dưới ô 3 → y in
    xs = lambda xx: [R(xx * s), R(xx * s) + 600]
    serif = '"Cormorant Garamond", "Noto Serif", Georgia, serif'
    texts = [
        dict(id='name1', label='Tên thứ nhất', value='Ngọc Nga', upper=True, xs=xs(63), y=Yb(1752), size=R(64 * s),
             ff=serif, weight='600', color=INK, align='left', fit=R(425 * s)),
        dict(id='conn', label='Chữ nối', value='&', xs=xs(295), y=Yb(1836), size=R(64 * s), ff=serif, weight='600',
             color=INK, align='center'),
        dict(id='name2', label='Tên thứ hai', value='Tiến Hưng', upper=True, xs=xs(485), y=Yb(1916), size=R(64 * s),
             ff=serif, weight='600', color=INK, align='right', fit=R(440 * s)),
        dict(id='date', label='Ngày cưới', value='25 . 11 . 2026', dateFmt='dd . mm . yyyy', xs=xs(667), y=Yt(82),
             size=R(48 * s), ff='"Noto Serif", Georgia, serif', weight='700', color=INK, align='right',
             fit=R(250 * s)),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'C', 'photos': 3,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots,
        'background': '#ffffff', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'color': INK, 'size': 16},
        'texts': texts,
    }
    fj = os.path.join(DIR, 'frames.json')
    arr = json.load(open(fj, encoding='utf-8'))
    if not any(f['id'] == ID for f in arr):
        shutil.copy(fj, os.path.join(DIR, 'frames.backup-20261207-truoc-truelove-no-do.json'))
    first_c = next(f['id'] for f in arr if f['mode'] == 'C' and f['id'] != ID)
    save_entry(fj, entry, before=first_c)                     # đứng đầu → khung mặc định của TrueLove
    make_thumb(entry)
    print('runs', runs, 'need', need, 'removed', removed, 'bot', bot, 's', s, 'slots', slot1, file=sys.stderr)
    return entry


def make_thumb(entry, png=None, full=False):
    """Thumb 300×450 (full=False) hoặc bản xem trước 1200×1800 có nhãn ẢNH 1-3 (full=True)."""
    tpl = open(os.path.join(DIR, 'r-WD-B-rose-ln-thumb.html'), encoding='utf-8').read()
    i = tpl.index('const E=') + len('const E=')
    j = tpl.index(',thumb=true', i)
    html = tpl[:i] + json.dumps(entry, ensure_ascii=False) + tpl[j:]
    html = html.replace('const v=val(t);', 'let v=val(t);if(v&&t.upper)v=String(v).toLocaleUpperCase("vi");')  # chữ HOA như app
    TITLE = os.environ.get('YB_TITLE')
    if TITLE:
        html = html.replace('TITLE="Hoàng Long & Ngọc Nhi"', 'TITLE=' + json.dumps(TITLE, ensure_ascii=False))
    if full:
        html = html.replace(',thumb=true', ',thumb=false').replace('width:300px;height:450px', 'width:1200px;height:1800px')
    hp = os.path.join(DIR, 'r-' + entry['id'] + ('-full' if full else '-thumb') + '.html')
    open(hp, 'w', encoding='utf-8').write(html)
    edge = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
    png = png or os.path.join(DIR, entry['thumb'])
    subprocess.run([edge, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                    '--force-device-scale-factor=1', '--window-size=' + ('1200,1800' if full else '300,450'),
                    '--virtual-time-budget=4000', '--screenshot=' + png, 'file:///' + hp.replace('\\', '/')],
                   check=True, capture_output=True, timeout=60)
    if full:
        os.remove(hp)


if __name__ == '__main__':
    e = build()
    if len(sys.argv) > 1:                                    # đường dẫn PNG xem trước khổ thật (tuỳ chọn)
        make_thumb(e, sys.argv[1], full=True)
    print(json.dumps(e, ensure_ascii=False))
