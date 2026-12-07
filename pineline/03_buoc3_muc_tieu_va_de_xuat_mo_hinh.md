# Bước 3: Đặt Mục Tiêu Nghiên Cứu, Đề Xuất Kiến Trúc Mô Hình & Khung Kiểm Chứng

> **Yêu cầu từ bài giảng của thầy:** Từ danh sách toàn bộ khoảng trống, đặt ra mục tiêu rõ ràng cho bài gồm: (1) Đề xuất mô hình, (2) Xây dựng bộ dữ liệu, (3) Đánh giá công bằng, hiệu chuẩn xác suất và giải trình quyết định, (4) Kiểm chứng Ablation và độ ổn định.

## Skill & Công cụ phù hợp cho Bước 3

| Skill / Công cụ | Phạm vi | Cách áp dụng tại Bước 3 |
| --- | --- | --- |
| **`security-audit`** *(Trọng tâm)* | Hệ thống | Phản biện thiết kế mật mã 3 tầng (`M1` Petri thưa bảo toàn token + HKDF, `M2` khuếch tán 2 chiều + SIV/AEAD, `M3` liên kênh RGB) ngay trên giả mã để phát hiện sớm rủi ro triệt tiêu sai phân hoặc rò rỉ khóa trước khi lập trình. |
| **`brainstorming`** + **`writing-plans`** | Hệ thống | Chốt các quyết định kiến trúc (bậc thưa $d$, chọn SIV vs Encrypt-then-MAC, cơ chế trộn R–G–B) và lập kế hoạch ranh giới sạch sẽ giữa 5 biến thể Ablation (`M0 → M3`). |
| **`scientific-writing`** | Nội bộ (`.agents/skills/`) | Trình bày chặt chẽ 4 mục tiêu nghiên cứu, 4 câu hỏi `RQ1–RQ4`, tiêu chí Pass/Fail định lượng và phần giải trình ánh xạ phương pháp luận sang mật mã học. |

---

## 1. Phân tách phạm vi giải quyết (18 khoảng trống cốt lõi vs 5 khoảng trống tương lai)

Từ danh sách đầy đủ `G1–G23` ở Bước 2, chốt phạm vi giải quyết minh bạch để bài vừa đủ sâu, vừa khả thi để tự cài đặt và kiểm chứng 100%:

- **Giải quyết trực tiếp (18 khoảng trống):**
  - *Trục kiến trúc & bảo mật (10):* `G1, G2, G3, G4` (khuếch tán vi sai, chống CPA/KPA, AEAD chống giả mạo, liên kết bản rõ); `G6, G8, G9, G10` (Petri net thưa bảo toàn token, KDF 256-bit, thu gọn khóa còn 32 byte, tách bạch đóng góp Petri vs SHA-256); `G11, G12` (trích xuất đủ 32 byte/bước & cập nhật tăng dần tăng tốc).
  - *Trục dữ liệu & mở rộng (2):* `G14` (mở rộng ảnh màu RGB có liên kết liên kênh R–G–B), `G15` (ảnh biên cực đoan).
  - *Trục phương pháp luận & đối sánh (6):* `G17, G18, G19, G20, G21, G22` (tái lập xác định, chuẩn vi sai cố định nonce, NIST tầng 2, $\chi^2$, LSE, so sánh cùng phần cứng với AES-256-CTR/GCM & ChaCha20-Poly1305).
- **Ghi nhận vào Giới hạn & Hướng phát triển tương lai (5 khoảng trống):**
  - `G5` *(chứng minh quy giảm an toàn hình thức — vẫn đo định lượng độ nhạy khóa trên $\ge 30$ khóa)*, `G7` *(chứng minh đồ thị khả đạt toàn cục về chu kỳ cực đại — vẫn thống kê tần suất halt thực nghiệm)*, `G13` *(tối ưu song song phần cứng FPGA/GPU/ASIC)*, `G16` *(mã hóa dung sai nén mất mát kết hợp FEC)*, `G23` *(mở rộng sang ảnh y tế 3D/DICOM 16-bit)*.

---

## 2. Bốn mục tiêu cốt lõi & 4 Câu hỏi nghiên cứu (`RQ1–RQ4`)

