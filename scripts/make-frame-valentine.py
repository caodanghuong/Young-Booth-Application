# Khung Nhật Ký "Valentine Ca-rô" — dựng PNG khung (dải đôi 1200×1800, cắt ở x=600) từ ảnh thiết kế 1 dải.
#   Nguồn: scripts/frame-src/valentine-gingham.png (1024×1536, dải ở x 197–826).
#   1) Xoá chữ "Happy Valentine's Day!" + tên "Dejja Vu" + vạch giữa ở ô dưới (giữ chiếc nơ) → app vẽ logo + QR vào đó.
#   2) Chèn 63px (= đúng 1 nhịp ca-rô, viền không lệch) vào giữa mỗi ô ảnh và ô dưới → ô ảnh gần 3:2, dải đủ cao 1:3.
#   3) Co về 600×1800, đặt 2 dải giống nhau, đục ô ảnh trong suốt; in toạ độ ô / logo / QR cho renderer/config.js.
# Chạy:  py scripts/make-frame-valentine.py            → C:\YoungBooth-Frames\std\C-valentine.png (+ -thumb.png)
#        py scripts/make-frame-valentine.py --preview  → thêm ảnh xem trước docs/previews/khung-26-valentine.png
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'valentine-gingham.png')
OUT_DIR = r'C:\YoungBooth-Frames\std'
FID = 'C-valentine'
STRIP_X = (197, 827)          # cột của dải trong ảnh nguồn
PERIOD = 63                   # nhịp ca-rô theo chiều dọc (đo bằng tự tương quan)
SW, SH = 600, 1800            # 1 dải trên bản in


def gray_mask(a):
    """Ô ảnh xám trung tính (~155) của thiết kế."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (abs(r - g) < 8) & (abs(g - b) < 8) & (r > 130) & (r < 180)


def erase_bottom_text(img):
    """Xoá chữ + tim mờ trong ô dưới (x 252–772, y 1286–1463), chừa chiếc nơ; lấp màu giấy nội suy từ xung quanh."""
    a = np.asarray(img).astype(np.float32)
    x0, y0, x1, y1 = 252, 1286, 773, 1464
    reg = a[y0:y1, x0:x1]
    paper = np.median(reg.reshape(-1, 3), axis=0)
    dev = np.sqrt(((reg - paper) ** 2).sum(-1))
    m = dev > 16
    yy, xx = np.mgrid[y0:y1, x0:x1]
    bow = ((xx >= 676) & (yy >= 1384)) | ((xx >= 590) & (yy >= 1428) & (yy - 1428 >= (676 - xx) * 0.42))
    m &= ~bow
    mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))
    m = np.asarray(mi) > 0
    m &= ~bow
    keep = (~m).astype(np.float32)
    def box(arr, r, axis):
        p = np.pad(arr, [(r, r) if i == axis else (0, 0) for i in range(2)], mode='edge')
        c = np.cumsum(p, axis=axis, dtype=np.float64)
        c = np.concatenate([np.zeros_like(c.take([0], axis=axis)), c], axis=axis)
        n = arr.shape[axis]
        return (c.take(range(2 * r + 1, 2 * r + 1 + n), axis=axis) - c.take(range(0, n), axis=axis)) / (2 * r + 1)
    def blur(arr, r):   # 3 lần làm mờ hộp ≈ Gaussian
        out = arr.astype(np.float64)
        for _ in range(3):
            out = box(box(out, r // 2, 0), r // 2, 1)
        return out
    fill = np.zeros_like(reg)
    for c in range(3):
        num = blur(reg[..., c] * keep, 18); den = blur(keep, 18)
        fill[..., c] = np.where(den > 1e-3, num / np.maximum(den, 1e-3), paper[c])
    reg = np.where(m[..., None], fill, reg)
    a[y0:y1, x0:x1] = reg
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def insert_rows(img, at_list, n):
    """Chèn n hàng (lặp khối n hàng ngay trên vị trí at) tại mỗi vị trí — từ dưới lên để toạ độ phía trên không đổi."""
    a = np.asarray(img)
    for at in sorted(at_list, reverse=True):
        a = np.concatenate([a[:at], a[at - n:at], a[at:]], axis=0)
    return Image.fromarray(a)


def main():
    src = Image.open(SRC).convert('RGB')
    strip = src.crop((STRIP_X[0], 0, STRIP_X[1], src.height))
    full = erase_bottom_text(src).crop((STRIP_X[0], 0, STRIP_X[1], src.height))
    # tâm 4 ô ảnh (đo ở ảnh nguồn) + 1 điểm trong ô dưới (vùng giấy đã xoá chữ, phía trên chiếc nơ)
    centers = [202, 504, 799, 1100]
    full = insert_rows(full, centers + [1372], PERIOD)
    full = full.resize((SW, SH), Image.LANCZOS)
    a = np.asarray(full.convert('RGB')).astype(np.int16)
    g = gray_mask(a)
    # các ô ảnh: hàng có nhiều điểm xám → nhóm liền nhau
    rows = np.where(g.mean(1) > 0.3)[0]
    runs, s, p = [], rows[0], rows[0]
    for y in rows[1:]:
        if y != p + 1: runs.append((s, p)); s = y
        p = y
    runs.append((s, p))
    slots = []
    for (r0, r1) in runs:
        cols = np.where(g[r0:r1 + 1].mean(0) > 0.5)[0]
        slots.append(dict(x=int(cols.min()) - 2, y=int(r0) - 2, w=int(cols.max() - cols.min()) + 5, h=int(r1 - r0) + 5, radius=12))
    assert len(slots) == 4, slots
    # đục trong suốt: điểm xám (nới 2px, bắt cả viền khử răng cưa) trong vùng ô
    gm = Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    hole = np.zeros(g.shape, bool)
    gmn = np.asarray(gm) > 0
    for s in slots:
        hole[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']] = gmn[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']]
    rgba = np.dstack([np.asarray(full.convert('RGB')), np.where(hole, 0, 255).astype(np.uint8)])
    one = Image.fromarray(rgba, 'RGBA')
    canvas = Image.new('RGBA', (SW * 2, SH), (0, 0, 0, 0))
    canvas.paste(one, (0, 0)); canvas.paste(one, (SW, 0))
    os.makedirs(OUT_DIR, exist_ok=True)
    canvas.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    # thumb: nền xám nhạt dưới ô ảnh
    th = Image.new('RGBA', canvas.size, (214, 205, 225, 255)); th.alpha_composite(canvas)
    th.convert('RGB').resize((200, 300), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-26-valentine.png'), optimize=True)
    # ô dưới (sau chèn + co): vùng giấy cho logo / QR
    k = SH / (strip.height + 5 * PERIOD)
    box_top = round((1290 + 4 * PERIOD) * k); box_bot = round((1462 + 5 * PERIOD) * k)
    all_slots = slots + [dict(s, x=s['x'] + SW) for s in slots]   # dải trái 4 ô rồi dải phải 4 ô (ảnh i % 4)
    print(json.dumps(dict(slots=all_slots, band=[box_top, box_bot], scale=round(k, 4)), ensure_ascii=False))


if __name__ == '__main__':
    main()
