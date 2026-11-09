# BẢN IN CHUẨN — một bố cục dùng chung cho MỌI khung (YoungBooth_UI_Redesign_Spec.md mục 6, phụ lục mục 11–13).
#   Ô ảnh đúng 3:2 · dải dưới: logo YOUNG BOOTH thật (trái) · 2 dòng chữ (giữa) · QR (phải).  Khung chỉ khác nhau ở màu + hoạ tiết.
#   Chủ app chốt 04/11/2026: lề an toàn 36px, QR 120px (+ viền trắng 6px), dải chữ 2 dòng, giữ hoạ tiết khung cũ.
# Chạy (từ thư mục gốc repo):  py scripts/make-frames.py std          → sinh PNG hoạ tiết + thumb vào C:\YoungBooth-Frames\std
#                              py scripts/make-frames.py std config   → + ghi khối khai báo vào renderer/config.js
# PNG hoạ tiết KHÔNG chứa logo / chữ / QR (app tự vẽ dải dưới) và luôn TRONG SUỐT đúng ô ảnh (ảnh khách không bị che).
import math, os
from PIL import Image
import frame_sets as fs
from frame_kit import rgba, rect, stroke_rect, circle, comp, lin_grad, draw_text, text_width, fake_qr, punch, Fonts, _family

# ---------------------------------------------------------------- thông số chuẩn (px in thật, 300 dpi)
PRINT = dict(ratio=1.5, pad=36, gap=18, band=132, logoH=84, qr=120, qrPad=6, title=48, sub=26, lineGap=8,
             nk=dict(border=6, inner=21, logoH=72, title=40, sub=22))
LOGO_AR = 354 / 113                        # tỉ lệ logo.png (giữ nguyên tỉ lệ khi vẽ)
SHEETS = {'A': (1800, 1200), 'B': (1200, 1800), 'C': (1200, 1800), 'F': (1800, 1200)}
GRID = {'A': (1, 1), 'B': (1, 2), 'F': (2, 2)}  # cột × hàng
KIND_NAMES = {'A': 'Khoảnh Khắc', 'B': 'Ngọt Ngào', 'C': 'Nhật Ký', 'F': 'Dịu Dàng'}
TITLE_FF = '"YB Serif", Georgia, serif'    # Cormorant Garamond 600
SUB_FF = '"Be Vietnam Pro", Arial, sans-serif'
OUT_SUB = 'std'                             # C:\YoungBooth-Frames\std\  (PNG cũ giữ nguyên để quay lại được)


def _fit(x, y, w, h):
    """Ô 3:2 lớn nhất nằm GIỮA vùng w×h (phần thừa là nền khung)."""
    pw = math.floor(min(w, h * PRINT['ratio'])); ph = round(pw / PRINT['ratio'])
    return dict(x=round(x + (w - pw) / 2), y=round(y + (h - ph) / 2), w=pw, h=ph)


def _band(x, y, w, h, logo_h, title, sub, text_top=None):
    """Dải logo · chữ · QR. text_top: Nhật Ký đặt chữ PHÍA TRÊN hàng logo/QR (dải hẹp, không đủ chỗ ngang)."""
    tile = PRINT['qr'] + 2 * PRINT['qrPad']
    logo_w = logo_h * LOGO_AR
    row_y = y + h - tile                                   # hàng logo/QR nằm sát đáy dải
    logo = dict(x=x, y=round(row_y + (tile - logo_h) / 2), h=logo_h)
    qr = dict(x=round(x + w - tile), y=round(row_y), size=PRINT['qr'], pad=PRINT['qrPad'])
    if text_top is None:                                   # chữ giữa logo và QR, cùng hàng
        side = max(logo_w, tile) + 24
        text = dict(cx=round(x + w / 2), cy=round(y + h / 2), w=round(w - 2 * side), title=title, sub=sub)
    else:
        text = dict(cx=round(x + w / 2), cy=round((text_top + row_y - 8) / 2), w=round(w), title=title, sub=sub)
    return dict(logo=logo, qr=qr, text=text, rect=[x, y, w, h])


