# Tái lập nghiên cứu tyag019

Nguồn: [Mahadeer và cộng sự, DOI 10.1093/cybsec/tyag019](https://academic.oup.com/cybersecurity/article/12/1/tyag019/8728273).
Trạng thái thực nghiệm ảnh: **complete**. Bắt đầu UTC: 2026-10-25T16:48:24.052186+00:00;
kết thúc UTC: 2026-10-25T17:07:33.058073+00:00.

Đây là kết quả chạy cấu hình công khai `declared-v1`, theo Algorithms 1–2.
Bài báo không cung cấp đủ tham số để tái lập chính xác bản cài đặt của tác giả.
Không tìm seed, sửa metric hay điều chỉnh thuật toán để khớp bảng kết quả.
Khôi phục chính xác **5/5 ảnh chính**.
Table 7 chưa được tái lập chính xác vì thiếu xác nhận ảnh gốc và hình học mặt nạ.

## 1. Cấu hình và dấu vết kiểm chứng

```json
{
  "profile": "declared-v1",
  "seed": 20261025,
  "cipher": {
    "nonce_bytes": 16,
    "mixing_steps": 256,
    "warmup_steps": 1024
  },
  "timing": {
    "warmup_runs": 1,
    "repeats": 3
  },
  "nist": {
    "sequence_bits": 1000000,
    "sequence_count": 1,
    "alpha": 0.01
  },
  "note": "Operational choices fill published gaps; no parameters are tuned to reported results."
}
```

- Python: `3.11.9 (tags/v3.11.9:de54cf5, Apr  2 2024, 10:12:12) [MSC v.1938 64 bit (AMD64)]`.
- Máy chạy: `Windows-10-10.0.26200-SP0`; `AMD64 Family 25 Model 116 Stepping 1, AuthenticAMD`.
- Khóa: `d077c0fbc5ce770ad1128f24d6902e5b7f1fa917bd2fcabbbe7be379d4f67c0f`.
- Nonce từng ảnh, hash dữ liệu, hash mã nguồn, phiên bản thư viện và mọi lần đo:
  [summary.json](summary.json).
- Cấu hình dùng thật: [config.json](config.json); khóa học tập: [key.npz](key.npz).
- Nguồn và hash của ảnh: [source_manifest.json](source_manifest.json).
- [Lựa chọn khi bài báo thiếu thông tin](../../docs/reproduction_choices.md).
- Đối chiếu giả mã: [algorithm_spec.md](../../docs/algorithm_spec.md).

Xác minh tệp kết quả: **passed**, 651 kiểm tra, 0 lỗi. Chi tiết: [verification.json](verification.json). Phạm vi: image_experiments, nist, cropping_reconstruction.

Lượt sinh ảnh này có provenance lịch sử một phần: tám hash mã nguồn đã ghi được lưu riêng trước sửa. Chứng nhận mới xác minh lại artifact và metric, không bổ sung giả định về những công đoạn chưa được ghi provenance lúc chạy.

Ảnh TIFF gốc được kiểm tra mode L, kích thước, file SHA-256 và pixel SHA-256 trước
khi chạy; không resize, crop hoặc chuyển màu. Có thể xác nhận ảnh phù hợp tên và
kích thước, nhưng chưa thể chứng minh trùng từng pixel với ảnh mà tác giả dùng.

## 2. Thống kê ảnh bản mã

| Ảnh | Entropy bài báo | Entropy chạy lại | max abs(r) bản mã | MSE | MAE | PSNR dB |
| --- | --- | --- | --- | --- | --- | --- |
| Clock | 7.9973 | 7.996980 | 0.001448 | 12200.4989 | 90.2982 | 7.2670 |
| Peppers | 7.9994 | 7.999254 | 0.003582 | 9306.2083 | 79.0188 | 8.4431 |
| Mountain | 7.9994 | 7.999339 | 0.001574 | 12048.8613 | 89.7229 | 7.3213 |
| France | 7.9995 | 7.999542 | 0.004199 | 12471.6121 | 91.4165 | 7.1716 |
| Male | 7.9998 | 7.999823 | 0.000399 | 10311.5115 | 82.9523 | 7.9976 |

Metric dùng toàn bộ pixel và phép trừ float64. Hệ số tương quan được tính trên
tất cả cặp pixel kề nhau. Chi tiết từng hướng và sai lệch từng metric so với bảng
công bố nằm trong [comparison.csv](comparison.csv). Entropy gần 8 hoặc tương quan
gần 0 là quan sát thống kê, không chứng minh bí mật hay an toàn trước mọi tấn công.

GVD Peppers chạy lại: **0.978789**;
bài báo: **0.97875**.
[Histogram gốc và bản mã](figures/histograms.png) cũng được tạo từ dữ liệu chạy thật.

Cận đếm lý thuyết của bài báo được tính lại:
`log2(5^65536 × 246^256) = 154203.163340`, nên cận ít nhất
`2^154203` được xác nhận về mặt đếm cấu trúc khóa. Đây không phải phép đo entropy
khóa hay chứng minh mức an toàn 154203 bit; khóa thực nghiệm được sinh từ seed đã lưu.

![Ảnh gốc, bản mã và ảnh giải mã](figures/image_grid.png)

## 3. Khôi phục ảnh và SSIM

| Ảnh | Trùng từng byte | MSE giải mã | SSIM global giải mã | SSIM global bản mã | SSIM local bản mã |
| --- | --- | --- | --- | --- | --- |
| Clock | True | 0.0 | 1.0 | 0.005365 | 0.009482 |
| Peppers | True | 0.0 | 1.0 | 0.005146 | 0.008275 |
| Mountain | True | 0.0 | 1.0 | 0.005462 | 0.006430 |
| France | True | 0.0 | 1.0 | 0.002850 | 0.006561 |
| Male | True | 0.0 | 1.0 | 0.005588 | 0.007527 |

SSIM global dùng các moment toàn ảnh theo Equation 12. SSIM local dùng cửa sổ
7×7, sample covariance, K1=.01, K2=.03, data_range=255. Cả hai được lưu để tránh
ngầm coi một cấu hình thư viện chưa được tác giả công bố là cấu hình của bài báo.

## 4. Kiểm tra vi sai với nonce được kiểm soát

| Ảnh | NPCR báo % | UACI báo % | NPCR cùng nonce % | UACI cùng nonce % | NPCR nonce mới % | UACI nonce mới % | UACI gốc/bản mã % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Clock | 99.58 | 35.36 | 50.0000 | 0.196078 | 99.6582 | 33.5323 | 35.4111 |
| Peppers | 99.61 | 31.0 | 50.0000 | 0.196078 | 99.5995 | 33.4729 | 30.9878 |
| Mountain | 99.61 | 35.2 | 50.0000 | 0.196078 | 99.5973 | 33.4495 | 35.1854 |
| France | 99.59 | 35.82 | 50.0000 | 0.196078 | 99.6115 | 33.4789 | 35.8496 |
| Male | 99.61 | 32.52 | 50.0000 | 0.196078 | 99.6163 | 33.4951 | 32.5303 |

Cột cùng nonce đổi bit thấp nhất của pixel giữa ảnh. Cột nonce mới đổi cả pixel
và nonce nên không cô lập độ nhạy với bản rõ. Cột gốc/bản mã là chẩn đoán riêng,
không được gọi là phép thử vi sai.

Từ đúng công thức `C[i] = P[i] XOR K[i] XOR C[i-1]`, với cùng khóa và nonce:
`dC[i] = dP[i] XOR dC[i-1]`. Đổi duy nhất byte j bằng XOR 1 giữ nguyên mọi byte
trước j, rồi đổi tất cả byte từ j đến cuối bằng XOR 1. Vì vậy NPCR bằng
`100*(N-j)/N` và UACI bằng `NPCR/255`. Thực nghiệm kiểm tra cả vị trí đầu, giữa,
cuối và xác nhận đẳng thức; không điều chỉnh để thu được NPCR khoảng 99.6%.

Một quan hệ số học trong bảng công bố: cả năm UACI ở Table 5 đều bằng
`100*MAE(Table 9)/255` sau khi làm tròn. Quan hệ này được ghi nhận như giới hạn
diễn giải, không kết luận về cách tác giả thực sự tạo số liệu. Phân tích chi tiết:
[protocol_audit.md](../../docs/protocol_audit.md).

![Vị trí pixel bị đổi và metric vi sai](figures/differential_positions.png)

## 5. Thử nghiệm hai bản rõ được chọn

| Cặp ảnh | Bài báo % | Pixel thỏa cùng nonce | Bất đẳng thức cùng nonce % | Bất đẳng thức nonce mới % | Khôi phục P2 khi cùng nonce | Khôi phục P2 khi nonce mới |
| --- | --- | --- | --- | --- | --- | --- |
| clock / bridge | 99.6429 | 65302 | 99.6429 | 99.5789 | True | False |
| peppers / mandrill | 99.5995 | 261094 | 99.5995 | 99.6147 | True | False |
| male / airport | 99.5999 | 1044381 | 99.5999 | 99.6194 | True | False |

Số đếm cùng nonce khớp chính xác **3/3 cặp** ở Table 6.
Với cùng keystream, `dC` là XOR tích lũy của `dP`, nên điều kiện
`dP[i] != dC[i]` tương đương `dC[i-1] != 0`. Chỉ số này có thể tính chỉ từ
hai bản rõ; không phụ thuộc độ khó dự đoán keystream. Vì thế khớp số đếm không
tự xác nhận kết luận chống CPA.

Phần trăm cao của bất đẳng thức tác giả dùng chưa chứng minh chống CPA.
Với nonce bị tái sử dụng, biết P1 và C1 cho phép lấy
`K[i] = P1[i] XOR C1[i] XOR C1[i-1]`, rồi giải mã bản mã khác cùng keystream.
Đây là phép kiểm tra điều kiện tái sử dụng nonce; không phải kết luận phá được
mọi bản mã dùng nonce mới theo yêu cầu của bài báo.

## 6. Độ nhạy khóa và nhiễu

Độ nhạy khóa thử trên Mountain và Peppers: lật một bit của M0[0] rồi giải mã thật
với nonce gốc. Kết quả và metric nằm trong `key_sensitivity` của summary.json.

| Ảnh | Khôi phục đúng bằng khóa sai | MSE | PSNR | SSIM global | SSIM local |
| --- | --- | --- | --- | --- | --- |
| Mountain | False | 12066.9564 | 7.3148 | 0.004761 | 0.006162 |
| Peppers | False | 9299.8998 | 8.4460 | 0.006333 | 0.009232 |

[Hình độ nhạy khóa](figures/key_sensitivity.png) hiển thị ảnh giải mã thật với khóa sai.

| Mật độ nhiễu | Byte bản mã thực đổi | Byte giải mã thực đổi | MSE | PSNR | SSIM global | SSIM local |
| --- | --- | --- | --- | --- | --- | --- |
| 1% | 2610 | 5187 | 187.3022 | 25.4054 | 0.972088 | 0.788602 |
| 5% | 13052 | 25423 | 897.0937 | 18.6024 | 0.870593 | 0.367246 |
| 10% | 26096 | 49589 | 1774.9506 | 15.6389 | 0.753946 | 0.204162 |
| 25% | 65271 | 114290 | 4052.9558 | 12.0531 | 0.486900 | 0.082911 |

Mỗi lỗi bản mã gây sai khác `e[i] XOR e[i-1]` khi giải mã, nên ảnh hưởng byte hiện
tại và byte kế tiếp, tùy triệt tiêu XOR. Mặt nạ chọn pixel, mặt nạ pixel thực đổi
và ảnh giải mã được giữ trong thư mục noise/. Không xem khả năng đọc được ảnh
bị nhiễu là cơ chế xác thực hoặc bảo đảm toàn vẹn.

![Ảnh giải mã sau nhiễu](figures/noise.png)

## 7. Che khuất bản mã

Đã chạy thêm phép tái dựng trên Waterloo camera.tif 256×256, ảnh khớp trực quan với Hình 10. Chưa xác minh được ảnh tác giả dùng có trùng pixel hoặc resolution này. Mặt nạ vuông được tạo theo tỷ lệ danh nghĩa, quy tắc làm tròn và seed đã công bố trước khi chạy; không điều chỉnh để khớp diện tích Table 7.

| Vùng che | Diện tích thực % | MSE | PSNR | SSIM global | SSIM local |
| --- | --- | --- | --- | --- | --- |
| corner | 19.8303 | 1418.7411 | 16.6118 | 0.834700 | 0.797097 |
| center | 14.9551 | 1960.4784 | 15.2072 | 0.746793 | 0.828683 |
| random | 35.1257 | 3563.7337 | 12.6118 | 0.568169 | 0.568980 |

Đây là tái dựng quy trình che khuất, **không phải tái lập chính xác Table 7**. Tọa độ, mặt nạ, nguồn ảnh, số đo và đối chiếu bảng công bố: [báo cáo riêng](cropping_reconstruction/report.md).

![Tái dựng che khuất](cropping_reconstruction/occlusion_grid.png)

## 8. NIST STS

Dùng **NIST STS 2.1.2 chính thức**, mã C không sửa, alpha=0.01; 1 chuỗi × 1,000,000 bit, đọc MSB trước. Có 161 p-value đạt, 1 không đạt, 26 không đủ điều kiện áp dụng.

| Nhóm kiểm định | Đạt | Không đạt | Không áp dụng |
| --- | --- | --- | --- |
| Frequency | 1 | 0 | 0 |
| BlockFrequency | 1 | 0 | 0 |
| CumulativeSums | 2 | 0 | 0 |
| Runs | 1 | 0 | 0 |
| LongestRun | 1 | 0 | 0 |
| Rank | 1 | 0 | 0 |
| FFT | 1 | 0 | 0 |
| NonOverlappingTemplate | 147 | 1 | 0 |
| OverlappingTemplate | 1 | 0 | 0 |
| Universal | 1 | 0 | 0 |
| ApproximateEntropy | 1 | 0 | 0 |
| RandomExcursions | 0 | 0 | 8 |
| RandomExcursionsVariant | 0 | 0 | 18 |
| Serial | 2 | 0 | 0 |
| LinearComplexity | 1 | 0 | 0 |

P-value không đạt: NonOverlappingTemplate / 000111101: p=0.007628.

Điều kiện chưa đủ: RandomExcursions: J=300, yêu cầu ít nhất 500 chu kỳ; RandomExcursionsVariant: J=300, yêu cầu ít nhất 500 chu kỳ.

Giữ mọi p-value trong [nist/summary.json](nist/summary.json) và raw `results.txt`, `stats.txt` của suite. Các phép thử có nhiều p-value không bị gộp hoặc chọn giá trị thuận lợi để giống Table 1. Bài báo không cung cấp độ dài, số chuỗi hay cấu hình NIST. Đây là kiểm tra tầng một; một chuỗi không đủ cho kết luận về phân phối p-value hoặc tỷ lệ đạt ở tầng hai. Không đồng nhất việc đạt kiểm định thống kê với chứng minh an toàn mật mã. Một p-value dưới ngưỡng trong nhiều phép thử trên một chuỗi cũng chưa tự chứng minh bộ sinh mất an toàn; không thay seed hoặc loại p-value đó khỏi báo cáo.

## 9. Thời gian mã hóa và giải mã

| Ảnh | Mã hóa báo s | Mã hóa chạy s | SD mã hóa s | Giải mã báo s | Giải mã chạy s |
| --- | --- | --- | --- | --- | --- |
| Clock | 4.1009 | 4.3602 | 0.0668 | 3.9323 | 4.3281 |
| Peppers | 16.5407 | 17.2126 | 0.1500 | 15.3325 | 17.5360 |
| Mountain | 19.1429 | 20.2996 | 0.2057 | 18.5561 | 20.3707 |
| France | 19.5121 | 22.0386 | 0.6826 | 19.5239 | 25.5083 |
| Male | 68.6464 | 51.3359 | 0.4667 | 71.8017 | 51.1339 |

1 warm-up đầy đủ và
3 lượt đo mỗi ảnh theo cấu hình đã lưu; mỗi lượt đo gồm
khởi tạo Petri net, warm-up thuật toán, sinh keystream và XOR phản hồi. Không gồm
I/O ảnh hoặc metric. Thử nghiệm vi sai/nhiễu cùng nonce có thể tái dùng keystream
để tính đúng đại số nhưng không dùng cách này trong đo thời gian.
Máy và phiên bản Python khác cấu hình tác giả nên không dùng tỷ số thời gian để
kết luận nhanh hơn hoặc chậm hơn về bản chất thuật toán.

## 10. Phạm vi đã làm và giới hạn còn lại

- Đã cài đặt và kiểm tra Algorithms 1–2 theo diễn giải công khai.
- Đã dùng tám ảnh chuẩn đúng tên, kích thước và ảnh xám 8-bit từ hai kho được nêu.
- Đã đo thống kê, khôi phục, vi sai, độ nhạy khóa, CPA theo chỉ số tác giả, nhiễu,
  thời gian và lưu kết quả quan sát được.
- Table 7 chưa được tái lập chính xác. Phép tái dựng bổ sung, nếu đã chạy, dùng
  ảnh camera khớp trực quan và mặt nạ được khai báo riêng ở mục 7.
- Không thể đồng nhất kết quả này với thí nghiệm tác giả khi thiếu cấu hình RNG,
  serialization, N_size, N_mixing, N_warmup, khóa, nonce và thiết lập NIST.
- Cận không gian khóa công bố không được coi là mức an toàn đã chứng minh.

Mọi số liệu chạy lại đến từ summary.json/NIST raw output. Số công bố được giữ riêng
trong references/paper_results.json và chỉ được nạp ở bước tạo báo cáo.
