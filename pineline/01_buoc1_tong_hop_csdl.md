# Bước 1: Bảng Tổng Hợp CSDL, Nguồn Gốc Xuất Phát & Tình Trạng Cập Nhật

> **Yêu cầu từ bài giảng của thầy:** Lập bảng tổng hợp các cơ sở dữ liệu (CSDL), nêu rõ nguồn gốc xuất phát từ đâu, còn cập nhật không, ưu/nhược điểm và lý do lựa chọn cho nghiên cứu.

## Skill & Công cụ phù hợp cho Bước 1

| Skill / Công cụ | Phạm vi | Cách áp dụng tại Bước 1 |
| --- | --- | --- |
| **`citation-verification`** | Nội bộ (`.agents/skills/`) | Xác minh DOI, năm công bố và bài báo gốc giới thiệu từng bộ dữ liệu chuẩn (BOSSbase 1.01, BSDS500, DIV2K, USC-SIPI, Waterloo) để trích dẫn chính xác, không bịa nguồn. |
| **`scientific-writing`** | Nội bộ (`.agents/skills/`) | Chuẩn hóa bảng tổng hợp CSDL và đoạn lập luận lý do chọn dữ liệu, phân tách trung thực kho gốc với kho mở rộng và ảnh chưa xác minh (`Photographer`). |

---

## 1. Mục tiêu của Bước 1

- Không sử dụng dữ liệu trôi nổi hoặc chỉ sao chép mù quáng vài tấm ảnh trong bài báo gốc.
- Chứng minh bạn hiểu rõ **bối cảnh lịch sử, độ tin cậy, giới hạn và tình trạng bảo trì** của từng kho ảnh chuẩn trong lĩnh vực xử lý & mã hóa ảnh.
- Tạo nền tảng để ở **Bước 4** xây dựng được bộ benchmark đa tập dữ liệu (vừa tương thích 100% với bài báo gốc `tyag019`, vừa mở rộng sang ảnh màu RGB, ảnh tự nhiên hiện đại và ảnh biên cực đoan).

---

## 2. Quy trình thực hiện chi tiết từng việc

### Việc 1.1: Kiểm kê lại dữ liệu gốc của bài báo `tyag019`
1. Đọc mục *Security analysis* và *Data availability* của `references/tyag019.pdf` cùng `data/manifest.json`.
2. Ghi nhận chính xác 8 ảnh xám 8-bit bài gốc đã sử dụng và 1 ảnh chưa xác minh được file nguồn:
   - **5 ảnh chính:** `Clock` (256×256), `Peppers` (512×512), `Mountain` (640×480), `France` (672×496), `Male` (1024×1024).
   - **3 ảnh phụ cho phép thử CPA:** `Bridge` (256×256), `Mandrill` (512×512), `Airport` (1024×1024).
   - **1 ảnh chưa xác minh nguồn (Figure 10 — Cropping):** bài báo gọi là `Photographer` nhưng không công bố tên file, độ phân giải hay mã băm (bản tái lập chỉ dựng phép tái dựng phụ trên `Waterloo/camera.tif`).
3. Ghi rõ hạn chế của 2 kho bài gốc dùng: số lượng ảnh quá ít (5 ảnh chính), toàn bộ là ảnh xám 8-bit, ra đời đã rất lâu, không có ảnh màu RGB và không có ảnh biên cực đoan.

### Việc 1.2: Khảo sát và kiểm tra tình trạng cập nhật của các CSDL ảnh chuẩn
Truy cập trang chủ chính thức của từng kho dữ liệu (không lấy qua link re-upload trên Kaggle/blog nếu chưa kiểm tra nguồn gốc) để xác minh 6 thông tin bắt buộc:
1. **Tên chính thức & phiên bản CSDL**
2. **Đơn vị phát hành / Nguồn gốc xuất phát** (trường đại học, viện nghiên cứu, hội nghị/bài báo công bố)
3. **Năm ra đời & mốc cập nhật gần nhất**
4. **Tình trạng cập nhật hiện tại:** phân loại rõ:
   - *Đã đóng băng / Kho kinh điển tĩnh* (không thêm ảnh mới nhưng vẫn duy trì tải công khai để đảm bảo khả năng đối sánh lịch sử)
   - *Còn cập nhật / mở rộng theo phiên bản*
   - *Ngừng hỗ trợ / trang gốc không ổn định* (cần lưu bản sao kèm SHA-256)
