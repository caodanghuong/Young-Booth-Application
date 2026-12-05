# -*- coding: utf-8 -*-
"""Khung Wedding · Happy (F, 4 ảnh, tờ NGANG 1800×1200) — GHÉP từ ảnh mẫu chủ app (29/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/happy-xanh-hoa-goc.png (1214×1295 RGB)
  nền xanh rêu phẳng, 4 ô trắng bo góc viền kem (2×2), 4 cụm hoa trắng + lá kem ở 4 góc,
  tên "Nhu Quynh  ◎◎  Quang Tho" (cặp nhẫn + 2 nhánh hoa ở giữa), dải dưới: logo studio khác + nhánh hoa + tim + đường kẻ.

Rule luồng Wedding (memory wedding-frame-rules):
  - Hoa lá, nhẫn, nhánh hoa, tim, đường kẻ, viền ô: giữ nguyên pixel.
  - Xoá 2 tên → app vẽ tên CHUNG của luồng Wedding (name1 / name2, cùng chỗ, chữ viết tay).
  - Xoá logo "Coonhcoom STUDIO" (thương hiệu khác, luồng Wedding chỉ in chữ YOUNG BOOTH nhỏ ở góc)
    → chỗ đó in ngày cưới CHUNG (dd . mm . yyyy) ngay trên đường kẻ + tim.
  - Ô mẫu 565×383 (hơi cao) → nhân 11 cột trơn giữa ô + 1 hàng trơn giữa ô → lòng ô 576×384 = đúng 3:2.
  - Tờ phải 3:2 ngang → bề ngang bù ở 2 lề nền xanh. Cụm hoa góc ôm sát viền ô (đè lên góc dưới ô) nên
    không có cột trơn chạy suốt: tách 4 cụm hoa góc (pixel gốc, theo độ lệch so với "nền + ô sạch"), nới nền 2 bên,
    dán 4 cụm lại SÁT MÉP TỜ như mẫu. Ô sạch (không bị hoa đè) dựng từ chính ô trên-trái (góc trên-trái lấy
    đối xứng từ góc trên-phải).
Chạy: python -I scripts/make-frame-wd-happy-xanh-hoa.py
"""
import json
import os
import subprocess
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'happy-xanh-hoa-goc.png')
FILE = 'happy-xanh-hoa'
ID, NAME = 'WD-F-happy-xanh-hoa', 'Happy – Xanh Rêu Hoa Trắng Nhẫn Cưới'
SCRIPT = '"Great Vibes", "YB Script", cursive'
SERIF = '"Noto Serif", Georgia, serif'
INK = '#fbf8e6'
OUT_W, OUT_H = 1800, 1200

# ---- toạ độ ảnh NGUỒN ----
WIN_X = [(22, 598), (615, 1191)]      # mép ngoài viền ô (cột), 2 cột
WIN_Y = [(229, 624), (649, 1044)]     # mép ngoài viền ô (hàng), 2 hàng
ROW_INS = [427, 847]                  # nhân 1 hàng trơn giữa mỗi hàng ô
COL_ADD = 11                          # nhân 11 cột trơn giữa mỗi ô
DROP = [                              # nét bỏ đi (theo tâm thành phần): 2 tên + logo studio khác
    (145, 50, 472, 205),              # "Nhu Quynh" (tim nhỏ x≈133 · nhánh hoa nhẫn từ x≈488 giữ)
    (768, 45, 1062, 172), (768, 172, 1046, 205),   # "Quang Tho" (tim nhỏ x≈1059, y≈183 giữ)
    (440, 1068, 772, 1193),           # "Coonhcoom" + máy ảnh + "STUDIO" + nét lượn (đường kẻ + tim y≈1203 giữ)
]
# vùng 4 cụm góc (theo tâm thành phần) → dán sát mép tờ
CLUSTER = {'L': lambda cx, cy: cx < 175 and cy < 300 or cx < 300 and cy > 880,
           'R': lambda cx, cy: cx > 1040 and cy < 300 or cx > 915 and cy > 880}
BOTTOM_KEEP = 45                      # lề nền dưới đường kẻ + tim (≈ lề trên tới tên)
# chữ (toạ độ nguồn, trước khi chèn hàng): tâm, đường chân chữ, cỡ, bề ngang tối đa
NAME1 = dict(cx=306, base=144, size=100, fit=320)
NAME2 = dict(cx=916, base=144, size=100, fit=320)
DATE = dict(cx=607, base=1160, size=42, fit=300, ls=4)


