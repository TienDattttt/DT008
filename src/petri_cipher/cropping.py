"""Separate Figure 10 reconstruction with a visually matched official camera image."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from . import core, metrics
from .artifacts import record_stage
from .config import parse_config


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def make_mask(shape: tuple[int, int], case: dict, rng: np.random.Generator) -> tuple:
    """Build the declared square masks without consulting any reported outcome."""
    height, width = shape
    side = min(height, width, math.floor(math.sqrt(case["nominal_fraction_each"] * height * width)))
    if side < 1:
        raise ValueError("Nominal area is too small for a nonempty square")
    placement, count = case["placement"], case["count"]
    if placement == "corners" and count == 4:
        positions = ((0, 0), (0, width - side), (height - side, 0), (height - side, width - side))
    elif placement == "center" and count == 1:
        positions = (((height - side) // 2, (width - side) // 2),)
    elif placement == "random":
        positions = tuple(
            (int(rng.integers(0, height - side + 1)), int(rng.integers(0, width - side + 1)))
            for _ in range(count)
        )
    else:
        raise ValueError(f"Unsupported mask specification: {case}")
    mask = np.zeros(shape, dtype=bool)
    rectangles = []
    for top, left in positions:
        bottom, right = top + side, left + side
        mask[top:bottom, left:right] = True
        rectangles.append(
            {"top": top, "left": left, "bottom_exclusive": bottom, "right_exclusive": right}
        )
    return mask, rectangles, side


def _save_grid(cases: list[dict], path: Path) -> None:
    figure, axes = plt.subplots(2, len(cases), figsize=(12, 8), squeeze=False)
    for column, case in enumerate(cases):
        axes[0, column].imshow(case["ciphertext"], cmap="gray", vmin=0, vmax=255)
        axes[0, column].set_title(
            f"{case['name'].title()}: {case['effective_area_percent']:.4f}% occluded"
        )
        axes[1, column].imshow(case["recovered"], cmap="gray", vmin=0, vmax=255)
        axes[1, column].set_title(f"Recovered; PSNR {case['psnr']:.2f} dB")
        for row in range(2):
            axes[row, column].set_axis_off()
    figure.suptitle("Figure 10 reconstruction: official Waterloo camera, declared masks")
    figure.tight_layout()
    figure.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(figure)


def run_cropping(root: Path, parent_run: Path) -> dict:
    """Run only after the parent timing experiment has completed."""
    root, parent_run = root.resolve(), parent_run.resolve()
    parent_summary = json.loads((parent_run / "summary.json").read_text(encoding="utf-8"))
    if parent_summary["status"] != "complete":
        raise ValueError("Parent experiment must be complete before running the reconstruction")
    config_path = root / "configs/cropping_reconstruction.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    parent_config = json.loads((parent_run / "config.json").read_text(encoding="utf-8"))
    cipher = parse_config(parent_config).cipher
    key = core.load_key(parent_run / "key.npz")
    source_path = root / config["source"]["path"]
    source_bytes = source_path.read_bytes()
    if _sha256(source_bytes) != config["source"]["file_sha256"]:
        raise ValueError("Camera candidate TIFF checksum mismatch")
    with Image.open(source_path) as source:
        if source.mode != "L":
            raise ValueError("The camera candidate must already be 8-bit grayscale")
        original = np.asarray(source, dtype=np.uint8).copy()
    output = parent_run / "cropping_reconstruction"
    output.mkdir()
    _write_json(output / "config.json", config)
    Image.fromarray(original).save(output / "original.png")
    nonce = hashlib.shake_256(
        f"petri-reproduction:{config['seed']}:cropping-camera".encode()
    ).digest(cipher.nonce_bytes)
    summary = {
        "schema_version": 2,
        "status": "running",
        "classification": "declared reconstruction, not exact Table 7 replication",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "parent_run": str(parent_run),
        "parent_key_fingerprint": key.fingerprint(),
        "configuration": config,
        "cipher_configuration": parent_config["cipher"],
        "config_sha256": _sha256((output / "config.json").read_bytes()),
        "source_config_sha256": _sha256(config_path.read_bytes()),
        "module_sha256": _sha256(Path(__file__).read_bytes()),
        "platform": platform.platform(),
        "nonce_hex": nonce.hex(),
        "source_file_sha256": _sha256(source_bytes),
        "source_pixel_sha256": _sha256(original.tobytes()),
        "width": original.shape[1],
        "height": original.shape[0],
        "caveats": [
            (
                "Visual source match does not establish author-original "
                "pixel equality or input resolution."
            ),
            "Original rectangle coordinates, rounding and random seed are undisclosed.",
            "Masks are declared before running and are not fitted to Table 7 areas or metrics.",
        ],
        "cases": [],
    }
    _write_json(output / "summary.json", summary)
    blob = core.encrypt(original.tobytes(), key, cipher, nonce)
    encrypted = np.frombuffer(blob[cipher.nonce_bytes :], dtype=np.uint8).reshape(original.shape)
    (output / "ciphertext.bin").write_bytes(blob)
    Image.fromarray(encrypted).save(output / "encrypted.png")
    rng = np.random.Generator(np.random.PCG64(config["seed"]))
    plot_cases, all_rectangles = [], {}
    for case in config["cases"]:
        name = case["name"]
        mask, rectangles, side = make_mask(original.shape, case, rng)
        changed_cipher = encrypted.copy()
        changed_cipher[mask] = 0
        changed_blob = nonce + changed_cipher.tobytes()
        recovered_bytes = core.decrypt(changed_blob, key, cipher)
        recovered = np.frombuffer(recovered_bytes, dtype=np.uint8).reshape(original.shape)
        cipher_delta = np.bitwise_xor(encrypted, changed_cipher).ravel()
        expected_error = cipher_delta.copy()
        expected_error[1:] ^= cipher_delta[:-1]
        actual_error = np.bitwise_xor(original, recovered).ravel()
        if not np.array_equal(actual_error, expected_error):
            raise AssertionError(
                "Occlusion decryption disagrees with ciphertext-feedback recurrence"
            )
        area = 100 * np.count_nonzero(mask) / original.size
        result = {
            "name": name,
            "nominal_fraction_each": case["nominal_fraction_each"],
            "rectangle_count": len(rectangles),
            "square_side_pixels": side,
            "rectangles": rectangles,
            "effective_area_percent": float(area),
            "occluded_pixels": int(np.count_nonzero(mask)),
            "changed_ciphertext_pixels": int(np.count_nonzero(cipher_delta)),
            "changed_plaintext_pixels": int(np.count_nonzero(actual_error)),
            "feedback_error_recurrence_verified": True,
            "modified_blob_sha256": _sha256(changed_blob),
            "recovered_pixel_sha256": _sha256(recovered_bytes),
            **metrics.recovery_metrics(original, recovered),
        }
        Image.fromarray(changed_cipher).save(output / f"{name}_occluded.png")
        Image.fromarray(recovered).save(output / f"{name}_recovered.png")
        np.savez_compressed(output / f"{name}_mask.npz", mask=mask)
        (output / f"{name}_ciphertext.bin").write_bytes(changed_blob)
        summary["cases"].append(result)
        all_rectangles[name] = rectangles
        _write_json(output / "summary.json", summary)
        plot_cases.append({**result, "ciphertext": changed_cipher, "recovered": recovered})
    _write_json(output / "rectangles.json", all_rectangles)
    _save_grid(plot_cases, output / "occlusion_grid.png")
    summary["status"] = "complete"
    summary["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    _write_json(output / "summary.json", summary)
    record_stage(
        root,
        parent_run,
        "cropping",
        inputs=[
            *(
                root / "src/petri_cipher" / name
                for name in ("core.py", "metrics.py", "cropping.py", "config.py", "artifacts.py")
            ),
            config_path,
            source_path,
            parent_run / "key.npz",
            parent_run / "config.json",
            parent_run / "summary.json",
        ],
        outputs=[path for path in output.rglob("*") if path.is_file()],
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent_run", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    arguments = parser.parse_args()
    summary = run_cropping(arguments.root, arguments.parent_run)
    from .report import write_cropping_report

    write_cropping_report(arguments.root.resolve(), arguments.parent_run.resolve())
    print(json.dumps({"status": summary["status"], "parent_run": summary["parent_run"]}))


if __name__ == "__main__":
    main()
