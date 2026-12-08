https://canva.link/zhuabuzgqv1dyh1
# Tái lập mã hóa ảnh bằng Petri net và SHA-256

Dự án học tập tái lập nghiên cứu **Enhancing grayscale image encryption through
Petri net dynamics and hash-extracted keystreams**, Mahadeer và cộng sự,
*Journal of Cybersecurity* 12(1), tyag019 (2026).

Nguồn duy nhất xác định thuật toán và thực nghiệm:
[bài báo](https://academic.oup.com/cybersecurity/article/12/1/tyag019/8728273),
[DOI](https://doi.org/10.1093/cybsec/tyag019).

**Bắt đầu đọc kết quả ở [results/reproduction/report.md](results/reproduction/report.md).**
Số liệu chạy thật và tham số nằm trong
[results/reproduction/summary.json](results/reproduction/summary.json).

Đánh giá mức độ bám bài báo và sai lệch từng nhóm kết quả:
[bản đối chiếu chuyên sâu](docs/paper_project_alignment.md).

Kiểm toán độc lập source hiện tại theo năm hạng mục, kèm hàm/số dòng,
trạng thái và bằng chứng kiểm chứng mới:
[codebase audit](docs/codebase_audit.md).

Khảo sát tiếp theo về vi sai, SSIM và mặt nạ Figure 10:
[kết quả và cách chạy lại](docs/protocol_resolution.md). Đây là study hậu nghiệm
được yêu cầu riêng; baseline cũ vẫn được giữ nguyên.

## Notebook từ đầu đến cuối

Mở [01_reproduce_tyag019.ipynb](notebooks/01_reproduce_tyag019.ipynb), chọn kernel
`.venv` và chạy từ trên xuống. File đã có output thực thi, bảng ánh xạ Tables
1–13 / Figures 1–10, metric, hình ảnh và biểu đồ.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-notebook.lock
.\.venv\Scripts\python.exe scripts/execute_notebook.py
```

Mặc định `REBUILD = False`: dùng artifact baseline, tính lại metric/biểu đồ,
chạy full Clock, giải mã khóa sai, noise, mặt nạ Figure 10, SSIM và NIST chính
thức. Timing năm ảnh và grid khảo sát được ghi rõ là số đo đã lưu.
Đổi `REBUILD = True` để chạy lại toàn image workflow/NIST/cropping/verification
vào thư mục mới; có thể mất hàng chục phút. Các study hậu nghiệm vẫn thuộc
baseline cũ và chỉ được dùng sau kiểm tra tương thích ciphertext/hash.

Mỗi lần chạy ghi CSV, NIST raw output và `execution.json` vào một thư mục mới
dưới `results/notebook_runs/`. Executor dùng đúng interpreter gọi nó, không
đăng ký kernel toàn cục và chỉ lưu output vào notebook khi Run All thành công.
Kiểm tra cấu trúc/code mà không thực thi bằng `--check-only`.

## Phạm vi và tính trung thực của tái lập

Lõi cài đặt theo hai hình giả mã Algorithms 1–2, gồm Petri net 256 places và 256
transitions, nonce XOR vào marking, RNG xác định, mixing/warm-up, hồi phục khi
không có transition được kích hoạt, SHA-256 từng trạng thái, và XOR phản hồi byte
bản mã trước đó. Mỗi SHA-256 chỉ lấy byte đầu tiên. Token không bị giảm modulo 256.

Bài báo không công bố giá trị cụ thể của N_size, N_mixing, N_warmup, RNG, cách
serialize trạng thái, thứ tự transition hoặc khóa/nonce thí nghiệm. Dự án dùng
**một cấu hình `declared-v1` công khai trước khi chạy**, không điều chỉnh để khớp
số báo cáo. Vì vậy đây là tái lập thuật toán theo diễn giải được ghi rõ, chưa thể
gọi là tái lập chính xác bản cài đặt không được cung cấp của tác giả.

- [Đối chiếu giả mã](docs/algorithm_spec.md).
- [Lựa chọn để chạy được khi bài báo thiếu thông tin](docs/reproduction_choices.md).
- [Kiểm tra logic phép thử và giới hạn diễn giải](docs/protocol_audit.md).
- [Hướng dẫn review code và bằng chứng](docs/review_guide.md).

## Cấu trúc dự án

```text
configs/reproduction.json       Một cấu hình thực nghiệm công khai
notebooks/01_reproduce_tyag019.ipynb  Notebook có output và đối chiếu paper
src/petri_cipher/
    core.py                     Khóa, trạng thái, Algorithms 1–2
    metrics.py                  Metric theo công thức, float64
    config.py                   Cấu hình có kiểu và preflight trước khi chạy lâu
    artifacts.py                Hash, stage manifests và verification còn hiệu lực
    experiments.py              Quy trình thực nghiệm và lưu số liệu
    figures.py                  Hình từ mảng kết quả chạy thật
    nist.py                     Wrapper bộ NIST STS chính thức
    cropping.py                 Tái dựng che khuất với ảnh ứng viên được ghi rõ
    report.py                   Đối chiếu số chạy với số công bố
    cli.py                      Giao diện dòng lệnh
scripts/
    download_data.py            Tải/kiểm tra TIFF gốc và manifest
    setup_nist.py               Dựng và xác minh công cụ NIST
    verify_run.py               Kiểm tra tính nhất quán bộ kết quả
    verify_paper_compliance.py  Chạy mới ảnh 512x512, đếm SHA/halt và kiểm tra ngưỡng
    audit_paper_alignment.py    Đối chiếu bảng paper, tái tính metric độc lập
    study_differential.py       Khảo sát điều kiện vi sai, lưu tất cả phép so
    study_occlusion.py          Tái dựng union mask từ Figure 10 và kiểm tra sai số
    study_ssim.py               So sánh các convention SSIM với tham số rõ
    execute_notebook.py         Validate và Run All bằng kernel dự án
tests/                          Kiểm thử độc lập thuật toán và metric
data/raw/                       Tám TIFF gốc từ hai kho chính thức
data/manifest.json              URL, kích thước, mode, file/pixel SHA-256
data/sources.lock.json          Checksum nguồn được chốt; không tự repin từ cache
references/                     HTML, giả mã và số công bố để đối chiếu
docs/                           Đặc tả, lựa chọn, audit và review
third_party/nist_sts/            Archive, mã C gốc và kiểm chứng NIST
results/reproduction/            Cấu hình, khóa, nonce, ảnh, số đo và báo cáo
results/paper_alignment_audit/    Bằng chứng đối chiếu độc lập, giữ nguyên baseline
results/notebook_runs/           CSV, NIST và metadata của từng lần chạy notebook
.tools/                         Compiler/binary/cache, không phải mã dự án
.venv/                          Môi trường Python cục bộ
```

## Cài đặt và chạy lại trên Windows x64

Lần chạy lưu sẵn dùng Python 3.11.9. Bài báo dùng Python 3.10; sự khác biệt này
được ghi trong metadata. Các dependency trực tiếp được cố định trong pyproject.toml;
requirements-py311.lock cố định cả dependency gián tiếp của môi trường đã chạy.

Mở PowerShell tại thư mục dự án:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-py311.lock
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
```

Tải hoặc kiểm tra ảnh. Các TIFF giữ nguyên byte/pixel; không lấy ảnh preview:

```powershell
.\.venv\Scripts\python.exe scripts/download_data.py
```

Downloader kiểm tra file hash và pixel hash theo `data/sources.lock.json`.
Tệp cache đã bị sửa gây lỗi; script không lấy hash mới làm chuẩn hoặc ghi đè
nguồn. Chạy lại trên dữ liệu nguyên vẹn giữ nguyên manifest và timestamp.
Nguồn thay đổi cần một lock mới được kiểm tra riêng và truyền qua `--lock`.

Dựng bộ NIST STS 2.1.2 chính thức và đối chiếu dữ liệu tham chiếu NIST.
Script dùng Zig 0.13.0 Windows x64 với checksum cố định, không sửa mã C thống kê:

```powershell
.\.venv\Scripts\python.exe scripts/setup_nist.py --validate
```

Kiểm tra code trước khi chạy thực nghiệm:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check src tests scripts
.\.venv\Scripts\ruff.exe format --check src tests scripts
```

Chạy tuần tự đầy đủ, dùng thư mục output mới để giữ nguyên mọi lần chạy trước:

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:MPLCONFIGDIR = "$PWD\.tools\matplotlib"
.\.venv\Scripts\python.exe -m petri_cipher run --output results/reproduction-02
.\.venv\Scripts\python.exe -m petri_cipher.cropping results/reproduction-02
.\.venv\Scripts\python.exe scripts/verify_run.py results/reproduction-02
.\.venv\Scripts\python.exe -m petri_cipher report --run results/reproduction-02
```

Một lượt đầy đủ xử lý Petri net và SHA-256 hàng triệu lần; có thể mất hàng chục
phút. Không chạy công việc nặng song song khi so sánh thời gian. Script ghi tiến
độ và checkpoint sau mỗi ảnh; kết quả lỗi cũng được giữ lại. Không ghi đè output
cũ, không tự đổi seed và không thử lại cho đến khi NIST đạt.

Kiểm chứng trực tiếp trên Peppers 512×512, với Mandrill làm cặp CPA:

```powershell
.\.venv\Scripts\python.exe -u scripts/verify_paper_compliance.py
```

Script chạy mới các lời gọi mã hóa/giải mã đầy đủ, một warm-up trước lượt đo
thời gian và một lượt mã hóa riêng có bộ đếm SHA-256/halt recovery. Vi sai/CPA
giữ cùng khóa và nonce. Mỗi lần lưu output terminal, ảnh, bản mã, khóa, số đo và
source script vào thư mục mới dưới `results/paper_compliance/`. Exit code 1 nghĩa
là có điều kiện kiểm tra không đạt; script vẫn in đủ kết quả, kể cả vi sai và
khóa sai. Các ngưỡng MSE/SSIM cho khóa sai được ghi rõ là quy ước chẩn đoán.

Cấu hình không hợp lệ, alpha khác 0,01, thiếu NIST executable hoặc yêu cầu nhiều
bit hơn keystream ảnh cung cấp bị chặn trước lần mã hóa đầu tiên. Số lượt timing
được đọc nhất quán bởi runner và verifier. `pipeline.json` ghi các công đoạn sinh
kết quả; `verification.json` ghi phạm vi và kết quả kiểm chứng.

Trên một số sandbox Windows, thư mục tạm mặc định hạn chế thao tác rename.
Có thể đặt fixture kiểm thử vào workspace:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --basetemp=.tmp/pytest-local
```

Đây là fixture synthetic phục vụ test, tách khỏi dữ liệu và kết quả nghiên cứu.

Chỉ dựng lại báo cáo từ số đo đã lưu, không chạy lại thí nghiệm:

```powershell
.\.venv\Scripts\python.exe -m petri_cipher report --run results/reproduction
```

## Dữ liệu và các phép thử

| Ảnh | Kích thước width × height | Nguồn | Vai trò |
| --- | --- | --- | --- |
| Clock | 256 × 256 | USC-SIPI 5.1.12 | Chính, CPA |
| Peppers | 512 × 512 | Waterloo peppers2.tif | Chính, CPA, độ nhạy khóa, nhiễu |
| Mountain | 640 × 480 | Waterloo mountain.tif | Chính, độ nhạy khóa |
| France | 672 × 496 | Waterloo france.tif | Chính |
| Male | 1024 × 1024 | USC-SIPI 5.3.01 | Chính, CPA |
| Bridge | 256 × 256 | Waterloo bridge.tif | CPA |
| Mandrill | 512 × 512 | Waterloo mandrill.tif | CPA |
| Airport | 1024 × 1024 | USC-SIPI 5.3.02 | CPA |

Ảnh trong Hình 10 khớp trực quan với Waterloo camera.tif. Dự án chạy thêm thao tác
che khuất trên ảnh ứng viên 256×256 này bằng cấu hình và tọa độ công khai trong
[cropping_reconstruction.json](configs/cropping_reconstruction.json), giữ nguyên
kết quả trong thư mục con `cropping_reconstruction/`. Đây là phép tái dựng, không
phải Table 7 được tái lập chính xác: tệp/resolution tác giả dùng và mặt nạ gốc chưa
được xác minh. [Bằng chứng đối chiếu ảnh](docs/photographer_investigation.md).
Tám ảnh chính đã tải là ứng viên chính thức khớp tên, loại ảnh và kích thước. Tác giả
không cung cấp hash để xác minh trùng từng pixel.

Metric gồm entropy, tương quan ba hướng, histogram, NPCR/UACI, MSE/MAE/PSNR,
SSIM global theo Equation 12, SSIM local có cấu hình riêng và GVD. Mỗi ảnh có
một warm-up và ba cặp đo mã hóa/giải mã thật. Test cùng nonce và nonce mới được
ghi riêng, vì thay nonce sẽ thay keystream và có thể che khuất độ nhạy với bản rõ.

NIST chạy 15 nhóm của suite chính thức, giữ cả 188 p-value cho cấu hình mặc định.
Một chuỗi 1,000,000 bit là lựa chọn công khai của dự án, không phải thông số đã
được xác nhận của bài báo. Các phép excursion thiếu chu kỳ được ghi không áp
dụng. Không suy ra an toàn mật mã hoặc kiểm định tầng hai từ kết quả này.

## Bằng chứng phục vụ review

`references/paper_results.json` chỉ chứa số công bố. Chỉ `report.py` đọc tệp này;
thuật toán, metric và bộ sinh thí nghiệm không đọc nó. Kết quả chạy thật nằm
trong thư mục results/ và có khóa, nonce, ciphertext, hash ảnh, cấu hình, raw time,
raw NIST cùng nhật ký tiến độ để kiểm tra lại độc lập.

Verifier tái tính mọi metric đưa vào báo cáo, gồm ảnh bản mã, noise, khóa sai và
cropping. Certificate schema 2 gắn với hash và danh mục artifact đã kiểm tra;
đổi metric, nonce, raw NIST, mask hoặc mã kiểm tra làm trạng thái thành `stale`.
Report yêu cầu xác minh lại khi certificate không còn khớp.

Các lượt mới ghi dependency/output manifests theo công đoạn trong `provenance/`,
kèm snapshot mã và tham chiếu dạng văn bản. Report ghi riêng hash số đo,
published references và verification đã đọc. Đổi tham chiếu cần dựng lại báo
cáo; không cần mã hóa lại ảnh chỉ vì thay một ghi chú không liên quan.

Lượt `results/reproduction` được tạo trước thay đổi này. Tám nguồn có hash đã
ghi được lưu trong `provenance/legacy_sources`; báo cáo/verification cũ nằm ở
`provenance/legacy_outputs`. Bản xác minh mới kiểm tra lại số đo và ghi rõ
provenance lịch sử còn thiếu; không coi hash bổ sung hiện tại là dữ liệu đã ghi
lúc sinh ảnh. Xem [biên bản sửa review](docs/review_fixes.md).

Bài báo được dùng theo thông tin xuất bản và giấy phép của nhà xuất bản; ảnh
chuẩn và mã NIST giữ thông tin nguồn riêng. Xem thông báo tại hai kho ảnh trước
khi dùng lại ảnh trong một ấn phẩm khác.
