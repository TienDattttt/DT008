# Báo Cáo Bước 3: Mục Tiêu Nghiên Cứu, Kiến Trúc Mô Hình Đề Xuất (`Petri-AEAD`) & Khung Kiểm Chứng

**Đề tài:** Kiểm toán mật mã, giải phẫu động lực học mạng Petri và tái thiết kế kiến trúc mã hóa ảnh có xác thực (`Petri-AEAD`) cho Mahadeer et al. (2026) (*Journal of Cybersecurity*, `tyag019`, DOI: `10.1093/cybsec/tyag019`)  
**Cơ sở kế thừa:** [Báo cáo Bước 1 — Tổng hợp CSDL](01_tong_hop_csdl.md) và [Báo cáo Bước 2 — Khoảng trống nghiên cứu & Kiểm chứng pháp y](02_khoang_trong_nghien_cuu.md)  
**Đặc tả quy trình:** [03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md](../pineline/03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md)  
**Ngày hoàn thiện:** `2026-12-07`  
**Trạng thái triển khai:** Đặc tả thiết kế đóng băng trước lập trình *(chưa viết mã nguồn thực nghiệm cho tới khi chốt đặc tả và hoàn thành Bước 4–6)*.

---

## Phần 1: Kiểm chứng định hướng Bước 3 & Hiệu chỉnh từ bằng chứng pháp y Bước 2

Trước khi thiết kế mô hình, bản thảo định hướng trong [03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md](../pineline/03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md) được đối chiếu trực tiếp với toàn bộ bằng chứng định lượng thu được ở [Báo cáo Bước 2](02_khoang_trong_nghien_cuu.md) và yêu cầu thực nghiệm của [Bước 5–7](../pineline/07_buoc7_thuc_nghiem_ablation_va_so_sanh_baseline.md). Kết quả kiểm chứng khẳng định khung kiến trúc 3 tầng (`M1`, `M2`, `M3`), chuỗi Ablation 5 nấc và hệ 4 mục tiêu – 4 câu hỏi nghiên cứu **còn nguyên giá trị định hướng**, đồng thời phát hiện **5 điểm cần hiệu chỉnh kỹ thuật** để tránh lỗi thiết kế trước khi lập trình:

1. **Nâng cấp từ bảo toàn một chiều lên Mạng Petri Thưa Thuận Nghịch Có Dung Lượng (`RC-SPN`):** Bản nháp Bước 3 chỉ đặt điều kiện bảo toàn tổng token theo chuyển tiếp ($\sum_p I_{p,t} = \sum_p O_{t,p}$). Tuy nhiên, kết quả pháp y Bước 2 và kiểm chứng đại số cho thấy hai bẫy toán học nghiêm trọng:
   - *Bẫy 1 (Phân cực vị trí):* Nếu không đồng thời cân bằng bậc vào – ra theo từng vị trí ($\sum_t I_{p,t} = \sum_t O_{t,p} = d$), độ lệch dòng ròng vẫn làm `64–121/256` vị trí cạn về `0` token dù tổng token toàn mạng không đổi.
   - *Bẫy 2 (Hấp thụ tắc nghẽn của xích Markov không thuận nghịch):* Ngay cả khi cân bằng kép theo cả chuyển tiếp lẫn vị trí trên mạng có hướng thuần túy, mỗi chuyển tiếp chỉ bắn một chiều nên xích Markov trên không gian marking vẫn có trạng thái hấp thụ tắc nghẽn (`halt` đạt `14,9%–22,1%` trên `100.000` bước khi thử nghiệm độc lập không hồi quy, và vẫn chạm `halt` khi áp trần dung lượng có hướng).
   - *Khắc phục ở thiết kế cuối:* Ghép $T = 256$ chuyển tiếp thành **128 cặp thuận nghịch đối ngẫu** $(t_{2k}, t_{2k+1})$ kết hợp **dung lượng vị trí hữu hạn** $C_{\max} \in \{7, 11, 15, 31\}$ (theo chuẩn mạng Petri $K$-bounded của Murata 1989). Thiết kế này đạt đồng thời 4 tính chất chứng minh được bằng đại số: tổng token bất biến tuyệt đối (`drift = 0`), không tràn `uint8` ($0 \le M_p \le C_{\max}$), **bất khả tắc nghẽn tuyệt đối (`halts = 0` với mọi bước $s \ge 0$)** và cân bằng chi tiết Kolmogorov $\pi(M) \propto \lvert T_{\text{enabled}}(M) \rvert$ tự đẩy lùi phân cực vị trí.
2. **Xử lý trọn vẹn cả hai vị trí phép XOR của `tyag019`:** Kiểm toán Bước 2 phát hiện ngoài vòng lặp phản hồi cuối ($c_i = p_i \oplus k_i \oplus c_{i-1}$), `tyag019` còn mắc **4 lỗi tại phép XOR trộn Nonce khởi tạo** ($M_{\text{temp}}[0:N_{\text{size}}] = M_{\text{secret}}[0:N_{\text{size}}] \oplus N$, Algorithm 2 dòng 4): đối xứng khóa liên quan $(M_0 \oplus \Delta, N \oplus \Delta)$, phá bất biến $M_0 \ge 10$ (`47,14%` tụt `< 10`, `22,27%` tụt `< 4`), bỏ sót `93,75%` trạng thái không trộn và thiếu độ rộng toán hạng. Trong `Petri-AEAD`, tầng dẫn xuất khóa `HKDF-SHA256` có tách miền (*domain separation*) kết hợp bộ chọn chuyển tiếp tất định `SHA-256-CTR` thay thế hoàn toàn cả phép XOR khởi tạo lẫn hàm `seed = sum(M_temp)` (`G8`, `G9`, `G17`).
3. **Phòng vệ hai lớp trước cảnh báo của Alfarajat (2026) [26]:** Nếu chỉ dựa vào SIV (`T = HMAC-SHA256(K_mac, AD || N || P)`) để đổi dòng khóa mỗi khi bản rõ thay đổi 1 bit, hệ mã có thể bị phản biện rằng vượt qua NPCR nhờ băm lại khóa mà không có khuếch tán thực (*passing NPCR without diffusion*). Do đó, lõi mã hóa **`EncCore`** của `M2`/`M3` được thiết kế với **làm trắng khóa + 2 vòng khuếch tán 2D phi tuyến (hàng–cột xuôi & ngược dùng AES S-box cộng modulo 256) kẹp giữa một phép hoán vị toàn cục $\Pi$** (cộng thêm phép trộn chéo 3 kênh 4 bước ở `M3`), đảm bảo **tự thân `EncCore` đạt hiệu ứng tuyết lở `NPCR ≈ 99,6%`, `UACI ≈ 33,46%`, `BER ≈ 50,0%` ở cả pixel/kênh cuối cùng ngay cả khi cố tình khóa cứng dòng khóa (`SIV` tắt)**. Lớp ngoài **SIV-AEAD** (theo nguyên lý RFC 5297) cung cấp bổ sung khả năng kháng tái sử dụng nonce tuyệt đối (`G2`) và từ chối giả mạo `100%` (`G3`).
4. **Hiệu chỉnh phân hoạch 23 khoảng trống thành `19` cốt lõi + `4` giới hạn tương lai:** Bản nháp [03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md](../pineline/03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md) tách `18/5` do gắn nhầm nhãn `G23` là "ảnh y tế 3D/DICOM 16-bit". Đối chiếu với Bảng 3.1 của [Báo cáo Bước 2](02_khoang_trong_nghien_cuu.md) và Ma trận 2 của [Bước 7](../pineline/07_buoc7_thuc_nghiem_ablation_va_so_sanh_baseline.md), `G23` thực chất là *"đối sánh trực tiếp đa tập dữ liệu với hệ mã ảnh học thuật khác trên cùng phần cứng"* và đã nằm trong kế hoạch thực nghiệm Bước 7. Phân hoạch chuẩn hóa thành **`19` khoảng trống giải quyết trực tiếp + `4` khoảng trống thuộc Giới hạn & Hướng phát triển tương lai** đảm bảo phân hoạch rời rạc chính xác `19 + 4 = 23` không chồng lấn, không lệch nhãn; nhánh ảnh y tế 3D/DICOM 16-bit được ghi rõ là hướng mở rộng dài hạn của `G14`.
5. **Khóa ranh giới Ablation chuẩn hóa "1 biến tại mỗi nấc" (`M0 → M0-Counter → M1 → M2 → M3`):**
   - `M0-Counter` dùng chung khung khóa 32 byte, `HKDF-SHA256`, trích xuất 32 byte/bước và tầng XOR-CBC 1 chiều với `M1`, chỉ thay mạng Petri bằng bộ đếm tăng đều $\to$ cô lập tinh khiết đóng góp của mạng Petri (`G10`).
   - `M2` khi chạy trên ảnh màu RGB xử lý **tách kênh (`channel-wise`)** đúng theo gợi ý *Future work* trang 17 của `tyag019` để đối chứng trực tiếp lỗi rò rỉ/đứng yên liên kênh, còn `M3` kích hoạt **trộn liên kênh R–G–B và hoán vị toàn cục $H \times W \times 3$** $\to$ cô lập tinh khiết đóng góp liên kênh (`G14`, `RQ3`).

---

## Phần 2: Phân tách phạm vi giải quyết (19 Cốt lõi vs. 4 Tương lai — Đủ `23/23` `G1–G23`)

Bảng 2.1 phân hoạch toàn bộ 23 khoảng trống nghiên cứu từ [Báo cáo Bước 2](02_khoang_trong_nghien_cuu.md) thành hai tập rời nhau (`19 + 4 = 23`, giao rỗng), gắn trực tiếp từng khoảng trống với tầng kiến trúc và bước thực nghiệm phụ trách.

