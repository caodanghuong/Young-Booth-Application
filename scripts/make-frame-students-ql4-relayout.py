# Dựng lại bố cục khung luồng Students "THPT Quỳnh Lưu 4 – 51 năm" (thiết kế đã đúng khổ tờ in) cho ẢNH TO HƠN
# và logo + tên trường NHỎ LẠI (chủ app 14/11/2026):
#   1) Nền trời sạch P = ảnh gốc, vá (lấp loang nhiều tầng) mọi chi tiết + ô cũ.
#   2) Nền B = ảnh gốc, chỉ thay vùng logo/tên trường, dải 51 năm, khẩu hiệu, ô cũ bằng P (góc trang trí giữ nguyên).
#   3) Tách logo+tên trường, dải 51 năm, khẩu hiệu khỏi trời (khác biệt so với P) → thu nhỏ → đặt chỗ mới (đầu thấp lại).
#   4) Vẽ ô ảnh mới to hơn (cùng kiểu viền), sách / hoa hướng dương ở góc dán lại ĐÈ lên ô như thiết kế gốc.
#   5) Đục ruột ô trong suốt, ghi PNG + cập nhật frames.json (cùng id → thay khung cũ).
# Toạ độ trong CFG theo ảnh nguồn (px). Chạy:  py scripts/make-frame-students-ql4-relayout.py [ngang|ngotngao|diudang] [--preview]
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = r'C:\YoungBooth-Frames\flows\students'
GROUP = 'THPT Quỳnh Lưu 4'
BLUE, GOLD = (8, 92, 204), (250, 200, 60)

CFG = {
    'ngang': dict(
        src='students-ql4-51nam-ngang.png', fid='students-ql4-51nam-ngang', mode='A', size=(1800, 1200),
        preview='khung-35-students-ql4-ngang.png', gold=True,
        old_boxes=[(108, 196, 1428, 852)],
        # phần tử: (hộp nguồn x0,y0,x1,y1) → (tỉ lệ, x, y đích ở toạ độ nguồn)
        move=[((212, 16, 822, 184), 0.36, 112, 3),        # logo + tên trường + vạch chia
              ((826, 2, 1374, 196), 0.32, 1250, 2),        # 51 năm · kỷ niệm thành lập
              ((376, 852, 1204, 976), 0.48, None, 958, 'ink')],   # khẩu hiệu: tách theo màu mực (None = căn giữa)
        decor=[(8, 712, 218, 925), (186, 812, 350, 948), (1222, 772, 1536, 1024)],   # sách · hoa nhỏ · hoa lớn (đè lên ô)
        boxes=[(40, 64, 1496, 954)], border=10),   # ô cao tối đa → ruột 3:2 lớn (~1500×1000 trên tờ in)
    'diudang': dict(
        src='students-ql4-51nam-diudang.png', fid='students-ql4-51nam-diudang', mode='F', size=(1800, 1200),
        preview='khung-37-students-ql4-diudang.png',
        old_boxes=[(150, 232, 1392, 848)],
        move=[((158, 32, 714, 218), 0.33, 112, 3),
              ((732, 2, 1238, 230), 0.28, 1280, 2, None, (1150, 105)),   # đuôi ruy băng đè toà nhà (x ≥ 1150, y ≥ 105): chỉ lấy màu đỏ
              ((330, 852, 1292, 976), 0.48, None, 958, 'ink')],
        decor=[(6, 732, 208, 940), (190, 846, 334, 964), (1286, 756, 1536, 1024)],
        boxes=[(40, 66, 760, 504), (776, 66, 1496, 504), (40, 518, 760, 956), (776, 518, 1496, 956)], border=8),
    'ngotngao': dict(
        src='students-ql4-51nam-ngotngao.png', fid='students-ql4-51nam-ngotngao', mode='B', size=(1200, 1800),
        preview='khung-36-students-ql4-ngotngao.png',
        old_boxes=[(86, 256, 938, 1148)],
        move=[((72, 62, 232, 216), 0.50, 34, 8),           # vòng logo trường
              ((234, 62, 522, 192), 0.50, 115, 10),         # vạch chia + tên trường (cắt sát chữ, chừa dải ruy băng bên dưới)
              ((552, 12, 1004, 242), 0.36, 820, 6),
              ((252, 1182, 840, 1402), 0.45, 290, 1418, 'ink')],   # giữa chồng sách (trái) và hoa hướng dương (phải)
        decor=[(0, 1192, 262, 1404), (640, 1186, 1024, 1536)],
        erase=[(180, 168, 556, 262)],   # dải ruy băng vàng-xanh dưới tên trường (bị cắt dở khi thu khối logo) → xoá hẳn
        boxes=[(30, 92, 994, 738), (30, 750, 994, 1396)], border=10, slogan_pill=True),
}