### 4 Mục tiêu bám đúng khung của thầy
1. **Mục tiêu 1 — Đề xuất kiến trúc mã hóa ảnh Petri Net cải tiến (`Petri-AEAD`):** Khắc phục đồng thời 3 điểm gãy của `tyag019` (trôi dương token & tốc độ chậm, phản hồi tuyến tính dễ bị vi sai/CPA/giả mạo, chỉ hỗ trợ ảnh xám).
2. **Mục tiêu 2 — Xây dựng bộ dữ liệu benchmark chuẩn hóa, đa nguồn & sạch:** Tích hợp tập gốc `tyag019` với các tập mở rộng (RGB, ảnh hiện đại, ảnh biên cực đoan), khóa hash SHA-256, khử trùng lặp 2 tầng và phân tầng tách biệt `Dev/Calibration` vs `Test`.
3. **Mục tiêu 3 — Thiết lập khung đánh giá công bằng, kiểm định thống kê nghiêm ngặt & giải trình hộp trắng:**
   - *Đánh giá công bằng:* Chạy mọi mô hình trên cùng phần cứng, cùng bộ dữ liệu, cùng module metric và cùng quy tắc đóng băng tham số trước khi vào `Test`.
   - *Tương đương "Hiệu chuẩn xác suất":* Kiểm định thống kê đầy đủ có mức ý nghĩa rõ ràng — **NIST SP 800-22 tầng 2** (Proportion + Uniformity $\chi^2$ trên 188 subtest), kiểm định hai phía **Wu et al. (2011)** cho NPCR/UACI, kiểm định **$\chi^2$ histogram** và **$(k, T_B)$-Local Shannon Entropy**.
   - *Tương đương "Giải trình quyết định":* Phân tích cơ chế **hộp trắng (white-box)** chứng minh đại số *tại sao* từng tầng biến đổi triệt tiêu sai phân/tương quan, kèm kiểm thử chủ động săn **phản ví dụ (counterexample audit)** (ví dụ thử lật bit cuối cùng ở từng kênh R/G/B để đảm bảo không tồn tại điểm mù khuếch tán).
4. **Mục tiêu 4 — Kiểm chứng Ablation & Độ ổn định:** Tách riêng đóng góp của từng mô-đun theo bậc thang `M0 → M0-Counter → M1 → M2 → M3` và kiểm tra độ ổn định qua nhiều khóa ($\ge 30$), nhiều vị trí bit ($100$), nhiều tập ảnh và nhiều lượt chạy ($\ge 30$ lượt timing).

### 4 Câu hỏi nghiên cứu (`RQ1–RQ4`)

| RQ | Khoảng trống | Câu hỏi nghiên cứu trọng tâm | Tiêu chí kiểm chứng định lượng (Pass/Fail) |
| --- | --- | --- | --- |
| **RQ1** | `G6, G8, G9, G10, G11, G12` | Thay khóa ma trận đặc bằng khóa 256-bit + KDF dẫn xuất mạng Petri thưa bảo toàn token, kết hợp trích xuất 32 byte/bước và cập nhật chuyển tiếp tăng dần có triệt tiêu trôi dương, giữ chuẩn NIST tầng 2 và tăng tốc mạnh so với `tyag019` không? | Khóa đúng **32 byte** (256 bit); tổng token không trôi qua $10^6$ bước; $|T_{\text{enabled}}|$ dao động thực chất (không bão hòa 256); đạt NIST tầng 2; tăng thông lượng tối thiểu **$\ge 50\times$** so với `tyag019` trên cùng Python; có đối chứng tách bạch với `Counter + SHA-256`. |
| **RQ2** | `G1, G2, G3, G4` | Thay phản hồi XOR 1 chiều bằng tầng hoán vị–khuếch tán phi tuyến 2 chiều gắn ngữ cảnh (bản rõ/nonce) + Encrypt-then-MAC (AEAD) có khắc phục thất bại vi sai cố định nonce, vô hiệu hóa KPA/CPA trùng nonce và loại bỏ malleability không? | 100 phép thử lật 1 bit **cùng khóa & cùng nonce** (gồm đầu/giữa/cuối): $\ge 95\%$ đạt chuẩn Wu et al. (2011) ($\alpha = 0{,}05$), BER $\approx 50\% \pm 1\%$; KPA/CPA trùng nonce khôi phục đúng **0%** (PSNR $< 10$ dB); **100%** phát hiện & từ chối trên 1.000 mẫu sửa đổi chủ động. |
| **RQ3** | `G14, G15, G20` | Cơ chế khuếch tán liên kênh có triệt tiêu đồng thời tương quan nội kênh (H/V/D) và liên kênh (R–G, G–B, R–B) trên ảnh RGB 24-bit, đồng thời duy trì tính ngẫu nhiên cục bộ & toàn cục trên ảnh biên cực đoan không? | Trên toàn bộ ảnh RGB & ảnh biên (`all-zero`, `all-255`, `checkerboard`, 2 mức xám): $\max|r| < 0{,}01$ cả nội kênh lẫn liên kênh; $\chi^2 < 293{,}25$ ($\alpha = 0{,}05$); đạt $(k, T_B)$-LSE; vi sai cố định nonce lật 1 bit ở bất kỳ kênh nào đều lan đều sang cả 3 kênh R, G, B (không có phản ví dụ kênh đứng yên). |
| **RQ4** | `G17, G18, G19, G21, G22` | Khi đo kiểm công bằng trên cùng phần cứng và đa tập dữ liệu, mô hình đề xuất đạt đánh đổi bảo mật–hiệu năng ra sao so với `tyag019` gốc, các hệ mã ảnh khác và 3 chuẩn công nghiệp (`AES-256-CTR`, `AES-256-GCM`, `ChaCha20-Poly1305`)? | Sai số tái lập bằng 0; đo $\ge 30$ lượt/cấu hình (báo cáo median, mean $\pm$ SD, 95% CI) về thông lượng MB/s, RAM đỉnh, overhead byte; định lượng trung thực khoảng cách tốc độ với AES-NI/ChaCha20 để xác định đúng vị thế ứng dụng. |

