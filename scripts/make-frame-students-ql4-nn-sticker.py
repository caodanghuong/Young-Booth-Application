# Khung Ngọt Ngào luồng Students "THPT Quỳnh Lưu 4 – Tuổi trẻ rực rỡ" (chủ app gửi 15/11/2026):
#   scripts/frame-src/students-ql4-nn-sticker.png — 1024×1536 (đúng khổ 4×6 dọc), nền "trong suốt" là Ô CA-RÔ VẼ SẴN
#   (ảnh RGB, không có kênh alpha). Dựng: phóng 1200×1800 → ca-rô trong 2 ô = trong suốt (ảnh vào), ca-rô ngoài viền
#   khung = trắng (giấy in) → mã QR minh hoạ ở góc phải dưới (không trỏ đâu, luồng Students không in QR) xoá, đặt
#   trái tim đỏ (lấy từ chính thiết kế) vào ô trắng đó. Ghi PNG + frames.json (nhóm "THPT Quỳnh Lưu 4").
# Chạy:  py scripts/make-frame-students-ql4-nn-sticker.py [--preview]
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'students-ql4-nn-sticker.png')
OUT_DIR = r'C:\YoungBooth-Frames\flows\students'
FID = 'students-ql4-nn-sticker'
CW, CH = 1200, 1200 * 3 // 2
QR_AREA = (790, 1290, 1005, 1515)     # vùng ô QR (ảnh nguồn)
HEART_AREA = (705, 1320, 790, 1405)   # trái tim đỏ cuối khẩu hiệu "Cùng nhau tỏa sáng" (ảnh nguồn)


