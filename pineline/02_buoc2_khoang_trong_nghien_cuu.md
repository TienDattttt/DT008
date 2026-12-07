# Bước 2: Đọc Sâu Bài Gốc & Các Bài Survey Để Tìm Toàn Bộ Khoảng Trống Nghiên Cứu

> **Yêu cầu từ bài giảng của thầy:** Đọc sâu vào bài báo gốc kèm các bài survey để tìm ra khoảng trống nghiên cứu. Kiến trúc/mô hình trong bài gốc dù đã có hiệu suất/chỉ số rất cao nhưng vẫn tồn tại khoảng trống — phải **liệt kê đầy đủ tất cả khoảng trống** trước khi chọn mục tiêu giải quyết.

## Skill & Công cụ phù hợp cho Bước 2

| Skill / Công cụ | Phạm vi | Cách áp dụng tại Bước 2 |
| --- | --- | --- |
| **`citation-verification`** *(Trọng tâm)* | Nội bộ (`.agents/skills/`) | Chạy kiểm toán tự động toàn bộ trích dẫn/DOI/arXiv trong `Phân Tích Mật Mã tyag019.md` qua Crossref, DataCite, OpenAlex, arXiv và Retraction Watch để sửa sạch các footnote lệch/link chết. |
| **`security-audit`** | Hệ thống | Soát sâu bề mặt tấn công Algorithms 1–2 của `tyag019` (KPA/CPA trùng nonce, malleability, nén entropy seed) để đảm bảo danh sách `G1–G23` không bỏ sót lỗ hổng mật mã nào. |
| **`colab-mcp`** + **`statistical-analysis`** | MCP + Nội bộ | Chạy `notebooks/02_audit_tyag019_forensics.ipynb` trên Colab Pro+ xác nhận bằng số thực nghiệm z-score Wu et al., tốc độ trôi dương token và phân phối seed RNG. |
| **`scientific-writing`** + **`unslop-academic-writing`** | Nội bộ (`.agents/skills/`) | Khôi phục công thức LaTeX chuẩn, giữ truy vết từng trang/bảng của `tyag019.pdf` và làm sạch văn phong AI cho bản báo cáo Bước 2. |

---

## 1. Trạng thái hiện tại của Bước 2

Bạn đã hoàn thành bản phân tích sâu và lưu tại [Phân Tích Mật Mã tyag019.md](../Phân%20Tích%20Mật%20Mã%20tyag019.md) (và bản Word [phantich.docx](../phantich.docx)). Bản phân tích này đã đạt được 4 kết quả lớn:
1. **Giải phẫu mật mã Algorithms 1–2** của [tyag019.pdf](../references/tyag019.pdf) và tách bạch rạch ròi giữa *thống kê bề mặt* với *an toàn mật mã thực chất*.
2. **Phát hiện 3 lỗi pháp y toán học sâu:**
   - UACI ở Table 5 khớp chính xác với $100 \times \text{MAE}(\text{Table 9})/255$ trên cả 5 ảnh và lệch từ $-53{,}3\sigma$ đến $+57{,}5\sigma$ ngoài vùng chấp nhận $\alpha = 0{,}01$ của Wu et al. (2011).
   - Quy tắc hiệu chỉnh ma trận $O$ tạo **trôi dương số lượng token** ($\mathbb{E}[\Delta M] \approx +12{,}77$ token/bước), khiến toàn bộ 256 chuyển tiếp bão hòa liên tục, biến `halt recovery` thành mã chết, đồng thời hạt giống `seed = sum(M_temp)` bị nén chỉ còn ~12,25 bit entropy hiệu dụng.
   - Phương trình giải mã $p_i = c_i \oplus k_i \oplus c_{i-1}$ tạo **tính khả biến bản mã có chủ đích (malleability)** không bị phát hiện, trong khi khóa bí mật chiếm 128 KB–1 MB.
3. **Tổng hợp 8 công trình Survey & Cryptanalysis (2020–2026)** từ Elsevier, IEEE, Springer, IACR ePrint.
4. **Liệt kê đầy đủ 23 khoảng trống nghiên cứu (`G1–G23`)** chia theo 6 nhóm.

---

## 2. Bản đồ đầy đủ 23 khoảng trống (`G1–G23`) cần nắm vững

