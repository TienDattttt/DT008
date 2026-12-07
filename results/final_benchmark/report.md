# Bước 7: Báo Cáo Thực Nghiệm Chính Thức, Nghiên Cứu Ablation (`M0 → M3`), Độ Ổn Định & So Sánh Đa Baseline (`Petri-AEAD` vs `tyag019`, Chuẩn Công Nghiệp & Hệ Mã Ảnh Học Thuật)

> **Truy vết thực thi đóng băng (Pre-registration Integrity):** Toàn bộ thực nghiệm chạy **đúng 1 lần duy nhất** trên tập kiểm thử đóng băng `Frozen Test Set` (`44` ảnh lossless thuộc `T1–T4`) bằng notebook [05_final_benchmark_and_verification.ipynb](../../notebooks/05_final_benchmark_and_verification.ipynb) (`46` cell, `0` lỗi) trên Google Colab Pro+ (`Intel Xeon 2.20 GHz`, Python `3.13.18`, `cryptography 50.0.2`, `GCC 13.3.0`, đơn luồng `OPENBLAS=OMP=MKL=1`), clone trực tiếp từ tag Git đóng băng **`protocol-frozen-v1`** (`commit c6f74dacb045`) tại `https://github.com/TienDattttt/DT008.git`.  
> **Cổng kiểm toán độc lập:** [verification.json](verification.json) — **`STATUS = PASSED` (`11/11` kiểm tra đạt, `0 mismatches`)**, tái xác minh `100%` SHA-256 giao thức (`f54cce771c8e7fe9...`), `5/5` khóa dữ liệu, `0` byte sai lệch mã nguồn `cell_03` & `cell_07`, giải mã bit-exact `35/35` bản mã nhị phân mẫu trên đĩa và tái phân tích độc lập `6/6` thư mục đầu ra C gốc của NIST STS 2.1.2 (`1.128` dòng tổng hợp phép thử con).  
> **Thư mục dữ liệu raw đầy đủ:** [runs/20261207_colab_pro_plus/](runs/20261207_colab_pro_plus/) (`28` tệp `.csv`/`.json` kèm bảng băm SHA-256).

---

## 1. Tóm tắt kết quả cốt lõi (Executive Findings)

Thực nghiệm trả lời đầy đủ 4 câu hỏi nghiên cứu (`RQ1–RQ4`) đã khóa tại [03_muc_tieu_va_de_xuat_mo_hinh.md](../../reports/03_muc_tieu_va_de_xuat_mo_hinh.md) và [frozen_protocol.json](../../configs/frozen_protocol.json) với không một lần chỉnh sửa siêu tham số (`d = 4`, $C_{\max} = 15$, `warmup = 128`, `diffusion_rounds = 2`, `master_seed = 20261207`):

1. **`RQ1` — Động lực học mạng Petri bảo toàn khả nghịch (`RC-SPN`) & tách bạch đóng góp `SHA-256` (`G6, G8, G9, G10, G11, G12`):**
   - Qua **`1.000.000` bước hậu warm-up** (`6,57 s` Python thuần), `RC-SPN` giữ tổng token cố định tuyệt đối ở $S_0 = 1.920$ (`max|drift| = 0`, `halts = 0`, `sat_256 = 0`, $0 \le M_p \le 15$, $|T_{\text{enabled}}| = 170{,}42 \pm 12{,}97 \in [110, 234]$, entropy phân bố token đạt `3,9593 / 4,0000` bit). Ngược lại, bản gốc `M0` (`tyag019` tái lập bit-exact) trong `10.000` bước trôi dương từ `32.404` lên `387.979` token (`+35,56` token/bước), phát sinh `1.904` lần đứng hình (`19,04%`, cần bơm cưỡng bức `199.460` token) và tụt trung bình $|T_{\text{enabled}}|$ xuống `16,66`.
   - Khóa mật giảm **`32.832×`** từ `1.050.624 B` (`int64` ma trận) xuống **`32 B`** (`256`-bit), loại bỏ nút thắt nén seed `10,24` bit bằng `HKDF-SHA256` + bộ chọn `SHA-256-CTR`. Thông lượng dòng khóa `M1` đạt **`5,06–5,23 MB/s`** đơn luồng Python — nhanh hơn `M0` (`0,00534 MB/s`) từ **`937×` đến `979×`**.
   - **Chứng minh định lượng `G10` bằng NIST SP 800-22 Rev. 1a Tầng 2 (`100 × 10⁶` bit, mã C gốc `assess`):** Chuỗi marking `RC-SPN` thô **trước `SHA-256`** (đóng gói không mất mát 4-bit/vị trí) chỉ đạt **`24/188` (`12,77%`) Proportion** và **`2/162` (`1,23%`) Uniformity**, trong khi `M0-Counter` (`Counter + SHA-256`) đạt `185/188` (`98,40%`) Proportion và `188/188` (`100%`) Uniformity, còn **`M1/M3` (`RC-SPN + SHA-256`) đạt `187/188` (`99,47%`) Proportion và `188/188` (`100%`) Uniformity** (tốt hơn mức kỳ vọng nhị thức `184,54/188` của nguồn ngẫu nhiên đều lý tưởng). Điều này xác nhận tính ngẫu nhiên mật mã đến từ tầng trích xuất `SHA-256`, còn `RC-SPN` đảm nhiệm máy trạng thái phi tuyến phụ thuộc khóa có bảo toàn bất biến.