def layout(kind):
    """Toạ độ ô ảnh + dải dưới của 1 kiểu chụp (A/B/C/F). Dùng chung cho PNG, thumb và app (ghi vào config.js)."""
    P = PRINT; W, H = SHEETS[kind]; pad, gap = P['pad'], P['gap']
    if kind == 'C':                                        # 2 dải 2×6 giống nhau, cắt ở x = 600
        N = P['nk']; sw = (W - 2 * pad - gap) / 2; slots, bands, strips = [], [], []
        for sx in (pad, pad + sw + gap):
            ins = N['border'] + N['inner']; ix, iy, iw, ih = sx + ins, pad + ins, sw - 2 * ins, H - 2 * pad - 2 * ins
            ph = iw / P['ratio']
            for i in range(4):
                slots.append(dict(x=round(ix), y=round(iy + i * (ph + N['inner'])), w=round(iw), h=round(ph)))
            by = iy + 4 * ph + 4 * N['inner']              # dải nhỏ = phần còn lại ở đáy dải
            bands.append(_band(ix, by, iw, iy + ih - by, N['logoH'], N['title'], N['sub'], text_top=by))
            strips.append(dict(x=round(sx), y=pad, w=round(sw), h=H - 2 * pad, border=N['border']))
        return dict(canvas=dict(w=W, h=H), slots=slots, bands=bands, strips=strips)
    cols, rows = GRID[kind]
    ax, ay, aw, ah = pad, pad, W - 2 * pad, H - 2 * pad - P['band'] - gap
    cw, ch = (aw - gap * (cols - 1)) / cols, (ah - gap * (rows - 1)) / rows
    slots = [_fit(ax + c * (cw + gap), ay + r * (ch + gap), cw, ch) for r in range(rows) for c in range(cols)]
    band = _band(pad, H - pad - P['band'], aw, P['band'], P['logoH'], P['title'], P['sub'])
    return dict(canvas=dict(w=W, h=H), slots=slots, bands=[band], strips=[])


LAYOUTS = {k: layout(k) for k in SHEETS}

# ---------------------------------------------------------------- chữ của dải dưới
# Mỗi nhóm chữ (textGroup) → các ô: (id, nhãn, mặc định, vai trò, tuỳ chọn). Vai trò 'title' = dòng chính, 'sub' = dòng phụ.
# Giữ NGUYÊN id cũ của nhóm → chữ admin đã nhập trong Cài đặt / sự kiện vẫn dùng được.
# conn = ký tự nối (chỉ in khi có chữ ở CẢ hai bên, vd "Minh Thư & Kuan Hsun"); sep = ký tự ghép với ô đứng trước.
# Ô 'date' trống = ngày hôm nay. Dòng chính trống hết = tên khung.
def _g(label, *items): return (label, [dict(id=i[0], label=i[1], value=i[2], role=i[3], **(i[4] if len(i) > 4 else {})) for i in items])


