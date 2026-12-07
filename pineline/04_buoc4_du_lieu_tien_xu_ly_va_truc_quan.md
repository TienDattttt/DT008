# Bước 4: Thu Thập, Tiền Xử Lý, Khử Trùng Lặp, Phân Tầng Cân Bằng & Trực Quan Hóa Dữ Liệu

> **Yêu cầu từ bài giảng của thầy:** Mô tả rõ dữ liệu lấy ra làm sao, xử lý như thế nào, trực quan hóa ra sao, xử lý trùng lặp dữ liệu thế nào, phân tầng cân bằng như thế nào và đảm bảo dữ liệu sạch không còn nhiễu.

## Skill & Công cụ phù hợp cho Bước 4

| Skill / Công cụ | Phạm vi | Cách áp dụng tại Bước 4 |
| --- | --- | --- |
| **`colab-mcp`** *(Trọng tâm)* | MCP | Viết và thực thi trực tiếp `notebooks/03_dataset_prep_and_eda.ipynb` trên Google Colab Pro+ (tải lossless, khóa SHA-256, chạy khử trùng lặp 2 tầng SHA-256 + pHash, tách `Dev`/`Test`). |
| **`scientific-visualization`** *(Trọng tâm)* | Nội bộ (`.agents/skills/`) | Thiết kế bộ hình ảnh EDA chuẩn bài báo (lưới ảnh theo tầng, histogram xám & R/G/B, đồ thị phân tán tương quan H/V/D & liên kênh, biểu đồ cân bằng tầng Entropy — chuẩn tỷ lệ trục, dễ đọc, độ tương phản tốt). |
| **`statistical-analysis`** | Nội bộ (`.agents/skills/`) | Thống kê phân bố nền (Mean, Std, Global/Local Entropy, $\chi^2$) để xác nhận tính cân bằng thực sự giữa các tầng dữ liệu và giữa `Dev` với `Test`. |

---

## 1. Mục tiêu của Bước 4

- Xây dựng bộ dữ liệu benchmark hoàn toàn **sạch, không nén mất mát, không trùng lặp, có khóa checksum SHA-256** để bất kỳ ai chạy lại đều dùng đúng từng byte pixel.
- Thiết kế phân tầng cân bằng theo đặc tính ảnh và **tách bạch tuyệt đối 2 tập không giao nhau**:
  - **Tập hiệu chỉnh cấu hình (`Dev / Calibration Set`)** — dùng ở Bước 6 để dò & chốt tham số vận hành (tương đương tập `valid`).
  - **Tập đánh giá chính thức (`Frozen Test Set`)** — chỉ được mở ra chạy ở Bước 7 sau khi mọi tham số đã đóng băng (tương đương tập `test`).

---

## 2. Quy trình thực hiện chi tiết từng việc

### Việc 4.1: Thu thập dữ liệu nguyên bản (Lossless Acquisition)
1. **Tập ảnh gốc `tyag019` (đã có sẵn):** Giữ nguyên 8 tệp TIFF trong `data/raw/` được khóa cứng bởi `data/sources.lock.json` và `data/manifest.json` (`clock`, `peppers`, `mountain`, `france`, `male`, `bridge`, `mandrill`, `airport`). **Không chỉnh sửa hay ghi đè thư mục gốc này.**
2. **Tập mở rộng (thực hiện hoàn toàn trong notebook `notebooks/03_dataset_prep_and_eda.ipynb` trên Colab Pro+, lưu vào Google Drive và đồng bộ về `data/extended/`):**
   - Tải trực tiếp từ nguồn chính thức (USC-SIPI Color TIFF, Kodak PNG lossless, mẫu rút từ BOSSbase 1.01 PGM hoặc DIV2K PNG) bằng các cell tải dữ liệu tự động có lưu URL nguồn, ngày tải, kích thước file, `file_sha256` và `decoded_pixel_sha256`.
   - Sinh tự động **Tập ảnh biên cực đoan (`data/extended/synthetic_edge/`)** bằng cell khởi tạo xác định với seed cố định gồm tối thiểu 4 dạng (áp dụng cho cả ảnh xám 8-bit và RGB 24-bit ở kích thước 256×256 và 512×512):
     - `all_zero` (toàn bộ pixel = 0)
     - `all_255` (toàn bộ pixel = 255)
     - `single_impulse` (toàn bộ = 0, duy nhất 1 pixel = 1)
     - `checkerboard` / `binary_2level` (ảnh bàn cờ hoặc chỉ có 2 mức sáng 0 và 255)
3. **Khóa nguồn tin cậy:** Tạo file `data/extended_sources.lock.json` và `data/extended_manifest.json` ngay từ cell kiểm tra của notebook. Nếu bất kỳ byte nào bị sửa đổi về sau, cell nạp dữ liệu sẽ `assert` dừng ngay lập tức.