5. **Quy mô, định dạng gốc, kênh màu & bit-depth** (TIFF/PNG lossless hay JPEG lossy — **ưu tiên tuyệt đối dữ liệu lossless** để không bị nhiễu nén trước khi mã hóa)
6. **Giấy phép sử dụng (License / Citation requirement)** cho mục đích nghiên cứu học thuật.

### Việc 1.3: Hoàn thiện Bảng tổng hợp CSDL cho báo cáo
Sử dụng và xác minh lại từng dòng trong khung bảng chuẩn dưới đây trước khi đưa vào báo cáo:

| STT | Tên CSDL | Nguồn gốc xuất phát | Năm ra đời | Còn cập nhật không? | Đặc điểm kỹ thuật (Định dạng, Kênh, Kích thước) | Vai trò trong đề tài |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **USC-SIPI Image Database** *(Volumes: Miscellaneous, Textures, Aerials...)* | Signal and Image Processing Institute, University of Southern California (Mỹ) | 1977 *(phát hành trực tuyến định kỳ)* | **Tĩnh / Bảo trì lưu trữ** *(kho chuẩn kinh điển, hầu như không thêm ảnh mới nhưng máy chủ vẫn hoạt động công khai)* | TIFF không nén; gồm ảnh xám 8-bit và ảnh màu RGB 24-bit; kích thước chuẩn 256×256, 512×512, 1024×1024 | **Tập gốc `tyag019`** (`Clock`, `Male`, `Airport`) + **Tập RGB mở rộng** (`House 4.1.05`, `Peppers 4.2.07`, `Mandrill 4.2.03`, `Sailboat 4.2.06`…) |
| 2 | **Waterloo BragZone / Greyscale Set** | Fractal Coding and Analysis Group, University of Waterloo (Canada) | Cuối thập niên 1990 | **Không còn cập nhật** *(kho tĩnh kinh điển, giữ nguyên bộ file lịch sử)* | TIFF 8-bit không nén; kích thước đa dạng gồm cả ảnh không vuông (640×480, 672×496) | **Tập gốc `tyag019`** (`Peppers`, `Mountain`, `France`, `Bridge`, `Mandrill`; `Camera` cho tái dựng che khuất) |
| 3 | **Kodak Lossless True Color Image Suite** | Eastman Kodak Company (Mỹ) | 1999 | **Không còn cập nhật** *(bộ benchmark tĩnh cố định 24 ảnh)* | 24 ảnh PNG không nén, RGB 24-bit, kích thước đồng nhất 768×512 hoặc 512×768 | **Tập RGB tự nhiên chất lượng cao** cho RQ3 & đánh giá đa tập dữ liệu (kiểm tra ảnh chữ nhật không vuông) |
| 4 | **BOSSbase 1.01** *(Break Our Steganographic System)* | Nhóm nghiên cứu Steganography & Forensics (Bas, Filler, Pevný — Information Hiding 2011) | 2011 | **Đóng băng ở v1.01** *(chuẩn cố định trong cộng đồng bảo mật ảnh & giấu tin)* | 10.000 ảnh xám 8-bit không nén (PGM), 512×512, chuyển trực tiếp từ ảnh RAW máy ảnh | **Tập mở rộng ảnh xám hiện đại** (rút mẫu phân tầng theo độ phức tạp kết cấu/entropy để tránh thiên lệch vài ảnh kinh điển) |
| 5 | **BSDS500** *(hoặc **DIV2K**)* | UC Berkeley (BSDS500, 2011) / ETH Zürich NTIRE (DIV2K, 2017) | 2011 / 2017 | **Đóng băng làm benchmark** *(DIV2K là chuẩn siêu phân giải hiện đại phổ biến rộng rãi)* | Ảnh màu RGB độ phân giải trung bình đến 2K (PNG lossless đối với DIV2K) | **Tập ảnh màu độ phân giải lớn** (kiểm tra khả năng mở rộng thông lượng và RAM cho RQ1/RQ4) |
| 6 | **Synthetic Edge-Case Suite** *(Tự khởi tạo xác định theo seed)* | Tự thiết kế theo chuẩn kiểm thử phân tích mật mã ảnh (G15) | Khởi tạo trong nghiên cứu này | **Tự quản lý phiên bản** *(tái lập 100% qua script & seed cố định)* | PNG/RAW 8-bit & 24-bit: `All-Zero` (toàn đen), `All-255` (toàn trắng), `Single-Impulse` (1 pixel khác 0), `Checkerboard`, ảnh 2 mức xám | **Kiểm thử biên bắt buộc (RQ3 / G15)** để phát hiện suy biến thống kê & lỗ hổng CPA mà ảnh tự nhiên che khuất |

