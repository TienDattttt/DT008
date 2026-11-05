"""Compare saved measurements with published observations, without fitting them."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from .artifacts import record_stage, verification_status

PAPER_URL = "https://academic.oup.com/cybersecurity/article/12/1/tyag019/8728273"


def _table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
    return "\n".join(lines)


def _number(value: float, digits: int = 6) -> str:
    return f"{value:.{digits}f}"


def _comparison_rows(run: dict, published: dict) -> list[dict]:
    rows = []

    def add(image: str, metric: str, paper_value: float, measured: float | None, note: str) -> None:
        rows.append(
            {
                "image": image,
                "metric": metric,
                "paper": paper_value,
                "measured": measured,
                "measured_minus_paper": measured - paper_value if measured is not None else None,
                "comparison_limit": note,
            }
        )

    for name, item in run["images"].items():
        reference = published["images"][name]
        measured = item["metrics"]
        for metric in (
            "entropy",
            "mse_encrypted",
            "mae_encrypted",
            "psnr_encrypted",
            "mse_decrypted",
            "ssim_decrypted",
            "gvd",
        ):
            if metric in reference:
                add(
                    name,
                    metric,
                    reference[metric],
                    measured[metric],
                    "Declared profile; keys differ",
                )
        add(
            name,
            "ssim_global_encrypted",
            reference["ssim_encrypted"],
            measured["ssim_global_encrypted"],
            "Literal Eq.12, population whole-image moments",
        )
        add(
            name,
            "ssim_local_encrypted",
            reference["ssim_encrypted"],
            measured["ssim_encrypted"],
            "7x7 local diagnostic; author SSIM settings unavailable",
        )
        for field in ("correlation", "correlation_original"):
            for direction, value in reference[field].items():
                add(
                    name,
                    f"{field}_{direction}",
                    value,
                    measured[field][direction],
                    "All adjacent pairs; author sampling configuration unavailable",
                )
        for operation in ("encryption", "decryption"):
            add(
                name,
                f"{operation}_seconds",
                reference[f"{operation}_seconds"],
                item["timing"][f"{operation}_mean_seconds"],
                "Different hardware/runtime",
            )
        center = next(case for case in run["differential"][name] if case["position"] == "center")
        for label, values in (
            ("same_nonce_center", center),
            ("fresh_nonce_center", run["fresh_nonce_differential"][name]),
            ("original_vs_cipher_diagnostic", run["original_vs_cipher"][name]),
        ):
            for metric in ("npcr", "uaci"):
                add(
                    name,
                    f"{metric}_{label}",
                    reference[metric],
                    values[metric],
                    "Conditions differ or unknown; original/cipher is not differential security",
                )
    return rows


def _nist_section(output: Path) -> str:
    path = output / "nist/summary.json"
    if not path.exists():
        return "NIST chưa chạy trong thư mục này. Không có kết luận về Table 1."
    result = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    failures, inapplicable = [], []
    for test in result["tests"]:
        counts = {status: 0 for status in ("pass", "fail", "not_applicable")}
        for sequence in test["sequences"]:
            for value in sequence["p_values"]:
                counts[value["status"]] += 1
                if value["status"] == "fail":
                    failures.append(
                        f"{test['name']} / {value['subtest']}: p={value['p_value']:.6f}"
                    )
            if not sequence["applicable"]:
                inapplicable.append(
                    f"{test['name']}: J={sequence.get('cycles')}, "
                    f"yêu cầu ít nhất {sequence.get('minimum_cycles')} chu kỳ"
                )
        rows.append([test["name"], counts["pass"], counts["fail"], counts["not_applicable"]])
    return (
        f"Dùng **NIST STS 2.1.2 chính thức**, mã C không sửa, alpha={result['alpha']}; "
        f"{result['sequence_count']} chuỗi × {result['sequence_bits']:,} bit, đọc MSB trước. "
        f"Có {result['passed_p_values']} p-value đạt, {result['failed_p_values']} không đạt, "
        f"{result['not_applicable_p_values']} không đủ điều kiện áp dụng.\n\n"
        + _table(["Nhóm kiểm định", "Đạt", "Không đạt", "Không áp dụng"], rows)
        + "\n\nP-value không đạt: "
        + ("; ".join(failures) or "không có")
        + "."
        + "\n\nĐiều kiện chưa đủ: "
        + ("; ".join(inapplicable) or "không có")
        + "."
        + "\n\nGiữ mọi p-value trong [nist/summary.json](nist/summary.json) và raw "
        "`results.txt`, `stats.txt` của suite. Các phép thử có nhiều p-value không bị "
        "gộp hoặc chọn giá trị thuận lợi để giống Table 1. Bài báo không cung cấp độ dài, "
        "số chuỗi hay cấu hình NIST. Đây là kiểm tra tầng một; một chuỗi không đủ cho "
        "kết luận về phân phối p-value hoặc tỷ lệ đạt ở tầng hai. Không đồng nhất việc "
        "đạt kiểm định thống kê với chứng minh an toàn mật mã."
        " Một p-value dưới ngưỡng trong nhiều phép thử trên một chuỗi cũng chưa tự "
        "chứng minh bộ sinh mất an toàn; không thay seed hoặc loại p-value đó khỏi báo cáo."
    )


def _cropping_section(output: Path) -> str:
    path = output / "cropping_reconstruction/summary.json"
    if not path.exists():
        return "Chưa chạy phép tái dựng bổ sung; Table 7 không được coi là đã tái lập."
    result = json.loads(path.read_text(encoding="utf-8"))
    if result["status"] != "complete":
        return "Phép tái dựng che khuất chưa hoàn tất; xem checkpoint riêng."
    rows = [
        [
            case["name"],
            _number(case["effective_area_percent"], 4),
            _number(case["mse"], 4),
            _number(case["psnr"], 4),
            _number(case["ssim_global"]),
            _number(case["ssim"]),
        ]
        for case in result["cases"]
    ]
    return (
        "Đã chạy thêm phép tái dựng trên Waterloo camera.tif 256×256, ảnh khớp trực "
        "quan với Hình 10. Chưa xác minh được ảnh tác giả dùng có trùng pixel hoặc "
        "resolution này. Mặt nạ vuông được tạo theo tỷ lệ danh nghĩa, quy tắc làm tròn "
        "và seed đã công bố trước khi chạy; không điều chỉnh để khớp diện tích Table 7.\n\n"
        + _table(["Vùng che", "Diện tích thực %", "MSE", "PSNR", "SSIM global", "SSIM local"], rows)
        + "\n\nĐây là tái dựng quy trình che khuất, **không phải tái lập chính xác Table 7**. "
        "Tọa độ, mặt nạ, nguồn ảnh, số đo và đối chiếu bảng công bố: "
        "[báo cáo riêng](cropping_reconstruction/report.md).\n\n"
        "![Tái dựng che khuất](cropping_reconstruction/occlusion_grid.png)"
    )


def write_cropping_report(root: Path, output: Path) -> Path:
    folder = output / "cropping_reconstruction"
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    reference_path = root / "references/paper_results.json"
    published = json.loads(reference_path.read_text(encoding="utf-8"))
    measured = [
        [
            case["name"],
            _number(case["effective_area_percent"]),
            _number(case["mse"]),
            _number(case["psnr"]),
            _number(case["ssim_global"]),
            _number(case["ssim"]),
        ]
        for case in summary["cases"]
    ]
    reference = [
        [
            case["case"],
            case["area_percent"],
            case["mse"],
            case["psnr"],
            case["ssim"],
        ]
        for case in published["cropping"]
    ]
    text = (
        "# Figure 10 occlusion reconstruction\n\n"
        "Declared reconstruction, not exact replication of Table 7. "
        "The official Waterloo camera candidate visually matches Figure 10; "
        "author-original pixels, resolution and masks remain unverified.\n\n"
        f"Input: {summary['width']} x {summary['height']}, unchanged 8-bit grayscale TIFF. "
        "Selected ciphertext pixels were replaced with zero, preserving length and nonce.\n\n"
        "## Measured reconstruction\n\n"
        + _table(
            ["Case", "Effective area %", "MSE", "PSNR dB", "Global SSIM", "Local SSIM"], measured
        )
        + "\n\n## Published Table 7 reference\n\n"
        "The following values are references, never inputs to mask generation or metrics.\n\n"
        + _table(["Case", "Effective area %", "MSE", "PSNR dB", "SSIM"], reference)
        + "\n\nMask coordinates, rounding rules and seeds are saved in config.json and "
        "rectangles.json. No mask was adjusted to fit Table 7. Global and local SSIM "
        "are reported separately with the conventions documented for the main study.\n\n"
        "![Occluded ciphertext and recovered images](occlusion_grid.png)\n\n"
        f"[Article]({published['source']})\n"
    )
    path = folder / "report.md"
    path.write_text(text, encoding="utf-8")
    record_stage(
        root,
        output,
        "cropping_report",
        inputs=[
            Path(__file__),
            root / "src/petri_cipher/artifacts.py",
            reference_path,
            folder / "summary.json",
            folder / "config.json",
            folder / "rectangles.json",
        ],
        outputs=[path],
    )
    return path


def write_report(root: Path, output: Path) -> Path:
    root, output = root.resolve(), output.resolve()
    run = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    if run["status"] != "complete":
        raise ValueError(
            "Experiments are incomplete; retain the checkpoint and finish the run first"
        )
    published = json.loads((root / "references/paper_results.json").read_text(encoding="utf-8"))
    comparison = _comparison_rows(run, published)
    with (output / "comparison.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(comparison[0]))
        writer.writeheader()
        writer.writerows(comparison)

    statistical_rows, recovery_rows, timing_rows, differential_rows = [], [], [], []
    for name, item in run["images"].items():
        actual, paper = item["metrics"], published["images"][name]
        defined_correlations = [
            abs(value) for value in actual["correlation"].values() if value is not None
        ]
        statistical_rows.append(
            [
                name.title(),
                _number(paper["entropy"], 4),
                _number(actual["entropy"]),
                _number(max(defined_correlations)) if defined_correlations else "undefined",
                _number(actual["mse_encrypted"], 4),
                _number(actual["mae_encrypted"], 4),
                _number(actual["psnr_encrypted"], 4),
            ]
        )
        recovery_rows.append(
            [
                name.title(),
                item["recovered_exact"],
                actual["mse_decrypted"],
                actual["ssim_global_decrypted"],
                _number(actual["ssim_global_encrypted"]),
                _number(actual["ssim_encrypted"]),
            ]
        )
        timing = item["timing"]
        timing_rows.append(
            [
                name.title(),
                _number(paper["encryption_seconds"], 4),
                _number(timing["encryption_mean_seconds"], 4),
                _number(timing["encryption_std_seconds"], 4),
                _number(paper["decryption_seconds"], 4),
                _number(timing["decryption_mean_seconds"], 4),
            ]
        )
        center = next(case for case in run["differential"][name] if case["position"] == "center")
        fresh = run["fresh_nonce_differential"][name]
        diagnostic = run["original_vs_cipher"][name]
        differential_rows.append(
            [
                name.title(),
                paper["npcr"],
                paper["uaci"],
                _number(center["npcr"], 4),
                _number(center["uaci"], 6),
                _number(fresh["npcr"], 4),
                _number(fresh["uaci"], 4),
                _number(diagnostic["uaci"], 4),
            ]
        )
    cpa_reference = {(case["first"], case["second"]): case for case in published["cpa"]}
    cpa_rows = [
        [
            f"{case['first']} / {case['second']}",
            cpa_reference[(case["first"], case["second"])]["percentage"],
            case["same_nonce"]["pixels_satisfying_paper_inequality"],
            _number(case["same_nonce"]["percentage"], 4),
            _number(case["fresh_nonce"]["percentage"], 4),
            case["same_nonce"]["second_plaintext_recovered_using_first_known_plaintext"],
            case["fresh_nonce"]["second_plaintext_recovered_using_first_known_plaintext"],
        ]
        for case in run["cpa"]
    ]
    cpa_count_matches = sum(
        case["same_nonce"]["pixels_satisfying_paper_inequality"]
        == cpa_reference[(case["first"], case["second"])]["pixels"]
        for case in run["cpa"]
    )
    noise_rows = [
        [
            f"{case['density']:.0%}",
            case["changed_ciphertext_pixels"],
            case["changed_plaintext_pixels"],
            _number(case["mse"], 4),
            _number(case["psnr"], 4),
            _number(case["ssim_global"]),
            _number(case["ssim"]),
        ]
        for case in run["noise"]
    ]
    sensitivity_rows = [
        [
            name.title(),
            case["recovered_exact"],
            _number(case["mse"], 4),
            _number(case["psnr"], 4),
            _number(case["ssim_global"]),
            _number(case["ssim"]),
        ]
        for name, case in run["key_sensitivity"].items()
    ]
    configuration = run["metadata"]["configuration"]
    exact_count = sum(item["recovered_exact"] for item in run["images"].values())
    verification = verification_status(root, output)
    if verification["status"] in {"passed", "failed"}:
        verification_text = (
            f"Xác minh tệp kết quả: **{verification['status']}**, "
            f"{verification.get('check_count', 0)} kiểm tra, "
            f"{verification['error_count']} lỗi. "
            "Chi tiết: [verification.json](verification.json)."
            f" Phạm vi: {', '.join(verification.get('verified_scope', []))}."
        )
    elif verification["status"] == "missing":
        verification_text = "Chưa chạy scripts/verify_run.py cho thư mục này."
    else:
        verification_text = (
            f"Xác minh tệp kết quả: **{verification['status']}**. "
            "Đầu vào hoặc mã kiểm tra đã thay đổi, hoặc chứng nhận chưa ràng buộc đủ dữ liệu; "
            "cần chạy lại scripts/verify_run.py. Không sử dụng kết quả passed cũ."
        )
    if (output / "provenance/legacy_sources.json").exists():
        verification_text += (
            "\n\nLượt sinh ảnh này có provenance lịch sử một phần: tám hash mã nguồn "
            "đã ghi được lưu riêng trước sửa. Chứng nhận mới xác minh lại artifact và metric, "
            "không bổ sung giả định về những công đoạn chưa được ghi provenance lúc chạy."
        )
    statistical_table = _table(
        [
            "Ảnh",
            "Entropy bài báo",
            "Entropy chạy lại",
            "max abs(r) bản mã",
            "MSE",
            "MAE",
            "PSNR dB",
        ],
        statistical_rows,
    )
    recovery_table = _table(
        [
            "Ảnh",
            "Trùng từng byte",
            "MSE giải mã",
            "SSIM global giải mã",
            "SSIM global bản mã",
            "SSIM local bản mã",
        ],
        recovery_rows,
    )
    differential_table = _table(
        [
            "Ảnh",
            "NPCR báo %",
            "UACI báo %",
            "NPCR cùng nonce %",
            "UACI cùng nonce %",
            "NPCR nonce mới %",
            "UACI nonce mới %",
            "UACI gốc/bản mã %",
        ],
        differential_rows,
    )
    cpa_table = _table(
        [
            "Cặp ảnh",
            "Bài báo %",
            "Pixel thỏa cùng nonce",
            "Bất đẳng thức cùng nonce %",
            "Bất đẳng thức nonce mới %",
            "Khôi phục P2 khi cùng nonce",
            "Khôi phục P2 khi nonce mới",
        ],
        cpa_rows,
    )
    noise_table = _table(
        [
            "Mật độ nhiễu",
            "Byte bản mã thực đổi",
            "Byte giải mã thực đổi",
            "MSE",
            "PSNR",
            "SSIM global",
            "SSIM local",
        ],
        noise_rows,
    )
    timing_table = _table(
        ["Ảnh", "Mã hóa báo s", "Mã hóa chạy s", "SD mã hóa s", "Giải mã báo s", "Giải mã chạy s"],
        timing_rows,
    )
    sensitivity_table = _table(
        ["Ảnh", "Khôi phục đúng bằng khóa sai", "MSE", "PSNR", "SSIM global", "SSIM local"],
        sensitivity_rows,
    )
    keyspace_log2_bound = 65536 * math.log2(5) + 256 * math.log2(246)
    text = f"""# Tái lập nghiên cứu tyag019