2. **`RQ2` — Kháng vi sai cố định nonce, chống KPA/CPA trùng nonce & xác thực AEAD (`G1, G2, G3, G4`):**
   - Trên **`3.600` phép thử vi sai cố định khóa và cố định nonce** (`100` vị trí × `9` mô hình × `4` ảnh đại diện `T1–T4`), `M0`, `M0-Counter`, `M1` cùng thất bại `0/400` (`NPCR ≈ 45%–53%`, `UACI ≈ 5,7%–7,5%`, `BER ≈ 5,7%–6,6%`); cả 3 chuẩn dòng không kháng trùng nonce (`B1 AES-CTR`, `B2 AES-GCM`, `B3 ChaCha20-Poly1305`) trượt `0/400` (`NPCR ≤ 0,0015%`); hệ mã hỗn loạn `B4` (`2D-LSCM`) chỉ đạt `2/400` (`0,5%`). Trái lại, **`M3` (`Petri-AEAD-RGB`) đạt `360/400` (`90,00%`) kiểm định đồng thời Wu et al. (2011) ($\alpha = 0{,}05$)** — khớp chặt mức chuẩn lý tưởng `89,6%` đo bằng Monte Carlo trên `500` cặp ảnh ngẫu nhiên đều độc lập (xác suất đồng thời lý thuyết $0{,}95 \times 0{,}95 = 90{,}25\%$) — và **`400/400` (`100%`) BER trong `[49%, 51%]`**.
   - Dưới tấn công **KPA/CPA ép trùng nonce**, `M0`, `M0-Counter`, `M1`, `B1`, `B2`, `B3` lộ **`100,00%` pixel gốc (`PSNR = ∞`, `SSIM = 1,0`)**; còn `M2` và **`M3`** chỉ khớp ngẫu nhiên **`0,39%–0,42%` (`PSNR = 7,29–8,87 dB < 10 dB`, `SSIM ≤ 0,013`)**.
   - Trong bộ kiểm thử **`1.000` mẫu giả mạo chủ động** (lật 1 bit bản mã, lật bit nonce/AD/tag, vá 64 byte tổng XOR = 0, cắt 1/16–1/4, nhiễu muối tiêu 1%–25%), cả 4 mô hình AEAD (`M2`, `M3`, `B2`, `B3`) đạt **`1.000/1.000` (`100,0%`) từ chối mật mã**, trong khi toàn bộ 5 mô hình không AEAD (`M0`, `M0-Counter`, `M1`, `B1`, `B4`) đạt **`0,0%` từ chối** (lật 1 bit bản mã của `M0/M1` âm thầm làm hỏng đúng `2,00` pixel với `PSNR = 72,31 dB`).
3. **`RQ3` — Khuếch tán liên kênh RGB, săn phản ví dụ hộp trắng & tổng quát hóa `T1–T4` (`G14, G15, G20`):**
   - Trên **`44/44` ảnh `Frozen Test` (`T1–T4`, từ `256²` đến `2K RGB` `2040×1356×3`, bao gồm `all_zero`, `all_255`, `single_impulse`, `checkerboard`)**, **`M3`** đạt `44/44` (`100%`) giải mã không mất mát bit-exact (`MSE = 0`, `SSIM = 1,0`), `H = 7,99927 ± 0,00070` (`CV = 0,0088%`), `43/44` (`97,7%`) đạt `(30, 1936)-LSE` hiệu chuẩn, **`44/44` (`100%`) đạt $\chi^2$ histogram**, $\max \lvert r_{\text{intra}} \rvert = 0{,}00853 < 0{,}01$ và $\max \lvert r_{\text{cross}} \rvert = 0{,}00912 < 0{,}01$.
   - Trên ảnh màu `T2/sipi_house`, **`M2` (mã hóa tách kênh RGB)** sụp đổ về **`33,20%` NPCR / `11,16%` UACI / `16,67%` BER (`0/100` Wu PASS)** và `0,00%` lan truyền sang hai kênh còn lại trong săn phản ví dụ góc cuối `(255, 255, R/G/B)`. Ngược lại, **`M3` (khuếch tán liên kênh hợp nhất)** đạt **`95/100` Wu PASS trên `sipi_house`**, **`6/6` (`100%`) PASS cả 3 kênh R/G/B** ở kiểm thử hộp trắng góc cuối trên `sipi_house` lẫn `edge_all_zero_256_rgb`, đồng thời giảm overhead RGB từ `124 B` xuống **`60 B` cố định**. Quan trọng hơn, ngay cả khi **tắt hoàn toàn SIV và khóa cứng dòng khóa (`M3_EncCore_FrozenKS`)**, 1 bit lật ở góc cuối `(255, 255, B)` vẫn khuếch tán `99,57%–99,65%` NPCR trên cả 3 kênh R, G, B (kiểm chứng trực tiếp phòng thủ trước tấn công tách dòng khóa của Alfarajat 2026).
4. **`RQ4` — Định vị công bằng trước chuẩn công nghiệp và hệ mã học thuật (`G22, G23`):**
   - Trong cùng tầng **Python/NumPy đơn luồng**, `M3` đạt **`1,065 MB/s`** (`234,7 ms` trên ảnh `512×512`, **`199,4×` nhanh hơn `M0`**), chậm hơn `B4` (`1,79 MB/s`, `139,9 ms`) khoảng `1,68×` do chi phí xác thực SIV-HMAC và khuếch tán phi tuyến 2 vòng đầy đủ (thứ mà `B4` đánh đổi dẫn tới `0%` chống giả mạo và `0–2/100` vi sai cố định nonce).
   - So với tầng **C/OpenSSL có tăng tốc phần cứng (`AES-NI`/`AVX2`)**, `B2 AES-256-GCM` (`1.508 MB/s`) và `B3 ChaCha20-Poly1305` (`840 MB/s`) nhanh hơn bản Python `M3` khoảng **`789×–1.416×`**. Báo cáo tách bạch thẳng thắn khoảng cách ngôn ngữ/phần cứng này, đồng thời chỉ rõ ưu thế kiến trúc của `M3` về **kháng lạm dụng trùng nonce (`SIV-AEAD`)** mà `AES-GCM` và `ChaCha20-Poly1305` chuẩn không cung cấp.

---

## 2. Thiết lập thực nghiệm & Tính minh bạch đóng băng

Toàn bộ tham số phần cứng, phần mềm và dấu vân tay mã nguồn được ghi tự động tại [runtime_info.json](runs/20261207_colab_pro_plus/runtime_info.json):

| Hạng mục | Cấu hình xác minh thực tế |
| --- | --- |
| Kho mã & Tag đóng băng | `https://github.com/TienDattttt/DT008.git` @ tag **`protocol-frozen-v1`** (`c6f74dacb045`) |
| Giao thức & Manifest SHA-256 | `frozen_protocol.json`: `f54cce771c8e7fe9...`; `frozen_manifest.json`: `151065b711e8a6f8...` |
| Phần cứng Colab Pro+ | `Intel(R) Xeon(R) CPU @ 2.20GHz` (`2` vCPU), RAM `12 GiB`, `Linux 6.6.159+ x86_64` |
| Môi trường thực thi | Python `3.13.18`, NumPy `2.4.6`, SciPy `1.16.3`, `cryptography 50.0.2`, `GCC 13.3.0` |
| Khóa đơn luồng đo timing | `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1` |
| Nhị phân NIST STS 2.1.2 gốc | Biên dịch `gcc -O2 -fcommon ... -lm` từ `sts-2_1_2.zip` (`assess` SHA-256: `05b852711ef5dfc3...`) |
| Tập kiểm thử (`Frozen Test Set`) | **`44` ảnh lossless** (`0` rò rỉ với `6` ảnh `Dev`): `T1 = 8` (Gray gốc `tyag019`), `T2 = 13` (RGB `USC-SIPI + Kodak + DIV2K 2K`), `T3 = 15` (`BOSSbase 1.01` phân tầng 5 Low / 5 Mid / 5 High), `T4 = 8` (4 Gray + 4 RGB biên cực đoan) |

