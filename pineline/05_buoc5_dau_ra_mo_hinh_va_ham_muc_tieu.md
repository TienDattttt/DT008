# Bước 5: Đặc Tả Đầu Ra Mô Hình, Ràng Buộc Toàn Vẹn & Hệ Hàm Mục Tiêu (Tương Đương Hàm Mất Mát)

> **Yêu cầu từ bài giảng của thầy:** Xác định rõ đầu ra của mô hình và hàm mất mát (hàm mục tiêu đánh giá chất lượng mô hình).

## Skill & Công cụ phù hợp cho Bước 5

| Skill / Công cụ | Phạm vi | Cách áp dụng tại Bước 5 |
| --- | --- | --- |
| **`statistical-analysis`** *(Trọng tâm)* | Nội bộ (`.agents/skills/`) | Kiểm tra chính xác công thức, bậc tự do và giả định cho toàn bộ kiểm định thống kê ($\chi^2$ histogram, $(30, 1936)$-LSE, biên chấp nhận Wu et al. 2011, NIST SP 800-22 tầng 2 Proportion + Uniformity trên 188 subtest, 95% CI cho timing). |
| **`security-audit`** | Hệ thống | Đánh giá đặc tả gói tin AEAD (`Header \|\| Nonce \|\| Ciphertext \|\| Tag`), phạm vi bảo vệ Associated Data và bộ kịch bản tấn công KPA/CPA, giả mạo 1.000 mẫu + săn phản ví dụ. |
| **`colab-mcp`** | MCP | Cài đặt bộ hàm metric dùng chung, cell `assert` self-test và biên dịch công cụ `assess` NIST STS 2.1.2 Linux bằng `gcc` trong `notebooks/04_models_metrics_and_dev_calibration.ipynb`. |

---

## 1. Giải thích phương pháp luận cần viết rõ trong báo cáo

Trong bài toán AI/Học máy, mô hình học trọng số bằng cách cực tiểu hóa **hàm mất mát (Loss Function)** như Cross-Entropy hay MSE. Ngược lại, hệ mã hóa ảnh Petri Net (`tyag019` và các mô hình đề xuất) là **biến đổi mật mã xác định thuận nghịch hoàn toàn**, không huấn luyện bằng lan truyền ngược.

Do đó, thay cho hàm mất mát huấn luyện, nghiên cứu định nghĩa tường minh:
1. **Đặc tả cấu trúc gói bản mã đầu ra** (định dạng byte, overhead, cơ chế xác thực).
2. **Hai ràng buộc cứng bắt buộc (Hard Constraints)** — vi phạm bất kỳ ràng buộc nào coi như mô hình thất bại ngay lập tức.
3. **Hệ hàm mục tiêu định lượng 4 trụ cột (Multi-Objective Cryptographic Evaluation Criteria)** để đánh giá khách quan mọi mô hình trên cùng thước đo.

---

## 2. Đặc tả đầu ra mô hình (Cipher Output Specification)

Mọi biến thể mô hình mới (`M2`, `M3`) phải chuẩn hóa đầu ra dưới dạng gói bản mã tự mô tả, có xác thực toàn vẹn (AEAD):

```text
+---------------+------------------+---------------------------+----------------------+
| Header (AD)   | Nonce (16–24 B)  | Ciphertext Payload (L B)  | Auth Tag / MAC (32 B)|
+---------------+------------------+---------------------------+----------------------+
```

- **`Header (Associated Data — AD)`:** Chứa phiên bản giao thức, mã biến thể, kích thước ảnh $(H, W, C)$ — được truyền công khai nhưng **được bảo vệ toàn vẹn bởi MAC** (không ai sửa được kích thước ảnh hay chuyển đổi chéo biến thể).
- **`Nonce`:** Độ dài cố định 16 byte (128 bit) hoặc 24 byte (192 bit), sinh ngẫu nhiên chuẩn mật mã (`secrets.token_bytes`) cho mỗi phiên.
- **`Ciphertext Payload`:** Đúng bằng số byte ảnh gốc ($L = H \times W$ cho ảnh xám; $L = H \times W \times 3$ cho ảnh RGB).
- **`Auth Tag (MAC)`:** 32 byte (`HMAC-SHA256` hoặc `Poly1305` 16 byte đối với ChaCha20) phủ trọn `(AD || Nonce || Payload)` (hoặc `SIV Tag` đối với thiết kế chống tái sử dụng nonce).
- **Ghi nhận minh bạch Overhead:** Báo cáo rõ chi phí lưu trữ/truyền tải tăng thêm theo byte (ví dụ +56 byte cố định trên mỗi ảnh — chiếm $< 0{,}09\%$ trên ảnh 256×256 và $< 0{,}006\%$ trên ảnh 1024×1024).

---

## 3. Hai ràng buộc cứng (Hard Constraints — Không chấp nhận đánh đổi)

