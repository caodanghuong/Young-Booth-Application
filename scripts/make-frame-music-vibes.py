# Khung Dịu Dàng "Âm Nhạc – Good Vibes" — dựng PNG khung 1800×1200 (tờ 6×4 ngang, lưới 2×2) từ ảnh thiết kế đã đúng 3:2.
#   Nguồn: scripts/frame-src/music-vibes.png (1536×1024, 4 ô xám ~652×440).
#   Viền thiết kế quá hẹp cho QR → (theo chủ app 14/11/2026) bỏ hộp băng cassette ở góc dưới phải: tô ruột nhãn dán
#   thành màu kem (giữ viền nhãn) → QR do app vẽ lên đúng chỗ đó. Logo nhỏ trên đường nét đứt giữa dải dưới.
# Chạy:  py scripts/make-frame-music-vibes.py [--preview]
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'music-vibes.png')
OUT_DIR = r'C:\YoungBooth-Frames\std'
FID = 'F-music-vibes'
CW, CH = 1800, 1200
CASSETTE_INNER = (1386, 886, 1517, 998)     # ruột nhãn cassette (ảnh nguồn) — tô kem, giữ viền nhãn
CREAM_SAMPLE = (1383, 905, 1386, 975)       # dải viền kem bên trái của nhãn → màu tô


def blank_cassette(img):
    a = np.asarray(img).astype(np.int16)
    x0, y0, x1, y1 = CASSETTE_INNER
    sx0, sy0, sx1, sy1 = CREAM_SAMPLE
    samp = a[sy0:sy1, sx0:sx1].reshape(-1, 3)
    samp = samp[samp.sum(1) > np.percentile(samp.sum(1), 60)]  # phần sáng nhất = viền kem (bỏ bóng / mép tối)
    cream = tuple(int(v) for v in np.median(samp, axis=0))
    out = img.copy()
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle(CASSETTE_INNER, radius=8, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.2))
    out.paste(Image.new('RGB', img.size, cream), (0, 0), m)
    return out


def main():
    full = blank_cassette(Image.open(SRC).convert('RGB')).resize((CW, CH), Image.LANCZOS)
    arr = np.asarray(full).astype(np.int16)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    neutral = (abs(r - g) < 9) & (abs(g - b) < 9)
    core = neutral & (r > 95) & (r < 155)                    # ô xám ~120
    lab, _ = ndi.label(core)
    slots = []
    for i, sl in enumerate(ndi.find_objects(lab)):
        if (lab[sl] == i + 1).sum() < 200000: continue
        slots.append(dict(x=sl[1].start - 3, y=sl[0].start - 3, w=sl[1].stop - sl[1].start + 6, h=sl[0].stop - sl[0].start + 6))
    slots.sort(key=lambda s: (round(s['y'] / 100), s['x']))  # trái→phải, trên→dưới
    assert len(slots) == 4, slots
    m = np.asarray(Image.fromarray(((neutral & (r > 85) & (r < 175)) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    hole = np.zeros(m.shape, bool)
    for s in slots:
        hole[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']] = m[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']]
    rgba = Image.fromarray(np.dstack([np.asarray(full), np.where(hole, 0, 255).astype(np.uint8)]), 'RGBA')
    os.makedirs(OUT_DIR, exist_ok=True)
    rgba.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    th = Image.new('RGBA', rgba.size, (214, 205, 225, 255)); th.alpha_composite(rgba)
    th.convert('RGB').resize((300, 200), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-32-music-vibes.png'), optimize=True)
    k = CW / 1536
    x0, y0, x1, y1 = CASSETTE_INNER
    print(json.dumps(dict(slots=slots, cassette_target=[round(x0 * k), round(y0 * k), round(x1 * k), round(y1 * k)]), ensure_ascii=False))


if __name__ == '__main__':
    main()
