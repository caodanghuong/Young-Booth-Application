# Bộ sticker "Mimi & Neko" (20 sticker thỏ + mèo) — cắt từ nửa phải tấm ảnh chủ app gửi 14/11/2026:
#   scripts/frame-src/stickers-mimi-neko.png (nửa trái = bộ Love, đã có ở make-stickers-love.py; bỏ nhãn tiêu đề).
#   Sticker nằm sát nhau (viền trắng chạm nhau) → chia vùng dính theo NÉT MỰC gần nhất của từng ô lưới 4×5.
# Chạy:  py scripts/make-stickers-mimi-neko.py   → ghi renderer/stickers/mimi-neko/*.png (rồi đóng gói lại app)
import os
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'stickers-mimi-neko.png')
OUT = os.path.join(HERE, '..', 'renderer', 'stickers', 'mimi-neko')
XS = [985, 1130, 1270, 1400, 1536]          # ranh cột (ảnh gốc 1536×1024)
YS = [60, 252, 422, 598, 772, 960]          # ranh hàng (trên y 60 = nhãn "Mimi & Neko Couple" → bỏ)
SHRINK = 12                                 # hạt giống mực lấy trong ô thu nhỏ (tránh mực ô bên cạnh)
BIG_CLOSE = {'neko-thank-you': 11, 'mimi-neko-bat-ngo': 9, 'mimi-fighting': 7}   # nét hở → khép viền rộng hơn
SCALE, PAD = 3, 6                          # phóng ×3 (~150px/sticker → ~450px)
NAMES = [
    'mimi-neko-coc', 'mimi-neko-banh', 'mimi-thia', 'neko-yeahhh',
    'neko-ca', 'mimi-long-be-ar', 'mimi-go-for-it', 'mimi-ngoi-sao',
    'neko-thank-you', 'mimi-neko-cung-nhau', 'mimi-fighting', 'neko-day-di',
    'mimi-good-night', 'neko-ngoi', 'mimi-tra-sua', 'mimi-tra-sua-cham',
    'mimi-neko-om', 'mimi-hello', 'neko-mu-vang', 'mimi-neko-bat-ngo',
]


def main():
    img = Image.open(SRC).convert('RGB')
    a = np.asarray(img).astype(np.int16)
    H, W = a.shape[:2]
    d = 765 - a.sum(2)
    dark = d > 30
    dark[:YS[0] + 6] = False; dark[:, :XS[0] - 4] = False      # bỏ nhãn tiêu đề + bộ Love bên trái
    solid = ndi.binary_fill_holes(ndi.binary_closing(dark, iterations=2))
    seeds = np.zeros((H, W), np.int32)
    ink = d > 150
    for r in range(5):
        for c in range(4):
            y0, y1, x0, x1 = YS[r] + SHRINK, YS[r + 1] - SHRINK, XS[c] + SHRINK, XS[c + 1] - SHRINK
            seeds[y0:y1, x0:x1][ink[y0:y1, x0:x1]] = r * 4 + c + 1
    _, (iy, ix) = ndi.distance_transform_edt(seeds == 0, return_indices=True)
    owner = np.where(solid, seeds[iy, ix], 0)
    os.makedirs(OUT, exist_ok=True)
    for k, name in enumerate(NAMES, 1):
        m = owner == k
        lab, n = ndi.label(m)
        sizes = ndi.sum(m, lab, range(1, n + 1))
        # giữ mảnh chính + mảnh ở sát nó (≤ 8px: tim / sao / chữ rời); vụn viền của sticker bên cạnh thì bỏ
        main_ = lab == (int(np.argmax(sizes)) + 1)
        near = ndi.distance_transform_edt(~main_) <= 8
        m = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= 60 and (near & (lab == i + 1)).any()])
        ys, xs = np.nonzero(m)
        y0, y1 = max(ys.min() - PAD - 4, 0), min(ys.max() + PAD + 5, H)
        x0, x1 = max(xs.min() - PAD - 4, 0), min(xs.max() + PAD + 5, W)
        sub = np.pad(m[y0:y1, x0:x1], 12)
        sub = ndi.binary_fill_holes(ndi.binary_closing(sub, structure=np.ones((3, 3)), iterations=BIG_CLOSE.get(name, 4)))
        sub = ndi.binary_fill_holes(ndi.binary_dilation(sub, iterations=2))[12:-12, 12:-12]   # viền trắng liền, kín ruột
        crop = img.crop((x0, y0, x1, y1))
        w, h = crop.size
        big = crop.resize((w * SCALE, h * SCALE), Image.LANCZOS)
        alpha = Image.fromarray(sub.astype(np.uint8) * 255).resize((w * SCALE, h * SCALE), Image.BILINEAR)
        big.putalpha(alpha.filter(ImageFilter.GaussianBlur(1.0)))
        big.save(os.path.join(OUT, name + '.png'), optimize=True)
        print(name, big.size)


if __name__ == '__main__':
    main()