| Phân nhóm phạm vi | Mã khoảng trống | Số lượng | Nội dung xử lý cụ thể trong nghiên cứu | Tầng / Bước phụ trách |
| --- | --- | :---: | --- | --- |
| **1A. Giải quyết trực tiếp — Kiến trúc & Bảo mật AEAD** | `G1, G2, G3, G4` | **4** | Thay phản hồi XOR tuyến tính 1 chiều bằng lõi 2 vòng khuếch tán 2D phi tuyến (`AES S-box` + cộng mod 256) kẹp hoán vị toàn cục $\Pi$ và bọc **SIV-AEAD (`HMAC-SHA256`)** gắn ngữ cảnh `(AD, N, P)`. Khắc phục đồng thời vi sai cố định nonce (`G1`), KPA/CPA trùng nonce (`G2`), malleability (`G3`) và liên kết bản rõ (`G4`). | Tầng 2 (`M2`, `M3`) / Bước 3, 5, 7 |
| **1B. Giải quyết trực tiếp — Lõi Petri, Khóa & Hiệu năng** | `G6, G8, G9, G10, G11, G12` | **6** | Thu gọn khóa về đúng **32 byte (256 bit)** (`G9`); thay XOR khởi tạo và `seed = sum(M_temp)` bằng **`HKDF-SHA256`** + bộ chọn `SHA-256-CTR` (`G8`); thay mạng đặc $256 \times 256$ bằng **Mạng Petri Thưa Thuận Nghịch Có Dung Lượng (`RC-SPN`)** cập nhật tăng dần $O(d^2)$ (`G6`, `G12`); trích xuất đủ **32 byte/lần băm** (`G11`); tách riêng đối chứng `M0-Counter` và kiểm định marking thô trước băm (`G10`). | Tầng 1 (`M0-Counter`, `M1`) / Bước 3, 5, 6, 7 |
| **1C. Giải quyết trực tiếp — Mở rộng dữ liệu & Ảnh biên** | `G14` *(nhánh RGB 24-bit)*, `G15` | **2** | Thiết kế phép trộn chéo 3 kênh R–G–B 4 bước khả nghịch + hoán vị $H \times W \times 3$ trên tập `T2` (`USC-SIPI Color`, `Kodak`, `DIV2K`) (`G14`); kiểm thử đầy đủ 4 mẫu ảnh biên cực đoan (`all-zero`, `all-255`, `single-impulse`, `checkerboard`) cho cả ảnh xám và RGB trên tập `T4` (`G15`). | Tầng 3 (`M3`) / Bước 4, 7 |
| **1D. Giải quyết trực tiếp — Phương pháp luận & Đối sánh công bằng** | `G17, G18, G19, G20, G21, G22, G23` | **7** | Công bố đặc tả toán học đầy đủ, `configs/frozen_protocol.json`, hash SHA-256 ảnh đầu vào và mã mở tái lập `0` sai số (`G17`, `G21`); giao thức 100 phép thử vi sai cố định nonce chuẩn Wu et al. 2011 (`G18`); NIST SP 800-22 Rev. 1a **tầng 2 đủ 188 subtest** biên dịch từ mã C gốc (`G19`); $\chi^2$ histogram, $(30, 1936)$-LSE, bảng định lượng nhiễu (`G20`); benchmark cùng phần cứng với `AES-256-CTR`, `AES-256-GCM`, `ChaCha20-Poly1305` (`G22`) và 1–2 hệ mã ảnh học thuật cài đặt trực tiếp trên `T1–T4` (`G23`). | Khung kiểm chứng / Bước 4, 5, 6, 7 |
| **Tổng giải quyết trực tiếp** | `G1–G4, G6, G8–G12, G14–G15, G17–G23` | **19** | Giải quyết trọn vẹn bằng thiết kế mật mã, chứng minh đại số và thực nghiệm định lượng trên Colab Pro+. | Toàn bộ Bước 3–7 |
| **2. Giới hạn & Hướng phát triển tương lai** | `G5, G7, G13, G16` *(+ nhánh 3D/DICOM 16-bit của `G14`)* | **4** | **`G5`:** Chứng minh quy giảm an toàn hình thức trong mô hình tiêu chuẩn *(vẫn đo độ nhạy khóa thực nghiệm trên $\ge 30$ khóa lệch 1 bit và chứng minh xóa đối xứng khóa liên quan)*. **`G7`:** Chứng minh lý thuyết đồ thị khả đạt toàn cục cho cận dưới chu kỳ cực đại *(đã chứng minh đại số `halts = 0` tuyệt đối trên `RC-SPN` và đo thực nghiệm qua $10^6$ bước)*. **`G13`:** Song song hóa cấp phần cứng (FPGA/GPU/ASIC) hoặc kiến trúc khối song song hóa phần cứng *(nghiên cứu chuẩn hóa đo đơn luồng Python công bằng)*. **`G16`:** Mã hóa ảnh có xác thực dung sai nén mất mát ghép mã sửa lỗi FEC theo hướng Boldyreva et al. (2025/2026) *(nghiên cứu phân tích rõ mâu thuẫn kiến trúc giữa toàn vẹn AEAD và chống cắt xén/nhiễu)*. Mở rộng ảnh y tế 3D/DICOM 16-bit là nhánh tương lai của `G14`. | Mục Thảo luận & Giới hạn / Bước 7 |

---

## Phần 3: Bốn Mục tiêu nghiên cứu, Ánh xạ phương pháp luận & 4 Câu hỏi `RQ1–RQ4`

### 3.1. Bốn mục tiêu cốt lõi theo khung phương pháp luận

1. **Mục tiêu 1 — Đề xuất kiến trúc mã hóa ảnh có xác thực dựa trên Mạng Petri Thưa Thuận Nghịch (`Petri-AEAD`):** Khắc phục đồng bộ 3 nhóm điểm gãy hệ thống của `tyag019`: (i) khóa nặng `128 KiB–1 MiB`, lỗi XOR khởi tạo, `seed = sum(M_temp)`, phân cực vị trí, `halt` mãn tính `19,82%` và thông lượng thấp `6,85–16,7 KiB/s`; (ii) phản hồi XOR tuyến tính một chiều dẫn đến thất bại vi sai cố định nonce, lộ `100%` keystream khi trùng nonce và khả biến bản mã không xác thực; (iii) giới hạn trên 5 ảnh xám cũ, thiếu khuếch tán liên kênh RGB.
2. **Mục tiêu 2 — Xây dựng bộ dữ liệu benchmark chuẩn hóa, đa nguồn, sạch và chống rò rỉ:** Kết hợp tập gốc `tyag019` (`T1`) với các tập ảnh màu RGB lossless (`T2`: `USC-SIPI Color`, `Kodak`, `DIV2K_valid_HR` thay thế `BSDS500` nén `.jpg` đã loại ở Bước 1), ảnh xám phân tầng entropy (`T3`: `BOSSbase 1.01`) và ảnh biên cực đoan (`T4`), kèm kiểm toán trùng lặp 2 tầng (SHA-256 + pHash) và phân tách cứng `Dev/Calibration` độc lập hoàn toàn khỏi `Frozen Test Set`.
3. **Mục tiêu 3 — Thiết lập khung đánh giá công bằng, hiệu chuẩn thống kê tầng 2 và giải trình hộp trắng:** Đảm bảo mọi mô hình chạy trên cùng 1 phiên phần cứng Colab Pro+, cùng bộ hàm metric duy nhất và cùng quy trình đóng băng siêu tham số trên `Dev` (`configs/frozen_protocol.json`) trước khi mở `Test`, đồng thời thực thi ánh xạ phương pháp luận chặt chẽ tại Mục 3.2.
4. **Mục tiêu 4 — Kiểm chứng Ablation 5 nấc và Độ ổn định thống kê đa chiều:** Cô lập đóng góp định lượng của từng thành phần theo bậc thang `M0 → M0-Counter → M1 → M2 → M3`, kiểm tra độ ổn định qua $\ge 30$ khóa bí mật, `100` vị trí lật bit (bao gồm mọi vị trí biên), `4` tập dữ liệu `T1–T4` và $\ge 30$ vòng đo thời gian luân phiên thứ tự, đặt cạnh 3 chuẩn công nghiệp (`AES-256-CTR`, `AES-256-GCM`, `ChaCha20-Poly1305`) và 1–2 hệ mã ảnh học thuật cài đặt lại trực tiếp.

### 3.2. Ánh xạ phương pháp luận chuẩn sang miền mật mã học ảnh

Vì hệ mã hóa ảnh là biến đổi toán học tất định và khả nghịch tuyệt đối chứ không phải mô hình phân lớp học máy xuất xác suất dự đoán, hai yêu cầu phương pháp luận cốt lõi được ánh xạ tương đương chính xác sang chuẩn mực mật mã học thực nghiệm như sau:

- **Tương đương *"Hiệu chuẩn xác suất (Probability Calibration)"* $\longrightarrow$ Kiểm định thống kê tầng 2 & khoảng chấp nhận chuẩn hóa có mức ý nghĩa $\alpha$ cố định:**
  - Trong học máy, hiệu chuẩn xác suất kiểm tra xem phân phối điểm tin cậy đầu ra có khớp xác suất thực nghiệm hay không. Trong mật mã học, chuẩn kiểm tra tương đương là xác minh chuỗi bit dòng khóa và phân phối điểm ảnh bản mã có khớp giả thuyết không $H_0$ về phân phối đều độc lập $\text{Uniform}\{0, \dots, 255\}$ ở cả mức toàn cục lẫn cục bộ hay không, thông qua 4 kiểm định có ngưỡng $\alpha$ đóng băng trước trên `Dev`:
    1. **NIST SP 800-22 Rev. 1a Tầng 2** trên $m = 100$ chuỗi độc lập $\times 10^6$ bit ($\alpha = 0{,}01$, đủ `188` phép thử con từ mã C gốc `assess`): đánh giá cả **tỷ lệ chuỗi đạt (Proportion)** trong khoảng $0{,}99 \pm 3\sqrt{0{,}99 \times 0{,}01 / 100}$ (cận chuẩn `≥ 96/100`) lẫn **độ đồng đều phân phối $P$-value (Uniformity $\chi^2$, $P_T \ge 0{,}0001$)** — trực tiếp chấm dứt tình trạng báo cáo 16 $P$-value đơn lẻ ở `tyag019` (`G19`).
    2. **Kiểm định hai phía Wu et al. (2011)** cho NPCR và UACI ($\alpha = 0{,}05$) trên `100` phép thử lật 1 bit cố định $(K, N)$ (`G18`).
    3. **Kiểm định $\chi^2$ Histogram** ($\text{df} = 255$, ngưỡng tới hạn $\chi^2_{0{,}05} = 293{,}2478$) thay cho quan sát đồ thị bằng mắt (`G20`).
    4. **$(30, 1936)$-Local Shannon Entropy (LSE)** theo Wu et al. (2013) ở $\alpha = 0{,}05$ (khoảng chấp nhận $[7{,}9019013;\; 7{,}9030373]$) nhằm phát hiện các khối cục bộ kém ngẫu nhiên mà entropy toàn cục che lấp (`G20`).
- **Tương đương *"Giải trình quyết định (Decision Explainability)"* $\longrightarrow$ Phân tích hộp trắng (White-box Algebraic Proofs) + Săn phản ví dụ đối kháng (Counterexample Audit):**
  - Thay vì dùng SHAP/Grad-CAM giải thích hộp đen, tính giải trình trong mật mã học được bảo đảm ở mức cao nhất bằng **chứng minh đại số hộp trắng** chỉ rõ *tại sao* từng phép biến đổi bảo toàn token, triệt tiêu deadlock, đạt tính khả nghịch chính xác và phá vỡ cấu trúc sai phân (Phần 5), kết hợp **kiểm thử chủ động săn phản ví dụ (Counterexample Audit)** nhắm thẳng vào những kịch bản dễ tạo điểm mù nhất: pixel đầu `(0,0)`, pixel cuối `(H-1, W-1)`, byte cuối kênh B trên ảnh `all-zero`, phép thử khóa cứng dòng khóa kiểm tra bẫy Alfarajat (2026) [26], vá 64 byte tổng XOR bằng `0`, và cặp khóa liên quan `(K ⊕ Δ, N ⊕ Δ)` (Phần 6).

### 3.3. Bốn câu hỏi nghiên cứu (`RQ1–RQ4`) & Ngưỡng kiểm chứng Pass/Fail định lượng

