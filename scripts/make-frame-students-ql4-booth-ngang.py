# Khung Dịu Dàng luồng Students "THPT Quỳnh Lưu 4 – Photo Booth" bản NGANG (chủ app 15/11/2026: thiết kế lại để LẤY HẾT ẢNH).
# Tờ 6×4 ngang 1800×1200: cột trái = logo trường · "Trường THPT Quỳnh Lưu 4" · "Photo Booth ♡" · máy ảnh · máy bay giấy +
# "Tuổi trẻ rực rỡ ♡" (cắt từ thiết kế gốc); bên phải = lưới 2×2 ô ĐÚNG 3:2 (ảnh chụp vào trọn, không cắt).
# Bỏ ô QR / trái tim góc dưới phải. Nguồn: scripts/frame-src/students-ql4-capsule-booth.png (khung phải). Thay khung dọc (cùng id).
# Chạy:  py scripts/make-frame-students-ql4-booth-ngang.py [--preview]
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'students-ql4-capsule-booth.png')
OUT_DIR = r'C:\YoungBooth-Frames\flows\students'
FID = 'students-ql4-dd-booth'
CW, CH = 1800, 1200
NAVY, WHITE = (24, 58, 140), (255, 255, 255)
LOGO = (838, 54, 946, 170)
TITLE = (958, 48, 1306, 128)
BOOTH = (1036, 128, 1246, 168)
CAMERA = (1306, 66, 1438, 174)
PLANE = (836, 852, 948, 932)
MOTTO = (968, 870, 1272, 948)


def cut(src, box, fill=False, thr=(18, 60), wash_cut=False, close=0):
    a = np.asarray(src.crop(box)).astype(float)
    ring = np.concatenate([a[:3].reshape(-1, 3), a[-3:].reshape(-1, 3), a[:, :3].reshape(-1, 3), a[:, -3:].reshape(-1, 3)])
    bg = np.median(ring, 0)
    d = np.sqrt(((a - bg) ** 2).sum(-1))
    al = np.clip((d - thr[0]) / (thr[1] - thr[0]), 0, 1)
    v = a.mean(-1); sat = a.max(-1) - a.min(-1)
    pale = np.clip((v - 205) / 20, 0, 1) * np.clip((60 - sat) / 25, 0, 1)   # nền xanh nhạt / mây trắng của thiết kế → trong suốt
    al = np.minimum(al, 1 - pale)
    # vệt màu nước xanh nhạt của nền (dưới logo / sau máy ảnh): xanh vừa, ít bão hoà, ở 35% đáy hộp → bỏ
    wash = (a[..., 2] - a[..., 0] > 25) & (v > 150) & (sat < 120) & (a[..., 1] > 150)
    wash[: int(a.shape[0] * 0.65)] = False
    if wash_cut: al[ndi.binary_dilation(wash, iterations=1)] = 0
    if fill:
        core = al > 0.5
        if close: core = ndi.binary_closing(core, iterations=close)
        al = np.maximum(al, ndi.binary_fill_holes(core).astype(float))
    lab, n = ndi.label(al > 0.3)
    if n:
        sz = ndi.sum(al > 0.3, lab, range(1, n + 1)); big = sz.max()
        edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        drop = [i + 1 for i, s in enumerate(sz) if (i + 1) in edge and s < big * 0.05]
        al[ndi.binary_dilation(np.isin(lab, drop), iterations=2)] = 0
    al = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)))
    return Image.fromarray(np.dstack([a, al]).astype(np.uint8), 'RGBA')


def put(cv, el, scale, cx, y):
    el = el.resize((round(el.width * scale), round(el.height * scale)), Image.LANCZOS)
    cv.alpha_composite(el, (round(cx - el.width / 2), round(y)))
    return el.height


