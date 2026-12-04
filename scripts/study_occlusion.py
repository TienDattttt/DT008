"""Recover visible Figure 10 mask unions instead of inventing new random boxes.

The publisher JPEG is a rendered illustration. Threshold sensitivity and mask
projection are recorded; the result is never called the author's original mask.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from petri_cipher import core, metrics

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "results/reproduction"
BOXES = {"corner": (0, 0, 161, 161), "center": (180, 0, 341, 161), "random": (359, 0, 520, 161)}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def extract_mask(
    panel: np.ndarray, shape: tuple[int, int], threshold: int, minimum_component: int = 100
) -> np.ndarray:
    """Remove isolated dark cipher speckles; retain the visible black unions."""
    padded = np.pad(panel < threshold, 3, mode="edge")
    opened = ndimage.binary_opening(padded, structure=np.ones((3, 3)))[3:-3, 3:-3]
    labels, _ = ndimage.label(opened)
    sizes = np.bincount(labels.ravel())
    accepted = np.flatnonzero(sizes >= minimum_component)
    accepted = accepted[accepted != 0]
    union = np.isin(labels, accepted)
    # Only the inferred Boolean mask is projected. Original TIFF pixels are
    # unchanged, and no ciphertext bytes are removed.
    image = Image.fromarray(union).resize((shape[1], shape[0]), Image.Resampling.NEAREST)
    return np.asarray(image, dtype=bool)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/occlusion_study")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Use an empty output directory to preserve every earlier study")
    output.mkdir(parents=True, exist_ok=True)
    (output / "executed_script.py").write_bytes(Path(__file__).read_bytes())
    folder = RUN / "cropping_reconstruction"
    baseline = {
        str(path.relative_to(ROOT)): digest(path) for path in RUN.rglob("*") if path.is_file()
    }
    with Image.open(ROOT / "references/figure_10.jpeg") as image:
        figure = np.asarray(image.convert("L"))
    with Image.open(folder / "original.png") as image:
        original = np.asarray(image)
    with Image.open(folder / "encrypted.png") as image:
        encrypted = np.asarray(image)
    source = json.loads((folder / "summary.json").read_text())
    parent = json.loads((RUN / "summary.json").read_text())
    paper = json.loads((ROOT / "references/paper_results.json").read_text())
    references = {item["case"]: item for item in paper["cropping"]}
    plan = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "classification": "Post-hoc figure-derived mask reconstruction, not author-original masks",
        "pilot_disclosure": "Thresholds 40,48,56,64,80 were probed before writing this formal plan",
        "figure_sha256": digest(ROOT / "references/figure_10.jpeg"),
        "figure_size": [int(figure.shape[1]), int(figure.shape[0])],
        "panel_boxes_xyxy": BOXES,
        "thresholds": list(range(32, 97)),
        "primary_threshold": 80,
        "primary_selection": "Chosen after pilot; low-resolution JPEG edge uncertainty remains",
        "segmentation": (
            "Gray<threshold; 3x3 binary opening with edge padding; components>=100 pixels"
        ),
        "projection": "Nearest-neighbor Boolean mask from 161x161 panel to unchanged 256x256 input",
        "cipher_configuration": parent["metadata"]["cipher"],
        "nonce_hex": source["nonce_hex"],
        "key_fingerprint": parent["metadata"]["key_fingerprint"],
        "source_code_sha256": {
            name: digest(ROOT / "src/petri_cipher" / name) for name in ("core.py", "metrics.py")
        },
        "script_sha256": digest(Path(__file__)),
        "stopping_rule": "Keep all 195 case/threshold results; no random seed search",
        "baseline_hashes": baseline,
    }
    write_json(output / "plan.json", plan)
    (output / "plan.sha256").write_text(digest(output / "plan.json") + "\n")
    stream = core.extract_keystream(original.tobytes(), encrypted.tobytes())
    nonce = bytes.fromhex(source["nonce_hex"])
    key = core.load_key(RUN / "key.npz")
    cipher = core.CipherConfig(**parent["metadata"]["cipher"])
    rows, masks, selected = [], {}, []
    (output / "selected").mkdir()
    Image.fromarray(original).save(output / "selected/original.png")
    for name, box in BOXES.items():
        left, top, right, bottom = box
        panel = figure[top:bottom, left:right]
        for threshold in plan["thresholds"]:
            mask = extract_mask(panel, original.shape, threshold)
            masks[f"{name}_threshold{threshold}"] = mask
            changed = encrypted.copy()
            changed[mask] = 0
            recovered = np.frombuffer(
                core.decrypt_with_keystream(changed.tobytes(), stream), np.uint8
            ).reshape(original.shape)
            error = (encrypted ^ changed).ravel()
            expected = error.copy()
            expected[1:] ^= error[:-1]
            if not np.array_equal(expected, (original ^ recovered).ravel()):
                raise AssertionError("Feedback error recurrence failed")
            values = metrics.recovery_metrics(original, recovered)
            area = 100 * float(mask.mean())
            reference = references[name]
            row = {
                "case": name,
                "threshold": threshold,
                "effective_area_percent": area,
                **values,
                "area_error_pp": area - reference["area_percent"],
                "mse_error_percent": 100 * (values["mse"] - reference["mse"]) / reference["mse"],
                "psnr_error_db": values["psnr"] - reference["psnr"],
                "local_ssim_error": values["ssim"] - reference["ssim"],
                "global_ssim_error": values["ssim_global"] - reference["ssim"],
                "mask_sha256": hashlib.sha256(mask.tobytes()).hexdigest(),
                "recovered_sha256": hashlib.sha256(recovered.tobytes()).hexdigest(),
            }
            rows.append(row)
            if threshold == plan["primary_threshold"]:
                blob = nonce + changed.tobytes()
                if core.decrypt(blob, key, cipher) != recovered.tobytes():
                    raise AssertionError("Full Algorithm 2 decryption differs from replay")
                (output / f"selected/{name}_ciphertext.bin").write_bytes(blob)
                Image.fromarray(changed).save(output / f"selected/{name}_occluded.png")
                Image.fromarray(recovered).save(output / f"selected/{name}_recovered.png")
                Image.fromarray(mask.astype(np.uint8) * 255).save(
                    output / f"selected/{name}_mask.png"
                )
                selected.append(row)
        print(f"Completed {name}: 65 thresholds", flush=True)
    np.savez_compressed(output / "masks.npz", **masks)
    with (output / "measurements.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    unchanged = all(digest(ROOT / path) == value for path, value in baseline.items())
    result = {
        "classification": plan["classification"],
        "plan_sha256": digest(output / "plan.json"),
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "measurement_count": len(rows),
        "primary_cases": selected,
        "baseline_unchanged": unchanged,
        "full_algorithm2_replay_agreements": len(selected),
        "artifact_sha256": {
            str(path.relative_to(output)): digest(path)
            for path in output.rglob("*")
            if path.is_file()
        },
    }
    write_json(output / "summary.json", result)
    if not unchanged:
        raise AssertionError("Baseline changed during study")
    print(json.dumps({"measurements": len(rows), "baseline_unchanged": unchanged}))


if __name__ == "__main__":
    main()