---

## 3. Bảng 1 — Nghiên cứu Ablation nội bộ (`M0 → M0-Counter → M1 → M2 → M3`)

Bảng 1 tổng hợp đóng góp định lượng của từng nấc kiến trúc trên 4 trụ cột (Động lực học & Ngẫu nhiên, Vi sai & Kháng tấn công, Liên kênh RGB & Ảnh biên, Tài nguyên & Tốc độ trên ảnh `512×512` xám `T1/peppers` và `512×512×3` RGB `T2/sipi_sailboat`):

| Chỉ số đánh giá | `M0` (`tyag019` gốc) | `M0-Counter` (`G10` đối chứng) | `M1` (`RC-SPN` dòng) | `M2` (`Petri-AEAD` tách kênh) | `M3` (`Petri-AEAD-RGB` Full) |
| --- | --- | --- | --- | --- | --- |
| **Giải mã Lossless (`byte_exact`)** | `6/6` mẫu `T1–T4` (`100%`) | `44/44` (`100%`) | `44/44` (`100%`) | `44/44` (`100%`) | **`44/44` (`100%`)** |
| **Kích thước khóa mật (`bytes`)** | `1.050.624` (`1,00 MiB`) | `32` | `32` | `32` | **`32`** (`-32.832×`) |
| **Overhead bản mã (Gray / RGB)** | `16 B` / `16 B` | `28 B` / `28 B` | `28 B` / `28 B` | `60 B` / `124 B` | **`60 B` / `60 B`** |
| **Trôi token / Halt mạng Petri** | `+35,56`/bước; `19,04%` halt | Không dùng Petri | **`0` drift; `0` halt** (`10⁶` bước) | **`0` drift; `0` halt** | **`0` drift; `0` halt** |
| **NIST L2 Prop / Unif (`100×10⁶` b)** | `187/188` *(L1 `1×10⁶` b)* | `185/188` / `188/188` | **`187/188` / `188/188`** | kế thừa `M1` | **`187/188` / `188/188`** |
| **Global Entropy `H` (mean ± SD)** | `7,99785 ± 0,00120` *(n=6)* | `7,99927 ± 0,00071` | `7,99928 ± 0,00068` | `7,99926 ± 0,00071` | **`7,99927 ± 0,00070`** |
| **`(30,1936)-LSE` đạt (Hiệu chuẩn)** | `5/6` (`83,3%`) | `39/44` (`88,6%`) | `41/44` (`93,2%`) | `43/44` (`97,7%`) | **`43/44` (`97,7%`)** |
| **$\chi^2$ Histogram đạt ($\alpha=0{,}05$)** | `5/6` (`83,3%`) | `43/44` (`97,7%`) | `43/44` (`97,7%`) | `38/44` (`86,4%`) | **`44/44` (`100,0%`)** |
| **Vi sai cố định nonce — Gray (`T1,T3,T4`)** | `0/300` (`NPCR ≈ 49%`) | `0/300` (`NPCR ≈ 49%`) | `0/300` (`NPCR ≈ 49%`) | `274/300` (`91,3%`) | **`265/300` (`88,3%`)** |
| **Vi sai cố định nonce — RGB (`T2`)** | `0/100` (`NPCR = 50,7%`) | `0/100` (`NPCR = 50,7%`) | `0/100` (`NPCR = 50,7%`) | **`0/100` (`NPCR = 33,2%`)** | **`95/100` (`NPCR = 99,61%`)** |
| **Săn phản ví dụ góc cuối RGB (6 ca)** | Trượt (`0/6`) | Trượt (`0/6`) | Trượt (`0/6`) | Trượt (`0/6`, 2 kênh `0%`) | **`6/6` (`100%` cả 3 kênh)** |
| **KPA / CPA trùng nonce (khớp pixel)** | `100,0%` (`PSNR = ∞`) | `100,0%` (`PSNR = ∞`) | `100,0%` (`PSNR = ∞`) | `0,39–0,42%` (`≤8,87 dB`) | **`0,42%` (`7,29–8,87 dB`)** |
| **Từ chối giả mạo (`1.000` mẫu)** | `0/755` (`0,0%`) | `0/1.000` (`0,0%`) | `0/1.000` (`0,0%`) | **`1.000/1.000` (`100%`)** | **`1.000/1.000` (`100%`)** |
| **Độ nhạy khóa 1-bit (`30` khóa, từ chối)** | `99,61%` / `0%` từ chối | `99,61%` / `0%` từ chối | `99,61%` / `0%` từ chối | `99,61%` / **`100%`** | **`99,61%` / `100%`** |
| **Mã hóa `512×512` Gray (trung vị)** | `46.788,6 ms` (`0,0053 MB/s`) | `11,63 ms` (`21,50 MB/s`) | `49,43 ms` (`5,06 MB/s`) | `238,11 ms` (`1,05 MB/s`) | **`234,74 ms` (`1,065 MB/s`)** |
| **Hệ số tăng tốc vs `M0` (`512×512`)** | `1,0×` | `4.026,6×` | **`947,2×`** | `196,6×` | **`199,4×`** |
| **Mã hóa `512×512×3` RGB (trung vị)** | `~140.400 ms` *(ngoại suy)* | `35,37 ms` (`21,20 MB/s`) | `144,88 ms` (`5,18 MB/s`) | `720,51 ms` (`1,04 MB/s`) | **`709,69 ms` (`1,057 MB/s`)** |

