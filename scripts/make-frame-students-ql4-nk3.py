# 2 khung Nhật Ký luồng Students "THPT Quỳnh Lưu 4 – Photo Time" (chủ app gửi 15/11/2026, 1 ảnh mockup có 2 dải đặt
# NGHIÊNG trên nền trắng: scripts/frame-src/students-ql4-nk-phototime.png):
#   1) tách 2 dải (vùng xanh), đo góc nghiêng bằng trục chính (PCA) → xoay thẳng, cắt sát;
#   2) co về rộng 600, chèn hàng giữa mỗi ô (hàng ít hình trang trí nhất) cho đủ 1800 (dải in 2×6, 2 dải / tờ 4×6);
#   3) ruột ô = vùng trắng lớn trong dải → trong suốt (giữ hình ô mây / bo tròn); 2 dải giống nhau trên tờ 1200×1800.
# Chạy:  py scripts/make-frame-students-ql4-nk3.py [--preview]   (sau đó chạy make-frame-students-ql4-ratio32.py để ô về 3:2)
import json, math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'students-ql4-nk-phototime.png')
OUT_DIR = r'C:\YoungBooth-Frames\flows\students'
SW, SH = 600, 1800
NAMES = [('students-ql4-nk-phototime-a', 'THPT Quỳnh Lưu 4 – Photo Time (ô vuông)', 'khung-46-students-ql4-nk-phototime-a.png'),
         ('students-ql4-nk-phototime-b', 'THPT Quỳnh Lưu 4 – Photo Time (ô tròn)', 'khung-47-students-ql4-nk-phototime-b.png')]


