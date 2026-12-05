# 2 khung luồng Students "THPT Quỳnh Lưu 4" trong CÙNG 1 ảnh (chủ app gửi 15/11/2026, scripts/frame-src/students-ql4-capsule-booth.png):
#   capsule — trái, "Photo Capsule" 1 ô        → Khoảnh Khắc (A)
#   booth   — phải, "Photo Booth" lưới 2×2     → Dịu Dàng (F)
#   Cả 2 khung DỌC (tờ 4×6 đứng 1200×1800) — khung ghi đè canvas, máy in tự xoay. Nền "trong suốt" là Ô CA-RÔ VẼ SẴN.
# Dựng: cắt từng khung → nhận ô ảnh theo đường viền xanh đậm (vùng kín bên trong có vân ca-rô) → xoá mã QR minh hoạ
#   (luồng Students không in QR) thay trái tim → chèn hàng giữa ô (cạnh ô thẳng nên liền) cho đúng tỉ lệ 2:3 →
#   phóng 1200×1800, đục ô trong suốt. Ghi PNG + frames.json (nhóm "THPT Quỳnh Lưu 4").
# Chạy:  py scripts/make-frame-students-ql4-capsule.py [--preview]
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'students-ql4-capsule-booth.png')
OUT_DIR = r'C:\YoungBooth-Frames\flows\students'
CW, CH = 1200, 1800
FRAMES = [
    dict(key='capsule', box=(70, 35, 750, 977), n=1, mode='A', fid='students-ql4-kk-capsule',
         name='THPT Quỳnh Lưu 4 – Photo Capsule', preview='khung-44-students-ql4-kk-capsule.png', bg='#fdf3d8', radius=2),
    dict(key='booth', box=(812, 35, 1460, 983), n=4, mode='F', fid='students-ql4-dd-booth',
         name='THPT Quỳnh Lưu 4 – Photo Booth', preview='khung-45-students-ql4-dd-booth.png', bg='#dcebfb', radius=16),
]


