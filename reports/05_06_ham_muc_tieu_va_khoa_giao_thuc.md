# Báo Cáo Bước 5 & Bước 6: Hệ Hàm Mục Tiêu 4 Trụ Cột, Cài Đặt 9 Mô Hình & Khóa Giao Thức Vận Hành (`protocol-frozen-v1`)

**Đề tài:** Kiểm toán mật mã, giải phẫu động lực học mạng Petri và tái thiết kế kiến trúc mã hóa ảnh có xác thực (`Petri-AEAD`) cho Mahadeer et al. (2026) (*Journal of Cybersecurity*, `tyag019`, DOI: `10.1093/cybsec/tyag019`)  
**Cơ sở kế thừa:** [Báo cáo Bước 3: Kiến trúc `Petri-AEAD`](03_muc_tieu_va_de_xuat_mo_hinh.md) và [Báo cáo Bước 4: Dữ liệu & EDA](04_du_lieu_tien_xu_ly_va_eda.md)  
**Đặc tả quy trình:** [Bước 5: Đầu ra & Hàm mục tiêu](../pineline/05_buoc5_dau_ra_mo_hinh_va_ham_muc_tieu.md) và [Bước 6: Khóa ngưỡng vận hành](../pineline/06_buoc6_thiet_lap_va_khoa_nguong_van_hanh.md)  
**Notebook thực thi (Colab Pro+):** [04_models_metrics_and_dev_calibration.ipynb](../notebooks/04_models_metrics_and_dev_calibration.ipynb) *(Python `3.13.16`, NumPy `2.4.6`, SciPy `1.16.3`, `cryptography 50.0.2`, GCC `13.3.0`, Intel Xeon `2.00 GHz`, khóa đơn luồng)*  
**Tệp cấu hình đóng băng:** [configs/frozen_protocol.json](../configs/frozen_protocol.json) (`sha256: f54cce771c8e7fe9...`) và [configs/frozen_manifest.json](../configs/frozen_manifest.json) (`sha256: 151065b711e8a6f8...`)  
**Ngày hoàn thiện:** `2026-12-07`

---

## Phần 1: Cơ sở phương pháp luận, Đặc tả đầu ra AEAD & Hai ràng buộc cứng (Bước 5)

### 1.1. Tương đương hàm mất mát trong mật mã học ảnh

Trong học máy, mô hình học trọng số bằng cách cực tiểu hóa một hàm mất mát khả vi như Cross-Entropy hay MSE. Ngược lại, các hệ mã hóa ảnh (`tyag019`, `Petri-AEAD`, `AES`, `ChaCha20`, hệ mã hỗn loạn) là các **biến đổi mật mã xác định thuận nghịch tuyệt đối**, không có quá trình tối ưu hóa trọng số theo gradient. Do đó, nghiên cứu thay thế hàm mất mát huấn luyện bằng hai tầng tiêu chuẩn tường minh:

1. **Hai ràng buộc cứng (Hard Constraints):** Vi phạm bất kỳ ràng buộc nào bị đánh trượt ngay lập tức, không chấp nhận đánh đổi:
   - *Giải mã không mất mát từng byte:* với mọi ảnh $P$, khóa $K$, nonce $N$, giải mã $P' = \text{Dec}(K, \text{Enc}(K, N, P))$ phải thỏa `byte_exact == True`, $\text{MSE}(P, P') = 0$, $\text{PSNR} = \infty$, $\text{SSIM}(P, P') = 1{,}0$.
   - *Từ chối giả mạo tuyệt đối (với các mô hình AEAD `M2`, `M3`, `B2_aes_256_gcm`, `B3_chacha20_poly1305`):* thay đổi bất kỳ 1 bit nào trên `AD`, `Nonce`, `Ciphertext` hay `Tag` bắt buộc ném `AuthenticationError` và không xuất mảng ảnh giải mã (`Tamper Rejection Rate = 100%` trên `1.000` mẫu phá hoại).
2. **Hệ hàm mục tiêu định lượng 4 trụ cột:** Trụ cột 1 (Thống kê bản mã & NIST tầng 2), Trụ cột 2 (Khuếch tán vi sai cố định nonce, độ nhạy khóa, KPA/CPA trùng nonce & săn phản ví dụ), Trụ cột 3 (Động lực học nội tại mạng Petri), và Trụ cột 4 (Hiệu năng hệ thống & chi phí triển khai).

### 1.2. Đặc tả mức byte của gói bản mã đầu ra

Toàn bộ các mô hình trong thực nghiệm đóng gói đầu ra theo cấu trúc tự mô tả đồng nhất với `Header (AD)` `12 byte` (`PAE1 || ver=1 || variant_id || C || flags || H(uint16 BE) || W(uint16 BE)`):

| Nhóm mô hình | Cấu trúc gói bản mã | Overhead cố định | Tỷ lệ overhead (`256²` xám / `512²` RGB) | Xác thực AEAD |
| --- | --- | :---: | :---: | :---: |
| `M0_tyag019` | `Nonce (16 B) \|\| Payload (L B)` | `+16 B` | `0,0244%` / `0,0020%` | Không |
| `M0_counter`, `M1_sparse_petri`, `B1_aes_256_ctr`, `B4_chaos_2d_diff` | `AD (12 B) \|\| Nonce (16 B) \|\| Payload (L B)` | `+28 B` | `0,0427%` / `0,0036%` | Không |
| `B2_aes_256_gcm`, `B3_chacha20_poly1305` | `AD (12 B) \|\| Nonce (12 B) \|\| Payload (L B) \|\| Tag (16 B)` | `+40 B` | `0,0610%` / `0,0051%` | Có (`GMAC` / `Poly1305`) |
| `M2_petri_aead` *(tách kênh khi RGB)* | `AD (12 B) \|\| Nonce (16 B) \|\| Payload (L B) \|\| Tag (32 B xám / 96 B RGB)` | `+60 B` / `+124 B` | `0,0916%` / `0,0158%` | Có (`SIV-HMAC-SHA256`) |
| **`M3_petri_aead_rgb` *(Đề xuất đầy đủ)*** | **`AD (12 B) \|\| Nonce (16 B) \|\| Payload (L B) \|\| Tag (32 B)`** | **`+60 B`** | **`0,0916%` / `0,0076%`** | **Có (`SIV-HMAC-SHA256` thống nhất)** |

---

## Phần 2: Kiểm chứng bộ hàm Metric, Phát hiện toán học về LSE & Biên dịch NIST STS 2.1.2 (Bước 5)

### 2.1. Kết quả cổng Self-Test phân tích trên bộ hàm metric dùng chung

Toàn bộ `9` mô hình gọi duy nhất một bộ hàm chuẩn hóa trong Cell 3 của [04_models_metrics_and_dev_calibration.ipynb](../notebooks/04_models_metrics_and_dev_calibration.ipynb). Tất cả phép kiểm thử phân tích trên dữ liệu tổng hợp biết trước đáp số đều đạt **`100% PASS`**:

- Ảnh toàn `0` (`256×256`): $H = 0{,}0$, $\chi^2 = 255 \times 65.536 = 16.711.680$, `LSE = 0,0`.
- Ảnh đều tuyệt đối (`0..255` lặp `256` hàng): $H = 8{,}000000$, $\chi^2 = 0{,}000000$, tương quan liên kênh trên 3 mặt phẳng đồng nhất $r_{RG} = r_{GB} = r_{RB} = 1{,}000000$.
- Biên Wu et al. (2011) tại `256×256`, $\alpha = 0{,}05$: $N^*_{0{,}05} = 99{,}5693\%$, $U^{*-}_{0{,}05} = 33{,}2824\%$, $U^{*+}_{0{,}05} = 33{,}6447\%$ (sai lệch $< 2 \times 10^{-4}$ so với bảng gốc).
- Hai ảnh lệch đúng 1 LSB ở 1 pixel (`256×256`): $\text{NPCR} = 100/65.536$, $\text{UACI} = 100/(65.536 \times 255)$, $\text{BER} = 100/(65.536 \times 8)$ chính xác tới $10^{-12}$.

### 2.2. Phát hiện kiểm định thống kê quan trọng về khoảng chấp nhận $(30, 1936)$-LSE của Wu et al. (2013)

Trong quá trình tự kiểm định bộ metric trên phân phối đều lý tưởng $\text{Uniform}\{0, \dots, 255\}$ (mục tiêu hiệu chuẩn xác suất của `statistical-analysis`), nghiên cứu phát hiện một sai lệch toán học nghiêm trọng ở khoảng chấp nhận công bố tại Bảng 1 của Wu et al. (2013) (`[7,9019013; 7,9030373]` cho $k = 30, T_B = 1936, \alpha = 0{,}05$):

- Độ lệch chuẩn lý thuyết bậc hai của entropy mẫu trên **1 khối** kích thước $T_B = 1936$ là $\sigma_1 \approx \sqrt{\frac{255}{2 \times 1936^2 (\ln 2)^2}} \approx 0{,}00844$ (kiểm chứng Monte Carlo `5.000` khối cho $\mu = 7{,}902468$, $\sigma_1 = 0{,}008573$).
- Do đó độ lệch chuẩn của trung bình $k = 30$ khối độc lập phải là $\sigma_{30} = \sigma_1 / \sqrt{30} \approx 0{,}001565\text{–}0{,}001610$, ứng với khoảng tin cậy hai phía $\alpha = 0{,}05$ chính xác là **`[7,89930; 7,90560]`** cho đơn kênh (`30` khối) và **`[7,90063; 7,90427]`** cho trung bình 3 kênh RGB (`90` khối).
- Bảng 1 của Wu et al. (2013) có nửa bề rộng chỉ $0{,}000568 \approx 1{,}96 \times (\sigma_1 / 30)$, tức đã chia nhầm cho $k = 30$ thay vì $\sqrt{30}$. Kiểm chứng trực tiếp trên **`2.000` phép thử độc lập từ phân phối đều chuẩn (`True Uniform`)** xác nhận: khoảng Bảng 1 Wu et al. (2013) chỉ cho tỷ lệ đạt **`28,60%`** (lỗi loại I thực tế lên tới **`71,40%`** ngay cả với `AES-256-CTR`/`AES-256-GCM`!), trong khi khoảng hiệu chuẩn chính xác `[7,89930; 7,90560]` đạt **`95,05%`** (lỗi loại I đúng `4,95% ≈ 5,0%`; tái xác nhận trên Colab `n = 500`: `93,4%` vs. `26,6%`).
- **Quy tắc minh bạch đóng băng trong `frozen_protocol.json`:** Hàm `local_shannon_entropy()` sử dụng khoảng hiệu chuẩn chính xác làm ngưỡng kiểm định chính ở $\alpha = 0{,}05$, đồng thời vẫn ghi song song cột đối chiếu theo khoảng Bảng 1 của Wu et al. (2013) để bảo đảm tính minh bạch tuyệt đối với văn liệu trước đó.

### 2.3. Biên dịch & Smoke-Test công cụ C gốc `assess` của NIST STS 2.1.2 trên Linux Colab

- Tải kho chính thức `sts-2_1_2.zip` từ NIST CSRC, xác nhận trùng khớp **`100%` SHA-256** với bản lưu trong repo `third_party/nist_sts/sts-2_1_2.zip` (`0238d2f1d26e120e3cc748ed2d4c674cdc636de37fc4027c76cc2a394fff9157`, `43.915.127` byte).
- Biên dịch nguyên trạng mã nguồn C (không chỉnh sửa bất kỳ dòng thuật toán thống kê nào) bằng `gcc -O2 -fcommon ... -lm` (`GCC 13.3.0`) thành tệp thực thi `assess` (`104.504 B`, `sha256: 05b852711ef5dfc3...`).
- Chạy smoke-test trên `10` chuỗi $\times 1.000.000$ bit (`1.250.000 B`) từ `SHA-256-CTR` hoàn tất trong `28,785 s`, trả về đúng mã thoát chuẩn `1`, phân tích thành công **`188/188` phép thử con** (`proportion_passed = 187/188` trên 10 chuỗi thử). Thời gian ước tính cho kiểm định tầng 2 đầy đủ `100` chuỗi ở Bước 7 là khoảng `4,8` phút mỗi bộ sinh dòng khóa.

---

## Phần 3: Tự kiểm thử 9 mô hình & Hiệu chỉnh siêu tham số trên `Dev Set` (Bước 6, Pha A)

### 3.1. Cổng cách ly `Dev-Only` & Kết quả Self-Test 9 mô hình

Cell 1 của [04_models_metrics_and_dev_calibration.ipynb](../notebooks/04_models_metrics_and_dev_calibration.ipynb) chỉ nạp duy nhất **`6` ảnh `Dev / Calibration`** (`sipi_splash`, `kodak_kodim01`, `boss_5948`, `boss_9954`, `dev_binary_mosaic_256_gray`, `dev_4level_mosaic_256_rgb`), khớp `6/6` mã băm `file_sha256` và `decoded_pixel_sha256` với [data/extended_sources.lock.json](../data/extended_sources.lock.json). Không một tệp nào trong `44` ảnh `Frozen Test Set` (`T1–T4`) được tải hay mở trên máy ảo Colab.

Toàn bộ `5` nhóm tự kiểm thử ở Cell 7 đạt **`100% PASS`**:
1. **Dấu vân tay khóa `M0` (`declared-v1`):** Khớp chính xác `d077c0fbc5ce770ad1128f24d6902e5b7f1fa917bd2fcabbbe7be379d4f67c0f` với `src/petri_cipher/core.py`.
2. **Bất biến đại số `RC-SPN` (`5.000` bước):** `drift = 0`, `halts = 0`, `sat_256 = 0`, $\lvert T_{\text{enabled}} \rvert = 166{,}8 \pm 11{,}8$, cập nhật tăng dần $O(d^2)$ khớp vét cạn **`0` sai lệch**.
3. **Giải mã không mất mát `9/9` mô hình:** `byte_exact = True`, `MSE = 0` trên cả ảnh xám (`dev_binary_mosaic_256_gray`) và ảnh màu RGB (`dev_4level_mosaic_256_rgb`); xác nhận đúng overhead byte từng biến thể.
4. **Từ chối giả mạo AEAD (`M2`, `M3`, `B2`, `B3`):** Từ chối `100%` khi lật 1 bit ở `AD`, `Nonce`, giữa `Ciphertext` và byte cuối của `Tag`.
5. **Đối chứng hộp trắng RGB & phòng vệ Alfarajat (2026) trên `dev_4level_mosaic_256_rgb` (lật 1 bit góc cuối kênh B):**
   - `M2` (tách kênh): `R = 0,00%`, `G = 0,00%`, `B = 99,63%` (khẳng định điểm mù tách kênh `G14`).
   - `M3` (SIV đầy đủ): `R = 99,61%`, `G = 99,58%`, `B = 99,56%`.
   - **`M3` lõi `EncCore` khóa cứng dòng khóa (tắt SIV):** `R = 99,63%`, `G = 99,63%`, `B = 99,58%` (khẳng định khuếch tán liên kênh thực chất, không phụ thuộc tái tạo khóa).

### 3.2. Kết quả hiệu chỉnh siêu tham số chỉ trên `Dev Set`

#### Bảng 3.1: Khảo sát lưới $(d, C_{\max})$ cho `RC-SPN` (`50.000` bước = `1,6 MB`, trung bình 3 khóa độc lập)

| Bậc thưa $d$ | Dung lượng $C_{\max}$ | `max_drift` | `total_halts` | `sat_256` | $\lvert T_{\text{enabled}} \rvert$ (`Mean [Min, Max]`) | Entropy vị trí `H(M)` (`tỷ lệ/max`) | Thông lượng Python (`MB/s`) | Quyết định |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | --- |
| `4` | `7` | `0` | `0` | `0` | `117,33 [68, 176]` | `2,970 b` (`99,01%`) | `7,089` | Loại *(entropy trạng thái $< 3{,}9$ bit)* |
| `4` | `11` | `0` | `0` | `0` | `148,83 [95, 205]` | `3,547 b` (`98,94%`) | `7,537` | Loại *(entropy trạng thái $< 3{,}9$ bit)* |
| **`4`** | **`15`** | **`0`** | **`0`** | **`0`** | **`168,53 [120, 227]`** | **`3,951 b` (`98,77%`)** | **`7,843`** | **CHỌN** *(nhanh nhất thỏa $H(M) \ge 3{,}9$ b)* |
| `8` | `15` | `0` | `0` | `0` | `112,10 [54, 206]` | `3,944 b` (`98,61%`) | `5,114` | Chậm hơn `34,8%` cùng dung lượng `15` |
| `8` | `31` | `0` | `0` | `0` | `162,90 [93, 240]` | `4,922 b` (`98,44%`) | `6,000` | Chậm hơn `23,5%` |

#### Bảng 3.2: Hội tụ trộn trạng thái theo `warmup_steps` (`d = 4, C_max = 15`, 10 khóa độc lập)

| `warmup_steps` | Khoảng cách `L1` trung bình so với $M_0$ (`Mean ± SD`) | Tỷ lệ vị trí đã đổi giá trị so với $M_0$ (`%`) | Nhận xét chọn tham số |
| :---: | :---: | :---: | --- |
| `0` | `0,0000 ± 0,0000` | `0,00%` | Trạng thái khởi tạo |
| `16` | `0,4117 ± 0,0441` | `36,13%` | Trộn chưa phủ nửa mạng |
| `32` | `0,6547 ± 0,0614` | `53,28%` | Mới vượt `50%` vị trí |
| `64` | `0,9992 ± 0,0646` | `69,80%` | Chưa vượt ngưỡng `75%` đổi vị trí |
| **`128`** | **`1,3914 ± 0,0799`** | **`77,58%`** | **CHỌN** *(tốn chỉ `~0,5 ms`, phủ `1.024` sự kiện token = `4×` số vị trí)* |
| `256` | `1,7930 ± 0,1279` | `83,63%` | Lợi ích tăng thêm nhỏ |

#### Bảng 3.3: Khảo sát số vòng khuếch tán `r ∈ {1, 2}` trên lõi `EncCore` khóa cứng dòng khóa (lật 1 bit góc cuối trên `Dev Set`)

| Số vòng $r$ | Ảnh `Dev` | Thời gian `EncCore` (`ms`) | `NPCR (%)` | `UACI (%)` | `BER (%)` | Đạt Wu et al. (2011) | Số bit lật tại chính góc cuối |
| :---: | --- | :---: | :---: | :---: | :---: | :---: | :---: |
| `1` | `dev_binary_mosaic_256_gray` | `8,47` | `100,0000` | `33,6513` | `50,2068` | **`False`** | `3` |
| `1` | `dev_4level_mosaic_256_rgb` | `17,72` | `100,0000` | `33,5157` | `50,0945` | `True` | `1` *(chưa tuyết lở tại góc)* |
| `1` | `boss_5948` (`512²` Gray) | `31,99` | `100,0000` | `33,5974` | `50,2216` | **`False`** | `4` |
| `1` | `sipi_splash` (`512²` RGB) | `53,64` | `100,0000` | `33,5870` | `50,2038` | **`False`** | `7` |
| **`2`** | `dev_binary_mosaic_256_gray` | `38,43` | **`99,5834`** | **`33,5679`** | **`49,9851`** | **`True`** | **`6`** |
| **`2`** | `dev_4level_mosaic_256_rgb` | `102,52` | **`99,6470`** | **`33,4510`** | **`50,0095`** | **`True`** | **`5`** |
| **`2`** | `boss_5948` (`512²` Gray) | `131,64` | **`99,6170`** | **`33,4702`** | **`49,9420`** | **`True`** | **`3`** |
| **`2`** | `sipi_splash` (`512²` RGB) | `405,37` | **`99,6043`** | **`33,4953`** | **`49,9986`** | **`True`** | **`6`** |

**Phát hiện hộp trắng quyết định chọn `diffusion_rounds = 2`:** Ở `r = 1`, do `AES_SBOX` là song ánh, khi đầu vào cục bộ không đổi còn pixel liền trước thay đổi, hiệu $\text{Sbox}[y'_{i-1} \oplus k] - \text{Sbox}[y_{i-1} \oplus k]$ **khác `0` với xác suất `1,0`**, đẩy `NPCR` vọt lên chính xác `100,0000%` (làm lệch `UACI` tăng hệ số `256/255` lên `~33,60%` và đánh trượt `3/4` ảnh theo kiểm định Wu et al. 2011). Khi nâng lên **`r = 2`** (kẹp giữa phép hoán vị toàn cục $\Pi$), cả hai số hạng đều biến thiên độc lập nên `NPCR` hội tụ chuẩn xác về `255/256 ≈ 99,61%`, `UACI ≈ 33,47%`, `BER ≈ 50,0%` và đạt **`4/4` PASS** ngay cả khi tắt SIV.

#### Bảng 3.4: Đối chứng nhanh 8 mô hình trên `Dev/sipi_splash` (`512×512×3` RGB, cấu hình vừa chọn)

| Mô hình | Thời gian `Enc` / `Dec` (`ms`) | Global `H` | `(30, 1936)`-LSE | Đạt LSE hiệu chuẩn | $\chi^2$ (`< 293,25`) | $\max\lvert r_{\text{nội}}\rvert$ | $\max\lvert r_{\text{liên}}\rvert$ |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `M0_counter` | `26,27` / `23,35` | `7,99978` | `7,90444` | `False` *(đuôi 5%)* | `242,65` (`True`) | `0,00291` | `0,00196` |
| `M1_sparse_petri` | `157,56` / `171,41` | `7,99976` | `7,90349` | **`True`** | `260,48` (`True`) | `0,00395` | `0,00128` |
| `M2_petri_aead` | `856,13` / `699,59` | `7,99975` | `7,90236` | **`True`** | `267,49` (`True`) | `0,00223` | `0,00079` |
| **`M3_petri_aead_rgb`** | **`898,62` / `696,50`** | **`7,99976`** | **`7,90264`** | **`True`** | **`259,47` (`True`)** | **`0,00307`** | **`0,00191`** |
| `B1_aes_256_ctr` | `0,64` / `0,45` | `7,99976` | `7,90447` | `False` *(đuôi 5%)* | `266,64` (`True`) | `0,00350` | `0,00129` |
| `B2_aes_256_gcm` | `0,89` / `0,51` | `7,99979` | `7,90321` | **`True`** | `227,77` (`True`) | `0,00252` | `0,00316` |
| `B3_chacha20_poly1305` | `0,64` / `0,46` | `7,99974` | `7,90245` | **`True`** | `285,47` (`True`) | `0,00351` | `0,00177` |
| `B4_chaos_2d_diff` | `277,78` / `258,15` | `7,99980` | `7,90330` | **`True`** | `222,14` (`True`) | `0,00180` | `0,00118` |

---

## Phần 4: Đóng băng giao thức (`protocol-frozen-v1`) & Quy tắc vận hành Bước 7 (Bước 6, Pha B & C)

Toàn bộ cấu hình mô hình (`d = 4`, `C_max = 15`, `warmup_steps = 128`, `diffusion_rounds = 2`), ngưỡng thống kê $\tau^*$ và `master_seed = 20261207` đã được khóa cứng trước khi chạm `Frozen Test Set`:

| Tệp / Thành phần khóa cứng | Đường dẫn | SHA-256 (16 ký tự đầu xác minh) | Vai trò kiểm toán cho Bước 7 |
| --- | --- | :---: | --- |
| Giao thức vận hành đóng băng | [configs/frozen_protocol.json](../configs/frozen_protocol.json) | `f54cce771c8e7fe9` | Khóa toàn bộ tham số `9` mô hình, `19` ngưỡng $\tau^*$ và `master_seed` |
| Bản kê đóng băng tổng thể | [configs/frozen_manifest.json](../configs/frozen_manifest.json) | `151065b711e8a6f8` | Liên kết hash giao thức, `6` cell code, `5` tệp khóa dữ liệu và NIST binary |
| Notebook cài đặt & hiệu chỉnh | [04_models_metrics_and_dev_calibration.ipynb](../notebooks/04_models_metrics_and_dev_calibration.ipynb) | `f00f0fe84a96786a` | Lưu giữ đủ `6` mã băm cell code (`cell_01` tới `cell_11`) |
| Kho mã nguồn C gốc NIST STS 2.1.2 | `third_party/nist_sts/sts-2_1_2.zip` | `0238d2f1d26e120e` | Khớp `100%` giữa bản local và bản biên dịch Linux Colab |
| Khóa dữ liệu gốc `T1` & mở rộng | [data/sources.lock.json](../data/sources.lock.json), [data/extended_sources.lock.json](../data/extended_sources.lock.json) | `a2c4174a1031b4c8`, `874c21ae19bbe022` | Bảo đảm Bước 7 chạy trên đúng `44` ảnh `Frozen Test` bất biến |

**Năm quy tắc cứng khi bước sang Bước 7 (Pha C):**
1. Giữ nguyên `100%` tham số, ngưỡng $\tau^*$ và `master_seed = 20261207` trong [configs/frozen_protocol.json](../configs/frozen_protocol.json) cho toàn bộ `T1–T4`.
2. Đo thời gian trong cùng 1 phiên runtime Colab Pro+ khóa đơn luồng (`OPENBLAS/OMP/MKL_NUM_THREADS=1`), chạy `1` lượt warm-up + `30` vòng luân phiên thứ tự (`rotated-order`) giữa các mô hình.
3. Tách bạch minh bạch thông lượng giữa cài đặt Python/NumPy (`M0–M3`, `B4`) với thư viện C tăng tốc phần cứng (`B1–B3`).
4. Giữ nguyên và báo cáo trung thực mọi kết quả kể cả các trường hợp không đạt ngưỡng.
5. Nếu phát hiện lỗi kỹ thuật thật ở Bước 7, không sửa đè mà tạo bản `protocol-frozen-v2` kèm `changelog.md` và chạy lại toàn bộ vào thư mục kết quả mới.

---

## Phần 5: Checklist hoàn thành Bước 5 & Bước 6

- [x] **Bước 5.1:** Đã giải thích rõ vì sao mật mã ảnh dùng 2 ràng buộc cứng (`lossless` + `AEAD integrity`) và hệ hàm mục tiêu 4 trụ cột thay cho hàm mất mát ML.
- [x] **Bước 5.2:** Đã chốt đặc tả byte-level gói bản mã đầu ra (`AD 12B || Nonce 16B || Payload L B || Tag 32B`, `+60 B` cố định cho `M3`).
- [x] **Bước 5.3:** Đã cài đặt, tự kiểm định `100% PASS` bộ metric 4 trụ cột (kèm kiểm chứng & chuẩn hóa khoảng chấp nhận $(30, 1936)$-LSE) và biên dịch thành công mã C gốc `assess` NIST STS 2.1.2 trên Linux Colab (`188/188` subtest).
- [x] **Bước 5.4:** Mọi `9` mô hình (`M0`, `M0-Counter`, `M1`, `M2`, `M3`, `B1–B4`) đều chia sẻ duy nhất một bộ hàm metric chuẩn hóa.
- [x] **Bước 6.1:** Toàn bộ quá trình chọn tham số `(d=4, C_max=15, warmup=128, r=2)` chỉ chạy trên `Dev Set` (`6` ảnh), tuyệt đối chưa mở `Frozen Test Set` (`T1–T4`).
- [x] **Bước 6.2:** Toàn bộ `9` mô hình có cấu hình vận hành tường minh, toàn bộ ngưỡng $\tau^*$ và `master_seed` đã khóa trong [configs/frozen_protocol.json](../configs/frozen_protocol.json).
- [x] **Bước 6.3:** Tất cả `5` cổng self-test `assert` trên mô hình & metric đạt `100% PASS` trên Google Colab Pro+.
- [x] **Bước 6.4:** Đã đồng bộ notebook, `frozen_protocol.json`, `frozen_manifest.json` về local với mã băm khớp `100%` và sẵn sàng tạo commit + tag đăng ký trước `protocol-frozen-v1` trước khi chạy Bước 7.
