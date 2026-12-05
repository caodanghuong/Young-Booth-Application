# Khung Khoảnh Khắc luồng Students "THPT Quỳnh Lưu 4 – Photo Capsule" bản NGANG (chủ app 15/11/2026: dựng thiết kế dọc
# thành khung ngang, bỏ trái tim / ô QR ở góc dưới phải). Tờ 6×4 ngang 1800×1200:
#   cột trái — logo trường · "Trường THPT Quỳnh Lưu 4" · "Photo Capsule ♡" · máy ảnh (cắt từ thiết kế gốc, tách khỏi nền);
#   bên phải — thẻ kiểu bài đăng: thanh "Niên khóa: 2025 – 2026 ··· " · ô ảnh 3:2 lớn · thanh "♡ ♡ ✈ | Lưu giữ thanh xuân ♡".
# Nguồn: scripts/frame-src/students-ql4-capsule-booth.png (khung trái, toạ độ ảnh 1536×1024). Thay khung dọc cũ (cùng id).
# Chạy:  py scripts/make-frame-students-ql4-capsule-ngang.py [--preview]
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'students-ql4-capsule-booth.png')
OUT_DIR = r'C:\YoungBooth-Frames\flows\students'
FID = 'students-ql4-kk-capsule'
CW, CH = 1800, 1200
CREAM, PANEL, NAVY, WHITE = (253, 243, 216), (205, 222, 250), (22, 45, 104), (255, 255, 255)
# chi tiết trong ảnh nguồn (x0, y0, x1, y1)
LOGO = (114, 70, 240, 189)
TITLE = (250, 66, 612, 164)
CAPSULE = (248, 164, 558, 228)
CAMERA = (596, 108, 702, 230)
BAR_L = (126, 243, 482, 294)
BAR_R = (598, 258, 670, 284)
FOOT = (128, 870, 578, 930)


def cut(src, box, bg, fill=False, thr=(18, 60)):
    """Cắt chi tiết khỏi nền màu bg (khác màu nền → hiện; viền mềm). fill=True: lấp kín lòng (logo nền trắng)."""
    a = np.asarray(src.crop(box)).astype(float)
    d = np.sqrt(((a - np.array(bg, float)) ** 2).sum(-1))
    al = np.clip((d - thr[0]) / (thr[1] - thr[0]), 0, 1)
    if fill: al = np.maximum(al, ndi.binary_fill_holes(al > 0.5).astype(float))
    lab, n = ndi.label(al > 0.3)   # bỏ mảnh vụn bị cắt dở ở mép hộp (tia vàng của chi tiết bên cạnh)
    if n:
        sz = ndi.sum(al > 0.3, lab, range(1, n + 1)); big = sz.max()
        edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        drop = [i + 1 for i, s in enumerate(sz) if (i + 1) in edge and s < big * 0.05]
        al[ndi.binary_dilation(np.isin(lab, drop), iterations=2)] = 0
    al = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)))
    return Image.fromarray(np.dstack([a, al]).astype(np.uint8), 'RGBA')


def local_bg(src, box):
    a = np.asarray(src.crop(box)).astype(int)
    ring = np.concatenate([a[:3].reshape(-1, 3), a[-3:].reshape(-1, 3), a[:, :3].reshape(-1, 3), a[:, -3:].reshape(-1, 3)])
    return tuple(int(v) for v in np.median(ring, 0))


def put(canvas, el, scale, cx=None, x=None, y=0):
    el = el.resize((round(el.width * scale), round(el.height * scale)), Image.LANCZOS)
    px = round(cx - el.width / 2) if cx is not None else x
    canvas.alpha_composite(el, (px, round(y)))
    return el.size