| Ràng buộc | Công thức / Điều kiện kiểm tra | Ngưỡng bắt buộc |
| --- | --- | --- |
| **1. Giải mã không mất mát tuyệt đối (Exact Lossless Decryption)** | Với mọi ảnh $P$, khóa $K$, nonce $N$: $P' = \text{Dec}(K, \text{Enc}(K, N, P))$ | $P' = P$ từng byte (`byte_exact = True`), $\text{MSE}(P, P') = 0$, $\text{PSNR} = \infty$, $\text{SSIM}(P, P') = 1{,}0$ |
| **2. Từ chối giả mạo tuyệt đối (AEAD Integrity — cho `M2`, `M3`, `AES-GCM`, `ChaCha20-Poly1305`)** | Khi sửa bất kỳ 1 bit nào trong `AD`, `Nonce`, `Ciphertext` hoặc `Tag` | Hàm `Dec` **bắt buộc ném ngoại lệ xác thực** và không trả ra mảng ảnh giải mã (`Tamper Rejection Rate = 100%` trên 1.000 mẫu phá hoại) |

---

## 4. Hệ hàm mục tiêu định lượng 4 trụ cột (Cài thống nhất trong các cell hàm dùng chung của Notebook)

### Trụ cột 1: Thống kê bản mã & Kiểm định tính ngẫu nhiên chuẩn (tương đương "Hiệu chuẩn xác suất")

| Chỉ số | Công thức / Chuẩn áp dụng | Giá trị mục tiêu lý tưởng / Ngưỡng đạt |
| --- | --- | --- |
| **Global Shannon Entropy** | $H(C) = -\sum_{i=0}^{255} p(i)\log_2 p(i)$ | Tiến sát $8{,}0$ bit/pixel (tính riêng từng kênh R, G, B và gộp) |
| **$(k, T_B)$-Local Shannon Entropy (LSE)** | Theo Wu et al. (2013): chọn ngẫu nhiên $k = 30$ khối không chồng lấp kích thước $T_B = 1936$ pixel, lấy trung bình entropy | Nằm trong khoảng chấp nhận chuẩn $[7{,}9019013;\; 7{,}9030373]$ ở $\alpha = 0{,}05$ (hoặc mức $\alpha = 0{,}01$ công bố trước) |
| **Kiểm định $\chi^2$ Histogram** | $\chi^2 = \sum_{i=0}^{255} \frac{(O_i - E)^2}{E},\; E = \frac{L}{256}$ | $\chi^2 < 293{,}2478$ ($\text{df} = 255, \alpha = 0{,}05$) |
| **Tương quan nội kênh (H, V, D)** | Hệ số Pearson trên **toàn bộ cặp pixel kề nhau** (ngang, dọc, chéo) | $|r_H|, |r_V|, |r_D| \to 0$ (mục tiêu $< 0{,}01$) |
| **Tương quan liên kênh (RGB)** | Hệ số Pearson giữa cùng tọa độ pixel ở các cặp $(R, G), (G, B), (R, B)$ | $|r_{RG}|, |r_{GB}|, |r_{RB}| < 0{,}01$ |
| **NIST SP 800-22 Rev. 1a (Tầng 2)** | Chạy NIST STS 2.1.2 mã C gốc trên $m \ge 100$ chuỗi $\times 1.000.000$ bit, $\alpha = 0{,}01$, báo cáo đủ **188 subtest** | Đạt cả 2 tiêu chí tầng 2: (a) **Proportion** nằm trong khoảng tin cậy chuẩn; (b) **Uniformity** $P_T \ge 0{,}0001$ |

### Trụ cột 2: Khuếch tán vi sai, Độ nhạy khóa & Sức chống chịu tấn công

| Chỉ số | Giao thức đo bắt buộc | Tiêu chí đạt |
| --- | --- | --- |
| **NPCR & UACI cố định khóa, cố định nonce** | 100 phép thử lật 1 bit bản rõ tại vị trí ngẫu nhiên **và bắt buộc bao gồm 3 vị trí biên** (pixel đầu `0`, giữa `L//2`, cuối `L-1`; với RGB thử trên từng kênh R, G, B) | Đạt kiểm định giả thuyết Wu et al. (2011) ($\alpha = 0{,}05$) trên $\ge 95\%$ phép thử: $\text{NPCR} \ge N^*_{\alpha}$ và $\text{UACI} \in [U^{*-}_\alpha, U^{*+}_\alpha]$ quanh $33{,}4635\%$ |
| **Bit Error Rate (BER) vi sai** | Tỷ lệ bit khác nhau giữa hai bản mã vi sai $C_1, C_2$ | $50\% \pm 1\%$ (hiệu ứng tuyết lở bit thực sự) |
| **Độ nhạy khóa định lượng (Key Sensitivity)** | Lật lần lượt 1 bit tại $\ge 30$ vị trí khác nhau của khóa 256-bit (hoặc các thành phần $I, O, M_0$ ở `M0`) | Giải mã bằng khóa lệch 1 bit cho ảnh nhiễu hoàn toàn (NPCR/UACI đạt chuẩn Wu et al., BER $\approx 50\%$, SSIM $\approx 0$, PSNR $< 10$ dB) |
| **Tấn công KPA / CPA ép trùng nonce** | Giả lập kẻ tấn công biết 1 cặp $(P_1, C_1)$ hoặc 1 ảnh `all-zero` với **cùng nonce** rồi tìm cách giải mã $C_2$ | `tyag019` gốc bị khôi phục **100%** ($\text{MSE} = 0$); mô hình cải tiến (`M2`/`M3`) khôi phục **0%** (PSNR $< 10$ dB, SSIM $\approx 0$) |
| **Săn phản ví dụ (Counterexample Audit — Giải trình hộp trắng)** | Thiết kế phép thử đối kháng đặc thù nhắm vào byte cuối, kênh cuối (R/G/B) và ảnh `all-zero` lệch 1 LSB | **Không tồn tại** cặp bản rõ lệch 1 bit nào để lại bất kỳ vùng/kênh nào có NPCR $= 0$ |