**Nhận xét nhân quả theo từng nấc Ablation:**
- **`M0 → M1` (`RQ1`):** Giảm `32.832×` kích thước khóa, triệt tiêu hoàn toàn trôi token và deadlock qua `10⁶` bước, tăng tốc **`947×`**, nhưng giữ phản hồi XOR-CBC 1 chiều nên vi sai cố định nonce (`0/400`), KPA trùng nonce (`100%` lộ) và giả mạo (`0%`) **giữ nguyên hoàn toàn** như `M0` và `M0-Counter`.
- **`M1 → M2` (`RQ2`):** Bổ sung `SIV-HMAC-SHA256` và khuếch tán 2D phi tuyến 2 vòng đẩy vi sai cố định nonce trên ảnh xám từ `0/300` lên `274/300`, đẩy kháng KPA trùng nonce từ lộ `100%` xuống `0,4%` (`≤ 8,87 dB`), và nâng từ chối giả mạo từ `0%` lên **`100%`**. Tuy nhiên, trên ảnh màu RGB (`T2/sipi_house`), cơ chế tách kênh làm `M2` trượt toàn bộ `0/100` (`NPCR = 33,20%`) và tăng overhead lên `124 B`.
- **`M2 → M3` (`RQ3`):** Thay tách kênh bằng khuếch tán liên kênh 4 bước khả nghịch + hoán vị toàn cục $H \times W \times 3$ + một thẻ SIV duy nhất giúp `M3` đạt **`95/100` Wu PASS trên RGB**, `6/6` PASS phản ví dụ góc cuối, giảm overhead RGB từ `124 B` còn **`60 B`** và nhanh hơn nhẹ `M2` trên RGB (`709,7 ms` vs `720,5 ms`) nhờ chỉ cần 1 phiên `RC-SPN` + 1 thẻ SIV thay vì 3 phiên rời nhau.

---

## 4. Bảng 2 — So sánh đa mô hình trên đa tập dữ liệu (`T1–T4`, `9` mô hình)

### 4.1. Thống kê ngẫu nhiên, độ ổn định và tương quan trên toàn bộ `44` ảnh `Frozen Test`

Nguồn: [matrix_stats_8models_44images.csv](runs/20261207_colab_pro_plus/matrix_stats_8models_44images.csv) (`352` cặp) và [matrix_stats_m0_representative.csv](runs/20261207_colab_pro_plus/matrix_stats_m0_representative.csv) (`6` ảnh đại diện `T1–T4` của `M0` do tốc độ `5,4 KiB/s` làm toàn bộ 44 ảnh cần `~2,1` giờ chỉ cho một lượt mã hóa). Trước mã hóa, các ảnh tự nhiên `T1–T3` có $\max \lvert r_{\text{intra}} \rvert \in [0{,}925, 0{,}972]$ và $\max \lvert r_{\text{cross}} \rvert = 0{,}954$ (`T2`); tập biên `T4` có entropy `0,00–1,00` bit.

| Mô hình | Tầng triển khai | Số ảnh | Entropy `H` (mean ± SD, CV%) | LSE đạt Hiệu chuẩn / Wu 2013 | $\chi^2$ đạt ($\alpha=0{,}05$) | $\max \lvert r_{\text{intra}} \rvert$ (mean / max) | $\max \lvert r_{\text{cross}} \rvert$ (mean / max) |
| --- | --- | :---: | --- | :---: | :---: | :---: | :---: |
| `M0_tyag019` | Python/NumPy | `6` *(T1–T4)* | `7,99785 ± 0,00120` (`0,015%`) | `5/6` / `2/6` | `5/6` | `0,00525` / `0,00797` | `0,00562` *(n=1)* |
| `M0_counter` | Python/NumPy | `44` | `7,99927 ± 0,00071` (`0,009%`) | `39/44` / `11/44` | `43/44` | `0,00322` / `0,00912` | `0,00339` / `0,01006` |
| `M1_sparse_petri` | Python/NumPy | `44` | `7,99928 ± 0,00068` (`0,009%`) | `41/44` / `13/44` | `43/44` | `0,00310` / `0,00923` | `0,00255` / `0,00474` |
| `M2_petri_aead` | Python/NumPy | `44` | `7,99926 ± 0,00071` (`0,009%`) | `43/44` / `16/44` | `38/44` | `0,00345` / `0,00786` | `0,00307` / `0,00732` |
| **`M3_petri_aead_rgb`** | **Python/NumPy** | **`44`** | **`7,99927 ± 0,00070` (`0,009%`)** | **`43/44` / `18/44`** | **`44/44`** | **`0,00325` / `0,00853`** | **`0,00294` / `0,00912`** |
| `B1_aes_256_ctr` | C/OpenSSL AES-NI | `44` | `7,99928 ± 0,00071` (`0,009%`) | `43/44` / `15/44` | `43/44` | `0,00330` / `0,01175` | `0,00237` / `0,00582` |
| `B2_aes_256_gcm` | C/OpenSSL AES-NI | `44` | `7,99926 ± 0,00072` (`0,009%`) | `43/44` / `18/44` | `42/44` | `0,00356` / `0,00998` | `0,00245` / `0,00892` |
| `B3_chacha20_poly1305` | C/OpenSSL AVX2/SW | `44` | `7,99928 ± 0,00071` (`0,009%`) | `42/44` / `15/44` | `43/44` | `0,00306` / `0,00820` | `0,00379` / `0,00940` |
| `B4_chaos_2d_diff` | Python/NumPy | `44` | `7,99926 ± 0,00074` (`0,009%`) | `42/44` / `15/44` | `43/44` | `0,00313` / `0,01122` | `0,00276` / `0,00584` |

**Xác nhận thực nghiệm sai số loại I của Wu et al. (2013) Bảng 1:** Trên `44` bản mã thực của cả `AES-256-CTR` (`15/44 = 34,1%`), `AES-256-GCM` (`18/44 = 40,9%`), `ChaCha20-Poly1305` (`15/44 = 34,1%`) và `M3` (`18/44 = 40,9%`), khoảng công bố `[7,9019013; 7,9030373]` loại nhầm hơn `59%–66%` bản mã mật mã chuẩn; trong khi khoảng hiệu chuẩn đúng `σ₁/√30` (`[7,89930; 7,90560]` cho 1 kênh và `[7,90063; 7,90427]` cho trung bình 3 kênh RGB) cho tỷ lệ đạt `42–43/44` (`95,5%–97,7%`), khớp lý thuyết $1 - \alpha = 95\%$.

### 4.2. Tổng quát hóa của `M3` trên từng nhóm dữ liệu `T1–T4`

