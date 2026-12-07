# Báo Cáo Bước 4: Thu Thập Dữ Liệu Lossless, Tiền Xử Lý, Khử Trùng Lặp 2 Tầng, Phân Tầng Cân Bằng & EDA

**Đề tài:** Kiểm toán mật mã, giải phẫu động lực học mạng Petri và tái thiết kế kiến trúc mã hóa ảnh có xác thực (`Petri-AEAD`) cho Mahadeer et al. (2026) (*Journal of Cybersecurity*, `tyag019`, DOI: `10.1093/cybsec/tyag019`)  
**Cơ sở kế thừa:** [Báo cáo Bước 1: Tổng hợp CSDL](01_tong_hop_csdl.md), [Báo cáo Bước 2: Khoảng trống nghiên cứu](02_khoang_trong_nghien_cuu.md) và [Báo cáo Bước 3: Kiến trúc `Petri-AEAD`](03_muc_tieu_va_de_xuat_mo_hinh.md)  
**Đặc tả quy trình:** [04_buoc4_du_lieu_tien_xu_ly_va_truc_quan.md](../pineline/04_buoc4_du_lieu_tien_xu_ly_va_truc_quan.md)  
**Notebook thực thi chính thức (Colab Pro+):** [03_dataset_prep_and_eda.ipynb](../notebooks/03_dataset_prep_and_eda.ipynb) *(Python `3.13.16`, NumPy `2.4.6`, Pillow `11.3.0`, Matplotlib `3.10.0`, `MASTER_SEED = 20261207`)*  
**Ngày hoàn thiện:** `2026-12-07`

---

## Phần 1: Quy trình thu thập dữ liệu nguyên bản (Lossless Acquisition) & Khóa Checksum

Toàn bộ dữ liệu benchmark mở rộng được thu thập trực tiếp từ máy chủ gốc trên **Google Colab Pro+**, kiểm chứng toàn vẹn từng byte rồi đồng bộ gọn về thư mục `data/extended/` (`42` tệp, tổng dung lượng `22,97 MB`) mà **không sửa đổi bất kỳ byte nào** trong thư mục gốc `data/raw/` (`8` ảnh `T1` của `tyag019`). Với hai kho nén dung lượng lớn (`BOSSbase_1.01.zip` `1.671,6 MB` và `DIV2K_valid_HR.zip` `449,0 MB`), Colab Pro+ quét trọn vẹn toàn bộ `10.000` ảnh PGM và `100` ảnh 2K PNG để rút mẫu phân tầng theo `MASTER_SEED = 20261207`, ghi khóa `zip_header_offset` / `zip_compress_size`, sau đó máy cục bộ chỉ tải đúng 20 thành viên đã chọn qua giao thức HTTP `Range: bytes` và đối chiếu `file_sha256` + `decoded_pixel_sha256` khớp `100%`.

