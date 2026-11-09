# SPEC — KHUNG #20 "Cưới Nơ Cherry" (khung sự kiện, 1 ảnh, tờ 6×4 NGANG)

> Gốc: "Khung Khoảnh Khắc" của chủ app (`D:\03.Analytics\khung-khoanh-khac\index.html` + `SPEC.md`, 1500×1000).
> Đổi tên thành "Nơ Cherry" để khỏi trùng tên kiểu chụp **Khoảnh Khắc (A)**.
> Ảnh mẫu gốc: `docs/frames-ref/khung-20-cuoi-no-cherry.png` · Preview: `docs/previews/khung-20-no-cherry.png`
> Script vẽ lại PNG: `node scripts/make-frame-no-cherry.js --preview` (cần Chrome hoặc Edge; không cần Python)

## 1. Quyết định đã chốt (30/10/2026)
- Tờ **6×4 ngang 1800×1200** (đúng quy ước), = bản gốc 1500×1000 nhân ×1.2 (1cqw = 18px). Giữ nguyên nét SVG gốc.
- **Khung sự kiện** (`EVENT_FRAMES`), `mode: 'A'` (Khoảnh Khắc, 1 ảnh), `photos: 1`. Không thêm vào luồng thường.
- Chữ **động** (admin nhập): ngày, tên 1, tên 2. Chữ **cố định** trong PNG: "all for love" (chạy theo cung cong; app chỉ vẽ được chữ thẳng).
- Ngày dùng **Cormorant Garamond 600** thay cho Playfair Display (bản gốc), vì app chưa đóng gói Playfair. Muốn đúng Playfair: thêm vào `scripts/fetch-fonts.js`, chạy lại, rồi đổi `ff` của ô `date`.
- Thêm cho đúng quy ước app (bản gốc không có): **logo Young Booth** (`C:/YoungBooth-Frames/logo.png`, app vẽ lúc in) ở góc dưới-trái và ô **QR** 100px (ô trắng 120×120) ở góc dưới-phải, cùng tâm dọc ≈ y 1118. PNG khung KHÔNG chứa logo — đổi file logo.png là khung đổi theo.

## 2. File
| File | Nội dung |
|---|---|
| `C:/YoungBooth-Frames/events/no-cherry/nc-n1.png` | Overlay 1800×1200 RGBA, ô ảnh bo góc 54 khoét trong suốt |
| `C:/YoungBooth-Frames/events/no-cherry/nc-n1-thumb.png` | Thumb 300×200 (ảnh giả + chữ mẫu + QR mẫu) |
| `scripts/make-frame-no-cherry.js` | Dựng SVG rồi chụp bằng Chrome headless; `SLOT`, `QR`, `TEXTS` PHẢI khớp config |
| `scripts/frame_sets.py` (BỘ 8) | Khai báo `EV-A-nc-n1`, `external=True` (make-frames.py không vẽ đè, vẫn sinh khối config.js) |

## 3. Số đo (1800×1200)
| Thành phần | Toạ độ |
|---|---|
| Ô ảnh | x 43, y 60, w 1714, h 978, bo 54 (tỉ lệ ≈1.75, ảnh 3:2 crop cover) |
| Nơ 4 góc | 180×180, sát mép; nơ dưới: hộp y 900–1080; đè lên góc bo của ô ảnh |
| Ngày (động) | tâm x 900, baseline 35, 26px, giãn 3, fit 150; cherry 25px ở x 900 ± 104 |
| "all for love" (cố định) | hộp 675–1125 × 1029–1135, Great Vibes 44 (viewBox 340×80), cherry 2 đầu |
| Tên 1 / Tên 2 (động) | baseline 1175, 50px; tên 1 căn phải tại x 861, tên 2 căn trái tại x 939, fit 215 (tên dài tự thu nhỏ tới 60%) |
| Tim / ruy băng (cố định) | tim 34px tâm (900, 1159.5); ruy băng 97×67 ở x 527 và x 1176 (lật gương) |
| Logo | `logo: { src: logo.png, x: 50, y: 1076, h: 84 }` → 263×84 (logo 354×113) |
| QR | at (1576, 1058), size 100 |

Màu: giấy `#F8F2E7`, mực `#7A1E22` (nơ, cherry, chữ).

## 4. Cách bật cho 1 đám cưới
Webadmin `/admin` → Sự kiện → kiểu chụp **Khoảnh Khắc (A)** → khung `EV-A-nc-n1` → Cài đặt chữ nhóm **"Khung Cưới Nơ Cherry"**: nhập Ngày (trống = hôm nay), tên bên trái tim, tên bên phải tim.

## 5. Checklist nghiệm thu
- [ ] Khung hiện trong luồng sự kiện mode A, thumb ngang đúng.
- [ ] Ảnh khít ô bo góc, 4 nơ đè lên góc ảnh như preview.
- [ ] Tên có dấu (Ngân, Bình) đúng font Cormorant; tên dài không chạm ruy băng.
- [ ] Logo Young Booth hiện rõ ở góc dưới-trái, không đè nơ.
- [ ] QR quét được, không đè nơ góc phải.
- [ ] In DNP: tờ ngang, đủ mép, chữ ngày ở mép trên không bị xén.