### Việc 4.2: Tiền xử lý & Đảm bảo dữ liệu sạch không còn nhiễu (Cleaning & Validation)
Áp dụng chuỗi kiểm tra đầu vào bắt buộc cho **mọi ảnh** trước khi đưa vào benchmark:
1. **Kiểm tra định dạng không nén (No Lossy Compression):** Từ chối toàn bộ ảnh `.jpg`/`.jpeg` (vì nén DCT làm nhiễu phân bố histogram và tạo khối 8×8 giả trước khi mã hóa). Chỉ chấp nhận TIFF không nén, PNG lossless, PGM/PPM hoặc BMP.
2. **Kiểm tra mode & độ sâu bit (Mode & Bit-depth):**
   - Nhóm Grayscale: bắt buộc `mode == "L"`, `dtype == uint8`, `ndim == 2`, `bits_per_sample == [8]`.
   - Nhóm RGB: bắt buộc `mode == "RGB"`, `dtype == uint8`, `ndim == 3`, `shape[2] == 3`, không có kênh Alpha (`RGBA`), không phải ảnh bảng màu (`P`).
3. **Cấm biến đổi làm méo pixel gốc:** Không resize, không crop ngẫu nhiên, không cân bằng sáng (histogram equalization), không chuyển đổi màu ngầm từ RGB sang Grayscale (tránh làm lệch phân bố thống kê tự nhiên). Nếu cần rút tập con từ ảnh quá lớn (ví dụ DIV2K), phải ghi rõ chính sách và chỉ dùng nếu giữ nguyên định dạng lossless.
4. **Loại bỏ dữ liệu nhiễu/không rõ xuất xứ:**
   - Loại các ảnh bị lỗi giải mã, ảnh hỏng header, ảnh trùng lặp hoặc ảnh không xác minh được nguồn gốc (ví dụ tách riêng ảnh ứng viên `camera_candidate.tif` khỏi tập chuẩn chính, giống cách baseline đã làm với Figure 10).
   - Xóa hoặc bỏ qua metadata thừa (EXIF/ICC profile) khi nạp vào mảng pixel — chỉ mã hóa mảng byte pixel thuần `np.asarray(img, dtype=np.uint8)`.

### Việc 4.3: Xử lý trùng lặp dữ liệu 2 tầng (Two-Stage Deduplication)
Đây là lỗi rất hay gặp khi gộp nhiều kho ảnh kinh điển (ví dụ `Peppers` hay `Mandrill` tồn tại ở cả **Waterloo** và **USC-SIPI**):
1. **Tầng 1 — Trùng lặp tuyệt đối theo byte pixel (`Exact Deduplication`):**
   - Tính `decoded_pixel_sha256 = sha256(array.tobytes())` cho toàn bộ ảnh trong tất cả các tập.
   - Nếu 2 file có cùng `decoded_pixel_sha256` → **loại bản trùng**, ghi nhật ký vào `data/dedup_report.json`.
2. **Tầng 2 — Trùng lặp gần / trùng nội dung cảnh (`Near-Duplicate / Perceptual Deduplication`):**
   - Tính mã băm cảm nhận **pHash / dHash (64-bit)** (và kiểm tra tương quan chuẩn hóa NCC trên bản xám hóa tạm thời) giữa mọi cặp ảnh, đặc biệt **giữa tập `Dev` và tập `Test`** và **giữa kho Waterloo với USC-SIPI**.
   - Quy tắc xử lý:
     - Tuyệt đối **không để cùng một cảnh ảnh** xuất hiện đồng thời trong `Dev` và `Test` (tránh rò rỉ dữ liệu).
     - Nếu cùng một cảnh ảnh xuất hiện ở bản xám gốc (`Waterloo/peppers2.tif`) và bản màu mở rộng (`USC-SIPI/4.2.07 Peppers RGB`), phải **ghi rõ trong báo cáo và bảng dữ liệu** là cặp đối chiếu liên kênh giữa Tập 1 (Grayscale gốc) và Tập 2 (RGB mở rộng), **không** trộn chung vào cùng một tập thống kê trung bình để tránh đếm trùng cảnh.

### Việc 4.4: Phân tầng cân bằng & Tách tập `Dev` vs `Test` (Stratified Balanced Design)
Vì mã hóa ảnh không có nhãn lớp `0/1`, thực hiện **phân tầng cân bằng theo 4 trục đặc tính vật lý–thống kê của ảnh**:

| Trục phân tầng | Các tầng cân bằng | Mục đích kiểm chứng |
| --- | --- | --- |
| **1. Độ phân giải** | Nhỏ (`256×256`), Trung bình (`512×512`), Không vuông (`640×480`, `672×496`, `768×512`), Lớn (`1024×1024` / `2K`) | Kiểm tra độ phức tạp thời gian tuyến tính $O(N)$ và trường hợp kích thước không chia hết cho kích thước khối |
| **2. Không gian màu** | Ảnh xám 8-bit (`Grayscale`) vs Ảnh màu 24-bit (`RGB`) | Đánh giá công bằng cả phạm vi bài gốc lẫn mở rộng liên kênh `RQ3` |
| **3. Độ phức tạp thống kê (Entropy & Texture gốc)** | Tầng Entropy thấp / nền mịn ($H < 6{,}5$), Tầng Trung bình ($6{,}5 \le H < 7{,}4$), Tầng Kết cấu cao / nhiều biên ($H \ge 7{,}4$, như `Mandrill`) | Đảm bảo thuật toán hoạt động đều trên cả ảnh ít thông tin lẫn ảnh giàu chi tiết |
| **4. Ảnh biên cực đoan** | `all_zero`, `all_255`, `single_impulse`, `checkerboard` / `binary_2level` | Kiểm tra điểm gãy khi ảnh đầu vào có tương quan bằng 1 hoặc entropy bằng 0 (`G15`) |

