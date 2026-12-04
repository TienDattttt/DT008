"""Compare declared SSIM conventions on saved images without changing the study."""

from __future__ import annotations

import argparse
import csv
import hashlib
import inspect
import json
import math
import platform
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import PIL
import scipy
import skimage
from PIL import Image
from scipy.ndimage import gaussian_filter, uniform_filter
from skimage.metrics import structural_similarity

ROOT = Path(__file__).resolve().parents[1]
MAIN_IMAGES = ("clock", "peppers", "mountain", "france", "male")
DOC_URL = "https://scikit-image.org/docs/0.24.x/api/skimage.metrics.html#skimage.metrics.structural_similarity"
SOURCE_URL = "https://github.com/scikit-image/scikit-image/blob/v0.24.0/skimage/metrics/_structural_similarity.py"
K1, K2, DATA_RANGE = 0.01, 0.03, 255


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: dict | list) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def inventory(run: Path) -> dict[str, str]:
    return {relative(path): sha256(path) for path in sorted(run.rglob("*")) if path.is_file()}


def conventions() -> list[dict]:
    result = []
    for kernel, windows in (("global", (None,)), ("uniform", (3, 7, 11)), ("gaussian", (11,))):
        for window in windows:
            for sample in (False, True):
                covariance = "sample" if sample else "population"
                name = kernel if window is None else f"{kernel}{window}"
                result.append(
                    {
                        "id": f"{name}_{covariance}",
                        "kernel": kernel,
                        "window": window,
                        "sample_covariance": sample,
                        "sigma": 1.5 if kernel == "gaussian" else None,
                        "truncate": 3.5 if kernel == "gaussian" else None,
                    }
                )
    return result


def cases(run: Path, paper: dict, summary: dict, crop: dict, crop_folder: Path) -> list[dict]:
    result = []
    for name in MAIN_IMAGES:
        metrics = summary["images"][name]["metrics"]
        result.append(
            {
                "id": name,
                "group": "main",
                "first": relative(run / "images" / name / "original.png"),
                "second": relative(run / "images" / name / "encrypted.png"),
                "paper_ssim": paper["images"][name]["ssim_encrypted"],
                "saved_global_population": metrics["ssim_global_encrypted"],
                "saved_uniform7_sample": metrics["ssim_encrypted"],
            }
        )
    references = {item["case"]: item for item in paper["cropping"]}
    for item in crop.get("cases", crop.get("primary_cases", [])):
        name = item.get("name", item.get("case"))
        result.append(
            {
                "id": f"crop_{name}",
                "group": "cropping",
                "first": relative(crop_folder / "original.png"),
                "second": relative(crop_folder / f"{name}_recovered.png"),
                "paper_ssim": references[name]["ssim"],
                "saved_global_population": item["ssim_global"],
                "saved_uniform7_sample": item["ssim"],
            }
        )
    return result


