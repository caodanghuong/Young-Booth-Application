# Bộ sticker "Journal" (scrapbook) — cắt từ ảnh chủ app gửi 14/11/2026: scripts/frame-src/stickers-journal.png (31 sticker rời).
#   KHÔNG lấy 9 sticker: Hello Kitty (nhân vật Sanrio), "Stray Kids" (tên nhóm nhạc), "Magic Shop Gloss" (nhãn sản phẩm),
#   và 6 sticker thông tin của một sự kiện khác (tiêu đề "kpop junk journal night", ngày giờ, địa chỉ cửa hàng thật, giá vé,
#   "ITC Journal Club", "Bring your journal") — in lên ảnh khách sẽ sai thông tin / lộ địa chỉ.
# Chạy:  py scripts/make-stickers-journal.py   → ghi renderer/stickers/journal/*.png (rồi đóng gói lại app)
import os
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'stickers-journal.png')
OUT = os.path.join(HERE, '..', 'renderer', 'stickers', 'journal')
SCALE, PAD = 2, 6
# tên ← tâm (x, y) gần đúng của sticker trên ảnh nguồn 1536×1024
PICK = {
    'tim-thien-than': (565, 93), 'no-caro-xanh': (814, 101), 'tem-love': (1025, 103), 'bang-dinh-caro': (1245, 110),
    'hoa-nut-hong': (1443, 92), 'sao-vang': (1464, 238), 'cherry': (811, 275), 'sao-hong-cham-bi': (1009, 284),
    'bias': (1261, 278), 'moi-son': (128, 475), 'phong-bi-tim': (395, 467), 'love-you-giay': (630, 471),
    'kep-giay': (1451, 434), 'sao-k-pop': (819, 653), 'bang-cassette': (1038, 658), 'hop-sua-gau': (1254, 654),
    'hoa-trang': (1434, 630), 'vai-ngoi-sao': (114, 884), 'gau-bong': (304, 874), 'nut-sao-hong': (730, 867),
    'dia-cd': (924, 861), 'gau-xanh': (1468, 822),
}


def main():
    img = Image.open(SRC).convert('RGB')
    a = np.asarray(img).astype(np.int16)
    H, W = a.shape[:2]
    dark = (765 - a.sum(2)) > 30
    solid = ndi.binary_fill_holes(ndi.binary_closing(dark, iterations=2))
    lab, n = ndi.label(solid)
    objs = [(i + 1, sl) for i, sl in enumerate(ndi.find_objects(lab)) if (lab[sl] == i + 1).sum() > 3000]
    os.makedirs(OUT, exist_ok=True)
    used = set()
    for name, (cx, cy) in PICK.items():
        k, sl = min(objs, key=lambda o: ((o[1][1].start + o[1][1].stop) / 2 - cx) ** 2 + ((o[1][0].start + o[1][0].stop) / 2 - cy) ** 2)
        assert k not in used, name
        used.add(k)
        y0, y1 = max(sl[0].start - PAD, 0), min(sl[0].stop + PAD, H)
        x0, x1 = max(sl[1].start - PAD, 0), min(sl[1].stop + PAD, W)
        sub = np.pad(lab[y0:y1, x0:x1] == k, 12)
        sub = ndi.binary_fill_holes(ndi.binary_closing(sub, structure=np.ones((3, 3)), iterations=4))[12:-12, 12:-12]
        crop = img.crop((x0, y0, x1, y1))
        w, h = crop.size
        big = crop.resize((w * SCALE, h * SCALE), Image.LANCZOS)
        alpha = Image.fromarray(sub.astype(np.uint8) * 255).resize((w * SCALE, h * SCALE), Image.BILINEAR)
        big.putalpha(alpha.filter(ImageFilter.GaussianBlur(0.8)))
        big.save(os.path.join(OUT, name + '.png'), optimize=True)
        print(name, big.size)


if __name__ == '__main__':
    main()
