# YoungBooth — Đặc tả thiết kế lại UI/UX (để triển khai vào app)

> **Dành cho:** trợ lý code trong VS Code (Claude Code / Copilot) và dev của YoungBooth.
> **Mục tiêu:** làm lại giao diện kiosk và bố cục bản in của app YoungBooth đúng như bản thiết kế dưới đây.
> **Ngày:** 04/11/2026
>
> **Nguồn tham chiếu (chỉ chủ tài khoản mở được, cần đăng nhập claude.ai):**
> - Canvas thiết kế: https://claude.ai/artifact/2DNhhCzFbxauYb7N2vadQ1 — trang "Thiết kế" và trang "Luồng theo từng kiểu"; artboard **Prototype** chạy thử được cả luồng.
> - Design system: https://claude.ai/artifact/DToZU6Dr1Vk23wqCj5RnFi — mục **Khung in** đã ghi các quy tắc ở tài liệu này.
>
> **Phạm vi code trong app (theo design system):** app viết bằng HTML/CSS/JS thuần (Electron). Giao diện ở `renderer/styles.css` và `app.js`, khai báo khung ở `renderer/config.js`. Toạ độ và hình vẽ của khung nằm trong `scripts/frame_sets.py`; sinh lại bằng `py scripts/make-frames.py sets` và `py scripts/make-frames.py config`. File PNG khung ở `C:/YoungBooth-Frames`.

---

## 0. Cách dùng tài liệu này

1. Đọc mục 1–2 để nắm quy tắc chung.
2. Làm theo thứ tự: **mục 6 (bản in)**, rồi **mục 5 (khung camera)**, rồi **mục 4 (từng màn)**. Bản in quyết định tỉ lệ camera, nên phải làm trước.
3. Đối chiếu với **danh sách nghiệm thu** ở mục 9 trước khi coi là xong.
4. Những điểm còn bỏ ngỏ ở mục 10 phải hỏi chủ sản phẩm, không tự quyết.

Mọi kích thước giao diện kiosk viết bằng đơn vị `u` theo design system: `u = min(1vw, 1.6vh)`. Số px trong tài liệu tính ở khung **1280×800**, tức `u ≈ 12.8px`. Khi code, đổi ra `calc(var(--u) * N)` với `N = px / 12.8`, hoặc giữ px nếu dự án đang dùng px cho chi tiết đó.

---

## 1. Quy tắc bất biến (KHÔNG được vi phạm)

| # | Quy tắc |
|---|---|
| R1 | **Mọi bản in, mọi khung, mọi sự kiện:** logo YOUNG BOOTH **thật** (PNG trong nhóm Logos của design system, cũng chính là `C:/YoungBooth-Frames/logo.png`) ở **góc dưới bên trái**, **QR ở góc dưới bên phải**. Chữ sự kiện hoặc tên khung nằm giữa hai góc đó. Không vẽ lại logo, không dùng chữ lồng tự chế. |
| R2 | **Tỉ lệ 3:2 dùng chung:** vùng in trong khung camera và **mọi ô ảnh** trên mọi khung đều đúng **3:2 (ngang)**. Phần nằm trong viền nét đứt ở màn Chụp phải được in ra **đầy đủ, không cắt**. |
| R3 | **Không xoay nghiêng** bản in xem trước (sticker do khách dán thì được nghiêng). |
| R4 | **Màn của khách không dùng emoji**, dùng bộ icon nét mảnh của design system. |
| R5 | **Mỗi màn chỉ có một nút dùng gradient** `lav → rose` (120°). Ngoại lệ: nút chụp và huy hiệu số thứ tự. |
| R6 | **Giọng văn:** tiếng Việt, xưng "bạn", câu ngắn. Nhãn nút là động từ 1–3 từ. |

---

## 2. Bốn kiểu chụp

| id | Tên | Khổ tờ | Chụp | Chọn | Bố cục bản in |
|---|---|---|---|---|---|
| `kk` | Khoảnh Khắc | 1800×1200 (6×4 ngang) | 1 | 1 | 1 ảnh lớn + dải dưới |
| `nn` | Ngọt Ngào | **1200×1800 (4×6 dọc)** | 2 | 2 | ảnh 1 trên, ảnh 2 dưới + dải dưới |
| `nk` | Nhật Ký | 1200×1800, 2 dải 2×6" cắt ở x = 600 | **6** | **4** | mỗi dải 4 ảnh xếp chồng + dải nhỏ ở đáy mỗi dải |
| `dd` | Dịu Dàng | 1800×1200 (6×4 ngang) | 4 | 4 | lưới 2×2 + dải dưới |

- Kiểu nào có `chụp = chọn` thì sang màn Chọn ảnh được **chọn sẵn tất cả**. Màn đó lúc này chủ yếu để xem lại và chụp lại.
- Ngọt Ngào **đã đổi** từ tờ ngang cắt đôi sang tờ dọc, không cắt.
- Chia Đôi hiện gộp vào thẻ Ngọt Ngào (`mergeInto: 'B'`), nhưng vẫn là tờ ngang cắt đôi → xem mục 10.
- GIF và Boomerang có thẻ riêng ở màn Chọn kiểu (nhãn **MỚI**), không có bản in. Luồng của hai kiểu này chưa thiết kế.

---

## 3. Khung chung của mọi màn (trừ Màn chờ)

**Thanh trên cùng:** lưới 3 cột `1fr auto 1fr`, cách mép trên 28px, hai bên 44px.

- **Trái — nút "Quay lại":** viên thuốc trắng, cao 52px, padding `0 26px 0 22px`, icon `back` + chữ 16px/700, bóng `0 5px 16px rgba(59,45,79,.08)`. Màn In không có nút này.
- **Giữa — StepBar 5 bước** (Chọn kiểu, Chụp, Chọn ảnh, Trang trí, In):
  - Mỗi bước là chấm tròn 26px + nhãn 14px/700, các bước nối nhau bằng vạch ngang 28×2px màu `#e8ddf0`.
  - **Bước hiện tại:** chấm nền gradient `lav → rose`, chữ trắng, quầng `0 0 0 5px rgba(165,139,218,.22)`; nhãn màu `ink`.
  - **Bước đã qua:** chấm nền `#a58bda`, dấu ✓ trắng; nhãn `#7e5cc4`.
  - **Bước chưa tới:** chấm trắng viền `#e8ddf0`, số màu `#8a7c9e`; nhãn `#6b5a8e`.
