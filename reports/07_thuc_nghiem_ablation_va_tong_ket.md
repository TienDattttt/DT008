# Bước 7: Chỉ Mục Báo Cáo Thực Nghiệm Chính Thức, Ablation & So Sánh Đa Baseline

Toàn bộ báo cáo tổng hợp chi tiết, bảng số liệu chính thức, 4 biểu đồ 300-DPI và bằng chứng kiểm toán độc lập `0 mismatches` của Bước 7 được lưu tại một nguồn chân lý duy nhất theo đúng quy chuẩn của `pineline/07`:

- **Báo cáo tổng hợp chính thức:** [results/final_benchmark/report.md](../results/final_benchmark/report.md)
- **Notebook thực nghiệm đã chạy đầy đủ trên Google Colab Pro+ (`46` cell, `0` lỗi):** [notebooks/05_final_benchmark_and_verification.ipynb](../notebooks/05_final_benchmark_and_verification.ipynb)
- **Báo cáo cổng kiểm toán độc lập (`STATUS = PASSED`, `11/11` kiểm tra, `0 mismatches`):** [results/final_benchmark/verification.json](../results/final_benchmark/verification.json)
- **Thư mục dữ liệu raw đầy đủ (`28` tệp `.csv`/`.json` kèm SHA-256):** [results/final_benchmark/runs/20261207_colab_pro_plus/](../results/final_benchmark/runs/20261207_colab_pro_plus/)
- **Bộ 4 biểu đồ kết quả 300-DPI:**
  - [Hình 1: Động lực học mạng Petri `M0` (`10⁴` bước) vs `RC-SPN` (`10⁶` bước)](../results/final_benchmark/figures/fig1_petri_dynamics_1M.png)
  - [Hình 2: Phân phối vi sai cố định nonce (`100` phép thử/ảnh) trên Grayscale vs RGB](../results/final_benchmark/figures/fig2_ablation_differential_boxplots.png)
  - [Hình 3: Thông lượng đơn luồng qua 6 kích thước & Hệ số tăng tốc vs `M0`](../results/final_benchmark/figures/fig3_throughput_scaling_and_speedup.png)
  - [Hình 4: Săn phản ví dụ hộp trắng RGB (`G14`) & Kiểm định NIST Tầng 2 (`G10`)](../results/final_benchmark/figures/fig4_rgb_correlation_and_nist_l2.png)