---

## 3. Quy trình thiết kế kiến trúc mô hình đề xuất (Làm rõ trước khi code)

### Việc 3.1: Thiết kế từng mô-đun kiến trúc (theo đúng bậc thang Ablation)

1. **Tầng 1 — Dẫn xuất khóa & Mạng Petri thưa bảo toàn token (phục vụ `M1` / RQ1):**
   - **Đầu vào:** Khóa chủ bí mật $K_{\text{master}}$ đúng **32 byte (256 bit)** + Nonce công khai $N$ (16 byte hoặc 24 byte) + Dữ liệu liên kết tùy chọn $AD$ (kích thước ảnh $H, W, C$, ID phiên).
   - **Dẫn xuất khóa (KDF):** Dùng `HKDF-SHA256` (hoặc `SHAKE256`) tách biệt domain separation để sinh các khóa con độc lập: $K_{\text{petri}}$, $K_{\text{perm}}$, $K_{\text{diff}}$, $K_{\text{mac}}$. (Khắc phục hoàn toàn `G8` và `G9` — không còn lưu ma trận 1 MB và không còn `seed = sum(M_temp)`).
   - **Mạng Petri thưa bảo toàn token (Conservative Sparse Petri Net):**
     - Mỗi chuyển tiếp $t \in \{0,\dots,255\}$ chỉ nối tới $d$ cung vào và $d$ cung ra (ví dụ $d \in \{4, 8\}$ — bậc thưa cố định), thỏa **bảo toàn chính xác tổng token**: $\sum_p I_{p,t} = \sum_p O_{t,p}$ (không tăng, không giảm tổng token → **triệt tiêu 100% hiện tượng trôi dương `G6`**).
     - Duy trì danh sách chuyển tiếp khả dụng theo **cập nhật tăng dần (incremental enabled-set)** dựa trên đồ thị kề (chỉ kiểm tra lại các transition lân cận của $2d$ place vừa thay đổi token thay vì quét $256 \times 256$ → giảm độ phức tạp mỗi bước từ $O(P \cdot T)$ xuống $O(d^2)$!).
     - **Trích xuất trọn vẹn đầu ra băm:** Lấy đủ **32 byte** từ mỗi lần `SHA-256(M_next || counter)` (hoặc `SHAKE256` cho khối lớn hơn), giảm số bước tiến hóa & số lần băm đi $32\times$ (`G11, G12`).
   - **Kiểm tra tách bạch (`M0-Counter`):** Thiết kế song song một biến thể thay hoàn toàn mạng Petri bằng bộ đếm tăng đơn thuần đưa qua cùng hàm băm SHA-256 để trả lời minh bạch `G10`.