| Nhóm dữ liệu (`Frozen Test`) | Số ảnh | Plaintext `H` (mean) | Cipher `H` (mean ± SD) | LSE đạt | $\chi^2$ đạt | $\max \lvert r_{\text{intra}} \rvert$ (max) | $\max \lvert r_{\text{cross}} \rvert$ (max) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `T1_tyag019_gray` (Gốc `tyag019`) | `8` | `7,0199` | `7,99900 ± 0,00101` | `8/8` | `8/8` | `0,00552` | — |
| `T2_rgb` (`USC-SIPI + Kodak + DIV2K 2K`) | `13` | `7,1776` | `7,99969 ± 0,00036` | `13/13` | `13/13` | `0,00719` | `0,00703` |
| `T3_bossbase_gray` (`BOSSbase` 3 tầng H) | `15` | `6,8209` | `7,99931 ± 0,00004` | `14/15` | `15/15` | `0,00424` | — |
| `T4_edge` (`all_zero`, `all_255`, `impulse`, `checker`) | `8` | `0,2500` | `7,99881 ± 0,00106` | `8/8` | `8/8` | `0,00853` | `0,00912` |

### 4.3. Vi sai cố định nonce (`3.600` phép thử), săn phản ví dụ hộp trắng & bộ tấn công thực chiến

Nguồn: [diff_summary_by_image_model.csv](runs/20261207_colab_pro_plus/diff_summary_by_image_model.csv), [counterexample_whitebox_audit.csv](runs/20261207_colab_pro_plus/counterexample_whitebox_audit.csv), [attack_kpa_cpa_nonce_reuse.csv](runs/20261207_colab_pro_plus/attack_kpa_cpa_nonce_reuse.csv), [tamper_summary_all9.csv](runs/20261207_colab_pro_plus/tamper_summary_all9.csv), [key_sensitivity_summary.csv](runs/20261207_colab_pro_plus/key_sensitivity_summary.csv).

| Mô hình | Wu PASS: `T1/clock` (`256²`) | Wu PASS: `T4/all_zero` (`256²`) | Wu PASS: `T3/boss_5607` (`512²`) | Wu PASS: `T2/sipi_house` (RGB) | Tổng Wu (`400` thử) | KPA/CPA trùng nonce (`PSNR dB`) | Từ chối giả mạo (`1.000` mẫu) | Từ chối sai khóa (`30` khóa) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `M0_tyag019` | `0/100` | `0/100` | `0/100` | `0/100` | `0/400` (`0,0%`) | `∞` (lộ `100%`) | `0/755` (`0,0%`) | `0/30` (`0,0%`) |
| `M0_counter` | `0/100` | `0/100` | `0/100` | `0/100` | `0/400` (`0,0%`) | `∞` (lộ `100%`) | `0/1.000` (`0,0%`) | `0/30` (`0,0%`) |
| `M1_sparse_petri` | `0/100` | `0/100` | `0/100` | `0/100` | `0/400` (`0,0%`) | `∞` (lộ `100%`) | `0/1.000` (`0,0%`) | `0/30` (`0,0%`) |
| `M2_petri_aead` | `92/100` | `90/100` | `92/100` | **`0/100`** | `274/400` (`68,5%`) | `7,31–8,87` (kháng) | **`1.000/1.000` (`100%`)** | **`30/30` (`100%`)** |
| **`M3_petri_aead_rgb`** | **`87/100`** | **`84/100`** | **`94/100`** | **`95/100`** | **`360/400` (`90,0%`)** | **`7,29–8,87` (kháng)** | **`1.000/1.000` (`100%`)** | **`30/30` (`100%`)** |
| `B1_aes_256_ctr` | `0/100` | `0/100` | `0/100` | `0/100` | `0/400` (`0,0%`) | `∞` (lộ `100%`) | `0/1.000` (`0,0%`) | `0/30` (`0,0%`) |
| `B2_aes_256_gcm` | `0/100` | `0/100` | `0/100` | `0/100` | `0/400` (`0,0%`) | `∞` (lộ `100%`) | **`1.000/1.000` (`100%`)** | **`30/30` (`100%`)** |
| `B3_chacha20_poly1305` | `0/100` | `0/100` | `0/100` | `0/100` | `0/400` (`0,0%`) | `∞` (lộ `100%`) | **`1.000/1.000` (`100%`)** | **`30/30` (`100%`)** |
| `B4_chaos_2d_diff` | `0/100` | `0/100` | `2/100` | `0/100` | `2/400` (`0,5%`) | `7,29–8,87` (kháng) | `0/1.000` (`0,0%`) | `0/30` (`0,0%`) |

*Phân tích thống kê tỷ lệ Wu đồng thời:* Do kiểm định Wu et al. (2011) yêu cầu đồng thời `NPCR ≥ N*` ($\alpha = 0{,}05$) **và** `UACI ∈ [U⁻, U⁺]` ($\alpha = 0{,}05$), xác suất vượt đồng thời của hai ảnh ngẫu nhiên đều độc lập là $0{,}95 \times 0{,}95 = 90{,}25\%$ (kiểm chứng Monte Carlo `500` cặp tại `256²` cho `89,6%`). Ngoài ra, cả `100` phép thử trên cùng ảnh dùng chung một bản mã gốc $C_0$, nên sai lệch mẫu hữu hạn nhỏ của $C_0$ ở kích thước `256²` (`65.536` byte) làm tỷ lệ đạt dao động quanh `84%–92%`, và hội tụ chặt về `94%–95%` ở kích thước lớn hơn (`512²` và `256²×3`). Điểm quyết định nằm ở vị trí `first / mid / last`: `M3` đạt **12/12 (`100%`)** tại cả 3 vị trí biên (đầu, giữa, cuối) trên cả 4 ảnh `T1–T4` (trong khi `M0` ở vị trí `last` giảm về `0,0015%` trên `256²` và `0,00038%` trên `512²`).

![Hình 2. Phân phối kiểm thử vi sai cố định khóa & cố định nonce](figures/fig2_ablation_differential_boxplots.png)

