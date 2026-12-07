# Bước 7: Thực Nghiệm Ablation, Đánh Giá Độ Ổn Định & So Sánh Đa Baseline Trên Nhiều Tập Dữ Liệu

> **Yêu cầu từ bài giảng của thầy:** Kiểm chứng Ablation và độ ổn định; chạy baseline trên nhiều tập dữ liệu cho cả mô hình của bản thân và các mô hình khác (bao gồm mô hình gốc trong bài báo).

## Skill & Công cụ phù hợp cho Bước 7

| Skill / Công cụ | Phạm vi | Cách áp dụng tại Bước 7 |
| --- | --- | --- |
| **`colab-mcp`** *(Trọng tâm thực thi)* | MCP | Chạy toàn bộ `notebooks/05_final_benchmark_and_verification.ipynb` trên Google Colab Pro+ (3 ma trận Ablation × External Baselines × `T1–T4`, NIST tầng 2 trên Linux, 30 vòng đo timing luân phiên trên cùng 1 phiên runtime). |
| **`statistical-analysis`** | Nội bộ (`.agents/skills/`) | Tổng hợp kết quả độ ổn định (`median`, `mean ± SD`, `95% CI`, CV), phân tích đúng kiểm định đa giả thuyết (188 subtest NIST, 100 phép thử Wu et al.) và so sánh công bằng các mô hình. |
| **`scientific-visualization`** | Nội bộ (`.agents/skills/`) | Vẽ bộ biểu đồ kết quả chuẩn bài báo (quỹ đạo trôi dương vs bảo toàn token, boxplot NPCR/UACI cố định nonce, thông lượng MB/s & Speedup, heatmap tương quan nội/liên kênh RGB). |
| **`verification-before-completion`** | Hệ thống | Bắt buộc chạy cụm cell kiểm toán độc lập cuối notebook và xác nhận `0 mismatches` trước khi tuyên bố hoàn tất thực nghiệm. |
| **`scientific-writing`** + **`unslop-academic-writing`** | Nội bộ (`.agents/skills/`) | Viết báo cáo tổng hợp (`report.md` / báo cáo cuối kỳ) gắn chặt truy vết số liệu raw và chạy slop linter khử sạch văn phong AI. |
| **`peer-review`** *(Chốt cuối trước khi nộp)* | Nội bộ (`.agents/skills/`) | Đóng vai phản biện/giảng viên kiểm tra toàn diện bản thảo báo cáo (phương pháp, thống kê, hình/bảng, trích dẫn, tính tái lập) để vá mọi điểm yếu trước khi nộp và bảo vệ. |

---

## 1. Mục tiêu của Bước 7

- Chạy thực nghiệm chính thức **một lần duy nhất theo cấu hình đã đóng băng ở Bước 6** (`configs/frozen_protocol.json`) trên toàn bộ `Frozen Test Set` (`T1–T4`).
- Chứng minh định lượng đóng góp riêng của từng thành phần kiến trúc (**Ablation Study**), tính ổn định qua lặp lại thống kê (**Stability**), và vị thế thực tế của mô hình đề xuất trước **bài gốc `tyag019`**, **các hệ mã ảnh học thuật khác**, và **3 chuẩn mật mã công nghiệp**.
- Xác minh độc lập toàn bộ kết quả bằng script kiểm toán tự động để đảm bảo không có sai sót tính toán hay gian lận số liệu trước khi viết báo cáo cuối kỳ.

---

## 2. Thiết kế 3 ma trận thực nghiệm cốt lõi

### Ma trận 1: Ablation Study nội bộ (Trả lời trực tiếp `RQ1`, `RQ2`, `RQ3`)
Chạy chuỗi biến thể cộng dồn từng thành phần một (chỉ thay đổi 1 khối tại mỗi nấc) để chứng minh rõ ràng *thành phần nào tạo ra cải thiện nào*:

| Mã mô hình | Thành phần kích hoạt | Khoảng trống kiểm chứng | Kỳ vọng quan sát được |
| --- | --- | --- | --- |
| **`M0`** | Bản tái lập gốc `tyag019` (`src/petri_cipher/core.py`) | Baseline chuẩn đối chiếu | Entropy cao nhưng vi sai cố định nonce FAIL (50% / 0,196%), KPA trùng nonce lộ 100%, trôi dương token, tốc độ ~15 KB/s |
| **`M0-Counter`** | Thay mạng Petri bằng bộ đếm đơn giản + SHA-256 (giữ cùng tầng mã hóa) | `G10` (tách bạch đóng góp Petri vs SHA-256) | Định lượng chính xác phần ngẫu nhiên đến từ SHA-256 và chi phí thực sự của mạng Petri |
| **`M1`** | Khóa 256-bit + HKDF + Mạng Petri thưa bảo toàn token + cập nhật tăng dần + trích xuất 32 byte/bước | `RQ1` (`G6, G8, G9, G11, G12`) | Tổng token không trôi, khóa giảm từ ~1 MB còn 32 B, đạt NIST tầng 2, tốc độ tăng $\ge 50\times$ (nhưng vẫn giữ phản hồi XOR 1 chiều nên vi sai & AEAD chưa đạt) |
| **`M2`** | `M1` + Hoán vị–Khuếch tán phi tuyến 2 chiều gắn ngữ cảnh + AEAD (SIV / Encrypt-then-MAC) | `RQ2` (`G1, G2, G3, G4`) | Vi sai cố định nonce PASS $\ge 95\%$ ở mọi vị trí (kể cả byte cuối), KPA/CPA trùng nonce lộ 0%, chống giả mạo 100% |
| **`M3` *(Full)*** | `M2` + Khuếch tán liên kênh RGB & tối ưu bền vững trên ảnh biên | `RQ3` (`G14, G15, G20`) | Triệt tiêu cả tương quan nội kênh (H/V/D) và liên kênh (R–G, G–B, R–B) $< 0{,}01$; vượt qua toàn bộ ảnh biên cực đoan và kiểm tra săn phản ví dụ |

### Ma trận 2: So sánh đa mô hình (External Baselines — Trả lời `RQ4` / `G22, G23`)
Chạy trực tiếp trên **cùng phần cứng, cùng Python, cùng tập dữ liệu và cùng bộ hàm metric**:
1. **Mô hình trong paper gốc:** `M0` (`tyag019` tái lập).
2. **Mô hình đề xuất hoàn chỉnh:** `M3` (`Petri-AEAD-RGB`).
3. **3 Chuẩn mật mã công nghiệp (Industry Gold Baselines):**
   - `AES-256-CTR` (mật mã dòng chuẩn không xác thực — so trực tiếp với cơ chế dòng khóa).
   - `AES-256-GCM` (chuẩn AEAD NIST SP 800-38D — so trực tiếp bảo mật, toàn vẹn, overhead và tốc độ).
   - `ChaCha20-Poly1305` (chuẩn AEAD RFC 8439 dùng ARX không cần AES-NI — đối chứng phần mềm công bằng nhất).
4. **1–2 Hệ mã hóa ảnh học thuật khác (Academic Image Cipher Baselines):**
   - Tái lập trung thực 1–2 sơ đồ đại diện trong nhóm mã hóa ảnh hỗn loạn (ví dụ: *Arnold Cat Map / Logistic-Tent 2D + khuếch tán 2 chiều*) để so sánh công bằng trên cùng máy thay vì chỉ chép lại con số cũ từ bảng của bài báo khác.

### Ma trận 3: Đánh giá đa tập dữ liệu (Multi-Dataset Generalization)
Chạy toàn bộ các mô hình ở Ma trận 1 & Ma trận 2 trên đủ 4 nhóm tập `Test` đã tách ở Bước 4:
- **Tập `T1` — Bộ ảnh gốc `tyag019` (Grayscale):** `Clock`, `Peppers`, `Mountain`, `France`, `Male` (+ 3 cặp CPA `Bridge`, `Mandrill`, `Airport`) — cho phép đối chiếu trực tiếp với bài báo gốc.
- **Tập `T2` — Bộ ảnh màu RGB:** `USC-SIPI Color` + `Kodak Lossless True Color` (bao gồm cả ảnh không vuông 768×512).
- **Tập `T3` — Bộ ảnh xám hiện đại mở rộng:** Mẫu phân tầng theo 3 mức Entropy (thấp/TB/cao) từ `BOSSbase 1.01` (hoặc tương đương).
- **Tập `T4` — Bộ ảnh biên cực đoan:** `all_zero`, `all_255`, `single_impulse`, `checkerboard` (cả bản xám và bản RGB).

---

## 3. Quy trình thực thi chi tiết theo thứ tự (Step-by-step Runbook)