- **Phải — nút "Huỷ":** viên thuốc nền trắng 60%, chữ `#6b5a8e` 15px/700. Bấm vào là về Màn chờ và xoá toàn bộ lượt.

**Nền màn:** gradient 160° `mist #f6f1fa → blush #fbeef3`, phủ hai quầng mờ (tím góc trên-trái, hồng góc dưới-phải).

**Màu dùng nhiều:**

| Token | Mã | Dùng cho |
|---|---|---|
| `ink` | #3b2d4f | chữ chính |
| (chữ phụ) | **#6b5a8e** | chữ phụ, thay cho `muted #8a7c9e` (màu này không đạt 4.5:1 với chữ nhỏ) |
| `lav-deep` | #7e5cc4 | chữ nhấn, giá |
| `lav` | #a58bda | |
| `rose` | #e79fbc | |
| `line` | #e8ddf0 | đường kẻ, viền mảnh |
| `stage` | #2b2236 | nền vùng camera |
| `danger` | #c8557a | |
| `ok` | #5db38c | |
| `glass` | rgba(255,255,255,.74) | bề mặt nổi |

**Font:** Be Vietnam Pro cho giao diện. Bản in dùng Cormorant Garamond ("YB Serif") cho tên khung.

---

## 4. Từng màn

### 4.1 Màn chờ

- **Cột trái:**
  - Logo PNG thật, rộng 220px, bo 14px, drop-shadow `ink` 12%.
  - Tiêu đề "Bắt trọn *khoảnh khắc* của bạn": 62px/800. Riêng chữ "khoảnh khắc" dùng Dancing Script 76px, tô gradient `#8d6ccf → #d97da4`.
  - Dòng phụ 18px.
  - CTA "Chạm để bắt đầu": gradient, có vòng `ring` lan ra mỗi 2.4s.
  - Ba chip: "4 kiểu chụp", "In 6×4" tại chỗ", "Lấy ảnh qua QR".
- **Cột phải:** 4 bản in mẫu **đứng thẳng**, xếp chồng nhau, đều có bóng (vị trí trong vùng 580×640, từ sau ra trước):

  | Bản in | Toạ độ (left, top) | Rộng |
  |---|---|---|
  | Nhật Ký | 0, 70 | 260 |
  | Ngọt Ngào | 320, 0 | 230 |
  | Dịu Dàng | 210, 170 | 350 |
  | Khoảnh Khắc | 60, 320 | 450 |

  Tấm Khoảnh Khắc dùng nền kem `#f6f0e6`, chữ `#5a3a2e`, nhãn "[TÊN SỰ KIỆN] · [NGÀY]".

### 4.2 Chọn kiểu

- **Tiêu đề:** "Bạn muốn chụp kiểu nào?" 40px/800, cùng dòng là gợi ý "Chạm vào một khung" 18px `#6b5a8e`.
- **4 thẻ** (lưới 4 cột, khe 20px; thẻ nền `glass`, bo 20px, padding `14 14 18`). Mỗi thẻ gồm:
  - Ô minh hoạ cao 300px, nền `#fbf8fd`, bo 14px, chứa **bản in thu nhỏ đúng bố cục mục 6**. Kiểu ngang rộng 240px; kiểu dọc (Ngọt Ngào, Nhật Ký) rộng 180px.
  - Dòng tên 20px/800 + giá `[GIÁ]` 16px/800 `lav-deep`.
  - Badge: "Chụp 1 ảnh" / "Chụp 2 ảnh" / "Chụp 6 · chọn 4" / "Chụp 4 ảnh".
- **Chạm thẻ là đi thẳng sang màn Chụp** của kiểu đó, không có nút xác nhận. Kiểu đã chọn phải được giữ cho mọi bước sau.
- **Hàng dưới:** 2 thẻ GIF và Boomerang. Mỗi thẻ có icon tile 60px, tên 19px/800, badge **MỚI** (nền `ink`, chữ trắng), mô tả "… · nhận qua QR", giá và mũi tên.

### 4.3 Chụp

- **Bố cục:** lưới `1fr 300px`, khe 24px. Cột trái là vùng camera (mục 5), cột phải là panel `glass`.
- **Panel phải:**
  - Overline tên kiểu.
  - "Tấm X/Y" 26px/800, chữ số tabular.
  - Lưới ô 3:2 (2 cột), số ô bằng số tấm phải chụp:
    - Ô đã chụp: ảnh có viền trắng.
    - Ô đang chờ: viền `lav` + nền `lav` 14%.
    - Ô chưa tới: viền đứt `#cfc6dc`.
  - Nút chụp tròn 96px, gradient, viền trắng 6px.
  - Nút **"Tiếp tục chọn ảnh"** (nền `ink`), chỉ bật khi đã chụp đủ.
- **Hành vi:**
  - Bấm chụp là **tự chạy cả loạt**: đếm ngược 3‑2‑1 (số 110px trong vòng tròn tối 180px), flash trắng 0.4s, chụp, rồi lặp cho đến khi đủ tấm.
  - Trong lúc chạy, nút chụp bị khoá.
  - **Không có nút "Chụp lại" chụp lại tất cả ở màn này**; chụp lại từng tấm nằm ở màn Chọn ảnh.

### 4.4 Chọn ảnh

- **Tiêu đề:** "Chọn ảnh bạn thích nhất". Dòng phụ đổi theo kiểu:
  - Có chọn (Nhật Ký): "Chạm để chọn 4 ảnh · bấm Chụp lại nếu chưa ưng tấm nào".
  - `chụp = chọn`: "Chưa ưng tấm nào thì bấm Chụp lại trên tấm đó".
- **Lưới ảnh 3 cột**, mỗi ô 3:2. Mỗi ô là một wrapper `position: relative` chứa **2 nút anh em** (không lồng `button` trong `button`):
  1. **Nút chọn:** phủ kín ô. Khi chọn thì viền `lav` 3px + quầng 26%, kèm huy hiệu thứ tự (tròn 32px, gradient) ở góc trên phải.
  2. **Nút "Chụp lại":** góc dưới trái, cao 44px, nền `rgba(43,34,54,.72)`, chữ trắng, icon `redo`.
