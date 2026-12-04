"""Read-only comparison of the saved study with the locally archived article.

Writes a separate audit directory. Never runs a new cipher profile, changes the
baseline, or treats a published result as an acceptance threshold.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import runpy
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "results/reproduction"
OUTPUT = ROOT / "results/paper_alignment_audit"


class ArticleTables(HTMLParser):
    """Extract the publisher's labelled tables, ignoring duplicate renderings."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: dict[int, list[list[str]]] = {}
        self.number = None
        self.rows: list[list[str]] = []
        self.row = None
        self.cell = None

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "table":
            label = dict(attrs).get("aria-labelledby", "")
            match = re.search(r"label-tbl(\d+)", label)
            self.number = int(match[1]) if match else None
            self.rows = []
        if self.number is not None:
            if tag == "tr":
                self.row = []
            if tag in ("td", "th"):
                self.cell = []

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self.cell is not None:
            if self.row is not None:
                self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        if tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None
        if tag == "table":
            if self.number is not None:
                self.tables.setdefault(self.number, self.rows)
            self.number = None


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def numeric(cell: str) -> float:
    text = re.sub(r"[\s$|]", "", cell).replace("−", "-")
    return float(re.search(r"[-+]?(?:\d+(?:\.\d+)?|\.\d+)", text)[0])


def check_reference(tables: dict, paper: dict) -> list[dict]:
    checks = []

    def check(table: int, item: str, copied: float, observed: float) -> None:
        checks.append(
            {
                "table": table,
                "item": item,
                "reference_json": copied,
                "article": observed,
                "equal": copied == observed,
            }
        )

    for table, fields in (
        (3, ("entropy",)),
        (5, ("npcr", "uaci")),
        (8, ("mse_encrypted", "mse_decrypted")),
        (9, ("mae_encrypted",)),
        (10, ("psnr_encrypted",)),
        (11, ("ssim_encrypted", "ssim_decrypted")),
    ):
        for row in tables[table]:
            name = row[0].lower()
            if name in paper["images"]:
                for index, field in enumerate(fields, 1):
                    check(
                        table, f"{name}.{field}", paper["images"][name][field], numeric(row[index])
                    )
    for row in tables[2]:
        name = row[0].lower()
        if name in paper["images"]:
            for offset, field in ((1, "correlation_original"), (4, "correlation")):
                for index, direction in enumerate(("horizontal", "vertical", "diagonal")):
                    check(
                        2,
                        f"{name}.{field}.{direction}",
                        paper["images"][name][field][direction],
                        numeric(row[offset + index]),
                    )
    for table, field in ((4, "entropy"), (12, "gvd")):
        row = next(row for row in tables[table] if row[0].lower() == "proposed")
        check(table, f"peppers.{field}", paper["images"]["peppers"][field], numeric(row[1]))
    for row in tables[13]:
        name = row[0].lower()
        if name in paper["images"]:
            dimensions = [int(value) for value in re.findall(r"\d+", row[1])]
            for field, value in zip(("width", "height"), dimensions, strict=True):
                check(13, f"{name}.{field}", paper["images"][name][field], value)
            for index, field in ((2, "encryption_seconds"), (3, "decryption_seconds")):
                check(13, f"{name}.{field}", paper["images"][name][field], numeric(row[index]))
    for reference in paper["cpa"]:
        row = next(row for row in tables[6] if row[0].lower() == reference["first"])
        for field, index in (("pixels", 2), ("percentage", 3)):
            check(6, f"{reference['first']}.{field}", reference[field], numeric(row[index]))
    for reference in paper["cropping"]:
        row = next(row for row in tables[7] if row[0].lower().startswith(reference["case"]))
        for index, field in enumerate(("area_percent", "mse", "psnr", "ssim"), 1):
            check(7, f"{reference['case']}.{field}", reference[field], numeric(row[index]))
    nist_names = (
        "Frequency",
        "BlockFrequency",
        "Runs",
        "LongestRun",
        "Rank",
        "FFT",
        "NonOverlappingTemplate",
        "OverlappingTemplate",
        "Universal",
        "LinearComplexity",
        "Serial",
        "ApproximateEntropy",
        "CumulativeSumsForward",
        "CumulativeSumsReverse",
        "RandomExcursions",
        "RandomExcursionsVariant",
    )
    for name, row in zip(nist_names, tables[1][1:], strict=True):
        check(1, name, paper["nist_p_values"][name], numeric(row[1]))
    expected_counts = {
        1: 16,
        2: 30,
        3: 5,
        4: 1,
        5: 10,
        6: 6,
        7: 12,
        8: 10,
        9: 5,
        10: 5,
        11: 10,
        12: 1,
        13: 20,
    }
    observed_counts = {
        table: sum(entry["table"] == table for entry in checks) for table in expected_counts
    }
    identities = {(entry["table"], entry["item"]) for entry in checks}
    if observed_counts != expected_counts or len(identities) != sum(expected_counts.values()):
        raise ValueError("Article reference coverage is incomplete or duplicated")
    return checks


