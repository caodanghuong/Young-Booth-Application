# -*- coding: utf-8 -*-
"""Wedding · Lover (A, tờ ngang 1800×1200) — THU LỀ quanh ô ảnh cho ảnh to hơn (chủ app 15/12/2026).

Hình học: tờ 3:2 và ô ảnh 3:2 → lề trái/phải = 0.75 × (lề trên + dải dưới). Muốn lề 2 bên nhỏ thì phải
thu lề trên + dải dưới. Chủ app chọn: GIỮ dải tên + ngày, thu mọi lề về mức tối thiểu, cả 8 khung Lover.

Cách làm — chỉ cắt pixel gốc (rule: dùng nguyên hình chủ app, không vẽ lại):
  1) Rút "đường nối" (seam carving) ít chi tiết nhất: đường ngang trong lề trên + dải dưới, đường dọc trong 2 lề bên.
     Đường nối đi vòng qua hoa văn (năng lượng cao) và KHÔNG đi qua ô chữ tên / ngày / chữ thương hiệu,
     không chạm mép ô ảnh → hoa văn giữ nguyên pixel, chỉ nền giữa các hoa văn hẹp lại.
  2) Số cột rút = 1.5 × số hàng rút → tờ vẫn đúng 3:2; phóng lại 1800×1200 → ô ảnh to lên.
  3) Ô ảnh tính lại: 3:2 nhỏ nhất phủ kín lòng ô (giữ rule ảnh đủ khung, không cắt).
Gốc của mỗi khung (ảnh + mục frames.json trước khi thu) lưu ở src/lover-fit-base/ ở lần chạy đầu;
các lần sau luôn thu từ gốc đó → chạy lại bao nhiêu lần cũng ra cùng kết quả.
Nếu chạy lại script dựng khung (make-frame-wd-lover-*.py) thì xoá gốc tương ứng trong src/lover-fit-base/ rồi chạy lại script này.

Chạy: python -I scripts/tighten-wd-lover.py [--preview THƯ_MỤC (chạy thử, không ghi khung thật)] [id ...]
"""
import json
import os
import shutil
import subprocess
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_ghep import save_entry

DIR = r'C:\YoungBooth-Frames\flows\wedding'
BASE = os.path.join(DIR, 'src', 'lover-fit-base')
FJ = os.path.join(DIR, 'frames.json')
W, H = 1800, 1200

# Lề tối thiểu (px, trên ảnh trước khi phóng lại) — top: lề trên · bot: dải dưới (đủ chỗ tên + ngày) · cap: năng lượng
# trung bình tối đa của 1 đường nối (vượt → dừng, tránh xén vào hoa văn).
FRAMES = {
    'WD-A-lover-nha-nhu':   dict(top=96, bot=150),    # tên 1 / tên 2 ở 2 góc trên → giữ chỗ cho chữ viết tay
    'WD-A-lover-no-do-tim': dict(top=40, bot=135),
    'WD-A-lover-la-xanh':   dict(top=22, bot=125),
    'WD-A-lover-no-tem':    dict(top=40, bot=140),
    'WD-A-lover-do-do':     dict(top=20, bot=130),
    'WD-A-lover-save-date': dict(top=22, bot=125),
    'WD-A-blue-stars':      dict(top=60, bot=125, out='blue-stars-wd.png'),   # ảnh khung Normal dùng chung → ghi file riêng
    'WD-A-blue-roses':      dict(top=60, bot=125, out='blue-roses-wd.png'),
}
CAP = 22.0
EDGE = 0           # (24 = chừa 2 mm sát mép tờ) không rút đường nối ở đây (viền ngoài khỏi sát mép giấy / bị máy in xén)


def overlay_path(ov):
    return ov.replace('file:///', '').replace('/', '\\') if ov.startswith('file:') else os.path.join(DIR, ov)


