# Khung Khoảnh Khắc "Hoa Hồng Xanh" — DỰNG LẠI khung ngang 1800×1200 (ô ảnh 3:2) từ thiết kế polaroid vuông.
#   Nguồn: scripts/frame-src/blue-roses.png (1211×1299, ô ~1:1) — không vừa tờ ngang nên KHÔNG phóng nguyên khung:
#   tách từng nhóm hoạ tiết (nơ, cụm hoa hồng, chuỗi ngọc trai, tim, sao) khỏi nền giấy rồi xếp lại quanh ô 3:2.
#   Bỏ chữ giữ chỗ "Name Booth" — chỗ đó dành cho logo + QR (app vẽ).
# Chạy:  py scripts/make-frame-blue-roses.py [--preview]
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'blue-roses.png')
OUT_DIR = r'C:\YoungBooth-Frames\std'
FID = 'A-blue-roses'
CW, CH = 1800, 1200
BG = (251, 250, 249)                    # nền giấy cẩm thạch của thiết kế
NAVY = (52, 74, 120, 255)
SLOT = dict(x=210, y=115, w=1380, h=920)
OUTER = (22, 22, CW - 22, CH - 22)      # viền ngoài mảnh
S = 1.25                                # tỉ lệ phóng hoạ tiết

# (hộp nguồn x0, y0, x1, y1) → (x, y đích, tỉ lệ). Thứ tự = thứ tự vẽ (sau đè trước).
PIECES = [
    # viền trên
    ((248, 0, 532, 96), (430, 0, S)),            # cụm hoa hồng trái + sao
    ((575, 12, 932, 92), (840, 10, S)),          # tim + chuỗi ngọc trai
    ((852, 0, 1076, 96), (1300, 0, S)),          # cụm hoa hồng phải + sao
    ((1078, 24, 1182, 118), (1598, 30, S, True)),  # tim góc trên phải (nét chạy sát viền ô cũ)
    ((1145, 78, 1200, 142), (1712, 135, S)),     # sao lấp lánh
    # viền phải
    ((1129, 160, 1197, 345), (1642, 215, S)),    # nụ hồng
    ((1150, 354, 1192, 396), (1666, 455, S)),    # ngọc trai
    ((1112, 392, 1197, 568), (1626, 520, S)),    # hoa hồng
    ((1128, 658, 1197, 740), (1645, 760, S)),    # tim
    # viền trái
    ((28, 422, 62, 456), (70, 560, S)),          # sao lấp lánh
    ((22, 470, 90, 552), (52, 600, S)),          # tim
    ((48, 740, 88, 780), (74, 725, S)),          # ngọc trai
    # dải dưới
    ((290, 1128, 528, 1268), (735, 1034, 1.0)),  # tim + sao + chuỗi ngọc trai
    ((505, 1102, 655, 1272), (996, 1010, 0.95)), # cụm hoa hồng giữa
    ((1116, 1140, 1176, 1208), (1400, 1078, 1.0)),  # tim nhỏ
    # góc (vẽ sau cùng, đè lên ô ảnh như bản gốc)
    ((1148, 995, 1197, 1140), (1660, 880, S)),   # sao + hoa hồng góc dưới phải (bỏ lá cụt đè lên ô cũ)
    ((1118, 1205, 1197, 1271), (1652, 1080, S)), # hoa hồng đáy phải
    ((18, 998, 290, 1272), (24, 815, S)),        # cụm hoa hồng góc dưới trái
    ((17, 0, 305, 432), (35, 4, S)),             # nơ + dải ruy băng
]


