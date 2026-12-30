# -*- coding: utf-8 -*-
"""Wedding 2 · Happy (F, lưới 2×2, tờ DỌC 1200×1800): 2 khung "Welcome to our Wedding" — mẫu chủ app 30/12/2026.
Ảnh gốc (PNG 2400×3600, ô ảnh đã trong suốt): C:/YoungBooth-Frames/frame-src/wedding2/happy-{8,9}-goc.png
  8 = "Welcome Đỏ" (nền đỏ hạt, ruy băng trắng + 2 bồ câu + nơ, 2 tay móc chỉ đỏ)
  9 = "Welcome Linen" (nền vải linen, ruy băng đỏ, ô viền tem răng cưa, tiệc ký hoạ đỏ)
Chủ app: 2 khung này là khung DEMO của Happy → đứng đầu Happy (khung mặc định + ảnh mẫu thẻ kiểu chụp).

Quy tắc (memory wedding-frame-rules, frame-rule-use-owner-art-as-is, frame-rule-full-guide-photo):
  hoạ tiết giữ nguyên pixel, thu đều ½; ô ảnh đúng 3:2, không cắt ảnh; mẫu không có tên/ngày → tên + ngày CHUNG
  của luồng đặt vào chỗ trống, căn giữa tờ.
Ô mẫu cao hơn 3:2 nhiều (1103×899 · 1107×858):
  8: ô là lỗ chữ nhật trơn → hàng trên giữ mép TRÊN (ruy băng, nơ, bồ câu đè mép như mẫu), hàng dưới giữ mép DƯỚI
     (chữ "W" sát góc như mẫu); mỗi ô thấp lại đúng 3:2. Phần thừa thành dải nền đỏ giữa 2 hàng ảnh (nền dựng lại
     bằng mặt cong bậc thấp khớp màu nền quanh đó + hạt nhiễu như mẫu) → tên + ngày nằm ở dải này.
  9: ô viền tem răng cưa (chu kỳ ≈ 77 px) → bỏ 1 dải 154 hàng (= 2 chu kỳ, răng cưa 2 bên khớp) giữa mỗi hàng ô,
     chọn dải có đường nối ruy băng 2 bên khớp nhất; bù 308 hàng vải linen trống dưới hàng ô (trên chữ Welcome)
     → tên + ngày nằm ở dải linen này. Ô 3:2 theo chiều cao lỗ; mép trái/phải lỗ dư vài px → tô màu viền tem.
Chạy: python -I scripts/make-frame-wd2-happy-welcome.py [8|9]
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import save_entry, slot32

SRCDIR = r'C:\YoungBooth-Frames\frame-src\wedding2'
DIR = r'C:\YoungBooth-Frames\flows\wedding2'
CORM = '"Cormorant Garamond", "YB Serif", Georgia, serif'
BEFORE = 'WD2-F-happy-velvet'          # khung demo: đứng trước mọi khung Happy cũ


def load(n):
    return np.asarray(Image.open(os.path.join(SRCDIR, 'happy-%d-goc.png' % n)).convert('RGBA')).copy()


def holes(src, min_px=20000):
    lab, k = ndimage.label(src[:, :, 3] < 128)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if (lab[sl] == i).sum() >= min_px:
            out.append((sl[1].start, sl[0].start, sl[1].stop - 1, sl[0].stop - 1))   # x0 y0 x1 y1 (src)
    return sorted(out, key=lambda r: (r[1] // 200, r[0]))


def finish(src, opaque_rgb, slots):
    """Ngoài ô: đục hết (mẫu đè lên nền dựng). Trong ô: giữ đúng alpha mẫu (hoạ tiết đè mép ô vẫn đục).
    Thu ½ bằng RGBa (nhân alpha) + reduce(2) — không viền sáng quanh mép ô."""
    a = src[:, :, 3:4].astype(float) / 255
    comp = np.clip(src[:, :, :3] * a + opaque_rgb * (1 - a), 0, 255).astype(np.uint8)
    full = np.dstack([comp, np.full(comp.shape[:2], 255, np.uint8)])
    for s in slots:
        ys, xs = slice(2 * s['y'], 2 * (s['y'] + s['h'])), slice(2 * s['x'], 2 * (s['x'] + s['w']))
        full[ys, xs] = src[ys, xs]
    return np.asarray(Image.fromarray(full, 'RGBA').convert('RGBa').reduce(2).convert('RGBA')).copy()


def out_slot(x0, y0, x1, y1, anchor='mid'):
    """Ô 3:2 (toạ độ in) lớn nhất nằm trong lỗ src (x0..x1, y0..y1)."""
    X0, Y0, X1, Y1 = -(-x0 // 2), -(-y0 // 2), (x1 + 1) // 2, (y1 + 1) // 2
    s = slot32(X0, Y0, X1 - X0, Y1 - Y0)
    if anchor == 'top':
        s['y'] = Y0
    elif anchor == 'bottom':
        s['y'] = Y1 - s['h']
    s['radius'] = 0
    return s


# ---------------------------------------------------------------- 8 · Welcome Đỏ
def bg_model_red(src, y0=60, y1=2200):
    """Nền đỏ dựng lại: mặt cong bậc 4 (x, y) khớp các px nền đục quanh 4 ô + hạt nhiễu cùng độ lớn như mẫu."""
    H, W = src.shape[:2]
    rgb = src[:, :, :3].astype(float)
    a = src[:, :, 3]
    reg = np.zeros((H, W), bool)
    reg[y0:y1] = True
    ok = reg & (a == 255) & (rgb.min(2) < 150)             # bỏ ruy băng / bồ câu trắng
    ok = ndimage.binary_erosion(ok, iterations=6)            # bỏ viền khử răng của hoạ tiết
    ys, xs = np.nonzero(ok)
    pick = np.random.default_rng(1).choice(len(ys), min(len(ys), 120000), replace=False)
    ys, xs = ys[pick], xs[pick]

    def basis(x, y):
        x = x / W * 2 - 1
        y = y / H * 2 - 1
        return np.stack([x ** i * y ** j for i in range(5) for j in range(5 - i)], -1)
    A = basis(xs.astype(float), ys.astype(float))
    model = np.zeros((H, W, 3))
    r0, r1 = 0, y1 + 200                                    # chỉ cần vùng có ô
    gy, gx = np.mgrid[r0:r1, 0:W]
    B = basis(gx.ravel().astype(float), gy.ravel().astype(float))
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A, rgb[ys, xs, c], rcond=None)
        model[r0:r1, :, c] = (B @ coef).reshape(r1 - r0, W)
    resid = rgb[ys, xs] - model[ys, xs]
    sd = float(np.median(np.abs(resid - np.median(resid, 0)), 0).mean() * 1.4826)
    # mặt cong chưa theo kịp vệt sáng của nền → bù phần lệch bằng màng mịn (Laplace) căng từ mép nền thật quanh lỗ
    f = 8
    hh, ww = H // f, W // f
    okm = ok[:hh * f, :ww * f].reshape(hh, f, ww, f)
    cnt = okm.sum((1, 3))
    d = (rgb - model)[:hh * f, :ww * f].reshape(hh, f, ww, f, 3)
    known = cnt >= f * f * 0.6
    val = np.where(known[..., None], (d * okm[..., None]).sum((1, 3)) / np.maximum(cnt, 1)[..., None], 0)
    known[: y0 // f] = known[(y1 // f):] = True               # ngoài vùng làm việc: giữ 0 lệch
    val[: y0 // f] = 0
    val[(y1 // f):] = 0
    u = val.copy()
    for _ in range(4000):
        p = np.pad(u, ((1, 1), (1, 1), (0, 0)), mode='edge')
        avg = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
        u = np.where(known[..., None], val, avg)
    corr = np.stack([np.asarray(Image.fromarray(u[:, :, c].astype(np.float32), 'F').resize((ww * f, hh * f), Image.BILINEAR))
                     for c in range(3)], -1)
    model[:hh * f, :ww * f] += corr
    noise = np.random.default_rng(2).normal(0, sd, (H, W))
    noise = ndimage.gaussian_filter(noise, 0.6) * 1.6       # hạt mịn như mẫu (đã làm mềm nhẹ)
    print('  nền đỏ: sd hạt', round(sd, 2), file=sys.stderr)
    return np.clip(model + noise[:, :, None], 0, 255)


def build8():
    src = load(8)
    hs = holes(src)
    assert len(hs) == 4, hs
    slots = [out_slot(*hs[0], 'top'), out_slot(*hs[1], 'top'), out_slot(*hs[2], 'bottom'), out_slot(*hs[3], 'bottom')]
    bg = bg_model_red(src)
    band0, band1 = slots[0]['y'] + slots[0]['h'], slots[2]['y']
    # cả dải giữa 2 hàng ô (trong bề ngang 4 ô) dùng nền dựng → không còn mép thẳng của khe ngang cũ
    src[2 * band0:2 * band1, hs[0][0]:hs[1][2] + 1, 3] = 0
    small = finish(src, bg, slots)
    mid = (band0 + band1) / 2
    texts = [
        dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', x=600, y=round(mid + 10),
             size=62, ff=CORM, weight='600', color='#fff7f3', align='center', ls=1, fit=900),
        dict(id='date', label='Ngày cưới', value='01 . 01 . 2027', dateFmt='dd . mm . yyyy', x=600, y=round(mid + 58),
             size=30, ff=CORM, weight='500', color='#fbe4e2', align='center', ls=3, fit=360),
    ]
    return small, slots, texts, (band0, band1), dict(
        id='WD2-F-happy-welcome-do', file='happy-welcome-do', name='Happy – Welcome Đỏ',
        background='#a7343d', brand='#f3dcda')


# ---------------------------------------------------------------- 9 · Welcome Linen
K9 = 154                                                    # 2 chu kỳ răng cưa


def build9():
    src = load(9)
    hs = holes(src)
    assert len(hs) == 4, hs
    pm = src.astype(float)
    pm[:, :, :3] *= pm[:, :, 3:4] / 255
    rows = np.ones(src.shape[0], bool)
    for (x0, y0, x1, y1) in (hs[0], hs[2]):                 # hàng ô trên, hàng ô dưới
        lo, hi = y0 + 90, y1 - 90 - K9
        cost = [np.abs(pm[s - 1] - pm[s + K9]).sum() + np.abs(pm[s - 2] - pm[s + K9 + 1]).sum() for s in range(lo, hi)]
        s = lo + int(np.argmin(cost))
        rows[s:s + K9] = False
        print('  bỏ hàng', s, s + K9 - 1, 'cost', int(min(cost)), file=sys.stderr)
    cut = src[rows]
    # bù hàng linen trống: chèn giữa dải trống dưới hàng ô (dưới đuôi ruy băng, trên cây nến / chữ Welcome)
    rgb = cut[:, :, :3].astype(int)
    redish = (rgb[:, :, 0] - rgb[:, :, 1] > 45).sum(1)      # số px đỏ (ruy băng / ký hoạ) mỗi hàng
    hb = hs[2][3] - K9 * 2                                   # đáy hàng ô dưới (sau khi bỏ)
    blank = [y for y in range(hb + 20, hb + 700) if redish[y] == 0]
    runs, st = [], blank[0]
    for p, q in zip(blank, blank[1:] + [None]):
        if q != p + 1:
            runs.append((st, p))
            st = q
    b0, b1 = max(runs, key=lambda r: r[1] - r[0])
    print('  dải linen trống (sau bỏ):', b0, b1, file=sys.stderr)
    need = src.shape[0] - cut.shape[0]
    src_rows = np.arange(b0 + 4, b1 - 3)
    ins = cut[src_rows[np.arange(need) % len(src_rows)]]
    y_ins = (b0 + b1) // 2
    out = np.concatenate([cut[:y_ins], ins, cut[y_ins:]])
    assert out.shape[0] == src.shape[0]
    hs2 = holes(out)
    assert len(hs2) == 4, hs2
    slots = [out_slot(*h) for h in hs2]
    x0, y0, x1, y1 = hs2[0]
    strip = out[y0 + 60:y1 - 60, x0:x0 + 16]
    m = (strip[:, :, 3] == 255) & (strip[:, :, :3].min(2) > 200)
    paper = np.median(strip[m][:, :3], 0)                   # màu viền tem
    base = np.empty(out.shape[:2] + (3,))
    base[:] = paper
    small = finish(out, base, slots)
    lin0, lin1 = b0 // 2, (b1 + need) // 2                  # dải linen trống (toạ độ in)
    mid = 1060      # giữa đuôi ruy băng (~880) và đỉnh chữ "Welcome" (~1250) — đo trên ảnh ra
    print('  paper', paper, 'linen in', lin0, lin1, file=sys.stderr)
    texts = [
        dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', x=600, y=round(mid + 4),
             size=62, ff=CORM, weight='600', color='#8a0f12', align='center', ls=1, fit=900),
        dict(id='date', label='Ngày cưới', value='01 . 01 . 2027', dateFmt='dd . mm . yyyy', x=600, y=round(mid + 52),
             size=30, ff=CORM, weight='500', color='#8a0f12', align='center', ls=3, fit=360),
    ]
    return small, slots, texts, (lin0, lin1), dict(
        id='WD2-F-happy-welcome-linen', file='happy-welcome-linen', name='Happy – Welcome Linen',
        background='#ecebe6', brand='#8a7f78')


def save(small, slots, texts, band, meta):
    Image.fromarray(small, 'RGBA').save(os.path.join(DIR, meta['file'] + '.png'))
    entry = {
        'id': meta['id'], 'name': meta['name'], 'mode': 'F', 'photos': 4,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots,
        'background': meta['background'], 'overlay': meta['file'] + '.png', 'thumb': meta['file'] + '-thumb.png',
        'qr': False, 'brand': {'x': 1150, 'y': 1788, 'size': 14, 'color': meta['brand']},
        'texts': texts,
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry, before=BEFORE)   # 8 rồi 9, cả 2 trước khung Happy cũ
    print(meta['id'], [(s['x'], s['y'], s['w'], s['h']) for s in slots],
          [round(s['w'] / s['h'], 3) for s in slots], 'dải chữ', band, file=sys.stderr)


if __name__ == '__main__':
    for n in (sys.argv[1:] or ['8', '9']):
        save(*(build8() if n == '8' else build9()))
