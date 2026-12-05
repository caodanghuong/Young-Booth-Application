# Khung Dịu Dàng "Tem Thư Đỏ" — dựng PNG khung 1800×1200 (lưới 2×2) từ ảnh thiết kế 1536×1024.
#   Nguồn: scripts/frame-src/stamps-red.png (4 ô xám ~624×329 — rất dẹt, ~1.9).
#   1) Xoá chữ giữ chỗ "Name Booth" + nét lượn (mực đỏ) ở dải trên → logo do app vẽ vào đó.
#   2) Chèn 50px (= 2 nhịp răng cưa 25px, mép tem liền) vào giữa mỗi hàng tem → ô ảnh ~1.65, ảnh ít bị cắt.
#   3) Chèn 150px giấy vào khe giữa 2 cột tem để giữ khổ 3:2 → khoảng trống giữa 4 con tem: QR đặt ở tâm.
# Chạy:  py scripts/make-frame-stamps-red.py [--preview]
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'stamps-red.png')
OUT_DIR = r'C:\YoungBooth-Frames\std'
FID = 'F-stamps-red'
CW, CH = 1800, 1200
ROW_INSERTS = [(330, 50), (800, 50)]        # (vị trí, số hàng): lặp khối ngay phía trên — viền 2 bên trơn ở đó
COL_AT, COL_BLOCK, COL_N = 776, 15, 150     # khe giấy giữa 2 cột tem (x 760–777): lặp khối 15 cột cho đủ 150
STAMP_X = (84, 1453)                         # vùng con tem: chép nguyên khối hàng (răng cưa liền nhịp)
STRETCH = 220                                # ngoài vùng tem: giãn đều đoạn này (màu loang / chấm cam không thành vệt)


def insert_rows_mixed(a, at, n):
    """Trong STAMP_X: lặp n hàng ngay trên `at`. Ngoài STAMP_X: giãn đoạn [at-STRETCH, at) thành STRETCH+n hàng."""
    x0, x1 = STAMP_X
    top, mid, bot = a[:at], a[at - n:at], a[at:]
    stamp = np.concatenate([top, mid, bot], axis=0)
    seg = Image.fromarray(a[at - STRETCH:at])
    seg = np.asarray(seg.resize((a.shape[1], STRETCH + n), Image.BICUBIC))
    outer = np.concatenate([a[:at - STRETCH], seg, bot], axis=0)
    out = outer.copy()
    out[:, x0:x1] = stamp[:, x0:x1]
    return out


def box_blur(arr, r, axis):
    p = np.pad(arr, [(r, r) if i == axis else (0, 0) for i in range(arr.ndim)], mode='edge')
    c = np.cumsum(p, axis=axis, dtype=np.float64)
    c = np.concatenate([np.zeros_like(c.take([0], axis=axis)), c], axis=axis)
    n = arr.shape[axis]
    return (c.take(range(2 * r + 1, 2 * r + 1 + n), axis=axis) - c.take(range(0, n), axis=axis)) / (2 * r + 1)


def blur(arr, r):
    out = arr.astype(np.float64)
    for _ in range(3):
        out = box_blur(box_blur(out, r, 0), r, 1)
    return out


def erase_title(img):
    """Mực đỏ của "Name Booth" + nét lượn (x 150–850, y 12–138); giữ 2 trái tim hai đầu."""
    a = np.asarray(img).astype(np.float64)
    x0, y0, x1, y1 = 150, 12, 852, 138
    reg = a[y0:y1, x0:x1]
    r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    ink = (r - g > 60) & (g < 150)
    m = np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    keep = (~m).astype(np.float64)
    for rad in (4, 10, 24):
        den = blur(keep, rad); out = reg.copy()
        for c in range(3):
            out[..., c] = blur(reg[..., c] * keep, rad) / np.maximum(den, 1e-6)
        filled = m & (den > 0.05)
        reg = np.where(filled[..., None], out, reg); keep = np.maximum(keep, filled.astype(np.float64)); m = m & ~filled
    a[y0:y1, x0:x1] = reg
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def main():
    a = np.asarray(erase_title(Image.open(SRC).convert('RGB')))
    for at, n in sorted(ROW_INSERTS, reverse=True):
        a = insert_rows_mixed(a, at, n)
    # khe giữa: mỗi hàng = màu giấy trung vị của khe (bỏ bóng răng cưa), làm mờ dọc trong vùng con tem → giấy trơn
    blk = a[:, COL_AT - COL_BLOCK:COL_AT].astype(np.float64)
    col = np.median(blk, axis=1)                                   # H×3
    y0, y1 = 140, a.shape[0] - 120                                 # vùng hàng tem (sau khi chèn hàng)
    sm = col.copy()
    for c in range(3):
        sm[y0:y1, c] = box_blur(box_blur(box_blur(col[y0 - 30:y1 + 30, c], 12, 0), 12, 0), 12, 0)[30:-30]
    fill = np.repeat(sm[:, None, :], COL_N, axis=1)
    fill += np.random.default_rng(3).normal(0, 1.3, fill.shape)    # vân giấy rất nhẹ
    a = np.concatenate([a[:, :COL_AT], np.clip(fill, 0, 255).astype(np.uint8), a[:, COL_AT:]], axis=1)
    full = Image.fromarray(a).resize((CW, CH), Image.LANCZOS)
    arr = np.asarray(full).astype(np.int16)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    neutral = (abs(r - g) < 9) & (abs(g - b) < 9)
    lab, _ = ndi.label(neutral & (r > 125) & (r < 180))
    slots = []
    for i, sl in enumerate(ndi.find_objects(lab)):
        if (lab[sl] == i + 1).sum() < 150000: continue
        slots.append(dict(x=sl[1].start - 3, y=sl[0].start - 3, w=sl[1].stop - sl[1].start + 6, h=sl[0].stop - sl[0].start + 6))
    slots.sort(key=lambda s: (round(s['y'] / 100), s['x']))
    assert len(slots) == 4, slots
    m = np.asarray(Image.fromarray(((neutral & (r > 110) & (r < 195)) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    hole = np.zeros(m.shape, bool)
    for s in slots:
        hole[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']] = m[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']]
    rgba = Image.fromarray(np.dstack([np.asarray(full), np.where(hole, 0, 255).astype(np.uint8)]), 'RGBA')
    os.makedirs(OUT_DIR, exist_ok=True)
    rgba.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    th = Image.new('RGBA', rgba.size, (214, 205, 225, 255)); th.alpha_composite(rgba)
    th.convert('RGB').resize((300, 200), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-33-stamps-red.png'), optimize=True)
    print(json.dumps(dict(slots=slots, scale=round(CW / a.shape[1], 4), size=[a.shape[1], a.shape[0]]), ensure_ascii=False))


if __name__ == '__main__':
    main()
