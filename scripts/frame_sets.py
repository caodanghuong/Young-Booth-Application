# 17 bộ khung mới (SPEC-TONG-HOP-KHUNG.md, Phần 5–13) — danh mục + cách vẽ từng phong cách.
# Sinh: <id>.png (overlay đúng canvas, ô ảnh TRONG SUỐT) + <id>-thumb.png (rộng 300, ô xám + chữ mẫu + QR mẫu).
# Chạy qua make-frames.py:  py scripts/make-frames.py sets            → tất cả bộ mới
#                           py scripts/make-frames.py set03 set07     → theo bộ (#03, #07)
#                           py scripts/make-frames.py C-night-sky     → theo id khung
# Toạ độ ô ảnh / chữ / QR ở đây PHẢI khớp renderer/config.js (frames[] của từng kiểu chụp).
#
# Asset bản quyền (chủ app tự đặt, thiếu vẫn chạy): C:\YoungBooth-Frames\assets\...
#   clover\clover-big.png, clover-small.png, leaves.png  · gems\gem-pink.png, gem-clear.png
#   events\orientation\logo-1.png, logo-2.png, building.png, flag.png
#   holidays\quockhanh\non-la.png, be-cam-co.png, lang-bac.png, logo-ky-niem.png, ban-do-vn.png (đủ Hoàng Sa, Trường Sa), tem.png, toa-nha.png (tuỳ chọn)
#   holidays\trungthu\kids.png
# Thiếu file → bản in BỎ QUA phần đó (hoặc hình vector đơn giản nếu spec cho phép); thumb hiện ô giữ chỗ nét đứt.
import math, os
import numpy as np
from PIL import Image, ImageDraw
from frame_kit import (rgba, seeded, comp, lin_grad, rad_grad, shape, fill_poly, stroke_poly, circle, ellipse_rot, rect,
                       stroke_rect, cubic, quad, star_pts, draw_star, metal_star, twinkle_pts, glow_star, gem, heart_pts,
                       flag_vn, heart_flag, fireworks, cloud, skyline, clover, leaf, lantern, placeholder, load_asset, paste_fit,
                       Fonts, draw_text, text_width, _family, fake_qr, strip_slots, grid2x2_slots, wide_row, wide_strip_slots, grid2x2_wide_slots, S, punch,
                       clover_cluster, leaves_wc)
from PIL import ImageFilter

# ---------------------------------------------------------------- font (chuỗi ff giống config.js)
SCRIPT = '"YB Script", "Dancing Script", cursive'
SERIF = '"YB Serif", Georgia, serif'
SANS = '"Be Vietnam Pro", Arial, sans-serif'
COND = 'Oswald, "Be Vietnam Pro", sans-serif'
HAND = '"Dancing Script", cursive'
ROUND = '"Baloo 2", "Be Vietnam Pro", sans-serif'
NSERIF = '"Noto Serif", Georgia, serif'

# ---------------------------------------------------------------- nhóm chữ động (1 bộ khung = 1 nhóm, admin nhập 1 lần)
GROUPS = {
    # Chữ mặc định CHUNG (không tên người) — hợp cả đám cưới lẫn sự kiện; ngày để trống = app tự in ngày hôm nay.
    'std-white': ('Khung Save The Date', [('line1', 'Dòng chữ 1', 'Khoảnh Khắc'), ('line2', 'Dòng chữ 2', 'Đáng Nhớ'),
                                          ('date', 'Ngày (trống = hôm nay)', ''), ('tagline', 'Dòng dưới ngày', 'SAVE THE DATE')]),
    'clover-sage': ('Khung Cỏ Bốn Lá', [('line1', 'Dòng chữ trên', 'Yêu Thương'), ('sep', 'Ký tự nối', '+'),
                                        ('line2', 'Dòng chữ dưới', 'Hạnh Phúc'), ('date', 'Ngày (trống = hôm nay)', '')]),
    'event-orientation': ('Khung Orientation Day', [('title', 'Tên sự kiện', 'ORIENTATION'), ('title2', 'Chữ phụ tên sự kiện', 'day'),
                                                    ('tagline', 'Khẩu hiệu', 'Future Starts Here')]),
    'quockhanh': ('Khung Quốc Khánh 02.09', [('date', 'Ngày lễ', '02.09'), ('title', 'Dòng chữ dưới', 'VIỆT NAM')]),
    'qk-motto': ('Khung Độc Lập (Xanh Nhạt · Đỏ Bóng)', [('header', 'Khẩu hiệu trên', 'ĐỘC LẬP — TỰ DO — HẠNH PHÚC'),
                                                         ('title', 'Chữ dưới trái', 'VIỆT NAM'), ('years', 'Chữ dưới phải', '1945 - 2026')]),
    'qk-29': ('Khung Quốc Khánh 2.9 – Đỏ Trắng', [('badge', 'Số lớn', '2.9'), ('header', 'Dòng trên', 'MỪNG QUỐC KHÁNH'),
                                                  ('footer', 'Dòng dưới', 'VIỆT NAM TỰ HÀO')]),
    'qk-white-flags': ('Khung Trắng Cờ Hoa', [('kicker', 'Dòng nhỏ', 'Còn gì vui hơn ?'), ('header', 'Dòng chính', 'Độc lập - Tự do')]),
    'qk-maroon': ('Khung Đỏ Thẫm Hoa Văn', [('header', 'Khẩu hiệu', 'ĐỘC LẬP - TỰ DO')]),
    'qk-bronze': ('Khung Không Gì Quý Hơn Độc Lập Tự Do', [('quote', 'Câu trích', '“Không có gì quý hơn độc lập, tự do.”'),
                                                           ('kicker', 'Dòng 1', 'CHÀO MỪNG'), ('header', 'Dòng 2', 'QUỐC KHÁNH'),
                                                           ('title', 'Dòng 3', 'VIỆT NAM'), ('badge', 'Số lớn', '2-9')]),
    'qk-airmail': ('Khung Thư Bưu Chính 2/9', [('para1', 'Đoạn ngắn', '2/9 – Ngày Quốc khánh nước Việt Nam.'),
                                               ('para2', 'Đoạn dài', 'Chúc mừng ngày Quốc khánh 2/9 – cùng nhau lưu giữ khoảnh khắc tự hào.')]),
    'trungthu': ('Khung Trung Thu', [('title', 'Tiêu đề', 'Happy Mid Autumn')]),
}


def T(group, tid, **o):
    """Chữ động của khung: lấy label + giá trị mặc định từ GROUPS, o = toạ độ/kiểu như config.js."""
    lab, val = next((l, v) for k, l, v in GROUPS[group][1] if k == tid)
    return dict(id=tid, label=lab, value=val, **o)


FR = []
BRAND_SERIF = dict(ff=SERIF, weight=600)


def add(**f):
    f.setdefault('canvas', (1800, 1200)); f.setdefault('texts', []); f.setdefault('fixed', []); f.setdefault('qr', [])   # mặc định tờ NGANG
    FR.append(f)


def qr(size, *pts):
    return dict(size=size, at=[dict(x=x, y=y) for x, y in pts])


# ================================================================ QUY ƯỚC TỜ NGANG + ẢNH NGANG (chủ app chốt 28/10/2026)
# MỌI khung là tờ ngang 6×4 = 1800×1200 và MỌI ô ảnh nằm ngang (rộng > cao, ~4:3–3:2 như ảnh camera) — TRỪ Nhật Ký.
# Khoảnh Khắc (A): 1 ảnh lớn + cột / dải chữ, QR.     Ngọt Ngào (B): 2 ảnh cạnh nhau + dải chữ / QR bên dưới.
# Dịu Dàng (F): lưới 2×2 bên trái + cột chữ / QR bên phải.     Chia Đôi (D): 2 tấm cắt x=900, mỗi tấm 1 ảnh ngang.
# Nhật Ký (C): GIỮ NGUYÊN như cũ — tờ dọc 1200×1800, 2 dải 2×6 cắt x=600, mỗi dải 4 ảnh ngang xếp chồng (canvas=CP).
# Khung dọc cũ đã bỏ — id cũ còn được app nhận qua FRAME_ALIASES (config.js) để cài đặt / sự kiện đã lưu không bị mất khung.
CP = (1200, 1800)         # tờ dọc — chỉ dùng cho Nhật Ký
QR_C = qr(110, (448, 1648), (1048, 1648))   # Nhật Ký: QR cuối mỗi dải
PANEL = 1587              # Dịu Dàng / Khoảnh Khắc: tâm cột phải (cột x 1422–1752)
QR_F = qr(120, (1515, 610))     # QR trong CỤM chữ giữa cột phải (không lọt góc)
QR_F_CORNER = qr(120, (1556, 1020))   # khung chưa chuyển bố cục chuẩn
# Bố cục chuẩn Dịu Dàng (28/10/2026): lề đều 48px, khe 20px, lưới 2×2 ô 663×542 bên trái; cột phải 330px chứa 1 cụm chữ + QR căn giữa.
F_STD = grid2x2_wide_slots(48, 48, 48, 406, 20)
F_BRAND_Y = 540             # đường chân chữ thương hiệu trong cụm (QR ngay dưới)


# ================================================================ #01 Save The Date (trắng tối giản)
def std_texts(l1, l2, d, t):
    g = 'std-white'
    return [T(g, 'line1', **l1, ff=SCRIPT, color='#1a1a1a'), T(g, 'line2', **l2, ff=SCRIPT, color='#1a1a1a'),
            T(g, 'date', **d, ff=SERIF, weight='600', color='#333333'), T(g, 'tagline', **t, ff=SERIF, weight='600', color='#333333')]


add(id='C-std-white', mode='C', set='01', name='Save The Date – Trắng', style='plain', background='#ffffff', textGroup='std-white', cut2inch=True,
    canvas=CP, slots=[S(40 if i < 4 else 640, 40 + (i % 4) * 344, 520, 328) for i in range(8)],
    texts=std_texts(dict(xs=[270, 870], y=1490, size=72, fit=480), dict(xs=[330, 930], y=1570, size=72, fit=480),
                    dict(xs=[300, 900], y=1625, size=24, ls=2), dict(xs=[300, 900], y=1662, size=22, ls=4)),
    fixed=[dict(text='YOUNG BOOTH', xs=[300, 900], y=1712, size=16, ls=7, color='#9a9a9a', **BRAND_SERIF)],
    qr=QR_C)
add(id='B-std-white', mode='B', set='01', name='Save The Date – Trắng', style='plain', background='#ffffff', textGroup='std-white',
    slots=[S(40, 40, 850, 640), S(910, 40, 850, 640)],
    texts=std_texts(dict(x=870, y=860, size=100, fit=640, align='right'), dict(x=930, y=860, size=100, fit=640, align='left'),
                    dict(x=900, y=950, size=30, ls=3), dict(x=900, y=996, size=28, ls=5)),
    fixed=[dict(text='YOUNG BOOTH', x=900, y=1044, size=18, ls=8, color='#9a9a9a', **BRAND_SERIF)],
    qr=qr(130, (1604, 1004)))
add(id='D-std-white', mode='D', set='01', name='Save The Date – Trắng', style='plain', background='#ffffff', textGroup='std-white', cut2inch=True,
    slots=[S(30, 30, 700, 540), S(754, 30, 700, 540), S(30, 630, 700, 540), S(754, 630, 700, 540)],
    texts=std_texts(dict(x=1612, ys=[150, 750], size=46, fit=300), dict(x=1642, ys=[220, 820], size=46, fit=300),
                    dict(x=1627, ys=[280, 880], size=20, ls=2), dict(x=1627, ys=[315, 915], size=18, ls=3)),
    fixed=[dict(text='YOUNG BOOTH', x=1627, ys=[352, 952], size=14, ls=5, color='#9a9a9a', **BRAND_SERIF)],
    qr=qr(120, (1567, 420), (1567, 1020)))


# ================================================================ #02 Cỏ Bốn Lá – Sage
def clv_texts(l1, sp, l2, d):
    g = 'clover-sage'; w = dict(ff=SERIF, weight='600', color='#ffffff')
    return [T(g, 'line1', **l1, **w), T(g, 'sep', **sp, **w), T(g, 'line2', **l2, **w),
            T(g, 'date', **d, ff=SERIF, weight='600', color='#f2f6ef')]


CLV_BRAND = dict(color=(255, 255, 255, 204), **BRAND_SERIF)
# band = mép trên dải cỏ xanh đậm, tính TRONG mỗi dải / tấm
add(id='C-clover-sage', mode='C', set='02', name='Cỏ Bốn Lá – Sage', style='clover', background='#c3d1ba', textGroup='clover-sage', cut2inch=True,
    canvas=CP, band=1417, slots=strip_slots(45, 383, 45, 24, 36),
    texts=clv_texts(dict(xs=[220, 820], y=1500, size=52, fit=360), dict(xs=[290, 890], y=1552, size=36),
                    dict(xs=[370, 970], y=1612, size=52, fit=360), dict(xs=[370, 970], y=1660, size=20, ls=2)),
    fixed=[dict(text='YOUNG BOOTH', xs=[300, 900], y=1765, size=16, ls=7, **CLV_BRAND)],
    clovers=[(40, 40, 110, .6), (505, 1400, 160, 1), (640, 40, 110, .6), (1105, 1400, 160, 1)],
    leaves=[(70, 1500, .48), (670, 1500, .48)],
    qr=qr(110, (36, 1648), (636, 1648)))
add(id='A-clover-sage', mode='A', set='02', name='Cỏ Bốn Lá – Sage', style='clover', background='#c3d1ba', textGroup='clover-sage',
    band=973, slots=[S(85, 63, 1630, 910, 40)],
    texts=clv_texts(dict(x=840, y=1090, size=64, fit=620, align='right'), dict(x=900, y=1088, size=44),
                    dict(x=960, y=1090, size=64, fit=620, align='left'), dict(x=900, y=1140, size=22, ls=2)),
    fixed=[dict(text='YOUNG BOOTH', x=900, y=1176, size=16, ls=7, **CLV_BRAND)],
    clovers=[(70, 60, 160, .6), (1660, 870, 220, 1)], leaves=[(100, 1090, 1.0)],
    qr=qr(120, (1636, 1036)))

# ================================================================ #03 Pha Lê / #04 Ngôi Sao Đen / #07 Bầu Trời Sao (chung bố cục)
CRY_C = strip_slots(30, 214, 30, 12)                     # Nhật Ký: 4 ảnh 540×380 mỗi dải
CRY_F = F_STD
YB = dict(text='Young Booth', ff=SCRIPT)

add(id='C-crystal-white', mode='C', set='03', name='Pha Lê Trắng', style='gems', background='#ffffff', cut2inch=True, pink=.6, count=16,
    canvas=CP, slots=CRY_C, fixed=[dict(xs=[250, 850], y=1715, size=64, color='#2a2a2a', flourish=True, **YB)], qr=QR_C)
add(id='F-crystal-white', mode='F', set='03', name='Pha Lê Trắng', style='gems', background='#ffffff', pink=.3, count=14,
    slots=CRY_F, fixed=[dict(x=PANEL, y=F_BRAND_Y, size=74, fit=300, color='#2a2a2a', flourish=True, **YB)], qr=QR_F)
add(id='F-crystal-pink', mode='F', set='03', name='Pha Lê Hồng', style='gems', background='#ffffff', pink=.85, count=19, big=3,
    slots=CRY_F, fixed=[dict(x=PANEL, y=F_BRAND_Y, size=74, fit=300, color='#2a2a2a', flourish=True, **YB)], qr=QR_F)

add(id='C-black-stars', mode='C', set='04', name='Ngôi Sao Đen', style='bstars', background='#ffffff', cut2inch=True, count=40,
    canvas=CP, slots=CRY_C, fixed=[dict(xs=[300, 900], y=1715, size=56, color='#111111', starY=True, **YB)], qr=QR_C)
add(id='F-black-stars', mode='F', set='04', name='Ngôi Sao Đen', style='bstars', background='#ffffff', count=22,
    slots=CRY_F, fixed=[dict(x=PANEL, y=F_BRAND_Y, size=66, fit=290, color='#111111', starY=True, **YB)], qr=QR_F)
add(id='F-black-stars-dense', mode='F', set='04', name='Ngôi Sao Dày', style='bstars', background='#ffffff', count=34, big=4,
    slots=CRY_F, fixed=[dict(x=PANEL, y=F_BRAND_Y, size=66, fit=290, color='#111111', starY=True, **YB)], qr=QR_F)

# ================================================================ #05 Sao Kim Tuyến
GS_C = strip_slots(150, 42, 40, 16)
GS_F = F_STD
add(id='C-gold-stars', mode='C', set='05', name='Sao Kim Tuyến', style='gstars', background='#ffffff', cut2inch=True, gold=.5, count=16,
    outline='#222222', canvas=CP, slots=GS_C, fixed=[dict(xs=[44, 644], y=112, size=52, align='left', color='#333333', **YB)], qr=QR_C)
add(id='F-gold-stars', mode='F', set='05', name='Sao Kim Tuyến', style='gstars', background='#ffffff', gold=.5, count=20,
    outline='#222222', slots=GS_F, fixed=[dict(x=PANEL, y=F_BRAND_Y, size=72, fit=300, color='#333333', **YB)], qr=QR_F)
add(id='F-gold-stars-blush', mode='F', set='05', name='Sao Kim Tuyến Hồng', style='gstars', background='#fdeef0', gold=.8, count=22,
    outline='#3a2a2e', slots=GS_F, fixed=[dict(x=PANEL, y=F_BRAND_Y, size=72, fit=300, color='#3a2a2e', **YB)], qr=QR_F)


# ================================================================ #06 Sự kiện – Orientation Day (ẩn mặc định)
def ori_texts(t, t2, g):
    G = 'event-orientation'; base = dict(color='#ffffff', stroke='#1d3a8a', rotate=-6)
    return [T(G, 'title', **t, ff=SANS, weight='800', italic=True, strokeW=10, **base),
            T(G, 'title2', **t2, ff=HAND, weight='700', strokeW=8, **base),
            T(G, 'tagline', **g, ff=SANS, weight='700', strokeW=6, **base)]


ORI_BRAND = dict(text='YOUNG BOOTH', color='#ffffff', ls=4, **BRAND_SERIF)
# Khung SỰ KIỆN → thư viện eventFrames (chỉ dùng trong Luồng sự kiện, không bao giờ hiện ở luồng thường).
# file = đường dẫn trong C:\YoungBooth-Frames (không có đuôi .png). band = mép trên vùng mây (tính trong mỗi dải).
add(id='EV-C-orientation', mode='C', set='06', name='Orientation Day', style='orient', background='#3fb6e8', textGroup='event-orientation',
    lib='event', file='events/orientation/C-orientation', cut2inch=True, canvas=CP, band=1420, photos=3, slots=strip_slots(130, 380, 36, 18, n=3),
    texts=ori_texts(dict(xs=[330, 930], y=1500, size=52), dict(xs=[470, 1070], y=1515, size=36), dict(xs=[320, 920], y=1548, size=22)),
    fixed=[dict(xs=[300, 900], y=1780, size=14, **ORI_BRAND)], qr=QR_C)
add(id='EV-B-orientation', mode='B', set='06', name='Orientation Day', style='orient', background='#3fb6e8', textGroup='event-orientation',
    lib='event', file='events/orientation/B-orientation', photos=2, band=880, slots=[S(40, 150, 850, 640), S(910, 150, 850, 640)],
    texts=ori_texts(dict(x=900, y=990, size=80), dict(x=1130, y=1008, size=54), dict(x=890, y=1050, size=32)),
    fixed=[dict(x=900, y=1182, size=15, **ORI_BRAND)], qr=qr(120, (1620, 1020)))

# ================================================================ #07 Bầu Trời Sao
NS = dict(text='Young Booth', ff=SCRIPT, color='#f5f5f5', twinkle=True)
add(id='C-night-sky', mode='C', set='07', name='Bầu Trời Sao', style='night', background='#0b0b0d', cut2inch=True, count=62,
    canvas=CP, slots=CRY_C, fixed=[dict(xs=[560, 1160], y=1700, size=52, align='right', **NS)], qr=qr(110, (36, 1648), (636, 1648)))
add(id='F-night-sky', mode='F', set='07', name='Bầu Trời Sao', style='night', background='#0b0b0d', count=62,
    slots=CRY_F, fixed=[dict(x=PANEL + 18, y=F_BRAND_Y, size=66, fit=280, **NS)], qr=QR_F)
add(id='F-night-sky-violet', mode='F', set='07', name='Bầu Trời Sao – Tím Đêm', style='night', background='#140d2a', violet=True, count=62,
    slots=CRY_F, fixed=[dict(x=PANEL + 18, y=F_BRAND_Y, size=66, fit=280, **NS)], qr=QR_F)


# ================================================================ #08 Quốc Khánh 02.09 (dịp lễ, ẩn mặc định)
def two(*pts):
    """Toạ độ cho CẢ 2 dải Nhật Ký: mỗi bộ (x, y, …) ở dải trái + bản dịch sang dải phải (x + 600)."""
    return [(p[0] + dx, *p[1:]) for dx in (0, 600) for p in pts]


def vb(x, cy, color, size, ff=SERIF, weight=600, text='YOUNG BOOTH', ls=None):
    """Chữ thương hiệu XOAY DỌC (đọc từ dưới lên), (x, cy) = tâm."""
    return dict(text=text, x=x, y=cy, size=size, color=color, ff=ff, weight=weight, rotate=-90, vcenter=True,
                ls=size * .35 if ls is None else ls)