| RQ | Khoảng trống phủ trực tiếp | Câu hỏi nghiên cứu trọng tâm | Tiêu chí kiểm chứng định lượng (Pass/Fail đóng băng cho Bước 6–7) |
| :---: | --- | --- | --- |
| **RQ1** | `G6, G8, G9, G10, G11, G12` | Thay khóa ma trận đặc `128 KiB–1 MiB`, phép XOR khởi tạo và hàm `seed = sum(M_temp)` bằng khóa **32 byte (256 bit) + `HKDF-SHA256`** dẫn xuất **Mạng Petri Thưa Thuận Nghịch Có Dung Lượng (`RC-SPN`)** cập nhật tăng dần $O(d^2)$ và trích xuất đủ 32 byte/bước có triệt tiêu hoàn toàn trôi token, phân cực vị trí và `halt` mãn tính, đạt chuẩn NIST tầng 2 và tăng thông lượng vượt trội trên cùng Python hay không? | **PASS khi đạt đồng thời:** (1) Kích thước khóa đúng **32 byte**; entropy bộ chọn/khởi tạo đủ **256 bit** (0 va chạm trên $10^5$ nonce); (2) Qua $10^6$ bước: `drift = 0`, `halts = 0`, `sat_256 = 0`, $0 \le M_p \le C_{\max}$, $\lvert T_{\text{enabled}} \rvert$ dao động ổn định trong $(0, 256)$; (3) Đạt **NIST SP 800-22 tầng 2** (Proportion & Uniformity $P_T \ge 0{,}0001$ trên đủ 188 subtest); (4) Tăng thông lượng tối thiểu **$\ge 50\times$** so với `M0` trên cùng môi trường Python đơn luồng; (5) Có số liệu tách bạch giữa marking thô trước băm, `M0-Counter` và `M1`. |
| **RQ2** | `G1, G2, G3, G4` | Thay phản hồi XOR 1 chiều bằng lõi **`EncCore`** (làm trắng khóa + 2 vòng khuếch tán 2D phi tuyến kẹp hoán vị toàn cục $\Pi$) bọc trong **SIV-AEAD (`HMAC-SHA256`)** gắn ngữ cảnh `(AD, N, P)` có khắc phục triệt để thất bại vi sai cố định nonce, vô hiệu hóa KPA/CPA trùng nonce và loại bỏ khả biến bản mã mà không rơi vào bẫy "qua NPCR không khuếch tán" hay không? | **PASS khi đạt đồng thời:** (1) Giải mã chính xác `100%` (`byte_exact = True`, `MSE = 0`, `SSIM = 1,0`); (2) Trên `100` phép thử lật 1 bit **cố định khóa & cố định nonce** (gồm đầu, giữa, cuối): $\ge 95\%$ đạt Wu et al. (2011) ($\alpha = 0{,}05$) và `BER ∈ [49%, 51%]`; (3) Thử nghiệm đối chứng **khóa cứng dòng khóa (`SIV` tắt)** trên `EncCore` tại cả pixel đầu, giữa, cuối của `all-zero` vẫn đạt Wu et al. (2011) và `BER ≈ 50%`; (4) KPA/CPA ép trùng nonce khôi phục đúng **`0%`** (`PSNR < 10 dB`, `SSIM ≈ 0`); (5) Phát hiện & từ chối **`100%` (`1.000/1.000`)** mẫu giả mạo (`AD`, `N`, `C`, `T`, vá 64B XOR=0). |
| **RQ3** | `G14, G15, G20` | Cơ chế **trộn chéo 3 kênh R–G–B 4 bước khả nghịch** kết hợp **hoán vị toàn cục $H \times W \times 3$** trong `M3` có triệt tiêu đồng thời tương quan nội kênh (H/V/D) và liên kênh (R–G, G–B, R–B) trên ảnh màu RGB 24-bit, đồng thời duy trì tính ngẫu nhiên cục bộ & toàn cục trên toàn bộ ảnh biên cực đoan (`T4`) không? | **PASS khi đạt đồng thời:** (1) Trên toàn bộ ảnh RGB (`T2`) và ảnh biên cực đoan xám & RGB (`T4`: `all-zero`, `all-255`, `single-impulse`, `checkerboard`): $\max \lvert r \rvert < 0{,}01$ trên cả 3 hướng nội kênh lẫn 3 cặp liên kênh R–G, G–B, R–B; (2) Kiểm định $\chi^2 < 293{,}2478$ ($\alpha = 0{,}05$, $\text{df} = 255$) và đạt $(30, 1936)$-LSE; (3) Săn phản ví dụ lật 1 bit tại byte cuối từng kênh R, G, B (trên cả ảnh tự nhiên lẫn `all-zero`) lan đều sang **cả 3 kênh** (`0` kênh đứng yên, trái ngược hẳn với `M2` tách kênh có 2 kênh `NPCR = 0%`). |
| **RQ4** | `G17, G18, G19, G21, G22, G23` | Khi chạy công bằng trên cùng 1 phiên phần cứng Colab Pro+, cùng bộ hàm metric và 4 tập dữ liệu `T1–T4` theo giao thức đóng băng trước, vị thế đánh đổi bảo mật – hiệu năng của `Petri-AEAD` (`M3`) so với `tyag019` (`M0`), hệ mã ảnh học thuật cài đặt trực tiếp và 3 chuẩn công nghiệp (`AES-256-CTR`, `AES-256-GCM`, `ChaCha20-Poly1305`) là như thế nào? | **PASS khi đạt đồng thời:** (1) Tái lập tất định đạt **`0` sai lệch** trên toàn bộ artifact và `configs/frozen_protocol.json`; (2) Đo $\ge 30$ vòng luân phiên trên cùng runtime (báo cáo `median`, `mean ± SD`, `95% CI`) cho thông lượng (`MB/s`), hệ số tăng tốc (`Speedup`), RAM đỉnh (`MB`), overhead cố định (`60 B`); (3) Định lượng minh bạch khoảng cách tốc độ giữa Python thuần (`M3`, hệ mã ảnh học thuật) với C/AES-NI (`AES-GCM`, `ChaCha20-Poly1305`) để xác định đúng phạm vi ứng dụng và giới hạn thực tế. |

---

## Phần 4: Kiến trúc tổng thể `Petri-AEAD` & Ma trận 5 biến thể Ablation

### 4.1. Sơ đồ kiến trúc tổng thể (`Petri-AEAD` / `M3`)

Sơ đồ dưới đây mô tả luồng xử lý hoàn chỉnh của biến thể đầy đủ `M3` (cả nhánh mã hóa và nhánh giải mã xác thực), trong đó `M1` chỉ gồm **Tầng 1** ghép phản hồi XOR-CBC gốc, `M2` kích hoạt **Tầng 1 + Tầng 2** (chạy tách kênh nếu ảnh RGB), và `M3` kích hoạt đầy đủ cả **3 tầng** với trộn liên kênh và hoán vị toàn cục $H \times W \times 3$.

```mermaid
flowchart TD
    subgraph IN["Đầu vào phiên mã hóa"]
        K["Khóa chủ bí mật K_master (32 B / 256-bit)"]
        N["Nonce ngẫu nhiên N (16 B, CSPRNG)"]
        P["Ảnh bản rõ P (H x W x C, uint8)"]
        AD["Header / Associated Data AD (12 B: PAE1, ver, var, C, H, W)"]
    end

    subgraph L0["Khối SIV-AEAD & Dẫn xuất khóa (HKDF-SHA256 + HMAC-SHA256)"]
        HK0["PRK_root = HKDF-Extract(salt='Petri-AEAD-v1', K_master)"]
        KMAC["K_mac = HKDF-Expand(PRK_root, 'mac', 32 B)"]
        TAG["Tag SIV: T = HMAC-SHA256(K_mac, AD || N || P) (32 B)"]
        HKS["PRK_sess = HKDF-Extract(salt=N || T, K_master)"]
        SUB["Dẫn xuất tách miền: K_petri (64 B), K_perm (32 B), K_diff (32 B)"]
    end

    subgraph L1["Tầng 1 — Mạng Petri Thưa Thuận Nghịch Có Dung Lượng (RC-SPN)"]
        TOPO["Khởi tạo tô-pô bảo toàn kép d-đều (128 cặp thuận nghịch, C_max) & M0 từ K_petri"]
        SEL["Bộ chọn chuyển tiếp CSPRNG: SHA-256-CTR(K_sel) -> r_s (uint32)"]
        STEP["Tiến hóa tăng dần O(d^2): bắn t_s trong T_enabled (halts = 0, drift = 0)"]
        HASH["Trích xuất trọn 32 B/bước: SHA-256(M_s || s || K_out) -> Dòng khóa KS (L B)"]
    end

    subgraph L23["Tầng 2 & 3 — Lõi mã hóa thuận nghịch EncCore (M2 / M3)"]
        WHITEN["Làm trắng khóa: X0 = P XOR KS"]
        MIX1["Vòng 1 — Nếu M3 & C=3: Trộn chéo R-G-B 4 bước (AES S-box + mod 256)"]
        DIFF1["Vòng 1 — Khuếch tán 2D: Hàng xuôi -> Cột xuôi -> Hàng ngược -> Cột ngược"]
        PERM["Hoán vị toàn cục phụ thuộc K_perm (M2: theo kênh | M3: chéo toàn bộ H x W x C)"]
        MIX2["Vòng 2 — Nếu M3 & C=3: Trộn chéo R-G-B 4 bước (KS đảo ngược)"]
        DIFF2["Vòng 2 — Khuếch tán 2D (KS[::-1, ::-1], hằng số vòng 2) -> Bản mã C (L B)"]
    end

    subgraph OUT["Đầu ra gói bản mã chuẩn hóa (+60 B cố định)"]
        PKT["Gói bản mã: AD (12 B) || N (16 B) || C (L B) || T (32 B)"]
    end

    subgraph DEC["Luồng Giải mã & Xác thực hằng thời gian (Constant-Time Verify)"]
        PARSE["Tách AD, N, C, T & kiểm tra độ dài gói"]
        DKDF["Tái dẫn xuất K_mac, K_petri, K_perm, K_diff từ (K_master, AD, N, T)"]
        DCORE["DecCore(C, KS, K_perm, K_diff) -> P' (bộ đệm nội bộ)"]
        VTAG["Tính T' = HMAC-SHA256(K_mac, AD || N || P') & compare_digest(T, T')"]
        OK["Hợp lệ: trả về ảnh bản rõ P' (MSE = 0)"]
        REJ["Sai lệch >= 1 bit: hủy P' & ném AuthenticationError (REJECT)"]
    end

    K --> HK0
    HK0 --> KMAC
    KMAC --> TAG
    AD --> TAG
    N --> TAG
    P --> TAG
    K --> HKS
    N --> HKS
    TAG --> HKS
    HKS --> SUB
    AD --> SUB

    SUB --> TOPO
    SUB --> SEL
    TOPO --> STEP
    SEL --> STEP
    STEP --> HASH

    P --> WHITEN
    HASH --> WHITEN
    WHITEN --> MIX1
    MIX1 --> DIFF1
    DIFF1 --> PERM
    SUB --> PERM
    PERM --> MIX2
    MIX2 --> DIFF2

    AD --> PKT
    N --> PKT
    DIFF2 --> PKT
    TAG --> PKT

    PKT -.-> PARSE
    PARSE --> DKDF
    DKDF --> DCORE
    DCORE --> VTAG
    VTAG -- "T' == T" --> OK
    VTAG -- "T' != T" --> REJ
```

