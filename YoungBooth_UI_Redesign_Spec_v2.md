# YoungBooth — Đặc tả thiết kế lại UI/UX (để triển khai vào app)

> **Dành cho:** trợ lý code trong VS Code (Claude Code / Copilot) và dev của YoungBooth.
> **Mục tiêu:** làm lại giao diện kiosk và bố cục bản in của app YoungBooth đúng như bản thiết kế dưới đây.
> **Ngày:** 04/11/2026 · cập nhật 10/11/2026 (nhiều luồng: mục 11–14; chỉnh màu ảnh: mục 15; quy tắc chất lượng ảnh R7: mục 16)
>
> **Nguồn tham chiếu (chỉ chủ tài khoản mở được, cần đăng nhập claude.ai):**
> - Canvas thiết kế: https://claude.ai/artifact/2DNhhCzFbxauYb7N2vadQ1 — các trang "Luồng Normal · Thiết kế", "Luồng Normal · Theo từng kiểu", "Cấu hình luồng", "Luồng Birthday", "Luồng Event", "Luồng Wedding". Artboard **Prototype** (Normal) và artboard **01 Màn chờ** của mỗi luồng chạy thử được cả luồng.
> - Bản sao mã nguồn thiết kế đọc được ngay trong VS Code: thư mục `YoungBooth_UI/design/` (xem `YoungBooth_UI/README.md`).
> - Design system: https://claude.ai/artifact/DToZU6Dr1Vk23wqCj5RnFi — mục **Khung in** đã ghi các quy tắc ở tài liệu này.
>
> **Phạm vi code trong app (theo design system):** app viết bằng HTML/CSS/JS thuần (Electron). Giao diện ở `renderer/styles.css` và `app.js`, khai báo khung ở `renderer/config.js`. Toạ độ và hình vẽ của khung nằm trong `scripts/frame_sets.py`; sinh lại bằng `py scripts/make-frames.py sets` và `py scripts/make-frames.py config`. File PNG khung ở `C:/YoungBooth-Frames`.

---

## 0. Cách dùng tài liệu này

1. Đọc mục 1–2 để nắm quy tắc chung.
2. Làm theo thứ tự: **mục 6 (bản in)**, rồi **mục 5 (khung camera)**, rồi **mục 4 (từng màn)**. Bản in quyết định tỉ lệ camera, nên phải làm trước.
3. Đối chiếu với **danh sách nghiệm thu** ở mục 9 trước khi coi là xong.
4. Những điểm còn bỏ ngỏ ở mục 10 phải hỏi chủ sản phẩm, không tự quyết.
5. Sau khi luồng Normal chạy đúng, làm **mục 11** (bật/tắt luồng + màn Chọn dịp), rồi **mục 12** (Birthday). **Mục 13** (Wedding) và **mục 14** (Event) dùng lại khung xương của Birthday, chỉ khác màn chờ, bộ lọc, khung, sticker. Cuối cùng làm **mục 15** (15 thanh chỉnh màu cho nhân viên + 3 thanh cho khách + làm mịn da).
6. Khung và sticker của Birthday / Wedding / Event hiện là **bản tạm** — code theo cấu trúc dữ liệu, chủ sản phẩm sẽ bổ sung file thật sau.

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
| R7 | **Không làm giảm chất lượng ảnh.** Không làm nhoè, làm mờ, giảm độ phân giải hay nén ảnh xấu đi ở bất kỳ bước nào: chụp, phóng to, chỉnh màu, làm mịn da, in, GIF, Boomerang. Chi tiết ở mục 16. |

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

Đo theo đơn vị thiết kế (tờ ngang rộng 600, tờ dọc rộng 400) → **×3 ra px in thật 300 dpi**:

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