def hb(color, size, ff=SERIF, weight=600, text='YOUNG BOOTH', **pos):
    """Chữ thương hiệu NẰM NGANG (bản tờ ngang thay cho chữ dọc ở mép giấy)."""
    return dict(text=text, size=size, color=color, ff=ff, weight=weight, ls=round(size * .35), **pos)


def qk_texts(d, t):
    g = 'quockhanh'
    return [T(g, 'date', **d, align='left', ff=SANS, weight='800', italic=True, color='#d42a2a', stroke='#ffffff', strokeW=12, rotate=-4),
            T(g, 'title', **t, ff=SANS, weight='800', color='#d42a2a')]


QK = dict(hidden=True, holiday='quockhanh')
QK08_C = strip_slots(50, 170, 50, 12)
QK08_VB = [vb(575, 600, '#b5523b', 22), vb(1175, 600, '#b5523b', 22), vb(25, 1400, '#b5523b', 22), vb(625, 1400, '#b5523b', 22)]
add(id='C-quoc-khanh', mode='C', set='08', name='Quốc Khánh 02.09', style='qk08', background='#f8eedb', textGroup='quockhanh', cut2inch=True, **QK,
    canvas=CP, slots=QK08_C,
    texts=qk_texts(dict(xs=[40, 640], y=862, size=48), dict(xs=[390, 990], y=1740, size=48, fit=250)),
    fixed=QK08_VB,
    fw=two((62, 62, 52), (215, 1716, 36), (550, 1690, 26)), hflags=two((548, 442, 56)), nonla=two((528, 1218, 70, 64)),
    qr=qr(110, (40, 1648), (640, 1648)))
# Bản THƯỜNG NGÀY của khung #08 (chủ app chọn 13/10/2026): giữ nền tia nắng + pháo hoa, bỏ mọi chữ / hình liên quan 2/9 → hiện quanh năm.
add(id='C-sunburst', mode='C', set='08', name='Tia Nắng Pháo Hoa', style='qk08', everyday=True, background='#f8eedb', cut2inch=True,
    canvas=CP, slots=QK08_C,
    fixed=QK08_VB + [dict(text='Young Booth', xs=[372, 972], y=1748, size=58, ff=SCRIPT, color='#b5523b')],
    fw=two((62, 62, 52), (550, 1690, 26), (556, 442, 30)),
    qr=qr(110, (40, 1648), (640, 1648)))
add(id='F-quoc-khanh', mode='F', set='08', name='Quốc Khánh 02.09', style='qk08', background='#f8eedb', textGroup='quockhanh', **QK,
    slots=grid2x2_wide_slots(70, 70, 70, 380, 14),
    texts=qk_texts(dict(x=1440, y=190, size=76), dict(x=1610, y=690, size=58, fit=320)),
    fixed=[hb('#b5523b', 18, x=1610, y=740)],
    fw=[(105, 100, 85), (1736, 300, 50), (1460, 960, 40)], hflags=[(1700, 830, 64)],
    nonla=[(1440, 790, 120, 100)], kid=[(1530, 250, 170, 380)],
    qr=QR_F_CORNER)


# ================================================================ #09 Độc Lập – Xanh Nhạt / #11 Độc Lập – Đỏ Bóng (chung chữ qk-motto)
def motto_texts(mode, col):
    g = 'qk-motto'; base = dict(ff=COND, weight='600', color=col)
    if mode == 'C':
        return [T(g, 'header', xs=[100, 700], y=80, size=24, fit=440, align='left', **base),
                T(g, 'title', xs=[100, 700], y=1760, size=26, fit=120, align='left', **base),
                T(g, 'years', xs=[540, 1140], y=1700, size=24, fit=180, align='right', **base)]
    return [T(g, 'header', x=120, y=84, size=34, fit=1200, align='left', **base),
            T(g, 'title', x=1610, y=600, size=40, fit=320, **base),
            T(g, 'years', x=1610, y=660, size=34, fit=320, **base)]


for _id, _name, _tone, _col, _bg, _set in [('qk-blue', 'Độc Lập – Xanh Nhạt', 'blue', '#1f2a44', '#d6e6f1', '09'),
                                           ('qk-red-gloss', 'Độc Lập – Đỏ Bóng', 'red', '#ffffff', '#d7261e', '11')]:
    add(id='C-' + _id, mode='C', set=_set, name=_name, style='motto', tone=_tone, background=_bg, textGroup='qk-motto', cut2inch=True, **QK,
        canvas=CP, slots=strip_slots(110, 150, 40, 24), texts=motto_texts('C', _col),
        fixed=[vb(580, 520, _col, 18), vb(1180, 520, _col, 18), vb(20, 1300, _col, 18), vb(620, 1300, _col, 18)],
        stars=two((40, 48, 38, 1), (556, 868, 30, -1), (40, 1702, 28, 1)),
        qr=qr(110, (234, 1648), (834, 1648)))
    add(id='F-' + _id, mode='F', set=_set, name=_name, style='motto', tone=_tone, background=_bg, textGroup='qk-motto', **QK,
        slots=grid2x2_wide_slots(120, 50, 50, 380, 24), texts=motto_texts('F', _col), fixed=[hb(_col, 20, ff=COND, x=1610, y=730)],
        stars=[(58, 64, 60, 1), (1720, 220, 56, -1), (1470, 860, 46, 1)],
        qr=QR_F_CORNER)


# ================================================================ #10 Quốc Khánh 2.9 – Đỏ Trắng
def q29_texts(b, h, f):
    g = 'qk-29'; base = dict(ff=SANS, weight='800', color='#d42a2a')
    return [T(g, 'badge', **b, align='left', **base), T(g, 'header', **h, ls=1, **base), T(g, 'footer', **f, ls=1, **base)]


Q29_RED = '#c62828'
add(id='C-qk-29', mode='C', set='10', name='Quốc Khánh 2.9 – Đỏ Trắng', style='q29', background='#ffffff', textGroup='qk-29', cut2inch=True, **QK,
    canvas=CP, slots=strip_slots(110, 110, 40, 14),
    texts=q29_texts(dict(xs=[50, 650], y=82, size=44), dict(xs=[330, 930], y=76, size=20, fit=280), dict(xs=[300, 900], y=1760, size=20, fit=250)),
    fixed=[vb(582, 900, Q29_RED, 16, ff=SANS, weight=700), vb(1182, 900, Q29_RED, 16, ff=SANS, weight=700)],
    flags=two((512, 34, 52)), skylines=two((24, 1782, 130, 62)), carets=two((20, 1000, 3, 14), (580, 300, 3, 14)),
    qr=QR_C)
add(id='F-qk-29', mode='F', set='10', name='Quốc Khánh 2.9 – Đỏ Trắng', style='q29', background='#ffffff', textGroup='qk-29', **QK,
    slots=grid2x2_wide_slots(130, 50, 50, 380, 12),
    texts=q29_texts(dict(x=60, y=104, size=72), dict(x=760, y=96, size=30, fit=700), dict(x=1610, y=760, size=30, fit=330)),
    fixed=[hb(Q29_RED, 20, ff=SANS, weight=700, x=1610, y=810)],
    chevs=[(250, 80, 4, 22, False), (1470, 690, 4, 18, True)], flags=[(1560, 40, 70)], buildings=[(1660, 34, 74)],
    hflags=[(1610, 580, 80)], skylines=[(1432, 1180, 340, 96)], carets=[(25, 700, 3, 18)],
    qr=qr(120, (1538, 260)))


# ================================================================ #12 Độc Lập – Trắng Cờ Hoa
def wf_texts(k, h):
    g = 'qk-white-flags'
    return [T(g, 'kicker', **k, ff=HAND, weight='600', color='#1a1a1a'), T(g, 'header', **h, ff=HAND, weight='700', color='#1a1a1a')]


add(id='C-qk-white-flags', mode='C', set='12', name='Độc Lập – Trắng Cờ Hoa', style='wflags', background='#ffffff', textGroup='qk-white-flags',
    cut2inch=True, **QK, canvas=CP, slots=strip_slots(170, 150, 40, 14),
    texts=wf_texts(dict(xs=[300, 900], y=62, size=22), dict(xs=[300, 900], y=120, size=38, fit=330)),
    fixed=[dict(text='YOUNG BOOTH', xs=[470, 1070], y=1712, size=13, ls=4, color='#555555', **BRAND_SERIF)],
    wflag=two((502, 92, 70)), langbac=two((40, 1658, 190, 124)),
    qr=qr(110, (234, 1648), (834, 1648)))
add(id='F-qk-white-flags', mode='F', set='12', name='Độc Lập – Trắng Cờ Hoa', style='wflags', background='#ffffff', textGroup='qk-white-flags',
    **QK, slots=grid2x2_wide_slots(170, 50, 50, 380, 16),
    texts=wf_texts(dict(x=700, y=70, size=30), dict(x=700, y=138, size=56, fit=1000)),
    fixed=[dict(text='YOUNG BOOTH', x=1610, y=740, size=18, ls=6, color='#555555', **BRAND_SERIF)],
    wflag=[(1620, 60, 96)], langbac=[(1436, 780, 340, 130)],
    qr=qr(120, (1538, 440)))

# ================================================================ #13 Độc Lập – Đỏ Thẫm Hoa Văn
MAR = dict(ff=SANS, weight='800', color='#ffd21f', align='right')
MAR_B = dict(text='YOUNG BOOTH', ls=5, color='#f6d9a8', **BRAND_SERIF)
add(id='C-qk-maroon', mode='C', set='13', name='Độc Lập – Đỏ Thẫm Hoa Văn', style='maroon', background='#8e1717', textGroup='qk-maroon',
    cut2inch=True, **QK, canvas=CP, slots=strip_slots(110, 120, 40, 30, 36),
    texts=[T('qk-maroon', 'header', xs=[560, 1160], y=74, size=24, fit=330, **MAR)],
    fixed=[dict(xs=[300, 900], y=1776, size=13, **dict(MAR_B, ls=4))],
    wflags=two((46, 1650, 190)), skylines=two((20, 1794, 250, 65)),
    qr=QR_C)
add(id='F-qk-maroon', mode='F', set='13', name='Độc Lập – Đỏ Thẫm Hoa Văn', style='maroon', background='#8e1717', textGroup='qk-maroon',
    **QK, slots=grid2x2_wide_slots(40, 40, 40, 400, 20, 40),
    texts=[T('qk-maroon', 'header', x=1607, y=96, size=30, fit=340, **dict(MAR, align='center'))],
    fixed=[dict(x=1607, y=650, size=16, **MAR_B)],
    logo=(1532, 140, 150, 150), wflags=[(1470, 720, 260)], skylines=[(1420, 1194, 370, 96)],
    qr=qr(120, (1535, 400)))

# ================================================================ #14 Không Gì Quý Hơn Độc Lập Tự Do – Đồng
GOLD = '#f1d58a'
BRZ_C = (241, 213, 138, 217)
BRZ_VS = dict(text='Young Booth', ff=SCRIPT, weight=400, ls=0)
add(id='C-qk-bronze', mode='C', set='14', name='Không Gì Quý Hơn Độc Lập Tự Do', style='bronze', background='#7b5e2d', textGroup='qk-bronze',
    cut2inch=True, **QK, canvas=CP, slots=strip_slots(40, 240, 40, 14),
    texts=[T('qk-bronze', 'quote', xs=[330, 930], y=1640, w=230, lh=32, size=24, ff=SCRIPT, color=GOLD)],
    fixed=[vb(582, 500, BRZ_C, 28, **BRZ_VS), vb(1182, 500, BRZ_C, 28, **BRZ_VS), vb(18, 1250, BRZ_C, 28, **BRZ_VS), vb(618, 1250, BRZ_C, 28, **BRZ_VS)],
    stars=two((112, 1640, 62)),
    qr=QR_C)
add(id='F-qk-bronze', mode='F', set='14', name='Không Gì Quý Hơn Độc Lập Tự Do', style='bronze', background='#7b5e2d', textGroup='qk-bronze',
    **QK, slots=grid2x2_wide_slots(40, 40, 40, 400, 14),
    texts=[T('qk-bronze', 'kicker', x=1607, y=96, size=18, ff=SANS, weight='700', color=GOLD, ls=2),
           T('qk-bronze', 'header', x=1607, y=130, size=22, ff=SANS, weight='700', color=GOLD, ls=2),
           T('qk-bronze', 'title', x=1607, y=172, size=30, ff=SANS, weight='800', color=GOLD),
           T('qk-bronze', 'badge', x=1607, y=300, size=100, ff=SANS, weight='800', color=GOLD),
           T('qk-bronze', 'quote', x=1607, y=420, w=330, lh=40, size=30, ff=SCRIPT, color=GOLD)],
    fixed=[dict(text='Young Booth', x=1607, y=990, size=40, ff=SCRIPT, weight=400, color=BRZ_C)],
    stars=[(1607, 800, 82)],
    qr=QR_F_CORNER)

# ================================================================ #16 Thư Bưu Chính 2/9
AIR = dict(ff=NSERIF, weight='700', color='#c8252b', align='left')
add(id='C-qk-airmail', mode='C', set='16', name='Thư Bưu Chính 2/9', style='airmail', background='#f3ece0', textGroup='qk-airmail',
    cut2inch=True, **QK, canvas=CP, slots=strip_slots(40, 420, 40, 16),
    texts=[T('qk-airmail', 'para2', xs=[44, 644], y=1440, w=300, lh=30, size=22, **AIR)],
    stamps=two((385, 1420, 170, 150)), logos=two((40, 1760, 24)), buildings=two((380, 1600, 180, 160)),
    qr=qr(110, (40, 1580), (640, 1580)))
add(id='F-qk-airmail', mode='F', set='16', name='Thư Bưu Chính 2/9 (3 ảnh)', style='airmail', background='#f3ece0', textGroup='qk-airmail',
    **QK, slots=[S(50, 50, 820, 530), S(890, 50, 820, 530), S(50, 610, 820, 530)],
    texts=[T('qk-airmail', 'para1', x=1250, y=670, w=480, lh=40, size=30, **AIR),
           T('qk-airmail', 'para2', x=1250, y=800, w=480, lh=36, size=26, **AIR)],
    stamps=[(900, 640, 320, 270)], logos=[(904, 1118, 30)], buildings=[(1180, 960, 220, 150)],
    qr=qr(120, (1586, 990)))

# ================================================================ #17 Trung Thu (dịp lễ, ẩn mặc định)
TT = dict(hidden=True, holiday='trungthu')
TT_T = dict(ff=ROUND, weight='700', color='#ffffff')
add(id='C-trungthu', mode='C', set='17', name='Trung Thu', style='moon', background='#4a2a9e', textGroup='trungthu', cut2inch=True, **TT,
    canvas=CP, slots=strip_slots(60, 200, 30, 14),
    texts=[T('trungthu', 'title', xs=[300, 900], y=1690, size=30, fit=290, **TT_T)],
    fixed=[dict(text='Young Booth', xs=[300, 900], y=1736, size=22, **TT_T)],
    qr=QR_C)
add(id='F-trungthu', mode='F', set='17', name='Trung Thu', style='moon', background='#4a2a9e', textGroup='trungthu', **TT,
    slots=grid2x2_wide_slots(60, 60, 60, 380, 6),
    texts=[T('trungthu', 'title', x=1610, y=190, size=44, fit=330, **TT_T)],
    fixed=[dict(text='Young Booth', x=1610, y=246, size=30, **TT_T)],
    kids=(1440, 480, 340, 340), trees=[(1530, 1130)],
    qr=qr(120, (1538, 290)))


# ================================================================================================ vẽ
class Ctx:
    def __init__(self, f, fonts, asset_dir):
        self.f, self.fonts, self.asset_dir = f, fonts, asset_dir
        self.W, self.H = f['canvas']
        self.ph = []          # ô giữ chỗ (chỉ vẽ trên thumb)
        self.missing = []     # asset thiếu nhưng đã vẽ vector thay thế
        self.keep = keepouts(f, fonts)
        # Khung cắt đôi: dải dọc (Nhật Ký 1200×1800) cắt x=600; dải ngang (Nhật Ký 1800×1200, Chia Đôi) cắt y=600.
        self.cut_x = 600 if (f['mode'] == 'C' and self.W == 1200) else None
        self.cut_y = 600 if (f.get('cut2inch') and self.W == 1800) else None

    def strips(self):
        """Các dải (ox, oy, w, h) — trang trí vẽ riêng từng dải, không vắt qua đường cắt."""
        if self.cut_x: return [(0, 0, 600, self.H), (600, 0, 600, self.H)]
        if self.cut_y: return [(0, 0, self.W, 600), (0, 600, self.W, 600)]
        return [(0, 0, self.W, self.H)]

    def asset(self, rel, img, box, label, align='center', alpha=1.0, vector=False):
        """Dán asset bản quyền nếu có. Thiếu → bản in bỏ qua; thumb hiện ô giữ chỗ (trừ khi có hình vector thay thế)."""
        a = load_asset(os.path.join(self.asset_dir, rel))
        if a is not None: paste_fit(img, a, *box, align=align, alpha=alpha); return True
        if vector: self.missing.append(os.path.basename(rel))
        else: self.ph.append((box, label))
        return False


def _instances(t):
    xs = t['xs'] if 'xs' in t else [t['x']]
    ys = t['ys'] if 'ys' in t else [t['y']]
    return [(x, y) for x in xs for y in ys]


def text_box(fonts, t, s, x, y):
    fl = fonts.get(_family(t.get('ff')), t.get('weight', 400), bool(t.get('italic')), t['size'])
    ls = t.get('ls', 0) or 0
    if t.get('w'):
        w = t['w']; n = max(1, math.ceil(text_width(s, fl, ls) / w)); h0, h1 = t['size'] * .9, (n - 1) * (t.get('lh') or t['size'] * 1.3) + t['size'] * .3
    else:
        w = max(min(text_width(s, fl, ls), t.get('fit') or 1e9), t.get('_minw', 0)); h0, h1 = t['size'] * .9, t['size'] * .3
    if t.get('vcenter'):
        return (x - t['size'] * .6, y - w / 2, x + t['size'] * .6, y + w / 2)
    a = t.get('align', 'center')
    x0 = x if a == 'left' else x - w if a == 'right' else x - w / 2
    return (x0, y - h0, x0 + w, y + h1)


def keepouts(f, fonts):
    """Vùng không rải hoạ tiết: ô QR (cả nền trắng), chữ động (theo bề rộng tối đa), chữ thương hiệu,
    vùng khai báo thêm f['keep'] (vd dải logo · chữ · QR của bản in chuẩn)."""
    k = [tuple(b) for b in f.get('keep', [])]
    q = f['qr']
    if q:
        tile = q['size'] * 1.2
        k += [(p['x'] - 8, p['y'] - 8, p['x'] + tile + 8, p['y'] + tile + 8) for p in q['at']]
    for t in f['texts'] + f['fixed']:
        s = t.get('value', t.get('text', ''))
        if f.get('keepFit') and 'text' not in t:   # chữ động: giữ chỗ cho chữ DÀI NHẤT admin có thể nhập (đủ fit), ô ngày trống = ngày mẫu
            if t['id'] == 'date' and not s: s = '00 . 00 . 0000'
            if t.get('fit') and not t.get('w'): s = s or 'M'; t = dict(t, _minw=t['fit'])
        for x, y in _instances(t):
            b = text_box(fonts, dict(t, w=t.get('w')), s, x, y)
            k.append((b[0] - 10, b[1] - 10, b[2] + 10, b[3] + 10))
    return k


def _sdist(px, py, b):
    """Khoảng cách có dấu tới hình chữ nhật b (dương = ở ngoài, âm = ở trong)."""
    dx = max(b[0] - px, 0, px - b[2]); dy = max(b[1] - py, 0, py - b[3])
    if dx or dy: return math.hypot(dx, dy)
    return -min(px - b[0], b[2] - px, py - b[1], b[3] - py)


def free_spot(c, R, r, allow, region=None, tries=400, edge=-0.4, avoid=()):
    """Chọn vị trí ngẫu nhiên (seed cố định) cho hoạ tiết bán kính r: lấn vào ô ảnh tối đa `allow` px,
    không chạm QR / chữ, không vắt qua đường cắt; edge = phần bán kính được tràn mép giấy (âm = được tràn)."""
    x0, y0, x1, y1 = region or (0, 0, c.W, c.H)
    slots = [(s['x'], s['y'], s['x'] + s['w'], s['y'] + s['h']) for s in c.f['slots']]
    near = [b for b in slots if b[2] > x0 and b[0] < x1 and b[3] > y0 and b[1] < y1]
    for _ in range(tries):
        if near and R.random() < .65:  # ưu tiên sát mép ô ảnh (khe, góc, viền) — lấn vào ảnh tối đa `allow`
            b = near[int(R.random() * len(near))]; side = int(R.random() * 4); d = r - allow + R.random() * (allow + 26)
            t = R.random()
            x, y = [(b[0] + (b[2] - b[0]) * t, b[1] - d), (b[2] + d, b[1] + (b[3] - b[1]) * t),
                    (b[0] + (b[2] - b[0]) * t, b[3] + d), (b[0] - d, b[1] + (b[3] - b[1]) * t)][side]
            if not (x0 <= x <= x1 and y0 <= y <= y1): continue
        else:
            x, y = x0 + R.random() * (x1 - x0), y0 + R.random() * (y1 - y0)
        if any(r - _sdist(x, y, b) > allow for b in slots): continue
        if any(_sdist(x, y, b) < r for b in c.keep): continue
        if any(math.hypot(x - ax, y - ay) < r + ar for ax, ay, ar in avoid): continue
        if c.cut_x and abs(x - c.cut_x) < r + 6: continue
        if c.cut_y and abs(y - c.cut_y) < r + 6: continue
        if x < r * edge or y < r * edge or x > c.W - r * edge or y > c.H - r * edge: continue
        return x, y
    return None


