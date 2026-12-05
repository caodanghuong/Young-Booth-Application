# -*- coding: utf-8 -*-
"""Khung Wedding · Happy (F, 4 ảnh, tờ NGANG 1800×1200) — GHÉP từ ảnh mẫu chủ app (29/11/2026), không vẽ lại:
  nguồn: C:/YoungBooth-Frames/flows/wedding/src/happy-velvet-goc.png (1536×1024 RGB, đã đúng 3:2)
  nền kem chấm bi xanh + sọc ngang xanh 2 bên + dải lượn sóng xanh dưới, bảng nâu 4 ô trắng bo góc,
  băng rôn xanh "Velvet Memories", thẻ treo xanh trống (góc trên trái), 2 sao nâu, huy hiệu "Good Vibes Only", tim.

Rule luồng Wedding (memory wedding-frame-rules):
  - Sticker, tim, chấm bi, sọc, băng rôn, thẻ treo, bảng nâu: giữ nguyên pixel.
  - Mẫu không có tên / ngày → tên cô dâu & chú rể CHUNG (ô 'names') thay chữ "Velvet Memories" trên băng rôn
    (giữ 2 tim), ngày cưới CHUNG viết trên thẻ treo trống (nghiêng theo thẻ).
  - Ô mẫu 646×358 (trên) / 646×377 (dưới) quá dẹt → bỏ 109 cột trắng trong mỗi ô (chỗ không có băng rôn / thẻ)
    + bỏ 19 hàng trắng giữa 2 ô dưới → lòng ô 537×358 = 3:2. Tờ giữ nguyên 3:2: bảng hẹp lại, nền 2 bên nới ra
    (sọc ngang: lấy đúng hàng sọc ở lề trái; vùng kem: kem + chấm bi chép từ chấm bi có sẵn).
  - Sticker ôm góc bảng đi theo góc: sao trên phải (+ nét nhấn), sao dưới trái (+ tim), huy hiệu (+ tim) dời
    ±109 cột (dưới: lên 19 hàng). Thẻ treo vẫn phủ góc trên trái → đứng yên.
Chạy: python -I scripts/make-frame-wd-happy-velvet.py
"""
import json
import os
import subprocess
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import inpaint, save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SRC = os.path.join(DIR, 'src', 'happy-velvet-goc.png')
FILE = 'happy-velvet'
ID, NAME = 'WD-F-happy-velvet', 'Happy – Velvet Xanh Nâu'
INK = '#5b3a2a'
OUT_W, OUT_H = 1800, 1200

BOARD_X = (90, 1447)            # bảng nâu (x 94–1442) + 4 px nền mỗi bên: cột [x0, x1)
R0, R1 = 118, 934               # hàng của dải bảng (gồm vài px nền quanh bảng)
CUT1 = (310, 419)               # 109 cột trắng bỏ trong ô trái (giữa thẻ treo x ≤ 308 và băng rôn x ≥ 424)
CUT2 = (1140, 1249)             # 109 cột trắng bỏ trong ô phải (băng rôn x ≤ 1125 · sao x ≥ 1380)
DX = CUT1[1] - CUT1[0]
ROWS_CUT = (706, 725)           # 19 hàng trắng giữa 2 ô dưới
DY = ROWS_CUT[1] - ROWS_CUT[0]
CREAM = np.array([255, 250, 241], np.float32)
STRIPE_Y0 = 440                 # trên hàng này lề là kem; từ đây xuống là sọc (theo cột x 3–10 lề trái)
SCALLOP_Y0 = 935
SCALLOP_P = 144                 # chu kỳ lượn sóng
# sticker: (hộp tìm, dx, dy, kiểu lõi, bề dày viền trắng) — mặt nạ = lõi màu + viền trắng đều quanh lõi
#   (viền trắng trên sọc trắng không tách được theo màu → lấy theo bề dày; không lấy nền quanh sticker vì dời
#    19 hàng thì sọc lệch pha)
STICKERS = {
    'tag': ((12, 30, 312, 236), 0, 0, 'blue', 3),
    'star_tr': ((1372, 14, 1530, 172), -DX, 0, 'dark', 8),
    'spark_tr': ((1462, 160, 1530, 224), -DX, 0, 'dark', 2),
    'star_bl': ((8, 790, 160, 952), DX, -DY, 'dark', 7),
    'heart_bl': ((140, 852, 212, 926), DX, -DY, 'blue', 7),
    'badge': ((1324, 764, 1536, 982), -DX, -DY, 'ring', 7),
    'heart_br': ((1452, 712, 1532, 786), -DX, -DY, 'blue', 6),
}
VELVET = (515, 45, 1015, 135)   # chữ "Velvet Memories" (2 tim x≈475–505 / 1035–1070 giữ)
DOT_SRC = (12, 224, 32, 246)    # 1 chấm bi có sẵn (lề trái) → chép vào dải nền mới
DOTS_L = [(150, 205), (120, 330), (178, 395)]
DOTS_R = [(1352, 250), (1405, 300), (1370, 420)]


