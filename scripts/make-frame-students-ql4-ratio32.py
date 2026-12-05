# Ô ảnh ĐÚNG 3:2 cho mọi khung "THPT Quỳnh Lưu 4" của luồng Students (chủ app 15/11/2026: ảnh chụp 3:2 ngang bị cắt
# mất khi ô dài ~2:1 hoặc gần vuông). Chạy SAU các script dựng khung (make-frame-students-ql4*.py) — sửa tại chỗ PNG +
# frames.json trong C:\YoungBooth-Frames\flows\students:
#   mỗi ô lệch 3:2 → ô mới 3:2 LỚN NHẤT nằm giữa ô cũ (ô dẹt: hẹp bề ngang; ô cao/vuông: thấp bớt);
#   phần ô cũ còn thừa (đang trong suốt) → tô màu nền khung ngay quanh ô + viền mảnh màu viền khung; hình trang trí
#   đè lên ô (sách, hoa…) giữ nguyên. Ô đã đúng 3:2 (lệch < 2%) bỏ qua → chạy lại nhiều lần không sao.
# Chạy:  py scripts/make-frame-students-ql4-ratio32.py [--preview]
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = r'C:\YoungBooth-Frames\flows\students'
R = 1.5
KEEP_WIDE = set()   # quy tắc 15/11/2026: mọi ô phải đúng 3:2 (in trọn khung nét đứt) — không còn ngoại lệ