def scatter(c, R, n, size_fn, allow, draw_fn, region=None, edge=-0.4, spread=1.0):
    placed = []
    for i in range(n):
        r = size_fn(i)
        p = free_spot(c, R, r, allow, region, edge=edge, avoid=[(x, y, rr * spread) for x, y, rr in placed])
        if p: placed.append((p[0], p[1], r)); draw_fn(p[0], p[1], r, i)
    return placed


# ---------------------------------------------------------------- chữ cố định (thương hiệu) trong PNG
def draw_fixed(img, c):
    for t in c.f['fixed']:
        for x, y in _instances(t):
            o = dict(t)
            if o.get('starY'): brand_star_y(img, c.fonts, t['text'], x, y, o); continue
            if o.get('twinkle'): night_brand(img, c.fonts, t['text'], x, y, o); continue
            if o.get('vcenter'): vtext(img, c.fonts, t['text'], x, y, o); continue
            bb = draw_text(img, c.fonts, t['text'], x, y, o)
            if o.get('flourish') and bb:
                fl_w = (bb[2] - bb[0]) * .62; cy = bb[3] + t['size'] * .08
                stroke_poly(img, cubic((x - fl_w / 2, cy), (x - fl_w / 6, cy + t['size'] * .14), (x + fl_w / 6, cy - t['size'] * .14),
                                       (x + fl_w / 2, cy)), rgba(o['color'], .55), max(1.5, t['size'] * .025), closed=False)


def vtext(img, fonts, s, cx, cy, o):
    """Chữ dọc căn tâm (cx, cy): vẽ ngang căn giữa rồi xoay quanh tâm thật của khối chữ."""
    from PIL import Image as _I
    size = o['size']; tmp = _I.new('RGBA', (int(size * len(s) * 1.6 + 200), int(size * 4)), (0, 0, 0, 0))
    o2 = {k: v for k, v in o.items() if k not in ('rotate', 'vcenter')}
    if o2.get('color') is None: o2['color'] = '#000000'
    draw_text(tmp, fonts, s, tmp.width / 2, tmp.height / 2, o2)
    bb = tmp.getbbox()
    if not bb: return
    piece = tmp.crop(bb).rotate(-o.get('rotate', -90), expand=True, resample=Image.BICUBIC)
    comp(img, piece, cx - piece.width / 2, cy - piece.height / 2)


def brand_star_y(img, fonts, s, x, y, o):
    """'Young Booth' với sao đen lớn sau chữ Y; chữ Y trắng viền đen, phần còn lại đen."""
    fl = fonts.get(_family(o['ff']), 400, False, o['size'])
    full = text_width(s, fl); yw = text_width('Y', fl)
    sx = x if o.get('align') == 'left' else x - full if o.get('align') == 'right' else x - full / 2
    draw_star(img, sx + yw * .5, y - o['size'] * .32, o['size'] * .8, '#111111', rot=.2)
    draw_text(img, fonts, 'Y', sx, y, dict(o, align='left', color='#ffffff', stroke='#111111', strokeW=max(3, o['size'] * .07)))
    draw_text(img, fonts, s[1:], sx + yw, y, dict(o, align='left'))


def night_brand(img, fonts, s, x, y, o):
    """'✦ Young Booth' trắng: ✦ vẽ vector (font nhúng không có ký tự này) + glow nhẹ."""
    fl = fonts.get(_family(o['ff']), 400, False, o['size'])
    w = text_width(s, fl); g = o['size'] * .55
    sx = x if o.get('align') == 'left' else x - w if o.get('align') == 'right' else x - w / 2
    if o.get('align') == 'left': tx = sx + g * 1.2
    else: tx = sx; sx = sx - g * 1.2
    glow_star(img, sx + g * .45, y - o['size'] * .32, g * .45, '#ffffff', four=True)
    draw_text(img, fonts, s, tx, y, dict(o, align='left'))


# ---------------------------------------------------------------- phong cách
def st_plain_bg(img, c, R):
    rect(img, 0, 0, c.W, c.H, c.f['background'])


def st_clover_bg(img, c, R):
    W, H = c.W, c.H
    rect(img, 0, 0, W, H, '#c3d1ba')
    blobs = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for ox, oy, W2, H2 in c.strips():   # dải cỏ đậm ở đáy MỖI dải (band tính trong dải)
        band, bot = oy + c.f['band'], oy + H2
        edge = [(x, band + math.sin(x / 90 + R.random() * .2) * 10 - 6 + math.sin(x / 37) * 4) for x in range(ox, ox + W2 + 30, 30)]
        pts = [(ox, bot)] + edge + [(ox + W2, bot)]
        fill_poly(img, pts, lambda w, h, x0, y0: lin_grad(w, h, (0, band - y0), (0, bot - y0), [(0, '#a9bfa0'), (1, '#8fab88')]), blur=3)
        for i in range(7 if c.cut_x else 14 if H2 > 700 else 8):
            col = (255, 255, 255, 36) if R.random() > .5 else (90, 130, 80, 46)
            cx, cy, r = ox + R.random() * W2, band + R.random() * (bot - band), 60 + R.random() * 90
            circle(blobs, cx, cy, r, col)
    blobs = blobs.filter(ImageFilter.GaussianBlur(36))
    if c.cut_y:   # hoạ tiết mờ không vắt qua đường cắt
        a = np.asarray(blobs).copy(); a[c.cut_y - 2:c.cut_y + 2, :, 3] = 0; blobs = Image.fromarray(a, 'RGBA')
    img.alpha_composite(blobs)


def st_clover_over(img, c, R):
    """Họa tiết màu nước tự vẽ (frame_kit.clover_cluster / leaves_wc); có file PNG bản quyền trong assets/clover thì dùng file."""
    for i, (x, y, s) in enumerate(c.f.get('leaves', [])):
        if not c.asset('clover/leaves.png', img, (x - 90 * s, y - 70 * s, 180 * s, 150 * s), 'leaves.png', vector=True):
            leaves_wc(img, x, y, s, seed=31 + i)
    for i, (x, y, size, a) in enumerate(c.f.get('clovers', [])):
        name = 'clover/clover-small.png' if a < 1 else 'clover/clover-big.png'
        if not c.asset(name, img, (x - size / 2, y - size / 2, size, size), os.path.basename(name), alpha=a, vector=True):
            clover_cluster(img, x, y, size, seed=11 + i * 7, big=a >= 1, alpha=1.0 if a >= 1 else .62)


def st_white_bg(img, c, R):
    rect(img, 0, 0, c.W, c.H, c.f.get('background', '#ffffff'))


def st_gems_over(img, c, R):
    f = c.f
    pk, cl = load_asset(os.path.join(c.asset_dir, 'gems/gem-pink.png')), load_asset(os.path.join(c.asset_dir, 'gems/gem-clear.png'))
    big = f.get('big', 0)

    def size(i): return (15 + R.random() * 3) if i < big else (7 + R.random() * 6 if R.random() < .75 else 11 + R.random() * 4)

    def draw(x, y, r, i):
        is_pink = R.random() < f['pink']
        a = pk if is_pink else cl
        if a is not None: paste_fit(img, a, x - r, y - r, r * 2, r * 2)
        else: gem(img, x, y, r, is_pink)
    # ưu tiên giao điểm/khe/góc ô: lấy mẫu gần mép ô ảnh, lấn tối đa 10px
    scatter(c, R, f['count'], size, 10, draw, edge=0.2, spread=4)


def st_bstars_over(img, c, R):
    f = c.f; big = f.get('big', 0)

    def size(i):
        if i < big: return 36 + R.random() * 10
        q = R.random()
        return 7 + R.random() * 5 if q < .6 else 14 + R.random() * 8 if q < .9 else 25 + R.random() * 10
    scatter(c, R, f['count'], size, 20, lambda x, y, r, i: draw_star(img, x, y, r, '#111111', rot=R.random() * 1.26), edge=0.1, spread=2.2)


def st_gstars_over(img, c, R):
    f = c.f
    for s in f['slots']:  # viền đen mảnh 3px ngay NGOÀI mép ô
        stroke_rect(img, s['x'] - 1.5, s['y'] - 1.5, s['x'] + s['w'] + 1.5, s['y'] + s['h'] + 1.5, f['outline'], 3)
    n = 0; placed = []
    order = list(range(len(f['slots']))); R.shuffle(order)
    for si in order:  # sao "đính" ở góc ô
        if n >= f['count'] * .6: break
        s = f['slots'][si]
        cx, cy = [(s['x'], s['y']), (s['x'] + s['w'], s['y']), (s['x'], s['y'] + s['h']), (s['x'] + s['w'], s['y'] + s['h'])][int(R.random() * 4)]
        r = 10 + R.random() * 6
        x, y = cx + (R.random() - .5) * 14, cy + (R.random() - .5) * 14
        if any(_sdist(x, y, b) < r for b in c.keep): continue
        if (c.cut_x and abs(x - c.cut_x) < r + 6) or (c.cut_y and abs(y - c.cut_y) < r + 6): continue
        metal_star(img, x, y, r, R.random() < f['gold'], R.random()); placed.append((x, y, r)); n += 1
    rest = f['count'] - n
    scatter(c, R, rest, lambda i: 6 + R.random() * 6, 12, lambda x, y, r, i: metal_star(img, x, y, r, R.random() < f['gold'], R.random()),
            edge=0.3, spread=3)


def st_night_bg(img, c, R):
    if c.f.get('violet'):
        img.alpha_composite(lin_grad(c.W, c.H, (0, 0), (0, c.H), [(0, '#1b1035'), (1, '#0d0a1f')]))
    else:
        rect(img, 0, 0, c.W, c.H, c.f['background'])


def st_night_over(img, c, R):
    f = c.f
    lowest = max(s['y'] + s['h'] for s in f['slots'])

    def size(i): return 4 + (R.random() ** 2.2) * 13

    def draw(x, y, r, i):
        col = '#d9ccff' if f.get('violet') and R.random() < .3 else '#ffffff'
        glow_star(img, x, y, r, col, four=R.random() < .4)
    scatter(c, R, int(f['count'] * .7), size, 8, draw, edge=0.3, spread=2)
    if lowest < c.H - 60:  # dải đen dưới cùng: dày hơn
        scatter(c, R, int(f['count'] * .3), size, 0, draw, region=(0, lowest, c.W, c.H), edge=0.3, spread=1.6)
    for _ in range(int(f['count'] * 1.2)):  # bụi sao li ti
        p = free_spot(c, R, 2, 0, edge=0.5)
        if p: circle(img, p[0], p[1], .8 + R.random() * 1.2, (255, 255, 255, 120 + int(R.random() * 120)))


def st_orient_bg(img, c, R):
    rect(img, 0, 0, c.W, c.H, c.f['background'])


def sign_diamond(img, x, y, ds):
    rect(img, x - 3, y, x + 3, y + ds * 2.2, '#8a97a6')
    sq = [(x, y - ds * .72), (x + ds * .72, y), (x, y + ds * .72), (x - ds * .72, y)]
    fill_poly(img, sq, '#2f6fd6'); stroke_poly(img, [(x, y - ds * .6), (x + ds * .6, y), (x, y + ds * .6), (x - ds * .6, y)], '#ffffff', ds * .06)
    stroke_poly(img, [(x - ds * .22, y + ds * .22), (x + ds * .02, y - ds * .05), (x - ds * .05, y + ds * .06), (x + ds * .22, y - ds * .22)],
                '#ffffff', ds * .08, closed=False)


def sign_arrow(img, x, y, w, h):
    rect(img, x + w / 2 - 3, y, x + w / 2 + 3, y + h * 2.6, '#8a97a6')
    rect(img, x, y, x + w, y + h, '#23a38a', radius=6); stroke_rect(img, x + 5, y + 5, x + w - 5, y + h - 5, '#ffffff', 3, radius=4)
    stroke_poly(img, [(x + w * .78, y + h / 2), (x + w * .25, y + h / 2)], '#ffffff', h * .12, closed=False)
    fill_poly(img, [(x + w * .18, y + h / 2), (x + w * .34, y + h * .25), (x + w * .34, y + h * .75)], '#ffffff')


def st_orient_over(img, c, R):
    f = c.f; band = f['band']
    if c.cut_x:   # Nhật Ký: 2 dải dọc 600×1800 (giữ nguyên bản cũ)
        for ox, oy, W2, H2 in c.strips():
            k = W2 / 1200; lh = 70; cx = ox + W2 / 2
            c.asset('events/orientation/logo-1.png', img, (cx - lh * 2.3 - 12, 30, lh * 2.3, lh), 'LOGO 1', align='right')
            c.asset('events/orientation/logo-2.png', img, (cx + 12, 30, lh * 2.3, lh), 'LOGO 2', align='left')
            for i in range(8):
                cloud(img, ox + (i / 7) * W2 * .98 + 10, c.H - (30 + R.random() * 50) * 1.3, (90 + R.random() * 50) * k * 1.3)
            cloud(img, ox + W2 * .1, band + 70 * k, 70 * k, '#ffffff', alpha=.85)
            c.asset('events/orientation/building.png', img, (ox + 230 - 300 * .55, c.H - 300, 330, 300), 'Tòa nhà\n(file khách)', align='bottom')
            sign_diamond(img, ox + 70, c.H - 250, 46)
            for _ in range(5):
                p = free_spot(c, R, 10, 0, region=(ox + 10, band, ox + W2 - 10, c.H - 120))
                if p: glow_star(img, p[0], p[1], 7 + R.random() * 7, '#ffffff', four=True, halo=.3)
        return
    for ox, oy, W2, H2 in c.strips():   # tờ ngang
        lh = 80; top = oy + 36; cx = ox + W2 / 2; bot = oy + H2
        c.asset('events/orientation/logo-1.png', img, (cx - lh * 2.3 - 12, top, lh * 2.3, lh), 'LOGO 1', align='right')
        c.asset('events/orientation/logo-2.png', img, (cx + 12, top, lh * 2.3, lh), 'LOGO 2', align='left')
        # mây trắng bồng bềnh dưới cùng
        for i in range(12):
            cloud(img, ox + (i / 11) * W2 * .98 + 10, bot - (24 + R.random() * 40), 90 + R.random() * 50)
        cloud(img, ox + W2 * .06, oy + band + 50, 70, '#ffffff', alpha=.85)
        c.asset('events/orientation/building.png', img, (ox + 200 - 300 * .55, bot - 300, 330, 300), 'Tòa nhà\n(file khách)', align='bottom')
        sign_diamond(img, ox + 470, bot - 230, 64)
        sign_arrow(img, ox + 1330, bot - 200, 130, 46)
        for _ in range(9):
            p = free_spot(c, R, 10, 0, region=(ox + 10, oy + band, ox + W2 - 10, bot - 40))
            if p: glow_star(img, p[0], p[1], 7 + R.random() * 7, '#ffffff', four=True, halo=.3)


def st_qk08_bg(img, c, R):
    W, H = c.W, c.H
    rect(img, 0, 0, W, H, '#f8eedb')
    cx, cy, L = W / 2, H / 2, 2600
    for i in range(0, 24, 2):  # 24 tia nắng xen kẽ
        a, b = i / 24 * math.pi * 2, (i + 1) / 24 * math.pi * 2
        fill_poly(img, [(cx, cy), (cx + math.cos(a) * L, cy + math.sin(a) * L), (cx + math.cos(b) * L, cy + math.sin(b) * L)], '#f3e3c4')
    for ox, oy, W2, H2 in c.strips():  # viền ngoài trắng 12px (mỗi dải riêng)
        stroke_rect(img, ox + 6, oy + 6, ox + W2 - 6, oy + H2 - 6, '#ffffff', 12)


QK_COLS = ['#d7261e', '#f2b632', '#e8743b']


def st_qk08_over(img, c, R):
    """Pháo hoa / tim cờ / nón lá / em bé cầm cờ theo toạ độ khai báo ở khung (fw, hflags, nonla, kid) + sao vàng rải trong từng dải."""
    f = c.f
    for x, y, r in f.get('fw', []): fireworks(img, x, y, r, QK_COLS, R)
    for x, y, sz in f.get('hflags', []): heart_flag(img, x, y, sz)
    for b in f.get('nonla', []): c.asset('holidays/quockhanh/non-la.png', img, b, 'Nón lá')
    for b in f.get('kid', []): c.asset('holidays/quockhanh/be-cam-co.png', img, b, 'Em bé\ncầm cờ', align='bottom')
    for ox, oy, W2, H2 in c.strips():
        for _ in range(4 if c.cut_x else 5 if H2 < 700 else 8):
            p = free_spot(c, R, 9, 0, region=(ox + 8, oy + 8, ox + W2 - 8, oy + H2 - 8))
            if p: draw_star(img, p[0], p[1], 7 + R.random() * 6, '#f2b632', rot=R.random())


def st_motto_bg(img, c, R):
    W, H = c.W, c.H
    if c.f['tone'] == 'blue':
        img.alpha_composite(lin_grad(W, H, (0, 0), (W, H), [(0, '#d6e6f1'), (1, '#c4d9ea')]))
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for _ in range(10):
            circle(lay, R.random() * W, R.random() * H, 120 + R.random() * 140, (255, 255, 255, 90) if R.random() < .6 else (150, 185, 215, 70))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(45)))
    else:
        rect(img, 0, 0, W, H, '#d7261e')
        lay = Image.new('RGBA', (W * 2, H * 2), (0, 0, 0, 0))
        L = max(W, H) * 2
        for o, w, a in [(-.42, .13, .75), (.05, .07, .6), (.33, .18, .88)]:
            g = lin_grad(int(w * W * 2) or 1, L, (0, 0), (int(w * W * 2), 0),
                         [(0, (255, 255, 255, 0)), (.5, (255, 255, 255, int(255 * a))), (1, (255, 255, 255, 0))])
            lay.alpha_composite(g, (int(W - w * W + o * W * 2), 0))
        lay = lay.rotate(30, resample=Image.BICUBIC, center=(W, H)).crop((W // 2, H // 2, W // 2 + W, H // 2 + H))
        img.alpha_composite(lay)


def st_motto_over(img, c, R):
    col = '#d42a2a' if c.f['tone'] == 'blue' else '#ffd21f'
    for x, y, r, d in c.f['stars']:   # sao lớn + sao nhỏ lệch bên (d = hướng)
        draw_star(img, x, y, r, col, rot=.1); draw_star(img, x + d * r * .95, y + r * .6, r * .38, col, rot=.3)


def st_q29_bg(img, c, R):
    W, H = c.W, c.H
    for ox, oy, W2, H2 in c.strips():
        g = rad_grad(W2, H2, (W2 / 2, H2 / 2), W2 * .2, max(W2, H2) * .62, [(0, '#ffffff'), (.6, '#fbe3e1'), (1, '#e03a3a')])
        img.alpha_composite(g, (ox, oy))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for s in c.f['slots']:  # khe giữa ảnh: đỏ ánh sáng
        stroke_rect(lay, s['x'] - 3, s['y'] - 3, s['x'] + s['w'] + 3, s['y'] + s['h'] + 3, (205, 30, 30, 170), 9)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5)))


def building_icon(img, x, y, w, col):
    """Icon toà nhà đơn giản (tự vẽ): mái tam giác + cột."""
    h = w * .8
    fill_poly(img, [(x, y + h * .32), (x + w / 2, y), (x + w, y + h * .32)], col)
    rect(img, x + w * .06, y + h * .36, x + w * .94, y + h * .44, col)
    for i in range(4):
        cx = x + w * (.16 + i * .227); rect(img, cx - w * .045, y + h * .46, cx + w * .045, y + h * .88, col)
    rect(img, x, y + h * .9, x + w, y + h, col)


def chev(img, x, y, n, size, col, left=False, step=None):
    step = step or size * 1.3
    for i in range(n):
        cx = x + i * step
        pts = [(cx + size * .25, y - size * .5), (cx + size * .75, y), (cx + size * .25, y + size * .5)]
        if left: pts = [(2 * cx + size - px, py) for px, py in pts]
        stroke_poly(img, pts, col, size * .18, closed=False)


def caret_col(img, x, y, n, size, col, up=True):
    for i in range(n):
        cy = y + i * size * 1.25
        pts = [(x - size * .5, cy + size * .3), (x, cy - size * .3), (x + size * .5, cy + size * .3)]
        if not up: pts = [(px, 2 * cy - py) for px, py in pts]
        stroke_poly(img, pts, col, size * .16, closed=False)


def st_q29_over(img, c, R):
    red = '#d42a2a'; f = c.f
    for x, y, n, size, left in f.get('chevs', []): chev(img, x, y, n, size, red, left=left)
    for x, y, w in f.get('flags', []): flag_vn(img, x, y, w)
    for x, y, w in f.get('buildings', []): building_icon(img, x, y, w, red)
    for x, y, w, h in f.get('skylines', []): skyline(img, x, y, w, h, red, R)
    for x, y, sz in f.get('hflags', []): heart_flag(img, x, y, sz)
    for x, y, n, size in f.get('carets', []): caret_col(img, x, y, n, size, red)


