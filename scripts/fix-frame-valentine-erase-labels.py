# Khung Nhật Ký "Valentine Ca-rô" (luồng Normal, C:\YoungBooth-Frames\std\C-valentine.png): xoá 4 dòng chữ dưới ô ảnh
# ("ai hay đói hơn ?", "ai hay ghen hơn ?", "ai là boss ?", "ai dễ khóc hơn ?") — chủ app 15/11/2026. Giữ thanh nhãn giấy
# + hình trang trí (tim, phong bì, cherry, vương miện…). Sửa tại chỗ PNG (đã có bản lưu std-backup-20261115).
# Chạy:  py scripts/fix-frame-valentine-erase-labels.py
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

P = r'C:\YoungBooth-Frames\std\C-valentine.png'
GAPS = [(377, 433), (733, 788), (1072, 1129), (1438, 1500)]   # khoảng giữa các ô (dải trái; dải phải giống hệt)
X0, X1 = 130, 470                                              # khúc giữa thanh nhãn — tránh hình trang trí 2 đầu


def blur(a, r):
    return ndi.uniform_filter(a, size=(2 * r + 1, 2 * r + 1) + (() if a.ndim == 2 else (1,)), mode='nearest')


def main():
    im = Image.open(P).convert('RGBA'); a = np.asarray(im).astype(np.float64)
    rgb = a[..., :3]
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    ink = (r - g > 50) & (g < 170) & (a[..., 3] > 200)
    mask = np.zeros(ink.shape, bool)
    for y0, y1 in GAPS:
        for off in (0, 600):
            reg = np.zeros_like(mask); reg[y0:y1, X0 + off:X1 + off] = True
            m = ink & reg
            # chỉ nét CHỮ: bỏ đường viền đỏ dài của thanh nhãn (thành phần rộng > 60% khúc)
            lab, n = ndi.label(ndi.binary_dilation(m, iterations=1))
            for i, sl in enumerate(ndi.find_objects(lab)):
                if (sl[1].stop - sl[1].start) > 0.6 * (X1 - X0) or (sl[0].stop - sl[0].start) < 3: continue
                if sl[1].start <= X0 + off + 1 or sl[1].stop >= X1 + off - 1: continue   # chạm mép khúc = hình trang trí (vòng tim…), không phải chữ
                mask |= (lab == i + 1)
    mask = ndi.binary_dilation(mask, iterations=2)
    keep = (~mask).astype(np.float64); out = rgb.copy(); todo = mask.copy()
    for rad in (3, 6, 12, 24):
        den = blur(keep, rad)
        fill = blur(out * keep[..., None], rad) / np.maximum(den, 1e-6)[..., None]
        ok = todo & (den > 0.05)
        out[ok] = fill[ok]; keep = np.maximum(keep, ok.astype(np.float64)); todo &= ~ok
    a[..., :3] = out
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA').save(P, optimize=True)
    th = Image.new('RGBA', im.size, (214, 205, 225, 255)); th.alpha_composite(Image.open(P).convert('RGBA'))
    th.convert('RGB').resize((200, 300), Image.LANCZOS).save(P.replace('.png', '-thumb.png'), optimize=True)
    print('xoa', int(mask.sum()), 'diem anh')


if __name__ == '__main__':
    main()