1. **Cỡ QR:** QR 96px (≈8mm) nhỏ hơn mức tối thiểu 120px mà design system đang quy định. Cần in thử và quét; nếu ổn thì cập nhật design system.
2. **Lề an toàn:** design system yêu cầu chừa ≥ 36px ở mọi mép (máy in hụt mép 1–2mm), nhưng `pad` hiện là 24px, nên logo và QR nằm sát mép. Cần in thử: nếu bị hụt mép thì tăng `pad` lên 36 (ảnh sẽ nhỏ đi một chút).
3. **Chia Đôi:** vẫn là tờ ngang cắt đôi nhưng đang gộp vào thẻ Ngọt Ngào (giờ là tờ dọc). Cần quyết định tách thành thẻ riêng hay bỏ.
4. **Khổ camera thật** của kiosk (16:9, 4:3 hay 3:2?). Ảnh hưởng đến phần ảnh gốc bị bỏ khi cắt về 3:2. Nếu đổi tỉ lệ chung thì đổi **một số** `PRINT.ratio` cho cả camera lẫn ô in.
5. **Giá** của từng kiểu, GIF/Boomerang và bản in thêm đang để `[GIÁ]`.
6. **Luồng GIF/Boomerang** chưa thiết kế.
7. **Màu và PNG thật** của từng khung (bảng 6.3 là màu tạm).

---

## 11. Nhiều luồng chụp (Normal · Birthday · Event · Wedding)

Toàn bộ tài liệu từ mục 1 đến mục 10 mô tả **luồng Normal**, tức luồng mặc định. App phải hỗ trợ thêm các luồng **Birthday**, **Event** và **Wedding**. Mỗi luồng **khác hoàn toàn** với Normal, kể cả màn hình, các bước và **bộ khung riêng**. Thiết kế màn hình của 3 luồng này sẽ bổ sung sau.

### 11.1 Cấu hình (màn Cài đặt của nhân viên → "Luồng chụp")

```js
// renderer/config.js — gợi ý
export const FLOWS = {
  normal:   { label: 'Thường ngày', enabled: true,  frames: FRAMES_NORMAL },
  birthday: { label: 'Sinh nhật',   enabled: false, frames: [] },   // khung thêm sau
  event:    { label: 'Sự kiện',     enabled: false, frames: [] },
  wedding:  { label: 'Đám cưới',    enabled: false, frames: [] },
};
export const DEFAULT_FLOW = 'normal';
```

- Mỗi luồng có **công tắc bật/tắt**.
- **Luồng mặc định luôn bật**, công tắc của nó bị khoá, và nó luôn đứng đầu danh sách.
- Mặc định là `normal`. Nhân viên có thể chọn "Đặt mặc định" cho một luồng khác đang bật.
- Luồng đang bật mà **chưa có khung nào** thì hiện cảnh báo trên màn Cài đặt; vẫn cho bật nhưng phải cảnh báo.
- Lưu cấu hình ở nơi nhân viên chỉnh được không cần cài lại app, ví dụ file JSON trong `C:/YoungBooth-Frames` hoặc webadmin `:3737/admin` như khung sự kiện. Cấu hình áp dụng từ lượt chụp tiếp theo.

### 11.2 Hành vi phía khách

- **Chỉ 1 luồng bật:** Màn chờ → "Chạm để bắt đầu" → vào thẳng luồng đó, không hỏi gì.
- **Từ 2 luồng bật trở lên:** Màn chờ → "Chạm để bắt đầu" → màn **"Hôm nay bạn chụp cho dịp gì?"**.
  - Màn này hiện thẻ của các luồng đang bật, luồng mặc định đứng đầu và có viền nổi bật.
  - Chọn xong là vào luồng tương ứng.
  - Có Quay lại và Huỷ; không có StepBar, vì đây là bước trước bước 1 của từng luồng.
- **Tên hiển thị cho khách (tiếng Việt):**

  | id | Tên hiển thị |
  |---|---|
  | `normal` | Thường ngày |
  | `birthday` | Sinh nhật |
  | `event` | Sự kiện |
  | `wedding` | Đám cưới |

### 11.3 Khung theo luồng

- Danh mục khung được **tách theo luồng**: `frames[flow][kind]`. Nút "Chọn khung" ở bước Trang trí **chỉ hiện khung của luồng đang chạy**. Không trộn khung giữa các luồng.
- Thư mục gợi ý: `C:/YoungBooth-Frames/flows/<flow>/` (mỗi luồng một `frames.json`). Khung của Normal giữ ở vị trí hiện tại.
- Các quy tắc thương hiệu ở mục 1 (logo trái, QR phải, ô ảnh 3:2) **vẫn áp dụng cho mọi luồng**, trừ khi chủ sản phẩm quyết định khác cho một luồng cụ thể.
- `state` của một lượt chụp thêm trường `flow`, được chọn trước `kind` và truyền xuyên suốt.