### 4.2. Đặc tả định dạng gói bản mã ở mức byte (Wire Format)

Gói bản mã của `M2` và `M3` đồng bộ hoàn toàn với đặc tả [Bước 5](../pineline/05_buoc5_dau_ra_mo_hinh_va_ham_muc_tieu.md):

| Trường | Độ dài | Kiểu mã hóa | Vai trò & phạm vi bảo vệ toàn vẹn |
| --- | :---: | --- | --- |
| `Header (AD)` | **12 byte** | `magic(4B="PAE1") \|\| ver(1B=0x01) \|\| variant(1B) \|\| C(1B) \|\| flags(1B=0x00) \|\| H(2B uint16 BE) \|\| W(2B uint16 BE)` | Công khai, được ký trực tiếp vào cả `HMAC-SHA256` lẫn nhãn `info` của `HKDF-Expand` (chống sửa kích thước ảnh hoặc hoán đổi biến thể; hỗ trợ ảnh tới `65.535 × 65.535`). |
| `Nonce (N)` | **16 byte** | `secrets.token_bytes(16)` (128 bit) | Công khai, kết hợp với `T` làm `salt` 48 byte trong `HKDF-Extract` cho mỗi phiên. |
| `Ciphertext (C)` | **$L$ byte** | $L = H \times W \times C$ byte `uint8` theo thứ tự C-order | Nội dung ảnh đã mã hóa, đúng bằng dung lượng ảnh gốc (`0%` giãn nở payload). |
| `Auth Tag (T)` | **32 byte** | `HMAC-SHA256(K_mac, AD \|\| N \|\| P)` | Vừa là **Synthetic IV (SIV)** xác định khóa phiên chống trùng nonce, vừa là **MAC 256-bit** bảo vệ toàn vẹn `AD`, `N`, `C`, `T`. |
| **Tổng overhead** | **+60 byte cố định** | Không phụ thuộc kích thước ảnh | Chỉ chiếm **`0,0916%`** với ảnh xám `256×256` (`65.536 B`) và **`0,0019%`** với ảnh RGB `1024×1024` (`3.145.728 B`). |

### 4.3. Bảng ánh xạ 5 biến thể Ablation (`M0 → M0-Counter → M1 → M2 → M3`)

Mỗi bước tiến trong Bảng 4.2 chỉ thay đổi **duy nhất 1 khối kiến trúc** so với nấc liền trước nhằm cô lập tuyệt đối nguyên nhân – kết quả cho `RQ1–RQ3`.

| Mã | Tên biến thể | Khóa & KDF | Bộ sinh dòng khóa $KS$ | Trích xuất băm | Tầng mã hóa & Khuếch tán | Xử lý RGB (`C=3`) | Xác thực AEAD | Khoảng trống cô lập |
| :---: | --- | --- | --- | :---: | --- | --- | :---: | --- |
| **`M0`** | `tyag019` Baseline (`declared-v1`) | Ma trận đặc $I, O, M_0$ (`128 KiB–1 MiB`); XOR trộn nonce; `seed = sum(M_temp)` | Mạng Petri đặc $256 \times 256$ không bảo toàn vị trí, `halt recovery` | `1 B` / `SHA-256` (`96,875%` phí) | Phản hồi XOR 1 chiều: $c_i = p_i \oplus k_i \oplus c_{i-1}$ | Không hỗ trợ gốc *(chạy tách kênh để đối chứng)* | Không (`N \|\| C`) | Baseline tham chiếu bài báo gốc |
| **`M0-Counter`** | Counter-SHA256 Control | **32 B** + `HKDF-SHA256` | **Bộ đếm tăng đơn thuần** `SHA-256(K_ctr \|\| ctr)` *(không có Petri)* | **32 B** / `SHA-256` | Giữ nguyên XOR 1 chiều của `M0` | Tách kênh | Không (`AD \|\| N \|\| C`) | **`G10`** (tách đóng góp Petri vs SHA-256) |
| **`M1`** | Conservative Sparse Petri Stream | **32 B** + `HKDF-SHA256` | **Mạng Petri `RC-SPN`** bảo toàn kép, cập nhật $O(d^2)$, chọn bằng `SHA-256-CTR` | **32 B** / `SHA-256` | Giữ nguyên XOR 1 chiều của `M0` | Tách kênh | Không (`AD \|\| N \|\| C`) | **`RQ1`**: `G6, G8, G9, G11, G12` *(cùng tầng mã hóa với `M0-Counter`)* |
| **`M2`** | Petri-AEAD (2D SIV) | **32 B** + `HKDF` + **SIV Tag $T$** | Kế thừa nguyên vẹn `RC-SPN` của `M1` *(sinh đúng $L$ byte $KS$)* | **32 B** / `SHA-256` | **`EncCore`:** Whitening + 2 vòng khuếch tán 2D phi tuyến (`AES S-box` + mod 256) kẹp hoán vị $\Pi_{\text{2D}}$ | **Tách kênh** *(mô phỏng *Future work* `tyag019`)* | **Có (`SIV-HMAC`, 32 B)** | **`RQ2`**: `G1, G2, G3, G4` |
| **`M3`** | **Petri-AEAD-RGB *(Đề xuất đầy đủ)*** | **32 B** + `HKDF` + **SIV Tag $T$** phủ toàn bộ `(H, W, C)` | Kế thừa nguyên vẹn `RC-SPN` của `M1` *(sinh đúng $L$ byte $KS$)* | **32 B** / `SHA-256` | **`EncCore-RGB`:** Whitening + **Trộn chéo R–G–B 4 bước** trước mỗi vòng khuếch tán 2D + **Hoán vị liên kênh $\Pi_{\text{all}}$ ($H \times W \times 3$)** | **Liên kênh toàn cục** *(khi `C=1` quy về `M2`)* | **Có (`SIV-HMAC`, 32 B)** | **`RQ3`**: `G14, G15, G20` |

### 4.4. So sánh các lựa chọn thiết kế & Lý do chốt phương án

| Quyết định kiến trúc | Phương án cân nhắc | Nhược điểm loại bỏ | Phương án chốt & lý do |
| --- | --- | --- | --- |
| **Cấu trúc mạng Petri thưa (`M1`)** | (A) Bảo toàn 1 chiều theo chuyển tiếp; (B) Cân bằng kép có hướng + dung lượng $C_{\max}$; (C) **Thuận nghịch đối ngẫu + dung lượng $C_{\max}$ (`RC-SPN`)** | (A) vẫn phân cực vị trí & `halt`; (B) vẫn mắc trạng thái hấp thụ của xích Markov không thuận nghịch (`halts > 0`). | **Chốt (C):** Chứng minh được bằng đại số `drift = 0`, `halts = 0` mọi bước và cân bằng chi tiết $\pi(M) \propto \lvert T_{\text{enabled}}(M) \rvert$. Bậc thưa $d \in \{4, 8\}$ và $C_{\max} \in \{7, 11, 15, 31\}$ sẽ khóa cố định trên `Dev Set` tại Bước 6. |
| **Chế độ xác thực & chống trùng nonce (`M2`)** | (A) Encrypt-then-MAC (EtM) thuần; (B) **SIV-AEAD (`HMAC-SHA256` tạo Synthetic IV)** | (A) chống giả mạo tốt nhưng khi ép trùng nonce (`G2`) vẫn tái dùng cùng dòng khóa $KS$, lộ quan hệ giữa $P_1$ và $P_2$ trên phần đầu hoặc toàn bộ nếu là stream cipher. | **Chốt (B):** Đạt **Nonce-Misuse-Resistant AEAD (RFC 5297)** — hai ảnh khác nhau cùng nonce có khóa phiên độc lập hoàn toàn (`0%` khôi phục KPA/CPA), đồng thời cung cấp MAC 256-bit xác thực toàn vẹn `100%`. Ghi rõ giới hạn chuẩn RFC 5297: chỉ lộ sự kiện hai ảnh trùng nhau từng bit khi ép trùng nonce. |
| **Cấu trúc tầng khuếch tán (`M2`/`M3`)** | (A) Quét 1D từng byte tuần tự; (B) **Khuếch tán 2D theo hàng–cột (`AES S-box` + mod 256) kẹp hoán vị $\Pi$** | (A) cần vòng lặp Python $O(H \cdot W \cdot C)$ rất chậm trên ảnh `1024×1024×3` (~`3,1 triệu` vòng lặp Python/lượt). | **Chốt (B):** Chỉ cần `H + W` bước lặp hàng/cột vector hóa NumPy mỗi lượt (nhanh hơn ~`30×` trên Python thuần), giải mã từng lượt vector hóa `100%` không vòng lặp, và dùng đúng $1 \times L$ byte dòng khóa Petri (nhờ dịch vòng & đảo không gian `KS[::-1, ::-1]`). |
| **Bộ chọn chuyển tiếp nội bộ Petri (`M1–M3`)** | (A) `random.Random` (MT19937); (B) `Xoshiro256**`; (C) **`SHA-256-CTR(K_sel)` theo khối `uint32`** | (A) phụ thuộc cài đặt ngôn ngữ; (B) không phải nguyên thủy mật mã dù chỉ dùng nội bộ. | **Chốt (C):** Thuần chuẩn mật mã, `0` thư viện ngoài, sai lệch modulo $< 2^{-24}$, tái lập bit-chính-xác đa nền tảng, chỉ tốn thêm `1/8` lệnh băm mỗi bước Petri (vẫn giảm `28,4×` số lệnh `SHA-256` so với `M0`). |

---

## Phần 5: Đặc tả giả mã toán học & Chứng minh đại số trước khi lập trình

### 5.1. Nguyên thủy dùng chung (`HKDF-SHA256`, `SHA-256-CTR`, `DerivePerm`, `AES_SBOX`)

Toàn bộ các biến thể `M0-Counter`, `M1`, `M2`, `M3` sử dụng các nguyên thủy tiêu chuẩn không phụ thuộc nền tảng:

- **`HKDF-Extract(salt, IKM)`** và **`HKDF-Expand(PRK, info, L)`** theo RFC 5869 trên `HMAC-SHA256`.
- **`SHA256-CTR(key, n_bytes)`:** Nối `SHA-256(key || uint64_be(ctr))` cho `ctr = 0, 1, ...` và cắt đúng `n_bytes`.
- **`DerivePermFY(key, n)`** *(dùng cho các hoán vị nhỏ kích thước $n \le 256$ trong cấu trúc Petri)*: Thuật toán Fisher–Yates từ $i = n - 1$ về $1$, chọn $j = \text{uint32\_be}(\text{stream}[4i : 4i+4]) \bmod (i + 1)$.
- **`DerivePermImage(K_perm, L)`** *(dùng cho hoán vị ảnh kích thước $L \le 10^7$ trong `M2`/`M3`)*: Sinh $L$ khóa `uint64` từ `SHA256-CTR(K_perm, 8L)` rồi sắp xếp ổn định `perm = argsort(keys, kind="mergesort")`. Ánh xạ ngược xác định duy nhất bởi `inv_perm[perm[i]] = i`.
- **`S` (`AES_SBOX`):** Hộp thế Rijndael chuẩn 256 phần tử (song ánh trên $\mathbb{Z}_{256}$, bậc đại số `7`, độ phi tuyến `112`, tính đồng đều vi sai cực đại `4`), không dùng khóa để sinh S-box nhằm tránh rủi ro suy biến không song ánh.