def pixels(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        return np.asarray(image).copy()


def independent_metrics(original: np.ndarray, encrypted: np.ndarray) -> dict:
    """Evaluate the paper formulas without importing petri_cipher.metrics."""
    a, b = original.astype(float), encrypted.astype(float)
    counts = np.bincount(encrypted.ravel(), minlength=256)
    probabilities = counts[counts > 0] / encrypted.size
    mse = float(np.mean((a - b) ** 2))
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    cov = float(np.mean((a - a.mean()) * (b - b.mean())))
    global_ssim = (2 * a.mean() * b.mean() + c1) * (2 * cov + c2)
    global_ssim /= (a.mean() ** 2 + b.mean() ** 2 + c1) * (a.var() + b.var() + c2)
    u, v = uniform_filter(a, 7), uniform_filter(b, 7)
    vx, vy = (
        (uniform_filter(a * a, 7) - u * u) * 49 / 48,
        (uniform_filter(b * b, 7) - v * v) * 49 / 48,
    )
    covariance = (uniform_filter(a * b, 7) - u * v) * 49 / 48
    local = ((2 * u * v + c1) * (2 * covariance + c2)) / ((u * u + v * v + c1) * (vx + vy + c2))

    def angd(image: np.ndarray) -> float:
        center = image[1:-1, 1:-1]
        neighbors = (image[:-2, 1:-1], image[2:, 1:-1], image[1:-1, :-2], image[1:-1, 2:])
        return float(np.mean([(center - neighbor) ** 2 for neighbor in neighbors]))

    before, after = angd(a), angd(b)
    result = {
        "entropy": float(-sum(probabilities * np.log2(probabilities))),
        "mse_encrypted": mse,
        "mae_encrypted": float(np.abs(a - b).mean()),
        "psnr_encrypted": 10 * math.log10(255**2 / mse),
        "ssim_global_encrypted": float(global_ssim),
        "ssim_encrypted": float(local[3:-3, 3:-3].mean()),
        "gvd": (after - before) / (after + before),
    }
    for field, image in (("correlation_original", a), ("correlation", b)):
        result[field] = {}
        for name, x, y in (
            ("horizontal", image[:, :-1], image[:, 1:]),
            ("vertical", image[:-1, :], image[1:, :]),
            ("diagonal", image[:-1, :-1], image[1:, 1:]),
        ):
            result[field][name] = float(np.corrcoef(x.ravel(), y.ravel())[0, 1])
    return result


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    watched = [ROOT / "data/manifest.json", ROOT / "src/petri_cipher/core.py"]
    watched += [path for path in RUN.rglob("*") if path.is_file()]
    baseline_hashes = {str(path.relative_to(ROOT)): sha256(path) for path in watched}
    paper = read_json(ROOT / "references/paper_results.json")
    study = read_json(RUN / "summary.json")
    parser = ArticleTables()
    parser.feed((ROOT / "references/article.html").read_text(encoding="utf-8"))
    reference_checks = check_reference(parser.tables, paper)
    metric_checks, comparisons, exact_recovery = [], [], []
    original_correlation_rounding_matches = []
    for name, entry in study["images"].items():
        original = pixels(ROOT / f"data/raw/{name}.tif")
        encrypted = pixels(RUN / f"images/{name}/encrypted.png")
        recovered = pixels(RUN / f"images/{name}/decrypted.png")
        exact_recovery.append({"image": name, "equal": bool(np.array_equal(original, recovered))})
        measured = independent_metrics(original, encrypted)
        for field, value in measured.items():
            values = value.items() if isinstance(value, dict) else [(None, value)]
            for direction, actual in values:
                saved = entry["metrics"][field]
                published = paper["images"][name].get(field)
                if direction:
                    saved, published = saved[direction], published[direction]
                metric_checks.append(
                    {
                        "image": name,
                        "metric": field,
                        "direction": direction,
                        "saved": saved,
                        "independent": actual,
                        "equal_within_tolerance": math.isclose(
                            saved, actual, rel_tol=1e-11, abs_tol=1e-10
                        ),
                    }
                )
                if field == "ssim_global_encrypted":
                    published = paper["images"][name]["ssim_encrypted"]
                if published is None:
                    continue
                comparisons.append(
                    {
                        "image": name,
                        "metric": field,
                        "direction": direction,
                        "paper": published,
                        "measured": actual,
                        "difference": actual - published,
                        "relative_difference_percent": 100 * (actual - published) / abs(published)
                        if published
                        else None,
                        "comparison_limit": (
                            "SSIM implementation unconfirmed; conventions reported separately"
                            if field.startswith("ssim")
                            else "Declared profile; author key/nonce and sampling unavailable"
                        ),
                    }
                )
                if field == "correlation_original":
                    original_correlation_rounding_matches.append(round(actual, 5) == published)
        for operation in ("encryption", "decryption"):
            published = paper["images"][name][f"{operation}_seconds"]
            actual = entry["timing"][f"{operation}_mean_seconds"]
            comparisons.append(
                {
                    "image": name,
                    "metric": f"{operation}_seconds",
                    "direction": None,
                    "paper": published,
                    "measured": actual,
                    "difference": actual - published,
                    "relative_difference_percent": 100 * (actual - published) / published,
                    "comparison_limit": "Different hardware/runtime and nonce repetition policy",
                }
            )

    def add_comparison(name: str, metric: str, published: float, actual: float, limit: str) -> None:
        comparisons.append(
            {
                "image": name,
                "metric": metric,
                "direction": None,
                "paper": published,
                "measured": actual,
                "difference": actual - published,
                "relative_difference_percent": 100 * (actual - published) / abs(published)
                if published
                else None,
                "comparison_limit": limit,
            }
        )

    for name, entry in study["images"].items():
        for metric in ("mse_decrypted", "ssim_decrypted"):
            add_comparison(
                name,
                metric,
                paper["images"][name][metric],
                entry["metrics"][metric],
                "Byte equality checked independently; lossless recovery",
            )
        center = next(case for case in study["differential"][name] if case["position"] == "center")
        for label, values in (
            ("same_nonce", center),
            ("fresh_nonce", study["fresh_nonce_differential"][name]),
        ):
            for metric in ("npcr", "uaci"):
                add_comparison(
                    name,
                    f"{metric}_{label}",
                    paper["images"][name][metric],
                    values[metric],
                    "Author nonce/pixel mutation policy unavailable; conditional comparison",
                )

    cpa_checks = []
    for case, reference in zip(study["cpa"], paper["cpa"], strict=True):
        first = pixels(ROOT / f"data/raw/{case['first']}.tif").ravel()
        second = pixels(ROOT / f"data/raw/{case['second']}.tif").ravel()
        delta = first ^ second
        accumulated = np.bitwise_xor.accumulate(delta)
        count = int(np.count_nonzero(delta != accumulated))
        cpa_checks.append(
            {
                "pair": [case["first"], case["second"]],
                "plaintext_only_count": count,
                "measured_count": case["same_nonce"]["pixels_satisfying_paper_inequality"],
                "paper_count": reference["pixels"],
                "all_equal": count
                == reference["pixels"]
                == case["same_nonce"]["pixels_satisfying_paper_inequality"],
            }
        )
        add_comparison(
            f"{case['first']}/{case['second']}",
            "cpa_same_nonce_percentage",
            reference["percentage"],
            100 * count / first.size,
            "Paper statistic; plaintext-only identity, not a CPA security proof",
        )
    crop = read_json(RUN / "cropping_reconstruction/summary.json")
    for case, reference in zip(crop["cases"], paper["cropping"], strict=True):
        for metric, field in (
            ("area_percent", "effective_area_percent"),
            ("mse", "mse"),
            ("psnr", "psnr"),
            ("ssim", "ssim_global"),
            ("ssim", "ssim"),
        ):
            add_comparison(
                f"camera/{case['name']}",
                field,
                reference[metric],
                case[field],
                "Reconstruction; author pixels/resolution/masks/SSIM unavailable",
            )
    verifier = runpy.run_path(str(ROOT / "scripts/verify_run.py"))["verify"]
    verification = verifier(ROOT, RUN)
    unchanged = all(sha256(ROOT / path) == digest for path, digest in baseline_hashes.items())
    evidence = {
        "audited_at": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(),
        "scope": "Read-only baseline audit; no new image, timing or NIST measurements",
        "audit_script_sha256": sha256(Path(__file__)),
        "source_sha256": {
            str(path.relative_to(ROOT)): sha256(path)
            for path in (
                ROOT / "references/article.html",
                ROOT / "references/paper_results.json",
                RUN / "summary.json",
                RUN / "nist/summary.json",
                RUN / "cropping_reconstruction/summary.json",
            )
        },
        "reference_transcription_checks": reference_checks,
        "independent_metric_checks": metric_checks,
        "original_correlation_rounded_matches": sum(original_correlation_rounding_matches),
        "original_correlation_comparisons": len(original_correlation_rounding_matches),
        "exact_recovery": exact_recovery,
        "cpa_plaintext_only_checks": cpa_checks,
        "published_uaci_equals_normalized_mae_after_rounding": {
            name: round(100 * item["mae_encrypted"] / 255, 2) == item["uaci"]
            for name, item in paper["images"].items()
        },
        "baseline_files_checked": len(baseline_hashes),
        "baseline_unchanged": unchanged,
        "cpa_plaintext_only_matches": sum(item["all_equal"] for item in cpa_checks),
        "baseline_hashes": baseline_hashes,
        "acceptance_policy": (
            "No closeness threshold; differences are descriptive, not significance tests"
        ),
    }
    for filename, content in (("evidence.json", evidence), ("verification.json", verification)):
        (OUTPUT / filename).write_text(
            json.dumps(content, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    with (OUTPUT / "comparison.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(comparisons[0]))
        writer.writeheader()
        writer.writerows(comparisons)
    result = {
        "reference_checks": len(reference_checks),
        "reference_errors": sum(not entry["equal"] for entry in reference_checks),
        "metric_checks": len(metric_checks),
        "metric_errors": sum(not entry["equal_within_tolerance"] for entry in metric_checks),
        "verification": verification["status"],
        "verification_checks": verification["check_count"],
        "baseline_unchanged": unchanged,
        "cpa_plaintext_only_matches": sum(item["all_equal"] for item in cpa_checks),
    }
    print(json.dumps(result))
    if (
        result["reference_errors"]
        or result["metric_errors"]
        or not unchanged
        or verification["error_count"]
        or not all(item["all_equal"] for item in cpa_checks)
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