def ribbon(img, cx, cy, length, clip):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    a = -math.pi / 4; ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v: (cx + u * ca - v * sa, cy + u * sa + v * ca)
    fill_poly(lay, [P(-length / 2, -22), P(length / 2, -22), P(length / 2, 22), P(-length / 2, 22)], '#d42a2a')
    for u in range(-int(length / 2) + 20, int(length / 2), 46):
        draw_star(lay, *P(u, 0), 11, '#ffd21f', rot=-a)
    m = Image.new('L', img.size, 0); ImageDraw.Draw(m).rectangle(clip, fill=255)
    lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel('A')), np.asarray(m))))
    img.alpha_composite(lay)


def bunting(img, x1, x2, y0, sag=34):
    stroke_poly(img, quad((x1, y0), ((x1 + x2) / 2, y0 + sag * 2), (x2, y0)), '#7a3b2e', 2, closed=False)
    for i in range(1, 6):
        t = i / 6; px = x1 + (x2 - x1) * t
        py = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * (y0 + sag * 2) + t * t * y0
        fill_poly(img, [(px - 13, py), (px + 13, py), (px, py + 28)], '#d42a2a')
        draw_star(img, px, py + 9, 5, '#ffd21f')


def st_wflags_over(img, c, R):
    for ox, oy, W2, H2 in c.strips():   # dải lụa sao ở 2 góc chéo của mỗi dải / tờ
        clip = (ox, oy, ox + W2 - 1, oy + H2 - 1)
        ribbon(img, ox + 40, oy + 40, 230, clip)
        ribbon(img, ox + W2 - 40, oy + H2 - 40, 230, clip)
        mine = [s for s in c.f['slots'] if ox <= s['x'] < ox + W2 and oy <= s['y'] < oy + H2]
        for i, s in enumerate(mine):
            if i % 3 == 0: bunting(img, s['x'] + s['w'] * .45, s['x'] + s['w'] - 12, s['y'] + 6)
    for x, y, fw in c.f.get('wflag', []): flag_vn(img, x, y, fw, wave=4)
    for b in c.f.get('langbac', []): c.asset('holidays/quockhanh/lang-bac.png', img, b, 'Lăng Bác\n(file bản quyền)', align='left')


def st_maroon_bg(img, c, R):
    W, H = c.W, c.H
    rect(img, 0, 0, W, H, '#8e1717')
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for _ in range(int(W * H / 60000)):  # hoa văn mây cuộn chìm
        x, y, r = R.random() * W, R.random() * H, 26 + R.random() * 46
        sp = [(x + math.cos(t) * r * (1 - t / 9), y + math.sin(t) * r * (1 - t / 9)) for t in (i * .25 for i in range(26))]
        stroke_poly(lay, sp, (122, 17, 17, 255), 5, closed=False)
        sp2 = [(x + r * 1.5 + math.cos(-t) * r * .6 * (1 - t / 9), y + r * .2 + math.sin(-t) * r * .6 * (1 - t / 9)) for t in (i * .25 for i in range(22))]
        stroke_poly(lay, sp2, (122, 17, 17, 255), 4, closed=False)
        stroke_poly(lay, [(x - r * 1.1, y + r * .9), (x + r * 2.2, y + r * .9)], (122, 17, 17, 255), 4, closed=False)
    lay.putalpha(lay.getchannel('A').point(lambda v: v * 4 // 10 + (40 if v else 0)))
    img.alpha_composite(lay)


def wavy_flag(img, fx, fy, fw):
    h = fw * .55
    top = cubic((fx, fy), (fx + fw * .3, fy - fw * .12), (fx + fw * .6, fy + fw * .12), (fx + fw, fy))
    bot = cubic((fx + fw, fy + h), (fx + fw * .6, fy + h + fw * .12), (fx + fw * .3, fy + h - fw * .12), (fx, fy + h))
    rect(img, fx - 7, fy - 12, fx, fy + fw * .95, '#dddddd')
    fill_poly(img, top + bot, '#da251d')
    fill_poly(img, top + bot, lambda w, hh, x0, y0: lin_grad(w, hh, (0, 0), (w, 0), [(0, (0, 0, 0, 0)), (.45, (255, 255, 255, 40)), (.7, (0, 0, 0, 40)), (1, (0, 0, 0, 0))]))
    draw_star(img, fx + fw * .5, fy + h * .5, h * .3, '#ffff00')


def st_maroon_over(img, c, R):
    for ox, oy, W2, H2 in c.strips():
        k = min(W2, H2) / 1200   # dải Nhật Ký (cạnh ngắn 600) → hoạ tiết nhỏ một nửa
        for i in range(6):        # vòng tròn đồng tâm góc trên-trái
            x, y, r = ox + 14 + R.random() * 150 * k, oy + 14 + R.random() * 150 * k, (20 + R.random() * 30) * k + 8
            for j in (1, 2, 3):
                stroke_poly(img, ellipse_rot(x, y, r * j / 3, r * j / 3, 0, 36), '#e8b04a' if i % 2 else '#c23b2a', 3.5)
    for x, y, w, h in c.f.get('skylines', []): skyline(img, x, y, w, h, '#1c1c1c', R)
    for x, y, fw in c.f.get('wflags', []): wavy_flag(img, x, y, fw)
    if c.f.get('logo'): c.asset('holidays/quockhanh/logo-ky-niem.png', img, c.f['logo'], 'Logo kỷ niệm\n(file chính thức)')


def st_bronze_bg(img, c, R):
    img.alpha_composite(lin_grad(c.W, c.H, (0, 0), (0, c.H), [(0, '#8a6a35'), (1, '#6d5226')]))
    lay = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0))
    for ox, oy, W2, H2 in c.strips():
        skyline(lay, ox, oy + H2, W2, 230 if min(W2, H2) > 700 else 170 if c.cut_x else 150, '#2e2211', R)
    lay.putalpha(lay.getchannel('A').point(lambda v: v * 15 // 100))
    img.alpha_composite(lay)


def st_bronze_over(img, c, R):
    mp = load_asset(os.path.join(c.asset_dir, 'holidays/quockhanh/ban-do-vn.png'))
    for x, y, r in c.f.get('stars', []):
        pts = star_pts(x, y, r)
        stroke_poly(img, pts, lambda w, h, x0, y0: lin_grad(w, h, (0, 0), (w, h), [(0, '#c9a24a'), (1, '#f3dc8a')]), max(2, r * .05))
        if mp is not None:  # bản đồ CHUẨN (đủ Hoàng Sa, Trường Sa) do chủ app cung cấp
            paste_fit(img, mp, x - r * .5, y - r * .62, r * 1.0, r * 1.25)
        else:               # không có file chuẩn → sao vàng đặc (không vẽ bản đồ)
            fill_poly(img, star_pts(x, y, r * .55), lambda w, h, x0, y0: lin_grad(w, h, (0, 0), (w, h), [(0, '#c9a24a'), (1, '#f3dc8a')]))


def st_air_bg(img, c, R):
    W, H = c.W, c.H
    rect(img, 0, 0, W, H, '#f3ece0')
    n = (np.random.default_rng(7).normal(0, 1, (H, W)) * 5).clip(-12, 12)
    a = np.asarray(img).astype(np.int16); a[..., :3] = (a[..., :3] + n[..., None]).clip(0, 255)
    img.paste(Image.fromarray(a.astype('uint8'), 'RGBA'))
    for ox, oy, W2, H2 in c.strips():  # viền phong bì máy bay: sọc chéo đỏ / kem / đen / kem, rộng 28, dày viền 22
        k = 2; lay = Image.new('RGBA', (W2 * k, H2 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        cols = [rgba('#c8252b'), rgba('#f3ece0'), rgba('#1a1a1a'), rgba('#f3ece0')]
        for i in range(-4, int((W2 + H2) / 28) + 5):
            x = i * 28
            d.polygon([(x * k, 0), ((x + 28) * k, 0), ((x + 28 - H2) * k, H2 * k), ((x - H2) * k, H2 * k)], fill=cols[i % 4])
        lay = lay.resize((W2, H2), Image.LANCZOS)
        m = Image.new('L', (W2, H2), 255)
        ImageDraw.Draw(m).rectangle([22, 22, W2 - 23, H2 - 23], fill=0)
        lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel('A')), np.asarray(m))))
        img.alpha_composite(lay, (ox, oy))


def stamp(img, c, x, y, w, h):
    if c.asset('holidays/quockhanh/tem.png', img, (x, y, w, h), 'tem.png', vector=True):
        return
    # tem vector đơn giản (KHÔNG chân dung): răng cưa, cờ, 2·9, VIỆT NAM, BƯU CHÍNH
    fill_poly(img, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], (0, 0, 0, 50), blur=3, offset=(3, 4))
    rect(img, x, y, x + w, y + h, '#efe6d6')
    d = max(6, w / 24)
    for i in range(0, int(w) + 1, int(d * 2)):
        circle(img, x + i, y, d / 2, '#f3ece0'); circle(img, x + i, y + h, d / 2, '#f3ece0')
    for j in range(0, int(h) + 1, int(d * 2)):
        circle(img, x, y + j, d / 2, '#f3ece0'); circle(img, x + w, y + j, d / 2, '#f3ece0')
    stroke_rect(img, x + w * .08, y + h * .08, x + w * .92, y + h * .92, '#c8252b', max(2, w * .012))
    flag_vn(img, x + w * .14, y + h * .16, w * .38)
    draw_text(img, c.fonts, '2·9', x + w * .74, y + h * .4, dict(size=h * .2, ff=NSERIF, weight=700, color='#c8252b'))
    draw_text(img, c.fonts, 'VIỆT NAM', x + w * .5, y + h * .74, dict(size=h * .13, ff=NSERIF, weight=700, color='#c8252b'))
    draw_text(img, c.fonts, 'BƯU CHÍNH', x + w * .5, y + h * .88, dict(size=h * .075, ff=SANS, weight=700, color='#1a1a1a', ls=2))


def st_air_over(img, c, R):
    for s in c.f['slots']:  # viền đen dày kiểu vẽ tay: 2 nét lệch nhau
        x0, y0, x1, y1 = s['x'], s['y'], s['x'] + s['w'], s['y'] + s['h']
        jit = lambda: (R.random() - .5) * 2.4
        pts = []
        for (ax, ay), (bx, by) in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
            for t in (i / 12 for i in range(12)): pts.append((ax + (bx - ax) * t + jit(), ay + (by - ay) * t + jit()))
        stroke_poly(img, [(px + (-3 if px < (x0 + x1) / 2 else 3), py + (-3 if py < (y0 + y1) / 2 else 3)) for px, py in pts], '#1a1a1a', 6)
        stroke_poly(img, [(px + (-8 if px < (x0 + x1) / 2 else 7), py + (-2 if py < (y0 + y1) / 2 else 5)) for px, py in pts], (26, 26, 26, 200), 2)
    for x, y, w, h in c.f.get('stamps', []): stamp(img, c, x, y, w, h)
    for x, y, w, h in c.f.get('buildings', []):
        c.asset('holidays/quockhanh/toa-nha.png', img, (x, y, w, h), 'Tòa nhà', align='bottom', vector=True)  # tuỳ chọn: thiếu → để trống
    for x, y, s in c.f.get('logos', []):  # cờ nhỏ + "Young Booth"
        fw = s * 2.2
        flag_vn(img, x, y - s * 1.15, fw)
        draw_text(img, c.fonts, 'Young Booth', x + fw + s * .5, y, dict(size=s, ff=NSERIF, weight=700, color='#1a1a1a', align='left'))


def st_moon_bg(img, c, R):
    img.alpha_composite(lin_grad(c.W, c.H, (0, 0), (0, c.H), [(0, '#4a2a9e'), (1, '#3a1f86')]))
    for ox, oy, W2, H2 in c.strips():  # dải kem chữ L: mép trên + mép phải
        img.alpha_composite(lin_grad(int(W2 * .66), 74, (0, 0), (0, 74), [(0, '#f5ecd2'), (1, (245, 236, 210, 0))]), (int(ox + W2 * .34), oy))
        gw = 64 if min(W2, H2) < 700 else 80
        img.alpha_composite(lin_grad(gw, H2 - (120 if H2 < 700 else 230), (gw, 0), (0, 0), [(0, '#f5ecd2'), (1, (245, 236, 210, 0))]),
                           (ox + W2 - gw, oy))


def st_moon_over(img, c, R):
    f = c.f
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    for s in f['slots']:  # khe mảnh có vệt sáng
        stroke_rect(lay, s['x'] - 1, s['y'] - 1, s['x'] + s['w'] + 1, s['y'] + s['h'] + 1, (255, 255, 255, 200), 2)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))
    for ox, oy, W2, H2 in c.strips():
        k = min(W2, H2) / 1200
        for i in range(3):  # mây cuộn trắng-xanh góc trên-trái
            cx, cy, r = ox + 54 + i * 34 * k, oy + 40 + i * 16 * k, 40 * k + 16
            stroke_poly(img, [(cx + math.cos(t) * r, cy + math.sin(t) * r) for t in (math.pi * (.1 + j * .055) for j in range(21))],
                        '#dbeafe', 9 * k + 4, closed=False)
        for tx, ty in f.get('trees') or [(ox + 30 + 60 * k, oy + H2 - 88 * k)]:   # tán cây (mặc định góc dưới-trái mỗi dải)
            for dx, dy, r in [(0, 0, 90), (80, -30, 80), (150, 10, 70), (40, -80, 70)]:
                circle(img, tx + dx * k, ty + dy * k, r * k + 12, '#2f7d3a')
                circle(img, tx + dx * k - r * k * .25, ty + dy * k - r * k * .3, r * k * .45, (90, 170, 90, 120))
        reg = (ox + 6, oy + 6, ox + W2 - 6, oy + H2 - 6)
        scatter(c, R, 6 if c.cut_x else 8, lambda i: 18 + R.random() * 12, 12, lambda x, y, r, i: lantern(img, x, y, r), region=reg, edge=0.6, spread=4)
        for _ in range(12):
            p = free_spot(c, R, 6, 0, region=reg)
            if p: glow_star(img, p[0], p[1], 3 + R.random() * 4, '#ffffff', four=True, halo=.3)
    if f.get('kids'):
        c.asset('holidays/trungthu/kids.png', img, f['kids'], 'Trẻ em rước đèn\n(file bản quyền)', align='bottom')


STYLES = {
    'plain': (st_plain_bg, None), 'clover': (st_clover_bg, st_clover_over), 'gems': (st_white_bg, st_gems_over),
    'bstars': (st_white_bg, st_bstars_over), 'gstars': (st_white_bg, st_gstars_over), 'night': (st_night_bg, st_night_over),
    'orient': (st_orient_bg, st_orient_over), 'qk08': (st_qk08_bg, st_qk08_over), 'motto': (st_motto_bg, st_motto_over),
    'q29': (st_q29_bg, st_q29_over), 'wflags': (st_white_bg, st_wflags_over), 'maroon': (st_maroon_bg, st_maroon_over),
    'bronze': (st_bronze_bg, st_bronze_over), 'airmail': (st_air_bg, st_air_over), 'moon': (st_moon_bg, st_moon_over),
}


# ---------------------------------------------------------------- dựng 1 khung
def render(f, fonts, asset_dir):
    c = Ctx(f, fonts, asset_dir)
    bg_fn, over_fn = STYLES[f['style']]
    img = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0))
    bg_fn(img, c, seeded(f['id']))
    punch(img, f['slots'])
    over = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0))
    if over_fn: over_fn(over, c, seeded(f['id'], 1))
    draw_fixed(over, c)
    img.alpha_composite(over)
    return img, c


def make_thumb(f, png, c, width=300):
    """Ảnh xem trước: nền khung + ô xám (người mẫu) + overlay + chữ mẫu + QR mẫu (+ ô giữ chỗ asset thiếu)."""
    W, H = c.W, c.H
    th = Image.new('RGBA', (W, H), rgba(f['background']))
    for i, s in enumerate(f['slots']):
        sl = Image.new('RGBA', (s['w'], s['h']), (0, 0, 0, 0))
        rect(sl, 0, 0, s['w'], s['h'], lambda w, h, x0, y0: lin_grad(w, h, (0, 0), (0, h), [(0, '#d9d9d9'), (1, '#bdbdbd')]), radius=s.get('radius', 0))
        cx, cy, u = s['w'] / 2, s['h'] * .62, min(s['w'], s['h'])
        circle(sl, cx, cy - u * .2, u * .16, '#a6a6a6')                                    # đầu
        rect(sl, cx - u * .3, cy, cx + u * .3, s['h'] + u * .3, '#a6a6a6', radius=u * .2)   # vai
        comp(th, sl, s['x'], s['y'])
    th.alpha_composite(png)
    for box, label in c.ph: placeholder(th, *box, label, c.fonts)
    import datetime
    today = datetime.date.today().strftime('%d . %m . %Y')   # giống app: ô ngày để trống → ngày hôm nay
    for t in f['texts']:
        val = t['value'] or (today if t['id'] == 'date' else '')
        for x, y in _instances(t): draw_text(th, c.fonts, val, x, y, t)
    if f['qr']:
        for i, p in enumerate(f['qr']['at']): fake_qr(th, p['x'], p['y'], f['qr']['size'], i + 3)
    return th.convert('RGB').resize((width, round(H * width / W)), Image.LANCZOS)


def check(f, c):
    """Cảnh báo: QR quá nhỏ / sát mép giấy / vắt qua đường cắt."""
    warn = []
    q = f['qr']
    if q:
        mn = 110 if (f['mode'] == 'C' or c.cut_y) else 120
        if q['size'] < mn: warn.append(f'QR {q["size"]} < {mn}')
        tile = q['size'] * 1.2
        for p in q['at']:
            x0, y0, x1, y1 = p['x'], p['y'], p['x'] + tile, p['y'] + tile
            if min(x0, y0, c.W - x1, c.H - y1) < 20: warn.append(f'QR ({p["x"]},{p["y"]}) sát mép giấy < 20px')
            if c.cut_x and x0 < 600 < x1 or c.cut_x and min(abs(600 - x0), abs(600 - x1)) < 12: warn.append(f'QR ({p["x"]},{p["y"]}) sát đường cắt x=600')
            if c.cut_y and (y0 < 600 < y1 or min(abs(600 - y0), abs(600 - y1)) < 12): warn.append(f'QR ({p["x"]},{p["y"]}) sát đường cắt y=600')
    return warn


SETS = sorted({f['set'] for f in FR})


def select(names):
    """'sets' → tất cả; 'set03' / '03' → theo bộ; còn lại → theo id khung."""
    out = []
    for n in names:
        nl = n.lower()
        if nl in ('sets', 'all-sets'): out += FR
        elif nl.startswith('set') and nl[3:].zfill(2) in {f['set'].lower() for f in FR}: out += [f for f in FR if f['set'].lower() == nl[3:].zfill(2)]
        else: out += [f for f in FR if f['id'].lower() == nl]
    seen, res = set(), []
    for f in out:
        if f['id'] not in seen: seen.add(f['id']); res.append(f)
    return res


def build(frames, out_dir, asset_dir=None, log=print):
    fonts = Fonts()
    asset_dir = asset_dir or os.path.join(out_dir, 'assets')
    for f in frames:
        if f.get('external'):   # PNG vẽ bằng script riêng (vd make-frame-hoa-trang.py) → không vẽ đè
            log(f"  {f['id']:<24} bỏ qua (PNG vẽ bằng script riêng)"); continue
        png, c = render(f, fonts, asset_dir)
        base = os.path.join(out_dir, *f.get('file', f['id']).split('/'))
        os.makedirs(os.path.dirname(base), exist_ok=True)
        png.save(base + '.png', optimize=True)
        make_thumb(f, png, c).save(base + '-thumb.png', optimize=True)
        w = check(f, c)
        miss = sorted({l.splitlines()[0] for _, l in c.ph})
        vec = sorted(set(c.missing))
        log(f"  {f['id']:<24} {c.W}×{c.H}  {len(f['slots'])} ô" + (f"  · bỏ qua (thiếu asset): {', '.join(miss)}" if miss else '')
            + (f"  · vẽ vector thay: {', '.join(vec)}" if vec else '')
            + (f"  ⚠ {'; '.join(w)}" if w else ''))


# ---------------------------------------------------------------- khai báo vào renderer/config.js (tự sinh, cùng nguồn với PNG)
CANVAS_DEFAULT = {'A': (1800, 1200), 'B': (1800, 1200), 'C': (1200, 1800), 'D': (1800, 1200), 'F': (1800, 1200)}
TEXT_KEYS = ['id', 'label', 'value', 'x', 'xs', 'y', 'ys', 'size', 'fit', 'w', 'lh', 'color', 'ff', 'weight', 'italic', 'ls', 'align',
             'stroke', 'strokeW', 'rotate']
BEGIN, END = '// ==== KHUNG MỚI cho nút "Chọn khung" — TỰ SINH bởi: py scripts/make-frames.py config', '// ==== HẾT KHUNG MỚI (tự sinh)'