STD_GROUPS = {
    'chung': _g('Khung thường (không có nhóm chữ riêng)', ('title', 'Dòng chính (trống = tên khung)', '', 'title'),
                ('date', 'Dòng phụ: ngày (trống = hôm nay)', '', 'sub')),
    'std-white': _g('Khung Save The Date', ('line1', 'Dòng chính – phần 1', 'Khoảnh Khắc', 'title'),
                    ('line2', 'Dòng chính – phần 2', 'Đáng Nhớ', 'title'), ('tagline', 'Dòng phụ', 'SAVE THE DATE', 'sub'),
                    ('date', 'Ngày (trống = hôm nay)', '', 'sub')),
    'clover-sage': _g('Khung Cỏ Bốn Lá', ('line1', 'Chữ trước dấu nối', 'Yêu Thương', 'title'), ('sep', 'Ký tự nối', '+', 'title', dict(conn=True)),
                      ('line2', 'Chữ sau dấu nối', 'Hạnh Phúc', 'title'), ('date', 'Ngày (trống = hôm nay)', '', 'sub')),
    'event-orientation': _g('Khung Orientation Day', ('title', 'Tên sự kiện', 'ORIENTATION', 'title'),
                            ('title2', 'Chữ phụ tên sự kiện', 'day', 'title'), ('tagline', 'Khẩu hiệu', 'Future Starts Here', 'sub')),
    'quockhanh': _g('Khung Quốc Khánh 02.09', ('title', 'Dòng chính', 'VIỆT NAM', 'title'), ('date', 'Ngày lễ', '02.09', 'sub')),
    'qk-motto': _g('Khung Độc Lập (Xanh Nhạt · Đỏ Bóng)', ('header', 'Khẩu hiệu', 'ĐỘC LẬP — TỰ DO — HẠNH PHÚC', 'title'),
                   ('title', 'Dòng phụ 1', 'VIỆT NAM', 'sub'), ('years', 'Dòng phụ 2', '1945 - 2026', 'sub')),
    'qk-29': _g('Khung Quốc Khánh 2.9 – Đỏ Trắng', ('header', 'Dòng chính', 'MỪNG QUỐC KHÁNH', 'title'),
                ('badge', 'Số lớn', '2.9', 'sub'), ('footer', 'Dòng phụ', 'VIỆT NAM TỰ HÀO', 'sub')),
    'qk-white-flags': _g('Khung Trắng Cờ Hoa', ('header', 'Dòng chính', 'Độc lập - Tự do', 'title'), ('kicker', 'Dòng phụ', 'Còn gì vui hơn ?', 'sub')),
    'qk-maroon': _g('Khung Đỏ Thẫm Hoa Văn', ('header', 'Khẩu hiệu', 'ĐỘC LẬP - TỰ DO', 'title'), ('date', 'Ngày (trống = hôm nay)', '', 'sub')),
    'qk-bronze': _g('Khung Không Gì Quý Hơn Độc Lập Tự Do', ('kicker', 'Dòng chính 1', 'CHÀO MỪNG', 'title'),
                    ('header', 'Dòng chính 2', 'QUỐC KHÁNH', 'title'), ('title', 'Dòng chính 3', 'VIỆT NAM', 'title'),
                    ('quote', 'Câu trích', '“Không có gì quý hơn độc lập, tự do.”', 'sub')),
    'qk-airmail': _g('Khung Thư Bưu Chính 2/9', ('para1', 'Dòng chính', '2/9 – Ngày Quốc khánh', 'title'), ('date', 'Ngày (trống = hôm nay)', '', 'sub')),
    'trungthu': _g('Khung Trung Thu', ('title', 'Dòng chính', 'Happy Mid Autumn', 'title'), ('date', 'Ngày (trống = hôm nay)', '', 'sub')),
    'rv': _g('Khung Đỏ Rượu Vang', ('line1', 'Chữ 1', 'Love', 'title'), ('line2', 'Chữ 2', 'Forever', 'title'),
             ('date', 'Ngày (trống = hôm nay)', '', 'sub'), ('thanks', 'Lời cảm ơn', 'Thank You', 'sub')),
    'lc': _g('Khung Chanh Vàng', ('mono', 'Dòng chính (vd chữ cái đầu)', 'Love', 'title'), ('date', 'Ngày (trống = hôm nay)', '', 'sub')),
    'bc': _g('Khung Báo Cũ', ('title', 'Tên báo', 'THE DAILY', 'title'), ('dateline', 'Dòng phụ', 'Ấn bản đặc biệt', 'sub')),
    'pl': _g('Khung Polaroid', ('caption', 'Dòng chính', 'Young Booth', 'title'), ('date', 'Ngày (trống = hôm nay)', '', 'sub')),
    'ht': _g('Khung Cưới Hoa Trắng', ('name1', 'Tên chú rể', 'MINH VIỆT', 'title'), ('conn', 'Chữ nối 2 tên', '&', 'title', dict(conn=True)),
             ('name2', 'Tên cô dâu', 'HÀ VY', 'title'), ('dd', 'Ngày (2 số)', '20', 'sub'), ('mm', 'Tháng (2 số)', '09', 'sub', dict(sep='.')),
             ('yy', 'Năm (2 số)', '26', 'sub', dict(sep='.')), ('thanks', 'Lời cảm ơn', 'Thank you for being part of our special day', 'sub')),
    'nc': _g('Khung Cưới Nơ Cherry', ('name1', 'Tên thứ nhất', 'Kim Ngân', 'title'), ('conn', 'Chữ nối 2 tên', '&', 'title', dict(conn=True)),
             ('name2', 'Tên thứ hai', 'Khắc Bình', 'title'), ('date', 'Ngày (trống = hôm nay)', '04.07.2026', 'sub')),
    'cosmos': _g('Khung Cosmos', ('line1', 'Dòng chính – phần 1', 'Khoảnh khắc', 'title'), ('line2', 'Dòng chính – phần 2', 'có cá tính', 'title'),
                 ('date', 'Ngày (trống = hôm nay)', '', 'sub')),
    'music': _g('Khung Music Player', ('title', 'Tên bài hát', 'Khoảnh Khắc', 'title'), ('artist', 'Nghệ sĩ', 'Young Booth', 'sub')),
    'polaroid-love': _g('Khung Polaroid Giấy Cũ', ('caption', 'Dòng chính', 'i love you <3', 'title'), ('date', 'Ngày (trống = hôm nay)', '', 'sub')),
    'truong': _g('Khung Trường cấp 3', ('school', 'Tên trường', 'TRƯỜNG THPT YOUNG BOOTH', 'title'),
                 ('khoa', 'Khóa', 'Khóa 2023 – 2026', 'sub'), ('slogan', 'Khẩu hiệu', 'THANH XUÂN', 'sub')),
}

