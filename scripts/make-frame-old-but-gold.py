# Khung Ngọt Ngào "Old But Gold" — dựng PNG khung 1200×1800 (tờ 4×6 dọc, 2 ảnh) từ ảnh thiết kế.
#   Nguồn: scripts/frame-src/old-but-gold.png (1086×1448, 2 ô xám ~889×550 / 889×540).
#   1) Xoá chữ giữ chỗ "Name Booth" + trái tim vẽ tay ở dải dưới (giữ băng dính ca-rô + huy hiệu OLD BUT GOLD)
#      → app vẽ logo + QR vào vùng giấy đó.
#   2) Chèn giấy vào giữa 2 ô (chỗ viền không có hình vẽ) để 2 ô cao bằng nhau, gần 3:2; phần còn thiếu để
#      khớp tỉ lệ 2:3 kéo giãn dọc nhẹ (~2.5%).
#   3) Đục ô ảnh trong suốt (chừa chữ "Oo" + tim đè lên góc ô trên), in toạ độ ô cho renderer/config.js.
# Chạy:  py scripts/make-frame-old-but-gold.py [--preview]
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'old-but-gold.png')
OUT_DIR = r'C:\YoungBooth-Frames\std'
FID = 'B-old-but-gold'
CW, CH = 1200, 1800
# (vị trí chèn, số hàng): khối ngay phía trên vị trí chèn được lặp lại
INSERTS = [(395, 65), (1060, 75)]


def gray_mask(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (abs(r - g) < 9) & (abs(g - b) < 9) & (r > 105) & (r < 165)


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
    """Xoá nét mực nâu đậm của "Name Booth" + tim (x 80–725, y 1236–1422); lấp bằng giấy lân cận (giữ vân giấy)."""
    a = np.asarray(img).astype(np.float64)
    x0, y0, x1, y1 = 80, 1236, 726, 1423
    reg = a[y0:y1, x0:x1]
    r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    ink = (r < 150) & (g < 110) & (b < 95) & (r - b < 90)        # nâu đậm (không bắt đỏ của băng dính)
    m = np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    keep = (~m).astype(np.float64)
    out = reg.copy()
    for rad in (4, 10, 24):                                        # lấp dần từ gần ra xa
        den = blur(keep, rad)
        for c in range(3):
            num = blur(reg[..., c] * keep, rad)
            fill = num / np.maximum(den, 1e-6)
            out[..., c] = np.where(m & (den > 0.05), fill, out[..., c])
        filled = m & (den > 0.05)
        reg = np.where(filled[..., None], out, reg); keep = np.maximum(keep, filled.astype(np.float64)); m = m & ~filled
    a[y0:y1, x0:x1] = reg
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def main():
    src = Image.open(SRC).convert('RGB')
    img = erase_placeholder(src)
    a = np.asarray(img)
    for at, n in sorted(INSERTS, reverse=True):
        a = np.concatenate([a[:at], a[at - n:at], a[at:]], axis=0)
    full = Image.fromarray(a).resize((CW, CH), Image.LANCZOS)
    arr = np.asarray(full).astype(np.int16)
    g = gray_mask(arr)
    rows = np.where(g.mean(1) > 0.3)[0]
    runs, s, p = [], rows[0], rows[0]
    for y in rows[1:]:
        if y != p + 1: runs.append((s, p)); s = y
        p = y
    runs.append((s, p))
    slots = []
    for (r0, r1) in runs:
        cols = np.where(g[r0:r1 + 1].mean(0) > 0.5)[0]
        slots.append(dict(x=int(cols.min()) - 3, y=int(r0) - 3, w=int(cols.max() - cols.min()) + 7, h=int(r1 - r0) + 7))
    assert len(slots) == 2, slots
    # trong phạm vi ô: nhận cả xám sáng hơn (ô xám nhìn qua lớp chữ "o" hơi trong ở góc trên phải)
    r_, g_, b_ = arr[..., 0], arr[..., 1], arr[..., 2]
    g = g | ((abs(r_ - g_) < 9) & (abs(g_ - b_) < 9) & (r_ >= 105) & (r_ < 215))
    gm = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    hole = np.zeros(g.shape, bool)
    for s in slots:
        hole[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']] = gm[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']]
    rgba = Image.fromarray(np.dstack([np.asarray(full), np.where(hole, 0, 255).astype(np.uint8)]), 'RGBA')
    os.makedirs(OUT_DIR, exist_ok=True)
    rgba.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    th = Image.new('RGBA', rgba.size, (214, 205, 225, 255)); th.alpha_composite(rgba)
    th.convert('RGB').resize((200, 300), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-27-old-but-gold.png'), optimize=True)
    ky = CH / (src.height + sum(n for _, n in INSERTS))
    print(json.dumps(dict(slots=slots, kx=round(CW / src.width, 4), ky=round(ky, 4),
                          band_top=round((1236 + sum(n for _, n in INSERTS)) * ky)), ensure_ascii=False))


if __name__ == '__main__':
    main()
