# -*- coding: utf-8 -*-
"""Wedding · Lover: bản cưới của 2 khung Normal "Sao Xanh" (A-blue-stars) và "Hoa Hồng Xanh" (A-blue-roses) — 29/11/2026.
  - Dùng NGUYÊN ảnh khung của Normal (C:/YoungBooth-Frames/std/A-blue-*.png), không sửa / vẽ lại hình.
  - Thêm tên cô dâu & chú rể (chữ viết tay Great Vibes) + ngày cưới vào khoảng trống của dải dưới, né hoạ tiết.
    Tên / ngày lấy từ cấu hình CHUNG của luồng Wedding (nhập 1 lần ở Cài đặt → Luồng chụp → Wedding).
  - Bỏ logo + QR (luồng Wedding không QR, chỉ 1 chữ thương hiệu nhỏ ở góc) → nhường chỗ cho tên.
  - "replaces": bản Normal cùng khung (không tên) ẩn ở luồng Wedding; luồng Normal / Students vẫn giữ nguyên.
Chạy: python -I scripts/make-frame-wd-lover-blue.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
SCRIPT = '"Great Vibes", "YB Script", cursive'
SERIF = '"Noto Serif", Georgia, serif'

FRAMES = [
    # Sao Xanh: dải dưới y 1032→1172. Sao nhỏ ở (860–892, 1061–1093) · (1183–1228, 1054–1100) · (1359–1396, 1114–1150).
    # Tên giữa ô (x 895), chân chữ 1143 → đỉnh chữ hoa dưới sao nhỏ giữa; ngày giữa 2 sao nhỏ bên phải.
    dict(id='WD-A-blue-stars', name='Sao Xanh – Cô Dâu & Chú Rể', replaces='A-blue-stars', background='#dbe8f7',
         slots=[{'x': 216, 'y': 121, 'w': 1366, 'h': 911, 'radius': 16}],
         overlay='file:///C:/YoungBooth-Frames/std/A-blue-stars.png', thumb='blue-stars-wd-thumb.png',
         ink='#244b8c', names=dict(x=895, y=1143, size=64, fit=500), date=dict(x=1293, y=1141, size=25, fit=118),
         brand={'x': 1446, 'y': 1166, 'size': 15}),
    # Hoa Hồng Xanh: dải dưới y 1035→1175. Hoa hồng trái tới x 357 · chuỗi ngọc + tim giữa x 739–1134 · tim phải 1406–1457.
    # Tên ở khoảng trống trái (360–735), ngày ở khoảng trống phải (1140–1400) — cân 2 bên hoạ tiết ngọc trai.
    dict(id='WD-A-blue-roses', name='Hoa Hồng Xanh – Cô Dâu & Chú Rể', replaces='A-blue-roses', background='#fbfaf9',
         slots=[{'x': 210, 'y': 115, 'w': 1380, 'h': 920}],
         overlay='file:///C:/YoungBooth-Frames/std/A-blue-roses.png', thumb='blue-roses-wd-thumb.png',
         ink='#3b5585', names=dict(x=548, y=1128, size=62, fit=350), date=dict(x=1272, y=1122, size=30, fit=240),
         brand={'x': 1640, 'y': 1166, 'size': 15}),
]


def main():
    for F in FRAMES:
        N, D = F['names'], F['date']
        entry = {
            'id': F['id'], 'name': F['name'], 'mode': 'A', 'photos': 1, 'replaces': F['replaces'],
            'canvas': {'w': 1800, 'h': 1200}, 'slots': F['slots'],
            'background': F['background'], 'overlay': F['overlay'], 'thumb': F['thumb'],
            'qr': False, 'brand': F['brand'],
            'texts': [
                dict(id='names', label='Tên cô dâu & chú rể', value='Cô Dâu & Chú Rể', x=N['x'], y=N['y'], size=N['size'],
                     ff=SCRIPT, color=F['ink'], align='center', fit=N['fit']),
                dict(id='date', label='Ngày cưới', value='29.11.2026', dateFmt='dd.mm.yyyy', x=D['x'], y=D['y'], size=D['size'],
                     ff=SERIF, weight='400', color=F['ink'], align='center', ls=2, fit=D['fit']),
            ],
        }
        save_entry(os.path.join(DIR, 'frames.json'), entry, before='WD-A-tmp-lover')   # sau 4 khung Lover mới, trước khung tạm
        print(F['id'], 'ok', file=sys.stderr)


if __name__ == '__main__':
    main()