def predict_bg(a):
    """Nền không sticker: kem (trên) / sọc theo hàng (giữa) / lượn sóng chép theo chu kỳ (dưới)."""
    H, W = a.shape[:2]
    P = np.empty_like(a)
    P[:STRIPE_Y0] = CREAM
    prof = np.median(a[STRIPE_Y0:SCALLOP_Y0, 3:11], 1)
    P[STRIPE_Y0:SCALLOP_Y0] = prof[:, None, :]
    # lượn sóng: vùng x 300–1300 sạch → mọi cột lấy cột cùng pha trong vùng đó
    for x in range(W):
        xs = x
        while xs < 300:
            xs += SCALLOP_P
        while xs >= 1300:
            xs -= SCALLOP_P
        P[SCALLOP_Y0:, x] = a[SCALLOP_Y0:, xs]
    return P


def sticker_mask(a, P, box, kind, ring):
    x0, y0, x1, y1 = box
    sub = a[y0:y1, x0:x1]
    if kind == 'dark':                                    # sao nâu / nét nhấn nâu
        core = sub.mean(2) < 175
    elif kind == 'blue':                                  # thẻ treo / tim xanh (sọc xanh nhạt hơn: b-r ≈ 85 vs tim ≈ 110)
        core = (sub[..., 2] - sub[..., 0] > 30) & (np.abs(sub - P[y0:y1, x0:x1]).max(2) > 20)
    else:                                                 # huy hiệu: vòng vàng → hình tròn (tâm, bán kính theo vòng vàng)
        gold = (sub[..., 0] > 150) & (sub[..., 0] - sub[..., 2] > 45) & (sub[..., 1] > 110)
        gy, gx = np.nonzero(gold)
        cy, cx = (gy.min() + gy.max()) / 2, (gx.min() + gx.max()) / 2
        rr = max(gy.max() - gy.min(), gx.max() - gx.min()) / 2
        yy, xx = np.mgrid[0:sub.shape[0], 0:sub.shape[1]]
        core = np.hypot(yy - cy, xx - cx) <= rr
    core = ndi.binary_closing(core, iterations=2)
    core = ndi.binary_fill_holes(core)
    lab, n = ndi.label(core)
    if n:
        sizes = ndi.sum(core, lab, range(1, n + 1))
        core = np.isin(lab, 1 + np.where(sizes >= (0.02 if kind == 'dark' else 0.3) * sizes.max())[0])
        if kind != 'dark':
            core = ndi.binary_fill_holes(ndi.binary_closing(core, iterations=6))
    m = np.zeros(a.shape[:2], bool)
    m[y0:y1, x0:x1] = ndi.binary_dilation(core, iterations=ring)
    if kind == 'blue':                                    # không lấy khung bảng nâu sát mép thẻ / tim
        m &= np.abs(a - [122, 83, 63]).max(2) >= 45
    return m