- **Chụp lại 1 tấm:**
  - Mở hộp thoại camera 780×527 ngay trên màn này (nền phủ `rgba(59,45,79,.35)`), vẫn có viền nét đứt theo mục 5.
  - Nhãn trên: "Chụp lại ảnh N · đứng trong khung sáng"; nhãn dưới: "Phần trong khung sẽ được in".
  - Đếm ngược 3‑2‑1, flash, thay đúng tấm N. Thứ tự đã chọn giữ nguyên.
  - Có nút **Huỷ** ở góc dưới phải.
- **Panel phải:** "Xem trước bản in · {Tên kiểu}" kèm bản in thu nhỏ, tự điền các ảnh đã chọn theo thứ tự (kiểu ngang rộng 300px, kiểu dọc rộng 190px). Dưới là "Đã chọn x/y" và CTA "Tiếp tục" (gradient), chỉ bật khi chọn đủ.

### 4.5 Trang trí / Chọn khung

- **Bên trái:**
  - Bản in xem trước lớn: kiểu ngang rộng 600px, kiểu dọc rộng 300px.
  - Sticker đặt bằng **% toạ độ**, để vị trí đúng ở mọi kích thước.
  - Nút Hoàn tác và Xoá sticker đang chọn (màu `danger`).
- **Panel phải:** 3 tab (Khung / Bộ lọc / Sticker), dạng segmented: tab đang chọn nền trắng, các tab còn lại trong suốt.
  - **Khung:** lưới 2 cột. Mỗi ô là **bản in thu nhỏ thật** (ngang 130px, dọc 76px), có ảnh khách và bộ lọc đang chọn. Khung đang chọn có viền `lav` + quầng.
  - **Bộ lọc:** chip Gốc, Trắng sáng, Ấm, Film, Đen trắng. Chip đang chọn **đảo màu thành trắng trên `ink`**, để không nhầm với khung đang chọn.
  - **Sticker:** bấm để dán; chạm sticker trên ảnh để chọn; thùng rác xoá sticker đang chọn; Hoàn tác gỡ sticker vừa dán.
- **CTA:** "In ảnh" (gradient).

### 4.6 In và lấy ảnh

- **Thanh trên:** chỉ có StepBar, không có Quay lại hay Huỷ.
- **Tiêu đề:** khi đang in là "Đang in ảnh của bạn…" / "Trong lúc chờ, bạn quét QR để lấy ảnh gốc"; in xong đổi thành "Ảnh của bạn đây!" / "Lấy bản in ở khay bên dưới máy".
- **Bản in xem trước đứng thẳng** (ngang rộng 520px, dọc rộng 240px), kèm sticker.
- **Thanh trạng thái:**
  - Đang in: spinner, "Đang in… N bản", %, thanh tiến trình màu `lav`.
  - In xong: chấm `ok` + "Đã in xong · N bản".
- **Panel phải:**
  - "Lấy ảnh qua QR", ô QR 200px, dòng hướng dẫn.
  - Bộ tăng/giảm "Số bản in" (nút 44px), "Mỗi bản thêm: [GIÁ]".
  - Nút **Xong** (gradient): về Màn chờ, xoá lượt.
  - Sau khi in xong, hiện "Tự quay về màn chờ sau N giây" (mặc định 30–60 giây).

---

## 5. Khung camera và viền nét đứt (màn Chụp)

Mục tiêu: **trong viền nét đứt có gì thì bản in có đúng như vậy** (R2).

```css
.camera-frame {               /* khung đen */
  position: relative;
  width: 868px; height: 585px;  /* ở 1280×800; phần trong viền = 3:2 */
  border-radius: 20px;          /* = radius-card */
  background: #2b2236;
  overflow: hidden;
}
.print-guide {                /* viền nét đứt */
  position: absolute;
  inset: 10px;                  /* cách đều 4 cạnh 10px */
  border: 2px dashed rgba(255,255,255,.8);
  border-radius: 10px;          /* = 20px - 10px → hai đường cong song song */
  pointer-events: none;
}
.camera-hint {                /* 2 nhãn nằm ĐÈ lên vùng camera */
  position: absolute; left: 50%; transform: translateX(-50%);
  padding: 6px 14px; border-radius: 999px;
  background: rgba(43,34,54,.55); color: #fff; font-weight: 600;
}
.camera-hint.top    { top: 24px; }     /* "Đứng trong khung sáng để vào ảnh in" */
.camera-hint.bottom { bottom: 24px; }  /* "Phần trong khung sẽ được in" */
```

- **Cách tính kích thước khung đen:** với chiều rộng `W` khả dụng thì `H = (W - 20) / 1.5 + 20`, để phần bên trong viền nét đứt đúng 3:2. Nếu `H` vượt chiều cao khả dụng thì tính ngược theo chiều cao.
- **Bắt buộc phía app:**
  - Video camera phủ kín khung đen (`object-fit: cover`).
  - Khi chụp, **cắt ảnh gốc đúng vùng tương ứng với phần trong viền nét đứt** (3:2), rồi dùng nguyên ảnh đã cắt đó cho ô in. Ô in đã là 3:2 nên không cắt thêm.
  - Ví dụ camera 1920×1080: vùng 3:2 lớn nhất ở giữa là 1620×1080 (bỏ 150px mỗi bên). Cần tính thêm phần 10px viền theo tỉ lệ hiển thị.

---

## 6. Bố cục bản in (một kiểu khung chuẩn cho mọi khung)

### 6.1 Thông số chuẩn

> **ĐÃ CHỐT 04/11/2026 (chủ sản phẩm):** dùng bản **an toàn** — lề `pad` **36**, QR **120** (+ viền trắng 6 → ô QR 132), dải `band` **132**, logo cao **84**, chữ dải **2 dòng** (dòng chính 48 · dòng phụ 26). Bảng dưới là bản thiết kế gốc, giữ để tham khảo; **số dùng thật nằm ở bảng 6.1b và mục 6.2**.