### Trụ cột 3: Động lực học nội tại của mạng Petri (chuyên biệt cho RQ1)

| Chỉ số | Mục đích đo | Kỳ vọng của mô hình cải tiến (`M1–M3`) |
| --- | --- | --- |
| **Quỹ đạo tổng số token $\sum_p M_p(t)$** | Kiểm chứng giải quyết `G6` (trôi dương token) qua $10^6$ bước | Hằng số tuyệt đối (bảo toàn token) hoặc dao động trong miền chặn hẹp, độ trôi $= 0$ |
| **Phân bố $|T_{\text{enabled}}(t)|$** | Kiểm chứng mạng Petri không bị bão hòa 256/256 | $1 \le |T_{\text{enabled}}(t)| < 256$ dao động thực chất; ghi nhận trung bình, min, max |
| **Tần suất kích hoạt `halt recovery`** | Kiểm chứng `G7` trên cả khóa chuẩn và khóa biên thưa token | Ghi nhận minh bạch tần suất thực tế; đảm bảo không rơi vào chu kỳ ngắn |
| **Entropy hạt giống & tách bạch Petri vs SHA-256** | Kiểm chứng `G8`, `G10` | Seed đủ 256 bit; đo và so sánh trực tiếp entropy/NIST của *marking thô trước băm* và đối chứng `M0-Counter` |

### Trụ cột 4: Hiệu năng hệ thống & Chi phí triển khai (chuyên biệt cho RQ1 & RQ4)

| Chỉ số | Cách đo chuẩn | Đơn vị báo cáo |
| --- | --- | --- |
| **Thời gian mã hóa / giải mã** | 1 lượt warm-up + $\ge 30$ lượt đo thật (không gồm I/O ổ đĩa & tính metric), khóa đơn luồng CPU | `ms` (trung vị, mean $\pm$ SD, 95% CI) |
| **Thông lượng (Throughput)** | $\text{Size (MB)} / \text{Time (s)}$ | `MB/s` và hệ số tăng tốc `Speedup (×)` so với `tyag019` (`M0`) |
| **Số lần gọi hàm băm / pixel** | Bộ đếm trực tiếp trong runtime | `calls/pixel` (từ `1.0` ở `M0` giảm xuống `1/32 = 0.03125`) |
| **Chi phí tài nguyên** | RAM đỉnh (`tracemalloc` / RSS), kích thước khóa bí mật, overhead bản mã | `MB` (RAM), `bytes` (khóa & overhead) |

---

## 5. Đầu ra bắt buộc của Bước 5 (Deliverables)

1. Tài liệu đặc tả định dạng gói bản mã AEAD và bảng hệ hàm mục tiêu 4 trụ cột.
2. Các cell cài đặt bộ hàm metric chuẩn hóa trong notebook `notebooks/04_models_metrics_and_dev_calibration.ipynb` (chạy trên Colab Pro+): `local_shannon_entropy()`, `chi_square_histogram()`, `wu_npcr_uaci_bounds()`, `bit_error_rate()`, `cross_channel_correlations()`, `nist_level2_summary()`, `tamper_rejection_suite()` — kèm cell biên dịch công cụ `assess` NIST STS 2.1.2 Linux bằng `gcc` trực tiếp từ `sts-2_1_2.zip`.
3. Các cell kiểm thử tự động (`assert` self-test) ngay trong notebook xác minh độ chính xác toán học của từng hàm metric trên dữ liệu tổng hợp biết trước đáp số (ảnh phẳng, ảnh ngẫu nhiên đều, 2 bản mã lệch đúng 1 bit).

---

## 6. Checklist hoàn thành Bước 5

- [ ] Đã giải thích rõ vì sao mật mã ảnh không dùng hàm mất mát ML mà dùng ràng buộc lossless + hệ hàm mục tiêu 4 trụ cột.
- [ ] Đã chốt đặc tả byte-level của gói bản mã đầu ra (`Header || Nonce || Ciphertext || Tag`) và overhead.
- [ ] Đã cài đặt và chạy PASS 100% cell self-test cho toàn bộ metric mở rộng ($\chi^2$, LSE, Wu et al. bounds, BER, liên kênh RGB, NIST tầng 2) trên Colab Pro+.
- [ ] Đảm bảo **mọi mô hình** (bài gốc, ablation, đề xuất, AES/ChaCha20) đều gọi **cùng một bộ hàm metric** duy nhất trong notebook.
