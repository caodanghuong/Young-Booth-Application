# Làm NHẠT nhẹ 4 khung "THPT Quỳnh Lưu 4 – 51 năm" (chủ app 15/11/2026: "nhạt hơn 1 xíu"): pha 12% trắng vào phần khung
# (điểm ảnh không trong suốt), giảm bão hoà nhẹ. Ô ảnh trong suốt không đổi. Bản gốc: flows\students-backup-truoc-lam-nhat.
import glob, os
import numpy as np
from PIL import Image
D = r'C:\YoungBooth-Frames\flows\students'
K = 0.12
import sys
PAT = sys.argv[1] if len(sys.argv) > 1 else 'students-ql4-51nam*.png'   # vd: students-ql4-nk-phototime-b.png
for p in sorted(glob.glob(os.path.join(D, PAT))):
    if p.endswith('-thumb.png'): continue
    a = np.asarray(Image.open(os.path.join(D + '-backup-truoc-lam-nhat', os.path.basename(p))).convert('RGBA')).astype(np.float64)
    rgb = a[..., :3]
    rgb = rgb * (1 - K) + 255 * K
    a[..., :3] = rgb
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA'); im.save(p, optimize=True)
    th = Image.new('RGBA', im.size, (214, 205, 225, 255)); th.alpha_composite(im)
    tw = 300 if im.width > im.height else 200
    th.convert('RGB').resize((tw, round(tw * im.height / im.width)), Image.LANCZOS).save(p.replace('.png', '-thumb.png'), optimize=True)
    print(os.path.basename(p))