**6.1b Số dùng thật (px in, 300 dpi)** — nguồn duy nhất: `scripts/print_std.py` → sinh `PRINT_STD` trong `renderer/config.js`:

| Thông số | px |
|---|---|
| Lề ngoài `pad` | **36** |
| Khe giữa các ảnh `gap` (và khe ảnh ↔ dải) | **18** |
| Dải logo · chữ · QR `band` (cao) | **132** |
| Logo (cao, giữ tỉ lệ PNG 354×113 → rộng ≈ 263) | **84** |
| QR (mã) / viền trắng quanh mã / ô QR | **120 / 6 / 132** |
| Dòng chính (YB Serif = Cormorant Garamond 600) / dòng phụ (Be Vietnam Pro 600, giãn chữ 2) / khoảng cách 2 dòng | **48 / 26 / 8** |
| Nhật Ký: viền dải / padding trong dải / khe ảnh | **6 / 21 / 21** |
| Nhật Ký: logo / QR / dòng chính / dòng phụ | **72 / 120 / 40 / 22** |

Bảng thiết kế gốc (đơn vị thiết kế, tờ ngang rộng 600, tờ dọc rộng 400 → **×3 ra px in thật 300 dpi**):

| Thông số | Đơn vị thiết kế | px in (1800/1200) |
|---|---|---|
| Viền ngoài `pad` | 8 | **24** |
| Khe giữa các ảnh `gap` | 6 | **18** |
| Dải logo/QR `band` (cao) | 34 | **102** |
| Logo (cao, giữ tỉ lệ PNG 354×113) | 26 | **78** |
| QR (vuông) | 32 | **96** |
| Tên khung (Cormorant Garamond 600) | 18 | **54** |
| Dải nhỏ Nhật Ký (cao) | 32 | **96** |
| Logo / QR của dải nhỏ Nhật Ký | 26 / 30 | **78 / 90** |
| Viền dải Nhật Ký / padding trong dải / khe trong dải | 2 / 7 / 7 | **6 / 21 / 21** |

**Thuật toán** (dùng chung cho cả canvas in và bản xem trước):

```js
// R = 1.5 (3:2). availW/availH = vùng dành cho 1 ô theo bố cục.
const photoW = Math.min(availW, availH * R);
const photoH = photoW / R;
// đặt ô ảnh vào GIỮA vùng availW×availH; phần thừa là nền khung.
```

### 6.2 Toạ độ ô ảnh đã tính sẵn (px in, góc trên-trái; để nạp vào `config.js` / `frame_sets.py`)

> **Số dùng thật (đã chốt 04/11/2026, lề 36 · QR 120)** — app đọc từ `PRINT_STD.layouts`, KHÔNG hard-code nơi khác:
>
> | Kiểu | Tờ | Ô ảnh (x, y, w×h) | Dải dưới (logo · chữ · QR) |
> |---|---|---|---|
> | A Khoảnh Khắc | 1800×1200 | (166, 36) **1467×978** | y 1032→1164 · logo (36, 1056) cao 84 · chữ tâm (900, 1098) rộng 1154 · ô QR (1632, 1032) |
> | B Ngọt Ngào | 1200×1800 dọc | (36, 50) · (36, 848) **1128×752** | y 1632→1764 · logo (36, 1656) · chữ tâm (600, 1698) rộng 554 · ô QR (1032, 1632) |
> | C Nhật Ký | 1200×1800, cắt x=600 | dải 1 x 63 / dải 2 x 636; y 63 · 418 · 773 · 1128; **501×334** | mỗi dải: viền 6 (x 36 / 609, rộng 555, y 36→1764); dải nhỏ y 1483→1737: 2 dòng chữ trên (tâm y 1540, rộng 501), hàng dưới logo cao 72 (y 1635) + ô QR (432 / 1005, 1605) |
> | F Dịu Dàng | 1800×1200 | (104, 36) · (976, 36) · (104, 534) · (976, 534) **720×480** | giống A |
>
> Nhật Ký: ảnh rộng hết dải nên xếp sát trên, phần còn lại (254px) là dải nhỏ — đủ chỗ cho 2 dòng chữ **và** logo + QR 120.
> Toạ độ bên dưới là bản thiết kế gốc (lề 24, QR 96), chỉ để tham khảo.

**A · Khoảnh Khắc** (1800×1200)
- Ô ảnh: x 126, y 24, **1548×1032**.
- Dải dưới: y 1074 → 1176, gồm logo (x 24, cao 78, căn giữa dọc) · tên khung (căn giữa, x 900) · QR (x 1680, cạnh 96).

**F · Dịu Dàng** (1800×1200, lưới 2×2)
- Ô ảnh **760×507** (≈3:2): (77.5, 24) · (962.5, 24) · (77.5, 549) · (962.5, 549).
- Dải dưới: y 1074 → 1176.

**B · Ngọt Ngào** (1200×1800, dọc)
- Ô ảnh **1152×768**: ảnh 1 (24, 43.5), ảnh 2 (24, 868.5).
- Dải dưới: y 1674 → 1776, logo · tên · QR như trên.

**C · Nhật Ký** (1200×1800, 2 dải giống hệt nhau)
- Dải 1 nằm từ x 24, dải 2 từ x 609, mỗi dải rộng 567 (đối xứng quanh đường cắt x = 600). Mỗi dải có viền 6px màu chữ của khung.
- Ô ảnh **513×342**, x = 51 (dải 1) / 636 (dải 2); y = 69.75 · 470.25 · 870.75 · 1271.25.
- Dải nhỏ ở đáy mỗi dải: y 1653 → 1749, logo trái, QR phải (90).

> Làm tròn toạ độ khi ghi vào config. Ô trong suốt của PNG overlay phải trùng toạ độ ô ảnh.

### 6.3 Danh mục khung

**Mọi khung dùng chung bố cục trên. Khung chỉ khác nhau ở màu.**