### 11.4 Nghiệm thu bổ sung

- [ ] Mặc định chỉ Normal bật → khách vào thẳng Normal như mục 4.
- [ ] Bật thêm 1 luồng → sau "Chạm để bắt đầu" hiện màn Chọn dịp với 2 thẻ, Normal đứng đầu.
- [ ] Không tắt được luồng mặc định. Đổi mặc định sang luồng khác thì luồng đó đứng đầu ở cả Cài đặt và màn Chọn dịp.
- [ ] Trang trí của một luồng chỉ hiện khung của luồng đó.

## 12. Luồng Birthday

Thiết kế tham chiếu: trang **"Luồng Birthday"** trên canvas (artboard `BD-01` → `BD-05`, component `BirthdayFlow.dc.html`). Luồng này độc lập với Normal: có màn chờ riêng, bộ khung riêng và đầu ra GIF / Boomerang.

### 12.1 Các bước

| # | Màn | Nội dung |
|---|---|---|
| 1 | Màn chờ | "Happy Birthday" + **tên người sinh nhật** + **ảnh chờ** (ảnh của người sinh nhật, nhân viên tải lên) + dòng "Tròn [tuổi] tuổi". Nút "Chạm để chụp mừng sinh nhật". |
| 2 | Chọn khung | 4 kiểu, ảnh mẫu dùng khung Birthday: Khoảnh Khắc **1**, Ngọt Ngào **2**, Nhật Ký **3**, Dịu Dàng **4** ảnh. Chụp đúng số ảnh đó (không chụp dư để chọn). |
| 3 | Chụp | Giống Normal (camera 868×585, nét đứt inset 10px, 3:2). Mỗi lần đếm ngược **quay kèm một đoạn ngắn** để dựng GIF và Boomerang; hiện nhãn "Đang quay GIF · Boomerang". |
| 4 | Chọn ảnh & trang trí | **Gộp** Chọn ảnh và Trang trí vào một màn: xem trước bản in ở giữa, hàng ảnh đã chụp bên dưới (mỗi ảnh có nút **Chụp lại**), bảng bên phải có 3 tab **Khung / Bộ lọc / Sticker**. Pinch-zoom như mục pinch-zoom của Normal. |
| 5 | In & lấy ảnh | In bản in + xem trước **GIF** (ghép các tấm đã chụp) và **Boomerang** (đoạn quay tới–lui). **Một mã QR** tải được cả 3: ảnh in, GIF, Boomerang. Chọn số bản in, nút Xong, tự về màn chờ sau 30 giây. |

### 12.2 Cấu hình Birthday (nhân viên)

```js
FLOWS.birthday = {
  enabled: false,
  honoree: '',          // tên người sinh nhật, hiện ở màn chờ và dải logo/QR
  age: null,            // số tuổi, dùng cho dòng "Tròn N tuổi" và sticker "Nến N"
  idleImage: '',        // ảnh chờ do nhân viên tải lên
  kinds: { kk: 1, nn: 2, nk3: 3, dd: 4 },   // số ảnh mỗi kiểu
  outputs: ['print', 'gif', 'boomerang']
};
```

- Dải logo/QR in chữ `Happy Birthday · <honoree>` ở giữa (logo vẫn góc dưới trái, QR góc dưới phải).
- Bộ lọc áp cho cả ảnh in, GIF và Boomerang.
- Sticker Birthday: Happy Birthday, Bánh kem, Bóng bay, Nến `<age>`, Vương miện, Pháo giấy (tạm, thay bằng PNG thật).

### 12.3 Kiểu mới: Nhật Ký 3 ảnh (`nk3`)

- Bản in dọc 4×6, **2 dải giống nhau** (cắt đôi thành 2 dải 2×6) như Nhật Ký của Normal, nhưng mỗi dải **3 ô ảnh 3:2** thay vì 4.
- Mỗi dải có dải logo/QR thu nhỏ ở cuối như `nk`.
- Ô 3:2 bị giới hạn bởi bề ngang dải, nên còn khoảng trống dọc; khung Birthday thật nên dùng khoảng trống này cho hoạ tiết.

### 12.4 Khung

