# Bước 6: Thiết Lập, Chọn & Đóng Băng Cấu Hình / Ngưỡng Vận Hành (Chống Tối Ưu Ngầm Trên Tập Test)

> **Yêu cầu từ bài giảng của thầy:** Khóa ngưỡng chuẩn vận hành — chọn ngưỡng $\tau^*$ chỉ trên tập `valid` của chính mô hình (không phụ thuộc `test`), đóng băng $\tau^*$ cố định trong suốt quá trình đánh giá `test` (mô phỏng triển khai thực tế, tránh tối ưu ngầm trên `test`), và mỗi mô hình có cấu hình/ngưỡng chuẩn riêng được khóa trước khi vào `test` để so sánh khách quan, minh bạch.

## Skill & Công cụ phù hợp cho Bước 6

| Skill / Công cụ | Phạm vi | Cách áp dụng tại Bước 6 |
| --- | --- | --- |
| **`verification-before-completion`** *(Trọng tâm)* | Hệ thống | Đóng vai cổng kiểm duyệt bắt buộc trước khi sang Bước 7: xác nhận 100% self-test PASS, không rò rỉ dữ liệu từ `Frozen Test Set`, đã lưu đầy đủ `configs/frozen_protocol.json`, SHA-256 code cells và tag `protocol-frozen-v1`. |
| **`colab-mcp`** | MCP | Chạy pha hiệu chỉnh `Dev / Calibration` trên Colab Pro+ trong `notebooks/04_models_metrics_and_dev_calibration.ipynb`, chốt cấu hình và ghi thông số phần cứng runtime. |
| **`statistical-analysis`** | Nội bộ (`.agents/skills/`) | Thẩm định độ lớn mẫu ($m = 100$ chuỗi NIST, $100$ phép thử vi sai, $N = 30$ lượt timing) và toàn bộ mức ý nghĩa $\alpha$ đã khóa trước khi vào `Test`. |
| **`systematic-debugging`** *(khi phát sinh lỗi)* | Hệ thống | Truy vết tận gốc nguyên nhân nếu có bất kỳ cell self-test hay sai số giải mã nào lỗi trong pha `Dev` trước khi đóng băng. |

---

## 1. Tại sao bước này mang tính quyết định cho điểm số & tính khoa học?

Trong nghiên cứu mật mã ảnh, dạng "gian lận ngầm trên tập test" (tương đương tối ưu ngưỡng $\tau^*$ trực tiếp trên `test` trong AI/ML) thường xảy ra dưới 4 hình thức tinh vi:
1. Chạy thử nhiều `seed` hoặc `nonce` trên tập ảnh báo cáo rồi chỉ chọn lần chạy nào đạt NIST / Entropy cao nhất để ghi vào bảng (*seed cherry-picking*).
2. Tinh chỉnh số vòng trộn, bậc thưa Petri net hay công thức khuếch tán sau khi nhìn thấy 1 ảnh trong tập `Test` bị điểm kém.
3. Thay đổi mức ý nghĩa kiểm định ($\alpha = 0{,}01$ vs $0{,}05$) hoặc công thức tính SSIM/UACI sau khi có kết quả để làm đẹp con số.
4. Ép mô hình đối thủ dùng cấu hình bất lợi còn mô hình của mình dùng cấu hình được tinh chỉnh riêng theo từng ảnh.

**Giải pháp chuẩn mực:** Áp dụng quy trình **3 Pha Khóa Cấu Hình Vận Hành (Operational Profile Freezing & Pre-registration)** — tương đương chính xác nguyên tắc *"chọn $\tau^*$ trên `valid` → đóng băng khi vào `test`"* của thầy!

---

## 2. Quy trình thực hiện 3 pha chi tiết

### Pha A: Chọn cấu hình & ngưỡng vận hành trên tập `Dev / Calibration` (tương đương chọn $\tau^*$ trên `valid`)
*Nguyên tắc tuyệt đối: Trong suốt Pha A, **CẤM mở hoặc chạy bất kỳ phép đo nào trên `Frozen Test Set` (`T1–T4`)**.*

1. **Xác định cấu hình vận hành riêng tối ưu cho từng mô hình trên `Dev Set`:**
   - **Với `M0` (`tyag019` gốc):** Giữ nguyên cấu hình công khai `declared-v1` của bản tái lập (`nonce_bytes=16`, `mixing_steps=256`, `warmup_steps=1024`, `seed=20261025`).
   - **Với `M1, M2, M3` (các biến thể đề xuất):** Dùng `Dev Set` (4–6 ảnh độc lập đã tách ở Bước 4) để khảo sát chọn một bộ tham số cố định duy nhất:
     - Bậc thưa $d$ của mạng Petri bảo toàn token (ví dụ so sánh $d \in \{4, 8, 16\}$ về tốc độ và độ dao động $|T_{\text{enabled}}|$).
     - Số bước `warmup_steps` tối thiểu để marking rời khỏi trạng thái khởi tạo.
     - Số vòng khuếch tán 2 chiều ($r \in \{1, 2\}$) để đạt trọn vẹn hiệu ứng tuyết lở trên cả ảnh biên `all-zero` của `Dev Set` với chi phí thấp nhất.
     - Kích thước khối trích xuất đầu ra băm (32 byte cho SHA-256 hoặc 64 byte cho SHAKE256).
   - **Với External Baselines (`AES-256-CTR`, `AES-256-GCM`, `ChaCha20-Poly1305`, thuật toán mã hóa ảnh học thuật khác):** Chốt rõ phiên bản thư viện chuẩn (ví dụ `cryptography` / OpenSSL chuẩn cho AES/ChaCha20), độ dài khóa 256-bit, độ dài nonce chuẩn (12 byte cho GCM/ChaCha20-Poly1305, 16 byte cho CTR), và tham số chuẩn công bố của tác giả đối với thuật toán mã hóa ảnh học thuật.