# ---------------------------------------------------------------- danh mục khung chuẩn
# Khung mặc định của từng kiểu (trước đây vẽ bằng make-frames.py) + khung bỏ hoạ tiết → chỉ còn màu (bảng 6.3 của spec).
DEFAULTS = [
    dict(id='A-default', mode='A', name='Gallery Navy', background='#1c2541', ink='#c9a961'),
    dict(id='B-default', mode='B', name='Ngọt Ngào Hồng', background='#fbf1ee', ink='#8c4a5a'),
    dict(id='B-scrapbook', mode='B', name='Scrapbook', background='#faf6ef', ink='#333333'),   # thay Chia Đôi "Scrapbook"
    dict(id='C-default', mode='C', name='Chocolate YoungBooth', background='#f3ebdd', ink='#5a3a2e'),
    dict(id='F-default', mode='F', name='Pastel Hàn Quốc', background='#fbf3e9', ink='#d86a8a'),
]
COLOR_ONLY = {'plain', 'news', 'polaroid', 'music', 'polaroid-love', 'cosmos', None}   # None = PNG vẽ bằng script riêng (ht, nc)
COLORS = {   # (nền, chữ) — khung chỉ còn màu dùng màu spec 6.3; khung giữ hoạ tiết giữ nền cũ, chỉ chọn màu chữ
    'A-cosmos': ('#f4eefb', '#3b2d4f'), 'A-cosmos-hero': ('#f4f3f1', '#111111'), 'A-polaroid-love': ('#ffffff', '#c8557a'),
    'B-std-white': ('#ffffff', '#5a3a2e'), 'C-std-white': ('#ffffff', '#5a3a2e'), 'C-cosmos': ('#fbf3e9', '#7a5a48'),
    'C-cosmos-noir': ('#0f0f0f', '#f4f3f1'), 'F-cosmos': ('#f4eefb', '#3b2d4f'), 'A-music-gray': ('#6a6a6a', '#ffffff'),
    'A-music-night': ('#2a2238', '#e8ddf0'), 'EV-A-bc-d1': ('#efe7d3', '#4e4434'), 'EV-B-pl-n2': ('#ffffff', '#8c8680'),
    'EV-B-ht-d2': ('#f6f1e6', '#3f5446'), 'EV-A-nc-n1': ('#f8f2e7', '#7a1e22'),
    'C-night-sky': (None, '#f7d774'), 'F-night-sky': (None, '#f7d774'), 'F-night-sky-violet': (None, '#e8ddf0'),
    'F-crystal-pink': (None, '#8c4a5a'), 'F-gold-stars-blush': (None, '#8c4a5a'), 'C-clover-sage': (None, '#3f5a36'),
    'A-clover-sage': (None, '#3f5a36'), 'EV-A-cs-n1': (None, '#3f5a36'), 'EV-A-sv-n1': (None, '#f2c94c'),
    'EV-A-lc-n1': (None, '#7a5a1e'), 'EV-F-lc-n3': (None, '#7a5a1e'), 'EV-B-rv-d2': (None, '#f5efe6'), 'EV-A-rv-n1': (None, '#f5efe6'),
    'C-quoc-khanh': (None, '#d42a2a'), 'F-quoc-khanh': (None, '#d42a2a'), 'C-sunburst': (None, '#c8252b'),
    'C-qk-29': (None, '#d42a2a'), 'F-qk-29': (None, '#d42a2a'), 'C-qk-white-flags': (None, '#c8252b'), 'F-qk-white-flags': (None, '#c8252b'),
    'C-qk-blue': (None, '#1f2a44'), 'F-qk-blue': (None, '#1f2a44'), 'C-qk-maroon': (None, '#ffd21f'), 'F-qk-maroon': (None, '#ffd21f'),
    'C-qk-bronze': (None, '#f1d58a'), 'F-qk-bronze': (None, '#f1d58a'), 'C-qk-airmail': (None, '#c8252b'), 'F-qk-airmail': (None, '#c8252b'),
    'EV-C-orientation': (None, '#ffffff'), 'EV-B-orientation': (None, '#ffffff'),
    'A-tet-truong': (None, '#f7d98a'), 'B-tet-truong': (None, '#f7d98a'), 'C-tet-truong': (None, '#f7d98a'), 'F-tet-truong': (None, '#f7d98a'),
}
RENAME = {'EV-F-lc-n3': 'Chanh Vàng – 4 ảnh', 'F-qk-airmail': 'Thư Bưu Chính 2/9'}
# Chia Đôi (D) bỏ khỏi bản in chuẩn → id cũ trỏ sang khung Ngọt Ngào tương ứng (FRAME_ALIASES trong config.js).
D_ALIASES = {'D-default': 'B-scrapbook', 'D-std-white': 'B-std-white', 'D-tet-truong': 'B-tet-truong'}
# Tết Trường: sticker cắt dán đặt ở lề trống (không chạm ô ảnh). Ngọt Ngào / Nhật Ký kín lề → chỉ còn hoạ tiết + sao.
TR_DECO = {
    'A': [('mai_r', 100, 130, 88, 0), ('lixi', 1700, 330, 84, 8), ('camera', 100, 620, 84, -8), ('banhchung', 1700, 880, 84, 6)],
    'F': [('mai_r', 900, 120, 96, 0), ('lixi', 900, 420, 92, 8), ('medal', 900, 720, 92, -6), ('book', 900, 950, 80, 6)],
}