def main():
    src = Image.open(SRC).convert('RGB')
    panel = local_bg(src, (300, 226, 520, 236))   # nền xanh nhạt giữa chữ 'Photo Capsule' và thẻ bài đăng
    cv = Image.new('RGBA', (CW, CH), CREAM + (255,))
    d = ImageDraw.Draw(cv)
    M = 34
    d.rectangle([M, M, CW - 1 - M, CH - 1 - M], fill=panel + (255,), outline=NAVY + (255,), width=6)
    # ---- thẻ bài đăng (bên phải) ----
    BAR, FOOTH, PAD = 74, 74, 18
    card_h = CH - 2 * M - 2 * 44
    slot_h = card_h - BAR - FOOTH - 2 * 6
    slot_w = round(slot_h * 1.5)
    card_w = slot_w + 2 * PAD
    cx1 = CW - M - 44; cx0 = cx1 - card_w
    cy0 = M + 44; cy1 = cy0 + card_h
    d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=34, fill=WHITE + (255,), outline=NAVY + (255,), width=6)
    sx0, sy0 = cx0 + PAD, cy0 + BAR + 6
    d.rectangle([sx0 - 6, sy0 - 6, sx0 + slot_w + 5, sy0 + slot_h + 5], outline=NAVY + (255,), width=6)
    bar_l = cut(src, BAR_L, WHITE)
    k = (BAR - 18) / bar_l.height
    put(cv, bar_l, k, x=cx0 + 30, y=cy0 + 9)
    bar_r = cut(src, BAR_R, WHITE)
    w, _ = bar_r.size
    put(cv, bar_r, k, x=round(cx1 - 34 - w * k), y=cy0 + (BAR - bar_r.height * k) / 2 + 2)
    foot = cut(src, FOOT, WHITE)
    put(cv, foot, (FOOTH - 16) / foot.height, x=cx0 + 30, y=sy0 + slot_h + 6 + 8)
    # ---- cột trái ----
    colx0, colx1 = M + 20, cx0 - 20
    ccx = (colx0 + colx1) / 2
    colw = colx1 - colx0
    logo = cut(src, LOGO, local_bg(src, LOGO), fill=True)
    title = cut(src, TITLE, local_bg(src, TITLE))
    cap = cut(src, CAPSULE, local_bg(src, CAPSULE))
    cam = cut(src, CAMERA, local_bg(src, CAMERA), fill=True)
    st = min(1.0, (colw - 10) / title.width); sc = min(1.0, (colw - 10) / cap.width)
    hs = [logo.height * 1.55, title.height * st, cap.height * sc, cam.height * 1.45]
    gaps = [34, 10, 40]
    y = (CH - (sum(hs) + sum(gaps))) / 2
    put(cv, logo, 1.55, cx=ccx, y=y); y += hs[0] + gaps[0]
    put(cv, title, st, cx=ccx, y=y); y += hs[1] + gaps[1]
    put(cv, cap, sc, cx=ccx, y=y); y += hs[2] + gaps[2]
    put(cv, cam, 1.45, cx=ccx, y=y)
    # ---- ô ảnh trong suốt ----
    a = np.asarray(cv).copy()
    a[sy0:sy0 + slot_h, sx0:sx0 + slot_w, 3] = 0
    out = Image.fromarray(a, 'RGBA')
    os.makedirs(OUT_DIR, exist_ok=True)
    out.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    th = Image.new('RGBA', out.size, (214, 205, 225, 255)); th.alpha_composite(out)
    th.convert('RGB').resize((300, 200), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-44-students-ql4-kk-capsule.png'), optimize=True)
    frame = dict(id=FID, name='THPT Quỳnh Lưu 4 – Photo Capsule', group='THPT Quỳnh Lưu 4', mode='A', textGroup='chung',
                 background='#fdf3d8', showBrand=False, texts=[], canvas=dict(w=CW, h=CH),
                 slots=[dict(x=sx0, y=sy0, w=slot_w, h=slot_h)], qr=False, overlay=FID + '.png', thumb=FID + '-thumb.png')
    fj = os.path.join(OUT_DIR, 'frames.json')
    arr = json.load(open(fj, encoding='utf-8'))
    arr = [frame if x.get('id') == FID else x for x in arr]
    json.dump(arr, open(fj, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('slot', sx0, sy0, slot_w, slot_h, 'card', cx0, cy0, cx1, cy1)


if __name__ == '__main__':
    main()