def box_blur(arr, r, axis):
    p = np.pad(arr, [(r, r) if i == axis else (0, 0) for i in range(arr.ndim)], mode='edge')
    c = np.cumsum(p, axis=axis, dtype=np.float64)
    c = np.concatenate([np.zeros_like(c.take([0], axis=axis)), c], axis=axis)
    n = arr.shape[axis]
    return (c.take(range(2 * r + 1, 2 * r + 1 + n), axis=axis) - c.take(range(0, n), axis=axis)) / (2 * r + 1)


def blur(arr, r):
    out = arr.astype(np.float64)
    for _ in range(2):
        out = box_blur(box_blur(out, r, 0), r, 1)
    return out


def inpaint(a, mask, smooth=True):
    """Lấp vùng mask bằng màu xung quanh, loang dần nhiều tầng (trời trơn → mịn, không vệt).
    smooth=False: vá nét mảnh (chữ) trên nền có sóng/ruy băng — không làm mịn lan ra, giữ ranh giới màu."""
    a = a.astype(np.float64); keep = (~mask).astype(np.float64); out = a.copy(); todo = mask.copy()
    for r in (6, 16, 40, 100, 220, 480):
        den = blur(keep, r)
        fill = np.stack([blur(a[..., c] * keep, r) for c in range(3)], -1) / np.maximum(den, 1e-6)[..., None]
        ok = todo & (den > 0.02)
        out[ok] = fill[ok]; keep = np.maximum(keep, ok.astype(np.float64)); a = np.where(ok[..., None], fill, a); todo &= ~ok
    if not smooth: return np.clip(out, 0, 255)
    # làm mịn lại vùng vá (giữ biên)
    sm =np.stack([blur(out[..., c], 10) for c in range(3)], -1)
    w = blur(mask.astype(np.float64), 6)[..., None]
    return np.clip(out * (1 - w) + sm * w, 0, 255)


def keyed(S, P, rect, t0=45, t1=85):
    """Alpha của phần tử (khác trời P) trong rect; lấp kín lòng (logo nền trắng), bỏ vụn mây."""
    x0, y0, x1, y1 = rect
    s = S[y0:y1, x0:x1]
    d = np.sqrt(((s - P[y0:y1, x0:x1]) ** 2).sum(-1))
    a = np.clip((d - t0) / (t1 - t0), 0, 1)
    # mây / quầng sáng: sáng + nhạt màu → không phải phần tử (trừ khi nằm TRỌN trong phần tử: lòng logo, chữ trắng trên ruy băng)
    mx, mn = s.max(-1), s.min(-1)
    pale = (mn > 200) & ((mx - mn) < 45)
    a = np.where(pale, 0, a)
    core = a > 0.5
    lab, n = ndi.label(core)
    if n:   # chỉ bỏ vụn rất nhỏ (giữ nét chữ mảnh, dấu tiếng Việt)
        sizes = ndi.sum(core, lab, range(1, n + 1))
        a *= ndi.binary_dilation(np.isin(lab, [i + 1 for i, sz in enumerate(sizes) if sz >= 40]), iterations=2)
    a = np.maximum(a, ndi.binary_fill_holes(a > 0.5).astype(np.float64))
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))).astype(np.float64) / 255


def ink_alpha(S, rect):
    """Chữ in trên nền có sóng / ruy băng: lấy theo MÀU MỰC (xanh đậm + đỏ của nét gạch), không theo hình chữ nhật."""
    x0, y0, x1, y1 = rect
    r, g, b = (S[y0:y1, x0:x1, i] for i in range(3))
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    # mực chữ xanh tím đậm (~9,29,158): kênh G rất thấp — sóng xanh dương (~2,132,232) có G cao → không bị lấy nhầm
    blue = np.clip(((b - r) - 50) / 40, 0, 1) * np.clip((95 - g) / 30, 0, 1) * np.clip((150 - lum) / 40, 0, 1)
    red = np.clip((r - 140) / 40, 0, 1) * np.clip((110 - g) / 40, 0, 1) * np.clip((130 - b) / 40, 0, 1)
    a = np.maximum(blue, red)
    a = np.maximum(a, ndi.grey_dilation(a, size=(3, 3)) * 0.85)   # giữ viền khử răng cưa của nét
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))).astype(np.float64) / 255


def old_box_pixels(S, rects):
    """Điểm ảnh thuộc ô cũ (ruột trắng + viền xanh/vàng) — không được coi là trang trí."""
    r, g, b = S[..., 0], S[..., 1], S[..., 2]
    inside = np.zeros(S.shape[:2], bool)
    for x0, y0, x1, y1 in rects: inside[y0:y1, x0:x1] = True
    # ruột trắng = vùng trắng LỚN liền khối (trang sách trắng là mảng nhỏ, có nét viền ngăn → không bị coi là ô)
    white = (S.min(-1) > 228) & inside
    lab, n = ndi.label(white)
    sizes = ndi.sum(white, lab, range(1, n + 1)) if n else []
    big = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > 60000])
    border = inside & (((b > 150) & (r < 120) & (b - r > 70)) | ((r > 225) & (g > 165) & (b < 140)))   # viền xanh + chỉ vàng
    border &= ndi.binary_dilation(big, iterations=30)                                                  # chỉ viền sát ruột ô
    return ndi.binary_dilation(big | border, iterations=3)