def pixels(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        if image.mode != "L":
            raise ValueError(f"Expected unchanged 8-bit grayscale input: {path}")
        return np.asarray(image, dtype=np.uint8).copy()


def moment_score(first: np.ndarray, second: np.ndarray, convention: dict) -> float:
    """Evaluate Eq.12 directly; local moments use an explicitly declared kernel."""
    a, b = first.astype(np.float64), second.astype(np.float64)
    kernel, window = convention["kernel"], convention["window"]
    if kernel == "global":
        u, v = a.mean(), b.mean()
        vx, vy = a.var(), b.var()
        covariance = np.mean((a - u) * (b - v))
        count = a.size
    else:
        if kernel == "uniform":

            def smooth(image):
                return uniform_filter(image, size=window, mode="reflect")
        else:

            def smooth(image):
                return gaussian_filter(image, sigma=1.5, truncate=3.5, mode="reflect")

        u, v = smooth(a), smooth(b)
        vx, vy = smooth(a * a) - u * u, smooth(b * b) - v * v
        covariance = smooth(a * b) - u * v
        count = window**2
    correction = count / (count - 1) if convention["sample_covariance"] else 1
    vx, vy, covariance = vx * correction, vy * correction, covariance * correction
    c1, c2 = (K1 * DATA_RANGE) ** 2, (K2 * DATA_RANGE) ** 2
    score = ((2 * u * v + c1) * (2 * covariance + c2)) / ((u * u + v * v + c1) * (vx + vy + c2))
    if kernel != "global":
        border = (window - 1) // 2
        score = score[border:-border, border:-border]
    return float(np.mean(score))


def library_score(first: np.ndarray, second: np.ndarray, convention: dict) -> float:
    return float(
        structural_similarity(
            first,
            second,
            data_range=DATA_RANGE,
            channel_axis=None,
            win_size=convention["window"],
            gaussian_weights=convention["kernel"] == "gaussian",
            sigma=1.5,
            use_sample_covariance=convention["sample_covariance"],
            K1=K1,
            K2=K2,
        )
    )


def ranking(rows: list[dict], variants: list[dict]) -> list[dict]:
    result = []
    for group in ("main", "cropping", "all"):
        scores = []
        for variant in variants:
            selected = [
                row
                for row in rows
                if row["convention"] == variant["id"] and (group == "all" or row["group"] == group)
            ]
            errors = np.array([row["difference"] for row in selected])
            scores.append(
                {
                    "group": group,
                    "convention": variant["id"],
                    "case_count": len(selected),
                    "mean_absolute_error": float(np.abs(errors).mean()),
                    "root_mean_squared_error": float(np.sqrt(np.mean(errors**2))),
                    "maximum_absolute_error": float(np.abs(errors).max()),
                    "round4_matches": sum(row["round4_match"] for row in selected),
                }
            )
        scores.sort(key=lambda item: (item["mean_absolute_error"], item["convention"]))
        result.extend({"rank": index, **item} for index, item in enumerate(scores, 1))
    return result


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def report(output: Path, plan: dict, result: dict) -> None:
    rows, ranks = result["scores"], result["ranking"]
    crop_option = f" --crop-folder {plan['crop_folder']}" if plan["crop_option_used"] else ""
    lines = [
        "# Khảo sát convention SSIM trên ảnh đã lưu",
        "",
        "Đây là khảo sát hậu nghiệm được người dùng cho phép sau khi đã xem baseline. "
        "Kế hoạch được ghi và hash trước các phép đo mới; không phải preregistration độc lập.",
        "",
        f"Plan SHA-256: `{result['plan_sha256']}`. "
        f"Đã đo {len(rows)} giá trị: 10 convention chung × 8 cặp ảnh; "
        "không thay key, nonce, pixel, mask hoặc số đo baseline.",
        "",
        f"Nguồn ba ca occlusion: `{plan['crop_folder']}`. "
        f"Phân loại: {plan['crop_classification']}. "
        "Năm cặp ảnh chính vẫn lấy từ baseline đã lưu.",
        "",
        "Eq.12 giữ L=255, K1=.01, K2=.03. Population/sample thay normalization của "
        "variance/covariance. Local uniform dùng cửa sổ 3/7/11; Gaussian sigma=1.5 "
        "và truncate=3.5 cho support11. Local pooling bỏ biên bằng bán kính kernel. "
        "Gaussian sample dùng correction 121/120 của scikit-image, không phải một "
        "ước lượng weighted-unbiased riêng.",
        "",
        "[Tài liệu scikit-image 0.24](" + DOC_URL + ") nêu cấu hình Gaussian sigma1.5, "
        "population covariance để khớp Wang et al.; điều đó không xác nhận tác giả "
        "tyag019 dùng cấu hình này. Eq.12 không cho window, pooling hoặc ddof.",
        "",
        "## Toàn bộ kết quả",
        "",
        "| Convention | " + " | ".join(case["id"] for case in plan["cases"]) + " |",
        "| --- | " + " | ".join("---:" for _ in plan["cases"]) + " |",
        "| Paper | " + " | ".join(f"{case['paper_ssim']:.4f}" for case in plan["cases"]) + " |",
    ]
    lookup = {(row["convention"], row["case"]): row for row in rows}
    for variant in plan["conventions"]:
        values = [lookup[variant["id"], case["id"]]["ssim"] for case in plan["cases"]]
        lines.append(f"| {variant['id']} | " + " | ".join(f"{x:.9f}" for x in values) + " |")
    lines += [
        "",
        "## Khoảng cách tới số công bố",
        "",
        "MAE/RMSE ở đây là sai lệch giữa các scalar SSIM, không phải metric độ méo ảnh. "
        "Mỗi cặp ảnh có trọng số bằng nhau trong nhóm. Cột all gồm 5 main + 3 crop, "
        "không cân bằng trọng số hai nhóm. Không chọn convention riêng từng ảnh.",
        "",
        "| Nhóm | Hạng | Convention | MAE | RMSE | Max abs | Khớp round4 |",
        "| --- | ---: | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in ranks:
        lines.append(
            f"| {row['group']} | {row['rank']} | {row['convention']} | "
            f"{row['mean_absolute_error']:.9f} | {row['root_mean_squared_error']:.9f} | "
            f"{row['maximum_absolute_error']:.9f} | {row['round4_matches']}/{row['case_count']} |"
        )
    lines += [
        "",
        "## Diễn giải và hướng sửa",
        "",
        "Các cấu hình gần số công bố là giả thuyết hậu nghiệm trên đúng ciphertext "
        "và crop reconstruction đang có. Không có author ciphertext, source, mask "
        "hoặc SSIM implementation để phân biệt convention với khác key/nonce/input. "
        "Không cấu hình nào được nâng thành cấu hình tác giả chỉ vì gần hơn.",
        "",
        f"16/16 scalar SSIM đã lưu (global population và uniform7 sample trên 8 cặp) "
        f"được kiểm tra lại: {result['saved_value_agreement_checks']} đạt. "
        f"64 phép local SSIM cũng được kiểm tra với công thức moment độc lập: "
        f"{result['independent_local_checks']} đạt. "
        "Không phát hiện bug số học SSIM ở convention đã khai báo.",
        "",
        "Không đổi metric baseline để khớp bảng. Nếu cần một profile metric mới "
        "theo cách đọc Eq.12 toàn ảnh, dùng tên global_population; nếu cần classic "
        "Wang, dùng gaussian11_population với tên rõ. Baseline local7/sample vẫn "
        "là một diagnostic hợp lệ, chưa phải convention tác giả. Giữ các số cũ và "
        "tách kết quả bổ sung; xin implementation tác giả trước khi tuyên bố sửa "
        "đúng SSIM của bài báo.",
        "",
        f"Baseline unchanged: **{result['baseline_unchanged']}**; "
        f"{result['baseline_files_checked']} tệp baseline được so inventory/hash trước–sau. "
        "Hash input/source, phiên bản thư viện, toàn bộ signed/absolute differences "
        "và ranking có trong plan.json/results.json/scores.csv/ranking.csv.",
        "",
        "Chạy lại vào thư mục mới: "
        f"`.venv\\Scripts\\python.exe scripts/study_ssim.py{crop_option} "
        f"--output {relative(output)}/repeat_01`.",
    ]
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=ROOT / "results/reproduction")
    parser.add_argument("--output", type=Path, default=ROOT / "results/ssim_study")
    parser.add_argument(
        "--crop-folder",
        type=Path,
        help="Selected images folder with primary_cases in its parent summary.json",
    )
    args = parser.parse_args()
    run, output = args.run.resolve(), args.output.resolve()
    if not any(
        output.is_relative_to(ROOT / "results" / name)
        for name in ("ssim_study", "ssim_figure_study")
    ):
        raise ValueError("Outputs must stay under results/ssim_study or ssim_figure_study")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Choose a fresh study directory: {output}")
    paper_path = ROOT / "references/paper_results.json"
    summary_path = run / "summary.json"
    crop_folder = (
        args.crop_folder.resolve() if args.crop_folder else run / "cropping_reconstruction"
    )
    crop_path = (crop_folder.parent if args.crop_folder else crop_folder) / "summary.json"
    paper, summary, crop = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in (paper_path, summary_path, crop_path)
    ]
    declared_cases, variants = cases(run, paper, summary, crop, crop_folder), conventions()
    if len(declared_cases) != 8 or {item["id"] for item in declared_cases} != {
        *MAIN_IMAGES,
        "crop_corner",
        "crop_center",
        "crop_random",
    }:
        raise ValueError("The study requires five main images and three named occlusion cases")
    before = inventory(run)
    inputs = {ROOT / case[field] for case in declared_cases for field in ("first", "second")}
    inputs.update((paper_path, summary_path, crop_path, ROOT / "references/article.html"))
    if args.crop_folder:
        inputs.add(crop_path.with_name("plan.json"))
    library_path = Path(inspect.getsourcefile(structural_similarity))
    plan = {
        "schema_version": 1,
        "created_before_measurement_utc": timestamp(),
        "classification": "User-authorized post-hoc convention study, not author identification",
        "scope": "Fixed saved pixels; no key/nonce/seed/mask search or per-image convention choice",
        "paper_equation": "Eq.12; L=255, K1=.01, K2=.03; window/pooling/ddof undisclosed",
        "constants": {"data_range": DATA_RANGE, "K1": K1, "K2": K2},
        "conventions": variants,
        "cases": declared_cases,
        "crop_folder": relative(crop_folder),
        "crop_option_used": args.crop_folder is not None,
        "crop_classification": crop["classification"],
        "analysis": "Report every score; rank common conventions by scalar MAE for main/crop/all",
        "rounding_check": "Python round(score, 4) equals printed paper scalar; descriptive only",
        "input_sha256": {relative(path): sha256(path) for path in sorted(inputs)},
        "script_sha256": sha256(Path(__file__)),
        "baseline_metrics_sha256": sha256(ROOT / "src/petri_cipher/metrics.py"),
        "library_source_sha256": sha256(library_path),
        "sources": {"scikit_image_docs": DOC_URL, "scikit_image_source": SOURCE_URL},
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "scikit_image": skimage.__version__,
            "Pillow": PIL.__version__,
        },
        "baseline_inventory": before,
    }
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "plan.json", plan)
    plan_hash = sha256(output / "plan.json")
    (output / "plan.sha256").write_text(plan_hash + "  plan.json\n", encoding="ascii")
    rows, local_checks, baseline_checks = [], 0, 0
    for case in declared_cases:
        first, second = pixels(ROOT / case["first"]), pixels(ROOT / case["second"])
        if first.shape != second.shape:
            raise ValueError(f"Shape mismatch: {case['id']}")
        for variant in variants:
            direct = moment_score(first, second, variant)
            value = (
                direct if variant["kernel"] == "global" else library_score(first, second, variant)
            )
            if variant["kernel"] != "global":
                if not math.isclose(value, direct, rel_tol=1e-11, abs_tol=1e-12):
                    raise AssertionError(
                        f"Independent local formula mismatch: {case['id']}, {variant}"
                    )
                local_checks += 1
            if variant["id"] in ("global_population", "uniform7_sample"):
                saved = case[f"saved_{variant['id']}"]
                if not math.isclose(value, saved, rel_tol=1e-11, abs_tol=1e-12):
                    raise AssertionError(f"Saved baseline SSIM mismatch: {case['id']}, {variant}")
                baseline_checks += 1
            difference = value - case["paper_ssim"]
            rows.append(
                {
                    "case": case["id"],
                    "group": case["group"],
                    "convention": variant["id"],
                    "paper_ssim": case["paper_ssim"],
                    "ssim": value,
                    "difference": difference,
                    "absolute_difference": abs(difference),
                    "round4_match": round(value, 4) == case["paper_ssim"],
                }
            )
    unchanged = before == inventory(run)
    if not unchanged or sha256(output / "plan.json") != plan_hash:
        raise AssertionError("Baseline or frozen study plan changed during measurement")
    result = {
        "schema_version": 1,
        "completed_utc": timestamp(),
        "plan_sha256": plan_hash,
        "baseline_unchanged": unchanged,
        "baseline_files_checked": len(before),
        "saved_value_agreement_checks": baseline_checks,
        "independent_local_checks": local_checks,
        "scores": rows,
        "ranking": ranking(rows, variants),
    }
    write_json(output / "results.json", result)
    write_csv(output / "scores.csv", rows)
    write_csv(output / "ranking.csv", result["ranking"])
    report(output, plan, result)
    print(
        json.dumps(
            {
                "scores": len(rows),
                "conventions": len(variants),
                "baseline_unchanged": unchanged,
                "output": relative(output),
            }
        )
    )


if __name__ == "__main__":
    main()
