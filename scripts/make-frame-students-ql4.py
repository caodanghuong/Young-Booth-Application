# Khung Nhật Ký luồng Students "THPT Quỳnh Lưu 4 – 51 năm" — dựng PNG khung dải đôi 1200×1800 (cắt ở x=600)
# từ thiết kế 1 dải 796×1976 (scripts/frame-src/students-ql4-51nam.png, chủ app gửi 14/11/2026).
#   Thiết kế gốc có 4 ô rất dẹt (672×235 ≈ 2.9:1) → ảnh 3:2 bị cắt mất đầu/chân. Dựng lại:
#   1) Giữ nguyên phần ĐẦU (logo trường · 51 năm · ảnh trường) và phần CHÂN (khẩu hiệu · sách · hoa) — thu theo bề ngang 600.
#   2) Phần giữa: nền trời lấy từ 2 mép thiết kế (xoá 4 ô cũ), vẽ lại 4 ô cùng kiểu viền xanh, cao hơn (~1.8:1).
#   3) Đặt 2 dải giống nhau lên tờ 1200×1800, đục ruột ô trong suốt; in toạ độ ô / logo / QR cho frames.json.
# Chạy:  py scripts/make-frame-students-ql4.py [--preview]
#   → C:\YoungBooth-Frames\flows\students\students-ql4-51nam.png (+ -thumb.png) và frames.json của luồng Students.
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'frame-src', 'students-ql4-51nam.png')
OUT_DIR = r'C:\YoungBooth-Frames\flows\students'
GROUP = 'THPT Quỳnh Lưu 4'   # nhóm ở danh sách chọn khung — luôn đứng đầu mọi kiểu chụp của luồng Students
FID = 'students-ql4-51nam'
SW, SH = 600, 1800
HEAD_Y = 458          # hết phần đầu (trên cả viền trắng mảnh của ô 1)
FOOT_Y = 1566         # bắt đầu phần chân (dưới cả viền trắng mảnh của ô 4)
BOX_X = (40, 757)     # vùng 4 ô cũ (gồm viền) trong ảnh gốc → xoá, thay bằng nền trời
RATIO = 1.8           # tỉ lệ ruột ô mới (rộng / cao)
BORDER = 9            # viền xanh (12px gốc × 0.75)
GAP_T, GAP, GAP_B = 16, 14, 16
LOGO_CX, LOGO_Y, LOGO_H = 180, 1702, 44     # logo YoungBooth (tâm x · mép trên · cao) — trên dải sóng, dưới chồng sách
QR_X, QR_Y = 296, 1656                       # góc trên-trái ô QR (96 + nền trắng 116×116) — giữa sách và hoa
# Phần đầu sắp lại (toạ độ ảnh nguồn 796 rộng) — xem relayout_head()
HEAD_LOGO = (30, 20, 246, 218)          # vòng logo trường
HEAD_LOGO_CIRCLE = (138, 120, 114)      # tâm x, tâm y, bán kính (+ lề) vòng logo cũ — khối 51 năm không được lấy phần này
HEAD_NAME = (268, 32, 585, 132)         # tên trường
HEAD_BLOCK51 = (38, 156, 546, 412)      # 51 năm + ruy băng "kỷ niệm thành lập"
HEAD_YEARS = (198, 398, 458, 456)       # (1975 - 2026)
HEAD_RIBBON = (300, 96, 650, 205)       # dải ruy băng chéo vàng-xanh sau tên trường → xoá
HEAD_BUILDING = (540, 186, 796, 446)    # toà nhà + cờ (dán cả khối, mờ mép)
HEAD_BUILDING_Y = 100                   # mép trên toà nhà sau khi kéo lên
HEAD_FLOWERS = (598, 0, 796, 226)       # hoa phượng góc phải trên (giữ chỗ)
HEAD_MOVES = [(HEAD_LOGO, 0.52, 30, 14), (HEAD_NAME, 0.52, 150, 36),
              (HEAD_BLOCK51, 0.72, 34, 110), (HEAD_YEARS, 0.72, 128, 294)]
HEAD_MOVE_RECTS = [m[0] for m in HEAD_MOVES]
HEAD_CUT = 346                          # phần đầu mới kết thúc ở đây (cũ: 458)
FOOT_END = 1920                         # cắt bớt đáy sóng xanh (cũ: hết ảnh 1976) — chỉ có sóng + cuống hoa
SLOT_W = 540                            # bề ngang ruột ô (cũ 450) — ô to hơn
BLUE_T, BLUE_B =(3, 95, 215), (0, 74, 192)