| Kiểu | Khung (tên – nền – màu chữ) |
|---|---|
| Khoảnh Khắc | Gallery Navy `#1c2541`/`#c9a961` · Cỏ Bốn Lá – Sage `#e7eddf`/`#4f6b45` · Cosmos – Tạp Chí `#f4eefb`/`#3b2d4f` · Polaroid – I Love You `#ffffff`/`#c8557a` |
| Ngọt Ngào | Ngọt Ngào Hồng `#fbf1ee`/`#8c4a5a` · Save The Date – Trắng `#ffffff`/`#5a3a2e` · Scrapbook `#faf6ef`/`#333333` |
| Nhật Ký | Chocolate YoungBooth `#f3ebdd`/`#5a3a2e` · Save The Date – Trắng `#ffffff`/`#5a3a2e` · Bầu Trời Sao `#1c2541`/`#f7d774` · Cosmos – Ngà `#fbf3e9`/`#7a5a48` |
| Dịu Dàng | Pastel Hàn Quốc `#fbf3e9`/`#d86a8a` · Pha Lê Hồng `#fce8ee`/`#8c4a5a` · Bầu Trời Sao – Tím Đêm `#2e2240`/`#e8ddf0` · Cosmos – Lưới `#f4eefb`/`#3b2d4f` |

> ⚠ Màu trên là màu thiết kế tạm. Khung thật có hoạ tiết PNG thì lấy màu nền và màu chữ từ PNG.

**Thêm khung mới:** chỉ cần khai báo `{ id, name, kind, bg, ink, png? }`. Bố cục, logo và QR do app tự vẽ theo mục 6.1, **không vẽ logo, QR hay tên vào PNG** (giữ đúng quy tắc của design system). Khung sự kiện thì đặt id dạng `EV-<kiểu>-<tên>`.

---

## 7. Gợi ý cấu trúc code

```js
// renderer/config.js — gợi ý
export const PRINT = { ratio: 1.5, pad: 24, gap: 18, band: 102, logoH: 78, qr: 96,
  nk: { stripBorder: 6, stripPad: 21, miniBand: 96, miniQr: 90 } };

export const STYLES = {
  kk: { name: 'Khoảnh Khắc', sheet: [1800, 1200], shoot: 1, pick: 1 },
  nn: { name: 'Ngọt Ngào',   sheet: [1200, 1800], shoot: 2, pick: 2 },
  nk: { name: 'Nhật Ký',     sheet: [1200, 1800], shoot: 6, pick: 4, cutX: 600 },
  dd: { name: 'Dịu Dàng',    sheet: [1800, 1200], shoot: 4, pick: 4 },
};

// layoutSlots(kind) -> [{x,y,w,h}] tính theo mục 6.1 (không hard-code nếu được)
// composePrint(kind, frame, photos, stickers, qrDataUrl):
//   1) tô nền frame.bg  2) vẽ ảnh đã cắt 3:2 vào từng slot  3) phủ frame.png (nếu có)
//   4) vẽ logo trái + tên khung giữa + QR phải ở dải dưới (Nhật Ký: ở đáy mỗi dải)
//   5) vẽ sticker theo % toạ độ
```

**State một lượt chụp:**

```js
{ kind, shots: [blob…], versions: {index: n}, selected: [idx…], frameId, filter, stickers: [{id, xPct, yPct, rot}], copies }
```

Kiểu `kind` được chọn ở bước 1 và **truyền xuyên suốt** các bước. Đây là lỗi dễ gặp nhất: màn Chụp phải đọc đúng `kind` để biết chụp bao nhiêu tấm.

---

## 8. Thứ tự triển khai đề xuất

1. `config.js`: thêm `PRINT`, `STYLES` và danh mục khung (mục 6, 7).
2. `composePrint()`: vẽ bản in theo mục 6, xuất PNG 300 dpi. In thử 4 kiểu.
3. Màn Chụp: khung camera + viền nét đứt + cắt ảnh 3:2 (mục 5, 4.3).
4. Màn Chọn ảnh: chụp lại từng tấm (4.4).
5. Màn Trang trí: ô khung thu nhỏ dùng chính `composePrint()` ở cỡ nhỏ (4.5).
6. Màn Chọn kiểu, Màn chờ, màn In (4.1, 4.2, 4.6). Bỏ nút "Chụp lại" chụp lại tất cả ở màn Chụp.
7. Chạy lại `py scripts/make-frames.py sets` và `config` nếu đổi khung PNG. Đóng gói lại app nếu sửa `config.js`.

---

## 9. Danh sách nghiệm thu

- [ ] Chọn Khoảnh Khắc → màn Chụp hiện "Tấm 1/1", 1 ô. Ngọt Ngào 2 ô, Nhật Ký 6 ô, Dịu Dàng 4 ô.
- [ ] Màn Chụp: viền nét đứt cách đều 4 mép khung đen 10px, bo góc nhỏ hơn khung 10px; hai nhãn đè lên camera.
- [ ] Đứng sát mép trong của viền nét đứt, chụp, in ra: **không mất phần nào** ở cả 4 kiểu.
- [ ] Mọi bản in: logo thật ở góc dưới trái, QR ở góc dưới phải; Nhật Ký có cả hai ở đáy **mỗi dải**.
- [ ] Ô ảnh ở mọi khung đúng 3:2 (sai số ≤ 1px).
- [ ] Ngọt Ngào in tờ dọc, ảnh 1 trên, ảnh 2 dưới.
- [ ] Chọn ảnh: "Chụp lại" chỉ thay đúng 1 tấm; thứ tự đã chọn và bản xem trước cập nhật đúng.
- [ ] Trang trí: đổi khung hoặc bộ lọc thì bản lớn và ô khung thu nhỏ đổi theo; sticker giữ đúng vị trí khi sang màn In.
- [ ] Không bản xem trước nào bị xoay nghiêng; màn của khách không có emoji; mỗi màn chỉ một nút gradient.
- [ ] Huỷ ở bất kỳ bước nào → về Màn chờ, xoá lượt. Màn In tự về Màn chờ sau thời gian chờ.
- [ ] QR trên bản in quét được bằng ít nhất 3 điện thoại khác nhau (xem mục 10).

---

## 10. Điểm còn bỏ ngỏ — hỏi chủ sản phẩm trước khi làm

> **Đã chốt 04/11/2026:** điểm 1 + 2 → lề 36, QR 120 (mục 6.1b). Điểm 3 → bỏ Chia Đôi, khung Chia Đôi trỏ sang khung Ngọt Ngào cùng tên (mục 12.4). Điểm 7 → giữ hoạ tiết khung cũ, dời ô ảnh về toạ độ chuẩn (mục 12). Còn mở: 4, 5, 6.

