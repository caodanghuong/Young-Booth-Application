# Khung Khoảnh Khắc "Sao Xanh" — dựng PNG khung 1800×1200 (tờ 6×4 ngang, 1 ảnh) từ ảnh thiết kế đã đúng 3:2.
#   Nguồn: scripts/frame-src/blue-stars.png (1536×1024, ô xám ~1298×772).
#   1) Xoá chữ giữ chỗ "Name Booth" + trái tim (mực xanh đậm, x 105–655, y 884–1000) — giữ các ngôi sao + vệt màu nước.
#   2) Phóng đều ×1.1719 → 1800×1200, đục ô ảnh trong suốt (ngôi sao đè lên mép ô giữ lại), in toạ độ ô.
#   Logo (trái, chỗ chữ cũ) + QR (phải, trước cụm sao) do app vẽ ở dải dưới.
# Chạy:  py scripts/make-frame-blue-stars.py [--preview]
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'blue-stars.png')
OUT_DIR = r'C:\YoungBooth-Frames\std'
FID = 'A-blue-stars'
CW, CH = 1800, 1200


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


def erase_placeholder(img):
    a = np.asarray(img).astype(np.float64)
    x0, y0, x1, y1 = 105, 884, 656, 1001
    reg = a[y0:y1, x0:x1]
    r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    ink = (r < 150) & (b - r > 45)                                  # mực xanh đậm của chữ (nền xanh nhạt r > 180)
    m = np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    keep = (~m).astype(np.float64)
    for rad in (4, 10, 24):
        den = blur(keep, rad)
        out = reg.copy()
        for c in range(3):
            out[..., c] = blur(reg[..., c] * keep, rad) / np.maximum(den, 1e-6)
        filled = m & (den > 0.05)
        reg = np.where(filled[..., None], out, reg); keep = np.maximum(keep, filled.astype(np.float64)); m = m & ~filled
    a[y0:y1, x0:x1] = reg
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def main():
    full = erase_placeholder(Image.open(SRC).convert('RGB')).resize((CW, CH), Image.LANCZOS)
    arr = np.asarray(full).astype(np.int16)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    neutral = (abs(r - g) < 9) & (abs(g - b) < 9)
    core = neutral & (r > 140) & (r < 195)                 # ô xám ~170
    rows = np.where(core.mean(1) > 0.3)[0]
    cols = np.where(core[rows.min():rows.max() + 1].mean(0) > 0.5)[0]
    slot = dict(x=int(cols.min()) - 3, y=int(rows.min()) - 3, w=int(cols.max() - cols.min()) + 7, h=int(rows.max() - rows.min()) + 7)
    m = np.asarray(Image.fromarray(((neutral & (r > 125) & (r < 210)) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    hole = np.zeros(m.shape, bool)
    hole[slot['y']:slot['y'] + slot['h'], slot['x']:slot['x'] + slot['w']] = m[slot['y']:slot['y'] + slot['h'], slot['x']:slot['x'] + slot['w']]
    rgba = Image.fromarray(np.dstack([np.asarray(full), np.where(hole, 0, 255).astype(np.uint8)]), 'RGBA')
    os.makedirs(OUT_DIR, exist_ok=True)
    rgba.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    th = Image.new('RGBA', rgba.size, (214, 205, 225, 255)); th.alpha_composite(rgba)
    th.convert('RGB').resize((300, 200), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-29-blue-stars.png'), optimize=True)
    print(json.dumps(dict(slot=slot), ensure_ascii=False))


if __name__ == '__main__':
    main()