def strips(img):
    a = np.asarray(img).astype(int)
    sat = a.max(-1) - a.min(-1)
    blue = (sat > 60) & (a[..., 2] > a[..., 0] + 40)
    H, W = a.shape[:2]
    # 2 dải nghiêng nằm sát nhau → khe trắng giữa chúng là 1 đường XIÊN: mỗi hàng tìm đoạn không-xanh dài nhất ở
    # khúc giữa ảnh, lấy tâm, khớp đường thẳng x = p·y + q → chia ảnh theo đường đó.
    ys_, xs_ = [], []
    for y in range(0, H, 4):
        row = ~blue[y, W // 3:2 * W // 3]
        best, run, st, bs = 0, 0, 0, 0
        for i, v in enumerate(row):
            if v:
                if run == 0: st = i
                run += 1
                if run > best: best, bs = run, st
            else: run = 0
        if 4 <= best < W // 6: ys_.append(y); xs_.append(W // 3 + bs + best / 2)
    p, q = np.polyfit(ys_, xs_, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    left = xx < p * yy + q
    # Mỗi dải = hình bình hành nghiêng: mép NGOÀI (trái của dải trái / phải của dải phải) luôn thấy rõ → khớp đường thẳng;
    # bề ngang dải đo ở các hàng trên cùng (2 dải còn tách rời). Hai dải chạm / đè nhau ở dưới nên không tách theo khe được.
    bg = (a.min(-1) > 238) & (sat < 14)
    fg = ndi.binary_fill_holes(ndi.binary_opening(~bg, iterations=2))   # ô ảnh trắng nằm kín trong dải → lấp
    rows = [y for y in range(H) if fg[y].sum() > W * 0.3]
    y_top, y_bot = rows[0], rows[-1]
    yl = np.arange(y_top + 40, y_bot - 40, 6)
    xl = np.array([np.argmax(fg[y]) for y in yl]); xr = np.array([W - 1 - np.argmax(fg[y][::-1]) for y in yl])
    pl = np.polyfit(yl, xl, 1); pr = np.polyfit(yl, xr, 1)
    def width_from(y_range, start_fn, step):
        ws = []
        for y in y_range:
            x = int(round(start_fn(y))) + step * 3; k = 0
            while 0 <= x + step * k < W and fg[y, x + step * k]: k += 1
            ws.append(k + 3)
        return int(np.median(ws))
    top_rows = range(y_top + 60, y_top + 360, 5)
    wl = width_from(top_rows, lambda y: np.polyval(pl, y), 1)
    wr = width_from(top_rows, lambda y: np.polyval(pr, y), -1)
    yy, xx = np.mgrid[0:H, 0:W]
    lm = (xx >= np.polyval(pl, yy) - 2) & (xx <= np.polyval(pl, yy) + wl) & fg
    rm = (xx <= np.polyval(pr, yy) + 2) & (xx >= np.polyval(pr, yy) - wr) & fg
    lm &= ~rm                                   # chỗ đè: dải phải nằm trên
    ang = lambda p: math.degrees(math.atan(p[0]))   # góc nghiêng theo mép ngoài thẳng của dải
    return [(ndi.binary_fill_holes(ndi.binary_closing(lm, iterations=3)), ang(pl)), (ndi.binary_fill_holes(ndi.binary_closing(rm, iterations=3)), ang(pr))]


def upright(img, m, ang):
    rgba = img.convert('RGBA'); rgba.putalpha(Image.fromarray((m * 255).astype(np.uint8)))
    r = rgba.rotate(-ang, resample=Image.BICUBIC, expand=True)   # mép dải: x = p·y + q, p = tan(góc) → xoay ngược về thẳng đứng
    al = np.asarray(r)[..., 3] > 230
    al = ndi.binary_erosion(al, iterations=4)   # bỏ viền răng cưa / bóng nền trắng của mockup
    ys, xs = np.nonzero(al)
    # cắt theo khúc 90% giữa (mép dải hơi xiên do phối cảnh mockup) rồi tô chỗ trong suốt ở góc bằng màu mép gần nhất
    x0, x1 = int(np.percentile(xs, 1.5)), int(np.percentile(xs, 98.5)) + 1
    y0, y1 = int(np.percentile(ys, 0.5)), int(np.percentile(ys, 99.5)) + 1
    rgb = np.asarray(r.convert('RGB'))[y0:y1, x0:x1].copy(); inside = al[y0:y1, x0:x1]
    _, (iy, ix) = ndi.distance_transform_edt(~inside, return_indices=True)
    rgb[~inside] = rgb[iy[~inside], ix[~inside]]
    return Image.fromarray(rgb), ang
def build(strip, fid, name, prev, preview):
    h0 = round(strip.height * SW / strip.width)
    h0 = h0 + max(0, SH - h0) // 2          # 1/2 phần thiếu: giãn đều cả dải (≤ ~7%, khó thấy); 1/2 còn lại chèn hàng giữa ô
    s = strip.resize((SW, min(h0, SH)), Image.LANCZOS)
    a = np.asarray(s).astype(np.int16)
    if a.shape[0] > SH:                           # dải cao hơn 2×6 → co theo chiều cao, thêm nền 2 bên (hiếm)
        s = strip.resize((round(strip.width * SH / strip.height), SH), Image.LANCZOS); a = np.asarray(s).astype(np.int16)
    sat = a.max(-1) - a.min(-1); v = a.mean(-1)
    white = (v > 232) & (sat < 22)
    lab, n = ndi.label(ndi.binary_opening(white, iterations=2))
    sz = ndi.sum(white, lab, range(1, n + 1))
    big = [i + 1 for i in np.argsort(sz)[::-1][:4]]
    rows = sorted([ndi.find_objects(lab)[k - 1] for k in big], key=lambda sl: sl[0].start)
    need = SH - a.shape[0]
    per = [need // 4 + (1 if i < need % 4 else 0) for i in range(4)]
    # mỗi ô: hàng trong khúc giữa (30–70%) mà phần NGOÀI ô ít chi tiết nhất (không chép đôi máy ảnh / sách / mũ)
    picks = []
    for sl in rows:
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        # điểm ảnh "trang trí" ngoài ô = không phải nền xanh (trắng, vàng, xanh đậm, đen…), bỏ 14px viền trắng sát ô
        r_, g_, b_ = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
        sat_ = a.max(-1) - a.min(-1)
        plain = (b_ > r_ + 40) & (sat_ > 60) & (b_ > 120)
        outer = np.ones(a.shape[:2], bool); outer[:, max(x0 - 14, 0):min(x1 + 14, a.shape[1])] = False
        deco = (~plain & outer).sum(1).astype(float)
        deco = ndi.maximum_filter1d(deco, 7)
        lo, hi = y0 + int((y1 - y0) * 0.25), y0 + int((y1 - y0) * 0.75)
        picks.append(lo + int(np.argmin(deco[lo:hi])))
    for y, k in sorted(zip(picks, per), reverse=True):
        if k > 0: a = np.concatenate([a[:y], np.repeat(a[y:y + 1], k, axis=0), a[y:]], axis=0)
    if a.shape[1] < SW:                           # trường hợp co theo chiều cao: đệm 2 bên màu mép
        padl = (SW - a.shape[1]) // 2
        a = np.pad(a, ((0, 0), (padl, SW - a.shape[1] - padl), (0, 0)), mode='edge')
    a = a[:SH]
    sat = a.max(-1) - a.min(-1); v = a.mean(-1)
    white = (v > 232) & (sat < 22)
    lab, n = ndi.label(ndi.binary_opening(white, iterations=2))
    sz = ndi.sum(white, lab, range(1, n + 1))
    hole = np.zeros(white.shape, bool); slots = []
    for k in [i + 1 for i in np.argsort(sz)[::-1][:4]]:
        m = ndi.binary_fill_holes(lab == k)
        m = ndi.binary_dilation(m, iterations=1) & (v > 200)   # ăn viền khử răng cưa trắng
        hole |= m
        ys, xs = np.nonzero(ndi.binary_opening(m, iterations=4))   # khung bao theo lõi ô (bỏ vụn trắng rò ra mép)
        slots.append(dict(x=int(xs.min()), y=int(ys.min()), w=int(xs.max() - xs.min() + 1), h=int(ys.max() - ys.min() + 1)))
    slots.sort(key=lambda q: q['y'])
    stripimg = Image.fromarray(np.dstack([a, np.where(hole, 0, 255)]).astype(np.uint8), 'RGBA')
    sheet = Image.new('RGBA', (2 * SW, SH), (0, 0, 0, 0)); sheet.paste(stripimg, (0, 0)); sheet.paste(stripimg, (SW, 0))
    os.makedirs(OUT_DIR, exist_ok=True)
    sheet.save(os.path.join(OUT_DIR, fid + '.png'), optimize=True)
    th = Image.new('RGBA', sheet.size, (214, 205, 225, 255)); th.alpha_composite(sheet)
    th.convert('RGB').resize((200, 300), Image.LANCZOS).save(os.path.join(OUT_DIR, fid + '-thumb.png'), optimize=True)
    if preview:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', prev), optimize=True)
    all_slots = slots + [dict(q, x=q['x'] + SW) for q in slots]
    frame = dict(id=fid, name=name, group='THPT Quỳnh Lưu 4', mode='C', textGroup='chung', background='#2f6fd6',
                 showBrand=False, texts=[], canvas=dict(w=2 * SW, h=SH), slots=all_slots, qr=False,
                 overlay=fid + '.png', thumb=fid + '-thumb.png')
    fj = os.path.join(OUT_DIR, 'frames.json')
    arr = json.load(open(fj, encoding='utf-8'))
    arr = [x for x in arr if x.get('id') != fid] + [frame]
    with open(fj, 'w', encoding='utf-8') as fh: json.dump(arr, fh, ensure_ascii=False, indent=1)
    print(fid, 'chen', need, [(q['w'], q['h'], round(q['w'] / q['h'], 2)) for q in slots])


def main():
    img = Image.open(SRC).convert('RGB')
    for (m, a0), (fid, name, prev) in zip(strips(img), NAMES):
        st, ang = upright(img, m, a0)
        print(fid, 'nghieng', round(ang, 2), 'do', st.size)
        build(st, fid, name, prev, '--preview' in sys.argv)


if __name__ == '__main__':
    main()