### Giai đoạn 7.1: Chạy kiểm thử toàn vẹn & bảo mật (Security & Integrity Suite)
1. **Lossless Roundtrip:** Mã hóa & giải mã 100% cặp `(mô hình × ảnh)` trên `T1–T4`, kiểm tra `byte_exact == True`, `MSE == 0`, `SSIM == 1`.
2. **Thống kê & Ngẫu nhiên:** Tính Global Entropy, $(30, 1936)$-LSE, $\chi^2$ histogram, tương quan nội kênh (H/V/D) và liên kênh (R–G, G–B, R–B).
3. **Vi sai cố định khóa & cố định nonce:** Chạy 100 phép thử lật 1 bit (gồm đầu, giữa, cuối và 97 vị trí ngẫu nhiên từ `master_seed`) cho từng mô hình trên ảnh đại diện của mỗi tập; kiểm định Wu et al. (2011) ở $\alpha = 0{,}05$ và tính BER.
4. **Săn phản ví dụ hộp trắng (Counterexample Audit):** Chạy phép thử đối kháng chuyên biệt lật 1 bit tại byte cuối cùng của từng kênh R, G, B trên cả ảnh tự nhiên lẫn `all_zero` để khẳng định `M3` không còn điểm mù khuếch tán nào.
5. **Tấn công thực chiến (Attack Suite):**
   - *KPA/CPA ép trùng nonce:* Khôi phục keystream từ 1 cặp $(P_1, C_1)$ hoặc 1 ảnh `all_zero` rồi thử giải mã $C_2$ — đo tỷ lệ pixel khôi phục đúng, PSNR, SSIM.
   - *Giả mạo chủ động (Tampering):* 1.000 mẫu sửa đổi bản mã (lật 1 bit ngẫu nhiên, sửa đoạn tổng XOR = 0, cắt góc/tâm/ngẫu nhiên, thêm nhiễu muối tiêu 1%–25%) — ghi nhận `Tamper Rejection Rate` cho các mô hình AEAD và ghi nhận định lượng khả năng đọc nhầm/lệch pixel ở các mô hình không AEAD (`M0`, `M1`, `AES-CTR`).
   - *Độ nhạy khóa định lượng:* $\ge 30$ khóa lệch 1 bit ngẫu nhiên trên mỗi mô hình, báo cáo mean $\pm$ SD của NPCR, UACI, BER, PSNR, SSIM.

### Giai đoạn 7.2: Kiểm định NIST SP 800-22 Rev. 1a Tầng 2 (Chạy trên Colab Pro+ Linux)
1. Sinh $m = 100$ chuỗi độc lập $\times 1.000.000$ bit ($12{,}5$ MB mỗi mô hình) từ khóa/nonce riêng biệt cho từng bộ sinh dòng khóa (`M0`, `M0-Counter`, `M1/M3`, `AES-256-CTR`, `ChaCha20`), đồng thời lưu riêng một bộ dữ liệu **marking Petri thô trước khi qua SHA-256** để kiểm chứng `G10`.
2. Biên dịch tệp thực thi C gốc `assess` của NIST STS 2.1.2 ngay trên Linux Colab từ `third_party/nist_sts/sts-2_1_2.zip` bằng `gcc` (không sửa mã nguồn thống kê C) và chạy kiểm định toàn bộ chuỗi.
3. Tổng hợp đủ **188 phép thử con**, báo cáo cả hai tiêu chí tầng 2: **Tỷ lệ chuỗi đạt (Proportion)** và **Độ đồng đều phân phối P-value (Uniformity $P_T$)**.

### Giai đoạn 7.3: Benchmark hiệu năng & Độ ổn định (Timing & Stability Suite trên cùng 1 phiên Colab Pro+)
1. Chọn runtime **High-RAM CPU** (hoặc GPU/CPU cố định) trên Colab Pro+, thiết lập môi trường đơn luồng (`OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`) và ghi `lscpu`, RAM, Python version vào cell log đầu tiên.
2. Chạy **1 lượt warm-up + 30 vòng đo luân phiên thứ tự** (`rotated-order`) trên nhiều kích thước ảnh (256×256, 512×512, 1024×1024, RGB 512×512, RGB 768×512) cho mọi mô hình **trong cùng một phiên runtime**.
3. Ghi nhận đầy đủ cho từng ô `(mô hình × kích thước)`:
   - Thời gian mã hóa & giải mã: `median`, `mean`, `SD`, `95% CI`, `min/max`.
   - Thông lượng (`MB/s`) và hệ số tăng tốc `Speedup` so với `M0`.
   - Số lần gọi hàm băm/pixel, RAM đỉnh (`MB`), kích thước khóa (`bytes`), overhead bản mã (`bytes`).
4. **Đánh giá độ ổn định (Stability Analysis):**
   - Kiểm tra độ biến thiên (CV / SD) của các chỉ số bảo mật (Entropy, Correlation, NPCR, UACI, LSE) qua toàn bộ ảnh trong từng tập `T1–T4` và qua $\ge 30$ khóa khác nhau.
   - Vẽ biểu đồ hộp (**boxplot / violin plot**) để chứng minh mô hình đề xuất ổn định, không phụ thuộc vào vài ảnh hay vài khóa đặc biệt.

