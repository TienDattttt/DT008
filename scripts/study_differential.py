"""Explore unspecified Table 5 conditions without changing the published cipher.

All candidates are retained. Ranking is explicitly post-hoc and never identifies
the author's protocol merely because a number is close.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import secrets
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image

from petri_cipher import core, metrics

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "results/reproduction"
VALUES = np.arange(256, dtype=np.int64)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def load_image(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        return np.asarray(image).copy()


def suffix_metrics(histogram: np.ndarray, total: int, delta: int) -> dict:
    """Exact one-byte plaintext mutation under an unchanged keystream.

    Ciphertext at/after the changed byte is XORed with delta, so its histogram
    suffices. No sampling or approximate randomness model is involved.
    """
    changed = int(histogram.sum()) if delta else 0
    absolute_sum = int(histogram @ np.abs(VALUES - (VALUES ^ delta)))
    return {"npcr": 100 * changed / total, "uaci": 100 * absolute_sum / (255 * total)}


def positions(size: int, shape: tuple, order: str, paper_npcr: float) -> dict[str, int]:
    result = {
        f"fraction_{fraction:g}": int(size * fraction)
        for fraction in (0, 0.001, 0.004, 0.01, 0.25, 0.5, 0.75)
    }
    result["last"] = size - 1
    result["image_center"] = int(
        np.ravel_multi_index((shape[0] // 2, shape[1] // 2), shape, order=order)
    )
    result["fitted_paper_npcr"] = round(size * (1 - paper_npcr / 100))
    return result


def refine_npcr_window(output: Path) -> None:
    """Exhaust the target-conditioned positions and all alternative byte values."""
    output.mkdir(parents=True, exist_ok=False)
    paper = json.loads((ROOT / "references/paper_results.json").read_text())
    plan = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "classification": "Post-hoc exhaustive same-nonce printed-NPCR window",
        "position_rule": "All integer j with round(100*(N-j)/N,2)==paper NPCR",
        "mutation_rule": "Every XOR delta 1..255; covers all alternative byte values",
        "traversal": ["C", "F"],
        "cipher_change": "None; replay saved key/nonce keystream",
        "script_sha256": digest(Path(__file__)),
        "paper_reference_sha256": digest(ROOT / "references/paper_results.json"),
        "stopping_rule": "Exhaust the exact finite window on every main image and stop",
    }
    (output / "executed_script.py").write_bytes(Path(__file__).read_bytes())
    write_json(output / "plan.json", plan)
    (output / "plan.sha256").write_text(digest(output / "plan.json") + "\n")
    results, count = [], 0
    with (output / "measurements.csv").open("w", newline="", encoding="utf-8") as file:
        fields = ["image", "traversal", "index", "xor_delta", "npcr", "uaci", "uaci_error_pp"]
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for name, reference in paper["images"].items():
            original = load_image(ROOT / f"data/raw/{name}.tif")
            encrypted = load_image(RUN / f"images/{name}/encrypted.png")
            stream = core.extract_keystream(original.tobytes(), encrypted.tobytes())
            size = original.size
            low = max(0, int(size * (1 - (reference["npcr"] + 0.005) / 100)) - 1)
            high = min(size - 1, int(size * (1 - (reference["npcr"] - 0.005) / 100)) + 1)
            indices = [
                index
                for index in range(low, high + 1)
                if round(100 * (size - index) / size, 2) == reference["npcr"]
            ]
            for order in ("C", "F"):
                base = np.frombuffer(
                    core.encrypt_with_keystream(original.tobytes(order=order), stream), np.uint8
                )
                best = None
                for index in indices:
                    histogram = np.bincount(base[index:], minlength=256).astype(np.int64)
                    for delta in range(1, 256):
                        measured = suffix_metrics(histogram, size, delta)
                        row = {
                            "image": name,
                            "traversal": order,
                            "index": index,
                            "xor_delta": delta,
                            **measured,
                            "uaci_error_pp": abs(measured["uaci"] - reference["uaci"]),
                        }
                        writer.writerow(row)
                        count += 1
                        if best is None or row["uaci_error_pp"] < best["uaci_error_pp"]:
                            best = row
                if best is None:
                    raise AssertionError("No realizable index matches printed NPCR")
                results.append(
                    {
                        "image": name,
                        "traversal": order,
                        "positions_exhausted": len(indices),
                        "best": best,
                        "best_uaci_matches_round2": round(best["uaci"], 2) == reference["uaci"],
                    }
                )
    matches = sum(item["best_uaci_matches_round2"] for item in results)
    write_json(
        output / "summary.json",
        {
            "plan_sha256": digest(output / "plan.json"),
            "measurement_count": count,
            "results": results,
            "matching_image_orders": matches,
            "measurements_sha256": digest(output / "measurements.csv"),
        },
    )
    print(json.dumps({"npcr_window_comparisons": count, "matching_image_orders": matches}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/differential_study")
    parser.add_argument(
        "--nonces-from", type=Path, help="Reuse the exact nonces in an earlier plan"
    )
    parser.add_argument(
        "--refine-npcr-window", action="store_true", help="Only exhaust printed-NPCR window"
    )
    args = parser.parse_args()
    output = args.output.resolve()
    if args.refine_npcr_window:
        refine_npcr_window(output / "npcr_window")
        return
    if output.exists() and any(output.iterdir()):
        parser.error("Use an empty output directory to preserve every earlier study")
    output.mkdir(parents=True, exist_ok=True)
    (output / "executed_script.py").write_bytes(Path(__file__).read_bytes())
    baseline = {
        str(path.relative_to(ROOT)): digest(path) for path in RUN.rglob("*") if path.is_file()
    }
    summary = json.loads((RUN / "summary.json").read_text())
    paper = json.loads((ROOT / "references/paper_results.json").read_text())
    cipher = core.CipherConfig(**summary["metadata"]["cipher"])
    key = core.load_key(RUN / "key.npz")
    nonces = (
        json.loads(args.nonces_from.read_text())["nonces_hex"]
        if args.nonces_from
        else {
            name: [secrets.token_bytes(cipher.nonce_bytes).hex() for _ in range(2)]
            for name in summary["images"]
        }
    )
    if set(nonces) != set(summary["images"]) or any(
        len(values) != 2
        or len(set(values)) != 2
        or any(len(bytes.fromhex(value)) != cipher.nonce_bytes for value in values)
        or summary["images"][name]["nonce_hex"] in values
        for name, values in nonces.items()
    ):
        raise ValueError("Require two distinct, correctly sized new nonces per image")
    plan = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "classification": "Post-hoc exploratory protocol identification; no author confirmation",
        "cipher": summary["metadata"]["cipher"],
        "key_fingerprint": key.fingerprint(),
        "source_code_sha256": digest(ROOT / "src/petri_cipher/core.py"),
        "script_sha256": digest(Path(__file__)),
        "same_nonce": "All XOR differences 1..255 at ten declared positions; row/column traversal",
        "extra_mutations": ["increment_mod256", "decrement_mod256", "set_zero", "set_255"],
        "positions": "Fractions 0,.001,.004,.01,.25,.5,.75; last; image center; fitted Table5 NPCR",
        "fresh_nonce": "Two independently drawn, recorded random nonces per image; same secret key",
        "fresh_nonce_mutations": [
            "xor_bit0",
            "increment_mod256",
            "xor_bit7",
            "set_zero",
            "set_255",
        ],
        "fresh_nonce_positions": ["first", "stream_center", "last"],
        "nonces_hex": nonces,
        "nonce_source": str(args.nonces_from) if args.nonces_from else "secrets.token_bytes",
        "diagnostic": "Original versus ciphertext is retained as a different input-pair hypothesis",
        "ranking": "Per-image Pareto frontier in absolute NPCR and UACI percentage-point errors",
        "stopping_rule": (
            "Exhaust this finite grid and two nonce trials; do not retry until success"
        ),
        "baseline_hashes": baseline,
    }
    write_json(output / "plan.json", plan)
    (output / "plan.sha256").write_text(digest(output / "plan.json") + "\n")
    rows = []

    def record(
        name: str,
        family: str,
        order: str,
        position: str,
        index: int,
        mutation: str,
        delta: int | None,
        measured: dict,
        trial: int | None = None,
    ) -> None:
        reference = paper["images"][name]
        rows.append(
            {
                "image": name,
                "family": family,
                "traversal": order,
                "position": position,
                "index": index,
                "mutation": mutation,
                "xor_delta": delta,
                "nonce_trial": trial,
                "plaintext_changed": delta is not None and delta != 0,
                "npcr": measured["npcr"],
                "uaci": measured["uaci"],
                "paper_npcr": reference["npcr"],
                "paper_uaci": reference["uaci"],
                "npcr_error_pp": abs(measured["npcr"] - reference["npcr"]),
                "uaci_error_pp": abs(measured["uaci"] - reference["uaci"]),
                "both_match_round2": round(measured["npcr"], 2) == reference["npcr"]
                and round(measured["uaci"], 2) == reference["uaci"],
            }
        )

    for name in summary["images"]:
        original = load_image(ROOT / f"data/raw/{name}.tif")
        encrypted = load_image(RUN / f"images/{name}/encrypted.png")
        stream = core.extract_keystream(original.tobytes(), encrypted.tobytes())
        record(
            name,
            "original_cipher_diagnostic",
            "C",
            "none",
            -1,
            "no_plaintext_mutation",
            None,
            metrics.differential(original, encrypted),
        )
        for order in ("C", "F"):
            plain = np.frombuffer(original.tobytes(order=order), np.uint8)
            base = np.frombuffer(core.encrypt_with_keystream(plain.tobytes(), stream), np.uint8)
            for label, index in positions(
                plain.size, original.shape, order, paper["images"][name]["npcr"]
            ).items():
                histogram = np.bincount(base[index:], minlength=256).astype(np.int64)
                for delta in range(1, 256):
                    record(
                        name,
                        "same_nonce",
                        order,
                        label,
                        index,
                        "xor_delta",
                        delta,
                        suffix_metrics(histogram, plain.size, delta),
                    )
                value = int(plain[index])
                for mutation, changed in (
                    ("increment_mod256", (value + 1) % 256),
                    ("decrement_mod256", (value - 1) % 256),
                    ("set_zero", 0),
                    ("set_255", 255),
                ):
                    delta = value ^ changed
                    record(
                        name,
                        "same_nonce",
                        order,
                        label,
                        index,
                        mutation,
                        delta,
                        suffix_metrics(histogram, plain.size, delta),
                    )
        # Two actual complete Petri-net streams, shared only across untimed
        # plaintext perturbations that require the identical key/nonce state.
        for trial, nonce_hex in enumerate(nonces[name]):
            nonce = bytes.fromhex(nonce_hex)
            fresh_stream = core.generate_keystream(key, nonce, cipher, original.size)
            (output / f"{name}_trial{trial}_nonce.bin").write_bytes(nonce)
            (output / f"{name}_trial{trial}_keystream.bin").write_bytes(fresh_stream)
            for order in ("C", "F"):
                plain = np.frombuffer(original.tobytes(order=order), np.uint8)
                old = np.frombuffer(core.encrypt_with_keystream(plain.tobytes(), stream), np.uint8)
                fresh = np.frombuffer(
                    core.encrypt_with_keystream(plain.tobytes(), fresh_stream), np.uint8
                )
                for label, index in (
                    ("first", 0),
                    ("stream_center", plain.size // 2),
                    ("last", plain.size - 1),
                ):
                    value = int(plain[index])
                    for mutation, changed in (
                        ("xor_bit0", value ^ 1),
                        ("increment_mod256", (value + 1) % 256),
                        ("xor_bit7", value ^ 128),
                        ("set_zero", 0),
                        ("set_255", 255),
                    ):
                        altered = fresh.copy()
                        altered[index:] ^= value ^ changed
                        measured = metrics.differential(
                            old.reshape(original.shape), altered.reshape(original.shape)
                        )
                        record(
                            name,
                            "fresh_random_nonce",
                            order,
                            label,
                            index,
                            mutation,
                            value ^ changed,
                            measured,
                            trial,
                        )
            print(f"Completed {name}, fresh nonce trial {trial}", flush=True)
        # Keep the pre-existing independent-nonce measurement, labelled as a
        # previously observed trial rather than a newly sampled replicate.
        record(
            name,
            "existing_fresh_nonce",
            "C",
            "stream_center",
            original.size // 2,
            "xor_bit0",
            1,
            summary["fresh_nonce_differential"][name],
        )

    with (output / "measurements.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    frontiers = {}
    for name in summary["images"]:
        frontiers[name] = {}
        for family in ("same_nonce", "fresh_random_nonce", "original_cipher_diagnostic"):
            candidates = [row for row in rows if row["image"] == name and row["family"] == family]
            # Equal-error candidates need only one representative in this
            # summary; every tie and every trial remains in measurements.csv.
            best_uaci = float("inf")
            frontier = []
            for row in sorted(
                candidates, key=lambda row: (row["npcr_error_pp"], row["uaci_error_pp"])
            ):
                if row["uaci_error_pp"] < best_uaci:
                    frontier.append(row)
                    best_uaci = row["uaci_error_pp"]
            frontiers[name][family] = frontier
    unchanged = all(digest(ROOT / path) == value for path, value in baseline.items())
    result = {
        "classification": plan["classification"],
        "plan_sha256": digest(output / "plan.json"),
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "measurement_count": len(rows),
        "matching_both_round2": {
            family: sum(row["both_match_round2"] for row in rows if row["family"] == family)
            for family in sorted({row["family"] for row in rows})
        },
        "pareto_frontiers": frontiers,
        "baseline_unchanged": unchanged,
        "artifact_sha256": {path.name: digest(path) for path in output.iterdir() if path.is_file()},
    }
    write_json(output / "summary.json", result)
    if not unchanged:
        raise AssertionError("Baseline changed during study")
    print(
        json.dumps(
            {
                "measurements": len(rows),
                "matches": result["matching_both_round2"],
                "baseline_unchanged": unchanged,
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