def _js(v):
    import json
    if isinstance(v, bool): return 'true' if v else 'false'
    if isinstance(v, (int, float)): return str(int(v)) if float(v).is_integer() else str(round(v, 2))
    if isinstance(v, str):
        if "'" not in v and '\\' not in v: return "'" + v + "'"
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list): return '[' + ', '.join(_js(x) for x in v) + ']'
    if isinstance(v, dict): return '{ ' + ', '.join(f'{k}: {_js(x)}' for k, x in v.items()) + ' }'
    if v is None: return 'null'
    raise TypeError(v)


def frame_js(f):
    W, H = f['canvas']
    o = dict(id=f['id'], **({'mode': f['mode']} if f.get('lib') == 'event' else {}), name=f['name'])
    for k in ('photos', 'hidden', 'holiday', 'event', 'textGroup'):
        if f.get(k) is not None: o[k] = f[k]
    o['overlay'] = f"file:///C:/YoungBooth-Frames/{f.get('file', f['id'])}.png"
    o['thumb'] = f"file:///C:/YoungBooth-Frames/{f.get('file', f['id'])}-thumb.png"
    o['background'] = f['background']; o['logo'] = f.get('logo'); o['showBrand'] = False   # logo: logo.png do app vẽ (vd khung Nơ Cherry)
    o['canvas'] = dict(w=W, h=H)
    for k in ('paper', 'noRotate', 'cut2inch'):
        if f.get(k) is not None: o[k] = f[k]
    if f['mode'] == 'D' and (W, H) == (1800, 1200) and f.get('cut2inch'): o.setdefault('noRotate', False)
    if f['qr']: o['qr'] = dict(size=f['qr']['size'], label=False, at=f['qr']['at'])
    lines = ['      { ' + ', '.join(f'{k}: {_js(v)}' for k, v in o.items()) + ',']
    lines.append('        slots: [' + ', '.join(_js(dict(x=s['x'], y=s['y'], w=s['w'], h=s['h'], **({'radius': s['radius']} if s.get('radius') else {})))
                                         for s in f['slots']) + '],')
    if f['texts']:
        lines.append('        texts: [')
        for t in f['texts']:
            lines.append('          ' + _js({k: (str(t[k]) if k == 'weight' else t[k]) for k in TEXT_KEYS if k in t}) + ',')
        lines.append('        ] },')
    else:
        lines.append('        texts: [] },')
    return lines


def emit_config(path):
    """Ghi lại khối FRAME_SETS / FRAME_TEXT_GROUPS trong config.js (giữa 2 dòng đánh dấu)."""
    out = [BEGIN, '// Toạ độ ô ảnh / chữ / QR khớp file PNG trong C:/YoungBooth-Frames. Muốn sửa: sửa scripts/frame_sets.py rồi chạy lại',
           '// "py scripts/make-frames.py sets config" (sinh lại PNG + khối này). Thứ tự trong mảng = thứ tự trong bảng "Chọn khung".',
           'const FRAME_SETS = {']
    for m in ('A', 'B', 'C', 'D', 'F'):
        lst = [f for f in FR if f['mode'] == m and f.get('lib') != 'event']
        out.append(f'  {m}: [')
        for f in lst: out += frame_js(f)
        out.append('  ],')
    out.append('};')
    out.append('// Thư viện khung SỰ KIỆN (có thêm trường mode). Chỉ hiện trong Luồng sự kiện khi sự kiện đang chạy chọn khung đó.')
    out.append('const EVENT_FRAMES = [')
    for f in [f for f in FR if f.get('lib') == 'event']: out += frame_js(f)
    out.append('];')
    out.append('const FRAME_TEXT_GROUPS = {')
    for g, (name, _) in GROUPS.items():
        modes = sorted({f['mode'] for f in FR if f.get('textGroup') == g}, key='ACDBF'.index)
        if all(f.get('lib') == 'event' for f in FR if f.get('textGroup') == g):   # nhóm chỉ dùng cho khung sự kiện
            out.append(f"  {_js(g)}: {_js(name + ' (khung sự kiện)')},"); continue
        # Chia Đôi (D) đã gộp vào Ngọt Ngào (mergeInto: 'B') → khung D hiện dưới tên Ngọt Ngào.
        names = {'A': 'Khoảnh Khắc', 'B': 'Ngọt Ngào', 'C': 'Nhật Ký', 'D': 'Ngọt Ngào', 'F': 'Dịu Dàng'}
        labels = list(dict.fromkeys(names[x] for x in modes))
        out.append(f"  {_js(g)}: {_js(name + ' (' + ' · '.join(labels) + ')')},")
    out.append('};')
    out.append(END)
    src = open(path, encoding='utf-8').read()
    nl = '\r\n' if '\r\n' in src else '\n'
    src = src.replace('\r\n', '\n')
    block = '\n'.join(out)
    if BEGIN in src:
        a = src.index(BEGIN); b = src.index(END) + len(END)
        src = src[:a] + block + src[b:]
    else:
        a = src.index('const BOOTH_CONFIG = {')
        src = src[:a] + block + '\n\n' + src[a:]
    open(path, 'w', encoding='utf-8', newline='').write(src.replace('\n', nl))
    return sum(1 for f in FR)


# ================================================================================================
# KHUNG CHO LUỒNG SỰ KIỆN — danh sách user chọn (MO-TA-DANH-SACH-KHUNG.md). Từ 27/10/2026 chỉ còn tờ ngang 6×4.
# Thư viện eventFrames (lib='event'), file ở C:\YoungBooth-Frames\events\<bộ>\<mã>.png. Kiểu chụp theo số ảnh:
#   1 ảnh → Khoảnh Khắc (A) · 2 ảnh → Ngọt Ngào (B) · 3 ảnh → Dịu Dàng (F, chụp 3).  Chạy: py scripts/make-frames.py setev config
# ================================================================================================
GROUPS.update({
    'rv': ('Khung Đỏ Rượu Vang', [('line1', 'Chữ bên trái trái tim', 'Love'), ('line2', 'Chữ bên phải trái tim', 'Forever'),
                                  ('date', 'Ngày (trống = hôm nay)', ''), ('thanks', 'Lời cảm ơn', 'Thank You')]),
    'lc': ('Khung Chanh Vàng', [('mono', 'Chữ trong vòng lá (vd chữ cái đầu)', 'Love'), ('date', 'Ngày (trống = hôm nay)', '')]),
    'bc': ('Khung Báo Cũ', [('dateline', 'Dòng ngày kiểu báo', 'Ấn bản đặc biệt')]),
    'pl': ('Khung Polaroid', [('caption', 'Chữ dưới ảnh Polaroid', 'Young Booth')]),
})
EV = dict(lib='event', set='ev')


def ev_copy(src_id, new_id, folder, name):
    """Khung sự kiện dùng lại thiết kế của 1 khung thường (cùng toạ độ, cùng cách vẽ)."""
    import copy
    f = copy.deepcopy(next(x for x in FR if x['id'] == src_id))
    f.update(id=new_id, name=name, file='events/' + folder + '/' + new_id.split('-', 2)[2], **EV)
    f.pop('hidden', None); f.pop('holiday', None)
    return f


# ---------------- BỘ 1 — Cỏ Bốn Lá (CS) — cùng thiết kế bộ #02 (bản tờ dọc EV-A-cs-d1 đã bỏ → alias sang n1)
FR.append(ev_copy('A-clover-sage', 'EV-A-cs-n1', 'co-bon-la', 'Cỏ Bốn Lá'))
FR[-1]['photos'] = 1


# ---------------- BỘ 2 — Đỏ Rượu Vang – Chữ Ký (RV)
def rv_texts(cx, y, size, fit, dy_date, dy_thx, sd, st):
    g = 'rv'; c = '#f5efe6'
    return [T(g, 'line1', x=cx - 40, y=y, size=size, fit=fit, align='right', ff=SCRIPT, color=c),
            T(g, 'line2', x=cx + 40, y=y, size=size, fit=fit, align='left', ff=SCRIPT, color=c),
            T(g, 'date', x=cx, y=y + dy_date, size=sd, ls=3, ff=SANS, weight='500', color=c),
            T(g, 'thanks', x=cx, y=y + dy_thx, size=st, ff=SCRIPT, color=c)]


RV_BRAND = dict(text='YOUNG BOOTH', color=(245, 239, 230, 150), ls=5, **BRAND_SERIF)
add(id='EV-B-rv-d2', mode='B', name='Đỏ Rượu Vang – 2 ảnh', style='rv', background='#6e0b16', textGroup='rv', file='events/ruou-vang/rv-d2',
    photos=2, slots=[S(40, 40, 850, 660, 12), S(910, 40, 850, 660, 12)],
    heart=(900, 804, 26), sprigs=[(470, 812, 110, -20, -1), (1330, 812, 110, -20, 1)],
    texts=rv_texts(900, 830, 72, 360, 54, 110, 22, 34), fixed=[dict(x=900, y=1186, size=11, **RV_BRAND)], qr=qr(120, (1620, 1020)), **EV)
add(id='EV-A-rv-n1', mode='A', name='Đỏ Rượu Vang – 1 ảnh', style='rv', background='#6e0b16', textGroup='rv', file='events/ruou-vang/rv-n1',
    photos=1, slots=[S(40, 40, 1720, 900, 14)], heart=(900, 1022, 30),
    sprigs=[(470, 1030, 120, -20, -1), (1330, 1030, 120, -20, 1)],
    texts=rv_texts(900, 1050, 80, 380, 58, 112, 24, 36), fixed=[dict(x=900, y=1188, size=11, **RV_BRAND)], qr=qr(120, (1620, 1020)), **EV)


# ---------------- BỘ 3 — Chanh Vàng – Monogram (LC)
def lc_texts(cx, y, size, sd, dy):
    return [T('lc', 'mono', x=cx, y=y, size=size, fit=size * 3.2, ff=SERIF, weight='700', color='#7a5a1e'),
            T('lc', 'date', x=cx, y=y + dy, size=sd, ls=2, ff=SERIF, weight='600', color='#7a5a1e')]


LC_BRAND = dict(text='YOUNG BOOTH', color='#b39a5e', ls=5, **BRAND_SERIF)
add(id='EV-A-lc-n1', mode='A', name='Chanh Vàng', style='lemon', background='#fffdf7', textGroup='lc', file='events/chanh-vang/lc-n1',
    photos=1, slots=[S(42, 42, 1716, 860)], filigree=True, wreath=(900, 1036, 112),
    lemons=[(70, 62, 1.0, 'tl'), (1750, 890, 1.0, 'br')], olives=[(1760, 28, 0.9, 150), (36, 1170, 0.9, -30)],
    texts=lc_texts(900, 1054, 54, 18, 44), fixed=[dict(x=900, y=1186, size=11, **LC_BRAND)], qr=qr(120, (1620, 1020)), **EV)
add(id='EV-F-lc-n3', mode='F', name='Chanh Vàng – 3 ảnh', style='lemon', background='#fffdf7', textGroup='lc', file='events/chanh-vang/lc-n3',
    photos=3, slots=[S(40, 40, 850, 550), S(40, 610, 850, 550), S(910, 610, 850, 550)],
    wreath=(1300, 300, 205), lemons=[(68, 60, 1.0, 'tl'), (1752, 1150, 0.9, 'br')], olives=[(1770, 30, 0.9, 150)],
    texts=lc_texts(1300, 322, 112, 30, 82), fixed=[dict(x=1300, y=560, size=13, **LC_BRAND)], qr=qr(120, (1600, 410)), **EV)

# ---------------- BỘ 4 — Báo Cũ – The Daily (BC): ảnh trái, cột báo phải (dòng ngày · QR · ô tít "THE DAILY / Young Booth")
add(id='EV-A-bc-d1', mode='A', name='Báo Cũ – The Daily', style='news', background='#cfc4a5', textGroup='bc', file='events/bao-cu/bc-d1',
    photos=1, slots=[S(60, 150, 1220, 900)], headline=(1350, 700, 1742, 1100), datebox=(1350, 92, 1742, 150),
    texts=[T('bc', 'dateline', x=1366, y=130, size=22, fit=360, align='left', ff=NSERIF, color='#4e4434')],
    fixed=[dict(text='THE DAILY', x=1546, y=860, size=78, ff=NSERIF, weight=700, color='#a2977f', fit=350),
           dict(text='Young Booth', x=1546, y=980, size=70, ff=NSERIF, weight=700, color='#a2977f', fit=350)],
    qr=qr(120, (1474, 230)), **EV)

# ---------------- BỘ 5 — Polaroid Băng Dính (PL)
add(id='EV-B-pl-n2', mode='B', name='Polaroid Băng Dính', style='polaroid', background='#ffffff', textGroup='pl', file='events/polaroid/pl-n2',
    photos=2, cards=[(36, 150, 846, 900), (918, 150, 846, 900)], slots=[S(99, 213, 720, 540), S(981, 213, 720, 540)],
    texts=[T('pl', 'caption', xs=[400, 1282], y=930, size=62, fit=520, ff=SCRIPT, color='#8c8680')],
    qr=qr(120, (700, 880), (1582, 880)), **EV)

# ---------------- BỘ 6 — Sao Vàng Nền Đen (SV)
add(id='EV-A-sv-n1', mode='A', name='Sao Vàng Nền Đen', style='goldstar', background='#0b0b0b', file='events/sao-vang/sv-n1',
    photos=1, slots=[S(180, 120, 1440, 960, 125)],
    fixed=[dict(text='Young Booth', x=900, y=1166, size=40, ff=SCRIPT, color='#e8c02e')], qr=qr(120, (1636, 1036)), **EV)

# ---------------- BỘ 7 — Cưới Hoa Trắng – Rèm Kem (HT), khung #19 (SPEC-KHUNG-19-CUOI-HOA-TRANG.md)
# NGOẠI LỆ quy ước tờ ngang: tờ 4×6 DỌC 1200×1800, 2 ảnh ngang xếp chồng; noRotate=False để in DNP tự xoay 90°.
# PNG vẽ bằng scripts/make-frame-hoa-trang.py (external → build() bỏ qua). SLOTS / QR / TEXTS trong script PHẢI khớp dưới đây.
GROUPS['ht'] = ('Khung Cưới Hoa Trắng', [('dd', 'Ngày (2 số)', '20'), ('mm', 'Tháng (2 số)', '09'), ('yy', 'Năm (2 số)', '26'),
                                        ('name1', 'Tên chú rể', 'MINH VIỆT'), ('conn', 'Chữ nối 2 tên', 'and'),
                                        ('name2', 'Tên cô dâu', 'HÀ VY'),
                                        ('thanks', 'Lời cảm ơn', 'Thank you for being part of our special day')])
HT_SERIF = '"Cormorant Garamond", "YB Serif", Georgia, serif'
HT_INK = '#3f5446'
add(id='EV-B-ht-d2', mode='B', name='Cưới Hoa Trắng – 2 ảnh dọc', textGroup='ht', file='events/hoa-trang/ht-d2', background='#f6f1e6',
    photos=2, canvas=CP, noRotate=False, external=True, slots=[S(45, 95, 1110, 640), S(45, 765, 1110, 640)],
    texts=[T('ht', 'dd', x=150, y=1520, size=58, color=HT_INK, ff=HT_SERIF, weight='600'),
           T('ht', 'mm', x=150, y=1608, size=58, color=HT_INK, ff=HT_SERIF, weight='600'),
           T('ht', 'yy', x=150, y=1696, size=58, color=HT_INK, ff=HT_SERIF, weight='600'),
           T('ht', 'name1', x=560, y=1580, size=58, fit=300, color=HT_INK, ff=HT_SERIF, weight='600', ls=2, align='right'),
           T('ht', 'conn', x=618, y=1582, size=70, color=HT_INK, ff='"Great Vibes", "YB Script", cursive'),
           T('ht', 'name2', x=676, y=1580, size=58, fit=300, color=HT_INK, ff=HT_SERIF, weight='600', ls=2, align='left'),
           T('ht', 'thanks', x=618, y=1648, size=32, fit=640, color='#5d6b5f', ff=HT_SERIF, weight='500', italic=True)],
    qr=qr(120, (1012, 1482)), **EV)

# ---------------- BỘ 8 — Cưới Nơ Cherry (NC), khung #20 (SPEC-KHUNG-20-CUOI-NO-CHERRY.md)
# Tờ ngang 1800×1200, 1 ảnh lớn bo góc; nơ 4 góc + cherry + "all for love" (chữ cong, cố định trong PNG) màu đỏ rượu vang.
# PNG vẽ bằng scripts/make-frame-no-cherry.js (external → build() bỏ qua). SLOT / QR / TEXTS trong script PHẢI khớp dưới đây.
GROUPS['nc'] = ('Khung Cưới Nơ Cherry', [('date', 'Ngày (trống = hôm nay)', '04.07.2026'),
                                        ('name1', 'Tên bên trái tim', 'Kim Ngân'), ('name2', 'Tên bên phải tim', 'Khắc Bình')])
NC_INK = '#7A1E22'
add(id='EV-A-nc-n1', mode='A', name='Cưới Nơ Cherry – 1 ảnh', textGroup='nc', file='events/no-cherry/nc-n1', background='#F8F2E7',
    photos=1, external=True, slots=[S(43, 60, 1714, 978, 54)],
    texts=[T('nc', 'date', x=900, y=35, size=26, fit=150, color=NC_INK, ff=HT_SERIF, weight='600', ls=3),
           T('nc', 'name1', x=861, y=1175, size=50, fit=215, color=NC_INK, ff=HT_SERIF, weight='600', align='right'),
           T('nc', 'name2', x=939, y=1175, size=50, fit=215, color=NC_INK, ff=HT_SERIF, weight='600', align='left')],
    logo=dict(src='file:///C:/YoungBooth-Frames/logo.png', x=50, y=1076, h=84), qr=qr(100, (1576, 1058)), **EV)


# ---------------- cách vẽ các bộ mới
def sprig(img, x, y, length, ang_deg, d, color, width=3):
    """Nhành lá line-art (nét mảnh, không tô): thân cong + lá hình giọt xen kẽ. d = 1 hướng phải, -1 hướng trái."""
    a = math.radians(ang_deg)
    ux, uy = math.cos(a) * d, math.sin(a)
    end = (x + ux * length, y + uy * length)
    mid = (x + ux * length / 2 - uy * length * .12 * d, y + uy * length / 2 + ux * length * .12 * d)
    stem = quad((x, y), mid, end)
    stroke_poly(img, stem, color, width, closed=False)
    n = 6
    for i in range(1, n + 1):
        t = i / (n + 1); px, py = stem[int(t * (len(stem) - 1))]
        side = 1 if i % 2 else -1
        la = a + side * .75 * d if d > 0 else math.pi - a - side * .75
        L = length * (.2 if i < n else .16)
        tip = (px + math.cos(la) * L * (1 if d > 0 else 1), py + math.sin(la) * L)
        nx, ny = -(tip[1] - py) / L * L * .28, (tip[0] - px) / L * L * .28
        leafp = quad((px, py), ((px + tip[0]) / 2 + nx, (py + tip[1]) / 2 + ny), tip, 10) + quad(tip, ((px + tip[0]) / 2 - nx, (py + tip[1]) / 2 - ny), (px, py), 10)[1:]
        stroke_poly(img, leafp, color, width * .8)
    tipL = quad(end, (end[0] + ux * length * .1, end[1] + uy * length * .1 - 8), (end[0] + ux * length * .2, end[1] + uy * length * .2), 8)
    stroke_poly(img, tipL, color, width * .8, closed=False)


def st_rv_over(img, c, R):
    f = c.f; col = (245, 239, 230, 255)
    hx, hy, hs = f['heart']
    fill_poly(img, heart_pts(hx, hy, hs), col)
    for x, y, L, ang, d in f.get('sprigs', []): sprig(img, x, y, L, ang, d, col, 2.6)


def lemon(img, cx, cy, r, rot):
    """Quả chanh màu nước: hình bầu dục 2 đầu nhọn, màu chuyển + vệt sáng."""
    c, s_ = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(64):
        t = i / 64 * 2 * math.pi
        k = 1 + .16 * abs(math.cos(t)) ** 8   # đầu nhọn
        px, py = math.cos(t) * r * 1.25 * k, math.sin(t) * r
        pts.append((cx + px * c - py * s_, cy + px * s_ + py * c))
    fill_poly(img, pts, (0, 0, 0, 40), blur=r * .12, offset=(2, 4))
    fill_poly(img, pts, lambda w, h, x0, y0: rad_grad(w, h, (cx - r * .3 - x0, cy - r * .35 - y0), r * .1, r * 1.4,
                                                      [(0, '#fbeb8f'), (.55, '#f2d64b'), (1, '#e3b92e')]), blur=.8, alpha=.95)
    circle(img, cx - r * .35, cy - r * .3, r * .22, (255, 255, 255, 110), blur=r * .12)


def lemon_leaf(img, x, y, L, ang, alpha=1.0):
    a = math.radians(ang)
    pts = ellipse_rot(x + math.cos(a) * L / 2, y + math.sin(a) * L / 2, L / 2, L * .2, a, 40)
    fill_poly(img, pts, lambda w, h, x0, y0: lin_grad(w, h, (x - x0, y - y0), (x + math.cos(a) * L - x0, y + math.sin(a) * L - y0),
                                                      [(0, '#5f7e45'), (1, '#a9b98f')]), alpha=.9 * alpha, blur=.7)
    stroke_poly(img, [(x, y), (x + math.cos(a) * L * .9, y + math.sin(a) * L * .9)], (255, 255, 255, round(90 * alpha)), 1.5, closed=False)


