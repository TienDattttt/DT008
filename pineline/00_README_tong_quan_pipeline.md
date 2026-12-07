# Quy Trình Thực Hiện Nghiên Cứu Chuẩn (Pipeline 7 Bước)

Bộ tài liệu trong thư mục `pineline/` hệ thống hóa toàn bộ quy trình thực hiện đề tài **phản biện, cải thiện và đánh giá hệ mã hóa ảnh mạng Petri (`tyag019`, Mahadeer et al., 2026)** theo đúng khung phương pháp nghiên cứu của giảng viên.

---

## 1. Sơ đồ luồng quy trình 7 bước

```mermaid
flowchart TD
    B1["Bước 1: Bảng tổng hợp CSDL<br/>(Nguồn gốc, tình trạng cập nhật)"] --> B2["Bước 2: Phân tích bài gốc & Survey<br/>(Liệt kê đầy đủ 23 khoảng trống G1–G23)"]
    B2 --> B3["Bước 3: Mục tiêu & Đề xuất mô hình<br/>(Chọn 18 khoảng trống, chốt RQ1–RQ4 & Ablation)"]
    B3 --> B4["Bước 4: Dữ liệu, Làm sạch & Trực quan<br/>(Khóa hash, khử trùng lặp, phân tầng Dev/Test)"]
    B4 --> B5["Bước 5: Đầu ra mô hình & Hàm mục tiêu<br/>(Gói bản mã AEAD, ràng buộc lossless, hệ metric)"]
    B5 --> B6["Bước 6: Chọn & Đóng băng cấu hình vận hành<br/>(Khóa tham số trên Dev -> Đóng băng vào Test)"]
    B6 --> B7["Bước 7: Thực nghiệm Ablation & Đa Baseline<br/>(Đa tập dữ liệu, ổn định, kiểm toán độc lập)"]
```

---

## 2. Ánh xạ khung bài giảng của thầy sang bài toán Mật mã ảnh (`tyag019`)

Bài giảng của giảng viên trình bày theo ngôn ngữ chung của mảng **AI / Học máy phân loại** (*hàm mất mát, hiệu chuẩn xác suất, khóa ngưỡng $\tau^*$ trên `valid`, đóng băng trên `test`*). Vì `tyag019` là **hệ mật mã ảnh xác định có thể đảo ngược hoàn toàn (deterministic lossless cipher)** — không có bước huấn luyện trọng số bằng gradient descent — toàn bộ quy trình được ánh xạ đúng bản chất khoa học sang mật mã học như sau:

| Yêu cầu trong bài giảng của thầy | Bản chất khoa học cần bảo đảm | Ánh xạ tương đương cho đề tài `tyag019` | Tài liệu chi tiết |
| --- | --- | --- | --- |
| Bảng tổng hợp CSDL, nguồn gốc, còn cập nhật không | Dữ liệu rõ xuất xứ, biết bối cảnh lịch sử và giới hạn bộ dữ liệu | Bảng tổng hợp kho ảnh chuẩn (USC-SIPI, Waterloo, BOSSbase, Kodak, BSDS500, ảnh biên tổng hợp) | [01_buoc1_tong_hop_csdl.md](01_buoc1_tong_hop_csdl.md) |
| Đọc bài gốc + survey, liệt kê tất cả khoảng trống | Không bị đánh lừa bởi chỉ số thống kê bề mặt đẹp | Giải phẫu `tyag019` + 8 bài survey/cryptanalysis (2020–2026) → 23 khoảng trống `G1–G23` | [02_buoc2_khoang_trong_nghien_cuu.md](02_buoc2_khoang_trong_nghien_cuu.md) |
| Đặt mục tiêu: đề xuất mô hình, CSDL, đánh giá công bằng, hiệu chuẩn xác suất, giải trình quyết định, ablation & ổn định | Mục tiêu rõ ràng, có thể kiểm chứng đúng/sai định lượng | Chốt 4 mục tiêu + 4 RQ (`RQ1–RQ4`); thay hiệu chuẩn/giải trình ML bằng kiểm định thống kê tầng 2 & phân tích hộp trắng | [03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md](03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md) |
| Mô tả dữ liệu: lấy ra sao, xử lý, trực quan hóa, khử trùng lặp, phân tầng cân bằng, dữ liệu sạch | Dữ liệu vào không lỗi, không lặp ảnh, không thiên lệch | Tải lossless + khóa SHA-256, khử trùng lặp 2 tầng (SHA-256 + pHash), phân tầng theo độ phân giải/kênh/kết cấu/ảnh biên, tách `Dev` vs `Test` | [04_buoc4_du_lieu_tien_xu_ly_va_truc_quan.md](04_buoc4_du_lieu_tien_xu_ly_va_truc_quan.md) |
| Đầu ra mô hình & Hàm mất mát | Định nghĩa tường minh đầu ra và hàm mục tiêu đánh giá | Đặc tả gói bản mã AEAD + ràng buộc cứng giải mã lossless (`MSE = 0`) + hệ hàm mục tiêu 4 trụ cột | [05_buoc5_dau_ra_mo_hinh_va_ham_muc_tieu.md](05_buoc5_dau_ra_mo_hinh_va_ham_muc_tieu.md) |
| Khóa ngưỡng $\tau^*$ trên `valid`, đóng băng trên `test`, so sánh công bằng | Chống tối ưu ngầm trên tập test (anti-leakage / no cherry-picking) | Chọn & khóa bộ tham số vận hành + ngưỡng kiểm định thống kê trên tập `Dev/Calibration`, đóng băng bằng Git commit trước khi chạy tập `Test` | [06_buoc6_thiet_lap_va_khoa_nguong_van_hanh.md](06_buoc6_thiet_lap_va_khoa_nguong_van_hanh.md) |
| Chạy baseline trên nhiều tập dữ liệu, mô hình của mình và mô hình khác (gồm paper gốc) | Chứng minh đóng góp thật của từng cải tiến và tính tổng quát | Ma trận Ablation (`M0 → M3`) × External Baselines (`AES-256-CTR/GCM`, `ChaCha20-Poly1305`, hệ mã ảnh khác) × 4 nhóm dữ liệu | [07_buoc7_thuc_nghiem_ablation_va_so_sanh_baseline.md](07_buoc7_thuc_nghiem_ablation_va_so_sanh_baseline.md) |

---

## 3. Danh mục tài liệu & trạng thái hiện tại

| Bước | Tài liệu | Trạng thái hiện tại trong dự án | Tài liệu nền sẵn có |
| --- | --- | --- | --- |
| **Bước 1** | [01_buoc1_tong_hop_csdl.md](01_buoc1_tong_hop_csdl.md) | Mới có 2 kho gốc (USC-SIPI, Waterloo); cần lập bảng tổng hợp đầy đủ & bổ sung kho mở rộng | `data/manifest.json`, `data/sources.lock.json` |
| **Bước 2** | [02_buoc2_khoang_trong_nghien_cuu.md](02_buoc2_khoang_trong_nghien_cuu.md) | **Đã hoàn thành bản phân tích sâu** (`G1–G23`, 8 survey); cần rà soát kiểm chứng lại toàn bộ trích dẫn/DOI | `Phân Tích Mật Mã tyag019.md`, `phantich.docx`, `references/tyag019.pdf` |
| **Bước 3** | [03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md](03_buoc3_muc_tieu_va_de_xuat_mo_hinh.md) | Đã có bản nháp `RQ1–RQ4`; cần chốt đặc tả toán học chi tiết cho từng biến thể `M1, M2, M3` | Phần 4 của `Phân Tích Mật Mã tyag019.md` |
| **Bước 4** | [04_buoc4_du_lieu_tien_xu_ly_va_truc_quan.md](04_buoc4_du_lieu_tien_xu_ly_va_truc_quan.md) | Chưa triển khai cho tập mở rộng; cần xây dựng tập `Dev/Calibration` và `Test` tách biệt | `scripts/download_data.py`, `notebooks/01_reproduce_tyag019.ipynb` |
| **Bước 5** | [05_buoc5_dau_ra_mo_hinh_va_ham_muc_tieu.md](05_buoc5_dau_ra_mo_hinh_va_ham_muc_tieu.md) | Chưa chuẩn hóa gói tin AEAD & bộ metric mở rộng ($\chi^2$, LSE, NIST tầng 2, liên kênh RGB) | `src/petri_cipher/metrics.py`, `src/petri_cipher/nist.py` |
| **Bước 6** | [06_buoc6_thiet_lap_va_khoa_nguong_van_hanh.md](06_buoc6_thiet_lap_va_khoa_nguong_van_hanh.md) | Chưa lập file cấu hình đóng băng (`frozen_protocol.json`) cho hệ thống mới | `configs/reproduction.json` (mẫu đóng băng bản gốc) |
| **Bước 7** | [07_buoc7_thuc_nghiem_ablation_va_so_sanh_baseline.md](07_buoc7_thuc_nghiem_ablation_va_so_sanh_baseline.md) | Chưa cài đặt mã nguồn mới & benchmark đa tập dữ liệu | Bản gốc `main` (`src/petri_cipher/core.py`) làm Baseline `M0` |