---

### 5.2. Giả mã đầy đủ cho 5 biến thể Ablation

#### A. Khối dùng chung: Mạng Petri Thưa Thuận Nghịch Có Dung Lượng (`RC-SPN`)

```text
Algorithm A1: Build_RC_SPN(K_petri: 64 B, d: even in {4, 8}, C_max: odd >= 7)
  // P = 256 vị trí, T = 256 chuyển tiếp gồm 128 cặp thuận nghịch (2k, 2k+1)
  1. K_topo <- K_petri[0:16]; K_m0 <- K_petri[16:32]
     K_sel  <- K_petri[32:48]; K_out <- K_petri[48:64]
  2. pi_P    <- DerivePermFY(K_topo || "pi_P", 256)
     pi_pair <- DerivePermFY(K_topo || "pi_pair", 128)
     off_all <- DerivePermFY(K_topo || "offsets", 256)
  3. E <- [x in off_all : x mod 2 == 0]        // 128 độ lệch chẵn
     O <- [x in off_all : x mod 2 == 1]        // 128 độ lệch lẻ
     h <- d / 2
     A <- E[0 : h] || O[0 : h]                 // d độ lệch vào (h chẵn, h lẻ)
     B <- E[h : d] || O[h : d]                 // d độ lệch ra  (h chẵn, h lẻ), A ∩ B = ∅
  4. // Bảo đảm điều kiện liên thông mạnh: ((B[h] - A[h]) + (B[0] - A[0])) mod 4 == 2
     if (((B[h] - A[h]) + (B[0] - A[0])) mod 4) != 2:
         tìm phần tử đầu tiên o_new trong O[d : 128] sao cho (o_new mod 4) != (B[h] mod 4)
         B[h] <- o_new
  5. Với mỗi k = 0..127:
       base <- 2 * pi_pair[k]
       U_k  <- [ pi_P[(base + a) mod 256] for a in A ]
       V_k  <- [ pi_P[(base + b) mod 256] for b in B ]
       Pre[2k]   <- U_k; Post[2k]   <- V_k      // Chuyển tiếp thuận t_{2k}
       Pre[2k+1] <- V_k; Post[2k+1] <- U_k      // Chuyển tiếp đối ngẫu t_{2k+1}
     Xây danh sách kề: PlaceOut[p] = {t : p in Pre[t]}, PlaceIn[p] = {t : p in Post[t]}
  6. // Khởi tạo M0 đối xứng hạt-lỗ trong [1, C_max - 1] => tổng S = 128 * C_max và |T_en(M0)| = 256
     perm_m0 <- DerivePermFY(K_m0 || "p", 256)
     raw_m0  <- SHA256-CTR(K_m0 || "v", 128)
     Với k = 0..127:
       v <- 1 + (raw_m0[k] mod (C_max - 1))     // v in {1, ..., C_max - 1}
       M[perm_m0[2k]]   <- v
       M[perm_m0[2k+1]] <- C_max - v            // cũng thuộc {1, ..., C_max - 1}
  7. // Khởi tạo tập chuyển tiếp khả dụng tăng dần O(1) thêm/xóa
     deficit[t] <- 0 với mọi t = 0..255
     enabled_list <- [0, 1, ..., 255]; pos[t] <- t
  8. Trả về trạng thái Net = (Pre, Post, PlaceOut, PlaceIn, M, deficit, enabled_list, pos, K_sel, K_out, C_max)

Algorithm A2: RC_SPN_Keystream(Net, L: int, warmup_steps: int)
  1. n_blocks <- ceil(L / 32)
     total_steps <- warmup_steps + n_blocks
     sel_stream <- SHA256-CTR(Net.K_sel, 4 * total_steps)
     KS <- empty bytearray
  2. Với s = 0 .. total_steps - 1:
       n_en <- len(Net.enabled_list)            // Luôn >= 1 theo Định lý 3 (0 halt)
       r_s  <- uint32_be(sel_stream[4s : 4s+4])
       t    <- Net.enabled_list[r_s mod n_en]
       // Cập nhật tăng dần O(d^2) trên 2d vị trí thay đổi
       Với mỗi p trong Net.Pre[t]:
         old <- Net.M[p]; new <- old - 1; Net.M[p] <- new
         if old == Net.C_max:
           Với mỗi t' trong Net.PlaceIn[p]:
             Net.deficit[t'] -= 1
             if Net.deficit[t'] == 0: Enable(Net, t')
         if new == 0:
           Với mỗi t' trong Net.PlaceOut[p]:
             Net.deficit[t'] += 1
             Disable(Net, t')
       Với mỗi q trong Net.Post[t]:
         old <- Net.M[q]; new <- old + 1; Net.M[q] <- new
         if old == 0:
           Với mỗi t' trong Net.PlaceOut[q]:
             Net.deficit[t'] -= 1
             if Net.deficit[t'] == 0: Enable(Net, t')
         if new == Net.C_max:
           Với mỗi t' trong Net.PlaceIn[q]:
             Net.deficit[t'] += 1
             Disable(Net, t')
       // Sau pha làm nóng, trích xuất trọn vẹn 32 byte/bước từ SHA-256
       if s >= warmup_steps:
         blk <- SHA-256(bytes(Net.M) || uint64_be(s) || Net.K_out)   // bytes(Net.M) đúng 256 B uint8
         KS.extend(blk)
  3. Trả về KS[0 : L]
```

#### B. Các biến thể `M0`, `M0-Counter`, `M1` (Tầng dòng khóa & Đối chứng `G10`)

```text
Algorithm B1: Variant M0 (Baseline tyag019 tái lập — không chỉnh sửa)
  Gọi trực tiếp src/petri_cipher/core.py theo hồ sơ cấu hình declared-v1.

Algorithm B2: Variant M0-Counter (Encrypt / Decrypt)
  Enc(K_master: 32B, N: 16B, AD: 12B, P: L bytes):
    1. PRK   <- HKDF-Extract(salt=N, IKM=K_master)
       K_ctr <- HKDF-Expand(PRK, "petri-aead/v1/m0ctr" || AD, 32)
    2. KS    <- SHA256-CTR(K_ctr, L)             // 32 B/lần băm, không dùng Petri
    3. C_prev <- 0; Với i = 0..L-1: C[i] <- P[i] XOR KS[i] XOR C_prev; C_prev <- C[i]
    4. Trả về AD || N || C
  Dec(K_master, packet): đảo bước 3 bằng P[i] <- C[i] XOR KS[i] XOR C_prev; C_prev <- C[i].

Algorithm B3: Variant M1 (Encrypt / Decrypt — chỉ thay Counter bằng RC-SPN)
  Enc(K_master: 32B, N: 16B, AD: 12B, P: L bytes):
    1. PRK     <- HKDF-Extract(salt=N, IKM=K_master)
       K_petri <- HKDF-Expand(PRK, "petri-aead/v1/m1petri" || AD, 64)
    2. Net     <- Build_RC_SPN(K_petri, d, C_max)
       KS      <- RC_SPN_Keystream(Net, L, warmup_steps)
    3. C_prev <- 0; Với i = 0..L-1: C[i] <- P[i] XOR KS[i] XOR C_prev; C_prev <- C[i]
    4. Trả về AD || N || C
  Dec(K_master, packet): tái sinh KS từ (K_master, N, AD), đảo bước 3 giống M0-Counter.
```

#### C. Các toán tử lõi khả nghịch của `M2` và `M3` (`CrossChannelMix`, `Diffuse2D`, `EncCore`, `SIV-AEAD`)

