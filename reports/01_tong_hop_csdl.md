# Bước 1: Bảng Tổng Hợp CSDL, Nguồn Gốc Xuất Phát & Tình Trạng Cập Nhật

- **Đề tài:** Phản biện, cải thiện và đánh giá hệ mã hóa ảnh dựa trên động lực học mạng Petri (`tyag019`, Mahadeer et al., 2026)
- **Tài liệu quy trình tham chiếu:** [01_buoc1_tong_hop_csdl.md](../pineline/01_buoc1_tong_hop_csdl.md)
- **Ngày kiểm tra trực tuyến & xác minh thư mục:** `2026-12-07` (UTC, xác nhận qua HTTP `Date` header từ máy chủ gốc và API Crossref/OpenAlex)
- **Skill áp dụng:** `citation-verification` (kiểm chứng DOI/tình trạng rút bài qua Crossref, DataCite, OpenAlex), `scientific-writing` (truy vết bằng chứng nguồn gốc, tách bạch rõ phần đã xác minh với phần chưa xác minh)

---

## 1. Kiểm kê dữ liệu gốc của bài báo `tyag019` (Việc 1.1)

Đối chiếu trực tiếp bài báo gốc [tyag019.pdf](../references/tyag019.pdf) (mục *Security analysis* trang 7, *CPA* trang 13, *Cropping analysis* trang 13–15, *Data availability* trang 17) với bản khóa dữ liệu tái lập [manifest.json](../data/manifest.json) và [sources.lock.json](../data/sources.lock.json):

- Mục *Data availability* (trang 17) chỉ nêu hai kho nguồn chung là **University of Waterloo Image Repository** (`https://links.uwaterloo.ca/Repository.html`) và **USC-SIPI Image Database** (`https://sipi.usc.edu/database/database.php`), **không** công bố tên tệp cụ thể, đường dẫn từng ảnh hay mã băm SHA-256.
- Toàn bộ 8 tệp TIFF không nén trong `data/raw/` đều khớp tên gọi, kiểu ảnh xám 8-bit (`mode = L`) và kích thước công bố, được gắn trạng thái trung thực là `matching_official_candidate_not_author_confirmed` (khớp ứng viên chính thức nhưng chưa thể chứng minh trùng từng byte với tệp tác giả lưu trên máy).

### Bảng 1.1: Hồ sơ kiểm kê 8 ảnh gốc và 1 ảnh chưa xác minh nguồn trong `tyag019`