def main():
    src = Image.open(SRC).convert('RGB')
    # nền: gradient xanh nhạt như thiết kế (trên sáng → dưới đậm nhẹ) + quầng trắng mềm
    top, bot = np.array([232, 242, 253.]), np.array([198, 220, 248.])
    t = np.linspace(0, 1, CH)[:, None, None]
    bg = (top * (1 - t) + bot * t) * np.ones((1, CW, 1))
    cv = Image.fromarray(bg.astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(cv)
    d.rectangle([14, 14, CW - 15, CH - 15], outline=(150, 185, 235, 255), width=4)
    # lưới 2×2 ô 3:2 bên phải
    M, G, COL = 46, 26, 420                     # COL = bề rộng cột trái (logo · tên trường · máy ảnh · khẩu hiệu)
    cell_w = (CW - COL - M - G) // 2
    cell_h = round(cell_w / 1.5)
    gx1 = CW - M; gx0 = gx1 - (2 * cell_w + G)
    gy0 = (CH - (2 * cell_h + G)) // 2
    slots = []
    for r in range(2):
        for c in range(2):
            x = gx0 + c * (cell_w + G); y = gy0 + r * (cell_h + G)
            d.rounded_rectangle([x - 12, y - 12, x + cell_w + 11, y + cell_h + 11], radius=30, fill=WHITE + (255,))
            d.rounded_rectangle([x - 6, y - 6, x + cell_w + 5, y + cell_h + 5], radius=26, outline=NAVY + (255,), width=6)
            slots.append(dict(x=x, y=y, w=cell_w, h=cell_h, radius=20))
    # cột trái
    cx0, cx1 = 30, gx0 - 30
    ccx = (cx0 + cx1) / 2; colw = cx1 - cx0
    logo, title, booth, cam, plane, motto = (cut(src, LOGO, True, wash_cut=True), cut(src, TITLE), cut(src, BOOTH, thr=(10, 40)), cut(src, CAMERA, True, close=3),
                                             cut(src, PLANE, True), cut(src, MOTTO))
    st = (colw - 20) / title.width; sb = min(st, (colw - 40) / booth.width); sm = (colw - 20) / motto.width
    parts = [(logo, 1.9, 30), (title, st, 14), (booth, sb, 60), (cam, 1.75, 60), (plane, 1.5, 6), (motto, sm, 0)]
    total = sum(el.height * s + g for el, s, g in parts)
    y = (CH - total) / 2
    for el, s, g in parts:
        y += put(cv, el, s, ccx, y) + g
    a = np.asarray(cv).copy()
    for s in slots:
        m = Image.new('L', (CW, CH), 0)
        ImageDraw.Draw(m).rounded_rectangle([s['x'], s['y'], s['x'] + s['w'] - 1, s['y'] + s['h'] - 1], radius=s['radius'], fill=255)
        a[np.asarray(m) > 127, 3] = 0
    out = Image.fromarray(a, 'RGBA')
    out.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    th = Image.new('RGBA', out.size, (214, 205, 225, 255)); th.alpha_composite(out)
    th.convert('RGB').resize((300, 200), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-45-students-ql4-dd-booth.png'), optimize=True)
    frame = dict(id=FID, name='THPT Quỳnh Lưu 4 – Photo Booth', group='THPT Quỳnh Lưu 4', mode='F', textGroup='chung',
                 background='#dcebfb', showBrand=False, texts=[], canvas=dict(w=CW, h=CH), slots=slots, qr=False,
                 overlay=FID + '.png', thumb=FID + '-thumb.png')
    fj = os.path.join(OUT_DIR, 'frames.json')
    arr = json.load(open(fj, encoding='utf-8'))
    arr = [frame if x.get('id') == FID else x for x in arr]
    with open(fj, 'w', encoding='utf-8') as fh: json.dump(arr, fh, ensure_ascii=False, indent=1)
    print('o anh', cell_w, 'x', cell_h, 'luoi tu x', gx0)


if __name__ == '__main__':
    main()