def sky_middle(a):
    """Nền trời phần giữa: mỗi hàng nội suy tuyến tính giữa màu 2 mép (trung vị vài cột) → xoá 4 ô cũ."""
    mid = a[HEAD_Y:FOOT_Y].astype(np.float32).copy()
    x0, x1 = BOX_X
    L = np.median(mid[:, x0 - 14:x0 - 2], axis=1)            # H×3
    R = np.median(mid[:, x1 + 2:x1 + 14], axis=1)
    t = np.linspace(0, 1, x1 - x0)[None, :, None]
    mid[:, x0:x1] = L[:, None, :] * (1 - t) + R[:, None, :] * t
    sm = np.asarray(Image.fromarray(np.clip(mid, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
    band = np.zeros(mid.shape[:2], np.float32); band[:, x0 - 6:x1 + 6] = 1
    band = np.asarray(Image.fromarray((band * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(np.float32)[..., None] / 255
    mid = mid * (1 - band) + sm * band
    return Image.fromarray(np.clip(mid, 0, 255).astype(np.uint8))


def fill_white_corners(img):
    """Thiết kế gốc bo tròn góc trên (nền trắng) → in ra thành vết khuyết trắng: tô bằng màu trời ngay cạnh."""
    from scipy import ndimage as ndi
    a = np.asarray(img).astype(np.float32).copy()
    H, W = a.shape[:2]
    for x0 in (0, W - 90):
        reg = a[:90, x0:x0 + 90]
        lab, _ = ndi.label(reg.min(2) > 236)
        seed = lab[0, 0] if x0 == 0 else lab[0, -1]
        if not seed: continue
        m = ndi.binary_dilation(lab == seed, iterations=2)
        col = a[:90, 95:110].mean(1) if x0 == 0 else a[:90, W - 110:W - 95].mean(1)   # màu trời theo hàng
        reg[m] = np.broadcast_to(col[:, None, :], reg.shape)[m]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _relayout_mod():
    import importlib.util
    spec = importlib.util.spec_from_file_location('ql4_relayout', os.path.join(HERE, 'make-frame-students-ql4-relayout.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def relayout_head(img):
    """Phần đầu gọn lại (chủ app 14/11/2026: ảnh to hơn, logo + tên trường nhỏ lại): logo + tên trường thu 0.6 ở hàng trên,
    khối "51 năm" + năm thành lập thu 0.78 kéo lên, toà nhà thu 0.9 kéo lên (neo mép phải), hoa phượng giữ chỗ cũ (dán lên trên).
    Trả ảnh nguồn đã sắp lại phần đầu; phần đầu mới kết thúc ở HEAD_CUT."""
    from scipy import ndimage as ndi
    R = _relayout_mod()
    S = np.asarray(img).astype(np.float64)
    top = S[:HEAD_Y + 12].copy()
    allm = np.zeros(top.shape[:2], bool)
    for r in HEAD_MOVE_RECTS + [HEAD_RIBBON, HEAD_BUILDING, HEAD_FLOWERS]:
        x0, y0, x1, y1 = r; allm[y0:y1, x0:x1] = True
    P = R.inpaint(top, allm)
    rem = np.zeros(top.shape[:2], bool)
    for r in HEAD_MOVE_RECTS + [HEAD_RIBBON, HEAD_BUILDING]:
        x0, y0, x1, y1 = r; rem[y0:y1, x0:x1] = True
    rem[HEAD_CUT - 30:, :] = True    # dải dưới cùng của phần đầu cũ (năm thành lập / chân toà nhà) → trời, nối mượt với phần giữa
    w = R.blur(rem.astype(np.float64), 4)[..., None]
    canvas = Image.fromarray(np.clip(top * (1 - w) + P * w, 0, 255).astype(np.uint8)).convert('RGBA')
    # toà nhà: dán cả khối (có trời quanh) mờ dần ở mép trái / trên / dưới
    x0, y0, x1, y1 = HEAD_BUILDING
    bl = Image.fromarray(top[y0:y1, x0:x1].astype(np.uint8)).convert('RGBA')
    bw, bh = round(bl.width * 0.9), round(bl.height * 0.9)
    bl = bl.resize((bw, bh), Image.LANCZOS)
    ramp = np.ones((bh, bw))
    f = 26
    ramp *= np.clip(np.arange(bw)[None, :] / f, 0, 1)            # trái
    ramp *= np.clip(np.arange(bh)[:, None] / f, 0, 1)            # trên
    ramp *= np.clip((bh - 1 - np.arange(bh))[:, None] / f, 0, 1)  # dưới
    bl.putalpha(Image.fromarray((ramp * 255).astype(np.uint8)))
    canvas.alpha_composite(bl, (top.shape[1] - bw, HEAD_BUILDING_Y))
    # phần tử thu nhỏ
    for (r, s, nx, ny) in HEAD_MOVES:
        x0, y0, x1, y1 = r
        a = R.keyed(top, P, r)
        if r == HEAD_BLOCK51:   # phía phải khối 51 năm lẫn toà nhà → ở đó chỉ giữ đỏ ruy băng + mực xanh tím chữ "Năm"
            cx = 486 - x0
            rr, gg, bb = (top[y0:y1, x0:x1, i] for i in range(3))
            red = np.clip((rr - 150) / 40, 0, 1) * np.clip((120 - gg) / 40, 0, 1) * np.clip((130 - bb) / 40, 0, 1)
            navy = np.clip(((bb - rr) - 50) / 40, 0, 1) * np.clip((95 - gg) / 30, 0, 1)
            a[:, cx:] = np.minimum(a[:, cx:], np.maximum(red, navy)[:, cx:])
            ccx, ccy, cr = HEAD_LOGO_CIRCLE
            yy, xx = np.mgrid[y0:y1, x0:x1]
            a[(xx - ccx) ** 2 + (yy - ccy) ** 2 < cr ** 2] = 0   # đáy vòng logo cũ nằm chồng trong hộp khối 51
        el = Image.fromarray(np.dstack([top[y0:y1, x0:x1], a * 255]).astype(np.uint8), 'RGBA')
        el = el.resize((max(1, round(el.width * s)), max(1, round(el.height * s))), Image.LANCZOS)
        canvas.alpha_composite(el, (nx, ny))
    # hoa phượng góc phải trên: dán lại lên trên (toà nhà kéo lên có thể chạm)
    x0, y0, x1, y1 = HEAD_FLOWERS
    fa = R.keyed(top, P, HEAD_FLOWERS, t0=30, t1=70)
    canvas.alpha_composite(Image.fromarray(np.dstack([top[y0:y1, x0:x1], fa * 255]).astype(np.uint8), 'RGBA'), (x0, y0))
    out = np.asarray(img).copy()
    out[:HEAD_CUT] = np.asarray(canvas.convert('RGB'))[:HEAD_CUT]
    return Image.fromarray(out)


def main():
    src = fill_white_corners(Image.open(SRC).convert('RGB'))
    a = np.asarray(src)
    k = SW / src.width
    src2 = relayout_head(src)
    head = src2.crop((0, 0, src.width, HEAD_CUT)).resize((SW, round(HEAD_CUT * k)), Image.LANCZOS)
    foot = src.crop((0, FOOT_Y, src.width, FOOT_END)).resize((SW, round((FOOT_END - FOOT_Y) * k)), Image.LANCZOS)
    hm = SH - head.height - foot.height
    mid = sky_middle(a).resize((SW, hm), Image.LANCZOS)
    strip = Image.new('RGB', (SW, SH))
    strip.paste(head, (0, 0)); strip.paste(mid, (0, head.height)); strip.paste(foot, (0, head.height + hm))
    # 4 ô mới
    oh = (hm - GAP_T - GAP_B - 3 * GAP) // 4             # cao ngoài (gồm viền)
    ih = oh - 2 * BORDER
    iw = min(SLOT_W, round(ih * 1.5)); ow = iw + 2 * BORDER   # ruột ô ĐÚNG 3:2 (quy tắc in trọn khung nét đứt)                     # ô rộng hơn + cao hơn (phần đầu/chân đã gọn lại)
    ox = (SW - ow) // 2
    hole = Image.new('L', (SW, SH), 0)
    d, dh = ImageDraw.Draw(strip), ImageDraw.Draw(hole)
    slots = []
    for i in range(4):
        oy = head.height + GAP_T + i * (oh + GAP)
        d.rounded_rectangle([ox - 2, oy - 2, ox + ow + 1, oy + oh + 1], radius=22, fill=(255, 255, 255))   # viền trắng mảnh ngoài
        for yy in range(oh):                                                                            # viền xanh đậm dần
            t = yy / max(1, oh - 1)
            c = tuple(int(BLUE_T[j] * (1 - t) + BLUE_B[j] * t) for j in range(3))
            d.line([(ox, oy + yy), (ox + ow - 1, oy + yy)], fill=c)
        # bo góc ngoài: vẽ lại 4 góc bằng mask
        m = Image.new('L', (ow, oh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, ow - 1, oh - 1], radius=20, fill=255)
        bg = Image.new('RGB', (ow + 4, oh + 4)); bg.paste(strip.crop((ox - 2, oy - 2, ox + ow + 2, oy + oh + 2)))
        blue = strip.crop((ox, oy, ox + ow, oy + oh))
        white = Image.new('RGB', (ow, oh), (255, 255, 255))
        rr = Image.new('L', (ow + 4, oh + 4), 0); ImageDraw.Draw(rr).rounded_rectangle([0, 0, ow + 3, oh + 3], radius=22, fill=255)
        under = mid.crop((ox - 2, oy - head.height - 2, ox + ow + 2, oy - head.height + oh + 2))
        comp = Image.composite(bg, under, rr)
        inner = Image.composite(blue, comp.crop((2, 2, ow + 2, oh + 2)), m)
        comp.paste(inner, (2, 2))
        strip.paste(comp, (ox - 2, oy - 2))
        sx, sy = ox + BORDER, oy + BORDER
        dh.rounded_rectangle([sx, sy, sx + iw - 1, sy + ih - 1], radius=12, fill=255)
        d.rounded_rectangle([sx - 1, sy - 1, sx + iw, sy + ih], radius=13, outline=(225, 238, 252), width=2)   # chỉ sáng trong viền
        slots.append(dict(x=sx, y=sy, w=iw, h=ih))
    sheet = Image.new('RGB', (2 * SW, SH)); sheet.paste(strip, (0, 0)); sheet.paste(strip, (SW, 0))
    hs = Image.new('L', (2 * SW, SH), 0); hs.paste(hole, (0, 0)); hs.paste(hole, (SW, 0))
    rgba = sheet.copy(); rgba.putalpha(Image.eval(hs, lambda v: 255 - v))
    os.makedirs(OUT_DIR, exist_ok=True)
    rgba.save(os.path.join(OUT_DIR, FID + '.png'), optimize=True)
    th = Image.new('RGBA', rgba.size, (214, 205, 225, 255)); th.alpha_composite(rgba)
    th.convert('RGB').resize((200, 300), Image.LANCZOS).save(os.path.join(OUT_DIR, FID + '-thumb.png'), optimize=True)
    if '--preview' in sys.argv:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'khung-34-students-ql4.png'), optimize=True)
    all_slots = [dict(s, radius=12) for s in slots] + [dict(s, x=s['x'] + SW, radius=12) for s in slots]
    # logo + QR trên dải sóng xanh ở chân (giữa chồng sách và hoa hướng dương), cách mép dưới ≥ 28px
    frame = dict(id=FID, name='THPT Quỳnh Lưu 4 – 51 năm', group=GROUP, mode='C', textGroup='chung', background='#3d9bea',
                 showBrand=False, texts=[], canvas=dict(w=2 * SW, h=SH), slots=all_slots,
                 logo=dict(src='file:///C:/YoungBooth-Frames/logo.png', xs=[LOGO_CX, LOGO_CX + SW], y=LOGO_Y, h=LOGO_H),
                 qr=dict(size=96, label=False, at=[dict(x=QR_X, y=QR_Y), dict(x=QR_X + SW, y=QR_Y)]),
                 overlay=FID + '.png', thumb=FID + '-thumb.png')
    fj = os.path.join(OUT_DIR, 'frames.json')
    arr = json.load(open(fj, encoding='utf-8')) if os.path.exists(fj) else []
    arr = [f for f in arr if f.get('id') != FID] + [frame]
    json.dump(arr, open(fj, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(dict(slots=all_slots, head=head.height, foot_y=head.height + hm, ratio=round(iw / ih, 3)), ensure_ascii=False))


if __name__ == '__main__':
    main()