Nguồn: [Mahadeer và cộng sự, DOI 10.1093/cybsec/tyag019]({PAPER_URL}).
Trạng thái thực nghiệm ảnh: **{run["status"]}**. Bắt đầu UTC: {run["started_at_utc"]};
kết thúc UTC: {run.get("finished_at_utc", "chưa hoàn tất")}.

Đây là kết quả chạy cấu hình công khai `{configuration["profile"]}`, theo Algorithms 1–2.
Bài báo không cung cấp đủ tham số để tái lập chính xác bản cài đặt của tác giả.
Không tìm seed, sửa metric hay điều chỉnh thuật toán để khớp bảng kết quả.
Khôi phục chính xác **{exact_count}/{len(run["images"])} ảnh chính**.
Table 7 chưa được tái lập chính xác vì thiếu xác nhận ảnh gốc và hình học mặt nạ.

## 1. Cấu hình và dấu vết kiểm chứng

```json
{json.dumps(configuration, indent=2, ensure_ascii=False)}
```

- Python: `{run["metadata"]["python"].splitlines()[0]}`.
- Máy chạy: `{run["metadata"]["platform"]}`; `{run["metadata"]["processor"]}`.
- Khóa: `{run["metadata"]["key_fingerprint"]}`.
- Nonce từng ảnh, hash dữ liệu, hash mã nguồn, phiên bản thư viện và mọi lần đo:
  [summary.json](summary.json).