*Săn phản ví dụ hộp trắng RGB (góc cuối `(255, 255, R/G/B)` trên `sipi_house` và `edge_all_zero_256_rgb`):* `M2` và `B4` chỉ lan truyền đúng 1 kênh (`0,00%` trên 2 kênh còn lại — `0/6` PASS). `M3` (Full SIV) đạt **`6/6` PASS toàn cục và `6/6` PASS đồng thời cả 3 kênh R, G, B** (`NPCR = 99,58%–99,65%`, `BER = 49,98%–50,11%`). Khi **tắt hoàn toàn SIV và khóa cứng dòng khóa (`M3_EncCore_FrozenKS`)**, cả 3 kênh R, G, B vẫn đạt `99,57%–99,65%` NPCR và `49,97%–50,09%` BER trong cả 6 trường hợp (4/6 đạt ngưỡng tổng $\alpha = 0{,}05$; 2 ca lệch biên vi mô `99,5860%` vs `99,5863%` và `UACI = 33,61%` vs `33,57%` do biến thiên mẫu hữu hạn, không tồn tại kênh mù hay điểm chết khuếch tán).

---

## 5. Bảng 3 — Kiểm định NIST SP 800-22 Rev. 1a Tầng 2 (`m = 100 × 10⁶` bit, Đủ `188` Subtest)

Nguồn: [nist_level2_summary_6gens.csv](runs/20261207_colab_pro_plus/nist_level2_summary_6gens.csv), [nist_level2_by_family_6gens.csv](runs/20261207_colab_pro_plus/nist_level2_by_family_6gens.csv), và [nist_l1_M0_tyag019_1seq.json](runs/20261207_colab_pro_plus/nist_l1_M0_tyag019_1seq.json). Trước khi chạy chính thức, Cell 19 đã chứng minh sai khác tuyệt đối `= 0,0` trên toàn bộ `188` subtest giữa chạy gộp trực tiếp và chạy phân mảnh song song trên nhị phân C gốc `assess`.

| Bộ sinh dòng khóa (`100 × 10⁶` bit = `12,5 MB`) | Proportion đạt ($p \ge 0{,}96015$) | Uniformity đạt ($P_T \ge 0{,}0001$, $m_{\text{eff}} \ge 55$) | Đạt đồng thời nghiêm ngặt | Chi tiết subtest không đạt |
| --- | :---: | :---: | :---: | --- |
| **`Raw RC-SPN Markings` (trước `SHA-256`, `G10`)** | **`24/188` (`12,77%`)** | **`2/162` (`1,23%`)** | **`2/188`** | Trượt `164/188` Prop (100% `Frequency`, `Runs`, `FFT`, `NonOverlappingTemplate 0/148`, `Serial`, `Universal`, `ApproxEntropy`, `CumSums`) |
| `M0-Counter` (`Counter + SHA-256`, đối chứng `G10`) | `185/188` (`98,40%`) | `188/188` (`100,00%`) | `185/188` | `3` subtest `NonOverlappingTemplate` (`95–96/100`, $P_T \ge 0{,}18$) |
| **`M1/M3` Đề xuất (`RC-SPN + SHA-256`)** | **`187/188` (`99,47%`)** | **`188/188` (`100,00%`)** | **`187/188`** | `1` subtest `NonOverlappingTemplate[56]` (`96/100`, $P_T = 0{,}4012$) |
| `B1/B2` (`AES-256-CTR`) | `184/188` (`97,87%`) | `188/188` (`100,00%`) | `184/188` | `4` subtest `NonOverlappingTemplate` (`95–96/100`, $P_T \ge 0{,}10$) |
| `B3` (`ChaCha20`) | `185/188` (`98,40%`) | `188/188` (`100,00%`) | `185/188` | `3` subtest `NonOverlappingTemplate` (`96/100`, $P_T \ge 0{,}17$) |
| `B4` (`2D-LSCM` Chaos) | `182/188` (`96,81%`) | `188/188` (`100,00%`) | `182/188` | `1` `BlockFrequency` + `5` `NonOverlappingTemplate` (`95–96/100`, $P_T \ge 0{,}076$) |
| `M0_tyag019` *(Tham chiếu Tầng 1: `1 × 10⁶` bit)* | `187/188` *(L1)* | *Không áp dụng (`m=1`)* | — | Sinh `1` chuỗi tốn `20,75 s` → `100` chuỗi ước tính **`34,6` phút** (định lượng `G12`) |

*Ghi chú kiểm định đa giả thuyết:* Với $m = 100$ và $\alpha = 0{,}01$, ngưỡng NIST $p_{\min} = 0{,}99 - 3\sqrt{0{,}0099/100} = 0{,}96015$ đòi hỏi $\ge 97/100$ chuỗi đạt. Với nguồn ngẫu nhiên đều lý tưởng $X \sim \text{Binomial}(100, 0{,}99)$, xác suất $P(X \le 96) = 1{,}838\%$, nên kỳ vọng có **`3,46` subtest trượt Proportion trên `188` phép thử** hoàn toàn do ngẫu nhiên. Kết quả thực nghiệm của `M1/M3` (`1` trượt), `M0-Counter` (`3`), `ChaCha20` (`3`) và `AES-256-CTR` (`4`) hoàn toàn nhất quán với phân bố nhị thức lý tưởng, đồng thời tất cả đều đạt **`188/188` (`100%`) Uniformity**. Ngược lại, `Raw RC-SPN Markings` trượt `164/188` Proportion và `160/162` Uniformity vì mỗi bước chỉ đổi `2d = 8` trên `256` vị trí (`96,875%` trùng lặp liên tiếp).

![Hình 4. Săn phản ví dụ hộp trắng RGB và kiểm định NIST SP 800-22 Tầng 2](figures/fig4_rgb_correlation_and_nist_l2.png)

---

## 6. Bảng 4 — Động lực học mạng Petri (`M0` `10⁴` bước vs `RC-SPN` `10⁶` bước)

Nguồn: [petri_dynamics_summary.json](runs/20261207_colab_pro_plus/petri_dynamics_summary.json), [petri_dynamics_rc_spn_1M.csv](runs/20261207_colab_pro_plus/petri_dynamics_rc_spn_1M.csv), [petri_dynamics_m0_10k.csv](runs/20261207_colab_pro_plus/petri_dynamics_m0_10k.csv).