```text
Algorithm C1: CrossChannelMix_Fwd(X: [H, W, 3], KS: [H, W, 3], dc: 8 B)   [Chỉ bật ở M3 khi C=3]
  1. (R, G, B) <- (X[:,:,0], X[:,:,1], X[:,:,2]);  (k0, k1, k2) <- (KS[:,:,0], KS[:,:,1], KS[:,:,2])
  2. R <- (R + S[G XOR k0 XOR dc[0]] + S[B XOR k1 XOR dc[1]]) mod 256
  3. G <- (G + S[R XOR k1 XOR dc[2]] + S[B XOR k2 XOR dc[3]]) mod 256
  4. B <- (B + S[R XOR k2 XOR dc[4]] + S[G XOR k0 XOR dc[5]]) mod 256
  5. R <- (R + S[G XOR k2 XOR dc[6]] + S[B XOR k0 XOR dc[7]]) mod 256
  6. Trả về stack(R, G, B)

Algorithm C2: CrossChannelMix_Inv(Y: [H, W, 3], KS: [H, W, 3], dc: 8 B)
  1. (R, G, B) <- (Y[:,:,0], Y[:,:,1], Y[:,:,2]);  (k0, k1, k2) <- (KS[:,:,0], KS[:,:,1], KS[:,:,2])
  2. R <- (R - S[G XOR k2 XOR dc[6]] - S[B XOR k0 XOR dc[7]]) mod 256
  3. B <- (B - S[R XOR k2 XOR dc[4]] - S[G XOR k0 XOR dc[5]]) mod 256
  4. G <- (G - S[R XOR k1 XOR dc[2]] - S[B XOR k2 XOR dc[3]]) mod 256
  5. R <- (R - S[G XOR k0 XOR dc[0]] - S[B XOR k1 XOR dc[1]]) mod 256
  6. Trả về stack(R, G, B)

Algorithm C3: Diffuse2D_Fwd(X: [H, W, C], KS: [H, W, C], rc: 4 B, ivm: 4 B)
  1. K0 <- KS XOR rc[0]
     K1 <- roll(KS, shift=1, axis=0) XOR rc[1]
     K2 <- roll(KS, shift=1, axis=1) XOR rc[2]
     K3 <- roll(KS, shift=(1,1), axis=(0,1)) XOR rc[3]
     iv_rf <- KS[0,:,:] XOR ivm[0];   iv_cf <- KS[:,0,:] XOR ivm[1]
     iv_rb <- KS[H-1,:,:] XOR ivm[2]; iv_cb <- KS[:,W-1,:] XOR ivm[3]
  2. Y <- copy(X)
  3. // Lượt 1: Hàng xuôi (0 -> H-1)
     Y[0,:,:] <- (Y[0,:,:] + S[iv_rf XOR K0[0,:,:]]) mod 256
     Với r = 1..H-1: Y[r,:,:] <- (Y[r,:,:] + S[Y[r-1,:,:] XOR K0[r,:,:]]) mod 256
  4. // Lượt 2: Cột xuôi (0 -> W-1)
     Y[:,0,:] <- (Y[:,0,:] + S[iv_cf XOR K1[:,0,:]]) mod 256
     Với c = 1..W-1: Y[:,c,:] <- (Y[:,c,:] + S[Y[:,c-1,:] XOR K1[:,c,:]]) mod 256
  5. // Lượt 3: Hàng ngược (H-1 -> 0)
     Y[H-1,:,:] <- (Y[H-1,:,:] + S[iv_rb XOR K2[H-1,:,:]]) mod 256
     Với r = H-2..0: Y[r,:,:] <- (Y[r,:,:] + S[Y[r+1,:,:] XOR K2[r,:,:]]) mod 256
  6. // Lượt 4: Cột ngược (W-1 -> 0)
     Y[:,W-1,:] <- (Y[:,W-1,:] + S[iv_cb XOR K3[:,W-1,:]]) mod 256
     Với c = W-2..0: Y[:,c,:] <- (Y[:,c,:] + S[Y[:,c+1,:] XOR K3[:,c,:]]) mod 256
  7. Trả về Y

Algorithm C4: Diffuse2D_Inv(Y: [H, W, C], KS: [H, W, C], rc: 4 B, ivm: 4 B)
  1. Tái tạo K0, K1, K2, K3 và iv_rf, iv_cf, iv_rb, iv_cb giống bước 1 của C3; X <- copy(Y)
  2. // Đảo Lượt 4 (vector hóa 1 bước, dùng lát cắt Y đã biết)
     X[:, 0:W-1, :] <- (X[:, 0:W-1, :] - S[X[:, 1:W, :] XOR K3[:, 0:W-1, :]]) mod 256
     X[:, W-1, :]   <- (X[:, W-1, :]   - S[iv_cb        XOR K3[:, W-1, :]])   mod 256
  3. // Đảo Lượt 3
     X[0:H-1, :, :] <- (X[0:H-1, :, :] - S[X[1:H, :, :] XOR K2[0:H-1, :, :]]) mod 256
     X[H-1, :, :]   <- (X[H-1, :, :]   - S[iv_rb        XOR K2[H-1, :, :]])   mod 256
  4. // Đảo Lượt 2
     X[:, 1:W, :]   <- (X[:, 1:W, :]   - S[X[:, 0:W-1, :] XOR K1[:, 1:W, :]]) mod 256
     X[:, 0, :]     <- (X[:, 0, :]     - S[iv_cf          XOR K1[:, 0, :]])   mod 256
  5. // Đảo Lượt 1
     X[1:H, :, :]   <- (X[1:H, :, :]   - S[X[0:H-1, :, :] XOR K0[1:H, :, :]]) mod 256
     X[0, :, :]     <- (X[0, :, :]     - S[iv_rf          XOR K0[0, :, :]])   mod 256
  6. Trả về X

Algorithm C5: Petri-AEAD SIV Encrypt & Decrypt (M3 thống nhất; M2 chạy từng kênh độc lập khi C=3)
  Encrypt(K_master: 32 B, N: 16 B, P: [H, W, C], variant_id):
    1. AD       <- pack("PAE1", ver=1, variant_id, C, flags=0, H, W)        // 12 byte
       PRK_root <- HKDF-Extract(salt="Petri-AEAD-v1", IKM=K_master)
       K_mac    <- HKDF-Expand(PRK_root, "petri-aead/v1/mac", 32)
    2. T        <- HMAC-SHA256(K_mac, AD || N || bytes(P))                   // SIV Tag 32 byte
    3. PRK_sess <- HKDF-Extract(salt=N || T, IKM=K_master)
       K_petri  <- HKDF-Expand(PRK_sess, "petri-aead/v1/petri" || AD, 64)
       K_perm   <- HKDF-Expand(PRK_sess, "petri-aead/v1/perm"  || AD, 32)
       K_diff   <- HKDF-Expand(PRK_sess, "petri-aead/v1/diff"  || AD, 32)
       (rc1, rc2, dc1, dc2, ivm1, ivm2) <- cắt K_diff thành (4B, 4B, 8B, 8B, 4B, 4B)
    4. Net      <- Build_RC_SPN(K_petri, d, C_max)
       KS       <- reshape(RC_SPN_Keystream(Net, H*W*C, warmup_steps), (H, W, C))
       KS_rev   <- KS[::-1, ::-1, :]                                         // Đảo không gian 0 chi phí
       perm     <- DerivePermImage(K_perm, H*W*C)                            // M3: chéo toàn bộ H*W*C
    5. // Lõi EncCore thuận nghịch 2 vòng kẹp hoán vị toàn cục
       X <- P XOR KS
       if (variant_id == M3 and C == 3): X <- CrossChannelMix_Fwd(X, KS, dc1)
       X <- Diffuse2D_Fwd(X, KS, rc1, ivm1)
       X <- reshape(flatten(X)[perm], (H, W, C))
       if (variant_id == M3 and C == 3): X <- CrossChannelMix_Fwd(X, KS_rev, dc2)
       C <- Diffuse2D_Fwd(X, KS_rev, rc2, ivm2)
    6. Trả về AD || N || bytes(C) || T

  Decrypt(K_master: 32 B, packet: bytes):
    1. Kiểm tra len(packet) >= 60; tách AD (12 B), N (16 B), T (32 B cuối), C_bytes (phần giữa).
       Giải mã AD -> (magic, ver, variant_id, C, flags, H, W).
       Nếu magic != "PAE1" hoặc ver != 1 hoặc len(C_bytes) != H*W*C: ném AuthenticationError.
    2. Tái dẫn xuất K_mac, PRK_sess, K_petri, K_perm, K_diff, KS, KS_rev, perm, inv_perm từ (K_master, AD, N, T).
    3. // Lõi DecCore vào bộ đệm nội bộ P' (TUYỆT ĐỐI chưa trả ra người gọi)
       X <- Diffuse2D_Inv(reshape(C_bytes, (H, W, C)), KS_rev, rc2, ivm2)
       if (variant_id == M3 and C == 3): X <- CrossChannelMix_Inv(X, KS_rev, dc2)
       X <- reshape(flatten(X)[inv_perm], (H, W, C))
       X <- Diffuse2D_Inv(X, KS, rc1, ivm1)
       if (variant_id == M3 and C == 3): X <- CrossChannelMix_Inv(X, KS, dc1)
       P' <- X XOR KS
    4. T' <- HMAC-SHA256(K_mac, AD || N || bytes(P'))
    5. Nếu not constant_time_compare(T, T'):
         xóa bộ đệm P'; ném AuthenticationError("AEAD tag verification failed")
    6. Trả về P'
```

*(Ghi chú cho biến thể đối chứng **`M2` trên ảnh màu RGB (`C = 3`)**: `M2` chạy độc lập từng kênh $c \in \{0, 1, 2\}$ theo đúng cấu trúc Algorithm C5 với `C = 1`, bỏ qua `CrossChannelMix`, nhằm cô lập định lượng nhược điểm "channel-wise" mà `tyag019` đề xuất ở mục Future work trang 17.)*

---

### 5.3. Chứng minh đại số 4 định lý cốt lõi (Chứng minh hộp trắng trước khi lập trình)

#### Định lý 1 — Bảo toàn kép (T-conservation & P-balance), Không tự khuyên và Liên thông mạnh của `RC-SPN`
*Với mọi bậc thưa chẵn $d \in \{4, 8\}$ và mọi khóa 64 byte $K_{\text{petri}}$, mạng `RC-SPN` xây bởi Algorithm A1 thỏa mãn đồng thời:*
1. $\forall t \in \{0, \dots, 255\}:\; \sum_{p} I_{p,t} = \sum_{p} O_{t,p} = d$ và $\text{Pre}(t) \cap \text{Post}(t) = \emptyset$.
2. $\forall p \in \{0, \dots, 255\}:\; \sum_{t} I_{p,t} = \sum_{t} O_{t,p} = d$ *(dòng ròng cân bằng tuyệt đối $\Delta_p = 0$ tại mọi vị trí)*.
3. Đồ thị vị trí – chuyển tiếp vô hướng cảm sinh liên thông hoàn toàn qua toàn bộ `256` vị trí.

**Chứng minh:**
1. Bởi Bước 2–3 của Algorithm A1, $A$ gồm $d$ phần tử phân biệt, $B$ gồm $d$ phần tử phân biệt và $A \cap B = \emptyset$. Vì $\pi_P$ là song ánh trên $\mathbb{Z}_{256}$ nên với mọi cặp $k \in \{0, \dots, 127\}$, tập $U_k = \{\pi_P((2\pi_{\text{pair}}(k) + a) \bmod 256) : a \in A\}$ và $V_k = \{\pi_P((2\pi_{\text{pair}}(k) + b) \bmod 256) : b \in B\}$ có đúng $\lvert U_k \rvert = \lvert V_k \rvert = d$ và $U_k \cap V_k = \emptyset$. Do $\text{Pre}(2k) = \text{Post}(2k+1) = U_k$ và $\text{Post}(2k) = \text{Pre}(2k+1) = V_k$, mọi chuyển tiếp có đúng $d$ cung vào đơn vị, $d$ cung ra đơn vị và không có cung tự khuyên.
2. Xét bất kỳ vị trí $p \in \{0, \dots, 255\}$ và đặt $x = \pi_P^{-1}(p)$. Một chỉ số cặp $k$ thỏa $p \in U_k$ khi và chỉ khi tồn tại $a \in A$ sao cho $2\pi_{\text{pair}}(k) \equiv x - a \pmod{256}$. Phương trình này có nghiệm duy nhất $k \in \{0, \dots, 127\}$ (vì $\pi_{\text{pair}}$ là song ánh) khi và chỉ khi $x - a$ chẵn, tức $a$ cùng tính chẵn lẻ với $x$. Do cả $A$ lẫn $B$ đều có đúng $h = d/2$ phần tử chẵn và $h = d/2$ phần tử lẻ, nên bất kể $x$ chẵn hay lẻ, $p$ luôn thuộc đúng $d/2$ tập $U_k$ và đúng $d/2$ tập $V_k$. Do mỗi cặp $(2k, 2k+1)$ đổi vai trò $U_k \leftrightarrow V_k$:
   $$\sum_{t=0}^{255} I_{p,t} = \#\{k : p \in U_k\} + \#\{k : p \in V_k\} = \frac{d}{2} + \frac{d}{2} = d, \qquad \sum_{t=0}^{255} O_{t,p} = \#\{k : p \in V_k\} + \#\{k : p \in U_k\} = d.$$
