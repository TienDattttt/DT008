"""Independently remeasure the saved protocol studies without modifying them."""

import csv
import hashlib
import json
import math
import runpy
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

import numpy as np
from PIL import Image

from petri_cipher import core
from petri_cipher.artifacts import verification_status
from scripts.study_ssim import conventions, moment_score

ROOT = Path.cwd()
RUN = ROOT / "results/reproduction"
OUT = ROOT / "results/protocol_resolution"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pixels(path):
    with Image.open(path) as image:
        return np.asarray(image).copy()


def close(a, b):
    assert math.isclose(float(a), float(b), rel_tol=1e-11, abs_tol=1e-10), (a, b)


OUT.mkdir(parents=True, exist_ok=True)
(OUT / "verification_script.py").write_bytes(Path(__file__).read_bytes())
plans = {}
baseline_records = 0
for name in ("differential_study", "occlusion_study", "ssim_study", "ssim_figure_study"):
    folder = ROOT / "results" / name
    plan = read(folder / "plan.json")
    result = read(folder / ("results.json" if name.startswith("ssim") else "summary.json"))
    assert sha(folder / "plan.json") == result["plan_sha256"]
    assert (folder / "plan.sha256").read_text().split()[0] == result["plan_sha256"]
    archive = folder / ("study_ssim_source.py" if name == "ssim_study" else "executed_script.py")
    if archive.exists():
        assert sha(archive) == plan["script_sha256"]
    else:
        assert sha(ROOT / "scripts/study_ssim.py") == plan["script_sha256"]
    originals = plan.get("baseline_hashes", plan.get("baseline_inventory"))
    for path, value in originals.items():
        assert sha(ROOT / path) == value, path
        baseline_records += 1
    for path, value in result.get("artifact_sha256", {}).items():
        assert sha(folder / path) == value, path
    plans[name] = plan

summary = read(RUN / "summary.json")
key = core.load_key(RUN / "key.npz")
config = core.CipherConfig(**summary["metadata"]["cipher"])
plain, old, fresh = {}, {}, {}
for name in summary["images"]:
    original = pixels(ROOT / f"data/raw/{name}.tif")
    encrypted = pixels(RUN / f"images/{name}/encrypted.png")
    cipher = encrypted.ravel()
    old_stream = np.bitwise_xor(original.ravel(), cipher).copy()
    old_stream[1:] ^= cipher[:-1]
    for order in ("C", "F"):
        values = np.frombuffer(original.tobytes(order=order), np.uint8)
        plain[name, order] = values
        old[name, order] = np.bitwise_xor.accumulate(values ^ old_stream)
    for trial, nonce_hex in enumerate(plans["differential_study"]["nonces_hex"][name]):
        stream = (
            ROOT / f"results/differential_study/{name}_trial{trial}_keystream.bin"
        ).read_bytes()
        nonce = bytes.fromhex(nonce_hex)
        assert core.generate_keystream(key, nonce, config, 64) == stream[:64]
        assert (
            ROOT / f"results/differential_study/{name}_trial{trial}_nonce.bin"
        ).read_bytes() == nonce
        for order in ("C", "F"):
            fresh[name, order, str(trial)] = np.bitwise_xor.accumulate(
                plain[name, order] ^ np.frombuffer(stream, np.uint8)
            )

histograms = {}


def recompute_same(row):
    name, order, index = row["image"], row["traversal"], int(row["index"])
    cache_key = name, order, index
    if cache_key not in histograms:
        histograms[cache_key] = np.bincount(old[name, order][index:], minlength=256)
    histogram = histograms[cache_key]
    delta = int(row["xor_delta"])
    absolute_sum = sum(
        int(count) * abs(value - (value ^ delta)) for value, count in enumerate(histogram)
    )
    close(row["npcr"], 100 * (histogram.sum() if delta else 0) / len(old[name, order]))
    close(row["uaci"], 100 * absolute_sum / (255 * len(old[name, order])))