### Giai đoạn 7.4: Kiểm toán độc lập & Đóng gói bảng biểu báo cáo (Các cell cuối của `notebooks/05_final_benchmark_and_verification.ipynb`)
1. Xây dựng cụm cell kiểm chứng độc lập ngay ở cuối notebook (đọc trực tiếp từ các file raw đã lưu trên Google Drive: `ciphertext.bin`, `key.bin`, `nonce.bin`, NIST raw output, timing CSV):
   - Khẳng định hash của `configs/frozen_protocol.json`, code cells và bộ dữ liệu đầu vào khớp 100% với bản đóng băng `protocol-frozen-v1`.
   - Tái tính lại mọi bảng số liệu và khẳng định `0 mismatches`.
2. Xuất tự động bộ bảng & hình ảnh chất lượng cao ngay trong notebook và lưu vào `results/final_benchmark/figures/` + `results/final_benchmark/report.md`:
   - Bảng 1: Ablation Study (`M0 → M0-Counter → M1 → M2 → M3`) trên đủ 4 trụ cột.
   - Bảng 2: So sánh đa mô hình (`M0`, `M3`, `AES-256-CTR/GCM`, `ChaCha20-Poly1305`, hệ mã ảnh học thuật) trên đa tập dữ liệu (`T1–T4`).
   - Bảng 3: Kiểm định NIST SP 800-22 tầng 2 (Proportion & Uniformity trên 188 subtest).
   - Bảng 4: Động lực học Petri net (`M0` vs `M1/M3`: tổng token, $|T_{\text{enabled}}|$, halt count, entropy seed).
   - Biểu đồ: đường quỹ đạo tổng token (trôi dương vs bảo toàn), boxplot NPCR/UACI cố định nonce, biểu đồ thông lượng MB/s & Speedup theo kích thước ảnh, heatmap tương quan nội/liên kênh RGB.

---

## 4. Đầu ra bắt buộc của Bước 7 (Deliverables)

1. Notebook thực nghiệm & kiểm chứng hoàn chỉnh đầy đủ output: `notebooks/05_final_benchmark_and_verification.ipynb` (chạy trên Colab Pro+, tải về lưu vào repo local).
2. Thư mục kết quả raw đầy đủ trên Google Drive / `results/final_benchmark/runs/<timestamp>/` (chứa toàn bộ CSV, JSON, NIST raw, khóa/nonce thí nghiệm, thông số phần cứng Colab).
3. Báo cáo kiểm chứng độc lập `results/final_benchmark/verification.json` (`status: passed`, `0 errors`).
4. Báo cáo tổng hợp `results/final_benchmark/report.md` kèm toàn bộ bảng số liệu và biểu đồ chuẩn sẵn sàng đưa vào luận văn/báo cáo cuối kỳ.
5. Commit Git lưu kết quả hoàn chỉnh và gắn tag kết quả (ví dụ `final-benchmark-v1`).

---

## 5. Checklist hoàn thành Bước 7

- [ ] Toàn bộ thí nghiệm chạy đúng 1 lần theo `configs/frozen_protocol.json` trong `notebooks/05_final_benchmark_and_verification.ipynb` (không sửa tham số, không đổi seed lấy số đẹp).
- [ ] Đủ cả 3 ma trận: **Ablation (`M0 → M3`)**, **External Baselines (`AES`, `ChaCha20`, hệ mã ảnh khác)**, và **Đa tập dữ liệu (`T1–T4`)**.
- [ ] Có đối chứng `M0-Counter` và kiểm tra marking thô để tách bạch đóng góp của Petri net với SHA-256 (`G10`).
- [ ] Hoàn thành NIST SP 800-22 **tầng 2** ($m \ge 100$ chuỗi $\times 10^6$ bit) trên Linux Colab bằng mã C gốc của NIST cho mọi bộ sinh khóa, giữ nguyên mọi kết quả pass/fail.
- [ ] Hoàn thành kiểm thử săn phản ví dụ (byte cuối, kênh cuối R/G/B, ảnh `all_zero`) và xác nhận không có lỗi bỏ sót.
- [ ] Báo cáo tốc độ có `median`, `mean ± SD`, `95% CI` qua $\ge 30$ vòng đo luân phiên trong **cùng 1 phiên runtime Colab**, phân tách trung thực Python thuần với C/AES-NI.
- [ ] Cell kiểm chứng độc lập đạt `0 mismatches`; toàn bộ số liệu trong báo cáo khớp 100% với artifact lưu trữ và bản `.ipynb` đã được tải về đồng bộ local.