| Nhóm dữ liệu | Kho nguồn chính thức | Quy mô quét gốc | Số ảnh tuyển chọn | Định dạng & Không gian màu | Chính sách lưu trữ & Khóa toàn vẹn |
| --- | --- | :---: | :---: | --- | --- |
| **`T1` (Tập gốc `tyag019`)** | `USC-SIPI` (`5.1.12`, `5.3.01`, `5.3.02`) + `Waterloo` (`peppers2`, `mountain`, `france`, `bridge`, `mandrill`) | 8 TIFF gốc | **8** *(chỉ `Test`)* | TIFF không nén, `L` 8-bit | Giữ nguyên `data/raw/`; kiểm chứng lại `8/8` khớp [sources.lock.json](../data/sources.lock.json) (`0` byte sai lệch). |
| **`USC-SIPI Color`** | `sipi.usc.edu` (*Miscellaneous* RGB) | 8 ảnh *(6 giữ + 2 đối chứng loại)* | **6** (`1 Dev` + `5 T2`) | TIFF không nén, `RGB` 24-bit | Loại bỏ `4.2.07 Peppers RGB` và `4.2.03 Mandrill RGB` vì trùng cảnh `T1` (Phần 3). |
| **`Kodak Lossless`** | `r0k.us/graphics/kodak/kodak/kodim01..24.png` | 24 PNG lossless | **6** (`1 Dev` + `5 T2`) | PNG không nén mất mát, `RGB` 24-bit (`768×512` & `512×768`) | Phân tầng theo 3 phân vị Entropy, bảo đảm có cả ảnh ngang `768×512` lẫn ảnh dọc `512×768` (`kodim10`) trong `T2`. |
| **`BOSSbase 1.01`** | `dde.binghamton.edu/download/ImageDB/BOSSbase_1.01.zip` | **10.000** PGM RAW-derived | **17** (`2 Dev` + `15 T3`) | PGM không nén, `L` 8-bit (`512×512`) | Quét đủ `10.000` ảnh: `Low (<6,5) = 2.387`, `Mid [6,5; 7,4) = 5.862`, `High (≥7,4) = 1.751`; rút đều `5 Low + 5 Mid + 5 High` vào `T3` và `1 Low + 1 Mid` rời nhau vào `Dev`. |
| **`DIV2K_valid_HR`** | `data.vision.ee.ethz.ch/cvl/DIV2K/DIV2K_valid_HR.zip` | **100** PNG 2K | **3** (`3 T2-2K`) | PNG lossless, `RGB` 24-bit (`2040×1356`) | Thay thế hoàn toàn `BSDS500` nén `.jpg` đã loại ở Bước 1; rút đều `1` ảnh/tứ phân vị ba bậc (`Low`, `Mid`, `High`). |
| **`Synthetic Edge-Case`** | Khởi tạo tất định trong [03_dataset_prep_and_eda.ipynb](../notebooks/03_dataset_prep_and_eda.ipynb) | 10 mẫu biên | **10** (`2 Dev` + `8 T4`) | PNG lossless (`compress_level=6`), `L` 8-bit & `RGB` 24-bit | `Dev` dùng `dev_binary_mosaic_256_gray` ($H=1{,}0$) và `dev_4level_mosaic_256_rgb` ($H=2{,}0$); `T4` gồm đủ `all_zero`, `all_255` (`256×256`), `single_impulse`, `checkerboard` (`512×512`) cho cả xám và RGB. |
| **Tổng bộ benchmark sạch** | **5 nguồn chuẩn + Tổng hợp xác định** | **10.142 ảnh quét** | **50 ảnh** (`6 Dev` + `44 Test`) | **100% Lossless** (`30` Gray + `20` RGB) | Khóa `file_sha256` + `decoded_pixel_sha256` trong [extended_sources.lock.json](../data/extended_sources.lock.json). |

**Danh mục tệp khóa toàn vẹn đã kiểm toán (`2026-12-07`):**
- [data/sources.lock.json](../data/sources.lock.json) (`6.172 B`, `sha256: a2c4174a1031b4c8...`): bất biến từ baseline `T1`.
- [data/extended_manifest.json](../data/extended_manifest.json) (`45.838 B`, `sha256: 4967a8c219228f3a...`): siêu dữ liệu đầy đủ của `42` ảnh mở rộng.
- [data/extended_sources.lock.json](../data/extended_sources.lock.json) (`33.278 B`, `sha256: 874c21ae19bbe022...`): khóa hash `file_sha256`, `decoded_pixel_sha256` và địa chỉ byte ZIP cho `42/42` ảnh.
- [data/dedup_report.json](../data/dedup_report.json) (`1.934 B`, `sha256: 36f1ed8b45d6ba4e...`): biên bản khử trùng lặp 2 tầng.
- [data/split_manifest.json](../data/split_manifest.json) (`25.125 B`, `sha256: cefe3cb1d4c2a8e0...`): danh sách phân tách cứng `Dev` vs. `Frozen Test (T1–T4)`.
- [results/eda/eda_stats.csv](../results/eda/eda_stats.csv) (`9.304 B`, `sha256: fdd103a96836e9f4...`): bảng thống kê nền đầy đủ của `50/50` ảnh.

---

## Phần 2: Tiền xử lý & Quy chuẩn đảm bảo dữ liệu sạch không còn nhiễu

Mọi tệp ảnh đầu vào đều phải vượt qua cổng xác thực `validate_lossless_image()` trong [03_dataset_prep_and_eda.ipynb](../notebooks/03_dataset_prep_and_eda.ipynb) với 4 ràng buộc cứng:

