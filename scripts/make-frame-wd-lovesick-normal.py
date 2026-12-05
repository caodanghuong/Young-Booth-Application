# -*- coding: utf-8 -*-
"""Wedding · LoveSick: bản cưới của 6 khung Normal 2 ảnh đang hiện ở luồng Wedding — 29/11/2026.
  Chủ app: "mấy khung cũ của YoungBooth ở luồng này chưa config được tên cô dâu chú rể và thời gian".
  - Dùng NGUYÊN khung Normal (không sửa / vẽ lại hình). Chỉ thêm tên + ngày cưới CHUNG của luồng Wedding
    (nhập 1 lần ở Cài đặt → Luồng chụp → Wedding) — ô chữ id 'names' / 'date'.
  - 3 khung chuẩn (std 'B': Ngọt Ngào Hồng, Scrapbook, Save The Date – Trắng): dải dưới do app vẽ →
    dòng chính = "Tên & Tên", dòng phụ = ngày cưới (Save The Date – Trắng: "SAVE THE DATE · ngày").
  - 3 khung ảnh nền (Old But Gold, Good Vibes, Love Me): tên + ngày đặt vào chỗ trống trước đây là logo + QR
    (luồng Wedding không in logo / QR, chỉ 1 chữ thương hiệu nhỏ ở góc).
  - "replaces": bản Normal cùng khung ẩn ở luồng Wedding; luồng Normal / Students giữ nguyên.
  - Thumb dựng bằng chính app (CDP localhost:9444) — xem make_thumbs().
Chạy: python -I scripts/make-frame-wd-lovesick-normal.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SCRIPT = '"Great Vibes", "YB Script", cursive'
SERIF = '"Noto Serif", Georgia, serif'
STD = 'file:///C:/YoungBooth-Frames/std/'


def names_t(x, y, size, fit, ink):
    return dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', x=x, y=y, size=size,
                ff=SCRIPT, color=ink, align='center', fit=fit)


def date_t(x, y, size, fit, ink, ls=3):
    return dict(id='date', label='Ngày cưới', value='', dateFmt='dd . mm . yyyy', x=x, y=y, size=size,
                ff=SERIF, weight='500', color=ink, align='center', ls=ls, fit=fit)


STD_FRAMES = [
    dict(id='WD-B-std-default', name='Ngọt Ngào Hồng – Cô Dâu & Chú Rể', replaces='B-default', background='#fbf1ee', ink='#8c4a5a'),
    dict(id='WD-B-std-scrapbook', name='Scrapbook – Cô Dâu & Chú Rể', replaces='B-scrapbook', background='#faf6ef', ink='#333333'),
    dict(id='WD-B-std-white', name='Save The Date – Trắng – Cô Dâu & Chú Rể', replaces='B-std-white', background='#ffffff', ink='#5a3a2e',
         tagline='SAVE THE DATE'),
]
# khung ảnh nền: ô ảnh như bản Normal (B-*.png trong std/), chữ đặt vào chỗ logo + QR cũ
ART_FRAMES = [
    # Old But Gold: giấy trống x 360–880 dưới ô 2 (đáy ô y 1538) · ca-rô góc trái tới x ≈ 340 · huy hiệu "OLD BUT GOLD" từ x 885
    dict(id='WD-B-old-but-gold', name='Old But Gold – Cô Dâu & Chú Rể', replaces='B-old-but-gold', background='#ead8bb',
         overlay='B-old-but-gold.png', slots=[{'x': 105, 'y': 120, 'w': 989, 'h': 659, 'radius': 16}, {'x': 105, 'y': 878, 'w': 990, 'h': 660, 'radius': 16}],
         texts=[names_t(615, 1668, 76, 470, '#7d2a22'), date_t(615, 1728, 28, 300, '#7d2a22')],
         brand={'x': 870, 'y': 1784, 'size': 15, 'color': '#7d2a22'}),   # né huy hiệu bên phải
    # Good Vibes: chấm bi trống x 270–890 dưới ô 2 (đáy ô y 1540) · sao xanh trái tới x ≈ 260 · mây "Good Vibes" từ x 900
    dict(id='WD-B-good-vibes', name='Good Vibes – Cô Dâu & Chú Rể', replaces='B-good-vibes', background='#f7f7f5',
         overlay='B-good-vibes.png', slots=[{'x': 121, 'y': 141, 'w': 971, 'h': 647, 'radius': 16}, {'x': 118, 'y': 890, 'w': 975, 'h': 650, 'radius': 16}],
         texts=[names_t(585, 1682, 74, 540, '#3d5fa8'), date_t(585, 1742, 28, 300, '#3d5fa8')],
         brand={'x': 1130, 'y': 1787, 'size': 15, 'color': '#3d5fa8'}),
    # Love Me: dải dưới y 1655–1792 có đường chấm lượn (trái cao y ≈ 1690–1720, giữa thấp y ≈ 1745 ở x 640, phải y ≈ 1702–1730)
    # + sao (sao lớn x 455–575, tim x 985–1060) → tên DƯỚI đường chấm ở khoảng trái, ngày TRÊN đường chấm ở khoảng phải
    dict(id='WD-B-love-me-red', name='Love Me – Đỏ Rượu – Cô Dâu & Chú Rể', replaces='B-love-me-red', background='#8e1b1f',
         overlay='B-love-me-red.png', slots=[{'x': 120, 'y': 252, 'w': 962, 'h': 641, 'radius': 16}, {'x': 96, 'y': 973, 'w': 1010, 'h': 675}],
         texts=[names_t(272, 1772, 58, 270, '#f8e9cf'), date_t(790, 1690, 28, 260, '#f8e9cf')],
         brand={'x': 1130, 'y': 1792, 'size': 15, 'color': '#f8e9cf'}),
]


def main():
    path = os.path.join(DIR, 'frames.json')
    for F in STD_FRAMES:
        texts = [dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', role='title')]
        if F.get('tagline'):
            texts.append(dict(id='tagline', label='Dòng phụ', value=F['tagline'], role='sub'))
        texts.append(dict(id='date', label='Ngày cưới', value='', role='sub', dateFmt='dd . mm . yyyy'))
        entry = {'id': F['id'], 'name': F['name'], 'mode': 'B', 'photos': 2, 'replaces': F['replaces'],
                 'std': 'B', 'textGroup': 'wedding', 'background': F['background'], 'ink': F['ink'],
                 'thumb': F['id'].lower() + '-thumb.png', 'texts': texts}
        save_entry(path, entry, before='WD-B-rose-ln')        # sau các khung LoveSick mới, trước 2 khung cưới cũ
        print(F['id'], 'ok', file=sys.stderr)
    for F in ART_FRAMES:
        entry = {'id': F['id'], 'name': F['name'], 'mode': 'B', 'photos': 2, 'replaces': F['replaces'],
                 'canvas': {'w': 1200, 'h': 1800}, 'slots': F['slots'],
                 'background': F['background'], 'overlay': STD + F['overlay'], 'thumb': F['id'].lower() + '-thumb.png',
                 'qr': False, 'brand': F['brand'], 'texts': F['texts']}
        save_entry(path, entry, before='WD-B-rose-ln')
        print(F['id'], 'ok', file=sys.stderr)


if __name__ == '__main__':
    main()