**Tách rạch ròi 2 tập không giao nhau (chống tối ưu ngầm sang Bước 6):**
- **`Dev / Calibration Set` (Tập hiệu chỉnh — ví dụ 4–6 ảnh):** Rút bằng seed cố định (gồm 2 ảnh xám không thuộc 5 ảnh chính của `tyag019`, 2 ảnh RGB từ Kodak/USC-SIPI riêng biệt, 1 ảnh biên synthetic). Tập này **chỉ dùng ở Bước 6** để kiểm tra tốc độ, chọn bậc thưa $d$ của Petri net hay số vòng khuếch tán rồi đóng băng.
- **`Frozen Test Set` (Tập kiểm thử chính thức — chia rõ 4 nhóm con):**
  - *Nhóm T1 (Gốc bài báo `tyag019`):* 5 ảnh chính + 3 ảnh CPA (`USC-SIPI` + `Waterloo`).
  - *Nhóm T2 (Màu RGB):* 6–10 ảnh RGB không trùng `Dev` (từ `USC-SIPI Color` + `Kodak Lossless`).
  - *Nhóm T3 (Ảnh xám hiện đại mở rộng):* 10–20 ảnh rút phân tầng theo 3 mức Entropy (thấp/TB/cao) từ `BOSSbase 1.01` (hoặc tương đương), không trùng `Dev`.
  - *Nhóm T4 (Ảnh biên cực đoan):* 4 ảnh biên xám + 4 ảnh biên RGB (`all_zero`, `all_255`, `single_impulse`, `checkerboard`).

### Việc 4.5: Trực quan hóa dữ liệu đầu vào (EDA trước khi mã hóa)
Tạo bộ biểu đồ phân tích khám phá dữ liệu (`results/eda/`) để đưa trực tiếp vào Chương Mô tả dữ liệu của báo cáo:
1. **Lưới ảnh đại diện theo từng tầng** (hiển thị mẫu từ T1, T2, T3, T4 kèm kích thước & mode).
2. **Biểu đồ Histogram cường độ sáng của ảnh gốc** (trên ảnh xám và 3 kênh R, G, B của ảnh màu) — làm rõ sự phân bố lệch/nhiều đỉnh tự nhiên trước khi mã hóa.
3. **Đồ thị phân tán tương quan pixel lân cận (H, V, D) và liên kênh (R–G, G–B, R–B)** của ảnh gốc — cho thấy điểm dữ liệu tập trung chặt quanh đường chéo chính ($|r| \approx 0{,}85\text{–}0{,}99$).
4. **Bảng & biểu đồ phân bố thống kê nền theo tầng** (Mean, Std, Global Entropy, Local Entropy, $\chi^2$ gốc của toàn bộ tập `Dev` và `Test`) chứng minh sự cân bằng giữa các tầng.

---

## 3. Đầu ra bắt buộc của Bước 4 (Deliverables)

1. Notebook hoàn chỉnh có đủ output & biểu đồ: `notebooks/03_dataset_prep_and_eda.ipynb` (chạy trên Colab Pro+, đã lưu về local).
2. `data/extended_sources.lock.json` & `data/extended_manifest.json` (khóa SHA-256 mọi ảnh mở rộng).
3. `data/dedup_report.json` (báo cáo khử trùng lặp 2 tầng: exact hash + pHash, khẳng định **0 trùng lặp** giữa `Dev` và `Test`).
4. `data/split_manifest.json` (danh sách cố định ảnh thuộc `Dev` và 4 nhóm `T1, T2, T3, T4` của `Test`, kèm nhãn tầng Entropy/kích thước).
5. Bộ hình ảnh & bảng thống kê EDA trong `results/eda/` (hiển thị trực tiếp trong notebook và lưu file ảnh PNG độ phân giải cao).

---

## 4. Checklist hoàn thành Bước 4

- [ ] Toàn bộ 100% ảnh ở định dạng **lossless** (không có JPEG mất mát), đúng mode `L` hoặc `RGB` 8-bit/kênh.
- [ ] Mọi tệp đều có `file_sha256` và `decoded_pixel_sha256` khóa trong lock/manifest.
- [ ] Đã chạy khử trùng lặp 2 tầng (SHA-256 + pHash); xác nhận **0 ảnh trùng** giữa `Dev` và `Test`.
- [ ] Đã kiểm tra phân bố cân bằng theo độ phân giải, kênh màu, mức Entropy và ảnh biên cực đoan.
- [ ] Đã xuất đủ biểu đồ trực quan hóa EDA (ảnh mẫu, histogram, tương quan nội/liên kênh, bảng thống kê nền) cho báo cáo.