1. **Cỡ QR:** QR 96px (≈8mm) nhỏ hơn mức tối thiểu 120px mà design system đang quy định. Cần in thử và quét; nếu ổn thì cập nhật design system.
2. **Lề an toàn:** design system yêu cầu chừa ≥ 36px ở mọi mép (máy in hụt mép 1–2mm), nhưng `pad` hiện là 24px, nên logo và QR nằm sát mép. Cần in thử: nếu bị hụt mép thì tăng `pad` lên 36 (ảnh sẽ nhỏ đi một chút).
3. **Chia Đôi:** vẫn là tờ ngang cắt đôi nhưng đang gộp vào thẻ Ngọt Ngào (giờ là tờ dọc). Cần quyết định tách thành thẻ riêng hay bỏ.
4. **Khổ camera thật** của kiosk (16:9, 4:3 hay 3:2?). Ảnh hưởng đến phần ảnh gốc bị bỏ khi cắt về 3:2. Nếu đổi tỉ lệ chung thì đổi **một số** `PRINT.ratio` cho cả camera lẫn ô in.
5. **Giá** của từng kiểu, GIF/Boomerang và bản in thêm đang để `[GIÁ]`.
6. **Luồng GIF/Boomerang** chưa thiết kế.
7. **Màu và PNG thật** của từng khung (bảng 6.3 là màu tạm).

---

# PHỤ LỤC (bổ sung 05/11/2026) — Sự kiện, Trường cấp 3, chuẩn hoá khung cũ

> Viết cùng cách với mục 1–9: quy tắc R1–R6 và bố cục bản in mục 6 áp dụng **y nguyên** cho luồng sự kiện và khung trường.
> Phần bản in (mục 12–14) **đã làm trong code**; phần giao diện các màn (mục 11.2) làm ở lượt sau cùng với mục 4.

## 11. Luồng sự kiện

### 11.1 Nguyên tắc

- Admin bật **Luồng sự kiện** và chọn 1 hồ sơ sự kiện (webadmin `/admin` hoặc ⚙️ Cài đặt). Khi bật, khách **chỉ** thấy luồng của sự kiện đó; tắt → về luồng thường. Không đổi giữa lượt chụp của khách (áp dụng khi về Màn chờ).
- **Cùng 5 bước, cùng StepBar** như luồng thường (Chọn kiểu · Chụp · Chọn ảnh · Trang trí · In). Chỉ khác: chữ màn chờ, danh sách kiểu, danh sách khung, chữ trên bản in, thanh toán.
- **Kiểu chụp = 4 kiểu chuẩn** `kk / nn / nk / dd` (trong code: `A / B / C / F`); sự kiện chọn kiểu nào được dùng (`event.modes`). Bố cục bản in **giống hệt mục 6** — sự kiện không có bố cục riêng.
- Thanh toán của sự kiện **mặc định tắt** (`event.payment.enabled = false`) → bỏ qua bước trả tiền, giá trên thẻ ẩn đi.
- Giới hạn số lần In mỗi lượt (`event.print.maxPrintsPerSession`).

### 11.2 Từng màn (khác gì so với mục 4)

| Màn | Luồng sự kiện |
|---|---|
| **Màn chờ** (4.1) | Giữ bố cục 2 cột. Cột trái: logo YOUNG BOOTH thật + **badge tên sự kiện** (viên thuốc nền `glass`, chữ `lav-deep` 16px/800) ngay dưới logo; tiêu đề = `event.home.title` (62px/800, phần nhấn bằng Dancing Script như 4.1); dòng phụ = `event.home.subtitle`; CTA = `event.home.buttonLabel` (mặc định "Chạm để bắt đầu"). Sự kiện miễn phí → **thay 3 chip** bằng 1 chip "Miễn phí · nhận ảnh qua QR". Cột phải: tối đa **3 bản in mẫu đứng thẳng** dùng chính khung của sự kiện (ảnh minh hoạ + chữ sự kiện thật). |
| **Chọn kiểu** (4.2) | Tiêu đề "Bạn muốn chụp kiểu nào?", dòng gợi ý = tên sự kiện. Chỉ hiện thẻ của `event.modes`; ô minh hoạ = khung **mặc định của sự kiện** cho kiểu đó. Không hiện giá khi miễn phí. GIF/Boomerang chỉ hiện khi `allowAnimated`. **Sự kiện chỉ có 1 kiểu → bỏ màn này**, chạm CTA là vào thẳng màn Chụp (StepBar: bước 1 hiện "đã qua"). |
| **Chụp / Chọn ảnh** (4.3, 4.4) | Y nguyên. |
| **Trang trí** (4.5) | Tab **Khung** chỉ có khung sự kiện gán cho kiểu đó (`event.frames[kiểu]`); chỉ 1 khung → ẩn tab Khung. Bộ lọc + Sticker như thường. |
| **In** (4.6) | Có giới hạn in → bộ số bản chặn ở số còn lại, dòng "Còn N lần in cho lượt này"; hết lượt → nút In khoá, chữ "Đã in đủ số bản của sự kiện". Xong / hết giờ chờ → về **Màn chờ sự kiện**. |
| **Giao diện riêng** (`theme.style = 'custom'`) | Tuỳ chọn cho ban tổ chức muốn màu riêng: chỉ thay token màu (`--ev-bg`, `--ev-accent`, `--ev-text`), ảnh nền màn chờ, logo sự kiện **bên cạnh** logo YOUNG BOOTH (không thay). Vẫn giữ R4–R6 (không emoji, 1 nút gradient mỗi màn — gradient lấy từ `accent`). |

### 11.3 Bản in sự kiện

- Bố cục mục 6, **R1 giữ nguyên**: logo YOUNG BOOTH thật góc dưới trái, QR góc dưới phải — kể cả khi sự kiện có logo riêng (logo sự kiện, nếu có, nằm trong PNG hoạ tiết, không đè dải dưới).
- **Dải chữ 2 dòng** ở giữa dải dưới:

  | Loại sự kiện | Dòng chính (48px) | Dòng phụ (26px) |
  |---|---|---|
  | Đám cưới / đám hỏi | `name1` `conn` `name2` — vd "Minh Thư & Kuan Hsun" | ngày · lời cảm ơn — vd "09.07.2026 · Thank you" |
  | Sinh nhật | tên / "HAPPY BIRTHDAY" | ngày · lời chúc |
  | Doanh nghiệp / trường | tên sự kiện — vd "ORIENTATION day" | khẩu hiệu — vd "Future Starts Here" |