def main():
    src = Image.open(SRC).convert('RGB')
    a = np.asarray(src).astype(np.int16).copy()
    # 1) xoá mã QR: điểm tối trong ô QR → trắng
    x0, y0, x1, y1 = QR_AREA
    reg = a[y0:y1, x0:x1]
    dark = reg.max(-1) < 120
    ys, xs = np.nonzero(dark)
    qx0, qy0, qx1, qy1 = xs.min() + x0, ys.min() + y0, xs.max() + x0 + 1, ys.max() + y0 + 1
    qm = np.zeros(a.shape[:2], bool); qm[qy0 - 2:qy1 + 2, qx0 - 2:qx1 + 2] = True
    sat0 = a.max(-1) - a.min(-1)
    qm &= ndi.binary_dilation((sat0 < 40) & (a.max(-1) < 238), iterations=2)   # chấm QR (đen/xám, cả vệt mờ) — giữ viền xanh
    a[qm] = 255
    # trái tim vẽ mới (nét, cùng màu tim trong thiết kế) đặt giữa ô vừa trống
    from PIL import ImageDraw
    import math
    side = int(min(qx1 - qx0, qy1 - qy0) * 0.62); S4 = side * 4
    pts = []
    for i in range(240):
        t = 2 * math.pi * i / 240
        x = 16 * math.sin(t) ** 3; y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append(((x + 17) / 34 * S4, (y + 17) / 34 * S4))
    hi = Image.new('RGBA', (S4, S4), (0, 0, 0, 0)); dh = ImageDraw.Draw(hi)
    dh.polygon(pts, fill=(28, 52, 150, 255)); inner = [((px - S4 / 2) * 0.86 + S4 / 2, (py - S4 / 2) * 0.86 + S4 / 2 + S4 * 0.01) for px, py in pts]
    dh.polygon(inner, fill=(240, 44, 46, 255))
    dh.ellipse([S4 * 0.27, S4 * 0.26, S4 * 0.37, S4 * 0.36], fill=(255, 150, 150, 255))   # điểm sáng
    hc = hi.resize((side, side), Image.LANCZOS)
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    img.alpha_composite(hc, ((qx0 + qx1 - side) // 2, (qy0 + qy1 - side) // 2))
    full = img.convert('RGB').resize((CW, CH), Image.LANCZOS)
    f = np.asarray(full).astype(np.int16)
    # 3) ô ca-rô vẽ sẵn: xám trung tính 150–240 (trắng của khung > 245, xanh của khung có màu)
    v = f.mean(-1); sat = f.max(-1) - f.min(-1)
    cl = (sat <= 12) & (v >= 135) & (v <= 247)                 # giống ô ca-rô xám
    frame = ndi.binary_closing(~cl, iterations=3)
    lab, n = ndi.label(frame)
    sizes = ndi.sum(frame, lab, range(1, n + 1))
    frame = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 20000])   # bỏ vụn (ô ca-rô trắng / vết mờ)
    filled = ndi.binary_fill_holes(frame)
    outside = ~filled                                            # ca-rô ngoài viền khung
    lab, n = ndi.label(filled & ~frame)
    sizes = ndi.sum(filled & ~frame, lab, range(1, n + 1))
    slots, hole = [], np.zeros(cl.shape, bool)
    for k in [i + 1 for i in np.argsort(sizes)[::-1][:2]]:
        m = ndi.binary_fill_holes(lab == k)
        m = m | (ndi.binary_dilation(m, iterations=2) & cl)       # ăn viền khử răng cưa của ca-rô
        hole |= m
        ys, xs = np.nonzero(m)
        slots.append(dict(x=int(xs.min()), y=int(ys.min()), w=int(xs.max() - xs.min() + 1), h=int(ys.max() - ys.min() + 1)))
    slots.sort(key=lambda s: s['y'])
    # 2 ô nghiêng: khung bao chồng nhau → phần ô trên nằm dưới mép trên ô dưới tô màu vạch ngăn (không lấn ảnh)
    s1, s2 = slots
    if s1['y'] + s1['h'] > s2['y']:
        wedge = hole.copy(); wedge[:s2['y']] = False; wedge &= (lab == [i + 1 for i in np.argsort(sizes)[::-1][:2]][int(np.argmin([s['y'] for s in slots]))]) | False
        top = np.zeros_like(hole); top[:s2['y'] + 0] = True
        y_cut = s2['y']
        m1 = hole.copy(); m1[:y_cut] = False
        lab2, _ = ndi.label(hole)
        id1 = lab2[s1['y'] + s1['h'] // 2, s1['x'] + s1['w'] // 2]
        w = (lab2 == id1); w[:y_cut] = False
        hole &= ~w; f[w] = (250, 252, 255)
        s1['h'] = y_cut - s1['y']
    out_m = outside | (ndi.binary_dilation(outside, iterations=2) & cl)   # ca-rô ngoài khung → trắng
    f2 = f.copy(); f2[out_m] = 255
    rgba = Image.fromarray(np.dstack([f2, np.where(hole, 0, 255)]).astype(np.uint8), 'RGBA')
    os.makedirs(OUT_DIR, exist_ok=True)
    rgba.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    th = Image.new('RGBA', rgba.size, (214, 205, 225, 255)); th.alpha_composite(rgba)
    th.convert('RGB').resize((200, 300), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-43-students-ql4-nn-sticker.png'), optimize=True)
    frame = dict(id=FID, name='THPT Quỳnh Lưu 4 – Tuổi trẻ rực rỡ', group='THPT Quỳnh Lưu 4', mode='B', textGroup='chung',
                 background='#ffffff', showBrand=False, texts=[], canvas=dict(w=CW, h=CH), slots=slots, qr=False,
                 overlay=FID + '.png', thumb=FID + '-thumb.png')
    fj = os.path.join(OUT_DIR, 'frames.json')
    arr = json.load(open(fj, encoding='utf-8')) if os.path.exists(fj) else []
    arr = [x for x in arr if x.get('id') != FID] + [frame]
    json.dump(arr, open(fj, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps([dict(s, ratio=round(s['w'] / s['h'], 2)) for s in slots]))


if __name__ == '__main__':
    main()
