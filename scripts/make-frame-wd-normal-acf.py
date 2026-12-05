# -*- coding: utf-8 -*-
"""Wedding · Lover / TrueLove / Happy: bản cưới của mọi khung Normal ("Khung YoungBooth") đang hiện ở luồng Wedding — 29/11/2026.
  Chủ app: khung YoungBooth ở luồng Wedding phải in tên cô dâu chú rể + ngày cưới (cấu hình CHUNG: Cài đặt → Luồng chụp → Wedding).
  Cùng cách với LoveSick (make-frame-wd-lovesick-normal.py) và Sao Xanh / Hoa Hồng Xanh (make-frame-wd-lover-blue.py):
  - Dùng NGUYÊN khung Normal (nền, màu chữ, PNG hoạ tiết) — không sửa / vẽ lại hình.
  - 32 khung chuẩn (std): dải dưới do app vẽ → dòng chính = "Tên & Tên" (ô 'names'), dòng phụ = [dòng phụ cố định của khung
    như SAVE THE DATE / special edition] + ngày cưới (ô 'date', 'dd . mm . yyyy'). Dòng "Nghệ sĩ" của Music Player → ngày cưới.
  - 3 khung ảnh nền (Valentine Ca-rô, Âm Nhạc – Good Vibes, Tem Thư Đỏ): tên + ngày ở chỗ logo + QR cũ
    (luồng Wedding không in logo / QR, chỉ 1 chữ thương hiệu nhỏ ở góc).
  - "replaces": bản Normal ẩn ở luồng Wedding; luồng Normal / Students giữ nguyên.
  - Thumb dựng bằng chính app (CDP localhost:9444, tên mẫu "Hoàng Long & Ngọc Nhi").
Chạy: python -I scripts/make-frame-wd-normal-acf.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SCRIPT = '"Great Vibes", "YB Script", cursive'
SERIF = '"Noto Serif", Georgia, serif'
STD = 'file:///C:/YoungBooth-Frames/std/'
PHOTOS = {'A': 1, 'C': 4, 'F': 4}
BEFORE = {'A': 'WD-A-tmp-lover', 'C': 'WD-C-tmp-truelove', 'F': 'WD-F-tmp-happy'}   # sau khung cưới riêng, trước khung tạm

# định nghĩa gốc trong renderer/config.js (khung Normal): id, tên, kiểu bản in, nền, màu chữ, PNG hoạ tiết, dòng phụ cố định
STD_FRAMES = [
    {'id': 'A-default', 'name': 'Gallery Navy', 'std': 'A', 'background': '#1c2541', 'ink': '#c9a961'},
    {'id': 'A-clover-sage', 'name': 'Cỏ Bốn Lá – Sage', 'std': 'A', 'background': '#c3d1ba', 'ink': '#3f5a36', 'overlay': 'A-clover-sage.png'},
    {'id': 'A-cosmos', 'name': 'Cosmos – Tạp Chí', 'std': 'A', 'background': '#f4eefb', 'ink': '#3b2d4f'},
    {'id': 'A-cosmos-hero', 'name': 'Cosmos – Thả Nổi', 'std': 'A', 'background': '#f4f3f1', 'ink': '#111111'},
    {'id': 'A-music-gray', 'name': 'Music Player – Xám', 'std': 'A', 'background': '#6a6a6a', 'ink': '#ffffff'},
    {'id': 'A-music-night', 'name': 'Music Player – Đêm Tím', 'std': 'A', 'background': '#2a2238', 'ink': '#e8ddf0'},
    {'id': 'A-polaroid-love', 'name': 'Polaroid – I Love You', 'std': 'A', 'background': '#ffffff', 'ink': '#c8557a'},
    {'id': 'C-default', 'name': 'Chocolate YoungBooth', 'std': 'C', 'background': '#f3ebdd', 'ink': '#5a3a2e'},
    {'id': 'C-std-white', 'name': 'Save The Date – Trắng', 'std': 'C', 'background': '#ffffff', 'ink': '#5a3a2e', 'tagline': 'SAVE THE DATE'},
    {'id': 'C-clover-sage', 'name': 'Cỏ Bốn Lá – Sage', 'std': 'C', 'background': '#c3d1ba', 'ink': '#3f5a36', 'overlay': 'C-clover-sage.png'},
    {'id': 'C-crystal-white', 'name': 'Pha Lê Trắng', 'std': 'C', 'background': '#ffffff', 'ink': '#3b2d4f', 'overlay': 'C-crystal-white.png'},
    {'id': 'C-black-stars', 'name': 'Ngôi Sao Đen', 'std': 'C', 'background': '#ffffff', 'ink': '#3b2d4f', 'overlay': 'C-black-stars.png'},
    {'id': 'C-gold-stars', 'name': 'Sao Kim Tuyến', 'std': 'C', 'background': '#ffffff', 'ink': '#3b2d4f', 'overlay': 'C-gold-stars.png'},
    {'id': 'C-night-sky', 'name': 'Bầu Trời Sao', 'std': 'C', 'background': '#0b0b0d', 'ink': '#f7d774', 'overlay': 'C-night-sky.png'},
    {'id': 'C-sunburst', 'name': 'Tia Nắng Pháo Hoa', 'std': 'C', 'background': '#f8eedb', 'ink': '#c8252b', 'overlay': 'C-sunburst.png'},
    {'id': 'C-cosmos', 'name': 'Cosmos – Ngà', 'std': 'C', 'background': '#fbf3e9', 'ink': '#7a5a48'},
    {'id': 'C-cosmos-noir', 'name': 'Cosmos – Noir', 'std': 'C', 'background': '#0f0f0f', 'ink': '#f4f3f1'},
    {'id': 'C-music-strip', 'name': 'Music Player – Than Chì', 'std': 'C', 'background': '#343538', 'ink': '#ffffff', 'overlay': 'C-music-strip.png', 'stripInk': '#4a4b4f'},
    {'id': 'C-meow', 'name': 'Mèo Đen – Giấy Kẻ', 'std': 'C', 'background': '#faf7ee', 'ink': '#1a1a1a', 'overlay': 'C-meow.png'},
    {'id': 'C-daily', 'name': 'Báo Cũ – The Daily Moments', 'std': 'C', 'background': '#efe6d2', 'ink': '#1f1a14', 'overlay': 'C-daily.png', 'tagline': 'special edition'},
    {'id': 'C-ticket', 'name': 'Vé Hạnh Phúc – Ticket To Happiness', 'std': 'C', 'background': '#f4efe4', 'ink': '#1c1c1c', 'overlay': 'C-ticket.png', 'stripInk': '#8f8a82'},
    {'id': 'C-after-hours', 'name': 'After Hours – Nơ Bạc', 'std': 'C', 'background': '#f1e9da', 'ink': '#2b2520', 'overlay': 'C-after-hours.png'},
    {'id': 'F-default', 'name': 'Pastel Hàn Quốc', 'std': 'F', 'background': '#fbf3e9', 'ink': '#d86a8a'},
    {'id': 'F-crystal-white', 'name': 'Pha Lê Trắng', 'std': 'F', 'background': '#ffffff', 'ink': '#3b2d4f', 'overlay': 'F-crystal-white.png'},
    {'id': 'F-crystal-pink', 'name': 'Pha Lê Hồng', 'std': 'F', 'background': '#ffffff', 'ink': '#8c4a5a', 'overlay': 'F-crystal-pink.png'},
    {'id': 'F-black-stars', 'name': 'Ngôi Sao Đen', 'std': 'F', 'background': '#ffffff', 'ink': '#3b2d4f', 'overlay': 'F-black-stars.png'},
    {'id': 'F-black-stars-dense', 'name': 'Ngôi Sao Dày', 'std': 'F', 'background': '#ffffff', 'ink': '#3b2d4f', 'overlay': 'F-black-stars-dense.png'},
    {'id': 'F-gold-stars', 'name': 'Sao Kim Tuyến', 'std': 'F', 'background': '#ffffff', 'ink': '#3b2d4f', 'overlay': 'F-gold-stars.png'},
    {'id': 'F-gold-stars-blush', 'name': 'Sao Kim Tuyến Hồng', 'std': 'F', 'background': '#fdeef0', 'ink': '#8c4a5a', 'overlay': 'F-gold-stars-blush.png'},
    {'id': 'F-night-sky', 'name': 'Bầu Trời Sao', 'std': 'F', 'background': '#0b0b0d', 'ink': '#f7d774', 'overlay': 'F-night-sky.png'},
    {'id': 'F-night-sky-violet', 'name': 'Bầu Trời Sao – Tím Đêm', 'std': 'F', 'background': '#140d2a', 'ink': '#e8ddf0', 'overlay': 'F-night-sky-violet.png'},
    {'id': 'F-cosmos', 'name': 'Cosmos – Lưới', 'std': 'F', 'background': '#f4eefb', 'ink': '#3b2d4f'},
]


def names_t(x, y, size, fit, ink, xs=None):
    t = dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', x=x, y=y, size=size,
             ff=SCRIPT, color=ink, align='center', fit=fit)
    if xs:
        t['xs'] = xs
    return t


def date_t(x, y, size, fit, ink, ls=3, xs=None):
    t = dict(id='date', label='Ngày cưới', value='', dateFmt='dd . mm . yyyy', x=x, y=y, size=size,
             ff=SERIF, weight='500', color=ink, align='center', ls=ls, fit=fit)
    if xs:
        t['xs'] = xs
    return t


ART_FRAMES = [
    # Valentine Ca-rô (2 dải 2×6): ô kem cuối mỗi dải x 50–550 / 650–1150, y 1490–1730; nơ đỏ góc phải dưới từ x 420 / 1020, y 1650
    dict(id='C-valentine', name='Valentine Ca-rô', mode='C', photos=4, background='#f7ebe2', overlay='C-valentine.png',
         canvas={'w': 1200, 'h': 1800},
         slots=[{'x': 74, 'y': 77, 'w': 450, 'h': 300, 'radius': 12}, {'x': 74, 'y': 433, 'w': 450, 'h': 300, 'radius': 12},
                {'x': 86, 'y': 788, 'w': 426, 'h': 284, 'radius': 12}, {'x': 68, 'y': 1129, 'w': 464, 'h': 309, 'radius': 12},
                {'x': 674, 'y': 77, 'w': 450, 'h': 300, 'radius': 12}, {'x': 674, 'y': 433, 'w': 450, 'h': 300, 'radius': 12},
                {'x': 686, 'y': 788, 'w': 426, 'h': 284, 'radius': 12}, {'x': 668, 'y': 1129, 'w': 464, 'h': 309, 'radius': 12}],
         texts=[names_t(300, 1588, 50, 400, '#a8323a', xs=[300, 900]), date_t(270, 1640, 24, 220, '#a8323a', xs=[270, 870])],
         brand={'x': 1170, 'y': 1788, 'size': 15, 'color': '#a8323a'}),
    # Âm Nhạc – Good Vibes: dải dưới y 1118–1200, đường chấm y 1150–1163 (sao x 615–665), nhãn "Good Vibes" x 1290–1620
    # → chữ DƯỚI đường chấm: tên ở khoảng rộng phải sao (x 680–1280), ngày ở khoảng trái sao (x 260–600)
    dict(id='F-music-vibes', name='Âm Nhạc – Good Vibes', mode='F', photos=4, background='#e9d8bb', overlay='F-music-vibes.png',
         canvas={'w': 1800, 'h': 1200},
         slots=[{'x': 116, 'y': 58, 'w': 771, 'h': 513}, {'x': 913, 'y': 58, 'w': 771, 'h': 513},
                {'x': 115, 'y': 597, 'w': 772, 'h': 515, 'radius': 16}, {'x': 913, 'y': 598, 'w': 770, 'h': 513, 'radius': 16}],
         texts=[names_t(975, 1192, 42, 570, '#5a2e1e'), date_t(435, 1189, 24, 320, '#5a2e1e')],
         brand={'x': 1770, 'y': 1190, 'size': 14, 'color': '#5a2e1e'}),
    # Tem Thư Đỏ: tên + ngày CĂN GIỮA tờ (x 900, đối xứng 2 cột ảnh). Tim nhỏ x 1070–1139 / y 43–106 nằm đè chỗ đó
    # → bản cưới dời nguyên tim đó (cắt-dán pixel gốc) sang x 470 bên trái, chỗ cũ phủ giấy nền cùng hàng (stamps_red_wd_overlay).
    # Khoảng trống còn lại: x 564 (tim dời) – 1186 (chấm vàng) → fit 540.
    dict(id='F-stamps-red', name='Tem Thư Đỏ', mode='F', photos=4, background='#f3dcc6', overlay='stamps-red-wd.png', local=True,
         canvas={'w': 1800, 'h': 1200},
         slots=[{'x': 143, 'y': 182, 'w': 616, 'h': 411, 'radius': 16}, {'x': 1041, 'y': 183, 'w': 615, 'h': 410, 'radius': 16},
                {'x': 143, 'y': 648, 'w': 615, 'h': 410, 'radius': 16}, {'x': 1041, 'y': 648, 'w': 615, 'h': 410, 'radius': 16}],
         texts=[names_t(900, 108, 64, 540, '#9b1c20'), date_t(900, 152, 26, 300, '#9b1c20')],
         brand={'x': 1770, 'y': 1188, 'size': 15, 'color': '#9b1c20'}),
]


def stamps_red_wd_overlay():
    """std/F-stamps-red.png → flows/wedding/stamps-red-wd.png: dời tim nhỏ giữa-phải sang trái để tên căn giữa tờ."""
    from PIL import Image, ImageDraw, ImageFilter

    def feather(w, h, f):
        m = Image.new('L', (w, h), 0)
        ImageDraw.Draw(m).rectangle((f, f, w - f - 1, h - f - 1), fill=255)
        return m.filter(ImageFilter.GaussianBlur(f / 2))

    im = Image.open(r'C:\YoungBooth-Frames\std\F-stamps-red.png').convert('RGBA')
    hb = (1058, 32, 1152, 118)                       # tim (1070–1139 × 43–106) + lề
    heart = im.crop(hb)
    eb = (1040, 20, 1170, 130)                       # vùng xoá, phủ bằng giấy nền ngay bên trái cùng hàng
    w, h = eb[2] - eb[0], eb[3] - eb[1]
    im.paste(im.crop((eb[0] - w - 5, eb[1], eb[0] - 5, eb[3])), eb[:2], feather(w, h, 8))
    im.paste(heart, (470, 32), feather(hb[2] - hb[0], hb[3] - hb[1], 8))
    im.save(os.path.join(DIR, 'stamps-red-wd.png'))


def wd_id(nid):
    return 'WD-' + nid


def main():
    path = os.path.join(DIR, 'frames.json')
    for F in STD_FRAMES:
        texts = [dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', role='title')]
        if F.get('tagline'):
            texts.append(dict(id='tagline', label='Dòng phụ', value=F['tagline'], role='sub'))
        texts.append(dict(id='date', label='Ngày cưới', value='', role='sub', dateFmt='dd . mm . yyyy'))
        m = F['std']
        entry = {'id': wd_id(F['id']), 'name': F['name'] + ' – Cô Dâu & Chú Rể', 'mode': m, 'photos': PHOTOS[m], 'replaces': F['id'],
                 'std': m, 'textGroup': 'wedding', 'background': F['background'], 'ink': F['ink']}
        if F.get('overlay'):
            entry['overlay'] = STD + F['overlay']
        if F.get('stripInk'):
            entry['stripInk'] = F['stripInk']
        entry['thumb'] = wd_id(F['id']).lower() + '-thumb.png'
        entry['texts'] = texts
        save_entry(path, entry, before=BEFORE[m])
    stamps_red_wd_overlay()
    for F in ART_FRAMES:
        entry = {'id': wd_id(F['id']), 'name': F['name'] + ' – Cô Dâu & Chú Rể', 'mode': F['mode'], 'photos': F['photos'], 'replaces': F['id'],
                 'canvas': F['canvas'], 'slots': F['slots'],
                 'background': F['background'], 'overlay': F['overlay'] if F.get('local') else STD + F['overlay'], 'thumb': wd_id(F['id']).lower() + '-thumb.png',
                 'qr': False, 'brand': F['brand'], 'texts': F['texts']}
        save_entry(path, entry, before=BEFORE[F['mode']])
    print(len(STD_FRAMES) + len(ART_FRAMES), 'khung', file=sys.stderr)


if __name__ == '__main__':
    main()
