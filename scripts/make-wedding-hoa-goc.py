# Hoa góc màn chờ Wedding (ảnh chủ app gửi 25/11/2026: scripts/frame-src/wedding-hoa-goc.png — cụm hoa cam + lá, hướng góc PHẢI TRÊN).
#   Ảnh đã tách nền nhưng còn viền xanh chanh / vàng chói quanh lá (sót khi tách nền, lộ rõ trên nền sáng)
#   → thay màu viền bằng màu điểm ảnh "sạch" gần nhất, rồi thu nhỏ còn cạnh dài 900px.
# Chạy:  py scripts/make-wedding-hoa-goc.py   → renderer/home/wedding-hoa-goc.png (app lật ảnh bằng CSS cho góc trái trên / phải dưới)
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'wedding-hoa-goc.png')
OUT = os.path.join(HERE, '..', 'renderer', 'home', 'wedding-hoa-goc.png')
MAX_SIDE = 900


def main():
    a = np.asarray(Image.open(SRC).convert('RGBA')).astype(np.int16)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    lime = (g > 185) & (b < 110) & (r < 170)                       # xanh chanh chói
    yellow = (g > 215) & (r > 200) & (b < 120)                     # vàng chói (chấm vàng thật chỉ G ~170–190)
    fringe = (lime | yellow) & (al > 0)
    clean = (al > 200) & ~fringe
    _, (iy, ix) = ndi.distance_transform_edt(~clean, return_indices=True)
    out = a.copy()
    out[fringe, :3] = a[iy[fringe], ix[fringe], :3]
    out[fringe, 3] = (out[fringe, 3] * 0.85).astype(np.int16)
    im = Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')
    im = im.crop(im.getbbox())
    im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    im.save(OUT, optimize=True)
    print('fringe px fixed:', int(fringe.sum()), '->', OUT, im.size)


if __name__ == '__main__':
    main()
