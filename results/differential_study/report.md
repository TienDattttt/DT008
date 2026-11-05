# Khảo sát điều kiện Table 5

Đã chạy 26.210 phép so sánh và 103.020 phép quét toàn bộ cửa sổ NPCR. Giữ nguyên
Algorithm 1–2, key và cipher profile. Có 10 keystream mới được sinh đầy đủ từ
nonce ngẫu nhiên đã lưu; các biến thể bản rõ khác replay đúng cùng stream.

Không trường hợp nào trong các tập khảo sát khớp đồng thời NPCR và UACI công bố
khi làm tròn hai chữ số. Với mọi vị trí có thể khớp NPCR trong baseline C/F,
quét hết delta 1…255 vẫn còn sai số UACI tối thiểu 5,9476–10,7680 điểm %.
Giới hạn kết luận là các stream và traversal đã xét, không phải mọi khóa.

Ứng viên gần bảng hơn là **gốc–bản mã**, một cặp so sánh khác phép thử vi sai:

| Ảnh | NPCR paper | Gốc–bản mã | UACI paper | Gốc–bản mã |
| --- | ---: | ---: | ---: | ---: |
| Clock | 99,58 | 99,615479 | 35,36 | 35,411060 |
| Peppers | 99,61 | 99,607086 | 31,00 | 30,987755 |
| Mountain | 99,61 | 99,625000 | 35,20 | 35,185436 |
| France | 99,59 | 99,610875 | 35,82 | 35,849627 |
| Male | 99,61 | 99,605846 | 32,52 | 32,530313 |

Kết quả hỗ trợ một giả thuyết về cặp ảnh so sánh; không xác nhận protocol tác
giả, không đổi nhãn diagnostic thành bằng chứng chống vi sai. Tập 26.210 có 30
ca đặt 0/255 không đổi pixel, được giữ làm control. Vị trí `fitted_paper_npcr`
là fit riêng từng ảnh, không phải common protocol được khám phá.

Toàn bộ dữ liệu: [measurements.csv](measurements.csv), [plan.json](plan.json),
[summary.json](summary.json), [quét cửa sổ](npcr_window/measurements.csv).
Mọi tie vẫn có trong CSV; summary giữ đại diện Pareto, không chỉ những hàng đẹp.
Các thử nghiệm được người dùng cho phép hậu nghiệm, không phải preregistration.

Phân tích, kiểm chứng và cách chạy lại:
[báo cáo tổng hợp](../../docs/protocol_resolution.md).