| Nhóm | Mã | Tóm tắt khoảng trống | Mức độ |
| --- | --- | --- | --- |
| **1. Bảo mật mật mã cốt lõi** | `G1` | Khuếch tán vi sai cố định khóa/nonce thất bại do phản hồi XOR tuyến tính 1 chiều | **Cao** |
| | `G2` | Dễ bị tấn công CPA/KPA khôi phục 100% keystream khi trùng nonce | **Cao** |
| | `G3` | Tính khả biến bản mã (malleability) & thiếu hoàn toàn xác thực toàn vẹn (AEAD/MAC) | **Cao** |
| | `G4` | Độ nhạy bản rõ yếu, dòng khóa độc lập hoàn toàn với nội dung bản rõ | **Cao** |
| | `G5` | Đánh giá độ nhạy khóa chỉ mang tính trực quan, thiếu phân tích khóa tương đương & chứng minh hình thức | TB |
| **2. Cấu trúc Petri net & keystream** | `G6` | Trôi dương số lượng token gây bão hòa chuyển tiếp, triệt tiêu động lực học Petri net | **Cao** |
| | `G7` | Cơ chế `halt recovery` thành mã chết / chưa kiểm chứng kịch bản bế tắc & chu kỳ ngắn | TB |
| | `G8` | Sụp đổ entropy tại hạt giống RNG phụ trợ (`seed = sum(M_temp)`, chỉ ~12,25 bit) | TB |
| | `G9` | Thổi phồng cận đếm khóa ($2^{154203}$) tách rời an toàn thực & kích thước khóa quá lớn (128 KB–1 MB) | **Cao** |
| | `G10` | Không tách bạch đóng góp ngẫu nhiên của Petri net so với hàm băm SHA-256 | TB |
| **3. Hiệu năng & triển khai** | `G11` | Lãng phí 96,875% (31/32 byte) đầu ra SHA-256 ở mỗi bước sinh khóa | **Cao** |
| | `G12` | Nút cổ chai duyệt ma trận $256 \times 256$ mỗi byte khóa cứng thông lượng ở ~15 KB/s | **Cao** |
| | `G13` | Phụ thuộc tuần tự cứng, mâu thuẫn với đề xuất song song hóa trong *Future work* | TB |
| **4. Phạm vi dữ liệu & biên** | `G14` | Chỉ hỗ trợ ảnh xám 8-bit; chưa giải quyết ảnh màu RGB liên kênh & ảnh y tế | **Cao** |
| | `G15` | Thiếu hoàn toàn kiểm thử ảnh biên cực đoan (`all-zero`, `all-255`, nhị phân) | **Cao** |
| | `G16` | Chưa phân tích đánh đổi toán học giữa khuếch tán/toàn vẹn với chống nhiễu/che khuất | TB |
| **5. Phương pháp luận & tái lập** | `G17` | Bỏ trống hàng loạt siêu tham số (`N_size`, `N_mixing`, `N_warmup`, RNG, serialize) | **Cao** |
| | `G18` | Sai lệch giao thức/số liệu vi sai (Table 5 khớp $100\times\text{MAE}/255$, trượt Wu et al. 2011) | **Cao** |
| | `G19` | Kiểm định NIST chỉ có 16 P-value đơn lẻ, thiếu tầng 2 (Proportion + Uniformity) và 188 subtest | TB |
| | `G20` | Thiếu định lượng $\chi^2$ histogram, Local Shannon Entropy (LSE) và bảng số cho nhiễu | TB |
| | `G21` | Thiếu minh bạch nguồn tệp ảnh, tọa độ mặt nạ Figure 10 và có lỗi biên tập ký hiệu | Thấp |
| **6. Đối sánh Baseline** | `G22` | Không có đối sánh trực tiếp với chuẩn công nghiệp (AES-CTR/GCM, ChaCha20) trên cùng phần cứng | **Cao** |
| | `G23` | Đối sánh thuật toán khác chỉ chép số liệu cũ trên 1 ảnh `Peppers`, không so tốc độ | TB |

---

## 3. Việc QUAN TRỌNG cần làm ngay để chốt sạch Bước 2 (Kiểm toán trích dẫn & số liệu)

Vì [Phân Tích Mật Mã tyag019.md](../Phân%20Tích%20Mật%20Mã%20tyag019.md) được xuất từ công cụ AI Deep Research (Google Docs/Gemini), trước khi đưa vào báo cáo chính thức bạn **bắt buộc phải thực hiện 4 bước hậu kiểm sau**:

### Việc 2.1: Xác minh 100% DOI, tên tác giả, tạp chí và năm xuất bản của 8 bài Survey/Cryptanalysis
Kiểm tra trực tiếp từng DOI qua `https://doi.org/<DOI>` hoặc `https://eprint.iacr.org/...` cho cả 8 bài chính và các bài phụ (Preishuber et al. 2018, Wu et al. 2011, Wu et al. 2013, Chen et al. 2020/2021, Li et al. 2024, Boldyreva et al. 2025/2026...):
- **Cảnh báo phát hiện sớm:** Trong phần *Nguồn trích dẫn* của `Phân Tích Mật Mã tyag019.md`, một số chỉ số footnote đang bị lệch hoặc trỏ sang trang không chính thống (ví dụ: chú thích `2` là `unknown_url`, chú thích `8` trỏ `arxiv.org/pdf/2611.25561`, chú thích `11` trỏ sang bài Deep Learning thay vì Wu et al. 2013 về Local Shannon Entropy, chú thích `24` trỏ sang Scribd).
- **Cách xử lý:** Thay toàn bộ link tạm/trôi nổi bằng **DOI chính thức hoặc PDF gốc của nhà xuất bản (IEEE/Elsevier/Springer/NIST/IACR)**; loại bỏ mọi trích dẫn không mở kiểm tra được nguồn gốc.

### Việc 2.2: Tự kiểm chứng lại bằng Notebook trên Colab 3 phát hiện toán học ở Mục 1.3
Tạo notebook `notebooks/02_audit_tyag019_forensics.ipynb` chạy trực tiếp trên Google Colab Pro+ (nạp dữ liệu từ `references/paper_results.json` và `results/reproduction/`) để kiểm chứng độc lập và xuất bảng/biểu đồ:
1. Kiểm tra đẳng thức `round(100 * mae_encrypted / 255, 2) == uaci` cho cả 5 ảnh và tính lại chính xác z-score theo công thức Wu et al. (2011).
2. Mô phỏng 100.000 bước chạy Petri net với quy tắc điều chỉnh ma trận $O$ của `core.py` để xác nhận thực nghiệm tốc độ **trôi dương token** (so với lý thuyết $+12{,}77$ token/bước), tỷ lệ bước đạt $|T_{\text{enabled}}| = 256$, và tần suất kích hoạt `halt recovery`.
3. Mô phỏng 100.000 cặp khóa/nonce để xác nhận thực nghiệm phân phối chuẩn và entropy thực (~12,25 bit) của `seed = sum(M_temp)`.

### Việc 2.3: Chuẩn hóa lại các công thức bị chuyển thành ảnh `![][imageN]`
File `Phân Tích Mật Mã tyag019.md` hiện có nhiều chỗ hiển thị `![][image1]`, `![][image2]` (do export từ Google Docs) và một dòng bảng bị gãy ở mục *Không gian khóa danh nghĩa*. Cần khôi phục toàn bộ thành ký hiệu LaTeX chuẩn (`$...$`) để dùng sạch sẽ cho báo cáo.

### Việc 2.4: Ghi rõ các thông tin bài báo gốc không công bố
Rà soát đối chiếu trực tiếp với [tyag019.pdf](../references/tyag019.pdf) để chắc chắn mọi khẳng định *"bài báo gốc không công bố"* (`N_size`, `N_mixing`, `N_warmup`, RNG, serialization, số chuỗi NIST, tọa độ mặt nạ Figure 10) đều chính xác từng trang/mục.

---

## 4. Đầu ra bắt buộc của Bước 2 (Deliverables)

1. **Bản báo cáo Phân tích khoảng trống sạch** (đã sửa lỗi công thức LaTeX, đã kiểm chứng 100% DOI/trích dẫn, không còn link chết hay nguồn trôi nổi).
2. **Notebook kiểm chứng toán học (`notebooks/02_audit_tyag019_forensics.ipynb`)** đã chạy đầy đủ output xác nhận bằng số chạy thật 3 phát hiện pháp y (Table 5 vs MAE, trôi dương token Petri net, nén entropy seed RNG).
3. **Bảng tổng hợp đủ 23 khoảng trống `G1–G23`** sẵn sàng làm đầu vào cho Bước 3.

---

## 5. Checklist hoàn thành Bước 2

- [ ] Đã kiểm tra sống và đúng nội dung 100% DOI/URL của 8 bài survey/cryptanalysis chính và các bài nền tảng.
- [ ] Đã loại bỏ/thay thế các footnote lỗi (`unknown_url`, Scribd, link sai bài).
- [ ] Đã chạy notebook `02_audit_tyag019_forensics.ipynb` trên Colab xác nhận lại thực nghiệm 3 phát hiện toán học (z-score Wu et al., trôi dương token, entropy seed).
- [ ] Đã sửa toàn bộ ký hiệu `![][imageN]` và dòng bảng gãy trong tài liệu phân tích.
- [ ] Đã rà soát đối chiếu số trang/bảng/mục trích từ `tyag019.pdf`.