def _lum(hexcol):
    r, g, b = (int(hexcol.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return .2126 * r + .7152 * g + .0722 * b


def _ink_for(bg): return '#ffffff' if _lum(bg) < .45 else '#3b2d4f'


def catalog():
    """Danh sách khung chuẩn: mặc định + khung cũ (bỏ Chia Đôi) → dict có kind, src (khung cũ để vẽ hoạ tiết hoặc None)."""
    out = [dict(d, kind=d['mode'], src=None, textGroup=d.get('textGroup', 'chung'), lib=d.get('lib')) for d in DEFAULTS]
    for f in fs.FR:
        if f['mode'] == 'D': continue
        bg, ink = COLORS.get(f['id'], (None, None))
        style = None if f.get('external') else f.get('style')
        e = dict(id=f['id'], mode=f['mode'], kind=f['mode'], name=RENAME.get(f['id'], f['name']), lib=f.get('lib'),
                 textGroup=f.get('textGroup') or 'chung', hidden=f.get('hidden'), holiday=f.get('holiday'), event=f.get('event'),
                 file=f.get('file', f['id']), src=None if style in COLOR_ONLY else f)
        e['background'] = bg or f['background']
        e['ink'] = ink or _ink_for(e['background'])
        out.append(e)
    return out


# ---------------------------------------------------------------- vẽ PNG hoạ tiết theo bố cục chuẩn
def std_source(e):
    """Bản sao khung cũ đặt lên bố cục chuẩn: bỏ mọi toạ độ cố định cũ (chữ, QR, hoạ tiết đặt tay), giữ tham số phong cách."""
    f = e['src']; kind = e['kind']; L = LAYOUTS[kind]; W, H = SHEETS[kind]
    g = {k: v for k, v in f.items() if not isinstance(v, (list, tuple, dict))}
    g.update(mode=kind, canvas=(W, H), slots=[dict(s, radius=0) for s in L['slots']], texts=[], fixed=[], qr=None,
             keep=[(b['rect'][0] - 10, b['rect'][1] - 10, b['rect'][0] + b['rect'][2] + 10, b['rect'][1] + b['rect'][3] + 10)
                   for b in L['bands']], cut2inch=None)
    g['band'] = min(b['rect'][1] for b in L['bands']) - 12          # Cỏ Bốn Lá: dải cỏ đậm phía sau dải chữ
    if f.get('style') == 'tet-truong':
        g.update(shapes=['rect'], badges=[], deco=TR_DECO.get(kind, []))
    for k in ('stars',):                                              # khoá bắt buộc của vài phong cách (toạ độ cũ → bỏ)
        g.setdefault(k, [])
    return g


def render_std(e, fonts, asset_dir):
    """PNG hoạ tiết: nền + hoạ tiết (tránh dải chữ) rồi KHOÉT ô ảnh SAU CÙNG → ảnh khách luôn in đủ, không bị đè."""
    g = std_source(e)
    c = fs.Ctx(g, fonts, asset_dir)
    bg_fn, over_fn = fs.STYLES[g['style']]
    img = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0))
    bg_fn(img, c, fs.seeded(g['id']))
    over = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0))
    if over_fn: over_fn(over, c, fs.seeded(g['id'], 1))
    img.alpha_composite(over)
    return punch(img, g['slots'])