def fit32(s):
    x, y, w, h = s['x'], s['y'], s['w'], s['h']
    if w / h > R: nw, nh = int(round(h * R)), h
    else: nw, nh = w, int(round(w / R))
    return dict(s, x=x + (w - nw) // 2, y=y + (h - nh) // 2, w=nw, h=nh)


def ring_colors(rgba, s):
    """Màu nền (sáng) + màu viền (đậm, có màu) của khung ngay quanh ô cũ."""
    a = np.asarray(rgba).astype(int)
    H, W = a.shape[:2]
    m = np.zeros((H, W), bool)
    x0, y0, x1, y1 = s['x'], s['y'], s['x'] + s['w'], s['y'] + s['h']
    m[max(y0 - 14, 0):min(y1 + 14, H), max(x0 - 14, 0):min(x1 + 14, W)] = True
    m[y0:y1, x0:x1] = False
    px = a[m & (a[..., 3] > 250)][:, :3]
    if not len(px): return (250, 252, 255), (40, 80, 180)
    v = px.mean(1); sat = px.max(1) - px.min(1)
    bright = px[v > 200]
    fill = tuple(int(c) for c in np.median(bright, 0)) if len(bright) else (250, 252, 255)
    strong = px[(sat > 60) & (v < 200)]
    line = tuple(int(c) for c in np.median(strong, 0)) if len(strong) > 30 else (40, 80, 180)
    return fill, line


def is_bad(s): return abs(s['w'] / s['h'] - R) / R > 0.02


def fix_overlay(p, thumb, slots, preview_id=None):
    """Sửa PNG khung p tại chỗ cho mọi ô lệch 3:2; trả danh sách ô mới."""
    if True:
        im = Image.open(p).convert('RGBA')
        CW, CH = im.size
        new_slots = []
        for s in slots:
            if abs(s['w'] / s['h'] - R) / R <= 0.02: new_slots.append(s); continue
            n = fit32(s)
            fill, line = ring_colors(im, s)
            rad = max(8, n.get('radius', 16))
            a = np.asarray(im).copy()
            old = np.zeros((CH, CW), bool); old[s['y']:s['y'] + s['h'], s['x']:s['x'] + s['w']] = True
            newm = Image.new('L', (CW, CH), 0); ImageDraw.Draw(newm).rounded_rectangle(
                [n['x'], n['y'], n['x'] + n['w'] - 1, n['y'] + n['h'] - 1], radius=rad, fill=255)
            newm = np.asarray(newm) > 127
            clear = old & (a[..., 3] < 250) & ~newm          # phần ô cũ thừa, đang trong suốt (không đụng hình trang trí)
            a[clear, :3] = fill; a[clear, 3] = 255
            orig_hole = np.asarray(Image.open(p).convert('RGBA'))[..., 3] < 250   # ô cũ (trong suốt) trên file gốc
            bw = max(3, round(min(CW, CH) / 300))
            ring = Image.new('L', (CW, CH), 0)
            ImageDraw.Draw(ring).rounded_rectangle([n['x'] - bw, n['y'] - bw, n['x'] + n['w'] - 1 + bw, n['y'] + n['h'] - 1 + bw],
                                                   radius=rad + bw, outline=255, width=bw)
            ring = (np.asarray(ring) > 127) & ndi.binary_dilation(orig_hole, iterations=1)   # viền chỉ ở phần ô cũ — không đè hình trang trí
            a[ring, :3] = line; a[ring, 3] = 255
            a[newm & orig_hole, 3] = 0   # ruột ô mới trong suốt (giữ hình đè)
            im = Image.fromarray(a, 'RGBA')
            new_slots.append(dict(n, radius=rad))
        im.save(p, optimize=True)
        th = Image.new('RGBA', im.size, (214, 205, 225, 255)); th.alpha_composite(im)
        if thumb:
            tw = 300 if im.width > im.height else 200
            th.convert('RGB').resize((tw, round(tw * im.height / im.width)), Image.LANCZOS).save(thumb, optimize=True)
        if preview_id and '--preview' in sys.argv:
            th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', 'ratio32-' + preview_id + '.png'), optimize=True)
        return new_slots


def run_flow(flow, only_group=None):
    """Khung riêng của 1 luồng: C:\\YoungBooth-Frames\\flows\\<flow>\\frames.json. Khung không có PNG (khung tạm vẽ bằng
    nền màu) → chỉ dời ô về 3:2 ở giữa ô cũ."""
    d = os.path.join(os.path.dirname(DIR), flow)
    fj = os.path.join(d, 'frames.json')
    arr = json.load(open(fj, encoding='utf-8'))
    for f in arr:
        if only_group and f.get('group') != only_group: continue
        if f['id'] in KEEP_WIDE: continue   # chủ app 15/11/2026: khung 51 năm giữ cửa sổ rộng, ảnh lấp kín (chấp nhận cắt trên/dưới)
        if not f.get('slots') or not any(is_bad(s) for s in f['slots']): continue
        if f.get('overlay'):
            f['slots'] = fix_overlay(os.path.join(d, f['overlay']), os.path.join(d, f['thumb']) if f.get('thumb') else None, f['slots'], f['id'])
        else:
            f['slots'] = [fit32(s) if is_bad(s) else s for s in f['slots']]
        print(flow, f['id'], [round(s['w'] / s['h'], 3) for s in f['slots']])
    json.dump(arr, open(fj, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def run_normal():
    """Khung riêng của luồng Normal (CUSTOM_FRAMES trong renderer/config.js, PNG ở C:\\YoungBooth-Frames\\std)."""
    import re
    cfgp = os.path.join(HERE, '..', 'renderer', 'config.js')
    src = open(cfgp, encoding='utf-8').read()
    block = src[src.index('const CUSTOM_FRAMES'):src.index('const FRAME_ALIASES')]
    new_block = block
    for m in re.finditer(r"\{ id: '([^']+)'[\s\S]*?slots: (\[[\s\S]*?\]),\s*\n\s*logo[\s\S]*?overlay: 'file:///([^']+)', thumb: 'file:///([^']+)'", block):
        fid, slots_txt, ov, th = m.group(1), m.group(2), m.group(3), m.group(4)
        slots = json.loads(re.sub(r'(\w+):', r'"\1":', slots_txt.replace("'", '"')).replace(',\n      ]', ']').replace(', ]', ']').replace(',]', ']'))
        if not any(is_bad(s) for s in slots): continue
        new = fix_overlay(ov, th, slots, fid)
        items = ['{ ' + ', '.join(f'{k}: {s[k]}' for k in ('x', 'y', 'w', 'h', 'radius') if k in s) + ' }' for s in new]
        txt = '[' + ', '.join(items) + ']' if len(items) <= 2 else '[\n        ' + ',\n        '.join(
            ', '.join(items[i:i + 2]) for i in range(0, len(items), 2)) + ',\n      ]'
        new_block = new_block.replace(m.group(0), m.group(0).replace(slots_txt, txt, 1))
        print('normal', fid, [round(s['w'] / s['h'], 3) for s in new])
    open(cfgp, 'w', encoding='utf-8').write(src.replace(block, new_block))


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')] or ['students']
    for a in args:
        if a == 'normal': run_normal()
        elif a == 'students': run_flow('students', 'THPT Quỳnh Lưu 4')
        else: run_flow(a)