- Chữ do admin nhập **một lần cho cả sự kiện** (`event.texts[id]`; ô trong webadmin sinh tự động từ chữ của các khung đã chọn). Ô trống → bỏ phần đó; ký tự nối (`conn`) chỉ in khi có chữ ở **cả hai** bên; ô ngày trống = ngày hôm nay; dòng chính trống hết = tên khung.
- Dài quá → tự thu nhỏ tới 55%, vẫn dài thì cắt và thêm "…" (không tràn sang logo/QR).
- Không lấy chữ đã nhập ở luồng thường (tránh in nhầm tên của đám cưới khác).

### 11.4 Khung sự kiện hiện có (sau chuẩn hoá)

| id | Kiểu | Hoạ tiết | Dòng chính / dòng phụ (mặc định) |
|---|---|---|---|
| `EV-A-cs-n1` Cỏ Bốn Lá | kk | giữ (cỏ, lá màu nước) | Yêu Thương + Hạnh Phúc / ngày |
| `EV-A-rv-n1`, `EV-B-rv-d2` Đỏ Rượu Vang | kk, nn | **chỉ màu** `#6e0b16`/`#f5efe6` | Love Forever / ngày · Thank You |
| `EV-A-lc-n1`, `EV-F-lc-n3` Chanh Vàng | kk, dd (**4 ảnh**, trước là 3) | giữ | Love / ngày |
| `EV-A-bc-d1` Báo Cũ | kk | **chỉ màu** `#efe7d3`/`#4e4434` | THE DAILY / Ấn bản đặc biệt |
| `EV-B-pl-n2` Polaroid Băng Dính | nn | **chỉ màu** | Young Booth / ngày |
| `EV-A-sv-n1` Sao Vàng Nền Đen | kk | giữ | tên khung / ngày |
| `EV-B-ht-d2` Cưới Hoa Trắng | nn | **chỉ màu** `#f6f1e6`/`#3f5446` | MINH VIỆT & HÀ VY / 20.09.26 · lời cảm ơn |
| `EV-A-nc-n1` Cưới Nơ Cherry | kk | **chỉ màu** `#f8f2e7`/`#7a1e22` | Kim Ngân & Khắc Bình / ngày |
| `EV-B-orientation`, `EV-C-orientation` Orientation Day | nn, nk (**4 ảnh**, trước là 3) | giữ (nền xanh, mây) | ORIENTATION day / Future Starts Here |

"Chỉ màu" = hoạ tiết cũ gắn chặt vào bố cục cũ (cột báo, rèm hoa, nơ, trái tim đặt tay…) nên chưa chuyển được; vẽ lại theo mục 14 khi cần. Không còn khung 3 ảnh: mọi khung dùng đúng số ô của kiểu (kk 1 · nn 2 · nk 4 · dd 4).

## 12. Chuẩn hoá khung đang có (đã làm)

### 12.1 Cách chuyển

- Toàn bộ **64 khung** (khung mặc định của 4 kiểu, khung "Chọn khung", khung dịp lễ, khung trường, khung sự kiện) dùng bố cục mục 6.
- **Giữ hoạ tiết** (nền, sao, pha lê, cỏ, cờ, hoa văn…): vẽ lại PNG bằng chính phong cách cũ trên toạ độ chuẩn. Hoạ tiết đặt tay theo toạ độ cũ bị bỏ; hoạ tiết rải ngẫu nhiên tự tránh ô ảnh và dải dưới.
- PNG **không còn** logo, chữ, QR (R1). Ô ảnh luôn **khoét trong suốt sau cùng** → không hoạ tiết nào đè lên ảnh khách (R2).
- Ô ảnh **góc vuông** (không bo, không hình mây) để phần trong viền nét đứt in ra đủ.
- PNG mới ở `C:\YoungBooth-Frames\std\` (bộ cũ giữ nguyên ở thư mục gốc để quay lại nếu cần).

### 12.2 Khung mặc định của 4 kiểu (chỉ màu, theo bảng 6.3)

| Kiểu | id | Nền / chữ |
|---|---|---|
| Khoảnh Khắc | `A-default` Gallery Navy | `#1c2541` / `#c9a961` |
| Ngọt Ngào | `B-default` Ngọt Ngào Hồng | `#fbf1ee` / `#8c4a5a` |
| Ngọt Ngào | `B-scrapbook` Scrapbook (thay Chia Đôi) | `#faf6ef` / `#333333` |
| Nhật Ký | `C-default` Chocolate YoungBooth | `#f3ebdd` / `#5a3a2e` |
| Dịu Dàng | `F-default` Pastel Hàn Quốc | `#fbf3e9` / `#d86a8a` |

### 12.3 Khung còn lại

- **Giữ hoạ tiết:** Cỏ Bốn Lá, Pha Lê Trắng/Hồng, Ngôi Sao Đen/Dày, Sao Kim Tuyến (+Hồng), Bầu Trời Sao (+Tím Đêm), toàn bộ khung Quốc Khánh (02.09, Tia Nắng Pháo Hoa, Độc Lập Xanh/Đỏ Bóng/Trắng Cờ Hoa/Đỏ Thẫm, 2.9 Đỏ Trắng, Không Gì Quý Hơn, Thư Bưu Chính), Trung Thu, Tết Trường.
- **Chỉ màu:** Save The Date, Cosmos (5 khung), Music Player (2), Polaroid – I Love You.
- Màu chữ dải dưới chọn theo nền (nền tối → chữ sáng); danh sách đầy đủ ở `COLORS` trong `scripts/print_std.py`.

### 12.4 Chữ trên khung (⚙️ Cài đặt → Chữ trên khung)