- Cấu hình dùng thật: [config.json](config.json); khóa học tập: [key.npz](key.npz).
- Nguồn và hash của ảnh: [source_manifest.json](source_manifest.json).
- [Lựa chọn khi bài báo thiếu thông tin](../../docs/reproduction_choices.md).
- Đối chiếu giả mã: [algorithm_spec.md](../../docs/algorithm_spec.md).

{verification_text}

Ảnh TIFF gốc được kiểm tra mode L, kích thước, file SHA-256 và pixel SHA-256 trước
khi chạy; không resize, crop hoặc chuyển màu. Có thể xác nhận ảnh phù hợp tên và
kích thước, nhưng chưa thể chứng minh trùng từng pixel với ảnh mà tác giả dùng.

## 2. Thống kê ảnh bản mã

{statistical_table}

Metric dùng toàn bộ pixel và phép trừ float64. Hệ số tương quan được tính trên
tất cả cặp pixel kề nhau. Chi tiết từng hướng và sai lệch từng metric so với bảng
công bố nằm trong [comparison.csv](comparison.csv). Entropy gần 8 hoặc tương quan
gần 0 là quan sát thống kê, không chứng minh bí mật hay an toàn trước mọi tấn công.

GVD Peppers chạy lại: **{run["images"]["peppers"]["metrics"]["gvd"]:.6f}**;
bài báo: **{published["images"]["peppers"]["gvd"]}**.
[Histogram gốc và bản mã](figures/histograms.png) cũng được tạo từ dữ liệu chạy thật.