1. **Cấm tuyệt đối nén mất mát (Zero Lossy Compression):** Từ chối mọi tệp `JPEG` (bao gồm toàn bộ `BSDS500` đã loại từ Bước 1). `50/50` ảnh đạt chuẩn định dạng không nén mất mát (`14` TIFF, `17` PGM, `19` PNG lossless).
2. **Chuẩn hóa Mode & Độ sâu bit nghiêm ngặt:** `30/30` ảnh xám đúng `mode == "L"`, `dtype == uint8`, `ndim == 2`, `bits_per_sample == [8]`; `20/20` ảnh màu đúng `mode == "RGB"`, `dtype == uint8`, `ndim == 3`, `shape[2] == 3`, `bits_per_sample == [8, 8, 8]` (không kênh Alpha `RGBA`, không bảng màu `P`).
3. **Không biến đổi làm méo phân phối pixel gốc:** `0` phép resize, `0` phép crop, `0` phép cân bằng histogram, `0` phép chuyển đổi RGB sang Grayscale. *(Lưu ý: độ sáng BT.601 và ảnh thu nhỏ chỉ tạo tạm trong RAM cho hàm tính `pHash`/`NCC` và thu nhỏ hiển thị `div2k_0842` trên lưới tiếp xúc Hình 1, tuyệt đối không ghi đè hay thay đổi tệp ảnh lưu trữ).*
4. **Tách bỏ nhiễu ngoại lai & siêu dữ liệu phụ:** Ảnh ứng viên không rõ xuất xứ `references/camera_candidate.tif` (Figure 10) được giữ tách riêng ngoài bộ benchmark chuẩn; khi nạp vào thuật toán mã hóa, chỉ sử dụng mảng pixel thuần `np.asarray(img, dtype=np.uint8)` bỏ qua các thẻ EXIF/ICC.

---

## Phần 3: Kết quả khử trùng lặp 2 tầng (Two-Stage Deduplication)

Nhằm ngăn ngừa rò rỉ dữ liệu giữa `Dev` và `Test` cũng như lỗi đếm trùng cảnh giữa các kho lịch sử (`Waterloo` vs. `USC-SIPI`), nghiên cứu triển khai kiểm toán khử trùng lặp 2 tầng trong [dedup_report.json](../data/dedup_report.json) với ngưỡng loại trừ $\text{pHash Hamming} \le 10$ hoặc $\text{NCC}_{64\times 64} \ge 0{,}85$:

| Tầng kiểm toán | Phạm vi kiểm tra | Số cặp đối chiếu | Kết quả đo thực tế | Trạng thái |
| --- | --- | :---: | --- | :---: |
| **Tầng 1: Exact Pixel Hash** | Toàn bộ `50` ảnh tuyển chọn (`decoded_pixel_sha256`) | `1.225` cặp | **`0` va chạm** (`50/50` mã băm pixel duy nhất) | **PASS** |
| **Tầng 2A: Đối chứng liên kho (`Waterloo` vs. `USC-SIPI`)** | `audit_sipi_peppers_rgb` (`4.2.07`) & `audit_sipi_mandrill_rgb` (`4.2.03`) đối chiếu với `T1` | `16` cặp | **Bắt trúng cả 2 cặp trùng cảnh:**<br>• `4.2.07` $\leftrightarrow$ `T1/peppers`: `pHash = 4`, `dHash = 1`, `NCC = 0,9887`<br>• `4.2.03` $\leftrightarrow$ `T1/mandrill`: `pHash = 0`, `dHash = 0`, `NCC = 0,9999` | **ĐÃ LOẠI KHỎI `T2`** |
| **Tầng 2B: Rò rỉ `Dev` vs. `Frozen Test`** | Toàn bộ `6` ảnh `Dev` $\times$ `44` ảnh `Test` (`T1–T4`) | **`264` cặp** *(`228` cặp có `NCC` xác định)* | `min pHash Hamming = 20` *(gấp đôi ngưỡng `10`)*; $\max \lvert \text{NCC} \rvert = 0{,}5723$; cặp gần nhất `('boss_5948', 'boss_5275', d=20, NCC=0,4075)`; **`0` cờ rò rỉ** | **PASS (`0` rò rỉ)** |
| **Tầng 2C: Nội bộ ảnh tự nhiên** | Toàn bộ `40` ảnh tự nhiên (`Dev` + `T1` + `T2` + `T3`) | **`780` cặp** | `min pHash Hamming = 20`; $\max \lvert \text{NCC} \rvert = 0{,}5992$; cặp gần nhất `('mountain', 'boss_4332', d=20, NCC=0,2313)`; **`0` cờ trùng gần** | **PASS (`0` trùng gần)** |
| **Tầng 2D: Ghi chú biên tổng hợp (`T4`)** | `6` mẫu hằng/xung đơn trong `T4` (`all_zero`, `all_255`, `single_impulse`) | Nội bộ `T4` | Có phương sai DCT AC bằng `0` theo định nghĩa toán học (nên `NCC` không xác định `NaN`), nhưng vẫn phân biệt hoàn toàn ở `decoded_pixel_sha256` và cách tập `Dev` tối thiểu `pHash ≥ 20` nhờ 2 mẫu `Dev` dạng khảm 2D (`dev_binary_mosaic_256_gray`, `dev_4level_mosaic_256_rgb`). | **ĐÃ XÁC MINH** |