def default_texts(e):
    return STD_GROUPS[e['textGroup']][1] if e['textGroup'] in STD_GROUPS else STD_GROUPS['chung'][1]


def band_lines(e):
    """Chữ mặc định của dải (giống app khi admin chưa nhập gì): ô ngày trống = hôm nay, dòng chính trống = tên khung."""
    import datetime
    today = datetime.date.today().strftime('%d . %m . %Y')
    def join(role, dsep):
        items = [t for t in default_texts(e) if t['role'] == role]
        vals = [(t, (t['value'] or (today if t['id'] == 'date' else '')).strip()) for t in items]
        out = ''
        for i, (t, v) in enumerate(vals):
            if not v: continue
            if t.get('conn') and not (any(x for _, x in vals[:i]) and any(x for _, x in vals[i + 1:])): continue
            out += (t.get('sep', dsep) if out else '') + v
        return out
    return (join('title', ' ') or e['name']), join('sub', ' · ')


def draw_band(img, fonts, e, logo, qr_seed=3):
    """Dải dưới trên thumb (giống app drawStdBand): viền dải Nhật Ký, logo, 2 dòng chữ, QR mẫu."""
    L = LAYOUTS[e['kind']]
    for s in L['strips']:
        stroke_rect(img, s['x'] + s['border'] / 2, s['y'] + s['border'] / 2, s['x'] + s['w'] - s['border'] / 2,
                    s['y'] + s['h'] - s['border'] / 2, e['ink'], s['border'], radius=10)
    title, sub = band_lines(e)
    for b in L['bands']:
        lg = b['logo']
        if logo is not None:
            lw = round(lg['h'] * LOGO_AR); comp(img, logo.resize((lw, lg['h']), Image.LANCZOS), lg['x'], lg['y'])
        q = b['qr']; fake_qr(img, q['x'], q['y'], q['size'], qr_seed)
        t = b['text']
        ts, ss = t['title'], t['sub'] if sub else 0
        block = ts + (PRINT['lineGap'] + ss if sub else 0)
        ty = t['cy'] - block / 2 + ts * .78
        draw_text(img, fonts, title, t['cx'], ty, dict(size=ts, ff=TITLE_FF, weight=600, color=e['ink'], fit=t['w']))
        if sub:
            draw_text(img, fonts, sub, t['cx'], ty + ts * .22 + PRINT['lineGap'] + ss * .8,
                      dict(size=ss, ff=SUB_FF, weight=600, color=e['ink'], fit=t['w'], ls=2))