- Khung SN 1–4 trên canvas là **khung tạm**. Bộ khung Birthday thật sẽ được thêm sau tại `C:/YoungBooth-Frames/flows/birthday/frames.json`, tách theo `kind` (`kk`, `nn`, `nk3`, `dd`).

### 12.5 Nghiệm thu

- [ ] Màn chờ hiện đúng tên, tuổi và ảnh chờ nhân viên đã cài; chưa cài ảnh thì hiện ảnh mặc định của luồng.
- [ ] Chụp đúng 1 / 2 / 3 / 4 ảnh theo kiểu; mỗi tấm có đoạn quay kèm.
- [ ] Chụp lại từng tấm ở màn Chọn ảnh thì GIF và Boomerang dùng tấm mới.
- [ ] Màn Chọn ảnh có đủ Khung / Bộ lọc / Sticker; chỉ hiện khung Birthday.
- [ ] Một QR mở trang tải có ảnh in, GIF và Boomerang.

## 13. Luồng Wedding

Thiết kế tham chiếu: trang **"Luồng Wedding"** trên canvas (artboard `WD-01` → `WD-05`, component `WeddingFlow.dc.html`). Cùng khung xương với Birthday (mục 12), khác ở các điểm dưới đây. Tông màu: ngà / vàng đồng / hồng phấn.

### 13.1 Khác với Birthday

| Màn | Wedding |
|---|---|
| Màn chờ | "Our Wedding Day" + **tên cặp đôi** (`[Cô dâu] & [Chú rể]`) + **ngày · giờ** + **ảnh chờ của cặp đôi** (nhân viên tải lên). Nút "Chạm để chụp chung vui". |
| Chọn khung | 4 kiểu như Birthday: Khoảnh Khắc 1, Ngọt Ngào 2, Nhật Ký 3 (`nk3`), Dịu Dàng 4 ảnh — dùng **bộ khung cưới riêng**. |
| Chọn ảnh & trang trí | Tab **Sticker**: bộ sticker cưới **riêng**, chủ sản phẩm sẽ cung cấp sau — không dùng sticker của Normal/Birthday. Khi chưa có thì hiện ô "Bộ sticker cưới riêng · đang chờ cập nhật". Tab **Bộ lọc**: Gốc, Trắng sáng, Ấm áp, Film — **không có Đen trắng**. |
| In & lấy ảnh | Như Birthday: in + GIF + Boomerang, một QR tải cả 3. Tiêu đề khi in xong: "Cảm ơn bạn đã đến chung vui!" |

### 13.2 Cấu hình

```js
FLOWS.wedding = {
  enabled: false,
  couple: '',           // "[Cô dâu] & [Chú rể]" — hiện ở màn chờ và dải logo/QR
  date: '', time: '',   // ngày, giờ tiệc
  idleImage: '',        // ảnh chờ của cặp đôi
  kinds: { kk: 1, nn: 2, nk3: 3, dd: 4 },
  filters: ['original', 'bright', 'warm', 'film'],   // không có 'bw'
  stickers: [],         // bộ sticker cưới riêng — chờ cập nhật
  outputs: ['print', 'gif', 'boomerang']
};
```

- Dải logo/QR in chữ `<couple> · <date>` ở giữa; logo vẫn góc dưới trái, QR góc dưới phải.
- Khung: `C:/YoungBooth-Frames/flows/wedding/frames.json`, tách theo `kind`. Khung Cưới 1–4 trên canvas là khung tạm.

### 13.3 Nghiệm thu

- [ ] Màn chờ hiện đúng tên cặp đôi, ngày, giờ và ảnh chờ đã cài.
- [ ] Bộ lọc Wedding không có Đen trắng.
- [ ] Tab Sticker chỉ hiện sticker cưới; khi chưa có bộ sticker thì hiện thông báo chờ, không rơi về sticker của luồng khác.
- [ ] Chỉ hiện khung Wedding ở tab Khung.

## 14. Luồng Event

Thiết kế tham chiếu: trang **"Luồng Event"** trên canvas (artboard `EV-01` → `EV-05`, component `EventFlow.dc.html`). Cùng khung xương với Birthday (mục 12). Tông màu: xanh thương hiệu / tím.

### 14.1 Khác với Birthday