def heart(side):
    S4 = side * 4; pts = []
    for i in range(240):
        t = 2 * math.pi * i / 240
        x = 16 * math.sin(t) ** 3; y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append(((x + 17) / 34 * S4, (y + 17) / 34 * S4))
    im = Image.new('RGBA', (S4, S4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon(pts, fill=(28, 52, 150, 255))
    d.polygon([((px - S4 / 2) * 0.86 + S4 / 2, (py - S4 / 2) * 0.86 + S4 / 2 + S4 * 0.01) for px, py in pts], fill=(240, 44, 46, 255))
    d.ellipse([S4 * 0.27, S4 * 0.26, S4 * 0.37, S4 * 0.36], fill=(255, 150, 150, 255))
    return im.resize((side, side), Image.LANCZOS)


def build(F, preview):
    a = np.asarray(Image.open(SRC).convert('RGB').crop(F['box'])).astype(np.int16).copy()
    H, W = a.shape[:2]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    sat = a.max(-1) - a.min(-1); v = a.mean(-1)
    # ô ảnh: vùng kín trong đường viền xanh đậm, bên trong có vân ca-rô (ô xám ~229 xen ô ~253)
    navy = (b > 100) & (r < 110) & (b - r > 60)
    # ô ảnh = vùng có vân ca-rô dày (ô xám ~229 xen ô ~253); mã QR che góc ô làm hở viền nên không nhận theo vùng kín được
    darkcell = (sat <= 10) & (v > 215) & (v < 242)
    dens = ndi.uniform_filter(darkcell.astype(float), 21)
    core = ndi.binary_opening(dens > 0.15, iterations=4)
    core = ndi.binary_erosion(core, iterations=16)   # lõi nằm hẳn trong ô (bộ lọc mật độ làm lõi lan qua viền) + tách 2 ô sát nhau
    lab, n = ndi.label(core)
    sz = ndi.sum(core, lab, range(1, n + 1))
    cands = [(sz[i], ndi.find_objects(lab)[i], i + 1) for i in np.argsort(sz)[::-1][:F['n']]]
    hm_img = Image.new('L', (W, H), 0); dhm = ImageDraw.Draw(hm_img)
    for _, sl, k in cands:   # từ lõi ca-rô đi ra từng cạnh tới khi gặp đường viền xanh → hình chữ nhật bo góc đúng ô
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        my0, my1, mx0, mx1 = y0 + (y1 - y0) // 4, y1 - (y1 - y0) // 4, x0 + (x1 - x0) // 4, x1 - (x1 - x0) // 4
        L = x0
        while L > 0 and navy[my0:my1, L - 1].mean() < 0.5: L -= 1
        R = x1
        while R < W - 1 and navy[my0:my1, R].mean() < 0.5: R += 1
        T = y0
        while T > 0 and navy[T - 1, mx0:mx1].mean() < 0.5: T -= 1
        B = y1
        while B < H - 1 and navy[B, mx0:mx1].mean() < 0.5: B += 1
        dhm.rounded_rectangle([L - 1, T - 1, R, B], radius=F.get('radius', 14), fill=255)
    hole = (np.asarray(hm_img) > 0) & ~navy
    # mã QR minh hoạ (góc phải dưới) → ô trắng sạch + trái tim; ô QR che góc ô ảnh như thiết kế (không đục)
    qr = np.zeros((H, W), bool); qr[int(H * 0.8):, int(W * 0.72):] = True
    dark = qr & (a.max(-1) < 110)
    ys, xs = np.nonzero(dark)
    qx0, qy0, qx1, qy1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    qm = np.zeros((H, W), bool); qm[qy0 - 3:qy1 + 3, qx0 - 3:qx1 + 3] = True
    tile = ndi.binary_dilation(qm, iterations=8)
    hole &= ~tile                                   # ô QR che góc ô ảnh như thiết kế
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    ImageDraw.Draw(img).rounded_rectangle([qx0 - 9, qy0 - 9, qx1 + 8, qy1 + 8], radius=12, fill=(255, 255, 255, 255),
                                          outline=(214, 226, 243, 255), width=2)   # ô trắng sạch thay mã QR
    side =int(min(qx1 - qx0, qy1 - qy0) * 0.66)
    img.alpha_composite(heart(side), ((qx0 + qx1 - side) // 2, (qy0 + qy1 - side) // 2))
    a = np.asarray(img.convert('RGB')).astype(np.int16)
    # chèn hàng giữa ô cho đúng tỉ lệ 2:3 (cạnh ô thẳng → chép 1 hàng nhiều lần vẫn liền)
    need = int(round(W * 1.5)) - H
    rows = sorted({(sl[0].start + sl[0].stop) // 2 for _, sl, _ in cands})
    per = [need // len(rows) + (1 if i < need % len(rows) else 0) for i in range(len(rows))]
    for y, k in sorted(zip(rows, per), reverse=True):
        if k <= 0: continue
        a = np.concatenate([a[:y], np.repeat(a[y:y + 1], k, axis=0), a[y:]], axis=0)
        hole = np.concatenate([hole[:y], np.repeat(hole[y:y + 1], k, axis=0), hole[y:]], axis=0)
    full = Image.fromarray(a.astype(np.uint8)).resize((CW, CH), Image.LANCZOS)
    hm = np.asarray(Image.fromarray((hole * 255).astype(np.uint8)).resize((CW, CH), Image.LANCZOS)) > 127
    f = np.asarray(full).astype(np.int16)
    # ca-rô sót ngoài khung (góc bo) → trắng
    fs = f.max(-1) - f.min(-1)
    outside = ndi.binary_fill_holes(~((fs <= 10) & (f.mean(-1) > 200)) | hm) == False
    f[outside] = 255
    lab2, _ = ndi.label(hm)
    slots = []
    for sl in ndi.find_objects(lab2):
        if (sl[0].stop - sl[0].start) * (sl[1].stop - sl[1].start) < 20000: continue
        slots.append(dict(x=sl[1].start, y=sl[0].start, w=sl[1].stop - sl[1].start, h=sl[0].stop - sl[0].start))
    slots.sort(key=lambda s: (round(s['y'] / 200), s['x']))
    rgba = Image.fromarray(np.dstack([f, np.where(hm, 0, 255)]).astype(np.uint8), 'RGBA')
    os.makedirs(OUT_DIR, exist_ok=True)
    rgba.save(os.path.join(OUT_DIR, F['fid'] + '.png'), optimize=True)
    th = Image.new('RGBA', rgba.size, (214, 205, 225, 255)); th.alpha_composite(rgba)
    th.convert('RGB').resize((200, 300), Image.LANCZOS).save(os.path.join(OUT_DIR, F['fid'] + '-thumb.png'), optimize=True)
    if preview:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', F['preview']), optimize=True)
    frame = dict(id=F['fid'], name=F['name'], group='THPT Quỳnh Lưu 4', mode=F['mode'], textGroup='chung',
                 background=F['bg'], showBrand=False, texts=[], canvas=dict(w=CW, h=CH), slots=slots, qr=False,
                 paper='4x6', noRotate=False, overlay=F['fid'] + '.png', thumb=F['fid'] + '-thumb.png')
    fj = os.path.join(OUT_DIR, 'frames.json')
    arr = json.load(open(fj, encoding='utf-8')) if os.path.exists(fj) else []
    arr = [x for x in arr if x.get('id') != F['fid']] + [frame]
    json.dump(arr, open(fj, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(F['key'], 'chen', need, json.dumps([dict(s, ratio=round(s['w'] / s['h'], 2)) for s in slots]))


if __name__ == '__main__':
    for F in FRAMES: build(F, '--preview' in sys.argv)
