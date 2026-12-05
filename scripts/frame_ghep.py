# -*- coding: utf-8 -*-
"""Bộ công cụ GHÉP KHUNG từ ảnh mẫu của chủ app (28/11/2026) — chỉ CẮT / GHÉP pixel gốc, không vẽ lại chi tiết.

Quy tắc (memory frame-rule-use-owner-art-as-is):
  - Hoạ tiết, hoa lá, viền, chữ trang trí = pixel của ảnh mẫu.
  - Cho phép: thu/phóng ĐỀU cả ảnh; nối dài viền bằng cách NHÂN ĐÔI một đoạn có sẵn (để ô ảnh thành đúng 3:2);
    xoá chữ tên / ngày / QR mẫu bằng màu nền xung quanh (app tự vẽ chữ chung của luồng Wedding + QR thật);
    đục ô ảnh trong suốt.
"""
import json
import os
import numpy as np
from PIL import Image

PRINT_RATIO = 1.5


def load(path):
    return Image.open(path).convert('RGBA')


def erase(im, boxes, color=None):
    """Xoá vùng (x0, y0, x1, y1) bằng màu nền (mặc định: màu trung vị ở viền ngoài của vùng)."""
    a = np.asarray(im).copy()
    for x0, y0, x1, y1 in boxes:
        if color is None:
            ring = np.concatenate([a[y0 - 2:y0, x0:x1].reshape(-1, 4), a[y1:y1 + 2, x0:x1].reshape(-1, 4),
                                   a[y0:y1, x0 - 2:x0].reshape(-1, 4), a[y0:y1, x1:x1 + 2].reshape(-1, 4)])
            c = np.median(ring, 0).astype(np.uint8)
        else:
            c = np.array(color, dtype=np.uint8)
        a[y0:y1, x0:x1] = c
    return Image.fromarray(a, 'RGBA')


def inpaint(a, mask, known=None):
    """Lấp vùng `mask` (chữ cần xoá) bằng màu nền xung quanh — tích chập chuẩn hoá từ gần ra xa.
    a: mảng HxWx(3|4) · known: điểm được phép lấy màu (mặc định: mọi điểm ngoài mask). Không đụng điểm ngoài mask."""
    from scipy import ndimage as ndi
    out = a.astype(np.float32).copy()
    kn = (~mask if known is None else (known & ~mask)).astype(np.float32)
    for sig in (1.5, 3, 6, 12, 24, 48):
        w = ndi.gaussian_filter(kn, sig)
        for c in range(out.shape[2]):
            v = ndi.gaussian_filter(out[..., c] * kn, sig) / np.maximum(w, 1e-6)
            out[..., c] = np.where(mask & (w > 1e-3), v, out[..., c])
        kn = np.maximum(kn, (w > 0.2).astype(np.float32) * mask)
    return out


def stretch_rows(im, inserts):
    """Nối dài theo chiều dọc: inserts = [(y_chèn, số_hàng)] — chèn bản sao của `số_hàng` hàng NGAY TRÊN y_chèn
    (đoạn thân viền có sẵn) vào vị trí y_chèn. Trả về (ảnh mới, hàm đổi toạ độ y gốc → y mới)."""
    a = np.asarray(im)
    parts, last = [], 0
    for y, n in sorted(inserts):
        parts += [a[last:y], a[y - n:y]]
        last = y
    parts.append(a[last:])
    out = Image.fromarray(np.concatenate(parts, 0), 'RGBA')
    ins = sorted(inserts)
    return out, (lambda yy: yy + sum(n for y, n in ins if yy >= y))


def stretch_cols(im, inserts):
    a = np.asarray(im)
    parts, last = [], 0
    for x, n in sorted(inserts):
        parts += [a[:, last:x], a[:, x - n:x]]
        last = x
    parts.append(a[:, last:])
    out = Image.fromarray(np.concatenate(parts, 1), 'RGBA')
    ins = sorted(inserts)
    return out, (lambda xx: xx + sum(n for x, n in ins if xx >= x))


def place(im, canvas=(1200, 1800), bg=(255, 255, 255, 255), scale=None, anchor='center'):
    """Thu/phóng đều cho vừa canvas (giữ tỉ lệ), đặt giữa. Trả về (canvas, s, ox, oy)."""
    W, H = canvas
    s = scale or min(W / im.width, H / im.height)
    w, h = round(im.width * s), round(im.height * s)
    small = im.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')
    out = Image.new('RGBA', canvas, bg)
    ox = (W - w) // 2 if anchor == 'center' else 0
    oy = (H - h) // 2
    out.alpha_composite(small, (ox, oy))
    return out, s, ox, oy


def slot32(x, y, w, h):
    """Ô 3:2 lớn nhất nằm GIỮA vùng (x, y, w, h) — làm tròn px, đúng tỉ lệ 1.5."""
    sw = min(w, h * PRINT_RATIO)
    sw = int(sw) // 3 * 3
    sh = sw * 2 // 3
    return dict(x=round(x + (w - sw) / 2), y=round(y + (h - sh) / 2), w=sw, h=sh)


def punch(im, slots, radius=0):
    """Đục ô ảnh trong suốt."""
    from PIL import ImageDraw
    mask = Image.new('L', im.size, 255)
    d = ImageDraw.Draw(mask)
    for s in slots:
        r = s.get('radius', radius)
        d.rounded_rectangle([s['x'], s['y'], s['x'] + s['w'] - 1, s['y'] + s['h'] - 1], radius=r, fill=0)
    out = im.copy()
    a = np.minimum(np.asarray(out.getchannel('A')), np.asarray(mask))
    out.putalpha(Image.fromarray(a.astype(np.uint8)))
    return out


def save_entry(frames_json, entry, before=None):
    """Ghi/thay mục khung trong frames.json (giữ định dạng 2 dấu cách). before = id khung đứng sau (khi thêm mới)."""
    raw = open(frames_json, encoding='utf-8').read()
    arr = json.loads(raw)
    i = next((k for k, f in enumerate(arr) if f['id'] == entry['id']), None)
    if i is not None:
        arr[i] = entry
    else:
        j = next((k for k, f in enumerate(arr) if f['id'] == before), len(arr))
        arr.insert(j, entry)
    open(frames_json, 'w', encoding='utf-8').write(json.dumps(arr, ensure_ascii=False, indent=2) + ('\n' if raw.endswith('\n') else ''))