2. **Chốt cứng toàn bộ ngưỡng quyết định thống kê (Statistical Decision Thresholds — $\tau^*$):**
   - Khóa trước mọi mức ý nghĩa kiểm định, **không thay đổi sau khi chạy `Test`**:
     - NIST SP 800-22 tầng 2: $\alpha = 0{,}01$, $m = 100$ chuỗi $\times 1.000.000$ bit, ngưỡng Uniformity $P_T \ge 0{,}0001$, khoảng Proportion chuẩn NIST $p \pm 3\sqrt{\frac{p(1-p)}{m}}$ với $p = 0{,}99$.
     - Kiểm định vi sai NPCR/UACI (Wu et al., 2011): $\alpha = 0{,}05$ trên 100 phép thử cố định khóa & nonce (tỷ lệ đạt tối thiểu $\ge 95\%$).
     - Kiểm định $\chi^2$ histogram: $\alpha = 0{,}05 \implies \chi^2 < 293{,}2478$ ($\text{df}=255$).
     - Local Shannon Entropy: $k = 30, T_B = 1936, \alpha = 0{,}05$.
     - Ngưỡng tương quan nội/liên kênh: $|r| < 0{,}01$.
     - Ngưỡng xác thực AEAD: `Tamper Rejection Rate = 100%` (1.000/1.000 phép giả mạo bị từ chối).
     - Ngưỡng chống KPA/CPA trùng nonce: tỷ lệ pixel khôi phục đúng $= 0\%$, $\text{PSNR} < 10$ dB.
3. **Chốt cứng bộ hạt giống (Seeds) cho toàn bộ thực nghiệm Test:**
   - Sinh 1 danh sách seed cố định trước khi chạy (ví dụ `master_seed = 20261207`, dẫn xuất tất cả khóa, vị trí bit vi sai và danh sách mẫu phá hoại từ `master_seed` theo quy tắc tất định).

### Pha B: Đóng băng cấu hình trước khi vào `Test` (Pre-registration Freeze trên Colab Pro+)
Thực hiện đúng 4 thao tác khóa cứng sau **trước khi bấm chạy Bước 7**:
1. Ghi toàn bộ tham số của mọi mô hình, mọi ngưỡng $\tau^*$, danh sách ảnh `Test`, cấu hình đo thời gian (`single-thread`, số lượt warm-up, số lượt đo lặp `N = 30`), và `master_seed` vào duy nhất 1 file cấu hình chuẩn lưu trên Drive + đồng bộ về local: **`configs/frozen_protocol.json`**.
2. Chạy toàn bộ **cell self-test (`assert`)** cho tất cả mô hình (`M0`, `M0-Counter`, `M1`, `M2`, `M3`, baselines) và bộ hàm metric trên dữ liệu tổng hợp / `Dev Set` ngay trong `notebooks/04_models_metrics_and_dev_calibration.ipynb` — xác nhận 100% PASS.
3. Tính và lưu **SHA-256 của `configs/frozen_protocol.json`** cùng **SHA-256 toàn bộ code cells** của notebook cài đặt mô hình vào manifest đóng băng (`frozen_manifest.json`).
4. Tải bản `.ipynb` + `configs/frozen_protocol.json` về repo cục bộ, tạo commit Git đăng ký trước (`Preregister frozen protocol and notebook models before Test evaluation`) kèm gắn tag `protocol-frozen-v1`.

### Pha C: Quy tắc đánh giá công bằng trên tập `Test` (Frozen Execution Rules)
Khi bước sang Bước 7 (chạy trên `Frozen Test Set`), tuân thủ nghiêm ngặt 5 quy tắc sau:
1. **Giữ nguyên cấu hình đã khóa:** Không chỉnh bất kỳ siêu tham số, ngưỡng hay seed nào cho mọi ảnh trong `T1, T2, T3, T4`.
2. **Đo thời gian công bằng trên cùng 1 phiên runtime Colab Pro+:**
   - Khóa `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`.
   - Chạy toàn bộ các mô hình đối sánh trong **cùng một phiên Colab (cùng 1 CPU/RAM instance)**; lưu kết quả `lscpu`, `/proc/meminfo`, phiên bản Python & `cryptography` vào metadata đầu phiên.
   - Dùng **thứ tự luân phiên (rotated-order rounds)** giữa các mô hình qua 30 vòng đo (sau 1 lượt warm-up) để tránh sai lệch do tải máy ảo thay đổi theo thời gian.