diff_rows = 0
for row in csv.DictReader((ROOT / "results/differential_study/measurements.csv").open()):
    name, order = row["image"], row["traversal"]
    if row["family"] == "same_nonce":
        recompute_same(row)
    elif row["family"] == "original_cipher_diagnostic":
        a, b = plain[name, "C"], old[name, "C"]
        close(row["npcr"], 100 * np.count_nonzero(a != b) / len(a))
        close(row["uaci"], 100 * np.abs(a.astype(float) - b).mean() / 255)
    elif row["family"] == "fresh_random_nonce":
        a, b = old[name, order], fresh[name, order, row["nonce_trial"]].copy()
        b[int(row["index"]) :] ^= int(row["xor_delta"])
        close(row["npcr"], 100 * np.count_nonzero(a != b) / len(a))
        close(row["uaci"], 100 * np.abs(a.astype(float) - b).mean() / 255)
    else:
        values = summary["fresh_nonce_differential"][name]
        close(row["npcr"], values["npcr"])
        close(row["uaci"], values["uaci"])
    diff_rows += 1

window = ROOT / "results/differential_study/npcr_window"
window_result = read(window / "summary.json")
assert sha(window / "plan.json") == window_result["plan_sha256"]
assert sha(window / "measurements.csv") == window_result["measurements_sha256"]
assert sha(window / "executed_script.py") == read(window / "plan.json")["script_sha256"]
window_rows = 0
for row in csv.DictReader((window / "measurements.csv").open()):
    recompute_same(row)
    window_rows += 1
assert window_rows == window_result["measurement_count"] == 103020

variants = {variant["id"]: variant for variant in conventions()}
folder = RUN / "cropping_reconstruction"
original, cipher = pixels(folder / "original.png"), pixels(folder / "encrypted.png")
base = cipher.ravel()
stream = (original.ravel() ^ base).copy()
stream[1:] ^= base[:-1]
crop_rows = 0
with np.load(ROOT / "results/occlusion_study/masks.npz", allow_pickle=False) as masks:
    for row in csv.DictReader((ROOT / "results/occlusion_study/measurements.csv").open()):
        mask = masks[f"{row['case']}_threshold{row['threshold']}"]
        damaged = cipher.copy()
        damaged[mask] = 0
        values = damaged.ravel()
        recovered = (values ^ stream).copy()
        recovered[1:] ^= values[:-1]
        recovered = recovered.reshape(original.shape)
        error = float(np.mean((original.astype(float) - recovered) ** 2))
        close(row["effective_area_percent"], 100 * mask.mean())
        close(row["mse"], error)
        close(row["psnr"], 10 * math.log10(255**2 / error) if error else math.inf)
        close(row["ssim"], moment_score(original, recovered, variants["uniform7_sample"]))
        close(row["ssim_global"], moment_score(original, recovered, variants["global_population"]))
        assert hashlib.sha256(mask.tobytes()).hexdigest() == row["mask_sha256"]
        assert hashlib.sha256(recovered.tobytes()).hexdigest() == row["recovered_sha256"]
        crop_rows += 1

ssim_rows = 0
for name in ("ssim_study", "ssim_figure_study"):
    scores = read(ROOT / "results" / name / "results.json")["scores"]
    cases = {case["id"]: case for case in plans[name]["cases"]}
    for row in scores:
        case = cases[row["case"]]
        close(
            row["ssim"],
            moment_score(
                pixels(ROOT / case["first"]),
                pixels(ROOT / case["second"]),
                variants[row["convention"]],
            ),
        )
        ssim_rows += 1

assert diff_rows == 26210 and crop_rows == 195 and ssim_rows == 160
baseline_verification = runpy.run_path(str(ROOT / "scripts/verify_run.py"))["verify"](ROOT, RUN)
assert baseline_verification["status"] == verification_status(ROOT, RUN)["status"] == "passed"
result = {
    "status": "passed",
    "verified_at_utc": datetime.now(timezone.utc).isoformat(),
    "differential_rows_remeasured": diff_rows,
    "npcr_window_rows_remeasured": window_rows,
    "occlusion_rows_remeasured": crop_rows,
    "ssim_rows_remeasured": ssim_rows,
    "new_keystream_prefixes_regenerated": 10,
    "baseline_hash_records_unchanged": baseline_records,
    "baseline_verifier_checks": baseline_verification["check_count"],
    "baseline_verifier_errors": baseline_verification["error_count"],
    "verification_script_sha256": sha(OUT / "verification_script.py"),
    "method": (
        "Remeasure saved artifacts; exact histogram sums; independent SSIM moments; no new timing"
    ),
}
(OUT / "verification.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result))
