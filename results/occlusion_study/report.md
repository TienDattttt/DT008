# Tái dựng mặt nạ từ Figure 10

Giữ nguyên ảnh camera ứng viên 256×256, key, nonce và cipher; trích union vùng
đen trên hình JPEG công bố thay cho việc đặt 14 hình vuông bằng seed tùy chọn.
Đã lưu đủ 65 threshold × 3 ca = 195 mask/kết quả. Primary 80 được chọn sau
pilot; đây là tái dựng hậu nghiệm, không phải mask nguyên gốc tác giả.

| Ca | Diện tích % | MSE | PSNR dB | Local7/sample SSIM | Global/population SSIM |
| --- | ---: | ---: | ---: | ---: | ---: |
| Corner | 19,551086 | 1399,142105 | 16,672185 | 0,799697 | 0,836810 |
| Center | 14,956665 | 1981,671234 | 15,160488 | 0,827827 | 0,743880 |
| Random | **32,778931** | **2822,179565** | **13,624957** | **0,605970544** | 0,674738273 |

Random Table 7: diện tích32,87%, MSE2841,69, PSNR13,60, SSIM0,6059 chưa rõ
convention. MSE từ lệch +25,41% trong baseline cũ xuống −0,68658%; SSIM local
từ0,568980 lên0,605971. Local làm tròn4 là0,6060, chưa khớp chính xác0,6059.
Không cải thiện mọi metric của corner/center; giữ đủ mọi kết quả trong CSV.

Mask projection chỉ resize Boolean mask, không resize ảnh gốc. JPEG/biên panel
có sai số, nguồn/resolution tác giả chưa xác nhận. Chưa phục hồi riêng14rectangle
do các vùng chồng lấp. Ba ca primary đều đối chiếu full decrypt với replay và
đạt; các metric và mask được lưu đầy đủ.

![Mask, bản mã và ảnh khôi phục](figure10_reconstruction.png)

[Plan](plan.json), [195 số đo](measurements.csv), [mọi mask](masks.npz),
[summary và hash](summary.json), [SSIM10conventions](../ssim_figure_study/report.md).
Phân tích đầy đủ: [báo cáo tổng hợp](../../docs/protocol_resolution.md).