3. Đặt $a_e = A[0], b_e = B[0]$ (chẵn) và $a_o = A[h], b_o = B[h]$ (lẻ). Bước 4 bảo đảm $\Delta = (b_o - a_o) + (b_e - a_e) \equiv 2 \pmod 4$. Mọi đỉnh có chỉ số gốc chẵn $2u$ nối tới đỉnh lẻ $2u - a_e + b_o$ (qua cặp có gốc $2u - a_e$), rồi nối tiếp tới đỉnh chẵn $2u - a_e + b_o - a_o + b_e = 2u + \Delta \pmod{256}$. Vì $\Delta / 2$ lẻ nên $\gcd(\Delta / 2, 128) = 1$, suy ra toàn bộ `128` vị trí chỉ số chẵn nằm trên một chu trình đơn liên thông; mỗi vị trí chỉ số lẻ $2v + 1$ lại nối trực tiếp trong 1 bước tới vị trí chẵn $2v + 1 - a_o + b_e$. Vì mọi chuyển tiếp đều thuận nghịch, toàn bộ `256` vị trí tạo thành một thành phần liên thông duy nhất. $\blacksquare$

#### Định lý 2 — Bất biến tổng token (`drift = 0`) & Chặn biên tuyệt đối ($0 \le M_s(p) \le C_{\max}$)
*Với mọi bước $s \ge 0$ trong Algorithm A2:*
$$\sum_{p=0}^{255} M_s(p) = 128 \cdot C_{\max} \quad \text{và} \quad \forall p \in \{0, \dots, 255\}:\; 0 \le M_s(p) \le C_{\max}.$$

**Chứng minh:** Tại $s = 0$, Bước 6 của Algorithm A1 ghép 128 cặp rời nhau $(v, C_{\max} - v)$ với $v \in \{1, \dots, C_{\max} - 1\}$, do đó $\sum_p M_0(p) = 128 C_{\max}$ và $1 \le M_0(p) \le C_{\max} - 1$. Giả sử tính chất đúng tại bước $s$. Chuyển tiếp $t$ chỉ được bắn nếu $t \in T_{\text{enabled}}(M_s)$, tức $\forall p \in \text{Pre}(t),\; M_s(p) \ge 1$ và $\forall q \in \text{Post}(t),\; M_s(q) \le C_{\max} - 1$. Vì $\text{Pre}(t) \cap \text{Post}(t) = \emptyset$ (Định lý 1), sau khi trừ `1` tại $d$ vị trí $\text{Pre}(t)$ và cộng `1` tại $d$ vị trí $\text{Post}(t)$:
- Mọi $p \in \text{Pre}(t)$ có $M_{s+1}(p) = M_s(p) - 1 \in [0, C_{\max} - 1]$.
- Mọi $q \in \text{Post}(t)$ có $M_{s+1}(q) = M_s(q) + 1 \in [1, C_{\max}]$.
- $\sum_p M_{s+1}(p) = \sum_p M_s(p) - d + d = 128 \cdot C_{\max}$.
Theo quy nạp, tổng token bảo toàn tuyệt đối (`drift = 0`) và không bao giờ tràn `uint8` (vì $C_{\max} \le 31 < 255$). $\blacksquare$

#### Định lý 3 — Bất khả tắc nghẽn đại số (`halts = 0`) & Cân bằng chi tiết chống phân cực vị trí
*Trong Algorithm A2:*
1. Với mọi bước $s \ge 0$, $\lvert T_{\text{enabled}}(M_s) \rvert \ge 1$ tuyệt đối — mạng `RC-SPN` **không bao giờ rơi vào trạng thái `halt`**.
2. Dưới chọn đều $t \sim \text{Uniform}(T_{\text{enabled}}(M_s))$, phân phối dừng trên không gian trạng thái đạt được là $\pi(M) = \frac{\lvert T_{\text{enabled}}(M) \rvert}{\sum_{M'} \lvert T_{\text{enabled}}(M') \rvert}$.

**Chứng minh:**
1. *Quy nạp theo $s$:* Tại $s = 0$, $1 \le M_0(p) \le C_{\max} - 1$ với mọi $p$, nên mọi chuyển tiếp đều khả dụng: $\lvert T_{\text{enabled}}(M_0) \rvert = 256 \ge 1$. Giả sử tại bước $s$, chuyển tiếp $t \in T_{\text{enabled}}(M_s)$ được bắn tạo ra $M_{s+1}$. Xét chuyển tiếp đối ngẫu $\bar{t} = t \oplus 1$ (có $\text{Pre}(\bar{t}) = \text{Post}(t)$ và $\text{Post}(\bar{t}) = \text{Pre}(t)$). Theo chứng minh Định lý 2:
   $$\forall q \in \text{Pre}(\bar{t}) = \text{Post}(t),\; M_{s+1}(q) \ge 1 \quad \text{và} \quad \forall p \in \text{Post}(\bar{t}) = \text{Pre}(t),\; M_{s+1}(p) \le C_{\max} - 1.$$
   Suy ra $\bar{t} \in T_{\text{enabled}}(M_{s+1})$, tức $\lvert T_{\text{enabled}}(M_{s+1}) \rvert \ge 1$ với mọi $s \ge 0$.
