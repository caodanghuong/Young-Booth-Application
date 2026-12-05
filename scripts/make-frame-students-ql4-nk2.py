# 2 khung Nhật Ký luồng Students "THPT Quỳnh Lưu 4" kiểu sticker / sổ tay (chủ app gửi 15/11/2026):
#   grid — nền ô li, ruy băng "THPT QUỲNH LƯU 4" + "2026"      (scripts/frame-src/students-ql4-nk-grid.png)
#   sky  — nền trời màu nước, băng "Trường THPT Quỳnh Lưu 4"   (scripts/frame-src/students-ql4-nk-sky.png)
# Thiết kế 1 dải ~830×1894, 4 ô ~606×330–380 (dẹt) → dải in 600×1800 (2 dải / tờ, cắt ở x=600):
#   1) cắt bớt viền trắng 2 bên (SIDE), 2) chèn hàng vào GIỮA mỗi ô — đúng bội nhịp nét đứt (+ nhịp ô li) nên viền
#   và nền liền mạch; chọn hàng chèn ở chỗ 2 bên ô không có hình trang trí, 3) co về 600×1800, đục ruột ô trong suốt
#   (hình trang trí đè lên viền ô — mũ, cúp, sách — vẫn giữ). Ghi PNG + frames.json (nhóm "THPT Quỳnh Lưu 4").
# Chạy:  py scripts/make-frame-students-ql4-nk2.py [grid|sky] [--preview]
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = r'C:\YoungBooth-Frames\flows\students'
GROUP = 'THPT Quỳnh Lưu 4'
SW, SH = 600, 1800
SIDE = 34            # px cắt mỗi bên (ảnh nguồn): bỏ viền trắng bo góc ngoài
RADIUS = 40          # bo góc ruột ô (ảnh nguồn)
GRID_P = 47          # nhịp ô li nền khung "grid" (đo bằng tự tương quan)
CFG = {
    'grid': dict(src='students-ql4-nk-grid.png', fid='students-ql4-nk-grid', name='THPT Quỳnh Lưu 4 – Ô li',
                 preview='khung-38-students-ql4-nk-grid.png', grid=True),
    'sky': dict(src='students-ql4-nk-sky.png', fid='students-ql4-nk-sky', name='THPT Quỳnh Lưu 4 – Bầu trời',
                preview='khung-39-students-ql4-nk-sky.png', grid=False),
    'pink': dict(src='students-ql4-nk-pink.png', fid='students-ql4-nk-pink', name='THPT Quỳnh Lưu 4 – Hồng',
                 preview='khung-40-students-ql4-nk-pink.png', grid=False),
    'blue': dict(src='students-ql4-nk-blue.png', fid='students-ql4-nk-blue', name='THPT Quỳnh Lưu 4 – Xanh ngọc',
                 preview='khung-41-students-ql4-nk-blue.png', grid=False, erase=True),
    'black': dict(src='students-ql4-nk-black.png', fid='students-ql4-nk-black', name='THPT Quỳnh Lưu 4 – Đen',
                  preview='khung-42-students-ql4-nk-black.png', grid=False,
                  edge=24, rep=60, erase=True),   # viền trắng răng cưa nhịp 60px (ảnh nguồn) → đoạn chèn đúng bội 60
}


def period(sig, lo, hi):
    s = sig.astype(float) - sig.mean()
    ac = np.correlate(s, s, 'full')[len(s) - 1:]
    return int(np.argmax(ac[lo:hi]) + lo)