---

## 4. Bản đồ kích hoạt Skill & Công cụ theo từng bước

Dự án đã cài sẵn **6 skill học thuật nội bộ** tại `.agents/skills/` (`citation-verification`, `scientific-writing`, `unslop-academic-writing`, `statistical-analysis`, `scientific-visualization`, `peer-review`), kết hợp với **`colab-mcp`** và các skill kỹ thuật sẵn có (`security-audit`, `brainstorming`, `writing-plans`, `systematic-debugging`, `verification-before-completion`):

| Bước | Skill nội bộ (`.agents/skills/`) nên dùng | Skill hệ thống / MCP bổ trợ | Vai trò cụ thể |
| --- | --- | --- | --- |
| **Bước 1** | `citation-verification`, `scientific-writing` | — | Xác minh nguồn/DOI các CSDL ảnh chuẩn; viết bảng CSDL & biện luận minh bạch |
| **Bước 2** | `citation-verification` *(chính)*, `scientific-writing`, `unslop-academic-writing`, `statistical-analysis` | `security-audit`, `colab-mcp` | Kiểm toán 100% DOI/link trong bản phân tích `G1–G23`; kiểm chứng 3 phát hiện toán học trên Colab; khử văn phong AI |
| **Bước 3** | `scientific-writing` | `brainstorming`, `writing-plans`, `security-audit` *(chính)* | Thiết kế kiến trúc 3 tầng `M1–M3`, soi giả mã chống phản ví dụ triệt tiêu ngay trên giấy trước khi code |
| **Bước 4** | `scientific-visualization` *(chính)*, `statistical-analysis` | `colab-mcp` *(chính)* | Chạy `03_dataset_prep_and_eda.ipynb` trên Colab (tải lossless, khử trùng lặp 2 tầng, chia `Dev`/`Test`); vẽ biểu đồ EDA chuẩn công bố |
| **Bước 5** | `statistical-analysis` *(chính)* | `security-audit`, `colab-mcp` | Chuẩn hóa công thức $\chi^2$, LSE, Wu et al., NIST tầng 2; kiểm tra gói tin AEAD; cài cell metric + self-test trên Colab |
| **Bước 6** | `statistical-analysis` | `colab-mcp`, `verification-before-completion` *(chính)*, `systematic-debugging` | Hiệu chỉnh trên `Dev Set`, chốt ngưỡng $\tau^*$, khóa `frozen_protocol.json`, chặn hoàn toàn rò rỉ `Test` |
| **Bước 7** | `statistical-analysis`, `scientific-visualization`, `scientific-writing`, `unslop-academic-writing`, `peer-review` *(chốt cuối)* | `colab-mcp` *(chính)*, `verification-before-completion` | Chạy benchmark 3 ma trận + NIST tầng 2 trên Colab; vẽ hình kết quả; kiểm toán `0 mismatches`; viết báo cáo sạch slop và tự phản biện trước khi nộp |

---

## 5. Quy ước thực thi: 100% Notebook trên Google Colab Pro+