def blossom(img, x, y, r):
    for i in range(5):
        a = i / 5 * 2 * math.pi - math.pi / 2
        fill_poly(img, ellipse_rot(x + math.cos(a) * r * .55, y + math.sin(a) * r * .55, r * .55, r * .36, a, 28), (255, 255, 255, 240), blur=.6)
        stroke_poly(img, ellipse_rot(x + math.cos(a) * r * .55, y + math.sin(a) * r * .55, r * .55, r * .36, a, 28), (205, 200, 170, 160), 1.2)
    circle(img, x, y, r * .22, '#e3b92e')


def lemon_cluster(img, x, y, k, where):
    """Cụm chanh + lá (+ hoa ở góc trên-trái), tâm tại góc ô ảnh."""
    s_ = 1 if where == 'tl' else -1
    lemon_leaf(img, x, y, 120 * k, -30 if s_ > 0 else 150); lemon_leaf(img, x, y, 105 * k, 70 if s_ > 0 else 250)
    lemon_leaf(img, x + 20 * s_ * k, y - 10 * k, 90 * k, 20 if s_ > 0 else 200, .9)
    lemon(img, x + 18 * s_ * k, y + 14 * s_ * k, 46 * k, .5)
    if where == 'tl':
        blossom(img, x + 78 * k, y + 50 * k, 26 * k)
    else:
        lemon(img, x - 72 * k, y - 18 * k, 38 * k, -.4)


def olive_sprig(img, x, y, k, ang):
    a = math.radians(ang)
    L = 170 * k
    end = (x + math.cos(a) * L, y + math.sin(a) * L)
    stroke_poly(img, [(x, y), end], (126, 148, 102, 150), 2.2, closed=False)
    for i in range(1, 7):
        t = i / 7; px, py = x + math.cos(a) * L * t, y + math.sin(a) * L * t
        for side in (1, -1):
            la = a + side * .6
            pts = ellipse_rot(px + math.cos(la) * 18 * k, py + math.sin(la) * 18 * k, 20 * k, 6 * k, la, 24)
            fill_poly(img, pts, (169, 185, 143, 150), blur=.5)


def wreath(img, cx, cy, r):
    """Vòng lá ô liu 2 nhành cong đối xứng, hở trên và dưới."""
    for side in (-1, 1):
        n = 13
        for i in range(n):
            t = math.radians(-62 + 124 * i / (n - 1))           # từ dưới lên trên theo cung bên trái / phải
            ang = math.pi + t if side < 0 else -t
            px, py = cx + math.cos(ang) * r, cy + math.sin(ang) * r
            tan = ang + math.pi / 2 * (-1 if side < 0 else 1)
            for out in (1, -1):
                la = tan + out * .55 * (1 if side > 0 else -1)
                L = r * .16 * (1 - abs(i - n / 2) / n * .5)
                pts = ellipse_rot(px + math.cos(la) * L, py + math.sin(la) * L, L, L * .34, la, 24)
                fill_poly(img, pts, lambda w, h, x0, y0: lin_grad(w, h, (0, 0), (w, h), [(0, '#7e9466'), (1, '#a9b98f')]), alpha=.9, blur=.5)
        arc = [(cx + math.cos(math.pi + math.radians(a) if side < 0 else -math.radians(a)) * r,
                cy + math.sin(math.pi + math.radians(a) if side < 0 else -math.radians(a)) * r) for a in range(-64, 66, 4)]
        stroke_poly(img, arc, (110, 130, 90, 200), 2, closed=False)


def filigree(img, cx, y, col='#b8963e'):
    """Hoa văn cuộn lá nhỏ màu vàng đồng giữa cạnh trên ô ảnh."""
    rect(img, cx - 70, y - 16, cx + 70, y + 16, '#fffdf7')
    for d in (1, -1):
        sp = [(cx + d * (14 + math.cos(t) * (12 - t * 1.4) + t * 7), y + math.sin(t) * (12 - t * 1.4)) for t in (i * .25 for i in range(30))]
        stroke_poly(img, sp, col, 2.2, closed=False)
    fill_poly(img, [(cx, y - 11), (cx + 8, y), (cx, y + 11), (cx - 8, y)], col)


def st_lemon_over(img, c, R):
    f = c.f; gold = '#d9cba3'
    for s in f['slots']:   # viền vàng kem mảnh, cách mép ảnh 1 khe trắng
        stroke_rect(img, s['x'] - 12, s['y'] - 12, s['x'] + s['w'] + 12, s['y'] + s['h'] + 12, gold, 2.6)
    if f.get('filigree'):
        s = f['slots'][0]; filigree(img, s['x'] + s['w'] / 2, s['y'] - 12)
    for x, y, k, ang in f.get('olives', []): olive_sprig(img, x, y, k, ang)
    if f.get('wreath'): wreath(img, *f['wreath'])
    for x, y, k, where in f.get('lemons', []): lemon_cluster(img, x, y, k, where)


LOREM = ('Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore magna aliqua '
         'Ut enim ad minim veniam quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat Duis aute irure '
         'dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur hendrerit Nunc morbi ultrices mollis ').split()


def st_news_bg(img, c, R):
    W, H = c.W, c.H
    img.alpha_composite(rad_grad(W, H, (W / 2, H / 2), min(W, H) * .35, max(W, H) * .75, [(0, '#d6cbac'), (.7, '#cbbf9e'), (1, '#b2a37e')]))
    n = (np.random.default_rng(11).normal(0, 1, (H, W)) * 6).clip(-14, 14)
    a = np.asarray(img).astype(np.int16); a[..., :3] = (a[..., :3] + n[..., None]).clip(0, 255)
    img.paste(Image.fromarray(a.astype('uint8'), 'RGBA'))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for _ in range(9):   # vết ố
        circle(lay, R.random() * W, R.random() * H, 60 + R.random() * 140, (150, 120, 70, 40))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(40)))
    # chữ báo mờ chia cột phủ khắp tờ (phần dưới ảnh sẽ bị khoét)
    fonts = c.fonts; col = (110, 98, 80, 128)
    colw, gx = 340, 30
    words = LOREM * 40; wi = 0
    for cx0 in range(40, W - 40, colw + gx):
        y = 54
        while y < H - 50:
            line = ''
            while wi < len(words) and text_width(line + ' ' + words[wi], fonts.get('Noto Serif', 400, False, 17)) < colw:
                line = (line + ' ' + words[wi]).strip(); wi += 1
            if wi >= len(words): wi = 0
            draw_text(img, fonts, line, cx0, y, dict(size=17, ff=NSERIF, color=col, align='left'))
            y += 24


def st_news_over(img, c, R):
    f = c.f; W, H = c.W, c.H; brown = '#6b5638'
    for x in range(14, W, 30):   # viền răng cưa chấm tròn 4 cạnh
        circle(img, x, 14, 7, brown); circle(img, x, H - 14, 7, brown)
    for y in range(44, H - 30, 30):
        circle(img, 14, y, 7, brown); circle(img, W - 14, y, 7, brown)
    s = f['slots'][0]; xcol = s['x'] + s['w'] + 34
    for y in range(s['y'] + 8, s['y'] + s['h'], 26): circle(img, xcol, y, 8, brown)   # cột chấm ngăn ảnh với cột báo
    x0, y0, x1, y1 = f['headline']
    rect(img, x0 + 4, y0 + 6, x1 + 4, y1 + 6, (0, 0, 0, 40), blur=6)
    rect(img, x0, y0, x1, y1, '#e2dac3')
    stroke_rect(img, x0 + 10, y0 + 10, x1 - 10, y1 - 10, (162, 151, 127, 160), 2)
    rect(img, *f['datebox'], (207, 196, 165, 230))   # chỗ dòng ngày (chữ động) dễ đọc


def st_polaroid_bg(img, c, R):
    rect(img, 0, 0, c.W, c.H, c.f['background'])
    for x, y, w, h in c.f['cards']:
        rect(img, x + 3, y + 8, x + w + 3, y + h + 10, (0, 0, 0, 55), blur=10)
        rect(img, x, y, x + w, y + h, lambda ww, hh, x0, y0: lin_grad(ww, hh, (0, 0), (0, hh), [(0, '#f6f2ea'), (.85, '#f4f0e8'), (1, '#ebe6dc')]))
        stroke_rect(img, x, y, x + w, y + h, '#e2ded6', 2)


def tape(img, cx, cy, w, h, deg):
    a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v: (cx + u * ca - v * sa, cy + u * sa + v * ca)
    edge = lambda u0, sgn: [P(u0 + sgn * (4 if i % 2 else 0), -h / 2 + h * i / 10) for i in range(11)]
    pts = edge(-w / 2, -1) + list(reversed(edge(w / 2, 1)))
    pts = [P(-w / 2, -h / 2)] + [P(w / 2, -h / 2)] + edge(w / 2, 1)[1:] + [P(-w / 2, h / 2)] + list(reversed(edge(-w / 2, -1)))[1:]
    fill_poly(img, pts, (0, 0, 0, 30), blur=3, offset=(1, 3))
    fill_poly(img, pts, (233, 207, 148, 217))
    for k in range(5):
        stroke_poly(img, [P(-w / 2 + 10, -h / 2 + 12 + k * h / 6), P(w / 2 - 10, -h / 2 + 12 + k * h / 6)], (255, 255, 255, 25), 2, closed=False)


def st_polaroid_over(img, c, R):
    for i, (x, y, w, h) in enumerate(c.f['cards']):
        tape(img, x + w / 2, y + 4, 270, 72, -2 if i == 0 else 2)


def st_goldstar_over(img, c, R):
    s = c.f['slots'][0]
    W, H = c.W, c.H
    regions = [((0, 0, s['x'], H), 6), ((0, s['y'] + s['h'], W, H), 5), ((0, 0, W, s['y']), 3), ((s['x'] + s['w'], 0, W, H), 3)]
    placed = []
    for reg, n in regions:
        placed += scatter(c, R, n, lambda i: 13 + (R.random() ** 1.6) * 32, 0,
                          lambda x, y, r, i: draw_star(img, x, y, r, '#e8c02e', rot=R.random() * 1.26), region=reg, edge=-0.5, spread=1.6)


STYLES.update({
    'rv': (st_plain_bg, st_rv_over), 'lemon': (st_plain_bg, st_lemon_over), 'news': (st_news_bg, st_news_over),
    'polaroid': (st_polaroid_bg, st_polaroid_over), 'goldstar': (st_plain_bg, st_goldstar_over),
})


# ================================================================ #18 Cosmos (lấy cảm hứng cosmos.so — tối giản, grotesk đậm, ô bo tròn, thẻ nổi)
# Nền giấy ngà #F4F3F1 (bản Noir: đen), chữ Be Vietnam Pro 800, logo chấm hoa + YOUNG BOOTH, thanh tìm kiếm / chip màu / thẻ QR nổi.
GROUPS['cosmos'] = ('Khung Cosmos', [('line1', 'Tiêu đề dòng 1', 'Khoảnh khắc'), ('line2', 'Tiêu đề dòng 2', 'có cá tính'),
                                     ('tagline', 'Chữ trong thanh tìm kiếm', 'Tìm khoảnh khắc của bạn'),
                                     ('date', 'Ngày (trống = hôm nay)', '')])
COS_DOTS = ['#f25c54', '#f7a541', '#f2d14b', '#7cc96b', '#4fb3e8', '#6c7cf0', '#b276e6', '#ec6fb4']
COS_TILES = [('#e9e4dd', '#cfc5b8'), ('#efe9e1', '#d9cbb8'), ('#e4e1dc', '#bdb6ad'), ('#ece5dc', '#c9b49b'), ('#e8e6e2', '#c8c4be')]


def cos_pal(f):
    if f.get('dark'): return dict(bg='#0f0f0f', ink='#f4f3f1', mute='#8d8d8d', chip='#232323', card='#1c1c1c', line=(255, 255, 255, 30))
    return dict(bg='#f4f3f1', ink='#111111', mute='#8a8a8a', chip='#e7e4df', card='#ffffff', line=(0, 0, 0, 22))


def cos_mark(img, cx, cy, r, color=None):
    """Logo chấm hoa: 8 chấm trên vòng tròn (color=None → 8 màu cầu vồng như nút tìm theo màu của Cosmos)."""
    for i in range(8):
        a = i / 8 * 2 * math.pi - math.pi / 2
        circle(img, cx + r * .7 * math.cos(a), cy + r * .7 * math.sin(a), r * .24, color or COS_DOTS[i])


def cos_brand(img, c, x, y, size, color, align='left'):
    """Logo + 'YOUNG BOOTH' — (x, y) = baseline; align left/center."""
    fl = c.fonts.get('Be Vietnam Pro', 700, False, size); ls = size * .14
    tw = text_width('YOUNG BOOTH', fl, ls); mr = size * .62; gap = size * .5
    x0 = x - (mr * 2 + gap + tw) / 2 if align == 'center' else x
    cos_mark(img, x0 + mr, y - size * .36, mr, color)
    draw_text(img, c.fonts, 'YOUNG BOOTH', x0 + mr * 2 + gap, y, dict(size=size, ff=SANS, weight=700, ls=ls, color=color, align='left'))


def rrect_pts(cx, cy, w, h, r, deg, n=8):
    a = math.radians(deg); ca, sa = math.cos(a), math.sin(a); pts = []
    for qx, qy, a0 in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        for i in range(n + 1):
            t = math.radians(a0 + 90 * i / n); u, v = qx + r * math.cos(t), qy + r * math.sin(t)
            pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    return pts


def cos_tile(img, cx, cy, w, h, deg, k, blur=0, alpha=1.0):
    """Ô ảnh 'thả nổi' nghiêng như hero cosmos.so: bo góc, màu chuyển ấm, đổ bóng mềm."""
    a, b = COS_TILES[k % len(COS_TILES)]; pts = rrect_pts(cx, cy, w, h, min(w, h) * .16, deg)
    fill_poly(img, pts, (0, 0, 0, 34), blur=12 + blur, offset=(0, 10), alpha=alpha)
    fill_poly(img, pts, lambda W, H, x0, y0: lin_grad(W, H, (0, 0), (W, H), [(0, a), (.55, b), (1, a)]), blur=blur, alpha=alpha)
    # 'vật thể' mờ ở giữa ô (gợi ảnh sản phẩm) + vệt sáng
    circle(img, cx + w * .05, cy + h * .08, min(w, h) * .2, (255, 255, 255, 110), blur=6 + blur, alpha=alpha)
    circle(img, cx - w * .08, cy - h * .1, min(w, h) * .09, (120, 100, 80, 60), blur=4 + blur, alpha=alpha)


def cos_card(img, x0, y0, x1, y1, fill, r=28, shadow=True):
    if shadow: rect(img, x0, y0 + 10, x1, y1 + 10, (0, 0, 0, 40), radius=r, blur=16)
    rect(img, x0, y0, x1, y1, fill, radius=r)


def cos_qr_card(img, c, p, label=True):
    """Thẻ nổi sau ô QR (app tự vẽ QR + nền trắng tại qr.at). label → dòng 'Quét để tải ảnh' phía trên."""
    q = c.f['qr']['size'] * 1.2; x, y = p['x'], p['y']; pd = 12
    top = y - (40 if label else pd)
    cos_card(img, x - pd, top, x + q + pd, y + q + pd, '#ffffff', r=26)
    if label:
        cos_mark(img, x + 14, top + 22, 9, '#111111')
        draw_text(img, c.fonts, 'Quét để tải ảnh', x + 30, top + 28, dict(size=17, ff=SANS, weight=600, color='#111111', align='left'))


def cos_search(img, c, x0, y0, x1, y1, pal, button=True):
    """Thanh tìm kiếm Cosmos: viên ngoài nhạt + pill trắng + kính lúp (+ nút tròn logo màu bên phải)."""
    h = y1 - y0; cy = (y0 + y1) / 2
    rect(img, x0, y0, x1, y1, '#e9e7e3' if not c.f.get('dark') else '#1d1d1d', radius=h / 2)
    bx = x1 - h / 2 if button else None
    px1 = (x1 - h - 6) if button else (x1 - 9)
    rect(img, x0 + 9, y0 + 9, px1, y1 - 9, pal['card'], radius=(h - 18) / 2)
    stroke_rect(img, x0 + 9, y0 + 9, px1, y1 - 9, pal['line'], 2, radius=(h - 18) / 2)
    mx, mr = x0 + 9 + h * .42, h * .14
    stroke_poly(img, ellipse_rot(mx, cy - 2, mr, mr, 0, 36), pal['mute'], 3.5)
    stroke_poly(img, [(mx + mr * .72, cy - 2 + mr * .72), (mx + mr * 1.45, cy - 2 + mr * 1.45)], pal['mute'], 4, closed=False)
    if button:
        circle(img, bx, cy, h / 2 - 9, pal['card'])
        cos_mark(img, bx, cy, h * .2)


def st_cosmos_bg(img, c, R):
    f = c.f; pal = cos_pal(f); v = f['cos']
    rect(img, 0, 0, c.W, c.H, pal['bg'])
    if v == 'hero':   # tờ ngang: ảnh giữa, ô 'thả nổi' 2 bên, chữ + thanh tìm kiếm dưới ảnh
        for i, (x, y, w, h, d, bl) in enumerate([(130, 200, 128, 160, -12, 0), (90, 470, 96, 120, 14, 2), (150, 720, 128, 104, -7, 0),
                                                 (1670, 190, 112, 144, 13, 0), (1700, 450, 84, 104, -10, 2), (1640, 700, 120, 96, 9, 0)]):
            cos_tile(img, x, y, w, h, d, i, blur=bl, alpha=.55 if bl else 1)
        cos_search(img, c, 560, 1030, 1240, 1116, pal)
        rect(img, 70, 1092, 390, 1156, pal['ink'], radius=32)
        draw_text(img, c.fonts, 'YOUNG BOOTH', 230, 1134, dict(size=22, ff=SANS, weight=700, ls=3.5, color=pal['bg']))
        cos_qr_card(img, c, f['qr']['at'][0])
    elif v == 'editorial':   # tờ ngang: ảnh trái, tiêu đề cột phải, thanh tìm kiếm dưới ảnh
        cos_search(img, c, 48, 972, 900, 1062, pal, button=False)
        cos_brand(img, c, 56, 1138, 24, pal['ink'])
        cos_qr_card(img, c, f['qr']['at'][0])
    elif v == 'grid':        # tờ ngang: lưới 2×2 trái, cột phải
        rect(img, 1440, 880, 1720, 932, pal['chip'], radius=26); circle(img, 1468, 906, 11, '#ce71c9')
        cos_brand(img, c, 1440, 836, 22, pal['ink'])   # trên chip ngày — không đụng thẻ QR
        cos_qr_card(img, c, f['qr']['at'][0])
    elif v == 'strip':
        for k, (ox, _, _, _) in enumerate(c.strips()):
            rect(img, ox + 36, 1652, ox + 300, 1702, pal['chip'], radius=25); circle(img, ox + 62, 1677, 11, ['#ce71c9', '#4fb3e8'][k])
            cos_brand(img, c, ox + 40, 1764, 18, pal['ink'])
        for p in f['qr']['at']: cos_qr_card(img, c, p, label=False)


STYLES['cosmos'] = (st_cosmos_bg, None)


def cos_texts(dark, l1, l2, d, tg=None, align='left'):
    g = 'cosmos'; pal = cos_pal(dict(dark=dark)); H = dict(ff=SANS, weight='800', color=pal['ink'], align=align)
    out = [T(g, 'line1', **l1, **H), T(g, 'line2', **l2, **H)]
    if tg: out.append(T(g, 'tagline', **tg, ff=SANS, weight='500', color=pal['mute'], align='left'))
    chip = d.pop('chip', False); da = d.pop('align', align)
    out.append(T(g, 'date', **d, ff=SANS, weight='600', color=pal['ink'] if chip else pal['mute'], align=da))
    return out


COS = dict(set='18', style='cosmos', textGroup='cosmos', background='#f4f3f1')
add(id='A-cosmos', mode='A', name='Cosmos – Tạp Chí', cos='editorial', **COS,
    slots=[S(48, 48, 1260, 880, 48)],
    texts=cos_texts(False, dict(x=1350, y=170, size=88, fit=410), dict(x=1350, y=268, size=88, fit=410),
                    dict(x=1300, y=1138, size=22, align='right'), dict(x=140, y=1029, size=32, fit=700)),
    qr=qr(120, (1600, 1000)))
add(id='A-cosmos-hero', mode='A', name='Cosmos – Thả Nổi', cos='hero', **COS,
    slots=[S(260, 48, 1280, 780, 56)],
    texts=cos_texts(False, dict(x=900, y=914, size=70, fit=1000), dict(x=900, y=990, size=70, fit=1000),
                    dict(x=230, y=1062, size=22), dict(x=650, y=1085, size=28, fit=440), align='center'),
    qr=qr(120, (1600, 1000)))
add(id='C-cosmos', mode='C', name='Cosmos – Ngà', cos='strip', cut2inch=True, **COS, canvas=CP,
    slots=strip_slots(36, 330, 36, 14, 28),
    texts=cos_texts(False, dict(xs=[40, 640], y=1556, size=54, fit=520), dict(xs=[40, 640], y=1614, size=54, fit=520),
                    dict(xs=[84, 684], y=1686, size=22, fit=200, chip=True)),
    qr=qr(110, (448, 1640), (1048, 1640)))