3. **Phân biệt rõ cài đặt Python thuần vs C/Cython/AES-NI:** Khi so sánh với `AES-256-GCM` / `ChaCha20-Poly1305` (vốn dùng nhân C + tập lệnh phần cứng AES-NI), báo cáo song song và giải thích trung thực khoảng cách bản chất giữa mã Python thuần và thư viện C tăng tốc phần cứng (có thể đo thêm 1 bản tham chiếu Python thuần hoặc Numba/C nếu muốn tách riêng yếu tố ngôn ngữ khỏi yếu tố thuật toán).
4. **Cấm tuyệt đối chọn lọc kết quả:** Mọi phép thử không đạt ngưỡng (nếu có) đều được giữ nguyên trong CSV/JSON và báo cáo rõ ràng.
5. **Nếu phát hiện bug thật trong lúc chạy `Test`:** Không sửa lén và ghi đè kết quả cũ; phải tạo phiên bản giao thức mới (`protocol-frozen-v2`), ghi rõ lý do sửa trong `changelog.md`, và chạy lại toàn bộ ma trận `Test` vào thư mục kết quả mới hoàn toàn tách biệt.

---

## 3. Cấu trúc mẫu của file `configs/frozen_protocol.json`

```json
{
  "protocol_version": "frozen-v1",
  "frozen_before_test": true,
  "master_seed": 20261207,
  "hardware_env": {
    "single_thread_env": ["OPENBLAS_NUM_THREADS=1", "OMP_NUM_THREADS=1", "MKL_NUM_THREADS=1"]
  },
  "models": {
    "M0_tyag019": { "profile": "declared-v1", "nonce_bytes": 16, "mixing_steps": 256, "warmup_steps": 1024 },
    "M0_counter": { "nonce_bytes": 16, "hash": "sha256", "bytes_per_hash": 32 },
    "M1_sparse_petri": { "key_bytes": 32, "nonce_bytes": 16, "degree_d": 8, "warmup_steps": 64, "bytes_per_hash": 32 },
    "M2_petri_aead": { "inherits": "M1_sparse_petri", "diffusion_rounds": 2, "aead_mode": "SIV-HMAC-SHA256" },
    "M3_petri_aead_rgb": { "inherits": "M2_petri_aead", "cross_channel": true },
    "B1_aes_256_ctr": { "library": "cryptography", "key_bytes": 32, "nonce_bytes": 16 },
    "B2_aes_256_gcm": { "library": "cryptography", "key_bytes": 32, "nonce_bytes": 12 },
    "B3_chacha20_poly1305": { "library": "cryptography", "key_bytes": 32, "nonce_bytes": 12 }
  },
  "thresholds": {
    "nist_alpha": 0.01,
    "nist_sequences": 100,
    "nist_bits_per_sequence": 1000000,
    "wu_differential_alpha": 0.05,
    "differential_trials": 100,
    "chi_square_alpha": 0.05,
    "chi_square_critical": 293.2478,
    "lse_k": 30,
    "lse_tb": 1936,
    "max_abs_correlation": 0.01,
    "key_sensitivity_trials": 30,
    "tamper_trials": 1000,
    "timing_warmup_runs": 1,
    "timing_repeats": 30
  }
}
```

---

## 4. Đầu ra bắt buộc của Bước 6 (Deliverables)

1. Notebook hiệu chỉnh & đóng băng hoàn chỉnh có đầy đủ output: `notebooks/04_models_metrics_and_dev_calibration.ipynb` (ghi rõ bảng kết quả trên `Dev Set` và lý do chọn từng tham số).
2. File cấu hình đóng băng `configs/frozen_protocol.json` và `frozen_manifest.json` (chứa SHA-256 cấu hình + SHA-256 toàn bộ code cells).
3. Commit Git preregistration + tag `protocol-frozen-v1` (trước khi chạy `notebooks/05_final_benchmark_and_verification.ipynb`).

---

## 5. Checklist hoàn thành Bước 6

- [ ] Toàn bộ quá trình chọn tham số chỉ chạy trên `Dev Set`, tuyệt đối chưa đụng tới `Frozen Test Set`.
- [ ] Mỗi mô hình (bài gốc, ablation, đề xuất, baselines) đều có cấu hình chuẩn riêng được khai báo tường minh trong `configs/frozen_protocol.json`.
- [ ] Toàn bộ ngưỡng kiểm định thống kê ($\alpha$, số lần lặp, số chuỗi NIST) và `master_seed` đã chốt cố định.
- [ ] Toàn bộ cell self-test (`assert`) của tất cả mô hình và bộ metric đều PASS 100% trên Colab trước khi đóng băng.
- [ ] Đã lưu bản notebook + `frozen_protocol.json` và commit + tag Git preregistration trước thời điểm chạy thực nghiệm Bước 7.