| STT | Tên trong bài báo | Kho nguồn ứng viên | Mã / Tệp nguồn | Kích thước | Định dạng & Bit-depth | Thí nghiệm trong `tyag019` | Trạng thái xác minh nguồn |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `Clock` | USC-SIPI (Misc) | `5.1.12` | 256×256 | TIFF, Grayscale 8-bit | Chính (Fig. 4, Tables 2–5, 8–11, 13), CPA (Table 6) | Ứng viên chính thức khớp kích thước/tên (`data/raw/clock.tif`) |
| 2 | `Peppers` | Waterloo (GreySet2) | `peppers2.tif` | 512×512 | TIFF, Grayscale 8-bit | Chính, CPA, Độ nhạy khóa (Fig. 7), Nhiễu (Fig. 8), So sánh (Tables 4, 12) | Ứng viên chính thức khớp kích thước/tên (`data/raw/peppers.tif`) |
| 3 | `Mountain` | Waterloo (GreySet2) | `mountain.tif` | 640×480 | TIFF, Grayscale 8-bit | Chính, Độ nhạy khóa (Fig. 7) | Ứng viên chính thức khớp kích thước/tên (`data/raw/mountain.tif`) |
| 4 | `France` | Waterloo (GreySet2) | `france.tif` | 672×496 | TIFF, Grayscale 8-bit | Chính | Ứng viên chính thức khớp kích thước/tên (`data/raw/france.tif`) |
| 5 | `Male` | USC-SIPI (Misc) | `5.3.01` | 1024×1024 | TIFF, Grayscale 8-bit | Chính, CPA (Table 6) | Ứng viên chính thức khớp kích thước/tên (`data/raw/male.tif`) |
| 6 | `Bridge` | Waterloo (GreySet1) | `bridge.tif` | 256×256 | TIFF, Grayscale 8-bit | Phụ — CPA (Table 6, Fig. 9) | Ứng viên chính thức khớp kích thước/tên (`data/raw/bridge.tif`) |
| 7 | `Mandrill` | Waterloo (GreySet2) | `mandrill.tif` | 512×512 | TIFF, Grayscale 8-bit | Phụ — CPA (Table 6, Fig. 9) | Ứng viên chính thức khớp kích thước/tên (`data/raw/mandrill.tif`) |
| 8 | `Airport` | USC-SIPI (Misc) | `5.3.02` | 1024×1024 | TIFF, Grayscale 8-bit | Phụ — CPA (Table 6, Fig. 9) | Ứng viên chính thức khớp kích thước/tên (`data/raw/airport.tif`) |
| 9 | *(Chưa đặt tên trong bài; hồ sơ tái lập ghi `Photographer`)* | Chưa xác minh *(khớp trực quan với `Waterloo/camera.tif`)* | Không công bố | Không công bố *(ứng viên: 256×256)* | Không công bố | Che khuất / Cropping (Fig. 10, Table 7, tr. 13–15) | **Chưa xác minh nguồn (`unavailable_images`)** — tách riêng khỏi tập chuẩn chính; ảnh ứng viên lưu riêng tại `references/camera_candidate.tif` |

**Hạn chế cốt lõi của dữ liệu trong `tyag019`:**
1. **Quy mô quá nhỏ:** Chỉ 5 ảnh chính (cộng 3 ảnh phụ cho CPA), toàn bộ xuất phát từ hai kho lịch sử thập niên 1970–1990.
2. **Đơn kênh tuyệt đối:** 100% là ảnh xám 8-bit; hoàn toàn thiếu ảnh màu RGB 24-bit để kiểm tra rò rỉ tương quan liên kênh R–G–B (`G14`).
3. **Thiếu kiểm thử biên cực đoan:** Không có bất kỳ ảnh đồng nhất hoặc nhị phân (`all-zero`, `all-255`, `single-impulse`, `checkerboard`) để phơi bày lỗi khuếch tán hay suy biến thống kê cục bộ (`G15`).
4. **Thiếu tính minh bạch nguồn tệp ở Figure 10:** Bài báo trình bày ảnh người quay phim (dạng *Cameraman*) trong phép thử che khuất nhưng không ghi tên tệp, nguồn kho, độ phân giải hay tọa độ mặt nạ, khiến Table 7 không thể tái lập chính xác từng pixel.

---

## 2. Khảo sát & Bảng tổng hợp các CSDL ảnh chuẩn (Việc 1.2 & 1.3)

Tất cả các trang chủ và tệp lưu trữ dưới đây đã được truy cập trực tiếp bằng yêu cầu HTTP trong ngày `2026-12-07` (UTC) để xác minh tình trạng hoạt động, mốc cập nhật gần nhất (`Last-Modified`), định dạng tệp thực tế và điều khoản bản quyền.

### Bảng 2.1: Bảng tổng hợp các CSDL đã khảo sát (xác minh ngày `2026-12-07 UTC`)