Mọi bước có lập trình, xử lý dữ liệu, tính metric, huấn luyện/hiệu chỉnh cấu hình và chạy benchmark đều **viết và thực thi trực tiếp trên Jupyter/Google Colab Notebook (`.ipynb`)** — không viết thêm file script `.py` rời rạc bên ngoài.

| Notebook (`.ipynb`) | Phục vụ bước | Nhiệm vụ chính trên Colab Pro+ |
| --- | --- | --- |
| `notebooks/01_reproduce_tyag019.ipynb` *(giữ nguyên bản gốc)* | Baseline gốc | Tái lập chuẩn `tyag019` trên `main` (không chỉnh sửa) |
| `notebooks/02_audit_tyag019_forensics.ipynb` | Bước 2 | Kiểm chứng lại bằng code 3 phát hiện toán học (Table 5 vs MAE, trôi dương token, entropy seed RNG) |
| `notebooks/03_dataset_prep_and_eda.ipynb` | Bước 1 & 4 | Tải dữ liệu lossless, khóa SHA-256, khử trùng lặp 2 tầng (SHA-256 + pHash), phân tầng `Dev`/`Test`, vẽ toàn bộ biểu đồ EDA |
| `notebooks/04_models_metrics_and_dev_calibration.ipynb` | Bước 3, 5 & 6 | Cài đặt 5 biến thể Ablation (`M0`, `M0-Counter`, `M1`, `M2`, `M3`) + External Baselines + bộ hàm metric (có cell `assert` kiểm thử), biên dịch NIST STS 2.1.2 Linux, hiệu chỉnh tham số trên `Dev Set` và đóng băng `frozen_protocol.json` |
| `notebooks/05_final_benchmark_and_verification.ipynb` | Bước 7 | Chạy 1 lần duy nhất toàn bộ 3 ma trận (Ablation × External Baselines × `T1–T4`), NIST tầng 2 (100 chuỗi), đo timing 30 vòng trên cùng 1 runtime Colab, tự kiểm toán `0 mismatches` và xuất bảng/biểu đồ báo cáo |

> **Lưu ý vận hành Colab Pro+:**
> - Mount **Google Drive** ở cell đầu tiên để lưu toàn bộ dữ liệu, `frozen_protocol.json`, kết quả raw và tự sao lưu `.ipynb` (sau khi chạy xong tải bản `.ipynb` đầy đủ output về thư mục `notebooks/` trong máy cục bộ để commit Git).
> - Khi đo tốc độ ở Bước 7, chạy toàn bộ mô hình so sánh trong **cùng một phiên runtime Colab** và lưu thông số CPU (`lscpu`), RAM, phiên bản Python/thư viện vào metadata để bảo đảm công bằng tuyệt đối.

---

## 6. Nguyên tắc kỷ luật xuyên suốt toàn bộ Pipeline

1. **Bảo toàn tuyệt đối bản gốc trên `main`:** Không bao giờ sửa trực tiếp `src/petri_cipher/core.py`, `results/reproduction/` hay `notebooks/01_reproduce_tyag019.ipynb`. Mọi phần mở rộng mới nằm trong các notebook mới (`02_*.ipynb` → `05_*.ipynb`).
2. **Đóng băng trước khi đo (Pre-registration):** Mọi tham số thuật toán, seed, mã nguồn các cell và ngưỡng kiểm định phải được chốt (`frozen_protocol.json` + SHA-256 code cells) **trước** khi chạy thực nghiệm trên tập Test.
3. **Trung thực tuyệt đối với dữ liệu thực nghiệm:** Không đổi seed để chọn kết quả đẹp, không ẩn phép thử thất bại (fail), không bỏ qua phản ví dụ nếu phát hiện điểm yếu mới.
4. **Truy vết bằng chứng (Provenance):** Mọi con số đưa vào báo cáo phải truy ngược được về output hiển thị ngay trong cell notebook + file kết quả raw (`.json`, `.csv`, `.bin`, NIST raw output) trên Google Drive/local và có cell kiểm chứng độc lập xác nhận khớp 100%.
