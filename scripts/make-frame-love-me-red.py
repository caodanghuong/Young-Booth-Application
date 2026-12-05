# Khung Ngọt Ngào "Love Me – Đỏ Rượu" — dựng PNG khung 1200×1800 từ ảnh thiết kế đã đúng tỉ lệ 2:3.
#   Nguồn: scripts/frame-src/love-me-red.png (1024×1536, 2 ô xám ~858×542 / 857×571).
#   Phóng đều ×1.1719 → 1200×1800, đục 2 ô ảnh trong suốt, in toạ độ ô cho renderer/config.js.
#   Logo + QR do app vẽ ở khoảng giấy giữa dải dưới (giữa các ngôi sao + trái tim trên đường nét đứt).
# Chạy:  py scripts/make-frame-love-me-red.py [--preview]
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'love-me-red.png')
OUT_DIR = r'C:\YoungBooth-Frames\std'
FID = 'B-love-me-red'
CW, CH = 1200, 1800


def main():
    full = Image.open(SRC).convert('RGB').resize((CW, CH), Image.LANCZOS)
    arr = np.asarray(full).astype(np.int16)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    neutral = (abs(r - g) < 9) & (abs(g - b) < 9)
    core = neutral & (r > 120) & (r < 175)                 # ô xám ~155
    rows = np.where(core.mean(1) > 0.3)[0]
    runs, s, p = [], rows[0], rows[0]
    for y in rows[1:]:
        if y != p + 1: runs.append((s, p)); s = y
        p = y
    runs.append((s, p))
    slots = []
    for (r0, r1) in runs:
        cols = np.where(core[r0:r1 + 1].mean(0) > 0.5)[0]
        slots.append(dict(x=int(cols.min()) - 3, y=int(r0) - 3, w=int(cols.max() - cols.min()) + 7, h=int(r1 - r0) + 7))
    assert len(slots) == 2, slots
    # đục: xám trung tính trong phạm vi ô (nới 2px để không còn viền xám khử răng cưa); hình đè lên ô (nơ, tim, sao) giữ lại
    m = np.asarray(Image.fromarray(((neutral & (r > 110) & (r < 200)) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    hole = np.zeros(m.shape, bool)
    for s in slots:
        hole[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']] = m[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']]
    rgba = Image.fromarray(np.dstack([np.asarray(full), np.where(hole, 0, 255).astype(np.uint8)]), 'RGBA')
    os.makedirs(OUT_DIR, exist_ok=True)
    rgba.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    th = Image.new('RGBA', rgba.size, (214, 205, 225, 255)); th.alpha_composite(rgba)
    th.convert('RGB').resize((200, 300), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-30-love-me-red.png'), optimize=True)
    print(json.dumps(dict(slots=slots), ensure_ascii=False))


if __name__ == '__main__':
    main()