| STT | Tên CSDL & Phiên bản | Nguồn gốc xuất phát (Đơn vị & Công bố) | Năm ra đời & Mốc cập nhật | Tình trạng cập nhật & Truy cập (`2026-12-07 UTC`) | Đặc điểm kỹ thuật (Quy mô, Định dạng, Kênh, Kích thước) | Giấy phép / Điều khoản sử dụng | Quyết định & Vai trò trong đề tài |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **USC-SIPI Image Database** *(4 volumes: Textures, Aerials, Miscellaneous, Sequences)* | Signal and Image Processing Institute, University of Southern California (Mỹ); tài liệu danh mục `SIPI_Database.pdf` (Allan G. Weber) | **1977** *(bản băng từ đầu tiên; hệ số đánh số 1981; danh mục PDF cập nhật `2018-03-09`)* | **Đóng băng bảo trì lưu trữ** *(HTTP 200 tại `sipi.usc.edu`; hầu như không thêm ảnh mới, đã gỡ 5 ảnh cũ gồm `lena`, `tiffany`, `elaine.512`, `numbers.512`, `testpat.1k`)* | **Lossless TIFF**; Volume *Misc* hiện gồm **44 ảnh** (16 màu RGB 24-bit, 28 xám 8-bit): 14 ảnh 256×256, 26 ảnh 512×512, 4 ảnh 1024×1024 (`misc.zip` ~12,4 MB) | Phục vụ nghiên cứu học thuật; USC-SIPI **không giữ bản quyền** đa số ảnh quét cũ (không cấp giấy phép xuất bản riêng); ảnh chụp/tạo tại USC (vd. `4.1.07`, `4.1.08`, `gray21`, `ruler`) được dùng tự do cho nghiên cứu | **CHỌN** — Tập gốc `tyag019` (`Clock`, `Male`, `Airport`) + Tập mở rộng **RGB** (`4.1.05 House`, `4.1.06 Tree`, `4.1.07 Jelly beans`, `4.2.01 Splash`, `4.2.05 Airplane`, `4.2.06 Sailboat`…) |
| 2 | **University of Waterloo Image Repository** *(BragZone: GreySet1, GreySet2, ColorSet)* | Fractal Coding and Analysis Group, Dept. of Applied Mathematics, University of Waterloo (Canada) | **Cuối thập niên 1990** *(trang hiện tại `Last-Modified: 2009-04-22`)* | **Không còn cập nhật (Kho tĩnh đóng băng)** *(HTTP 200 tại `links.uwaterloo.ca/Repository.html`, giữ nguyên bộ ảnh lịch sử từ 2009)* | **Lossless TIFF** (ngoài ra có raw/tga/gif); gồm **GreySet1** (12 ảnh xám 256×256×8), **GreySet2** (12 ảnh xám 512×512 và không vuông 640×480, 672×496), **ColorSet** (8 ảnh màu RGB) | Ghi chú `Copyright (c) 2009 links.uwaterloo.ca. All rights reserved.`; chuẩn đối sánh học thuật mở thực tế khi trích dẫn đúng nguồn ĐH Waterloo | **CHỌN** — Tập gốc `tyag019` (`Peppers`, `Mountain`, `France`, `Bridge`, `Mandrill`); tách riêng `camera.tif` làm đối chiếu tái dựng Figure 10 |
| 3 | **Kodak Lossless True Color Image Suite** *(PhotoCD `PCD0992`)* | Eastman Kodak Company (Mỹ); bộ chuyển đổi PNG không nén phổ biến nhất do Rich Franzen lưu trữ (`r0k.us`) | **1999** *(bản PNG trên `r0k.us` có `Last-Modified: 2008-08-23`)* | **Không còn cập nhật (Benchmark tĩnh cố định)** *(Ảnh trực tiếp `r0k.us/.../kodim01..24.png` trả HTTP 200; trang chỉ mục HTML trả HTTP 403 với script tự động; mirror GitHub `lemire/kodakimagecollection` trùng khớp byte 100%)* | **24 ảnh Lossless PNG**, RGB 24-bit (8-bit/kênh), kích thước chữ nhật đồng nhất **768×512** (ngang) hoặc **512×768** (dọc) | Phát hành rộng rãi cho sử dụng nghiên cứu/đánh giá thuật toán không hạn chế trong cộng đồng xử lý ảnh (không có bài báo DOI riêng) | **CHỌN** — Tập mở rộng **RGB tự nhiên chất lượng cao** cho `RQ3` và kiểm thử kích thước không vuông |
| 4 | **BOSSbase 1.01** *(Break Our Steganographic System)* | Nhóm tổ chức cuộc thi BOSS (Patrick Bas, Tomáš Filler, Tomáš Pevný — *IH 2011*, DOI `10.1007/978-3-642-24178-9_5`); lưu trữ chính thức tại DDE Lab, Binghamton University (Mỹ) | **2011** *(tệp `BOSSbase_1.01.zip` trên DDE Lab `Last-Modified: 2016-08-25`; trang tải cập nhật `2023-04-25`)* | **Đóng băng ở phiên bản v1.01** *(HTTP 200 trực tiếp tại `dde.binghamton.edu/download/ImageDB/BOSSbase_1.01.zip`, dung lượng 1.671.626.159 byte ≈ 1,56 GiB)* | **10.000 ảnh Lossless PGM**, Grayscale 8-bit, kích thước đồng nhất **512×512**, chuyển đổi trực tiếp từ ảnh RAW của 7 máy ảnh kỹ thuật số | Miễn phí cho nghiên cứu học thuật & phi lợi nhuận; yêu cầu trích dẫn Bas et al. (2011) | **CHỌN** — Nguồn **ảnh xám hiện đại đa dạng kết cấu** (rút mẫu phân tầng theo 3 mức Entropy với seed cố định ở Bước 4) |
| 5 | **DIV2K** *(DIVerse 2K resolution images — NTIRE 2017/2018)* | Computer Vision Laboratory, ETH Zürich (Thụy Sĩ) — Agustsson & Timofte (*IEEE CVPRW 2017*, DOI `10.1109/CVPRW.2017.150`) | **2017** *(trang chủ `Last-Modified: 2019-02-28`; `DIV2K_train_HR.zip` 2017-02-14; `DIV2K_valid_HR.zip` `2026-10-08`)* | **Đóng băng tập ảnh chuẩn** *(HTTP 200 trực tiếp tại `data.vision.ee.ethz.ch/cvl/DIV2K/`; `DIV2K_valid_HR.zip` ≈ 428 MiB, `DIV2K_train_HR.zip` ≈ 3,29 GiB)* | **1.000 ảnh RGB độ phân giải 2K** (800 train HR + 100 valid HR công khai; 100 test HR giữ kín), định dạng **Lossless PNG 24-bit** | Chỉ dùng cho **nghiên cứu học thuật (academic research purpose only)**; bản quyền từng ảnh thuộc chủ sở hữu gốc; trích dẫn Agustsson & Timofte (2017) | **CHỌN (`DIV2K_valid_HR`)** — Tập **ảnh màu RGB độ phân giải lớn (~2K)** kiểm tra khả năng mở rộng thông lượng & RAM (`RQ1`/`RQ4`) |
| 6 | **Synthetic Edge-Case Suite** *(Tự khởi tạo xác định)* | Tự thiết kế trong nghiên cứu này theo chuẩn phân tích mật mã ảnh (`G15`) | **2026** *(khởi tạo bằng notebook Bước 4 với seed cố định)* | **Tự quản lý phiên bản trong Git** *(tái lập chính xác 100% từng byte qua `notebooks/03_dataset_prep_and_eda.ipynb`)* | **Lossless PNG / mảng `uint8` thuần** cho cả Grayscale 8-bit và RGB 24-bit tại 256×256 & 512×512: `all_zero`, `all_255`, `single_impulse`, `checkerboard` / `binary_2level` | Dữ liệu tổng hợp tạo trong dự án, mở hoàn toàn cho tái lập nghiên cứu | **CHỌN (Bắt buộc)** — Tập **ảnh biên cực đoan (`T4`)** kiểm thử điểm gãy thống kê, LSE và CPA/vi sai (`RQ3`/`G15`) |
| — | *BSDS500 (đã khảo sát để đối chiếu)* | Computer Vision Group, UC Berkeley (Mỹ) — Arbeláez et al. (*IEEE TPAMI 2011*, DOI `10.1109/TPAMI.2010.161`; mở rộng từ BSDS300, Martin et al. *ICCV 2001*, DOI `10.1109/ICCV.2001.937655`) | **2011** *(gói tài nguyên cập nhật tháng 1/2013; `BSR_bsds500.tgz` `Last-Modified: 2013-01-22`)* | Đóng băng làm benchmark *(HTTP 200 tại `www2.eecs.berkeley.edu`, ~70,8 MB)* | 500 ảnh tự nhiên (481×321, gốc Corel), **định dạng JPEG mất mát (`.jpg`)** *(xác nhận trực tiếp trong kho lưu trữ `BSDS300-images.tgz`)* | Benchmark học thuật mở của UC Berkeley | **LOẠI BỎ** — Vi phạm nguyên tắc dữ liệu không nén (ảnh `.jpg` chứa nhiễu lượng tử hóa khối 8×8 DCT trước khi mã hóa); thay thế hoàn toàn bằng **DIV2K (PNG lossless)** |

