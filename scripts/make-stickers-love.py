# Bộ sticker "Love" (25 sticker) — cắt từ tấm ảnh chủ app gửi 14/11/2026: scripts/frame-src/stickers-love.png (lưới 5×5).
#   Mỗi sticker có viền trắng + nét xám mảnh → tách theo nét xám, lấp kín bên trong → PNG nền trong suốt.
# Chạy:  py scripts/make-stickers-love.py   → ghi renderer/stickers/love/*.png (rồi đóng gói lại app)
import os
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'stickers-love.png')
OUT = os.path.join(HERE, '..', 'renderer', 'stickers', 'love')
SCALE = 2          # phóng ×2 (ảnh gốc ~250px/sticker → ~500px, đủ nét khi in to)
PAD = 6
THIN_EDGE = {'love-net-chu': 7, 'love-you-den': 7, 'i-love-you': 4}   # sticker có viền xám mờ → nới viền trắng (px gốc)
NAMES = [
    'cheers-tim', 'i-love-you', 'vuong-mien-love-you', 'love-hong', 'love-you-ruy-bang',
    'tim-sac-mau', 'tim-qua-no', 'love-chu-mau', 'love-net-chu', 'bong-bay-qua',
    'love-do', 'bong-den-tim', 'hop-qua-tim', 'phong-thu-tim', 'i-love-you-buom',
    'tim-i-love-you', 'kinh-tim-love', 'tim-cau-vong', 'hu-love', 'love-you-den',
    'tim-ruy-bang', 'hu-keo-tim', 'vong-hoa-love', 'gau-om-tim', 'bong-bay-i-love-you',
]


def main():
    img = Image.open(SRC).convert('RGB')
    a = np.asarray(img).astype(np.int16)
    dark = (765 - a.sum(2)) > 30                       # mọi thứ khác nền trắng (nét xám viền ~213 trở xuống)
    solid = ndi.binary_fill_holes(ndi.binary_closing(dark, iterations=2))
    lab, n = ndi.label(solid)
    # Vài sticker có viền không khép kín → nhiều mảnh: gom mảnh theo ô lưới 5×5 (theo tâm mảnh), rồi lấp khe giữa các mảnh.
    H, W = dark.shape
    cell = np.zeros((5, 5), object)
    big, small = [], []
    for i, sl in enumerate(ndi.find_objects(lab)):
        size = (lab[sl] == i + 1).sum()
        if size < 150: continue
        (big if size > 4000 else small).append((i + 1, sl))
    def cell_of(sl):
        cy, cx = (sl[0].start + sl[0].stop) / 2, (sl[1].start + sl[1].stop) / 2
        return min(int(cy / (H / 5)), 4), min(int(cx / (W / 5)), 4)
    def gap(a, b):          # khoảng cách giữa 2 khung bao
        dy = max(a[0].start - b[0].stop, b[0].start - a[0].stop, 0)
        dx = max(a[1].start - b[1].stop, b[1].start - a[1].stop, 0)
        return np.hypot(dx, dy)
    for k, sl in big:
        r, c = cell_of(sl); cell[r, c] = (cell[r, c] or []) + [k]
    # mảnh nhỏ → về sticker lớn có ĐIỂM ẢNH gần nhất (không theo ô lưới / khung bao: tim nhỏ hay nằm sát mép ô)
    bigmask = np.isin(lab, [k for k, _ in big])
    D, (iy, ix) = ndi.distance_transform_edt(~bigmask, return_indices=True)
    nearest = lab[iy, ix]
    cell_by_label = {k: cell_of(sl) for k, sl in big}
    for k, sl in small:
        piece = lab[sl] == k
        dist = D[sl][piece]
        kb = nearest[sl][piece][np.argmin(dist)]
        r, c = cell_by_label[kb]; cell[r, c] = cell[r, c] + [k]
    os.makedirs(OUT, exist_ok=True)
    for idx, name in enumerate(NAMES):
        ids = cell[idx // 5, idx % 5]
        assert ids, name
        mask = np.isin(lab, ids)
        ys, xs = np.nonzero(mask)
        y0, y1 = max(ys.min() - PAD - 10, 0), min(ys.max() + PAD + 11, H)
        x0, x1 = max(xs.min() - PAD - 10, 0), min(xs.max() + PAD + 11, W)
        sub = np.pad(mask[y0:y1, x0:x1], 12)
        sub = ndi.binary_fill_holes(ndi.binary_closing(sub, structure=np.ones((3, 3)), iterations=6))
        if name in THIN_EDGE:  # nét viền xám quá mờ → nới mask để lấy luôn viền trắng (nền ảnh gốc là trắng)
            sub = ndi.binary_fill_holes(ndi.binary_dilation(sub, iterations=THIN_EDGE[name]))
        sub = sub[12:-12, 12:-12]
        m = sub.astype(np.uint8) * 255
        crop = img.crop((x0, y0, x1, y1))
        w, h = crop.size
        big = crop.resize((w * SCALE, h * SCALE), Image.LANCZOS)
        alpha = Image.fromarray(m).resize((w * SCALE, h * SCALE), Image.BILINEAR).filter(ImageFilter.GaussianBlur(0.8))
        big.putalpha(alpha)
        big.save(os.path.join(OUT, name + '.png'), optimize=True)
        print(name, big.size)


if __name__ == '__main__':
    main()