Cận đếm lý thuyết của bài báo được tính lại:
`log2(5^65536 × 246^256) = {keyspace_log2_bound:.6f}`, nên cận ít nhất
`2^154203` được xác nhận về mặt đếm cấu trúc khóa. Đây không phải phép đo entropy
khóa hay chứng minh mức an toàn 154203 bit; khóa thực nghiệm được sinh từ seed đã lưu.

![Ảnh gốc, bản mã và ảnh giải mã](figures/image_grid.png)

## 3. Khôi phục ảnh và SSIM

{recovery_table}

SSIM global dùng các moment toàn ảnh theo Equation 12. SSIM local dùng cửa sổ
7×7, sample covariance, K1=.01, K2=.03, data_range=255. Cả hai được lưu để tránh
ngầm coi một cấu hình thư viện chưa được tác giả công bố là cấu hình của bài báo.

## 4. Kiểm tra vi sai với nonce được kiểm soát

{differential_table}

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

{cpa_table}

Số đếm cùng nonce khớp chính xác **{cpa_count_matches}/{len(run["cpa"])} cặp** ở Table 6.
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

{sensitivity_table}

[Hình độ nhạy khóa](figures/key_sensitivity.png) hiển thị ảnh giải mã thật với khóa sai.

{noise_table}

Mỗi lỗi bản mã gây sai khác `e[i] XOR e[i-1]` khi giải mã, nên ảnh hưởng byte hiện
tại và byte kế tiếp, tùy triệt tiêu XOR. Mặt nạ chọn pixel, mặt nạ pixel thực đổi
và ảnh giải mã được giữ trong thư mục noise/. Không xem khả năng đọc được ảnh
bị nhiễu là cơ chế xác thực hoặc bảo đảm toàn vẹn.

![Ảnh giải mã sau nhiễu](figures/noise.png)

## 7. Che khuất bản mã

{_cropping_section(output)}

## 8. NIST STS

{_nist_section(output)}

## 9. Thời gian mã hóa và giải mã

{timing_table}

{configuration["timing"]["warmup_runs"]} warm-up đầy đủ và
{configuration["timing"]["repeats"]} lượt đo mỗi ảnh theo cấu hình đã lưu; mỗi lượt đo gồm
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
"""
    path = output / "report.md"
    path.write_text(text, encoding="utf-8")
    inputs = [
        Path(__file__),
        root / "src/petri_cipher/artifacts.py",
        output / "summary.json",
        root / "references/paper_results.json",
        output / "config.json",
        output / "source_manifest.json",
    ]
    for relative in (
        "nist/summary.json",
        "cropping_reconstruction/summary.json",
        "verification.json",
    ):
        dependency = output / relative
        if dependency.exists():
            inputs.append(dependency)
    outputs = [path, output / "comparison.csv"]
    if (output / "cropping_reconstruction/summary.json").exists():
        outputs.append(write_cropping_report(root, output))
    record_stage(root, output, "report", inputs=inputs, outputs=outputs)
    return path