> **Ghi chú phạm vi ngoài (Out-of-Scope):** Các kho ảnh y tế như **MedMNIST** (kích thước mặc định quá nhỏ 28×28 cho kiểm định tương quan/LSE của mã hóa ảnh 2D) hay **TCIA DICOM** (độ sâu 12/16-bit, đa lát cắt 3D và yêu cầu giấy phép dữ liệu lâm sàng riêng) không được đưa vào bộ benchmark 8-bit/24-bit cốt lõi ở nghiên cứu này, phù hợp với phạm vi đóng khung ở Bước 3.

---

## 3. Phân tích rủi ro nguồn dữ liệu & chiến lược dự phòng (Việc 1.4)

1. **Rủi ro chặn truy cập tự động & mất ổn định liên kết:**
   - Khi kiểm tra trực tiếp ngày `2026-12-07 UTC`, trang chỉ mục `https://r0k.us/graphics/kodak/` trả mã **HTTP 403** đối với yêu cầu tự động, trong khi đường dẫn tệp ảnh trực tiếp `https://r0k.us/graphics/kodak/kodak/kodim01.png`–`kodim24.png` trả **HTTP 200** bình thường.
   - **Dự phòng:** Lưu kèm mirror công khai trùng từng byte `https://github.com/lemire/kodakimagecollection` (đã đối chiếu `kodim01.png` đều đúng `736.501` byte ở cả hai nguồn), đồng thời ở Bước 4 mọi tệp sau khi tải trên Colab Pro+ đều được lưu bền vững vào Google Drive và khóa cứng `file_sha256` + `decoded_pixel_sha256` trong `data/extended_sources.lock.json`.