---

## Phần 4: Phân tầng cân bằng 4 trục & Tách cứng `Dev / Calibration` vs. `Frozen Test`

Bộ `50` ảnh lossless được phân tầng đồng thời theo **4 trục đặc tính vật lý–thống kê** và khóa cứng ranh giới trong [split_manifest.json](../data/split_manifest.json). Tập `Dev / Calibration` (`6` ảnh) chỉ mở tại Bước 6 để hiệu chỉnh tham số `(d, C_max, warmup_steps)` rồi đóng băng; `Frozen Test Set` (`44` ảnh thuộc `T1–T4`) chỉ mở duy nhất một lần ở Bước 7.

### 4.1. Bảng phân bố cân bằng theo 4 trục (`Mode`, `Resolution`, `Entropy`, `Edge`)

| Nhóm / Tập | Tổng | Không gian màu (`L` / `RGB`) | Độ phân giải (`256²` / `512²` / Không vuông `<1K` / `≥1024 & 2K`) | Tầng Entropy (`Edge` / `Low <6,5` / `Mid [6,5;7,4)` / `High ≥7,4`) | Vai trò trong Pipeline |
| --- | :---: | :---: | :---: | :---: | --- |
| **`Dev_calibration`** | **6** | `3` / `3` | `2` / `3` / `1` / `0` | `2` / `1` / `3` / `0` | Hiệu chỉnh tham số duy nhất ở Bước 6 *(độc lập tuyệt đối với `Test`)* |
| **`T1_tyag019_gray`** | **8** | `8` / `0` | `2` / `2` / `2` / `2` | `0` / `2` / `3` / `3` | Đối chiếu trực tiếp 5 ảnh chính + 3 ảnh CPA của bài báo gốc |
| **`T2_rgb`** | **13** | `0` / `13` | `3` / `2` / `5` / `3` | `0` / `1` / `7` / `5` | Mở rộng RGB 24-bit (`USC-SIPI` + `Kodak` + `DIV2K 2K`) cho `RQ3`, `RQ4` |
| **`T3_bossbase_gray`** | **15** | `15` / `0` | `0` / `15` / `0` / `0` | `0` / **`5`** / **`5`** / **`5`** | Ảnh xám RAW hiện đại cân bằng tuyệt đối 3 tầng Entropy (`5–5–5`) |
| **`T4_edge`** | **8** | `4` / `4` | `4` / `4` / `0` / `0` | **`8`** / `0` / `0` / `0` | Kiểm thử điểm gãy thống kê, LSE & vi sai trên ảnh biên (`G15`) |
| **Tổng cộng** | **50** | **`30` / `20`** | **`11` / `26` / `8` / `5`** | **`10` / `9` / `18` / `13`** | **`6` `Dev` + `44` `Frozen Test` (`0` giao nhau)** |

### 4.2. Bảng thống kê nền trước khi mã hóa theo từng nhóm (từ [eda_stats.csv](../results/eda/eda_stats.csv))