def find_slots(a):
    H, W = a.shape[:2]
    c = a[H * 3 // 4 - 200, W // 2]
    near = np.abs(a - c).sum(2) < 14
    m = ndi.binary_erosion(near, iterations=7)
    lab, n = ndi.label(m)
    sz = ndi.sum(m, lab, range(1, n + 1))
    slots = []
    for i in np.argsort(sz)[::-1][:4]:
        sl = ndi.find_objects(lab)[i]
        slots.append((sl[1].start - 7, sl[0].start - 7, sl[1].stop + 7, sl[0].stop + 7))
    return sorted(slots, key=lambda s: s[1]), c


def main_one(key, preview):
    C = CFG[key]
    a = np.asarray(Image.open(os.path.join(HERE, 'frame-src', C['src'])).convert('RGB')).astype(np.int16)
    slots, inner = find_slots(a)
    H, W = a.shape[:2]
    navy = (a[..., 2] > 110) & (a[..., 0] < 60) & (a[..., 1] < 110)
    x0 = slots[0][0]
    pd = period(navy[slots[0][1] + 40:slots[0][3] - 40, x0 - 12:x0 + 4].any(1), 20, 70)   # nhịp nét đứt
    step = pd
    if C['grid']:   # nhịp ô li (hàng ngang của lưới) — lấy ở dải mép phải ngoài ô
        g = (a[:, slots[0][2] + 30:W - 40].astype(float).mean(2)).mean(1)
        pg = period(-g[slots[1][1]:slots[2][3]], 25, 90)
        step = pd * pg // math.gcd(pd, pg)
        if step > 140: step = pd
        print(key, 'net dut', pd, 'o li', pg, '-> buoc', step)
    else:
        print(key, 'net dut', pd)
    Wc = W - 2 * SIDE
    k = SW / Wc
    need = SH / k - H                        # hàng cần thêm (ảnh nguồn)
    n = max(step, int(round(need / 4 / step)) * step)
    # mặt nạ ô (để dời theo khi chèn hàng)
    mask = Image.new('L', (W, H), 0); dm = ImageDraw.Draw(mask)
    for s in slots: dm.rounded_rectangle(s, radius=RADIUS, fill=255)
    mk = np.asarray(mask)
    out, mo = a, mk
    target = need / 4
    carry = 0.0
    for s in sorted(slots, key=lambda s: -s[1]):   # chèn từ dưới lên → toạ độ ô trên không đổi
        sx0, sy0, sx1, sy1 = s
        # Đoạn chèn = chép lại hàng [y-n, y). Nét đứt vẽ tay (dài ngắn không đều) → 2 đầu đoạn phải rơi vào KHE giữa 2 nét
        # ở cả 2 cạnh ô; n gần mức cần, gần bội nhịp ô li (khung ô li); 2 bên ngoài ô ít chi tiết (không cắt đôi cúp / sách).
        nv = navy[:out.shape[0]] if navy.shape[0] == out.shape[0] else ((out[..., 2] > 110) & (out[..., 0] < 60) & (out[..., 1] < 110))
        edge = nv[:, sx0 - 16:sx0 + 8].any(1) | nv[:, sx1 - 8:sx1 + 16].any(1)
        gap = ~(edge | np.roll(edge, 1) | np.roll(edge, -1) | np.roll(edge, 2) | np.roll(edge, -2))
        outer = np.concatenate([out[:, SIDE:sx0 - 16], out[:, sx1 + 16:W - SIDE]], axis=1).astype(float)
        # hàng có hình trang trí (màu đậm: vàng, navy, đen, đỏ…) ở 2 bên ô — ô li / màu nước nhạt không tính
        def deco_of(o):   # xét TỪNG bên (ghép 2 bên rồi lọc → chỗ ghép thành "đường kẻ" dài cả dải)
            lum = o.mean(-1); sat = o.max(-1) - o.min(-1)
            return (np.abs(lum - ndi.median_filter(lum, size=(41, 9))) > 45) | (sat - ndi.median_filter(sat, size=(41, 9)) > 60)
        ep = C.get('edge', 0)   # bỏ qua mép viền ngoài (vd viền răng cưa khung đen) khi dò trang trí
        deco_px = np.concatenate([deco_of(out[:, SIDE + ep:sx0 - 16].astype(float)),
                                  deco_of(out[:, sx1 + 16:W - SIDE - ep].astype(float))], axis=1)
        # từng hình trang trí: hình NHỎ (sao, chấm) nằm trọn trong đoạn chèn thì được nhân thêm (trông tự nhiên);
        # hình LỚN (cúp, sách, mây, thẻ…) không được nhân; 2 đầu đoạn không được cắt ngang hình nào
        dl, nd = ndi.label(ndi.binary_dilation(deco_px, iterations=3))
        cut_row = np.zeros(out.shape[0], bool); big_row = np.zeros(out.shape[0], bool); small = []
        areas = ndi.sum(deco_px, dl, range(1, nd + 1)) if nd else []
        for j, sl in enumerate(ndi.find_objects(dl)):
            r0, r1 = sl[0].start - 2, sl[0].stop + 2
            if areas[j] < 120: continue           # nét đứt / chấm nhỏ: cắt qua không ai thấy
            hgt = sl[0].stop - sl[0].start
            if C.get('erase') and areas[j] < 700 and hgt <= 55:   # sao nhỏ: được cắt qua — sẽ xoá hẳn nếu bị cắt
                small.append((sl[0].start, sl[0].stop)); continue
            cut_row[max(r0, 0):r1] = True
            if (sl[0].stop - sl[0].start) > 55 or (sl[1].stop - sl[1].start) > 70: big_row[max(r0, 0):r1] = True
        free = ~cut_row; gap &= free
        busy = big_row.astype(float) * 1e6; cb = np.concatenate([[0], np.cumsum(busy)])
        cd = np.concatenate([[0], np.cumsum(deco_px.sum(1))])   # lượng trang trí theo hàng (ít → ít phải xoá)
        best, pick = None, None
        want = target + carry                  # ô trước chèn thiếu → ô này bù
        lo, hi = 24, int(min(want * 1.6, target * 1.35))
        for need_gap in (True, False):
            for y in range(sy0 + 40 + lo, sy1 - 40):
                if not free[y] or (need_gap and not gap[y]): continue
                for nn_ in range(lo, min(hi, y - sy0 - 40) + 1):
                    if not free[y - nn_] or (need_gap and not gap[y - nn_]): continue
                    if not C.get('erase') and cb[y] - cb[y - nn_] > 0: continue   # có hình lớn trong đoạn → bỏ
                    pen = abs(nn_ - want) * 4 + (cd[y] - cd[y - nn_]) / 400 * (1 if C.get('erase') else 0)
                    if C.get('rep'): pen += min(nn_ % C['rep'], C['rep'] - nn_ % C['rep']) * 60
                    elif C['grid']: pen += min(nn_ % GRID_P, GRID_P - nn_ % GRID_P) * 6
                    if best is None or pen < best: best, pick = pen, (y, nn_)
            if pick: break
        if pick is None: pick = ((sy0 + sy1) // 2, 0)
        by, n = pick
        carry = want - n
        print('   o y%d: chen %d tai y=%d' % (sy0, n, by))
        if C.get('erase') and n:   # sao nhỏ nằm vắt qua 2 đầu đoạn → xoá hẳn (thay bằng nền) trước khi chép
            for edge_y in (by, by - n):
                for (r0, r1) in small:
                    if r0 - 2 <= edge_y < r1 + 2:
                        for c0, c1 in ((SIDE + ep, sx0 - 16), (sx1 + 16, W - SIDE - ep)):
                            ya, yb = max(r0 - 50, 0), r1 + 50
                            ctx = out[ya:yb, c0:c1].astype(float)
                            bgc = np.stack([ndi.median_filter(ctx[..., ch], size=(61, 21)) for ch in range(3)], -1)
                            dm = np.zeros(ctx.shape[:2], bool); dm[r0 - ya - 4:r1 - ya + 4] = True
                            dm &= ndi.binary_dilation(deco_of(ctx), iterations=4)
                            seg = out[ya:yb, c0:c1].copy(); seg[dm] = bgc[dm].astype(seg.dtype); out[ya:yb, c0:c1] = seg
        blk = out[by - n:by].copy()
        if C.get('erase') and n:   # khung trang trí dày: xoá hình trang trí trong phần CHÉP THÊM, thay bằng nền
            for c0, c1 in ((SIDE + ep, sx0 - 16), (sx1 + 16, W - SIDE - ep)):
                ctx = out[max(by - n - 60, 0):by + 60, c0:c1].astype(float)
                bgc = np.stack([ndi.median_filter(ctx[..., ch], size=(81, 21)) for ch in range(3)], -1)
                off = (by - n) - max(by - n - 60, 0)
                bgb = bgc[off:off + n]
                dm = ndi.binary_dilation(deco_of(blk[:, c0:c1].astype(float)), iterations=4)
                seg = blk[:, c0:c1]
                seg[dm] = bgb[dm].astype(seg.dtype)
                blk[:, c0:c1] = seg
        out = np.concatenate([out[:by], blk, out[by:]], axis=0)
        mo = np.concatenate([mo[:by], mo[by - n:by], mo[by:]], axis=0)
        navy = (out[..., 2] > 110) & (out[..., 0] < 60) & (out[..., 1] < 110)
    out = out[:, SIDE:W - SIDE]; mo = mo[:, SIDE:W - SIDE]
    strip = Image.fromarray(out.astype(np.uint8)).resize((SW, SH), Image.LANCZOS)
    msk = np.asarray(Image.fromarray(mo).resize((SW, SH), Image.LANCZOS)) > 127
    sa = np.asarray(strip).astype(np.int16)
    hole = msk & (np.abs(sa - inner).sum(2) < 40)            # chỉ ruột ô — hình trang trí đè lên vẫn giữ
    hole = ndi.binary_opening(hole, iterations=1)
    opaque_in = msk & ~hole                                   # vụn nhỏ trong ô (nhiễu) → trong suốt
    lab, nn = ndi.label(opaque_in)
    if nn:
        sz = ndi.sum(opaque_in, lab, range(1, nn + 1))
        hole |= np.isin(lab, [i + 1 for i, v in enumerate(sz) if v < 250])
    lab, nn = ndi.label(msk)
    slots_out = []
    for sl in ndi.find_objects(lab):
        slots_out.append(dict(x=sl[1].start, y=sl[0].start, w=sl[1].stop - sl[1].start, h=sl[0].stop - sl[0].start, radius=round(RADIUS * k)))
    slots_out.sort(key=lambda s: s['y'])
    sheet = Image.new('RGB', (2 * SW, SH)); sheet.paste(strip, (0, 0)); sheet.paste(strip, (SW, 0))
    al = np.where(hole, 0, 255).astype(np.uint8)
    alpha = Image.new('L', (2 * SW, SH)); alpha.paste(Image.fromarray(al), (0, 0)); alpha.paste(Image.fromarray(al), (SW, 0))
    rgba = sheet.copy(); rgba.putalpha(alpha)
    os.makedirs(OUT_DIR, exist_ok=True)
    rgba.save(os.path.join(OUT_DIR, C['fid'] + '.png'), optimize=True)
    th = Image.new('RGBA', rgba.size, (214, 205, 225, 255)); th.alpha_composite(rgba)
    th.convert('RGB').resize((200, 300), Image.LANCZOS).save(os.path.join(OUT_DIR, C['fid'] + '-thumb.png'), optimize=True)
    if preview:
        th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', C['preview']), optimize=True)
    all_slots = slots_out + [dict(s, x=s['x'] + SW) for s in slots_out]
    frame = dict(id=C['fid'], name=C['name'], group=GROUP, mode='C', textGroup='chung', background='#dcecfa',
                 showBrand=False, texts=[], canvas=dict(w=2 * SW, h=SH), slots=all_slots, qr=False,
                 overlay=C['fid'] + '.png', thumb=C['fid'] + '-thumb.png')
    fj = os.path.join(OUT_DIR, 'frames.json')
    arr = json.load(open(fj, encoding='utf-8')) if os.path.exists(fj) else []
    arr = [f for f in arr if f.get('id') != C['fid']] + [frame]
    json.dump(arr, open(fj, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(key, 'tong chen', out.shape[0] - H, 'px,', json.dumps([dict(s, ratio=round(s['w'] / s['h'], 2)) for s in slots_out]))


if __name__ == '__main__':
    keys = [k for k in sys.argv[1:] if k in CFG] or list(CFG)
    for k in keys: main_one(k, '--preview' in sys.argv)