2. **Rủi ro dung lượng lớn & chọn mẫu cảm tính (BOSSbase 1.01 và DIV2K):**
   - `BOSSbase_1.01.zip` nặng ~1,56 GiB (10.000 ảnh) và `DIV2K_valid_HR.zip` nặng ~428 MiB (100 ảnh 2K). Thay vì tải toàn bộ `DIV2K_train_HR` (3,29 GiB) hoặc chọn ảnh bằng tay dễ gây thiên lệch, Bước 4 sẽ dùng **quy tắc lấy mẫu phân tầng tự động theo seed cố định**: tính Shannon Entropy cho tập nguồn, chia 3 tầng (Thấp / Trung bình / Cao) rồi rút ngẫu nhiên xác định một số ảnh cân bằng cho từng tầng và tách rạch ròi `Dev` với `Test`.
3. **Rủi ro trùng lặp cảnh ảnh giữa các kho (Cross-Repository Overlap):**
   - Các ảnh kinh điển xuất hiện lặp lại giữa **Waterloo** và **USC-SIPI**:
     - `Peppers`: có bản xám 512×512 ở `Waterloo/peppers2.tif` (trong `T1`) và bản màu 512×512 ở `USC-SIPI/4.2.07`.
     - `Mandrill`: có bản xám 512×512 ở `Waterloo/mandrill.tif` (trong `T1`) và bản màu 512×512 ở `USC-SIPI/4.2.03`.
     - `Boat` (`Waterloo/boat.tif` vs `USC-SIPI/boat.512`), `Bridge` (`Waterloo/bridge.tif` 256×256 vs `USC-SIPI/5.2.10` 512×512).
   - **Chiến lược kiểm soát ở Bước 4:** Chạy khử trùng lặp 2 tầng (`decoded_pixel_sha256` + pHash/dHash 64-bit). Tuyệt đối **không** để cùng một cảnh ảnh nằm đồng thời trong `Dev` và `Test`; nếu dùng `USC-SIPI Color` cho `T2`, ưu tiên các cảnh **không trùng** với `T1` (`4.1.05 House`, `4.1.06 Tree`, `4.1.07 Jelly beans`, `4.2.01 Splash`, `4.2.05 Airplane`, `4.2.06 Sailboat`), hoặc tách riêng cặp đối chiếu xám–màu thay vì trộn chung vào trung bình tổng hợp.