| Tham số động lực học | `M0_tyag019` (`10.000` bước, bit-exact `core.py`) | `RC-SPN` đề xuất (`1.000.000` bước hậu warm-up) |
| --- | :---: | :---: |
| Tổng token khởi tạo $S_0$ | `32.404` | `1.920` (`128 × 15`) |
| Tổng token cuối cùng $\sum M_p$ | **`387.979`** (`11,97× S₀`) | **`1.920`** (`1,0000× S₀`) |
| Trôi tổng token ($\max \lvert \text{drift} \rvert$ / tốc độ) | **`+355.575`** (`+35,5575` token/bước) | **`0`** (`0,0000` token/bước) |
| Số bước đứng hình (`halts` / tỷ lệ) | **`1.904`** (`19,04%`, bơm `199.460` token) | **`0`** (`0,00%`) |
| Số bước bão hòa toàn bộ $\lvert T_{\text{enabled}} \rvert = 256$ | `80` bước | **`0`** bước |
| $\lvert T_{\text{enabled}} \rvert$ (mean ± SD `[min, max]`) | `16,66` `[0, 256]` | **`170,42 ± 12,97` `[110, 234]`** |
| Khoảng giá trị token $M_p$ cuối cùng | `[0, 5.993]` (phân cực không chặn) | **`[0, 15]`** (chặn cứng bởi $C_{\max} = 15$) |
| Entropy phân bố token $H(M)$ cuối cùng | *Không dừng (trôi vô hạn)* | **`3,9593 / 4,0000` bit** (`98,98%`) |
| Entropy seed khởi tạo (khóa cố định) | `10,24` bit (`seed = sum(M_temp)`, `G8`) | **`256` bit** (`HKDF-SHA256` + `SHA-256-CTR`) |

![Hình 1. Đối chứng động lực học mạng Petri M0 vs RC-SPN](figures/fig1_petri_dynamics_1M.png)

---

## 7. Hiệu năng đơn luồng (`30` vòng luân phiên), Tài nguyên & Phân tích độ ổn định

Nguồn: [timing_summary_all_sizes.csv](runs/20261207_colab_pro_plus/timing_summary_all_sizes.csv) (`1.304` mẫu đo đơn luồng trên cùng một phiên Colab Pro+) và [resource_ram_all9.csv](runs/20261207_colab_pro_plus/resource_ram_all9.csv).

### 7.1. Thời gian mã hóa/giải mã, `95% CI`, thông lượng và `Speedup` (`512×512` Gray & `512×512×3` RGB)

| Mô hình | Tầng | `512×512` Gray: Enc Median (`Mean ± SD`, `95% CI`) [ms] | `512×512` Gray: Dec Med [ms] | `512×512` Gray: MB/s (`Speedup`) | `512×512×3` RGB: Enc Med [ms] (`MB/s`) | Hash/byte | Peak RAM (`512²` G / RGB) |
| --- | --- | --- | :---: | :---: | :---: | :---: | :---: |
| `M0_tyag019` | Py/NP | `46.788,6` *(n=1; S1 n=3: `11.394,8` ms)* | `43.594,1` | `0,00534` (`1,0×`) | *~140.400* *(ngoại suy)* | `1,0000` | `1,25 MB` *(256²)* |
| `M0_counter` | Py/NP | `11,63` (`13,41 ± 3,78`; `[12,00; 14,82]`) | `10,89` | `21,50` (`4.027×`) | `35,37` (`21,20`) | `0,0313` | `1,50` / `4,50 MB` |
| `M1_sparse_petri` | Py/NP | `49,43` (`56,84 ± 14,03`; `[51,60; 62,08]`) | `47,79` | `5,06` (**`947×`**) | `144,88` (`5,18`) | `0,0352` | `1,50` / `4,50 MB` |
| `M2_petri_aead` | Py/NP | `238,11` (`293,93 ± 138,21`; `[242,32; 345,54]`) | `190,27` | `1,05` (`197×`) | `720,51` (`1,04`) | `0,0508` | `7,52` / `9,28 MB` |
| **`M3_petri_aead_rgb`** | **Py/NP** | **`234,74`** (`296,41 ± 142,20`; `[243,31; 349,51]`) | **`189,40`** | **`1,065` (`199,4×`)** | **`709,69` (`1,057`)** | **`0,0508`** | **`7,52` / `22,52 MB`** |
| `B4_chaos_2d_diff` | Py/NP | `139,94` (`153,95 ± 28,86`; `[143,17; 164,73]`) | `121,12` | `1,79` (`335×`) | `402,83` (`1,86`) | `0,0000` | `8,75` / `26,25 MB` |
| `B1_aes_256_ctr` | C/AES-NI | `0,236` (`0,252 ± 0,036`; `[0,238; 0,265]`) | `0,129` | `1.057,7` (`198k×`) | `0,608` (`1.233,9`) | `0` | `0,75` / `2,25 MB` |
| `B2_aes_256_gcm` | C/AES-NI | `0,166` (`0,189 ± 0,047`; `[0,172; 0,207]`) | `0,132` | `1.508,5` (`282k×`) | `0,529` (`1.417,4`) | `0` | `0,75` / `2,25 MB` |
| `B3_chacha20_poly1305` | C/AVX2 | `0,298` (`0,314 ± 0,040`; `[0,299; 0,329]`) | `0,267` | `840,2` (`157k×`) | `0,960` (`781,6`) | `0` | `0,75` / `2,25 MB` |

### 7.2. Độ tuyến tính theo kích thước (`256²` → `2K RGB`) và phân tích độ ổn định

- **Khả năng mở rộng tuyến tính (`S1–S6`):** Thông lượng trung vị của `M3` duy trì ổn định sát `1,0 MB/s` trên toàn dải từ `256²` Gray (`0,946 MB/s`, `66,1 ms`), `512²` Gray (`1,065 MB/s`, `234,7 ms`), `512²×3` RGB (`1,057 MB/s`, `709,7 ms`), `1024²` Gray (`1,091 MB/s`, `916,3 ms`), `768×512×3` RGB (`1,075 MB/s`, `1.046,5 ms`), tới `2K RGB 2040×1356×3` (`7,91 MB`: `0,854 MB/s`, `9,28 s`, suy giảm nhẹ `~20%` do bộ nhớ đệm L3 cho mảng hoán vị `int64` `8,3M` phần tử).
- **Độ ổn định chỉ số bảo mật (`Stability`):** Trên toàn bộ `44` ảnh đa nguồn `T1–T4`, hệ số biến thiên (`CV`) của Global Entropy ở `M3` chỉ là **`0,00875%`**, độ lệch chuẩn LSE là **`0,00135`**. Qua **`30` khóa lệch 1 bit**, `M3` đạt `NPCR = 99,609 ± 0,025%`, `UACI = 33,444 ± 0,067%`, `BER = 50,001 ± 0,069%`, khẳng định tính bất biến mạnh với cả dữ liệu đầu vào lẫn biến thiên khóa.
- **Lưu ý độ lệch chuẩn thời gian trên Colab ảo hóa:** Một vài vòng đo Python trên `S2` có nhịp trễ nhất thời do lập lịch hypervisor VM (làm `mean = 296,4 ms` cao hơn `median = 234,7 ms`), do đó **trung vị (`median`)** là thống kê bền vững đại diện cho tốc độ thực tế còn `mean ± SD` và `95% CI` phản ánh đầy đủ nhiễu nền của môi trường đám mây chia sẻ.

