# Bộ sticker "Wedding" (10 sticker cô dâu – chú rể nét que) — cắt từ ảnh chủ app gửi 25/11/2026: scripts/frame-src/stickers-wedding.png
#   Nền ảnh là xám/đen mờ, mỗi sticker có viền trắng cắt dán → tách theo vùng trắng (min RGB ≥ 240), lấp kín bên trong,
#   viền ngoài làm mịn + tô trắng hẳn (bỏ quầng xám) → PNG nền trong suốt.
#   Chỉ hiện ở luồng Wedding, đứng ĐẦU danh sách sticker (app.js WEDDING_STICKERS).
# Chạy:  py scripts/make-stickers-wedding.py   → ghi renderer/stickers/wedding/*.png (rồi đóng gói lại app)
import os
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'stickers-wedding.png')
OUT = os.path.join(HERE, '..', 'renderer', 'stickers', 'wedding')
SCALE = 2          # phóng ×2 (ảnh gốc ~300px/sticker → ~600px, đủ nét khi in to) — giống các bộ Love / Journal
PAD = 6
WHITE_MIN = 240    # viền trắng sticker ≥ 240; nền xám sáng nhất ~155
# Thứ tự đọc: trái → phải, trên → dưới (hàng 1: 4 sticker · hàng 2: 3 · hàng 3: 3)
NAMES = [
    'tay-trong-tay', 'be-co-dau', 'ma-ke-ma', 'cau-hon',
    'cau-hon-bat-ngo', 'hon-tim', 'nam-tay-cam-hoa',
    'hon-nhau', 'chay-cung-nhau', 'bong-bay-tim',
]


def main():
    img = Image.open(SRC).convert('RGB')
    a = np.asarray(img).astype(np.int16)
    white = a.min(2) >= WHITE_MIN
    solid = ndi.binary_fill_holes(ndi.binary_closing(white, iterations=2))
    lab, n = ndi.label(solid)
    objs = []
    for i, sl in enumerate(ndi.find_objects(lab)):
        if (lab[sl] == i + 1).sum() > 5000:
            objs.append((i + 1, sl))
    assert len(objs) == len(NAMES), f'tìm thấy {len(objs)} sticker, cần {len(NAMES)}'
    # xếp theo hàng (tâm y chia 3 dải) rồi theo x
    H = a.shape[0]
    def key(o):
        sl = o[1]; cy = (sl[0].start + sl[0].stop) / 2; cx = (sl[1].start + sl[1].stop) / 2
        return (int(cy / (H / 3)), cx)
    objs.sort(key=key)
    os.makedirs(OUT, exist_ok=True)
    for (k, sl), name in zip(objs, NAMES):
        y0, y1 = max(0, sl[0].start - PAD), min(H, sl[0].stop + PAD)
        x0, x1 = max(0, sl[1].start - PAD), min(a.shape[1], sl[1].stop + PAD)
        m = lab[y0:y1, x0:x1] == k
        rgb = a[y0:y1, x0:x1].astype(np.uint8).copy()
        ring = m & ~ndi.binary_erosion(m, iterations=2)       # 2px ngoài cùng: thuộc viền trắng → tô trắng hẳn (bỏ quầng xám)
        rgb[ring] = 255
        w, h = (x1 - x0) * SCALE, (y1 - y0) * SCALE
        rgb_im = Image.fromarray(rgb).resize((w, h), Image.LANCZOS)
        alpha = Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
        out = rgb_im.convert('RGBA'); out.putalpha(alpha)
        out = out.crop(out.getbbox())
        out.save(os.path.join(OUT, name + '.png'), optimize=True)
        print(f'{name:18s} {out.size}')


if __name__ == '__main__':
    main()