4. **Rủi ro bản quyền xuất bản:**
   - USC-SIPI và DIV2K đều nêu rõ không cấp giấy phép bản quyền từ bên thứ ba cho mục đích xuất bản thương mại. Báo cáo học thuật sẽ tuân thủ mục đích nghiên cứu phi lợi nhuận, không sử dụng các ảnh đã bị USC-SIPI gỡ bỏ (`Lena`, `Tiffany`, `Elaine`) và ưu tiên dùng ảnh Kodak / ảnh tổng hợp khi cần minh họa trực quan rộng rãi.

---

## 4. Biện luận lựa chọn bộ dữ liệu (Deliverable 2)

Chỉ đánh giá hệ mã hóa trên hai kho gốc của `tyag019` (`USC-SIPI` và `Waterloo`) là chưa đủ để kết luận tính tổng quát hay độ an toàn mật mã thực chất. Thứ nhất, tập chính của bài báo chỉ gồm 5 ảnh xám 8-bit ra đời từ thập niên 1970–1990; kết quả thống kê tốt trên vài ảnh kinh điển không phản ánh hành vi của thuật toán trên ảnh kỹ thuật số hiện đại hoặc ảnh độ phân giải cao. Thứ hai, dữ liệu gốc thiếu hoàn toàn ảnh màu RGB 24-bit — để ngỏ khoảng trống **`G14`** về tương quan liên kênh R–G–B và khuếch tán chéo kênh — đồng thời không có ảnh biên cực đoan (`all-zero`, `all-255`, `single-impulse`, `checkerboard`) để kiểm chứng khoảng trống **`G15`**, nơi lỗi khuếch tán vi sai và suy biến ngẫu nhiên cục bộ dễ bộc lộ nhất. Thứ ba, bài gốc chỉ đối sánh thuật toán khác bằng cách chép số liệu cũ trên duy nhất một ảnh `Peppers` (**`G23`**). Vì vậy, việc giữ nguyên 8 ảnh gốc làm tập đối chiếu lịch sử, kết hợp bổ sung `USC-SIPI Color` và `Kodak` (RGB lossless), `BOSSbase 1.01` (ảnh xám RAW phân tầng entropy), `DIV2K_valid_HR` (2K PNG lossless, thay cho `BSDS500` nén JPEG mất mát) và `Synthetic Edge-Case Suite`, tạo ra bộ benchmark sạch, bao phủ trực tiếp `RQ1–RQ4`.

---

## 5. Danh sách chốt bộ dữ liệu cuối cùng cho Bước 4 (Deliverable 3)