2. **Tầng 2 — Hoán vị & Khuếch tán phi tuyến hai chiều gắn ngữ cảnh + AEAD (phục vụ `M2` / RQ2):**
   - **Liên kết khóa phiên theo ngữ cảnh / bản rõ (chống vi sai & chống trùng nonce):**
     - Chú ý kỹ về mặt mật mã học: nếu muốn **giải mã được mà không cần truyền thêm hash bản rõ nhạy cảm lộ thông tin**, cần phân tích cẩn thận hai cơ chế thiết kế:
       - *Cơ chế A (Khuếch tán 2 chiều thuận nghịch không rò rỉ — 2-Pass Reversible Nonlinear Diffusion / SPN + ARX):* Lượt xuôi (forward) từ $0 \to L-1$ và lượt ngược (backward) từ $L-1 \to 0$ dùng phép cộng modulo 256 kết hợp XOR, S-box/phép trộn phi tuyến (ARX) và hoán vị phụ thuộc khóa $K_{\text{perm}}$. Khi thay đổi 1 bit tại **bất kỳ vị trí nào** (kể cả byte cuối cùng $L-1$), lượt xuôi lan tới cuối và lượt ngược lập tức lan ngược từ cuối về byte $0$, phủ kín 100% ảnh mà **không cần lộ bất kỳ digest nào của bản rõ** và vẫn giải mã chính xác từng bit!
       - *Cơ chế B (Chống KPA/CPA khi cố ý ép trùng nonce — SIV / Synthetic IV):* Tính tag xác thực $T = \text{HMAC-SHA256}(K_{\text{mac}}, AD \,\|\, N \,\|\, P)$ (hoặc dùng khóa phụ dẫn xuất từ $T$) để khởi tạo dòng khóa cho phép mã hóa (theo nguyên lý **AES-SIV / RFC 5297** — *Nonce-Misuse-Resistant AEAD*!).
       - **Lợi thế vượt trội của kết hợp SIV + 2-Pass Nonlinear Diffusion:** (i) Miễn nhiễm **100%** với lỗi tái sử dụng nonce (2 bản rõ khác nhau dùng cùng nonce vẫn cho 2 keystream hoàn toàn độc lập → giải quyết triệt để `G1`, `G2`, `G4` ngay cả tại byte cuối cùng!); (ii) Tích hợp sẵn xác thực toàn vẹn AEAD chống giả mạo 100% (`G3`); (iii) Vẫn giữ nguyên tính tất định để phân tích hộp trắng. *(Lưu ý: cần ghi rõ trong tài liệu giải trình rằng SIV ẩn được nội dung khi trùng nonce cho 2 ảnh khác nhau, chỉ lộ duy nhất sự kiện 2 ảnh giống hệt nhau từng bit — đúng theo định nghĩa chuẩn RFC 5297).*

3. **Tầng 3 — Mở rộng liên kênh RGB (phục vụ `M3` / RQ3):**
   - Xử lý mảng ảnh màu RGB $(H, W, 3)$ trên **không gian liên kết chung** (xen kẽ/trộn 3 kênh trong phép hoán vị toàn cục và phép khuếch tán 2 chiều + trộn chéo bộ ba $(R, G, B)$ bằng ma trận MDS hoặc phép trộn khả nghịch theo pixel) để 1 bit thay đổi ở bất kỳ kênh nào (kể cả byte cuối của kênh G hay B) đều lan đồng đều sang **cả 3 kênh R, G, B** mà không tồn tại phản ví dụ triệt tiêu.

### Việc 3.2: Viết bản đặc tả giả mã (Specification) trước khi lập trình
Trước khi viết một dòng code thực nghiệm nào:
1. Viết đầy đủ giả mã cho cả 5 biến thể Ablation (`M0`, `M0-Counter`, `M1`, `M2`, `M3`).
2. Chứng minh bằng đại số tính **khả nghịch chính xác (exact invertibility)** của phép mã hóa và giải mã trên giấy trước khi code.
3. Kiểm tra lý thuyết xem có tồn tại **phản ví dụ triệt tiêu (cancellation counterexample)** nào ở biên (pixel đầu, pixel cuối, kênh R/G/B cuối, ảnh toàn 0) hay không.

---

## 4. Đầu ra bắt buộc của Bước 3 (Deliverables)

1. Tài liệu chốt **4 Mục tiêu nghiên cứu** và **4 Câu hỏi nghiên cứu (`RQ1–RQ4`)** kèm tiêu chí Pass/Fail cụ thể.
2. Sơ đồ kiến trúc tổng thể của mô hình đề xuất (`Petri-AEAD` / `M3`) và bảng ánh xạ 5 phiên bản Ablation (`M0`, `M0-Counter`, `M1`, `M2`, `M3`).
3. Giả mã toán học đầy đủ + chứng minh khả nghịch của từng mô-đun trước khi triển khai code.

---

## 5. Checklist hoàn thành Bước 3

- [ ] Đã phân tách không trùng lặp, không bỏ sót 23 khoảng trống thành 18 cốt lõi + 5 tương lai.
- [ ] Đã viết rõ phần ánh xạ *"hiệu chuẩn xác suất → kiểm định thống kê tầng 2"* và *"giải trình quyết định → phân tích hộp trắng + săn phản ví dụ"*.
- [ ] Đã chứng minh trên giấy tính bảo toàn token ($\sum I_{:,t} = \sum O_{t,:}$) và tính khả nghịch của tầng khuếch tán 2 chiều.
- [ ] Đã kiểm tra lý thuyết để chắc chắn thiết kế `M2`/`M3` không bị triệt tiêu sai phân ở pixel cuối hoặc kênh cuối.
- [ ] Mỗi câu hỏi nghiên cứu `RQ1–RQ4` đều gắn trực tiếp với ít nhất một ngưỡng kiểm chứng định lượng cụ thể.