| Nhóm dữ liệu | $n$ | Global Entropy $H$ (`Mean ± SD`) | $(30, 1936)$-LSE (`Mean ± SD`) | Trung vị $\chi^2$ Histogram *(ngưỡng chuẩn sau mã hóa `< 293,25`)* | Tương quan nội kênh (`r_H` / `r_V` / `r_D`) | Tương quan liên kênh (`r_RG` / `r_GB` / `r_RB`) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Dev_calibration`** | 6 | `5,0606 ± 2,8154` | `3,7731 ± 1,9725` | `2.130.356,3` | `0,9570` / `0,9470` / `0,9169` | `0,5199` / `0,5841` / `0,3840` |
| **`T1_tyag019_gray`** | 8 | `7,0199 ± 0,5871` | `5,9847 ± 1,1900` | `495.701,1` | `0,9220` / `0,9066` / `0,8728` | N/A *(Grayscale)* |
| **`T2_rgb`** | 13 | `7,1776 ± 0,6044` | `5,6964 ± 0,7866` | `1.048.764,5` | `0,9632` / `0,9578` / `0,9320` | **`0,8913`** / **`0,9494`** / **`0,8290`** |
| **`T3_bossbase_gray`** | 15 | `6,8209 ± 0,7915` | `5,1858 ± 1,0207` | `437.279,9` | `0,9423` / `0,9435` / `0,9113` | N/A *(Grayscale)* |
| **`T4_edge`** | 8 | `0,2500 ± 0,4629` | `0,2497 ± 0,4624` | `50.135.040,0` | `0,4390` / `0,4390` / `0,3855` *(trên 4 ảnh có phương sai $>0$)* | `0,0000` / `0,0000` / `0,0000` *(chỉ xác định trên `checkerboard_rgb`)* |

**Ba nhận xét định lượng trọng yếu từ dữ liệu nền trước mã hóa:**
1. **Dư thừa không gian và liên kênh rất mạnh ở ảnh tự nhiên:** Trước mã hóa, các tập tự nhiên (`T1`, `T2`, `T3`) có tương quan kề trung bình $r_H, r_V \in [0{,}907;\; 0{,}963]$ và đặc biệt tập màu `T2_rgb` có tương quan liên kênh trung bình lên tới **`r_RG = 0,8913`**, **`r_GB = 0,9494`**, **`r_RB = 0,8290`** (cá biệt ảnh 2K `div2k_0842` đạt `r_RG = 0,9967`). Điều này chứng minh trực tiếp vì sao xử lý tách kênh (*channel-wise*) bỏ qua độ dư thừa liên kênh là rủi ro lớn đối với `RQ3`.
2. **Khoảng cách lớn giữa Global Entropy và Local Shannon Entropy (LSE):** Ngay cả các ảnh tự nhiên giàu chi tiết (`T2`, `T3`) đạt Global Entropy `~6,82–7,18` bit nhưng $(30, 1936)$-LSE chỉ ở mức `5,19–5,70` bit (cách xa khoảng chuẩn mã hóa `[7,9019; 7,9030]`), xác nhận giá trị chẩn đoán sắc bén của LSE so với entropy toàn cục (`G20`).
3. **Biên độ khắc nghiệt của tập `T4_edge`:** Sáu ảnh hằng/xung đơn có $H \approx 0$ và trung vị $\chi^2 = 50{,}1$ triệu (cao hơn ngưỡng `293,25` tới hơn `170.000×`), tạo bài kiểm tra áp lực cực đại cho tầng làm trắng khóa và khuếch tán 2D của `Petri-AEAD` ở Bước 7.

---

## Phần 5: Trực quan hóa dữ liệu đầu vào (4 Hình EDA chuẩn bài báo)

Tất cả 4 hình dưới đây được xuất với bảng màu Okabe-Ito thân thiện mù màu, nền trắng đục, bố cục `layout="constrained"` không cắt chữ và đã kiểm tra trực quan `100%`.

![Hình 4.1: Lưới ảnh đại diện theo 5 nhóm phân tầng của bộ benchmark lossless](../results/eda/fig1_dataset_strata_grid.png)

*Hình 4.1: Lưới 20 ảnh đại diện trên 5 nhóm (`Dev`, `T1`, `T2`, `T3`, `T4`), hiển thị rõ kích thước, không gian màu (`L`/`RGB`), Global Entropy và tầng phân loại (giữ nguyên điểm ảnh gốc; vòng tròn đỏ chỉ đánh dấu vị trí xung đơn `(256, 256) = 1` để dễ quan sát).*

![Hình 4.2: Histogram cường độ sáng trước khi mã hóa so với đường tham chiếu đều](../results/eda/fig2_original_histograms.png)

*Hình 4.2: Phân bố histogram cường độ sáng trước khi mã hóa trên 6 đại diện (`T1 peppers`, `T3 Low/High`, `T2 RGB 512² & 768×512`, `T4 checkerboard`) so với mức kỳ vọng đều $E = L/256$ và giá trị $\chi^2$ gốc, thể hiện rõ độ lệch mạnh, đa đỉnh và hai gai cực đoan tại `0` và `255`.*

![Hình 4.3: Đồ thị phân tán tương quan nội kênh H/V/D và liên kênh R-G/G-B/R-B trước mã hóa](../results/eda/fig3_correlation_scatter_matrix.png)

*Hình 4.3: Phân tán `5.000` cặp điểm ảnh mẫu ngẫu nhiên (ghi chú hệ số Pearson chính xác trên toàn ảnh) cho thấy các điểm tập trung chặt quanh đường chéo chính $y = x$ cả ở tương quan nội kênh của `T1 peppers` (`r = 0,968–0,983`) lẫn tương quan liên kênh R–G–B của `T2 sipi_sailboat` (`r = 0,827–0,956`).*

![Hình 4.4: Cân bằng phân tầng, phân bố Entropy/LSE, tương quan nền và kiểm toán khử trùng lặp 2 tầng](../results/eda/fig4_strata_balance_and_dedup.png)

*Hình 4.4: Tổng quan 4 mặt của bộ benchmark: (A) Số lượng ảnh theo nhóm và tầng Entropy; (B) Điểm dữ liệu gốc và trung vị của Global Entropy so với $(30, 1936)$-LSE; (C) Tương quan nội/liên kênh nền (`Mean ± SD`) so với mục tiêu sau mã hóa $\lvert r \rvert < 0{,}01$; (D) Tách biệt rõ rệt giữa 2 ảnh trùng cảnh liên kho bị loại (`4.2.03`, `4.2.07`) nằm sâu trong vùng đỏ với toàn bộ `780` cặp tự nhiên và `264` cặp `Dev × Test` (`228` cặp có `NCC` xác định; `min pHash = 20`, `0` cờ rò rỉ).*

---

## Phần 6: Checklist hoàn thành Bước 4

- [x] Toàn bộ `50/50` ảnh (`8` `T1` + `42` mở rộng) ở định dạng **100% lossless** (`TIFF`, `PNG`, `PGM`), `0` tệp JPEG, đúng mode `L` 8-bit (`30` ảnh) và `RGB` 24-bit (`20` ảnh).
- [x] Mọi tệp đều đã khóa `file_sha256` và `decoded_pixel_sha256` trong [sources.lock.json](../data/sources.lock.json), [extended_sources.lock.json](../data/extended_sources.lock.json) và [extended_manifest.json](../data/extended_manifest.json), đối chiếu khớp `50/50` byte-for-byte.
- [x] Đã chạy khử trùng lặp 2 tầng (`decoded_pixel_sha256` + `64-bit pHash/dHash` + `NCC`) lưu trong [dedup_report.json](../data/dedup_report.json): bắt và loại `2/2` cặp trùng cảnh liên kho (`4.2.03`, `4.2.07`), xác nhận **`0` trùng lặp** và **`0` rò rỉ** giữa `Dev` và `Test` (`min pHash = 20`).
- [x] Đã phân tầng cân bằng trên đủ 4 trục (độ phân giải, không gian màu, 3 tầng Entropy, ảnh biên cực đoan) và tách cứng `Dev/Calibration` (`6` ảnh) khỏi `Frozen Test Set` (`T1–T4`, `44` ảnh) trong [split_manifest.json](../data/split_manifest.json).
- [x] Đã xuất đủ 4 hình EDA độ phân giải cao trong `results/eda/`, kiểm tra trực quan `100%` không chồng lấn chữ và lưu trọn vẹn notebook thực thi [03_dataset_prep_and_eda.ipynb](../notebooks/03_dataset_prep_and_eda.ipynb).