add(id='C-cosmos-noir', mode='C', name='Cosmos – Noir', cos='strip', dark=True, cut2inch=True, canvas=CP, **dict(COS, background='#0f0f0f'),
    slots=strip_slots(36, 330, 36, 14, 28),
    texts=cos_texts(True, dict(xs=[40, 640], y=1556, size=54, fit=520), dict(xs=[40, 640], y=1614, size=54, fit=520),
                    dict(xs=[84, 684], y=1686, size=22, fit=200, chip=True)),
    qr=qr(110, (448, 1640), (1048, 1640)))
add(id='F-cosmos', mode='F', name='Cosmos – Lưới', cos='grid', **COS,
    slots=grid2x2_wide_slots(40, 40, 40, 400, 16, 36),
    texts=cos_texts(False, dict(x=1440, y=170, size=66, fit=320), dict(x=1440, y=246, size=66, fit=320),
                    dict(x=1490, y=915, size=22, fit=210, chip=True)),
    qr=qr(120, (1600, 1000)))


# ================================================================ #19 Music Player (màn "Đang phát" kiểu iPhone)
# Ảnh khách = ảnh bìa vuông bo góc; dưới là tên bài + nghệ sĩ (chữ động), thanh tiến trình 1:53 / -1:20,
# nút ⏮ ⏸ ⏭, thanh âm lượng, hàng icon lời bài hát / AirPlay / danh sách. QR thay chỗ nút "•••" cạnh tên bài.
GROUPS['music'] = ('Khung Music Player', [('title', 'Tên bài hát', 'Khoảnh Khắc'), ('artist', 'Nghệ sĩ', 'Young Booth')])


def mus_pal(f):
    if f['mus'] == 'night':
        return dict(bg=[(0, '#3b2d4f'), (.55, '#1f1a2e'), (1, '#111016')], ink='#ffffff', dim=(255, 255, 255, 95), mute=(255, 255, 255, 150))
    return dict(bg=[(0, '#727272'), (1, '#5e5e5e')], ink='#ffffff', dim=(255, 255, 255, 105), mute=(255, 255, 255, 165))


def mus_tri(img, x, cy, h, color, left=False):
    """Tam giác 'play' cao h, đỉnh trái (left) hoặc phải; x = cạnh đứng."""
    w = h * .86; d = -1 if left else 1
    fill_poly(img, [(x, cy - h / 2), (x + d * w, cy), (x, cy + h / 2)], color)
    return w


def mus_skip(img, cx, cy, h, color, back=False):
    """⏭ / ⏮: 2 tam giác chạm đỉnh."""
    w = h * .86; d = -1 if back else 1
    x0 = cx - d * w
    mus_tri(img, x0, cy, h, color, left=back); mus_tri(img, x0 + d * w, cy, h, color, left=back)


def mus_speaker(img, x, cy, s, color, waves=0):
    rect(img, x, cy - s * .22, x + s * .3, cy + s * .22, color, radius=s * .05)
    fill_poly(img, [(x + s * .2, cy - s * .22), (x + s * .62, cy - s * .55), (x + s * .62, cy + s * .55), (x + s * .2, cy + s * .22)], color)
    for k in range(waves):
        r = s * (.42 + .3 * k); a = [math.radians(t) for t in range(-45, 46, 5)]
        stroke_poly(img, [(x + s * .55 + r * math.cos(t), cy + r * math.sin(t)) for t in a], color, max(3, s * .09), closed=False)


def mus_airplay(img, cx, cy, s, color, ring=False):
    """AirPlay: 2 cung đồng tâm + tam giác dưới (ring → nằm trong vòng tròn như nút trên ảnh mẫu)."""
    if ring: circle(img, cx, cy, s * .72, color); color2 = (40, 40, 40, 255)
    else: color2 = color
    for r in (s * .42, s * .26):
        a = [math.radians(t) for t in range(150, 391, 6)]
        stroke_poly(img, [(cx + r * math.cos(t), cy - s * .02 + r * math.sin(t)) for t in a], color2, max(3, s * .07), closed=False)
    fill_poly(img, [(cx - s * .2, cy + s * .42), (cx, cy + s * .16), (cx + s * .2, cy + s * .42)], color2)


# Bản NGANG (kiểu iPad nằm ngang): ảnh bìa vuông bên trái, cột điều khiển bên phải (MUS_X0..MUS_X1).
MUS_X0, MUS_X1 = 1200, 1730
MUS_CX = (MUS_X0 + MUS_X1) // 2


def st_music_bg(img, c, R):
    f = c.f; pal = mus_pal(f); W, H = c.W, c.H
    rect(img, 0, 0, W, H, lambda w, h, x0, y0: lin_grad(w, h, (0, 0), (w * .3, h), pal['bg']))
    s = f['slots'][0]
    rect(img, s['x'] - 2, s['y'] + 14, s['x'] + s['w'] + 2, s['y'] + s['h'] + 22, (0, 0, 0, 70), radius=s['radius'], blur=22)   # bóng ảnh bìa
    x0, x1, cx = MUS_X0, MUS_X1, MUS_CX
    # thanh tiến trình
    y = 560; p = x0 + (x1 - x0) * .6
    rect(img, x0, y - 5, x1, y + 5, pal['dim'], radius=5)
    rect(img, x0, y - 5, p, y + 5, pal['ink'], radius=5)
    circle(img, p, y, 12, pal['ink'])
    # nút điều khiển
    cy = 750
    mus_skip(img, cx - 190, cy, 56, pal['ink'], back=True)
    rect(img, cx - 30, cy - 40, cx - 8, cy + 40, pal['ink'], radius=6)
    rect(img, cx + 8, cy - 40, cx + 30, cy + 40, pal['ink'], radius=6)
    mus_skip(img, cx + 190, cy, 56, pal['ink'])
    # âm lượng
    vy = 910; vx0, vx1 = x0 + 66, x1 - 82; vp = vx0 + (vx1 - vx0) * .9
    mus_speaker(img, x0, vy, 40, pal['mute'])
    rect(img, vx0, vy - 5, vx1, vy + 5, pal['dim'], radius=5)
    rect(img, vx0, vy - 5, vp, vy + 5, pal['ink'], radius=5)
    circle(img, vp + 3, vy + 6, 30, (0, 0, 0, 60), blur=8)
    circle(img, vp, vy, 28, '#ffffff')
    mus_speaker(img, x1 - 54, vy, 40, pal['mute'], waves=2)
    # hàng icon dưới cùng: lời bài hát · AirPlay · danh sách
    by = 1070; col = pal['mute']; d = 200
    stroke_rect(img, cx - d - 26, by - 22, cx - d + 26, by + 16, col, 4, radius=12)
    fill_poly(img, [(cx - d - 14, by + 14), (cx - d - 14, by + 30), (cx - d + 2, by + 14)], col)
    for dx in (-9, 9): circle(img, cx - d + dx, by - 4, 5, col)
    mus_airplay(img, cx, by - 2, 58, col)
    for k in range(3):
        circle(img, cx + d - 24, by - 16 + k * 16, 4, col)
        rect(img, cx + d - 12, by - 18 + k * 16, cx + d + 28, by - 14 + k * 16, col, radius=2)
    # nền thẻ sau QR (app vẽ QR trắng ở qr.at)
    q = f['qr']['at'][0]; t = f['qr']['size'] * 1.2
    rect(img, q['x'] - 8, q['y'] - 8, q['x'] + t + 8, q['y'] + t + 8, (255, 255, 255, 40), radius=24)


STYLES['music'] = (st_music_bg, None)


def mus_texts(sub):
    g = 'music'
    return [T(g, 'title', x=MUS_X0, y=340, size=50, fit=360, ff=SANS, weight='700', color='#ffffff', align='left'),
            T(g, 'artist', x=MUS_X0, y=398, size=36, fit=360, ff=SANS, weight='500', color=sub, align='left')]


def mus_fixed():
    o = dict(y=612, size=24, ff=SANS, weight=600, color=(255, 255, 255, 165))
    return [dict(text='1:53', x=MUS_X0, align='left', **o), dict(text='-1:20', x=MUS_X1, align='right', **o)]


MUS = dict(set='19', style='music', textGroup='music', slots=[S(70, 220, 1060, 760, 44)], qr=qr(120, (1586, 282)))
add(id='A-music-gray', mode='A', name='Music Player – Xám', mus='gray', background='#6a6a6a', texts=mus_texts('#cdcdcd'), fixed=mus_fixed(), **MUS)
add(id='A-music-night', mode='A', name='Music Player – Đêm Tím', mus='night', background='#2a2238', texts=mus_texts('#bcb6c8'), fixed=mus_fixed(), **MUS)
# #21 Nhật Ký Music Player (gốc: photo-strip-demo.html): 2 dải 2×6 trên tờ 4×6, ô ảnh theo bố cục chuẩn PRINT_STD.layouts.C.
# PNG vẽ bằng scripts/make-frame-music-strip.js (external → print_std chỉ dựng thumb từ PNG có sẵn, không vẽ đè).
add(id='C-music-strip', mode='C', name='Music Player – Than Chì', set='21', textGroup='music-strip', background='#343538',
    canvas=CP, external=True)
# #22 Nhật Ký Mèo Đen – Giấy Kẻ (gốc: ảnh khung "MEOW" chủ app gửi 12/11/2026), vẽ lại vector trên bố cục chuẩn.
# PNG vẽ bằng scripts/make-frame-meow.js (external).
add(id='C-meow', mode='C', name='Mèo Đen – Giấy Kẻ', set='22', textGroup='meow', background='#faf7ee', canvas=CP, external=True)
# #23 Nhật Ký Báo Cũ – The Daily Moments (gốc: ảnh khung dải báo cũ chủ app gửi 12/11/2026). PNG: scripts/make-frame-daily.js (external).
add(id='C-daily', mode='C', name='Báo Cũ – The Daily Moments', set='23', textGroup='daily', background='#efe6d2', canvas=CP, external=True)
# #24 Nhật Ký Vé Hạnh Phúc – Ticket To Happiness (gốc: ảnh khung dải vé máy bay chủ app gửi 12/11/2026). PNG: scripts/make-frame-ticket.js (external).
add(id='C-ticket', mode='C', name='Vé Hạnh Phúc – Ticket To Happiness', set='24', textGroup='ticket', background='#f4efe4', canvas=CP, external=True)
# #25 Nhật Ký After Hours – Nơ Bạc (gốc: ảnh khung dải "AFTER hours" chủ app gửi 12/11/2026). PNG: scripts/make-frame-after-hours.js (external).
add(id='C-after-hours', mode='C', name='After Hours – Nơ Bạc', set='25', textGroup='after-hours', background='#f1e9da', canvas=CP, external=True)


# ================================================================ #20 Polaroid giấy cũ "i love you <3"
# Cả tờ là 1 tấm Polaroid: giấy ngà hơi ố (hạt giấy + vết mờ ở mép), ảnh khách ô gần vuông, chữ tay Patrick Hand ở lề dưới dày.
HANDP = '"Patrick Hand", "Baloo 2", cursive'
GROUPS['polaroid-love'] = ('Khung Polaroid Giấy Cũ', [('caption', 'Chữ viết tay dưới ảnh', 'i love you <3')])


def st_polaroid_love_bg(img, c, R):
    W, H = c.W, c.H
    rect(img, 0, 0, W, H, lambda w, h, x0, y0: lin_grad(w, h, (0, 0), (w * .4, h), [(0, '#f3f0ec'), (.6, '#efebe6'), (1, '#e9e4de')]))
    rng = np.random.default_rng(seeded(c.f['id']).randrange(1 << 30))
    g = rng.normal(0, 1, (H, W)).astype(np.float32)                                   # hạt giấy
    a = np.clip(np.abs(g) * 7, 0, 18).astype(np.uint8)
    grain = np.zeros((H, W, 4), np.uint8); grain[..., :3] = np.where(g[..., None] > 0, 255, 90); grain[..., 3] = a
    img.alpha_composite(Image.fromarray(grain, 'RGBA'))
    for _ in range(26):                                                                # vết ố / mờ tay ở gần mép
        side = R.random()
        if side < .35: x, y = R.uniform(0, 70), R.uniform(0, H)
        elif side < .7: x, y = W - R.uniform(0, 70), R.uniform(0, H)
        elif side < .85: x, y = R.uniform(0, W), R.uniform(0, 60)
        else: x, y = R.uniform(0, W), H - R.uniform(0, 70)
        circle(img, x, y, R.uniform(20, 70), (120, 112, 104, R.randint(10, 26)), blur=R.uniform(14, 30))
    for k in range(3):                                                                 # tối nhẹ sát mép giấy
        stroke_rect(img, k * 4, k * 4, W - k * 4, H - k * 4, (110, 100, 92, 22 - k * 6), 6)


def st_polaroid_love_over(img, c, R):
    s = c.f['slots'][0]; x0, y0, x1, y1 = s['x'], s['y'], s['x'] + s['w'], s['y'] + s['h']
    stroke_rect(img, x0 - 3, y0 - 3, x1 + 3, y1 + 3, (150, 142, 134, 120), 3)   # mép ảnh hơi lõm như ảnh Polaroid thật
    stroke_rect(img, x0, y0, x1, y1, (0, 0, 0, 40), 3)


STYLES['polaroid-love'] = (st_polaroid_love_bg, st_polaroid_love_over)
add(id='A-polaroid-love', mode='A', name='Polaroid – I Love You', set='20', style='polaroid-love', textGroup='polaroid-love',
    background='#efebe6', slots=[S(80, 80, 1640, 880)],
    texts=[T('polaroid-love', 'caption', x=900, y=1120, size=110, fit=1100, ff=HANDP, weight='400', color='#161616', ls=2)],
    qr=qr(120, (1620, 1020)))


# ================================================================ Khung TRƯỜNG CẤP 3 (giống Quốc Khánh: mặc định ẨN, bật trong ⚙️ Cài đặt → "Khung Trường cấp 3")
# Mọi khung trường dùng CHUNG nhóm chữ 'truong' → admin nhập Tên trường / Khóa / Năm 1 lần, áp cho cả bộ.
# Thêm khung:  add(id='A-truong-<tên>', mode='A', name='Trường – <tên>', set='TR', style=..., **TR, texts=[T('truong', 'school', ...), ...])
# Khung cần thêm ô chữ riêng (lớp, khẩu hiệu…) → thêm vào danh sách GROUPS['truong'] bên dưới.
GROUPS['truong'] = ('Khung Trường cấp 3', [('school', 'Tên trường', 'TRƯỜNG THPT YOUNG BOOTH'),
                                         ('khoa', 'Khóa', 'Khóa 2023 – 2026'),
                                         ('nam', 'Năm', '2026'),
                                         ('date', 'Ngày (trống = hôm nay)', ''),
                                         ('slogan', 'Khẩu hiệu lớn (thay Photo Time)', 'THANH XUÂN')])
TR = dict(hidden=True, holiday='truong', textGroup='truong')


# ================================================================ Bộ TR "Tết Trường" — theo mẫu dải Tết đỏ (Lê Quý Đôn 2025)
# Nền đỏ son hoa văn sóng (seigaiha), viền kem mảnh quanh mỗi tấm, ô ảnh hình mây / bo / sóng có viền kem + bóng hồng lệch,
# thẻ trường (logo + Tên trường + Khóa), sticker vẽ tay: lì xì, áo đồng phục, huy chương, cành mai, máy ảnh, dưa hấu, bánh chưng, sách.
# Chữ động (Cài đặt → "Khung Trường cấp 3"): school / khoa / nam / date.  Logo trường: C:\YoungBooth-Frames\assets\truong\logo.png
# (vuông, nền trong suốt) → chạy lại "py scripts/make-frames.py setTR" để in logo thật; thiếu file → vẽ huy hiệu vector.
from PIL import ImageFilter as _IF
TR_RED, TR_RED_D = '#a3192b', '#8a1225'
TR_CREAM, TR_PINK, TR_GOLD, TR_GOLD_D = '#fdf0e2', '#f4a39b', '#f5c443', '#c98a17'
TR_INK, TR_BLUE = '#4a0c14', '#1f4fa3'


def tr_panels(c):
    """Các tấm hoàn chỉnh trên tờ: Nhật Ký cắt x=600 (2 dải dọc), Chia Đôi cắt x=900, còn lại 1 tấm."""
    if c.f['mode'] == 'C': return [(0, 0, 600, c.H), (600, 0, 600, c.H)]
    if c.f['mode'] == 'D': return [(0, 0, 900, c.H), (900, 0, 900, c.H)]
    return [(0, 0, c.W, c.H)]


def st_tr_bg(img, c, R):
    W, H, k = c.W, c.H, 2
    L = Image.new('RGBA', (W * k, H * k), rgba(TR_RED)); d = ImageDraw.Draw(L)
    r = 44 * k; row = 0; y = -r
    while y < H * k + r:                       # hoa văn sóng: hàng sau đè hàng trước
        x = -r + (row % 2) * r
        while x < W * k + r:
            d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(TR_RED))
            for f in (1.0, .7, .42):
                rr = r * f; d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=rgba(TR_RED_D), width=4 * k)
            x += 2 * r
        y += r // 2; row += 1
    img.alpha_composite(L.resize((W, H), Image.LANCZOS))
    rect(img, 0, 0, W, H, lambda w, h, x0, y0: lin_grad(w, h, (0, 0), (0, h), [(0, (255, 255, 255, 14)), (.5, (0, 0, 0, 0)), (1, (60, 0, 10, 40))]))
    for ox, oy, w, h in tr_panels(c):          # viền kem mảnh quanh từng tấm (không vắt qua đường cắt)
        stroke_rect(img, ox + 14, oy + 14, ox + w - 14, oy + h - 14, rgba(TR_CREAM, .85), 4, radius=22)
    c.tr_bg = img.copy()


def tr_shape_mask(W, H, s, kind):
    """Mặt nạ (L, cả tờ) của ô ảnh hình mây / bo / sóng nằm GỌN trong ô chữ nhật s."""
    k = 3; x, y, w, h = s['x'] * k, s['y'] * k, s['w'] * k, s['h'] * k
    m = Image.new('L', (W * k, H * k), 0); d = ImageDraw.Draw(m)
    if kind in ('cloud', 'cloudtop'):
        full = kind == 'cloud'
        b = min(min(w, h) * (.055 if full else .075), (34 if full else 44) * k)
        top, bot = y + b, y + h - (b if full else 0)
        lft, rgt = x + (b if full else 0), x + w - (b if full else 0)
        d.rounded_rectangle([lft, top, rgt, bot], radius=b * (1.2 if full else 2), fill=255)
        n = max(3, round((rgt - lft) / (b * 2.6)))
        for i in range(n + 1):
            cx = lft + b + (rgt - lft - 2 * b) * i / n
            d.ellipse([cx - b, top - b, cx + b, top + b], fill=255)
            if full: d.ellipse([cx - b, bot - b, cx + b, bot + b], fill=255)
        if full:
            n = max(2, round((bot - top) / (b * 2.6)))
            for i in range(n + 1):
                cy = top + b + (bot - top - 2 * b) * i / n
                d.ellipse([lft - b, cy - b, lft + b, cy + b], fill=255); d.ellipse([rgt - b, cy - b, rgt + b, cy + b], fill=255)
    elif kind in ('wave', 'notch'):
        n = 60
        if kind == 'wave':                      # mép trên/dưới lượn 2 sóng
            a = h * .07; e = lambda i: a * (1 - abs(math.sin(2 * math.pi * i / n)))
            d.polygon([(x + w * i / n, y + e(i)) for i in range(n + 1)] + [(x + w * i / n, y + h - e(i)) for i in range(n, -1, -1)], fill=255)
        else:                                   # mép trên lõm nhẹ ở giữa (như ô 2 của mẫu)
            a = h * .06
            d.polygon([(x + w * i / n, y + a * math.sin(math.pi * i / n) ** 2) for i in range(n + 1)] + [(x + w, y + h), (x, y + h)], fill=255)
        r = Image.new('L', m.size, 0); ImageDraw.Draw(r).rounded_rectangle([x, y, x + w, y + h], radius=min(w, h) * .13, fill=255)
        m = Image.fromarray(np.minimum(np.asarray(m), np.asarray(r)))
    elif kind == 'rect':                        # bản in chuẩn: ô chữ nhật 3:2, không cắt góc ảnh
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=255)
    else:
        d.rounded_rectangle([x, y, x + w, y + h], radius=min(w, h) * .12, fill=255)
    return m.resize((W, H), Image.LANCZOS)


def _shift(m, dx, dy):
    out = Image.new('L', m.size, 0); out.paste(m, (dx, dy)); return out


def _mx(a, b): return Image.fromarray(np.maximum(np.asarray(a), np.asarray(b)))


def tr_windows(img, c):
    """Ô ảnh: phủ nền đỏ phần ô chữ nhật nằm ngoài hình mây, viền kem 9px + bóng hồng lệch; lòng ô trong suốt."""
    W, H = c.W, c.H
    z = lambda: Image.new('L', (W, H), 0)
    inner, ring, pink, cover = z(), z(), z(), z()
    shapes = c.f['shapes']
    for i, s in enumerate(c.f['slots']):
        m = tr_shape_mask(W, H, s, shapes[i % len(shapes)])
        box = z(); ImageDraw.Draw(box).rectangle([s['x'], s['y'], s['x'] + s['w'] - 1, s['y'] + s['h'] - 1], fill=255)
        cover = _mx(cover, Image.fromarray(np.minimum(np.asarray(box), 255 - np.asarray(m))))
        dil = m.filter(_IF.MaxFilter(19))
        ring = _mx(ring, dil); pink = _mx(pink, _shift(dil, 9, 10)); inner = _mx(inner, m)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.paste(c.tr_bg, (0, 0), cover)
    layer.paste(Image.new('RGBA', (W, H), rgba(TR_PINK)), (0, 0), pink)
    layer.paste(Image.new('RGBA', (W, H), rgba(TR_CREAM)), (0, 0), ring)
    a = np.asarray(layer.getchannel('A')).astype(np.int32) * (255 - np.asarray(inner).astype(np.int32)) // 255
    layer.putalpha(Image.fromarray(a.astype(np.uint8)))
    img.alpha_composite(layer)