![Hình 3. Hiệu năng đơn luồng qua 6 kích thước và hệ số tăng tốc vs M0](figures/fig3_throughput_scaling_and_speedup.png)

---

## 8. Đánh giá thẳng thắn hạn chế, giới hạn phạm vi & hướng phát triển

1. **Khoảng cách triển khai Python/NumPy vs C/AES-NI:** Bản cài đặt chuẩn mực của `Petri-AEAD` (`M3`) viết hoàn toàn bằng Python/NumPy đạt `1,06 MB/s` (`199×` nhanh hơn `M0`), vẫn chậm hơn `~790×–1.415×` so với `ChaCha20-Poly1305` và `AES-256-GCM` viết bằng C/Assembly tối ưu phần cứng trong OpenSSL. Trong ứng dụng thực tế tốc độ cao (video 4K/thời gian thực), tầng `RC-SPN` và khuếch tán 2D cần được chuyển sang C/Rust/SIMD (hoặc phân khối song song hóa cho `G13`).
2. **Chi phí RAM đỉnh cho hoán vị toàn cục RGB:** Trên ảnh `512×512×3` (`0,75 MB`), `M3` tiêu thụ `22,52 MB` RAM đỉnh (so với `9,28 MB` ở `M2` và `2,25 MB` ở `AES-GCM`) do mảng khóa hoán vị `int64` `np.argsort` cho toàn bộ $3HW$ phần tử. Chuyển sang hoán vị tại chỗ bằng mạng Feistel thuận nghịch (`Cycle-Walking Feistel`) hoặc kiểu `uint32` sẽ giảm RAM đỉnh xuống còn `~3–4 MB`.
3. **Chi phí hai lượt đọc của `SIV-AEAD` và phạm vi ngoài bài báo:** Kiến trúc SIV đòi hỏi hai lượt duyệt ảnh (tính `HMAC-SHA256` trước khi mã hóa), không phù hợp với luồng trực tuyến một lượt kích thước không biết trước; ngược lại, nó đổi lấy tính **kháng lạm dụng trùng nonce** tuyệt đối (`0,42%` khớp pixel vs `100%` lộ ở `AES-GCM`/`ChaCha20`). Bốn khoảng trống hạ tầng (`G5` tấn công kênh kề/thời gian phần cứng, `G7` tối ưu đồ thị Petri song song GPU, `G13` kiến trúc giải mã song song đa luồng, `G16` tích hợp giao thức truyền tải mạng có dung sai lỗi gói tin, cùng mở rộng DICOM 16-bit/3D của `G14`) được giữ nguyên trong phạm vi nghiên cứu tiếp theo đúng như cam kết tại Bước 3.
4. **Giới hạn kích thước mẫu của `M0` do chính nút thắt `G12`:** Do `M0` chỉ đạt `5,34–5,48 KiB/s`, việc chạy toàn bộ `44` ảnh (`41 MB`) hay `100 × 10⁶` bit NIST (`12,5 MB`) cho `M0` cần tương ứng `~2,1` giờ và `~35` phút cho riêng một mô hình. Thay vì bỏ qua `M0`, thực nghiệm chạy đầy đủ trên `6` ảnh đại diện phủ cả `4` tập `T1–T4`, `400` phép thử vi sai (tái dụng hợp lệ dòng khóa độc lập bản rõ đã kiểm chứng bit-exact), `30` khóa nhạy, `755` mẫu giả mạo và `1 × 10⁶` bit NIST Tầng 1, đồng thời báo cáo minh bạch mọi mẫu số thực đo.

---

## 9. Trích dẫn tài liệu & Công cụ kiểm định (100% Đã Xác Minh)

1. Mahadeer, A., Arulprakasam, R., Gurusamy, R., & Shang, Y. (2026). Enhancing grayscale image encryption through Petri net dynamics and hash-extracted keystreams. *Journal of Cybersecurity*, 12(1), 1–19 (`tyag019`). DOI: `10.1093/cybsec/tyag019`.
2. Bassham, L. E. et al. (2010). *A Statistical Test Suite for Random and Pseudorandom Number Generators for Cryptographic Applications* (NIST SP 800-22 Rev. 1a, STS 2.1.2). DOI: `10.6028/NIST.SP.800-22r1a`.
3. Wu, Y., Noonan, J. P., & Agaian, S. (2011). NPCR and UACI randomness tests for image encryption. *Cyber Journals: JSAT*, 1(2), 31–38.
4. Wu, Y., Zhou, Y., Saveriades, G., Agaian, S., Noonan, J. P., & Natarajan, P. (2013). Local Shannon entropy measure with statistical tests for image randomness. *Information Sciences*, 222, 323–342. DOI: `10.1016/j.ins.2012.07.049`.
5. Rogaway, P., & Shrimpton, T. (2006). A Provable-Security Treatment of the Key-Wrap Problem. *EUROCRYPT 2006*. DOI: `10.1007/11761679_23`.
6. Harkins, D. (2008). Synthetic Initialization Vector (SIV) Authenticated Encryption Using the Advanced Encryption Standard (AES). *IETF RFC 5297*. DOI: `10.17487/RFC5297`.
7. Hua, Z., Zhou, Y., Pun, C.-M., & Chen, C. L. P. (2015). 2D Sine Logistic modulation map for image encryption. *Information Sciences*, 297, 80–94. DOI: `10.1016/j.ins.2014.11.018`.
8. Alfarajat, M. (2026). Passing NPCR without diffusion: Exact signatures, a detection benchmark and an audit of published image ciphers. *arXiv preprint* `arXiv:2611.25561`.
9. Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. `arXiv:2609.00065`. DOI: `10.48550/arXiv.2609.00065`. *(Công cụ kiểm định trích dẫn, thống kê, trực quan hóa, biên tập và phản biện cục bộ sử dụng trong quy trình đảm bảo chất lượng báo cáo.)*