def sticker(src, box, plain=False):
    """Cắt 1 nhóm hoạ tiết, alpha theo độ khác với nền giấy; bỏ ô xám + 2 đường viền xanh cũ.
    plain=True: không dò đường kẻ (nét vẽ tay chạy sát đường viền) — chỉ bỏ phần nằm trong ô cũ (x ≤ 1128, y ≥ 90)."""
    x0, y0, x1, y1 = box
    a = np.asarray(src.crop(box)).astype(np.float64)
    d = np.sqrt(((a - np.array(BG)) ** 2).sum(-1))
    alpha = np.clip((d - 14) / 26, 0, 1)                         # vân cẩm thạch nhạt (d < 14) → trong suốt
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    gray = (abs(r - g) < 10) & (abs(g - b) < 10) & (r > 120) & (r < 205) & (xx >= 92) & (xx <= 1127) & (yy >= 90) & (yy <= 1099)
    navy = (b - r > 30) & (r < 160)
    # 2 đường viền cũ: chỉ xoá điểm "giống đường kẻ" — xanh đậm nối dài theo hướng đường kẻ và KHÔNG có nét cắt ngang
    # (chỗ nét tim / sao đè lên đường kẻ được giữ lại).
    def sh(m, dy, dx):
        return np.roll(np.roll(m, dy, 0), dx, 1)
    soft = (b - r > 12) & (r < 225)                                 # cả viền khử răng cưa nhạt
    hline = soft & sh(navy, 0, 4) & sh(navy, 0, -4) & ~sh(navy, 5, 0) & ~sh(navy, -5, 0)
    vline = soft & sh(navy, 4, 0) & sh(navy, -4, 0) & ~sh(navy, 0, 5) & ~sh(navy, 0, -5)
    near_h = (abs(yy - 92) <= 3) | (abs(yy - 1097) <= 3) | (abs(yy - 1274) <= 3)
    near_v = (abs(xx - 94) <= 3) | (abs(xx - 1125) <= 3) | (abs(xx - 14) <= 3) | (abs(xx - 1201) <= 3)
    alpha[gray] = 0
    if plain:
        alpha[(xx <= 1128) & (yy >= 90)] = 0
    else:
        core = (hline & near_h) | (vline & near_v)
        wide = np.asarray(Image.fromarray((core * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
        alpha[core | (wide & soft & (near_h | near_v))] = 0         # cả viền khử răng cưa nhạt 2 bên đường kẻ
    alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))) / 255.0
    # mờ dần 8px ở mép hộp cắt → hoạ tiết bị hộp cắt ngang không lộ đường thẳng
    h, w = alpha.shape
    ry = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None]; rx = np.minimum(np.arange(w), np.arange(w)[::-1])[None, :]
    alpha = alpha * np.clip(np.minimum(ry, rx) / 8.0, 0, 1)
    rgba = np.dstack([a, alpha * 255]).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def marble(w, h, seed=7):
    """Nền giấy trắng ngà, vân mờ rất nhẹ."""
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h // 8 + 1, w // 8 + 1)).astype(np.float32)
    n = np.asarray(Image.fromarray(n, 'F').resize((w, h), Image.BICUBIC))
    base = np.array(BG, np.float32)[None, None, :] + n[..., None] * np.array([1.6, 1.6, 1.2], np.float32)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert('RGBA')


def main():
    src = Image.open(SRC).convert('RGB')
    canvas = marble(CW, CH)
    d = ImageDraw.Draw(canvas)
    d.rectangle(OUTER, outline=NAVY, width=3)
    s = SLOT
    d.rectangle((s['x'] - 3, s['y'] - 3, s['x'] + s['w'] + 2, s['y'] + s['h'] + 2), outline=NAVY, width=3)
    # ô ảnh trong suốt (hoạ tiết góc vẽ sau vẫn đè lên ảnh như thiết kế gốc)
    arr = np.asarray(canvas).copy(); arr[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w'], 3] = 0
    canvas = Image.fromarray(arr, 'RGBA')
    for box, (x, y, k, *opt) in PIECES:
        st = sticker(src, box, plain=bool(opt and opt[0]))
        if k != 1:
            st = st.resize((round(st.width * k), round(st.height * k)), Image.LANCZOS)
        canvas.alpha_composite(st, (x, y))
    os.makedirs(OUT_DIR, exist_ok=True)
    canvas.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    th = Image.new('RGBA', canvas.size, (214, 205, 225, 255)); th.alpha_composite(canvas)
    th.convert('RGB').resize((300, 200), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-31-blue-roses.png'), optimize=True)
    print(json.dumps(dict(slot=s), ensure_ascii=False))


if __name__ == '__main__':
    main()