def make_thumb(e, png, fonts, logo, width=300):
    """Ảnh xem trước: nền + ô xám (người mẫu) + hoạ tiết + dải logo · chữ · QR mẫu."""
    L = LAYOUTS[e['kind']]; W, H = SHEETS[e['kind']]
    th = Image.new('RGBA', (W, H), rgba(e['background']))
    for s in L['slots']:
        sl = Image.new('RGBA', (s['w'], s['h']), (0, 0, 0, 0))
        rect(sl, 0, 0, s['w'], s['h'], lambda w, h, x0, y0: lin_grad(w, h, (0, 0), (0, h), [(0, '#d9d9d9'), (1, '#bdbdbd')]))
        cx, cy, u = s['w'] / 2, s['h'] * .62, min(s['w'], s['h'])
        circle(sl, cx, cy - u * .2, u * .16, '#a6a6a6')
        rect(sl, cx - u * .3, cy, cx + u * .3, s['h'] + u * .3, '#a6a6a6', radius=u * .2)
        comp(th, sl, s['x'], s['y'])
    if png is not None: th.alpha_composite(png)
    draw_band(th, fonts, e, logo)
    return th.convert('RGB').resize((width, round(H * width / W)), Image.LANCZOS)


def check(e):
    """Kiểm tra bố cục: ô 3:2 (sai số ≤ 1px), lề ≥ 36px, không vắt qua đường cắt Nhật Ký."""
    L = LAYOUTS[e['kind']]; W, H = SHEETS[e['kind']]; warn = []
    for s in L['slots']:
        if abs(s['w'] / PRINT['ratio'] - s['h']) > 1: warn.append(f"ô {s['w']}×{s['h']} lệch 3:2")
        if min(s['x'], s['y'], W - s['x'] - s['w'], H - s['y'] - s['h']) < PRINT['pad']: warn.append('ô ảnh sát mép < lề')
        if e['kind'] == 'C' and s['x'] < 600 < s['x'] + s['w']: warn.append('ô ảnh vắt qua đường cắt x=600')
    return warn


def build(out_dir, asset_dir=None, log=print, only=None):
    fonts = Fonts(); asset_dir = asset_dir or os.path.join(out_dir, 'assets')
    logo = None
    for p in (os.path.join(out_dir, 'logo.png'), 'C:/YoungBooth-Frames/logo.png'):
        try: logo = Image.open(p).convert('RGBA'); break
        except OSError: pass
    if logo is None: log('  ⚠ thiếu logo.png → thumb không có logo (app cũng sẽ bỏ qua logo)')
    n = 0
    for e in catalog():
        if only and e['id'].lower() not in only: continue
        png = None
        if e['src'] is not None:
            try: png = render_std(e, fonts, asset_dir)
            except Exception as ex:                       # phong cách phụ thuộc toạ độ cũ → chỉ giữ màu
                log(f"  {e['id']:<24} ⚠ không vẽ được hoạ tiết ({type(ex).__name__}: {ex}) → chỉ giữ màu"); e['src'] = None
        base = os.path.join(out_dir, OUT_SUB, *e.get('file', e['id']).split('/'))
        os.makedirs(os.path.dirname(base), exist_ok=True)
        if png is not None: png.save(base + '.png', optimize=True)
        make_thumb(e, png, fonts, logo).save(base + '-thumb.png', optimize=True)
        w = check(e); n += 1
        log(f"  {e['id']:<24} {KIND_NAMES[e['kind']]:<12} {'hoạ tiết' if png is not None else 'chỉ màu':<9} {e['background']}/{e['ink']}"
            + (f"  ⚠ {'; '.join(w)}" if w else ''))
    return n