2. *Cân bằng chi tiết Kolmogorov:* Với mọi cặp trạng thái kề nhau $M \xrightarrow{t} M'$, chiều ngược $M' \xrightarrow{\bar{t}} M$ luôn tồn tại duy nhất qua đối ngẫu $\bar{t}$. Xác suất chuyển $P(M \to M') = 1 / \lvert T_{\text{enabled}}(M) \rvert$ và $P(M' \to M) = 1 / \lvert T_{\text{enabled}}(M') \rvert$ thỏa mãn phương trình cân bằng chi tiết:
   $$\pi(M)\,P(M \to M') = \frac{\lvert T_{\text{enabled}}(M) \rvert}{Z} \cdot \frac{1}{\lvert T_{\text{enabled}}(M) \rvert} = \frac{1}{Z} = \pi(M')\,P(M' \to M).$$
   Hệ số tỷ lệ $\pi(M) \propto \lvert T_{\text{enabled}}(M) \rvert$ gán trọng số dừng lớn nhất cho các trạng thái không phân cực (nơi ít vị trí chạm biên `0` hay $C_{\max}$) và đẩy lùi tự nhiên các trạng thái gần cạn kiệt. *(Kiểm chứng toán học độc lập trước lập trình trên `200.000` bước × 3 khóa cho thấy: `drift = 0`, `halts = 0`, `sat_256 = 0`; ở `d = 4, C_max = 15`: $\lvert T_{\text{enabled}} \rvert = 164{,}74 \pm 12{,}62$, entropy phân bố token đạt `3,935 / 4,000` bit; ở `d = 8, C_max = 15`: $\lvert T_{\text{enabled}} \rvert = 110{,}94 \pm 17{,}19$, entropy đạt `3,932 / 4,000` bit.)* $\blacksquare$

#### Định lý 4 — Tính khả nghịch chính xác từng bit của `EncCore` / `DecCore` và `Petri-AEAD`
*Với mọi ảnh đầu vào $P \in \mathbb{Z}_{256}^{H \times W \times C}$, mọi khóa $K_{\text{master}} \in \{0,1\}^{256}$ và mọi nonce $N \in \{0,1\}^{128}$, hàm `Decrypt` trong Algorithm C5 khôi phục chính xác tuyệt đối $P' = P$ (`MSE = 0`) và vượt qua xác thực Tag.*

**Chứng minh:** Gọi $f_1, f_2, f_3, f_4, f_5$ lần lượt là các toán tử Whitening XOR, `CrossChannelMix_Fwd`, `Diffuse2D_Fwd`, `Perm` và vòng 2 tương ứng trong `EncCore`. Do `Decrypt` nhận đúng bộ `(AD, N, T)` từ gói tin không bị sửa đổi và mọi KDF/RC-SPN/Perm đều tất định tuyệt đối, bộ khóa phiên `(K_mac, KS, KS_rev, perm, rc1, rc2, dc1, dc2, ivm1, ivm2)` sinh ra ở `Decrypt` trùng từng bit với `Encrypt`. Ta kiểm chứng từng toán tử ngược trên vành $\mathbb{Z}_{256}$:
1. **Whitening XOR:** $(P \oplus KS) \oplus KS = P$.
2. **`CrossChannelMix_Inv` (Algorithm C2):** Bước 5 của C1 cập nhật $R'' = (R' + \phi_4(G', B')) \bmod 256$ trong đó $\phi_4$ chỉ phụ thuộc $(G', B')$ không đổi ở bước 5; do đó Bước 2 của C2 tính $(R'' - \phi_4(G', B')) \bmod 256 = R'$ chính xác trên $\mathbb{Z}_{256}$. Lần lượt áp dụng đẳng thức $((a + b) \bmod 256 - b) \bmod 256 = a$ cho Bước 3 (khôi phục $B$ từ $R', G'$), Bước 4 (khôi phục $G$ từ $R', B$) và Bước 5 (khôi phục $R$ từ $G, B$) thu lại đúng bộ $(R, G, B)$.
3. **`Diffuse2D_Inv` (Algorithm C4):** Xét Lượt 4 (Cột ngược) của C3: với mọi $c \in \{0, \dots, W - 2\}$, $Y[:, c, :] = (Y_{\text{in}}[:, c, :] + S[Y[:, c + 1, :] \oplus K_3[:, c, :]]) \bmod 256$. Vì số hạng trừ chỉ phụ thuộc cột kế phải $Y[:, c + 1, :]$ vốn đã nằm sẵn trong đầu ra $Y$, phép trừ đồng thời Bước 2 của C4 khôi phục chính xác toàn bộ $Y_{\text{in}}[:, 0:W-1, :]$ rồi khôi phục cột biên $W - 1$ bằng `iv_cb`. Chứng minh hoàn toàn tương tự cho Lượt 3 (Hàng ngược), Lượt 2 (Cột xuôi) và Lượt 1 (Hàng xuôi).
4. **Hoán vị $\Pi$:** Vì `perm` là một song ánh trên $\{0, \dots, L-1\}$ với `inv_perm[perm[i]] = i`, toán tử `flatten(X)[inv_perm]` đảo ngược chính xác `flatten(X)[perm]`.
5. **Xác thực Tag:** Từ (1)–(4) suy ra $P' \equiv P$ từng byte, do đó $T' = \text{HMAC-SHA256}(K_{\text{mac}}, AD \,\|\, N \,\|\, P') \equiv T$, kiểm tra hằng thời gian trả về `True` và hàm trả ra đúng $P$. $\blacksquare$

---

## Phần 6: Bảng kiểm toán bảo mật & Săn phản ví dụ trên lý thuyết (`security-audit`)

Bảng 6.1 ghi nhận kết quả rà soát hộp trắng (*guidance-mode security audit*) cho 9 kịch bản tấn công và biên cực đoan ngay trên đặc tả giả mã trước khi chuyển sang bước cài đặt.

| STT | Kịch bản đối kháng / Phản ví dụ mục tiêu | Điểm yếu ở `tyag019` (`M0`) | Cơ chế phòng vệ trên đặc tả `Petri-AEAD` (`M2` / `M3`) | Kết quả kiểm toán lý thuyết & Nguy cơ còn lại |
| :---: | --- | --- | --- | --- |
| **1** | **Lật 1 bit tại pixel đầu `(0, 0)` (cố định $K, N$)** | Trượt UACI (`0,196%`) do phản hồi XOR giữ nguyên độ lệch tuyến tính `1` bit. | Lớp 1 (SIV): `T` đổi `~50%` bit $\to$ `PRK_sess`, `KS`, `perm` mới hoàn toàn. Lớp 2 (`EncCore` khóa cứng `KS`): lượt Hàng xuôi + Cột xuôi lan phủ `100%` ảnh ngay từ Vòng 1. | **Đạt (không điểm mù).** |
| **2** | **Lật 1 bit tại pixel góc cuối `(H-1, W-1)` (cố định $K, N$)** | `NPCR = 0,0015%` (`1/65.536` pixel) — điểm mù tuyệt đối của chuỗi 1 chiều. | Lớp 1 (SIV): `T` đổi hoàn toàn. Lớp 2 (`EncCore` khóa cứng `KS`): Vòng 1 Hàng ngược + Cột ngược lan từ `(H-1, W-1)` về `(0, 0)`, tiếp theo hoán vị $\Pi$ đẩy góc `(H-1, W-1)` vào trong nội ảnh và Vòng 2 lan phủ lại cả vị trí gốc `(H-1, W-1)`. | **Đạt (đóng kín điểm mù góc cuối).** |
| **3** | **Lật 1 bit tại byte cuối kênh B `(H-1, W-1, 2)` trên `all-zero` RGB (bẫy Alfarajat 2026)** | Không hỗ trợ RGB; bản *channel-wise* (`M2`) để `NPCR_R = 0%`, `NPCR_G = 0%`. | Ở `M3`: Bước 2–5 của `CrossChannelMix_Fwd` lan ngay 1 bit từ $B \to R' \to G' \to B' \to R''$ sang **cả 3 kênh** ngay tại điểm ảnh đó trước khi khuếch tán 2D và hoán vị $H \times W \times 3$. Kiểm chứng toán học độc lập với **dòng khóa khóa cứng** trên `all-zero` cho `R: 99,59%/33,41%`, `G: 99,58%/33,46%`, `B: 99,65%/33,56%`, `BER ≈ 50,0%`. | **Đạt (kháng cả ở mức `EncCore` độc lập lẫn toàn hệ `SIV`).** |
| **4** | **Ảnh biên đồng nhất `all-zero` / `all-255` & `checkerboard`** | Chưa từng kiểm thử (`G15`); nếu bỏ `KS`, vùng phẳng lặp mẫu. | Làm trắng $P \oplus KS$ phá hủy ngay tính phẳng trước khi qua `AES S-box` và chuỗi cộng modulo 256; không tồn tại điểm bất động chung cho mọi $(K, N)$. | **Đạt (kiểm chứng định lượng trên tập `T4` ở Bước 7).** |
| **5** | **Đường sai phân triệt tiêu 2 pixel liền kề `(r, c)` và `(r, c+1)`** | Với XOR tuyến tính, lật cùng bit tại hai pixel kề nhau triệt tiêu `100%` sai phân phía sau (`NPCR = 2/L`). | Lớp 1 (SIV): bất kỳ sửa đổi nào sinh `T` độc lập. Lớp 2 (`EncCore` khóa cứng `KS`): ngay cả khi kẻ tấn công chọn được $\Delta x_{r,c+1}$ để hủy một bước tiến cục bộ, sai phân $\Delta y_{r,c} \neq 0$ vẫn truyền ngược ở Lượt Hàng/Cột ngược, bị xé tách bởi hoán vị bí mật $\Pi$ rồi khuếch tán toàn ảnh ở Vòng 2. | **Đạt (không tồn tại triệt tiêu toàn cục).** |
| **6** | **Tấn công KPA / CPA ép tái sử dụng Nonce (`N1 = N2`)** | Lộ **`100%`** dòng khóa $K$ (`MSE = 0,0`) chỉ từ 1 cặp $(P_1, C_1)$ hoặc 1 ảnh `all-zero`. | Với mọi $P_1 \neq P_2$: $T_1 = \text{HMAC}(K_{\text{mac}}, AD \,\|\, N \,\|\, P_1) \neq T_2$ (xác suất va chạm $2^{-256}$) $\implies$ `PRK_sess_1` và `PRK_sess_2` độc lập tính toán, triệt tiêu hoàn toàn KPA/CPA trùng nonce (`0%` khôi phục). | **Đạt theo chuẩn RFC 5297.** *Ghi nhận minh bạch:* nếu $P_1 \equiv P_2$ từng bit và trùng $(K, N, AD)$, bản mã giống nhau chỉ lộ quan hệ bằng nhau. |
| **7** | **Giả mạo 1 bit trên `AD`/`N`/`C`/`T` & vá 64 byte tổng XOR = 0** | `0,0%` từ chối; sửa 1 byte chỉ sai 2 pixel; vá 64 byte XOR=0 gây `0` nhiễu ngoài đoạn. | `Decrypt` kiểm tra độ dài gói, tái tính $T'$ trên toàn bộ `(AD \|\| N \|\| P')` và so sánh hằng thời gian `compare_digest(T, T')` **trước khi xuất bản rõ**. Bất kỳ thay đổi nào cũng làm sai lệch $P'$ hoặc đầu vào MAC $\to$ `REJECT` với xác suất $1 - 2^{-256}$. | **Đạt (`100%` từ chối giả mạo, không rò rỉ bản rõ chưa xác thực).** |
| **8** | **Khóa liên quan $(K \oplus \Delta, N \oplus \Delta)$ & Sụp đổ entropy hạt giống** | $(M_0 \oplus \Delta, N \oplus \Delta)$ sinh keystream trùng `100%`; `seed = sum(M_temp)` tụt còn `10,24` bit. | Loại bỏ hoàn toàn XOR trộn khóa–nonce và phép lấy tổng; mọi khóa con đi qua `HKDF-Extract` / `HKDF-Expand` (dựa trên PRF `HMAC-SHA256`) và bộ chọn `SHA-256-CTR` đủ `256` bit. | **Đạt (triệt tiêu đồng thời 4 lỗi XOR khởi tạo và `G8`, `G9`).** |
| **9** | **Rủi ro triển khai thực tế (Kênh kề thời gian bộ nhớ đệm & Độ lớn ảnh)** | Không có phân tích biên kỹ thuật. | `compare_digest` hằng thời gian bảo vệ bước kiểm tra MAC; giới hạn kích thước ảnh `H, W <= 65.535` kiểm tra tường minh qua trường `uint16` của `AD`. | **Lưu ý giới hạn minh bạch:** tra bảng `AES_SBOX` trong Python thuần không phải hằng thời gian phần cứng chống tấn công cache-timing; cần ghi nhận trong mục Giới hạn của báo cáo cuối kỳ. |

---

## Phần 7: Ranh giới bàn giao sang Bước 4, Bước 5, Bước 6 và Bước 7

Bản đặc tả này khóa cứng ranh giới kỹ thuật cho 4 bước tiếp theo trong pipeline (mọi mã nguồn thực nghiệm chỉ triển khai trong notebook `.ipynb` trên Google Colab Pro+ theo quy ước dự án):

- **Bàn giao sang [Bước 4](../pineline/04_buoc4_du_lieu_tien_xu_ly_va_truc_quan.md) (`notebooks/03_dataset_preparation_and_eda.ipynb`):** Chuẩn hóa 4 tập `Frozen Test Set` (`T1–T4`) và tách riêng tập `Dev / Calibration` (`4–6` ảnh độc lập gồm ảnh xám, ảnh RGB và ảnh biên `all-zero` riêng biệt), kiểm toán trùng lặp SHA-256 + pHash và lưu manifest khóa hash.
- **Bàn giao sang [Bước 5–6](../pineline/06_buoc6_thiet_lap_va_khoa_nguong_van_hanh.md) (`notebooks/04_models_metrics_and_dev_calibration.ipynb`):** Cài đặt đúng giả mã Phần 5 cho `M0`, `M0-Counter`, `M1`, `M2`, `M3` cùng 3 chuẩn công nghiệp (`AES-256-CTR`, `AES-256-GCM`, `ChaCha20-Poly1305`) và 1–2 hệ mã ảnh học thuật; chạy hiệu chỉnh chỉ trên `Dev Set` để chốt 1 bộ siêu tham số duy nhất $(d \in \{4, 8\},\; C_{\max} \in \{7, 11, 15, 31\},\; \text{warmup\_steps} \in \{32, 64, 128\})$; chạy PASS `100%` bộ `assert` self-test (bao gồm kiểm chứng thực tế `EncCore` khóa cứng `KS` và `0` sai số giải mã) rồi đóng băng vào `configs/frozen_protocol.json` + tag Git `protocol-frozen-v1`.
- **Bàn giao sang [Bước 7](../pineline/07_buoc7_thuc_nghiem_ablation_va_so_sanh_baseline.md) (`notebooks/05_final_benchmark_and_verification.ipynb`):** Chạy duy nhất một lần theo cấu hình đã đóng băng trên toàn bộ `T1–T4`, thực thi NIST STS 2.1.2 tầng 2 mã C gốc trên Linux Colab, đo `30` vòng timing luân phiên đơn luồng trên cùng 1 phiên runtime và kiểm toán độc lập đạt `0 mismatches`.

---

## Phần 8: Checklist hoàn thành Bước 3

- [x] Đã kiểm chứng toàn diện định hướng [03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md](../pineline/03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md) với bằng chứng Bước 2 và hiệu chỉnh kịp thời 5 điểm cốt lõi (`RC-SPN` thuận nghịch có dung lượng, xử lý cả 2 vị trí XOR, phòng vệ 2 lớp trước Alfarajat 2026, chuẩn hóa phân hoạch `19/4`, ranh giới Ablation 1 biến/nấc).
- [x] Đã phân tách không trùng lặp, không bỏ sót `23/23` khoảng trống (`G1–G23`) thành `19` cốt lõi + `4` giới hạn/tương lai (sửa lỗi gắn nhầm nhãn `G23` ở bản nháp).
- [x] Đã viết rõ ánh xạ *"hiệu chuẩn xác suất $\to$ kiểm định thống kê tầng 2"* và *"giải trình quyết định $\to$ phân tích đại số hộp trắng + săn phản ví dụ"*.
- [x] Đã hoàn thiện sơ đồ kiến trúc tổng thể (`Petri-AEAD`), đặc tả gói bản mã mức byte (`+60 B`), bảng Ablation 5 biến thể và giả mã toán học đầy đủ cho cả `M0`, `M0-Counter`, `M1`, `M2`, `M3`.
- [x] Đã chứng minh đại số trên giấy 4 định lý cốt lõi: bảo toàn kép (T-conservation & P-balance + liên thông mạnh), bất biến tổng token & chặn biên, bất khả tắc nghẽn (`halts = 0`) + cân bằng chi tiết Kolmogorov, và tính khả nghịch chính xác từng bit của `EncCore` / `DecCore` / `SIV-AEAD`.
- [x] Đã hoàn tất bảng kiểm toán bảo mật & săn phản ví dụ lý thuyết cho 9 kịch bản biên và tấn công (kể cả pixel cuối, kênh cuối trên `all-zero` khi khóa cứng dòng khóa).
- [x] Mỗi câu hỏi nghiên cứu `RQ1–RQ4` đều gắn trực tiếp với bộ tiêu chí Pass/Fail định lượng rõ ràng.