def energy(a):
    f = a.astype(np.float32)
    rgb = f[..., :3] * (f[..., 3:4] / 255)
    e = np.zeros(a.shape[:2], np.float32)
    for c in range(3):
        e += np.abs(ndi.sobel(rgb[..., c], 0)) + np.abs(ndi.sobel(rgb[..., c], 1))
    e += 4 * (np.abs(ndi.sobel(f[..., 3], 0)) + np.abs(ndi.sobel(f[..., 3], 1)))
    return ndi.maximum_filter(e, 3) / 3          # hoa văn "phình" 1 px → đường nối không cắt sát nét


def seam(e):
    """Đường nối dọc ít năng lượng nhất trên e (h×w): trả về x theo từng hàng và tổng năng lượng."""
    h, w = e.shape
    M = e.copy()
    back = np.zeros((h, w), np.int8)
    for y in range(1, h):
        p = M[y - 1]
        l = np.r_[np.inf, p[:-1]]
        r = np.r_[p[1:], np.inf]
        st = np.stack([l, p, r])
        k = st.argmin(0)
        M[y] += st[k, np.arange(w)]
        back[y] = k - 1
    xs = np.empty(h, int)
    xs[-1] = int(M[-1].argmin())
    for y in range(h - 1, 0, -1):
        xs[y - 1] = xs[y] + back[y, xs[y]]
    return xs, float(M[-1, xs[-1]])


def remove(arr, xs, x0):
    """Bỏ 1 pixel mỗi hàng tại x0 + xs[y] (mảng h×w×…)."""
    h, w = arr.shape[:2]
    keep = np.ones((h, w), bool)
    keep[np.arange(h), x0 + xs] = False
    return arr[keep].reshape((h, w - 1) + arr.shape[2:])


def carve_cols(a, maps, guard, x0, x1, n):
    """Rút n đường dọc nằm trong cột [x0, x1) (x1 giảm dần theo mỗi lần rút). guard: điểm cấm (h×w bool)."""
    costs = []
    for _ in range(n):
        e = energy(a[:, max(0, x0 - 2):x1 + 2])[:, (x0 - max(0, x0 - 2)):(x0 - max(0, x0 - 2)) + (x1 - x0)]
        e = e + guard[:, x0:x1] * 1e6
        xs, c = seam(e)
        costs.append(c / a.shape[0])
        a = remove(a, xs, x0)
        maps = [remove(m, xs, x0) for m in maps]
        guard = remove(guard, xs, x0)
        x1 -= 1
    return a, maps, guard, costs


def T(arr):
    return np.ascontiguousarray(np.swapaxes(arr, 0, 1))


def text_boxes(entry):
    out = []
    for t in entry.get('texts', []):
        s = t.get('size', 30)
        wd = t.get('fit') or s * 0.6 * len(str(t.get('value', '')))
        al = t.get('align', 'left')
        x0 = t['x'] - (wd if al == 'right' else wd / 2 if al == 'center' else 0)
        out.append((x0 - 10, t['y'] - s * 1.0 - 6, x0 + wd + 10, t['y'] + s * 0.35 + 6))
    b = entry.get('brand')
    if b:
        bs = b.get('size', 15)                           # x = mép PHẢI chữ "YOUNG BOOTH" (drawCornerBrand), y = chân chữ
        out.append((b['x'] - bs * 9 - 6, b['y'] - bs * 1.1, b['x'] + 6, b['y'] + 4))
    return out


