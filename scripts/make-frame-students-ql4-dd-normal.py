# Bản luồng Students của 2 khung Dịu Dàng Normal "Âm Nhạc – Good Vibes" và "Tem Thư Đỏ" (chủ app 15/11/2026):
# thêm tên trường "Trường THPT Quỳnh Lưu 4", màu chữ lấy theo bảng màu của khung, làm khung nhạt nhẹ cho hài hoà.
#   Nguồn: C:\YoungBooth-Frames\std\F-music-vibes.png / F-stamps-red.png (khung Normal giữ nguyên, không sửa).
#   Ra:    C:\YoungBooth-Frames\flows\students\students-ql4-dd-music.png / students-ql4-dd-stamps.png + frames.json
#   (nhóm "THPT Quỳnh Lưu 4"; app ẩn bản Normal của 2 khung này ở luồng Students — FLOW_NORMAL_ONLY trong app.js).
# Chạy:  py scripts/make-frame-students-ql4-dd-normal.py [--preview]
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from frame_kit import Fonts, draw_text

STD = r'C:\YoungBooth-Frames\std'
OUT = r'C:\YoungBooth-Frames\flows\students'
NAME = 'Trường THPT Quỳnh Lưu 4'
LIGHTEN = 0.10
FONTS = Fonts()


def slots_from_config(fid):
    src = open(os.path.join(HERE, '..', 'renderer', 'config.js'), encoding='utf-8').read()
    blk = src[src.index("id: '%s'" % fid):]
    txt = re.search(r'slots: (\[[\s\S]*?\]),\s*\n\s*logo', blk).group(1)
    return [dict((k, int(v)) for k, v in re.findall(r'(\w+): (\d+)', s)) for s in re.findall(r'\{[^}]*\}', txt)]


def lighten(im, k=LIGHTEN):
    a = np.asarray(im).astype(np.float64)
    a[..., :3] = a[..., :3] * (1 - k) + 255 * k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def save(im, fid, name, slots, bg, prev, preview):
    im.save(os.path.join(OUT, fid + '.png'), optimize=True)
    th = Image.new('RGBA', im.size, (214, 205, 225, 255)); th.alpha_composite(im)
    th.convert('RGB').resize((300, 200), Image.LANCZOS).save(os.path.join(OUT, fid + '-thumb.png'), optimize=True)
    if preview: th.convert('RGB').save(os.path.join(HERE, '..', 'docs', 'previews', prev), optimize=True)
    return dict(id=fid, name=name, group='THPT Quỳnh Lưu 4', mode='F', textGroup='chung', background=bg, showBrand=False,
                texts=[], canvas=dict(w=1800, h=1200), slots=slots, qr=False, overlay=fid + '.png', thumb=fid + '-thumb.png')


def music(preview):
    im = lighten(Image.open(os.path.join(STD, 'F-music-vibes.png')).convert('RGBA'))
    # dải dưới (giữa mèo đen và nhãn "Good Vibes"): mảnh giấy kem xé nhẹ, chữ nâu trầm như mực in cũ
    tag = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(tag)
    x0, y0, x1, y1 = 520, 1122, 1280, 1188
    d.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=(250, 240, 222, 245))
    tag = tag.filter(ImageFilter.GaussianBlur(0.8))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([x0 + 3, y0 + 4, x1 + 3, y1 + 4], radius=10, fill=(90, 60, 40, 60))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4))); im.alpha_composite(tag)
    draw_text(im, FONTS, NAME, 900, 1170, dict(size=44, ff='"Patrick Hand", cursive', weight=400, color='#6b3f2e', align='center', ls=1))
    return save(im, 'students-ql4-dd-music', 'THPT Quỳnh Lưu 4 – Âm Nhạc', slots_from_config('F-music-vibes'), '#efe2c8',
                'khung-48-students-ql4-dd-music.png', preview)


def stamps(preview):
    im = lighten(Image.open(os.path.join(STD, 'F-stamps-red.png')).convert('RGBA'))
    # trái tim nhỏ vẽ tay ở giữa dải trên (đè lên chữ "Lưu") → xoá, lấp màu giấy
    from scipy import ndimage as ndi
    a = np.asarray(im).astype(np.float64); x0, y0, x1, y1 = 1040, 30, 1170, 125
    reg = a[y0:y1, x0:x1, :3]; r, g = reg[..., 0], reg[..., 1]
    m = ndi.binary_dilation((r - g) > 45, iterations=3)
    keep = (~m).astype(float)
    for rad in (4, 10, 24):
        den = ndi.uniform_filter(keep, 2 * rad + 1)
        fill = np.stack([ndi.uniform_filter(reg[..., c] * keep, 2 * rad + 1) for c in range(3)], -1) / np.maximum(den, 1e-6)[..., None]
        ok = m & (den > 0.05); reg[ok] = fill[ok]; keep = np.maximum(keep, ok.astype(float)); m &= ~ok
    a[y0:y1, x0:x1, :3] = reg
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    # dải trên giữa (giữa các trái tim): chữ viết tay đỏ rượu nhạt, gạch chân mảnh như nét bút
    draw_text(im, FONTS, NAME, 900, 128, dict(size=74, ff='"Dancing Script", cursive', weight=700, color='#9b3b3b', align='center'))
    d = ImageDraw.Draw(im)
    d.line([(640, 150), (1160, 150)], fill=(201, 120, 110, 200), width=3)
    return save(im, 'students-ql4-dd-stamps', 'THPT Quỳnh Lưu 4 – Tem Thư', slots_from_config('F-stamps-red'), '#f5e4d3',
                'khung-49-students-ql4-dd-stamps.png', preview)


def main():
    pv = '--preview' in sys.argv
    new = [music(pv), stamps(pv)]
    fj = os.path.join(OUT, 'frames.json')
    arr = [f for f in json.load(open(fj, encoding='utf-8')) if f['id'] not in {n['id'] for n in new}]
    i = max(i for i, f in enumerate(arr) if f['mode'] == 'F') + 1    # ngay sau các khung Dịu Dàng của trường
    arr[i:i] = new
    with open(fj, 'w', encoding='utf-8') as fh: json.dump(arr, fh, ensure_ascii=False, indent=1)
    print([f['id'] for f in arr if f['mode'] == 'F'])


if __name__ == '__main__':
    main()