# ---------------------------------------------------------------- sticker vẽ tay (vẽ trên lớp riêng rồi thêm viền trắng)
def _oc(L, cx, cy, r, fill, w): circle(L, cx, cy, r + w, TR_INK); circle(L, cx, cy, r, fill)
def _or(L, x0, y0, x1, y1, fill, w, rad=0): rect(L, x0 - w, y0 - w, x1 + w, y1 + w, TR_INK, radius=rad + w); rect(L, x0, y0, x1, y1, fill, radius=rad)
def _op(L, pts, fill, w): fill_poly(L, pts, fill); stroke_poly(L, pts, TR_INK, w)


def ic_lixi(L, s):
    w = s * .06
    for dx, dy, col in ((-.22, .04, '#c8202b'), (.2, -.04, '#e0333a')):
        cx, cy, ew, eh = s + dx * s, s + dy * s, s * .62, s * .9
        _or(L, cx - ew / 2, cy - eh / 2, cx + ew / 2, cy + eh / 2, col, w, ew * .08)
        _op(L, [(cx - ew / 2, cy - eh / 2), (cx + ew / 2, cy - eh / 2), (cx, cy - eh * .1)], '#b31822', w * .7)
        _oc(L, cx, cy - eh * .08, ew * .18, TR_GOLD, w * .7)
        rect(L, cx - ew * .06, cy - eh * .08 - ew * .06, cx + ew * .06, cy - eh * .08 + ew * .06, TR_GOLD_D)
        rect(L, cx - ew * .28, cy + eh * .22, cx + ew * .28, cy + eh * .27, TR_GOLD, radius=3)


def ic_shirt(L, s):
    u = s * .95; w = s * .05
    P = lambda pts: [(s + x * u, s + y * u) for x, y in pts]
    _op(L, P([(-.28, -.44), (-.1, -.48), (0, -.36), (.1, -.48), (.28, -.44), (.56, -.2), (.4, -.02), (.28, -.12), (.28, .48),
              (-.28, .48), (-.28, -.12), (-.4, -.02), (-.56, -.2)]), '#ffffff', w)
    stroke_poly(L, P([(-.1, -.48), (0, -.28), (.1, -.48)]), TR_BLUE, w * 1.2, closed=False)
    stroke_poly(L, P([(0, -.28), (0, .44)]), TR_BLUE, w * .6, closed=False)
    for yy in (-.12, .06, .24): circle(L, s + .05 * u, s + yy * u, w * .7, TR_BLUE)
    stroke_rect(L, s - .22 * u, s - .14 * u, s - .08 * u, s, TR_BLUE, w * .6)
    for sx in (-1, 1): stroke_poly(L, P([(sx * .44, -.16), (sx * .52, -.24)]), TR_BLUE, w * 1.6, closed=False)


def ic_medal(L, s):
    w = s * .05; u = s
    _op(L, [(s - .34 * u, s - .7 * u), (s - .1 * u, s - .7 * u), (s + .1 * u, s - .02 * u), (s - .12 * u, s - .02 * u)], '#d8262f', w)
    _op(L, [(s + .34 * u, s - .7 * u), (s + .1 * u, s - .7 * u), (s - .1 * u, s - .02 * u), (s + .12 * u, s - .02 * u)], '#2f6fd0', w)
    _oc(L, s, s + .26 * u, .32 * u, TR_GOLD, w)
    circle(L, s, s + .26 * u, .23 * u, '#f8d36a')
    draw_star(L, s, s + .27 * u, .15 * u, TR_GOLD_D, rot=-math.pi / 2)


def ic_camera(L, s):
    w = s * .05; u = s
    _or(L, s - .22 * u, s - .44 * u, s + .06 * u, s - .28 * u, '#f5c542', w, 6)
    _or(L, s - .56 * u, s - .3 * u, s + .56 * u, s + .38 * u, '#f5c542', w, .1 * u)
    rect(L, s - .56 * u, s - .08 * u, s + .56 * u, s + .02 * u, '#3a3a3a')
    _oc(L, s, s + .04 * u, .26 * u, '#3a3a3a', w)
    circle(L, s, s + .04 * u, .17 * u, '#7c93b3'); circle(L, s - .06 * u, s - .02 * u, .05 * u, '#ffffff')
    rect(L, s + .3 * u, s - .24 * u, s + .46 * u, s - .14 * u, '#ffffff', radius=3)
    circle(L, s - .42 * u, s - .36 * u, .06 * u, '#e33b3b')


def ic_melon(L, s):
    u = s
    arc = lambda r: [(s + r * math.cos(math.radians(a)), s - .15 * u + r * math.sin(math.radians(a))) for a in range(0, 181, 6)]
    _op(L, arc(.62 * u), '#3e9b3e', s * .05)
    fill_poly(L, arc(.55 * u), '#bfe39a'); fill_poly(L, arc(.49 * u), '#ef4b4b')
    for a, rr in ((40, .3), (70, .36), (100, .3), (130, .36), (60, .18), (115, .18), (90, .42)):
        x = s + rr * u * math.cos(math.radians(a)); y = s - .15 * u + rr * u * math.sin(math.radians(a))
        fill_poly(L, ellipse_rot(x, y, .022 * u, .04 * u, math.radians(a - 90), 12), '#2a1a1a')


def ic_banhchung(L, s):
    u = s; w = s * .05
    for dx, dy, side in ((-.16, .14, .66), (.14, -.12, .62)):
        x0, y0 = s + dx * u - side * u / 2, s + dy * u - side * u / 2; x1, y1 = x0 + side * u, y0 + side * u
        _or(L, x0, y0, x1, y1, '#3f8f3a', w, 6)
        for t in (.06, .14): stroke_rect(L, x0 + t * side * u, y0 + t * side * u, x1 - t * side * u, y1 - t * side * u, (30, 90, 30, 120), 2)
        for t in (.33, .66):
            rect(L, x0 + side * u * t - 4, y0, x0 + side * u * t + 4, y1, '#e8e1b0')
            rect(L, x0, y0 + side * u * t - 4, x1, y0 + side * u * t + 4, '#e8e1b0')


def ic_book(L, s):
    u = s; w = s * .045
    _op(L, [(s - .62 * u, s - .26 * u), (s, s - .18 * u), (s + .62 * u, s - .26 * u), (s + .62 * u, s + .36 * u), (s, s + .44 * u),
            (s - .62 * u, s + .36 * u)], '#c0612d', w)
    for sx in (-1, 1):
        _op(L, [(s, s - .26 * u), (s + sx * .56 * u, s - .36 * u), (s + sx * .56 * u, s + .28 * u), (s, s + .36 * u)], '#fff6e4', w * .8)
        for k in range(4):
            yy = -.2 + k * .12
            stroke_poly(L, [(s + sx * .1 * u, s + (yy + .02) * u), (s + sx * .46 * u, s + (yy - .04) * u)], (120, 80, 60, 150), 3, closed=False)


def ic_mai(L, s, flip=False):
    """Cành mai: cành nâu cong + nhánh phụ + hoa 5 cánh vàng + nụ. Cành chạy từ góc trái-trên xuống phải-dưới."""
    u = s; br = '#6b3a22'
    main = cubic((s - .95 * u, s - .7 * u), (s - .3 * u, s - .5 * u), (s + .1 * u, s + .1 * u), (s + .9 * u, s + .55 * u), 30)
    stroke_poly(L, main, br, s * .07, closed=False)
    twigs = []
    for t, ang, ln in ((.25, 75, .38), (.5, -75, .34), (.72, 80, .3)):
        p = main[int(t * 29)]; q = (p[0] + ln * u * math.cos(math.radians(ang)), p[1] + ln * u * math.sin(math.radians(ang)))
        stroke_poly(L, [p, q], br, s * .04, closed=False); twigs.append(q)
    flowers = [(main[int(t * 29)], r) for t, r in ((.12, .13), (.36, .15), (.6, .14), (.86, .12))] + [(q, .11) for q in twigs]
    for p, r in flowers:
        for j in range(5):
            a = j / 5 * 2 * math.pi - math.pi / 2
            px, py = p[0] + r * u * .62 * math.cos(a), p[1] + r * u * .62 * math.sin(a)
            circle(L, px, py, r * u * .52, '#e0a100'); circle(L, px, py, r * u * .44, '#ffd84a')
        circle(L, p[0], p[1], r * u * .28, '#e8731a')
    for t, dx, dy in ((.05, .05, -.1), (.47, -.1, .12), (.95, .06, -.08), (.7, .1, .1)):
        p = main[min(29, int(t * 29))]; circle(L, p[0] + dx * u, p[1] + dy * u, .05 * u, '#ffc62e')
    if flip: L.paste(L.transpose(Image.FLIP_LEFT_RIGHT))


ICONS = dict(lixi=ic_lixi, shirt=ic_shirt, medal=ic_medal, camera=ic_camera, melon=ic_melon, banhchung=ic_banhchung, book=ic_book,
             mai=ic_mai, mai_r=lambda L, s: ic_mai(L, s, True))


def tr_sticker(img, kind, cx, cy, size, rot=0, border=7):
    """Sticker cắt dán: icon + viền trắng + bóng mềm."""
    size = int(size); pad = size // 3 + 30
    L = Image.new('RGBA', (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    tmp = Image.new('RGBA', (size, size), (0, 0, 0, 0)); ICONS[kind](tmp, size / 2); L.alpha_composite(tmp, (pad, pad))
    if rot: L = L.rotate(rot, resample=Image.BICUBIC)
    a = L.getchannel('A').filter(_IF.MaxFilter(border * 2 + 1))
    sh = Image.new('RGBA', L.size, (60, 0, 10, 0)); sh.putalpha(a.point(lambda v: v * 70 // 255).filter(_IF.GaussianBlur(5)))
    wh = Image.new('RGBA', L.size, (255, 255, 255, 0)); wh.putalpha(a)
    out = Image.new('RGBA', L.size, (0, 0, 0, 0)); out.alpha_composite(sh, (3, 5)); out.alpha_composite(wh); out.alpha_composite(L)
    comp(img, out, cx - L.width / 2, cy - L.height / 2)


def tr_badge(img, c, x0, y0, x1, y1):
    """Thẻ trường: nhãn trắng viền xanh + bóng hồng; logo tròn bên trái (file logo.png hoặc huy hiệu vector)."""
    h = y1 - y0; r = h * .2
    rect(img, x0 + 8, y0 + 9, x1 + 8, y1 + 9, TR_PINK, radius=r)
    rect(img, x0, y0, x1, y1, '#ffffff', radius=r)
    stroke_rect(img, x0 + 5, y0 + 5, x1 - 5, y1 - 5, TR_BLUE, 3, radius=r - 3)
    lr = h * .36; lx, ly = x0 + h * .5, (y0 + y1) / 2
    if not c.asset('truong/logo.png', img, (lx - lr, ly - lr, lr * 2, lr * 2), 'Logo trường', vector=True):
        circle(img, lx, ly, lr, TR_BLUE); circle(img, lx, ly, lr * .8, '#ffffff'); circle(img, lx, ly, lr * .66, '#e9f0fb')
        draw_star(img, lx, ly - lr * .2, lr * .3, TR_GOLD, rot=-math.pi / 2)
        fill_poly(img, [(lx - lr * .45, ly + lr * .12), (lx, ly + lr * .22), (lx + lr * .45, ly + lr * .12), (lx + lr * .45, ly + lr * .42),
                        (lx, ly + lr * .52), (lx - lr * .45, ly + lr * .42)], TR_BLUE)
    c.keep.append((x0 - 12, y0 - 12, x1 + 20, y1 + 20))


def tr_sparkle(img, x, y, r, i):
    if i % 3 == 2: fill_poly(img, [(x, y - r * .7), (x + r * .45, y), (x, y + r * .7), (x - r * .45, y)], TR_GOLD)
    else: fill_poly(img, twinkle_pts(x, y, r, 0), TR_GOLD if i % 3 else '#ffe7a3')


def st_tr_over(img, c, R):
    f = c.f
    tr_windows(img, c)
    for b in f['badges']: tr_badge(img, c, *b)
    for kind, x, y, size, rot in f['deco']:
        size *= 1.35                            # sticker to như mẫu (toạ độ trong deco = tâm)
        tr_sticker(img, kind, x, y, size, rot)
        c.keep.append((x - size * .45, y - size * .45, x + size * .45, y + size * .45))
    for ox, oy, w, h in tr_panels(c):
        scatter(c, R, f.get('sparkles', 12), lambda i: 9 + R.random() * 12, 0, lambda x, y, r, i: tr_sparkle(img, x, y, r, i),
                region=(ox + 30, oy + 30, ox + w - 30, oy + h - 30), edge=1.2, spread=3)


STYLES['tet-truong'] = (st_tr_bg, st_tr_over)


def tr_texts(badge, nam, date=None):
    """Chữ động: Tên trường + Khóa trong thẻ (căn trái sau logo), Năm (vàng viền đỏ, nghiêng), Ngày."""
    G = 'truong'; x0, y0, x1, y1 = badge; h = y1 - y0; tx = x0 + h + 4; fit = x1 - tx - 18
    out = [T(G, 'school', x=tx, y=round(y0 + h * .5), size=round(h * .3), fit=fit, ff=SANS, weight='800', color=TR_BLUE, align='left'),
           T(G, 'khoa', x=tx, y=round(y0 + h * .8), size=round(h * .21), fit=fit, ff=SANS, weight='600', color='#b3202e', align='left'),
           T(G, 'nam', **nam, ff=ROUND, weight='800', color=TR_GOLD, stroke=TR_INK, strokeW=8, rotate=-6, align='left')]
    if date: out.append(T(G, 'date', **date, ff=SANS, weight='600', color='#f7d98a', ls=3))
    return out


def tr_photo(x, y, size, brand, align='left'):
    """'PHOTO TIME' (chuyển thành chữ động 'slogan' ở cuối bộ) + thương hiệu 'YOUNG BOOTH' vàng đậm ngay dưới (brand = (dy, cỡ chữ))."""
    dy, bs = brand
    return [dict(text='PHOTO TIME', x=x, y=y, size=size, ff=COND, weight=600, color='#fcd9c4', ls=round(size * .06), align=align),
            dict(text='YOUNG BOOTH', x=x, y=y + dy, size=bs, ff=SANS, weight=800, color=TR_GOLD, ls=round(bs * .2), align=align)]


TRS = dict(set='TR', style='tet-truong', background=TR_RED, keepFit=True, **TR)   # keepFit: sao không đè chữ dài / ngày

# --- Nhật Ký: 2 dải 2×6, mỗi dải 1 kiểu trang trí khác nhau (giống 2 dải trong ảnh mẫu); 4 ô/dải, ảnh lặp ở 2 dải.
_CB = [(44, 1506, 556, 1598), (644, 1506, 1156, 1598)]
add(id='C-tet-truong', mode='C', name='Tết Trường – Đỏ Son', cut2inch=True, **TRS, canvas=CP, slots=strip_slots(96, 318, 44, 34),
    shapes=['cloudtop', 'notch', 'round', 'cloud'], badges=_CB,
    texts=tr_texts(_CB[0], dict(x=48, y=80, size=58), dict(xs=[556, 1156], y=1750, size=18, align='right'))
          + tr_texts(_CB[1], dict(x=648, y=80, size=58)),
    fixed=[*tr_photo(556, 1676, 44, (36, 21), 'right'), *tr_photo(1156, 1676, 44, (36, 21), 'right')],
    deco=[('lixi', 520, 92, 104, 8), ('shirt', 92, 790, 92, -10), ('shirt', 508, 432, 92, 10), ('medal', 78, 1150, 90, -8),
          ('melon', 500, 1478, 100, -6),
          ('mai_r', 1046, 112, 140, 0), ('book', 1104, 790, 100, 6), ('camera', 696, 1150, 92, -8), ('banhchung', 1108, 1474, 100, 6)],
    sparkles=10, qr=qr(110, (44, 1622), (644, 1622)))

# --- Khoảnh Khắc: 1 ảnh lớn hình mây bên trái, cột phải: năm · thẻ trường · khẩu hiệu.
_AB = (1330, 300, 1772, 396)
add(id='A-tet-truong', mode='A', name='Tết Trường – Đỏ Son', **TRS, slots=[S(60, 150, 1240, 880)], shapes=['cloud'], badges=[_AB],
    texts=tr_texts(_AB, dict(x=1346, y=200, size=110), dict(x=1346, y=1160, size=22, align='left')),
    fixed=tr_photo(1346, 560, 66, (46, 30)),
    deco=[('mai_r', 1640, 130, 210, 0), ('lixi', 1450, 790, 120, 8), ('camera', 1660, 790, 116, 10), ('medal', 84, 640, 120, -10),
          ('banhchung', 1240, 1090, 130, 6)],
    sparkles=14, qr=qr(120, (1616, 1030)))

# --- Ngọt Ngào: 2 ảnh cạnh nhau (ô trái mây, ô phải sóng), dải dưới: thẻ trường · khẩu hiệu · QR.
_BB = (50, 880, 700, 990)
add(id='B-tet-truong', mode='B', name='Tết Trường – Đỏ Son', **TRS,
    slots=[S(50, 170, 830, 640), S(920, 170, 830, 640)], shapes=['cloudtop', 'wave'], badges=[_BB],
    texts=tr_texts(_BB, dict(x=56, y=122, size=100), dict(x=56, y=1166, size=22, align='left')),
    fixed=tr_photo(1560, 1060, 62, (42, 28), 'right'),
    deco=[('mai_r', 1640, 120, 220, 0), ('lixi', 820, 80, 112, 8), ('shirt', 900, 560, 110, -10), ('camera', 790, 1060, 100, 10),
          ('book', 90, 520, 110, 8)],
    sparkles=12, qr=qr(120, (1616, 1030)))

# --- Chia Đôi: tờ ngang 6×4, 2 ảnh khác nhau, cắt x=900 → 2 tấm 3×4" dọc hoàn chỉnh (mỗi tấm thẻ trường + năm + QR riêng).
_DB = [(56, 800, 640, 890), (956, 800, 1540, 890)]
add(id='D-tet-truong', mode='D', name='Tết Trường – Đỏ Son', **TRS, canvas=(1800, 1200),
    slots=[S(60, 112, 780, 620), S(960, 112, 780, 620)], shapes=['cloud', 'cloudtop'], badges=_DB,
    texts=tr_texts(_DB[0], dict(x=62, y=92, size=64), dict(xs=[62, 962], y=1164, size=18, align='left'))
          + tr_texts(_DB[1], dict(x=962, y=92, size=64)),
    fixed=[*tr_photo(62, 1098, 44, (34, 21)), *tr_photo(962, 1098, 44, (34, 21))],
    deco=[('mai_r', 730, 128, 170, 0), ('lixi', 74, 640, 104, -8), ('medal', 816, 860, 96, 8),
          ('mai_r', 1630, 128, 170, 0), ('camera', 976, 640, 100, -8), ('melon', 1716, 862, 100, 8)],
    sparkles=10, qr=qr(120, (716, 1012), (1616, 1012)))

# --- Dịu Dàng: lưới 2×2 bên trái (mây / lõm / sóng / mây tròn), cột phải: thẻ trường · khẩu hiệu · QR.
_FB = (1384, 300, 1772, 396)
add(id='F-tet-truong', mode='F', name='Tết Trường – Đỏ Son', **TRS, slots=grid2x2_wide_slots(150, 50, 50, 430, 30),
    shapes=['cloudtop', 'notch', 'wave', 'cloud'], badges=[_FB],
    texts=tr_texts(_FB, dict(x=56, y=124, size=100), dict(x=1388, y=1160, size=22, align='left')),
    fixed=tr_photo(1388, 560, 60, (40, 27)),
    deco=[('mai_r', 1640, 130, 220, 0), ('lixi', 760, 80, 112, 8), ('medal', 720, 662, 96, 0), ('camera', 1690, 790, 104, 10),
          ('book', 1460, 800, 104, 8)],
    sparkles=14, qr=qr(120, (1616, 1030)))


# Chữ lớn "PHOTO TIME" của mẫu → chữ động 'slogan' (mặc định THANH XUÂN, admin đổi trong Cài đặt). Thương hiệu YOUNG BOOTH giữ cố định.
_TR_FIT = {'A': 420, 'B': 640, 'F': 380, 'C': 560, 'D': 630}
for _f in [f for f in FR if f['set'] == 'TR']:
    for _t in [t for t in _f['fixed'] if t['text'] == 'PHOTO TIME']:
        _f['fixed'].remove(_t)
        _o = {k: v for k, v in _t.items() if k not in ('text', 'weight')}
        _f['texts'].append(T('truong', 'slogan', **_o, weight='600', fit=_TR_FIT[_f['mode']]))
