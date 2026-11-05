# Khảo sát convention SSIM trên ảnh đã lưu

Đây là khảo sát hậu nghiệm được người dùng cho phép sau khi đã xem baseline. Kế hoạch được ghi và hash trước các phép đo mới; không phải preregistration độc lập.

Plan SHA-256: `ed60b41ad43942a30c031ae87f1e7a5495c5dc6ef3bc32551f36f862325f5b30`. Đã đo 80 giá trị: 10 convention chung × 8 cặp ảnh; không thay key, nonce, pixel, mask hoặc số đo baseline.

Nguồn ba ca occlusion: `results/occlusion_study/selected`. Phân loại: Post-hoc figure-derived mask reconstruction, not author-original masks. Năm cặp ảnh chính vẫn lấy từ baseline đã lưu.

Eq.12 giữ L=255, K1=.01, K2=.03. Population/sample thay normalization của variance/covariance. Local uniform dùng cửa sổ 3/7/11; Gaussian sigma=1.5 và truncate=3.5 cho support11. Local pooling bỏ biên bằng bán kính kernel. Gaussian sample dùng correction 121/120 của scikit-image, không phải một ước lượng weighted-unbiased riêng.

[Tài liệu scikit-image 0.24](https://scikit-image.org/docs/0.24.x/api/skimage.metrics.html#skimage.metrics.structural_similarity) nêu cấu hình Gaussian sigma1.5, population covariance để khớp Wang et al.; điều đó không xác nhận tác giả tyag019 dùng cấu hình này. Eq.12 không cho window, pooling hoặc ddof.

## Toàn bộ kết quả

| Convention | clock | peppers | mountain | france | male | crop_corner | crop_center | crop_random |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Paper | 0.0038 | 0.0070 | 0.0070 | 0.0063 | 0.0075 | 0.7963 | 0.8305 | 0.6059 |
| global_population | 0.005365133 | 0.005145648 | 0.005461629 | 0.002849813 | 0.005588291 | 0.836809821 | 0.743879903 | 0.674738273 |
| global_sample | 0.005365039 | 0.005145623 | 0.005461613 | 0.002849798 | 0.005588286 | 0.836809804 | 0.743879873 | 0.674738239 |
| uniform3_population | 0.010891245 | 0.011059503 | 0.008786778 | 0.009092310 | 0.009862822 | 0.803449032 | 0.842131134 | 0.646869850 |
| uniform3_sample | 0.009640780 | 0.009873574 | 0.007764803 | 0.008141341 | 0.008793555 | 0.803159894 | 0.841996566 | 0.646356039 |
| uniform7_population | 0.009665330 | 0.008450315 | 0.006582263 | 0.006699116 | 0.007685231 | 0.799748692 | 0.827852428 | 0.606078592 |
| uniform7_sample | 0.009481706 | 0.008275493 | 0.006430171 | 0.006560760 | 0.007527461 | 0.799696827 | 0.827826782 | 0.605970544 |
| uniform11_population | 0.009322284 | 0.007798419 | 0.006596203 | 0.006200272 | 0.007470931 | 0.796973867 | 0.813867827 | 0.574175677 |
| uniform11_sample | 0.009250755 | 0.007730080 | 0.006537112 | 0.006146009 | 0.007409009 | 0.796949112 | 0.813855124 | 0.574121927 |
| gaussian11_population | 0.009473753 | 0.009049608 | 0.007056247 | 0.007234737 | 0.008039297 | 0.805984231 | 0.820313654 | 0.596724800 |
| gaussian11_sample | 0.009396839 | 0.008976524 | 0.006992283 | 0.007176545 | 0.007973419 | 0.805949181 | 0.820290487 | 0.596643898 |

## Khoảng cách tới số công bố

MAE/RMSE ở đây là sai lệch giữa các scalar SSIM, không phải metric độ méo ảnh. Mỗi cặp ảnh có trọng số bằng nhau trong nhóm. Cột all gồm 5 main + 3 crop, không cân bằng trọng số hai nhóm. Không chọn convention riêng từng ảnh.

| Nhóm | Hạng | Convention | MAE | RMSE | Max abs | Khớp round4 |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| main | 1 | uniform11_population | 0.001370659 | 0.002502276 | 0.005522284 | 1/5 |
| main | 2 | uniform11_sample | 0.001377741 | 0.002469413 | 0.005450755 | 0/5 |
| main | 3 | uniform7_sample | 0.001563050 | 0.002619241 | 0.005681706 | 1/5 |
| main | 4 | uniform7_population | 0.001663546 | 0.002715644 | 0.005865330 | 0/5 |
| main | 5 | gaussian11_sample | 0.001786209 | 0.002691608 | 0.005596839 | 1/5 |
| main | 6 | gaussian11_population | 0.001850729 | 0.002740807 | 0.005673753 | 0/5 |
| main | 7 | global_sample | 0.002063944 | 0.002182349 | 0.003450202 | 0/5 |
| main | 8 | global_population | 0.002063950 | 0.002182351 | 0.003450187 | 0/5 |
| main | 9 | uniform3_sample | 0.002522811 | 0.003099061 | 0.005840780 | 0/5 |
| main | 10 | uniform3_population | 0.003618532 | 0.004082593 | 0.007091245 | 0/5 |
| cropping | 1 | uniform7_sample | 0.002046863 | 0.002495964 | 0.003396827 | 0/3 |
| cropping | 2 | uniform7_population | 0.002091618 | 0.002512303 | 0.003448692 | 0/3 |
| cropping | 3 | gaussian11_population | 0.009681926 | 0.009690722 | 0.010186346 | 0/3 |
| cropping | 4 | gaussian11_sample | 0.009704932 | 0.009712814 | 0.010209513 | 0/3 |
| cropping | 5 | uniform11_population | 0.016343454 | 0.020684261 | 0.031724323 | 0/3 |
| cropping | 6 | uniform11_sample | 0.016357354 | 0.020714883 | 0.031778073 | 0/3 |
| cropping | 7 | uniform3_sample | 0.019604167 | 0.024602983 | 0.040456039 | 0/3 |
| cropping | 8 | uniform3_population | 0.019916672 | 0.024932713 | 0.040969850 | 0/3 |
| cropping | 9 | global_sample | 0.065322723 | 0.068026450 | 0.086620127 | 0/3 |
| cropping | 10 | global_population | 0.065322730 | 0.068026452 | 0.086620097 | 0/3 |
| all | 1 | uniform7_sample | 0.001744480 | 0.002573704 | 0.005681706 | 1/8 |
| all | 2 | uniform7_population | 0.001824073 | 0.002641227 | 0.005865330 | 0/8 |
| all | 3 | gaussian11_sample | 0.004755730 | 0.006317041 | 0.010209513 | 1/8 |
| all | 4 | gaussian11_population | 0.004787427 | 0.006317539 | 0.010186346 | 0/8 |
| all | 5 | uniform11_population | 0.006985457 | 0.012820018 | 0.031724323 | 1/8 |
| all | 6 | uniform11_sample | 0.006995096 | 0.012834568 | 0.031778073 | 0/8 |
| all | 7 | uniform3_sample | 0.008928319 | 0.015264097 | 0.040456039 | 0/8 |
| all | 8 | uniform3_population | 0.009730334 | 0.015605521 | 0.040969850 | 0/8 |
| all | 9 | global_sample | 0.025785986 | 0.041693235 | 0.086620127 | 0/8 |
| all | 10 | global_population | 0.025785993 | 0.041693237 | 0.086620097 | 0/8 |

## Diễn giải và hướng sửa

Các cấu hình gần số công bố là giả thuyết hậu nghiệm trên đúng ciphertext và crop reconstruction đang có. Không có author ciphertext, source, mask hoặc SSIM implementation để phân biệt convention với khác key/nonce/input. Không cấu hình nào được nâng thành cấu hình tác giả chỉ vì gần hơn.

16/16 scalar SSIM đã lưu (global population và uniform7 sample trên 8 cặp) được kiểm tra lại: 16 đạt. 64 phép local SSIM cũng được kiểm tra với công thức moment độc lập: 64 đạt. Không phát hiện bug số học SSIM ở convention đã khai báo.

Không đổi metric baseline để khớp bảng. Nếu cần một profile metric mới theo cách đọc Eq.12 toàn ảnh, dùng tên global_population; nếu cần classic Wang, dùng gaussian11_population với tên rõ. Baseline local7/sample vẫn là một diagnostic hợp lệ, chưa phải convention tác giả. Giữ các số cũ và tách kết quả bổ sung; xin implementation tác giả trước khi tuyên bố sửa đúng SSIM của bài báo.

Baseline unchanged: **True**; 345 tệp baseline được so inventory/hash trước–sau. Hash input/source, phiên bản thư viện, toàn bộ signed/absolute differences và ranking có trong plan.json/results.json/scores.csv/ranking.csv.

Chạy lại vào thư mục mới: `.venv\Scripts\python.exe scripts/study_ssim.py --crop-folder results/occlusion_study/selected --output results/ssim_figure_study/repeat_01`.