def tighten(entry, cfg, log):
    a = np.asarray(Image.open(overlay_path(entry['overlay'])).convert('RGBA')).copy()
    assert a.shape[:2] == (H, W), a.shape
    s0 = entry['slots'][0]
    lab, _ = ndi.label(a[..., 3] < 10)               # lòng ô = vùng trong suốt liền khối chứa tâm ô ảnh
    win = np.argwhere(lab == lab[s0['y'] + s0['h'] // 2, s0['x'] + s0['w'] // 2])
    wy0, wx0 = win.min(0)
    wy1, wx1 = win.max(0) + 1
    guard = np.zeros((H, W), bool)
    guard[max(0, wy0 - 8):wy1 + 8, max(0, wx0 - 8):wx1 + 8] = True       # mép ô ảnh + viền sát ô
    for x0, y0, x1, y1 in text_boxes(entry):
        guard[max(0, int(y0)):int(np.ceil(y1)), max(0, int(x0)):int(np.ceil(x1))] = True
    my, mx = np.mgrid[0:H, 0:W]

    # 1) hàng: lề trên rồi dải dưới — đường nối "dọc" trên ảnh xoay
    at, gt, mt = T(a), T(guard), [T(my), T(mx)]
    want_top = max(0, wy0 - cfg['top'])
    want_bot = max(0, (H - wy1) - cfg['bot'])
    at, mt, gt, ct = carve_cols(at, mt, gt, EDGE, wy0 - 8, want_top)
    yb = wy1 + 8 - want_top
    at, mt, gt, cb = carve_cols(at, mt, gt, yb, at.shape[1] - EDGE, want_bot)
    # bỏ các đường nối đắt (xén hoa văn): chỉ giữ số đường có giá ≤ CAP — làm lại từ đầu với số đã chặn
    nt = next((i for i, c in enumerate(ct) if c > CAP), len(ct))
    nb = next((i for i, c in enumerate(cb) if c > CAP), len(cb))
    if (nt, nb) != (want_top, want_bot):
        at, gt, mt = T(a), T(guard), [T(my), T(mx)]
        at, mt, gt, ct = carve_cols(at, mt, gt, EDGE, wy0 - 8, nt)
        at, mt, gt, cb = carve_cols(at, mt, gt, wy1 + 8 - nt, at.shape[1] - EDGE, nb)
    r = nt + nb
    myH = T(mt[0])                              # bản đồ hàng gốc sau bước 1 (cột chưa đổi)
    a2, g2, (my2, mx2) = T(at), T(gt), [T(m) for m in mt]
    Hn = H - r
    c = W - round(Hn * 1.5)
    cl, cr = c // 2, c - c // 2

    # 2) cột: lề trái, lề phải
    a2, (my2, mx2), g2, cL = carve_cols(a2, [my2, mx2], g2, EDGE, wx0 - 8, cl)
    a2, (my2, mx2), g2, cR = carve_cols(a2, [my2, mx2], g2, wx1 + 8 - cl, a2.shape[1] - EDGE, cr)
    Wn = W - c
    assert a2.shape[:2] == (Hn, Wn), a2.shape

    def new_pt(x, y):
        """Vị trí mới (trước khi phóng) của điểm gốc (x, y): đếm hàng / cột gốc còn lại đứng trước nó."""
        xi = int(np.clip(round(x), 0, W - 1))
        ny = int((myH[:, xi] < y).sum())
        nx = int((mx2[min(Hn - 1, ny)] < x).sum())
        return nx + (x - round(x)), ny

    fx, fy = W / Wn, H / Hn
    im = Image.fromarray(a2, 'RGBA').convert('RGBa').resize((W, H), Image.LANCZOS).convert('RGBA')
    # ô ảnh: lòng ô giữ nguyên kích thước (đường nối không qua ô) → chỉ dời + phóng; ô 3:2 nhỏ nhất phủ kín lòng ô
    nx0, ny0 = wx0 - cl, wy0 - nt
    ww, wh = (wx1 - wx0) * fx, (wy1 - wy0) * fy
    sw = int(np.ceil(max(ww, wh * 1.5) / 3)) * 3
    sh = sw * 2 // 3
    cx, cy = nx0 * fx + ww / 2, ny0 * fy + wh / 2
    slot = dict(entry['slots'][0], x=round(cx - sw / 2), y=round(cy - sh / 2), w=sw, h=sh)
    f = (fx + fy) / 2

    e = json.loads(json.dumps(entry))
    e['slots'] = [slot]
    for t in e.get('texts', []):
        x, y = new_pt(t['x'], t['y'])
        t['x'], t['y'] = round(x * fx), round(y * fy)
        t['size'] = round(t['size'] * f)
        if t.get('fit'):
            t['fit'] = round(t['fit'] * f)
    if e.get('brand'):
        b = e['brand']
        x, y = new_pt(b['x'], b['y'])
        b['x'], b['y'] = round(x * fx), round(y * fy)
    log(f"{entry['id']}: lòng ô {wx0},{wy0}–{wx1},{wy1} · bỏ hàng trên {nt} · dưới {nb} · cột trái {cl} · phải {cr} · phóng ×{f:.3f} · "
        f"giá max top {max(ct[:nt] or [0]):.1f} bot {max(cb[:nb] or [0]):.1f} L {max(cL or [0]):.1f} R {max(cR or [0]):.1f}")
    old = entry['slots'][0]
    log(f"   ô cũ {old['w']}×{old['h']} lề T{old['y']} B{H - old['y'] - old['h']} L{old['x']} R{W - old['x'] - old['w']}"
        f" → ô mới {sw}×{sh} lề T{slot['y']} B{H - slot['y'] - sh} L{slot['x']} R{W - slot['x'] - sw}"
        f" (+{(sw * sh) / (old['w'] * old['h']) * 100 - 100:.0f}% diện tích)")
    return e, im


def render(entry, png, full):
    tpl = open(os.path.join(DIR, 'r-WD-A-lover-do-do-thumb.html'), encoding='utf-8').read()
    i = tpl.index('const E=') + len('const E=')
    j = tpl.index(',thumb=true', i)
    html = tpl[:i] + json.dumps(entry, ensure_ascii=False) + tpl[j:]
    if full:
        html = html.replace(',thumb=true', ',thumb=false').replace('width:450px;height:300px', 'width:1800px;height:1200px')
    hp = os.path.join(DIR, 'r-' + entry['id'] + ('-full' if full else '-thumb') + '.html')
    open(hp, 'w', encoding='utf-8').write(html)
    edge = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
    subprocess.run([edge, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                    '--force-device-scale-factor=1', '--window-size=' + ('1800,1200' if full else '450,300'),
                    '--virtual-time-budget=4000', '--screenshot=' + png, 'file:///' + hp.replace('\\', '/')],
                   check=True, capture_output=True, timeout=60)
    if full:
        os.remove(hp)


def main():
    args = sys.argv[1:]
    preview = None
    if '--preview' in args:
        k = args.index('--preview')
        preview = args[k + 1]
        del args[k:k + 2]
    ids = args or list(FRAMES)
    os.makedirs(BASE, exist_ok=True)
    frames = {f['id']: f for f in json.load(open(FJ, encoding='utf-8'))}
    for fid in ids:
        cfg = FRAMES[fid]
        bj = os.path.join(BASE, fid + '.json')
        if not os.path.exists(bj):                       # lần đầu: lưu gốc (ảnh + mục frames.json)
            ent = frames[fid]
            src = overlay_path(ent['overlay'])
            bp = os.path.join(BASE, fid + '.png')
            shutil.copyfile(src, bp)
            json.dump(ent, open(bj, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        base = json.load(open(bj, encoding='utf-8'))
        base_in = dict(base, overlay='file:///' + os.path.join(BASE, fid + '.png').replace('\\', '/'))
        e, im = tighten(base_in, cfg, lambda m: print(m, file=sys.stderr))
        name = cfg.get('out') or os.path.basename(overlay_path(base['overlay']))
        if preview:                                      # chạy thử: chỉ xuất ảnh xem trước, không ghi frames.json / khung thật
            tmp = os.path.join(DIR, '_preview')          # template nạp ảnh khung theo thư mục wedding → để tạm ở đây, xoá ngay
            os.makedirs(tmp, exist_ok=True)
            im.save(os.path.join(tmp, name))
            render(dict(e, overlay='_preview/' + name, id='p-' + fid), os.path.join(preview, fid + '.png'), True)
            shutil.rmtree(tmp)
            continue
        e['overlay'] = name
        im.save(os.path.join(DIR, name), optimize=True)
        save_entry(FJ, e)
        render(e, os.path.join(DIR, e['thumb']), False)


if __name__ == '__main__':
    main()