| Màn | Event |
|---|---|
| Màn chờ | **Hình nền của sự kiện phủ toàn màn** (nhân viên tải lên), lớp phủ tối bên trái để chữ trắng dễ đọc. Hiện **tên sự kiện** + **ngày · giờ**. Nút "Chạm để chụp check-in". |
| Chọn khung | 4 kiểu: Khoảnh Khắc 1, Ngọt Ngào 2, Nhật Ký 3 (`nk3`), Dịu Dàng 4 ảnh — **bộ khung sự kiện riêng**. |
| Chọn ảnh & trang trí | Khung / Bộ lọc / Sticker. Bộ lọc: Gốc, Trắng sáng, Ấm áp, Film — **không có Đen trắng**. Sticker tạm: [Logo sự kiện], [#Hashtag], Check-in, Cheers, Ngôi sao, I was here. |
| In & lấy ảnh | In + GIF + Boomerang, một QR tải cả 3. Tiêu đề khi in xong: "Cảm ơn bạn đã ghé <tên sự kiện>!" |

### 14.2 Cấu hình

```js
FLOWS.event = {
  enabled: false,
  eventName: '',
  date: '', time: '',
  background: '',       // hình nền màn chờ, phủ toàn màn 1280×800 (16:10), chữ đặt ở 1/2 trái
  kinds: { kk: 1, nn: 2, nk3: 3, dd: 4 },
  filters: ['original', 'bright', 'warm', 'film'],   // không có 'bw'
  stickers: [],         // bộ sticker sự kiện riêng
  outputs: ['print', 'gif', 'boomerang']
};
```

- Dải logo/QR in chữ `<eventName> · <date>` ở giữa; logo vẫn góc dưới trái, QR góc dưới phải.
- Khung: `C:/YoungBooth-Frames/flows/event/frames.json`, tách theo `kind`. Khung SK 1–4 trên canvas là khung tạm.
- Hình nền nên để nửa trái tương đối trơn/tối vì chữ trắng nằm ở đó; app luôn phủ thêm gradient tối từ trái sang.

### 14.3 Nghiệm thu

- [ ] Màn chờ hiện hình nền, tên sự kiện, ngày, giờ đã cài; chưa có hình nền thì dùng nền mặc định của luồng.
- [ ] Bộ lọc Event không có Đen trắng.
- [ ] Chỉ hiện khung và sticker của Event.

## 15. Chỉnh màu ảnh (15 thanh) và làm mịn da

Thiết kế tham chiếu: trang **"Cấu hình luồng"** → artboard **"Cài đặt (nhân viên) · Màu ảnh"** (`CauHinhMau.dc.html`). Phần cho khách nằm ở tab **Bộ lọc** của màn Trang trí (Normal) và màn Chọn ảnh & trang trí (Birthday / Wedding / Event).

### 15.1 Phân quyền

| Ai | Được chỉnh gì |
|---|---|
| **Nhân viên** (Cài đặt) | Đủ 15 thanh. Chỉnh **Màu chuẩn** của từng luồng (bù ánh đèn địa điểm) và chỉnh từng **Bộ lọc** khách sẽ thấy. Chọn mức **Mịn da mặc định** cho từng luồng. |
| **Khách** (tab Bộ lọc) | Chọn 1 bộ lọc + 3 thanh **Sáng** (−50…+50), **Ấm** (−50…+50), **Mịn da** (Tắt / Nhẹ / Vừa). Có nút "Về mặc định". |

Mịn da mặc định trên thiết kế: Normal, Birthday, Event = **Nhẹ**; Wedding = **Vừa**.

### 15.2 Thứ tự xử lý (giống nhau cho ảnh in, GIF, Boomerang)

```
ảnh gốc → làm mịn da (mức) → Màu chuẩn của luồng → Bộ lọc khách chọn → Sáng/Ấm của khách → ảnh xuất
```

Mỗi bộ lọc chỉ là một bộ giá trị cho 15 thanh, lưu trong cấu hình:

```js
COLOR[flow] = {
  base:    { exposure: 0, brilliance: 0, highlights: 0, shadows: 0, contrast: 0, brightness: 0, blackPoint: 0,
             saturation: 0, vibrance: 0, warmth: 0, tint: 0, sharpness: 0, definition: 0, noise: 0, vignette: 0 },
  filters: { original: {}, bright: {...}, warm: {...}, film: {...}, bw: {...} },  // wedding/event không có bw
  smoothDefault: 1   // 0 Tắt, 1 Nhẹ, 2 Vừa
};
```

Thanh khách: `Sáng` cộng vào `brightness`, `Ấm` cộng vào `warmth` sau khi đã áp base + filter.

### 15.3 15 thanh — phạm vi và cách dựng (WebGL, chạy trên máy)

| Thanh | Phạm vi | Cách dựng gợi ý |
|---|---|---|
| Phơi sáng | −100…100 | Nhân tuyến tính theo stop (`rgb * 2^(v/100)`) trong không gian linear. |
| Độ chói | −100…100 | Tone-map cục bộ: nâng vùng tối, nén vùng sáng theo độ sáng trung bình vùng (ảnh mờ downsample). |
| Vùng sáng | −100…100 | Cong tông chỉ trên vùng luma > 0.5, có trọng số mềm. |
| Vùng tối | −100…100 | Cong tông chỉ trên vùng luma < 0.5, trọng số mềm. |
| Tương phản | −100…100 | S-curve quanh 0.5 (gamma-space). |
| Độ sáng | −100…100 | Dịch trung tông (gamma), giữ điểm đen/trắng. |
| Điểm đen | −100…100 | Dịch mức đen: dương → nâng (mờ sương), âm → đen sâu hơn. |
| Độ bão hòa | −100…100 | Nội suy giữa luma và màu. |
| Độ tươi | −100…100 | Bão hòa có trọng số theo mức bão hòa hiện tại, **giảm trọng số ở dải tông da** (hue ~10–50°). |
| Độ ấm | −100…100 | Cân bằng trắng: nhân kênh R/B theo nhiệt độ màu. |
| Tông màu | −100…100 | Dịch trục xanh lá ↔ hồng tím (kênh G). |
| Độ sắc nét | 0…100 | Unsharp mask bán kính nhỏ (~1px). |
| Nét | 0…100 | Unsharp mask bán kính lớn (~10–20px), cường độ thấp — tăng tương phản cục bộ. |
| Khử nhiễu | 0…100 | Non-local means / bilateral giữ cạnh, chủ yếu trên kênh màu; mặc định 0; làm 1 lần trên ảnh chụp, không chạy trên camera trực tiếp. Không được làm mất chi tiết (R7). |
| Viền | −100…100 | Mặt nạ radial: dương tối góc, âm sáng góc. |

**Làm mịn da:** MediaPipe Face Landmarker → mặt nạ vùng da (trừ mắt, lông mày, môi, tóc) → bộ lọc **giữ cạnh** (bilateral/guided, hoặc tách tần số) → trộn theo mặt nạ với cường độ Nhẹ ≈ 35%, Vừa ≈ 60%, **giữ lại lớp kết cấu da**. Tuyệt đối không blur — xem **mục 16 (R7)**.

### 15.4 Màn nhân viên

- Chọn luồng (Normal / Birthday / Event / Wedding) → chọn mục đang chỉnh (Màu chuẩn hoặc một Bộ lọc) → kéo 15 thanh.
- Xem trước trên **Ảnh mẫu** hoặc **Camera trực tiếp**; nút **Giữ để xem ảnh gốc**. Bấm đúp vào thanh để về 0.
- **Về gốc** xoá mục đang chỉnh; **Lưu** ghi cấu hình của luồng đó.
- Lưu ý: thiết kế xem trước bằng CSS nên chỉ gần đúng; app thật phải dùng WebGL như bảng 15.3.

### 15.5 Nghiệm thu

- [ ] Khách chỉ thấy bộ lọc + 3 thanh; không có lối vào 15 thanh.
- [ ] Ảnh in, GIF, Boomerang ra cùng màu với ảnh xem trước ở màn Chọn ảnh.
- [ ] Đổi Màu chuẩn của một luồng không ảnh hưởng luồng khác.
- [ ] Wedding và Event không có bộ lọc Đen trắng.
- [ ] Mịn da Vừa không làm mất chi tiết mắt, lông mày, môi.
- [ ] Toàn bộ xử lý 1 ảnh 6×4" ≤ 1 giây trên máy kiosk (không tính khử nhiễu ở mức cao).


## 16. Quy tắc chất lượng ảnh (R7) — bắt buộc

**Nguyên tắc:** ảnh ra phải nét bằng ảnh gốc của camera. Mọi tính năng (zoom, chỉnh màu, làm mịn da, bộ lọc) chỉ được đổi **màu và tông**, không được làm **mất chi tiết**.

### 16.1 Cấm

- Không dùng làm mờ toàn ảnh (`blur`, Gaussian, `filter: blur()`) ở bất kỳ đâu, kể cả để làm mịn da hay khử nhiễu.
- Không thu nhỏ rồi phóng lại (downscale → upscale). Không in từ ảnh xem trước.
- Không phóng to ảnh quá độ phân giải thật (upscale ảnh nhỏ để lấp ô in).
- Không nén lại nhiều lần. Ảnh trung gian giữ dạng không nén (PNG / raw buffer); chỉ nén **một lần** ở bước xuất cuối.

### 16.2 Bắt buộc

| Bước | Yêu cầu |
|---|---|
| Chụp | Lưu ảnh ở **độ phân giải gốc của camera**. Cắt 3:2 theo khung nét đứt, không resize. |
| Xử lý | Toàn bộ pipeline (mục 15.2) chạy trên ảnh full-res, kênh màu **16-bit hoặc float** để không vỡ dải màu (banding). |
| Phóng to (pinch) | Mức zoom tối đa **tính theo ảnh thật**, không cố định 3×: `zoomMax = min(3, chiềuRộngẢnhCắt / chiềuRộngÔIn@300dpi)`. Ví dụ webcam 1920×1080 → cắt 3:2 = 1620 px; ô Khoảnh Khắc 1548 px → **zoomMax ≈ 1.05**; ô Dịu Dàng 760 px → ≈ 2.1. Chạm giới hạn thì dừng, không cho kéo thêm, hiện câu "Đã phóng to tối đa để giữ ảnh nét". Thay cho cảnh báo "> 2.4" cũ. |
| Làm mịn da | Chỉ dùng **bộ lọc giữ cạnh** (bilateral / guided / frequency separation) **trên mặt nạ da**. Mắt, lông mày, mi, môi, tóc, viền mặt, quần áo và nền **giữ nguyên 100% điểm ảnh**. Giữ lại lớp chi tiết tần số cao (kết cấu da) — mức Vừa vẫn phải thấy kết cấu da khi xem 100%. |
| Khử nhiễu | Chỉ nhân viên dùng, mặc định **0**. Thuật toán giữ cạnh (non-local means / bilateral), áp **mạnh hơn ở kênh màu (chroma), rất nhẹ ở độ sáng (luma)**. Nếu làm mất chi tiết ở mức đang đặt thì giới hạn lại. |
| Độ sắc nét / Nét | Có giới hạn chống **viền sáng (halo)** quanh cạnh; mặc định 0. |
| In | Ảnh dán vào ô in ở **≥ 300 dpi** thật. Xuất bản in PNG hoặc JPEG chất lượng **≥ 95**, sRGB, không subsampling màu (4:4:4). |
| Tải qua QR | Ảnh tải về là **ảnh full-res** đã xử lý, không phải ảnh xem trước. |
| GIF / Boomerang | GIF bị giới hạn 256 màu theo định dạng, nên trang tải QR cung cấp thêm **bản MP4 (H.264, chất lượng cao)** cho GIF và Boomerang; GIF dùng dithering để không vỡ dải màu. Kích thước khung hình GIF/MP4 lấy từ đoạn quay gốc, không phóng to. |

### 16.3 Nghiệm thu chất lượng

- [ ] So sánh ảnh xuất với ảnh gốc ở 100%: mắt, tóc, chữ trên áo, nền **nét như nhau** ở mọi mức Mịn da và mọi bộ lọc.
- [ ] Mức Vừa vẫn thấy kết cấu da khi phóng 100%.
- [ ] Không pinch-zoom được quá `zoomMax`; ảnh in ở mức zoom tối đa không bị vỡ hạt hay mờ so với mức 1×.
- [ ] Ảnh in đo được ≥ 300 dpi ở mọi ô, mọi kiểu.
- [ ] Không có banding ở vùng trời, nền tường trơn sau khi chỉnh Phơi sáng / Độ ấm mạnh.
- [ ] Ảnh tải qua QR có cùng kích thước điểm ảnh với file in.