# ---------------------------------------------------------------- khai báo vào renderer/config.js (thay khối tự sinh cũ)
def _frame_js(e, has_png):
    url = lambda suf: f"file:///C:/YoungBooth-Frames/{OUT_SUB}/{e.get('file', e['id'])}{suf}"
    o = dict(id=e['id'], **({'mode': e['mode']} if e.get('lib') == 'event' else {}), name=e['name'], std=e['kind'])
    for k in ('hidden', 'holiday', 'event'):
        if e.get(k) is not None: o[k] = e[k]
    o['textGroup'] = e['textGroup']; o['background'] = e['background']; o['ink'] = e['ink']
    if has_png: o['overlay'] = url('.png')
    o['thumb'] = url('-thumb.png')
    o['texts'] = default_texts(e)
    return '      ' + fs._js(o) + ','


def emit_config(path, out_dir='C:/YoungBooth-Frames'):
    cat = catalog()
    has_png = lambda e: e['src'] is not None and os.path.exists(os.path.join(out_dir, OUT_SUB, *e.get('file', e['id']).split('/')) + '.png')
    out = [fs.BEGIN.replace('py scripts/make-frames.py config', 'py scripts/make-frames.py std config'),
           '// BẢN IN CHUẨN (YoungBooth_UI_Redesign_Spec.md mục 6, 11–13): mọi khung chung 1 bố cục — ô ảnh 3:2, dải dưới logo · chữ · QR.',
           '// Nguồn: scripts/print_std.py (thông số, toạ độ, danh mục khung, nhóm chữ). Sửa ở đó rồi chạy lại, KHÔNG sửa tay khối này.',
           'const PRINT_STD = ' + fs._js(dict(PRINT, logo='file:///C:/YoungBooth-Frames/logo.png', logoAR=round(LOGO_AR, 4),
                                              titleFont=TITLE_FF, subFont=SUB_FF, layouts=LAYOUTS)) + ';',
           'const FRAME_SETS = {']
    for m in ('A', 'B', 'C', 'D', 'F'):
        out.append(f'  {m}: [')
        out += [_frame_js(e, has_png(e)) for e in cat if e['kind'] == m and e.get('lib') != 'event']
        out.append('  ],')
    out.append('};')
    out.append('// Thư viện khung SỰ KIỆN (có thêm trường mode). Chỉ hiện trong Luồng sự kiện khi sự kiện đang chạy chọn khung đó.')
    out.append('const EVENT_FRAMES = [')
    out += [_frame_js(e, has_png(e)) for e in cat if e.get('lib') == 'event']
    out.append('];')
    out.append('const FRAME_TEXT_GROUPS = {')
    used = {e['textGroup'] for e in cat}
    for g, (label, _) in STD_GROUPS.items():
        if g not in used: continue
        kinds = list(dict.fromkeys(KIND_NAMES[e['kind']] for e in cat if e['textGroup'] == g and e.get('lib') != 'event'))
        out.append(f"  {fs._js(g)}: {fs._js(label + (' (' + ' · '.join(kinds) + ')' if kinds else ' (khung sự kiện)'))},")
    out.append('};')
    out.append('// Chia Đôi đã gộp vào bản in chuẩn của Ngọt Ngào (tờ dọc) → id khung cũ trỏ sang khung mới.')
    out.append('const STD_ALIASES = { ' + ', '.join(f"{fs._js(k)}: {fs._js(v)}" for k, v in D_ALIASES.items()) + ' };')
    out.append(fs.END)
    src = open(path, encoding='utf-8').read()
    nl = '\r\n' if '\r\n' in src else '\n'
    src = src.replace('\r\n', '\n')
    a = src.index('// ==== KHUNG MỚI cho nút "Chọn khung"'); b = src.index(fs.END) + len(fs.END)
    src = src[:a] + '\n'.join(out) + src[b:]
    open(path, 'w', encoding='utf-8', newline='').write(src.replace('\n', nl))
    return len(cat)