def main():
    a = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
    H, W = a.shape[:2]
    P = predict_bg(a)

    # 0) xoá chữ "Velvet Memories" trên băng rôn
    x0, y0, x1, y1 = VELVET
    lum = a.mean(2)
    tm = np.zeros((H, W), bool)
    tm[y0:y1, x0:x1] = lum[y0:y1, x0:x1] < 200
    tm = ndi.binary_dilation(tm, iterations=3)
    known = np.zeros_like(tm)
    known[y0 - 8:y1 + 8, x0 - 8:x1 + 8] = True
    known &= ~tm & (a[..., 2] - a[..., 0] > 50)            # chỉ lấy màu xanh băng rôn
    a = inpaint(a, tm, known=known)
    sm = np.dstack([ndi.gaussian_filter(a[..., c], 2) for c in range(3)])
    tm2 = ndi.binary_dilation(tm, iterations=1)
    a[tm2] = sm[tm2]

    # 1) tách sticker
    masks = {k: sticker_mask(a, P, box, kind, ring) for k, (box, _, _, kind, ring) in STICKERS.items()}
    alpha = {k: np.clip(ndi.gaussian_filter(m.astype(np.float32), 1.0) * 1.3, 0, 1) for k, m in masks.items()}
    allm = np.zeros((H, W), bool)
    for m in masks.values():
        allm |= m

    # 2) nền sạch ngoài dải bảng: chỗ sticker cũ → nền dự đoán (trong cột bảng & dải bảng thì để nguyên, bước 3 lo)
    base = a.copy()
    board_band = np.zeros((H, W), bool)
    board_band[R0:R1, BOARD_X[0]:BOARD_X[1]] = True
    moved = np.zeros((H, W), bool)
    for k, (box, dx, dy, _, _) in STICKERS.items():
        if dx or dy:
            moved |= masks[k]
    clean = (ndi.binary_dilation(moved, iterations=9) | masks['tag']) & ~board_band   # + quầng trắng mờ quanh sticker
    base[clean] = P[clean]
    # dải lượn sóng (vẽ tay, chu kỳ không đều): mỗi vùng xoá chép từ chỗ cách ±n·144 px, tinh chỉnh δ ±14 px
    # cho khớp 24 cột lượn sóng sạch ngay cạnh vùng xoá
    ys0 = 930                                            # dưới thanh nâu đáy bảng (y ≤ 926)
    cols = np.nonzero(clean[ys0:].any(0))[0]
    if len(cols):
        groups_x = np.split(cols, np.nonzero(np.diff(cols) > 40)[0] + 1)   # gộp vùng cách nhau < 40 px
        for g in groups_x:
            ca, cb = g[0], g[-1] + 1
            if ca < 80:
                ca = 0                                    # sát mép tờ → chép tới mép, chỉ còn mối nối bên phải
            if cb > W - 80:
                cb = W
            ref = (cb, cb + 24) if ca < 24 else (ca - 24, ca)
            best = None
            for nper in (-3, -2, -1, 1, 2, 3):
                for d in range(-20, 21):
                    S = nper * SCALLOP_P + d
                    if not (300 <= ca + S and cb + S <= 1300):
                        continue
                    err = np.abs(a[ys0:, ref[0] + S:ref[1] + S] - a[ys0:, ref[0]:ref[1]]).mean()
                    if best is None or err < best[0]:
                        best = (err, S)
            S = best[1]
            # chép NGUYÊN dải chữ nhật (mọi hàng ≥ ys0 của các cột này) → chỉ còn 1 mối nối dọc đã khớp δ
            ylo = ys0 + np.nonzero(clean[ys0:, ca:cb].any(1))[0].min()
            base[ylo:, ca:cb] = a[ylo:, ca + S:cb + S]

    # 3) dải bảng: bỏ cột / hàng, nền 2 bên nới ra
    band = a[R0:R1].copy()
    # dưới thẻ treo (đứng yên) phần bảng sẽ dời → thay bằng bảng dự đoán (cột x 320 cho hàng < 176, đối xứng ô trái cho hàng ≥ 176)
    tagm = masks['tag'][R0:R1]
    pred = band.copy()
    for yy in range(R1 - R0):
        y = yy + R0
        if y >= 236:
            continue
        for x in range(BOARD_X[0], CUT1[0]):
            if y < 176:
                pred[yy, x] = CREAM if y < 125 else (a[300, x] if x < 113 else a[y, 320])
            else:
                pred[yy, x] = a[y, 871 - x]
    band[:236 - R0, :CUT1[0]] = pred[:236 - R0, :CUT1[0]]          # cả góc bảng dưới thẻ treo (thẻ phủ lại lên trên)
    newband = np.empty_like(band)
    for yy in range(R1 - R0):
        newband[yy] = P[yy + R0]
    left = band[:, BOARD_X[0]:CUT1[0]]
    mid = band[:, CUT1[1]:CUT2[0]]
    right = band[:, CUT2[1]:BOARD_X[1]]
    board = np.concatenate([left, mid, right], 1)
    bx0 = BOARD_X[0] + DX
    # hàng: bỏ ROWS_CUT trong cột bảng, phần dưới kéo lên, chỗ trống cuối = nền
    r0, r1 = ROWS_CUT[0] - R0, ROWS_CUT[1] - R0
    board = np.concatenate([board[:r0], board[r1:], np.array([P[R1 - DY + i, 600] for i in range(DY)])[:, None, :]
                            .repeat(board.shape[1], 1)], 0)
    newband[:, :BOARD_X[0]] = base[R0:R1, :BOARD_X[0]]
    newband[:, BOARD_X[1]:] = base[R0:R1, BOARD_X[1]:]
    newband[:, bx0:bx0 + board.shape[1]] = board
    # làm mềm 2 mép dải nền mới (kem / sọc dự đoán ↔ nền gốc): 10 cột trong dải pha dần về cột gốc sát mép
    xl, xr = BOARD_X
    for k in range(10):
        w = (k + 1) / 11
        newband[:, xl + k] = newband[:, xl + k] * w + newband[:, xl - 1] * (1 - w)
        newband[:, xr - 1 - k] = newband[:, xr - 1 - k] * w + newband[:, xr] * (1 - w)
    out = base.copy()
    out[R0:R1] = newband
    # chấm bi bị mép dải nền mới cắt đôi → xoá (vùng kem, sát 2 mép)
    for xb in (BOARD_X[0], BOARD_X[1] - 1):
        reg = out[R0:STRIPE_Y0, xb - 20:xb + 20]
        lab, n = ndi.label(np.abs(reg - CREAM).max(2) > 12)
        cut = set(np.unique(lab[:, 19:21])) - {0}
        for c in cut:
            mm = ndi.binary_dilation(lab == c, iterations=2)
            reg[mm] = CREAM
    # chấm bi cho dải nền mới
    dx0, dy0, dx1, dy1 = DOT_SRC
    dot = a[dy0:dy1, dx0:dx1]
    dotm = np.abs(dot - CREAM).max(2) > 12
    dotm = ndi.gaussian_filter(dotm.astype(np.float32), 0.7)[..., None]
    for cx, cy in DOTS_L + DOTS_R:
        sl = (slice(cy - (dy1 - dy0) // 2, cy - (dy1 - dy0) // 2 + dot.shape[0]),
              slice(cx - (dx1 - dx0) // 2, cx - (dx1 - dx0) // 2 + dot.shape[1]))
        out[sl] = out[sl] * (1 - dotm) + dot * dotm

    # 4) dán sticker (thẻ đứng yên, các sticker góc dời theo góc bảng)
    for k, (box, dx, dy, _, _) in STICKERS.items():
        A = alpha[k]
        ys, xs = np.nonzero(A > 0)
        yA, yB, xA, xB = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        Ak = A[yA:yB, xA:xB, None]
        tx0, ty0 = xA + dx, yA + dy
        tgt = out[ty0:ty0 + (yB - yA), tx0:tx0 + (xB - xA)]
        out[ty0:ty0 + (yB - yA), tx0:tx0 + (xB - xA)] = tgt * (1 - Ak) + a[yA:yB, xA:xB] * Ak
    out = out.clip(0, 255)

    # 5) lòng ô → trong suốt
    wins = [(222, 150, 758, 507), (777, 150, 1314, 507), (222, 527, 758, 884), (777, 527, 1314, 884)]
    lum = out.mean(2)
    hole = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in wins:
        lab, _ = ndi.label(lum[y0 - 4:y1 + 5, x0 - 4:x1 + 5] >= 240)
        cy, cx = (y1 - y0) // 2 + 4, (x1 - x0) // 2 + 4
        hole[y0 - 4:y1 + 5, x0 - 4:x1 + 5] |= ndi.binary_fill_holes(lab == lab[cy, cx])
    # viền trắng của băng rôn / sticker nằm trên lòng ô trắng → không đục (giữ nguyên hình sticker)
    protect = np.zeros((H, W), bool)
    bb = np.zeros((H, W), bool)
    bb[20:182, 410:1135] = True
    protect |= ndi.binary_dilation(ndi.binary_fill_holes(bb & (a[..., 2] - a[..., 0] > 40)), iterations=7)
    for k, (box, dx, dy, _, _) in STICKERS.items():
        protect |= np.roll(ndi.binary_dilation(masks[k], iterations=3), (dy, dx), (0, 1))
    hole &= ~protect
    near = ndi.binary_dilation(hole, iterations=1) & ~hole
    brown = np.array([122, 83, 63], np.float32)
    al = np.clip((250 - lum) / (250 - brown.mean()), 0, 1)
    A = np.full((H, W), 255, np.float32)
    A[hole] = 0
    A[near] = 255 * np.maximum(al[near], 0.4)
    full = np.dstack([out, A]).clip(0, 255).astype(np.uint8)
    s = OUT_W / W
    im = Image.fromarray(full, 'RGBA').convert('RGBa').resize((OUT_W, OUT_H), Image.LANCZOS).convert('RGBA')
    im.save(os.path.join(DIR, FILE + '.png'), optimize=True)

    # 6) ô + chữ
    R = round
    slots = []
    lab, n = ndi.label(hole)
    for sl in ndi.find_objects(lab):
        if (sl[0].stop - sl[0].start) < 200:
            continue
        x, y = sl[1].start * s, sl[0].start * s
        w, hh = (sl[1].stop - sl[1].start) * s, (sl[0].stop - sl[0].start) * s
        sw = int(np.ceil(max(w, hh * 1.5) / 3)) * 3
        sh = sw * 2 // 3
        slots.append(dict(x=R(x + (w - sw) / 2), y=R(y + (hh - sh) / 2), w=sw, h=sh, radius=R(34 * s)))
    slots.sort(key=lambda d: (d['y'] // 50, d['x']))
    texts = [
        dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', x=R(768 * s), y=R(112 * s), size=R(58 * s),
             ff='"Baloo 2", "Be Vietnam Pro", sans-serif', weight='700', color=INK, align='center', fit=R(500 * s)),
        dict(id='date', label='Ngày cưới', value='', dateFmt='dd . mm . yyyy', x=R(150 * s), y=R(147 * s), size=R(28 * s),
             ff='"Baloo 2", "Be Vietnam Pro", sans-serif', weight='600', color=INK, align='center', ls=R(1 * s),
             fit=R(200 * s), rotate=-15),
    ]
    entry = {
        'id': ID, 'name': NAME, 'mode': 'F', 'photos': 4,
        'canvas': {'w': OUT_W, 'h': OUT_H}, 'slots': slots,
        'background': '#fffaf1', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': False, 'brand': {'x': OUT_W - 30, 'y': OUT_H - 12, 'size': 15, 'color': '#ffffff'},
        'texts': texts,
    }
    path = os.path.join(DIR, 'frames.json')
    first_f = next(f['id'] for f in json.load(open(path, encoding='utf-8')) if f['mode'] == 'F' and f['id'] != ID)
    save_entry(path, entry, before=first_f)       # đứng đầu → khung mặc định của Happy
    make_thumb(entry)
    print(ID, 'slots', slots, file=sys.stderr)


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