*(Lưu ý: Nếu bổ sung thêm ảnh y tế như **MedMNIST / TCIA DICOM**, cần kiểm tra rõ định dạng 8-bit hay 12/16-bit và ghi rõ giấy phép trước khi thêm vào bảng.)*

### Việc 1.4: Ghi nhận rủi ro nguồn dữ liệu & chiến lược dự phòng
- Xác minh trực tiếp URL tải của từng kho dữ liệu tại thời điểm làm báo cáo (ghi ngày truy cập cụ thể).
- Nếu chọn BOSSbase 1.01 hoặc DIV2K có dung lượng gốc lớn, ghi rõ **quy tắc lấy mẫu phân tầng có seed cố định** thay vì chọn ảnh bằng tay theo cảm tính.
- Kiểm tra chéo xem có sự **trùng lặp ảnh giữa các kho** không (ví dụ `Peppers` và `Mandrill` có mặt ở cả Waterloo và USC-SIPI với bản xám và bản màu — phải xử lý triệt để ở Bước 4).

---

## 3. Đầu ra bắt buộc của Bước 1 (Deliverables)

1. **Bảng tổng hợp CSDL hoàn chỉnh** (đã xác minh URL, năm phát hành, tình trạng cập nhật, giấy phép và ngày truy cập).
2. **Đoạn phân tích ngắn (150–250 từ)** giải thích *vì sao* chỉ dùng 2 kho của bài báo gốc (`USC-SIPI` + `Waterloo`) là chưa đủ để kết luận tính tổng quát, và *vì sao* việc bổ sung thêm 2–3 tập mở rộng + tập ảnh biên giải quyết trực tiếp khoảng trống G14, G15 và G23.
3. **Danh sách chọn bộ dữ liệu cuối cùng** sẽ dùng cho Bước 4 (tách rõ đâu là tập gốc bài báo, đâu là tập mở rộng).

---

## 4. Checklist hoàn thành Bước 1

- [ ] Đã kiểm tra và ghi rõ **nguồn gốc xuất phát** của mọi CSDL trong bảng.
- [ ] Đã xác minh và ghi rõ **tình trạng còn cập nhật hay đã đóng băng** kèm ngày kiểm tra.
- [ ] Đã kiểm tra định dạng gốc là **không nén (lossless: TIFF/PNG/PGM)** cho mọi tập được chọn.
- [ ] Đã phân biệt rõ **tập ảnh gốc của `tyag019`** với **tập ảnh mở rộng** (RGB, ảnh hiện đại, ảnh biên cực đoan).
- [ ] Đã đánh dấu rõ rủi ro ảnh chưa xác minh nguồn (`Photographer` — Figure 10) để không gộp lẫn vào bộ chuẩn chính.