| Nhóm trong Bước 4 | Tên tập dữ liệu | Nguồn gốc chính thức | Định dạng đầu vào | Vai trò & Phân bổ dự kiến (`Dev` vs `Frozen Test`) |
| --- | --- | --- | --- | --- |
| **Tập gốc bài báo (`T1`)** | 5 ảnh chính + 3 ảnh CPA của `tyag019` | `USC-SIPI` (`5.1.12`, `5.3.01`, `5.3.02`) + `Waterloo` (`peppers2`, `mountain`, `france`, `bridge`, `mandrill`) | TIFF Grayscale 8-bit (đã khóa sẵn trong `data/raw/`) | **Chỉ thuộc `Frozen Test (T1)`** — tuyệt đối không dùng để hiệu chỉnh tham số ở `Dev`; giữ nguyên byte gốc |
| **Tập mở rộng RGB (`T2` + `Dev`)** | **USC-SIPI Color (Misc)** + **Kodak Lossless Suite** | `sipi.usc.edu` (ảnh màu không trùng cảnh `T1`) + `r0k.us` / mirror `lemire/kodakimagecollection` | TIFF & PNG RGB 24-bit không nén | Tách không giao nhau: **2 ảnh** sang `Dev/Calibration`; **8–10 ảnh** sang `Frozen Test (T2)` (gồm cả 256×256, 512×512 và chữ nhật 768×512 / 512×768) |
| **Tập mở rộng ảnh xám hiện đại (`T3` + `Dev`)** | **BOSSbase 1.01** *(rút mẫu phân tầng theo Entropy với seed cố định)* | `dde.binghamton.edu/download/ImageDB/BOSSbase_1.01.zip` | PGM Grayscale 8-bit (512×512) | Tách không giao nhau: **2–3 ảnh** sang `Dev/Calibration`; **15–18 ảnh** (chia đều 3 tầng Entropy Thấp / TB / Cao) sang `Frozen Test (T3)` |
| **Tập mở rộng RGB độ phân giải lớn (`T2-2K` / Stress `RQ1, RQ4`)** | **DIV2K (`DIV2K_valid_HR`)** *(rút mẫu cố định theo seed)* | `data.vision.ee.ethz.ch/cvl/DIV2K/DIV2K_valid_HR.zip` | PNG RGB 24-bit (~2K) | **3–4 ảnh** trong `Frozen Test` để đo thông lượng tuyến tính $O(N)$ và bộ nhớ RAM đỉnh trên ảnh cỡ lớn |
| **Tập ảnh biên cực đoan (`T4` + `Dev`)** | **Synthetic Edge-Case Suite** | Khởi tạo xác định trong `notebooks/03_dataset_prep_and_eda.ipynb` | PNG / `uint8` thuần (8-bit Gray & 24-bit RGB) | **1–2 ảnh** cỡ nhỏ cho `Dev` (kiểm tra nhanh); **8 ảnh** (`all_zero`, `all_255`, `single_impulse`, `checkerboard` × Gray & RGB) vào `Frozen Test (T4)` |
| **Ngoại lệ tách riêng** | `camera_candidate.tif` (Figure 10) | `Waterloo/camera.tif` (`references/camera_candidate.tif`) | TIFF Grayscale 8-bit (256×256) | **Không gộp** vào `T1–T4`; chỉ giữ riêng cho đối chiếu tái dựng phép thử che khuất |
| **Đã loại bỏ** | `BSDS500` | `www2.eecs.berkeley.edu` | JPEG (`.jpg`, nén mất mát) | Loại bỏ minh bạch để bảo toàn 100% tiêu chuẩn lossless |

---

## 6. Nhật ký kiểm chứng trích dẫn (`citation-verification`)

Toàn bộ bài báo khoa học trích dẫn trong Bước 1 đã được kiểm chứng tự động qua `verify_citations.py` (Crossref, DataCite, OpenAlex, Retraction Watch) ngày `2026-12-07 UTC`:

| Khóa trích dẫn | Bài báo / Tài liệu | DOI / URL chính thức | Trạng thái | Rút bài (`is_retracted`) | Ghi chú kiểm toán |
| --- | --- | --- | --- | --- | --- |
| `mahadeer2026tyag019` | Mahadeer A., Arulprakasam R., Gurusamy R., Shang Y. (2026). *Enhancing grayscale image encryption through Petri net dynamics and hash-extracted keystreams*. Journal of Cybersecurity, 12(1), 1–19. | `10.1093/cybsec/tyag019` | **`verified`** | `False` | Khớp trực tiếp với PDF gốc `references/tyag019.pdf` |
| `bas2011boss` | Bas P., Filler T., Pevný T. (2011). *"Break Our Steganographic System": The Ins and Outs of Organizing BOSS*. Information Hiding (LNCS), pp. 59–70. | `10.1007/978-3-642-24178-9_5` | **`verified`** | `False` | Đã phát hiện & sửa lỗi DOI chương sai (`..._15` trỏ nhầm bài *Soft-SCS*) sang đúng `..._5` qua Crossref/OpenAlex |
| `agustsson2017div2k` | Agustsson E., Timofte R. (2017). *NTIRE 2017 Challenge on Single Image Super-Resolution: Dataset and Study*. IEEE CVPRW, pp. 1122–1131. | `10.1109/CVPRW.2017.150` | **`verified`** | `False` | Khớp với BibTeX chính thức trên trang chủ ETH Zürich DIV2K |
| `arbelaez2011bsds500` | Arbeláez P., Maire M., Fowlkes C., Malik J. (2011). *Contour Detection and Hierarchical Image Segmentation*. IEEE TPAMI, 33(5), 898–916. | `10.1109/TPAMI.2010.161` | **`verified`** | `False` | Trích dẫn nguồn của tập BSDS500 đã khảo sát và loại bỏ |
| `martin2001bsds300` | Martin D., Fowlkes C., Tal D., Malik J. (2001). *A database of human segmented natural images and its application to evaluating segmentation algorithms and measuring ecological statistics*. IEEE ICCV, Vol. 2, pp. 416–423. | `10.1109/ICCV.2001.937655` | **`verified`** | `False` | Nguồn gốc 300 ảnh nền JPEG của BSDS500 |
| *Nguồn kho web (không có DOI)* | USC-SIPI (`sipi.usc.edu/database/database.php`, `SIPI_Database.pdf`), Waterloo (`links.uwaterloo.ca/Repository.html`), Kodak (`r0k.us/graphics/kodak/kodak/kodim01..24.png`, mirror `github.com/lemire/kodakimagecollection`) | Xác minh trực tiếp qua HTTP `GET`/`HEAD` | **`live-verified`** (`2026-12-07 UTC`) | N/A | Tài liệu kho dữ liệu học thuật/công nghiệp không cấp DOI; đã ghi nhận ngày truy cập và `Last-Modified` |

---

## 7. Checklist hoàn thành Bước 1

- [x] Đã kiểm tra và ghi rõ **nguồn gốc xuất phát** của mọi CSDL trong bảng (kèm đơn vị phát hành, bài báo DOI đã xác minh hoặc trang lưu trữ chính thức).
- [x] Đã xác minh và ghi rõ **tình trạng còn cập nhật hay đã đóng băng** kèm ngày kiểm tra trực tuyến `2026-12-07 UTC` và header `Last-Modified` thực tế.
- [x] Đã kiểm tra định dạng gốc là **không nén (lossless: TIFF/PNG/PGM)** cho mọi tập được chọn — và loại bỏ minh bạch **BSDS500** sau khi kiểm chứng trực tiếp kho ảnh là JPEG mất mát.
- [x] Đã phân biệt rõ **tập ảnh gốc của `tyag019`** (`T1`: 8 ảnh xám) với **tập ảnh mở rộng** (`T2` RGB, `T3` BOSSbase xám hiện đại, `DIV2K` 2K RGB, `T4` ảnh biên cực đoan).
- [x] Đã đánh dấu rõ rủi ro ảnh chưa xác minh nguồn (`Photographer` / ứng viên `camera_candidate.tif` — Figure 10) để không gộp lẫn vào bộ chuẩn chính.