def main():
    src = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
    H0, W0 = src.shape[:2]
    bg = np.median(src[400:800, 3:15].reshape(-1, 3), 0)

    # 1) nhân 1 hàng trơn giữa mỗi hàng ô (cả bề ngang: lề + khe giữa ở các hàng này đều là nền trơn)
    rows = []
    for y in range(H0):
        rows.append(y)
        if y in ROW_INS:
            rows.append(y)
    a = src[rows]
    H1 = a.shape[0]
    Y1 = lambda y: y + sum(1 for yi in ROW_INS if y > yi)
    wy = [(Y1(y0), Y1(y1)) for y0, y1 in WIN_Y]
    ww, wh = WIN_X[0][1] - WIN_X[0][0] + 1, wy[0][1] - wy[0][0] + 1

    # 2) ô sạch: ô trên-trái, góc trên-trái thay bằng góc trên-phải lật ngang (cụm hoa góc có thể chạm)
    M = 4
    x0, y0 = WIN_X[0][0] - M, wy[0][0] - M
    win = a[y0:y0 + wh + 2 * M, x0:x0 + ww + 2 * M].copy()
    C = 40
    win[:C, :C] = win[:C, -C:][:, ::-1]

    win[:M], win[-M:], win[:, :M], win[:, -M:] = bg, bg, bg, bg

    # nền + ô sạch ở vị trí cũ → so độ lệch để tách mọi nét trang trí
    clean = np.empty_like(a)
    clean[:] = bg
    for (xa, _) in WIN_X:
        for (ya, _) in wy:
            clean[ya - M:ya - M + win.shape[0], xa - M:xa - M + win.shape[1]] = win
    in_win = np.zeros((H1, W0), bool)
    for (xa, xb) in WIN_X:
        for (ya, yb) in wy:
            in_win[ya - 2:yb + 3, xa - 2:xb + 3] = True
    # viền ô vẽ tay lệch ±2 px giữa các ô → trong vùng ô lấy độ lệch NHỎ NHẤT trên mọi dịch ±2 px của ô sạch
    dev = np.abs(a - clean).max(2)
    for sy in range(-2, 3):
        for sx in range(-2, 3):
            dev = np.where(in_win, np.minimum(dev, np.abs(a - np.roll(clean, (sy, sx), (0, 1))).max(2)), dev)
    deco = np.where(in_win, dev > 22, dev > 7)
    lab, n = ndi.label(ndi.binary_dilation(deco, iterations=2), structure=np.ones((3, 3)))
    groups = {'L': np.zeros((H1, W0), bool), 'R': np.zeros((H1, W0), bool), 'C': np.zeros((H1, W0), bool)}
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        m = lab[sl] == i
        if not (m & ~in_win[sl]).sum() > 30:          # mảnh nằm gọn trong viền ô = nhiễu viền, không phải hoa lá
            continue
        ys, xs = np.nonzero(m)
        cx, cy = xs.mean() + sl[1].start, ys.mean() + sl[0].start
        cy0 = cy - sum(1 for yi in ROW_INS if cy > Y1(yi))       # về toạ độ nguồn để so với DROP / CLUSTER
        if any(bx0 <= cx < bx1 and by0 <= cy0 < by1 for bx0, by0, bx1, by1 in DROP):
            continue
        g = 'L' if CLUSTER['L'](cx, cy0) else 'R' if CLUSTER['R'](cx, cy0) else 'C'
        if g == 'C' and (m & in_win[sl]).sum() > 0.5 * m.sum():   # mép viền ô lệch nhiều (không phải nét giữa tờ)
            continue
        groups[g][sl] |= m
    alpha = {}
    for g, m in groups.items():
        m = m & ~(in_win & ~ndi.binary_dilation(deco & in_win, iterations=1))   # trong ô: chỉ đúng nét hoa, không quầng
        al = ndi.gaussian_filter(ndi.binary_dilation(m, iterations=1).astype(np.float32), 1.0)
        alpha[g] = np.clip(al * 1.5, 0, 1)

    # 3) tờ mới (toạ độ nguồn-sau-chèn-hàng): cao = tới đường kẻ + tim + lề, rộng = 1.5 × cao
    content_bottom = np.nonzero((groups['C'] | groups['L'] | groups['R']).any(1))[0].max()
    H = content_bottom + 1 + BOTTOM_KEEP
    W = round(H * 1.5)
    out = np.empty((H, W, 3), np.float32)
    out[:] = bg
    gap = WIN_X[1][0] - WIN_X[0][1] - 1                  # khe giữa 2 cột ô
    nww = ww + COL_ADD
    grid_w = 2 * nww + gap
    gx0 = (W - grid_w) // 2                               # mép ngoài trái của ô trái (tờ mới)
    src_cx = (WIN_X[0][1] + WIN_X[1][0]) / 2              # tâm khe giữa ở ảnh nguồn = trục giữa tên / nhẫn / ngày
    dxC = round(gx0 + nww + gap / 2 - src_cx)

    def paste(g, dx):
        al = alpha[g][:H]
        xs0, xs1 = max(0, -dx), min(W0, W - dx)
        sub = (slice(0, al.shape[0]), slice(xs0 + dx, xs1 + dx))
        A = al[:, xs0:xs1, None]
        out[sub] = out[sub] * (1 - A) + a[:al.shape[0], xs0:xs1] * A

    # ô sạch, nới 11 cột giữa ô
    mid = M + ww // 2
    winw = np.concatenate([win[:, :mid], np.repeat(win[:, mid:mid + 1], COL_ADD, 1), win[:, mid:]], 1)
    slots_src = []
    for k in range(2):
        nx = gx0 + k * (nww + gap)
        for (ya, yb) in wy:
            out[ya - M:ya - M + winw.shape[0], nx - M:nx - M + winw.shape[1]] = winw
            slots_src.append((nx, ya))
    paste('C', dxC)
    paste('L', 0)
    paste('R', W - W0)
    out = out.clip(0, 255)

    # 4) lòng ô → trong suốt
    hole = np.zeros((H, W), bool)
    lum = out.mean(2)
    for nx, ya in slots_src:
        r = (slice(ya, ya + wh), slice(nx, nx + nww))
        lab2, _ = ndi.label(lum[r] >= 240)
        cyy, cxx = wh // 2, nww // 2
        hole[r] |= ndi.binary_fill_holes(lab2 == lab2[cyy, cxx])
    near = ndi.binary_dilation(hole, iterations=1) & ~hole
    edge = np.median(out[wy[0][0] + 60, gx0 + 1:gx0 + 4].reshape(-1, 3), 0)   # sắc viền kem ngay ngoài lòng ô
    al = np.clip((253 - lum) / max(1, 253 - edge.mean()), 0, 1)
    A = np.full((H, W), 255, np.float32)
    A[hole] = 0
    A[near] = 255 * np.maximum(al[near], 0.5)
    full = np.dstack([out, A]).clip(0, 255).astype(np.uint8)
    s = OUT_W / W
    im = Image.fromarray(full, 'RGBA').convert('RGBa').resize((OUT_W, OUT_H), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    # 5) ô 3:2 (nhỏ nhất phủ kín lòng ô) + chữ
    R = round
    slots = []
    for nx, ya in slots_src:
        ys, xs = np.nonzero(hole[ya:ya + wh, nx:nx + nww])
        x, y = (nx + xs.min()) * s, (ya + ys.min()) * s
        w, hh = (xs.max() - xs.min() + 1) * s, (ys.max() - ys.min() + 1) * s
        sw = int(np.ceil(max(w, hh * 1.5) / 3)) * 3
        sh = sw * 2 // 3
        slots.append(dict(x=R(x + (w - sw) / 2), y=R(y + (hh - sh) / 2), w=sw, h=sh, radius=R(5 * s)))
    slots = sorted(slots, key=lambda d: (d['y'], d['x']))     # trái→phải, trên→dưới
    X = lambda x: (x + dxC) * s
    Yt = lambda y: Y1(y) * s
    name = lambda tid, label, val, P: dict(id=tid, label=label, value=val, x=R(X(P['cx'])), y=R(Yt(P['base'])),
                                           size=R(P['size'] * s), ff=SCRIPT, color=INK, align='center', fit=R(P['fit'] * s))
    texts = [
        name('name1', 'Tên cô dâu', 'Cô Dâu', NAME1),
        name('name2', 'Tên chú rể', 'Chú Rể', NAME2),
        dict(id='date', label='Ngày cưới', value='', dateFmt='dd . mm . yyyy', x=R(X(DATE['cx'])), y=R(Yt(DATE['base'])),
             size=R(DATE['size'] * s), ff=SERIF, weight='500', color=INK, align='center', ls=R(DATE['ls'] * s),
             fit=R(DATE['fit'] * s)),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'F', 'photos': 4,
        'canvas': {'w': OUT_W, 'h': OUT_H}, 'slots': slots,
        'background': '#%02x%02x%02x' % tuple(int(v) for v in bg), 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': OUT_W - 30, 'y': OUT_H - 14, 'size': 15, 'color': INK},
        'texts': texts,
    }
    path = os.path.join(DIR, 'frames.json')
    first_f = next(f['id'] for f in json.load(open(path, encoding='utf-8')) if f['mode'] == 'F' and f['id'] != ID)
    save_entry(path, entry, before=first_f)       # đứng đầu → khung mặc định của Happy
    make_thumb(entry)
    print(ID, 'sheet', W, 'x', H, 'scale', round(s, 4), 'grid x0', gx0, 'slots', slots, file=sys.stderr)


def make_thumb(entry):
    tpl = open(os.path.join(DIR, 'r-WD-B-rose-ln-thumb.html'), encoding='utf-8').read()
    tpl = (tpl.replace('width:300px;height:450px', 'width:450px;height:300px')
              .replace('width=1200 height=1800', 'width=1800 height=1200')
              .replace('fillRect(0,0,1200,1800)', 'fillRect(0,0,1800,1200)'))
    i = tpl.index('const E=') + len('const E=')
    j = tpl.index(',thumb=true', i)
    html = tpl[:i] + json.dumps(entry, ensure_ascii=False) + tpl[j:]
    hp = os.path.join(DIR, 'r-' + entry['id'] + '-thumb.html')
    open(hp, 'w', encoding='utf-8').write(html)
    edge = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
    png = os.path.join(DIR, entry['thumb'])
    subprocess.run([edge, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                    '--force-device-scale-factor=1', '--window-size=450,300', '--virtual-time-budget=4000',
                    '--screenshot=' + png, 'file:///' + hp.replace('\\', '/')], check=True, capture_output=True, timeout=60)


if __name__ == '__main__':
    main()