Mỗi nhóm chữ giờ chỉ còn ô cho **dòng chính** và **dòng phụ** (giữ id cũ, nên chữ đã nhập trước đây vẫn dùng được). Khung không có nhóm riêng dùng chung nhóm **"Khung thường"**: Dòng chính (trống = tên khung) + Ngày. Ô bị bỏ vì không còn chỗ in: Năm (Tết Trường), Đoạn dài (Thư Bưu Chính), Số lớn (Không Gì Quý Hơn), chữ trong thanh tìm kiếm (Cosmos).

### 12.5 Chia Đôi

Bỏ khỏi bản in chuẩn (Ngọt Ngào giờ là tờ dọc không cắt). Khung đã lưu trong cài đặt / sự kiện tự trỏ sang: `D-default → B-scrapbook`, `D-std-white → B-std-white`, `D-tet-truong → B-tet-truong` (`STD_ALIASES`).

## 13. Khung Trường cấp 3 ("Tết Trường – Đỏ Son")

- 4 khung `A/B/C/F-tet-truong`, nhóm **"Khung Trường cấp 3"**, **ẩn mặc định**, bật trong ⚙️ Cài đặt → Khung dịp lễ / sự kiện (giống Quốc Khánh). Dùng được làm khung cho sự kiện của trường.
- **Hoạ tiết giữ:** nền đỏ son `#a3192b` + hoa văn sóng `#8a1225`, viền kem quanh từng tấm/dải, ô ảnh viền kem 9px + bóng hồng `#f4a39b`, sao lấp lánh vàng. Sticker cắt dán (cành mai, lì xì, máy ảnh, bánh chưng, huy chương, sách) đặt ở **lề trống** của Khoảnh Khắc và cột giữa của Dịu Dàng; Ngọt Ngào và Nhật Ký kín lề nên chỉ có hoạ tiết + sao.
- **Bỏ so với bản cũ:** ô ảnh hình mây (cắt mất góc ảnh, trái R2), thẻ trường in trong PNG, chữ "YOUNG BOOTH" vàng (thay bằng logo thật ở dải dưới, R1), số Năm nghiêng.
- **Dải dưới:** chữ vàng kem `#f7d98a`.

  | Dòng | Ô trong Cài đặt | Mặc định |
  |---|---|---|
  | Chính (48px) | Tên trường | TRƯỜNG THPT YOUNG BOOTH |
  | Phụ (26px) | Khóa · Khẩu hiệu | Khóa 2023 – 2026 · THANH XUÂN |

  Gợi ý khẩu hiệu: TUỔI HỌC TRÒ · MÃI MỘT THỜI ÁO TRẮNG · NHỚ MÃI THANH XUÂN · 12 NĂM MỘT HÀNH TRÌNH.
- Đổi trường = sửa chữ trong Cài đặt, không cần sinh lại PNG. Logo trường (`assets\truong\logo.png`) **không còn in** trong bố cục chuẩn; nếu cần thì đưa vào hoạ tiết (mục 14), đặt ở lề, không đè dải dưới.

## 14. Thêm khung mới (chủ app làm nhiều lần)

**Cách 1 — chỉ màu (nhanh nhất, không cần vẽ):** thêm 1 dòng vào `DEFAULTS` trong `scripts/print_std.py`: `dict(id='A-ten-khung', mode='A', name='Tên hiện cho khách', background='#…', ink='#…')`. Khung sự kiện thì thêm `lib='event'` và đặt id `EV-<kiểu>-<tên>`.

**Cách 2 — hoạ tiết vẽ bằng script:** viết phong cách mới trong `scripts/frame_sets.py` (`STYLES['ten'] = (ve_nen, ve_hoa_tiet)`) và `add(id=…, mode=…, style='ten', background=…)`. Hoạ tiết rải bằng `scatter()` tự tránh ô ảnh và dải dưới. Không vẽ logo, chữ, QR.

**Cách 3 — PNG vẽ tay (Canva/Photoshop):**
1. Lấy thumb của kiểu cần làm trong `C:\YoungBooth-Frames\std\` (vd `A-default-thumb.png`) làm mẫu, hoặc dùng toạ độ mục 6.2.
2. Vẽ PNG đúng cỡ tờ (A/F 1800×1200, B/C 1200×1800), **ô ảnh trong suốt đúng toạ độ 6.2**, chừa trống dải dưới (không đặt gì lên vùng logo/chữ/QR), lề ≥ 36px.
3. Chép vào `C:\YoungBooth-Frames\std\` (khung sự kiện: `std\events\<bộ>\`), kèm `*-thumb.png` rộng ~300px.
4. Khai báo 1 dòng: `{ id, name, std: '<A|B|C|F>', textGroup, background, ink, overlay, thumb, texts }`. `texts` lấy theo một nhóm có sẵn trong `STD_GROUPS` (mỗi ô có `role: 'title' | 'sub'`) hoặc thêm nhóm mới.

Sau khi sửa `frame_sets.py` / `print_std.py`: chạy `py scripts/make-frames.py std config` (sinh PNG + thumb + khối khai báo trong `config.js`), rồi đóng gói lại app.

## 15. Nghiệm thu bổ sung

- [ ] Mọi khung in ra: ô ảnh 3:2, logo thật trái, QR phải, 2 dòng chữ giữa; Nhật Ký có đủ ở **cả hai dải**; không chi tiết nào cách mép < 36px.
- [ ] Không hoạ tiết nào đè lên ảnh khách; không còn ô hình mây/bo góc.
- [ ] Sự kiện đám cưới: nhập 2 tên + ngày → mọi khung của sự kiện in "Tên 1 & Tên 2" / ngày. Xoá 1 tên → không còn dấu "&" thừa.
- [ ] Tên rất dài → thu nhỏ hoặc cắt "…", không đè logo/QR.
- [ ] Bật Khung Trường cấp 3, nhập "TRƯỜNG THPT LÊ QUÝ ĐÔN" / "Khóa 2023 – 2026" / "TUỔI HỌC TRÒ" → 4 khung in đúng, đủ dấu.
- [ ] Sự kiện đã lưu khung Chia Đôi hoặc khung 3 ảnh → vẫn mở được (khung Ngọt Ngào / khung 4 ảnh tương ứng).
- [ ] Ngọt Ngào in tờ dọc đúng chiều trên DNP (app tự xoay theo driver).