def is_ink(mv): return len(mv) >= 5 and mv[4] == 'ink'


def build(key, preview):
    C = CFG[key]
    CW, CH = C['size']
    src = Image.open(os.path.join(HERE, 'frame-src', C['src'])).convert('RGB')
    k = CW / src.width
    K = lambda r: tuple(int(round(v * k)) for v in r)
    S = np.asarray(src.resize((CW, CH), Image.LANCZOS)).astype(np.float64)
    # 1) trời sạch
    allm = np.zeros((CH, CW), bool)
    for r in C['old_boxes'] + [m[0] for m in C['move']] + C['decor'] + C.get('erase', []):
        x0, y0, x1, y1 = K(r); allm[y0:y1, x0:x1] = True
    P = inpaint(S, allm)
    # 2) nền: thay vùng phần tử dời chỗ + ô cũ bằng trời sạch; chữ kiểu 'ink' chỉ xoá nét mực (giữ sóng/ruy băng phía sau)
    rem = np.zeros((CH, CW), bool)
    for r in C['old_boxes'] + [m[0] for m in C['move'] if not is_ink(m)] + C.get('erase', []):
        x0, y0, x1, y1 = K(r); rem[y0:y1, x0:x1] = True
    wr = blur(rem.astype(np.float64), 4)[..., None]
    B = S * (1 - wr) + P * wr
    inkm = np.zeros((CH, CW), bool)
    for m in C['move']:
        if is_ink(m):
            x0, y0, x1, y1 = K(m[0]); inkm[y0:y1, x0:x1] |= ndi.binary_dilation(ink_alpha(S, K(m[0])) > 0.15, iterations=4)
    if inkm.any(): B = np.where(inkm[..., None], inpaint(B, inkm, smooth=False), B)
    canvas = Image.fromarray(np.clip(B, 0, 255).astype(np.uint8)).convert('RGBA')
    # 3) phần tử thu nhỏ đặt chỗ mới
    for mv in C['move']:
        rect, s, nx, ny = mv[:4]
        r = K(rect); a = ink_alpha(S, r) if is_ink(mv) else keyed(S, P, r)
        x0, y0, x1, y1 = r
        if len(mv) >= 6 and mv[5]:   # từ cột này trở đi chỉ giữ màu đỏ ruy băng (phía sau là toà nhà, không phải trời)
            cx = round(mv[5][0] * k) - x0; cy = max(0, round(mv[5][1] * k) - y0)
            rr, gg, bb = (S[y0:y1, x0:x1, i] for i in range(3))
            red = np.clip((rr - 150) / 40, 0, 1) * np.clip((120 - gg) / 40, 0, 1) * np.clip((130 - bb) / 40, 0, 1)
            a[cy:, cx:] = np.minimum(a[cy:, cx:], red[cy:, cx:])
        el = np.dstack([S[y0:y1, x0:x1], a * 255]).astype(np.uint8)
        im = Image.fromarray(el, 'RGBA')
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        px = (CW - im.width) // 2 if nx is None else round(nx * k)
        if is_ink(mv) and C.get('slogan_pill'):   # khẩu hiệu nằm trên sóng xanh → nền giấy trắng mờ cho dễ đọc
            pill = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); py0 = round(ny * k)
            ImageDraw.Draw(pill).rounded_rectangle([px - 18, py0 - 6, px + im.width + 18, py0 + im.height + 6], radius=24, fill=(255, 255, 255, 215))
            canvas.alpha_composite(pill.filter(ImageFilter.GaussianBlur(2)))
        canvas.alpha_composite(im, (px, round(ny * k)))
    # 4) ô mới
    d = ImageDraw.Draw(canvas)
    bw = round(C['border'] * k)
    hole = Image.new('L', (CW, CH), 0); dh = ImageDraw.Draw(hole)
    glow = Image.new('L', (CW, CH), 0); dg = ImageDraw.Draw(glow)
    rects = [K(b) for b in C['boxes']]
    # QUY TẮC (chủ app 15/11/2026): ruột ô ĐÚNG 3:2 = trọn khung nét đứt ở màn chụp, không cắt ảnh → co ô theo cạnh thừa, giữ tâm
    off = bw + (7 if C.get('gold') else 0)
    fitted = []
    for x0, y0, x1, y1 in rects:
        iw, ih = (x1 - x0) - 2 * off, (y1 - y0) - 2 * off
        if iw > ih * 1.5: nw = round(ih * 1.5); dx = (iw - nw) // 2; x0, x1 = x0 + dx, x0 + dx + nw + 2 * off
        else: nh = round(iw / 1.5); dy = (ih - nh) // 2; y0, y1 = y0 + dy, y0 + dy + nh + 2 * off
        fitted.append((x0, y0, x1, y1))
    rects = fitted
    for x0, y0, x1, y1 in rects: dg.rounded_rectangle([x0 - 6, y0 - 6, x1 + 6, y1 + 6], radius=round(34 * k), fill=255)
    canvas.alpha_composite(Image.merge('RGBA', [Image.new('L', (CW, CH), 255)] * 3 + [glow.filter(ImageFilter.GaussianBlur(6))]))
    slots = []
    for x0, y0, x1, y1 in rects:
        d.rounded_rectangle([x0, y0, x1, y1], radius=round(30 * k), fill=BLUE)
        ix0, iy0, ix1, iy1 = x0 + bw, y0 + bw, x1 - bw, y1 - bw
        if C.get('gold'):
            d.rounded_rectangle([ix0, iy0, ix1, iy1], radius=round(24 * k), fill=(255, 255, 255))
            d.rounded_rectangle([ix0 + 3, iy0 + 3, ix1 - 3, iy1 - 3], radius=round(22 * k), fill=GOLD)
            ix0, iy0, ix1, iy1 = ix0 + 7, iy0 + 7, ix1 - 7, iy1 - 7
        d.rounded_rectangle([ix0, iy0, ix1, iy1], radius=round(20 * k), fill=(255, 255, 255))
        dh.rounded_rectangle([ix0, iy0, ix1, iy1], radius=round(20 * k), fill=255)
        slots.append(dict(x=ix0, y=iy0, w=ix1 - ix0, h=iy1 - iy0, radius=round(20 * k)))
    # 5) góc trang trí đè lên ô (như thiết kế gốc)
    deco = np.zeros((CH, CW))
    for r in C['decor']:
        x0, y0, x1, y1 = K(r)
        deco[y0:y1, x0:x1] = np.maximum(deco[y0:y1, x0:x1], keyed(S, P, (x0, y0, x1, y1), t0=26, t1=60))
    ob = old_box_pixels(S, [K(b) for b in C['old_boxes']])
    deco = np.where(ob | inkm, 0, deco)   # không mang theo ô cũ / nét chữ cũ (khẩu hiệu đã dời chỗ)
    lab, n = ndi.label(deco > 0.5)
    if n:
        sizes = ndi.sum(deco > 0.5, lab, range(1, n + 1))
        small = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s < 2500])
        deco = np.where(ndi.binary_dilation(small, iterations=2) & ~ndi.binary_dilation(np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= 2500]), iterations=2), 0, deco)
    deco = np.asarray(Image.fromarray((deco * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))).astype(np.float64) / 255
    over = Image.fromarray(np.dstack([S, deco * 255]).astype(np.uint8), 'RGBA')
    canvas.alpha_composite(over)
    alpha = np.where(np.asarray(hole) > 0, 0, 255).astype(np.float64)
    alpha = np.maximum(alpha, deco * 255 * (np.asarray(hole) > 0))
    out = canvas.copy(); out.putalpha(Image.fromarray(alpha.astype(np.uint8)))
    os.makedirs(OUT_DIR, exist_ok=True)
    out.save(os.path.join(OUT_DIR, C['fid'] + '.png'), optimize=True)
    th = Image.new('RGBA', out.size, (214, 205, 225, 255)); th.alpha_composite(out)
    th.convert('RGB').resize((CW // 6, CH // 6), Image.LANCZOS).save(os.path.join(OUT_DIR, C['fid'] + '-thumb.png'), optimize=True)
    if preview:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', C['preview']), optimize=True)
    frame = dict(id=C['fid'], name='THPT Quỳnh Lưu 4 – 51 năm', group=GROUP, mode=C['mode'], textGroup='chung',
                 background='#3d9bea', showBrand=False, texts=[], canvas=dict(w=CW, h=CH), slots=slots, qr=False,
                 overlay=C['fid'] + '.png', thumb=C['fid'] + '-thumb.png')
    fj = os.path.join(OUT_DIR, 'frames.json')
    arr = json.load(open(fj, encoding='utf-8')) if os.path.exists(fj) else []
    arr = [f for f in arr if f.get('id') != C['fid']] + [frame]
    json.dump(arr, open(fj, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(key, json.dumps([dict(s, ratio=round(s['w'] / s['h'], 3)) for s in slots], ensure_ascii=False))


if __name__ == '__main__':
    keys = [k for k in sys.argv[1:] if k in CFG] or list(CFG)
    for k in keys: build(k, '--preview' in sys.argv)
