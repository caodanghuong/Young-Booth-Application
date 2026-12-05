# -*- coding: utf-8 -*-
"""Khung Wedding · LoveSick (B) "Hoa Kem Lá Xanh – Mai & Văn" — GHÉP từ file HTML chủ app gửi 18/11/2026
(youngbooth_wedding_frame_mai_van.html, bản lưu: flows/wedding/src/mai-van-goc.html).

Không vẽ lại: chụp CHÍNH file HTML của chủ app ở 1200×1800 (Chrome headless) — hoa, lá, nét tim, ruy băng, đường kẻ, chữ
YOUNGBOOTH đúng như bản gốc. Chỉ đổi:
  - ẩn tên / ngày / QR mẫu (app vẽ chữ CHUNG của luồng Wedding + QR thật ở đúng chỗ đó);
  - ô ảnh mẫu 1.93:1 → giữ nguyên chiều cao + vị trí, thu bề ngang còn 858 px cho ĐÚNG 3:2 (viền vàng vẫn do CSS gốc vẽ).
  - hoa đè lên góc ảnh giữ nguyên: chụp 2 lần (lòng ô đen / trắng) rồi tính độ trong suốt từng điểm ảnh.
Cách chụp: xem scripts/make-frame-wd-ghep-mai-van.js (sinh mv-k.png / mv-w.png) → script này ghép thành overlay.
Chạy: node scripts/make-frame-wd-ghep-mai-van.js && python scripts/make-frame-wd-ghep-mai-van.py <thư mục chụp>
"""
import json
import os
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from frame_ghep import save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
ID, FILE = 'WD-B-mai-van', 'mai-van'
GREEN = '#173b2b'
FONT = '"Noto Serif", Georgia, serif'   # bản HTML gốc dùng Georgia, nhưng Georgia thiếu dấu chồng tiếng Việt (ề, ằ → tách dấu) → Noto Serif (có bộ tiếng Việt, dáng gần nhất)


def build(shots):
    k = np.asarray(Image.open(os.path.join(shots, 'mv-k.png')).convert('RGB')).astype(np.float32)
    w = np.asarray(Image.open(os.path.join(shots, 'mv-w.png')).convert('RGB')).astype(np.float32)
    alpha = np.clip(1 - (w - k).mean(2) / 255.0, 0, 1)          # lòng ô: 0 · hoa đè lên ô: giữ đúng độ phủ
    rgb = np.where(alpha[..., None] > 1e-3, k / np.maximum(alpha[..., None], 1e-3), 0).clip(0, 255)
    out = Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), 'RGBA')
    out.save(os.path.join(DIR, FILE + '.png'), optimize=True)
    # ô ảnh = lòng trong viền vàng 2px của .photo (171, 137, 858×572)
    slots = [dict(x=174, y=140, w=852, h=568, radius=0), dict(x=174, y=745, w=852, h=568, radius=0)]
    entry = {
        'id': ID, 'name': 'Hoa Kem Lá Xanh – Mai & Văn', 'mode': 'B', 'photos': 2,
        'canvas': {'w': 1200, 'h': 1800}, 'slots': slots, 'paper': '4x6', 'noRotate': False,
        'background': '#fffefa', 'overlay': FILE + '.png', 'thumb': FILE + '-thumb.png',
        'qr': {'size': 106, 'label': False, 'at': [{'x': 42, 'y': 1632}]},     # đúng ô .qr của bản gốc (38, 1628, 114)
        'brand': {'off': True},                                              # hoạ tiết gốc đã có chữ YOUNGBOOTH góc phải
        'texts': [
            {'id': 'names', 'label': 'Tên cô dâu & chú rể', 'value': 'Mai & Văn', 'x': 600, 'y': 1442, 'size': 100,
             'ff': FONT, 'weight': '400', 'color': GREEN, 'align': 'center', 'ls': 2, 'fit': 1000},
            {'id': 'date', 'label': 'Ngày cưới', 'value': '19/09/2026', 'dateFmt': 'dd/mm/yyyy', 'x': 600, 'y': 1585, 'size': 50,
             'ff': FONT, 'weight': '400', 'color': GREEN, 'align': 'center', 'ls': 4, 'fit': 600},
        ],
    }
    save_entry(os.path.join(DIR, 'frames.json'), entry)
    return entry


if __name__ == '__main__':
    print(json.dumps(build(sys.argv[1]), ensure_ascii=False))
