"""Independently verify saved reproduction artifacts without rerunning timings."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image

from petri_cipher import metrics
from petri_cipher.artifacts import capture_inputs, file_sha256, scientific_files, stage_changes
from petri_cipher.config import parse_config
from petri_cipher.core import CipherConfig, generate_keystream, load_key

MAIN_IMAGES = {"clock", "peppers", "mountain", "france", "male"}
CPA_PAIRS = {("clock", "bridge"), ("peppers", "mandrill"), ("male", "airport")}
NIST_COUNTS = {
    "Frequency": 1,
    "BlockFrequency": 1,
    "CumulativeSums": 2,
    "Runs": 1,
    "LongestRun": 1,
    "Rank": 1,
    "FFT": 1,
    "NonOverlappingTemplate": 148,
    "OverlappingTemplate": 1,
    "Universal": 1,
    "ApproximateEntropy": 1,
    "RandomExcursions": 8,
    "RandomExcursionsVariant": 18,
    "Serial": 2,
    "LinearComplexity": 1,
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def contained_path(base: Path, relative: str, *, exists: bool = True) -> Path:
    """Reject absolute paths, traversal and symlinks escaping the artifact root."""
    supplied = Path(relative)
    if supplied.is_absolute() or ".." in supplied.parts:
        raise ValueError(f"Expected a contained relative path: {relative}")
    resolved = (base / supplied).resolve(strict=exists)
    if not resolved.is_relative_to(base.resolve()):
        raise ValueError(f"Path escapes {base}: {relative}")
    return resolved


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_image(path: Path) -> np.ndarray:
    with Image.open(path) as source:
        if source.mode != "L":
            raise ValueError(f"Expected 8-bit grayscale image: {path}")
        return np.asarray(source, dtype=np.uint8).copy()


def recovered_stream(plain: np.ndarray, cipher: np.ndarray) -> bytes:
    ciphertext = cipher.ravel()
    stream = plain.ravel() ^ ciphertext
    stream[1:] ^= ciphertext[:-1]
    return stream.tobytes()


def xor_error(cipher_error: np.ndarray) -> np.ndarray:
    result = cipher_error.ravel().copy()
    result[1:] ^= cipher_error.ravel()[:-1]
    return result


def recover_plaintext(cipher: np.ndarray, stream: bytes) -> np.ndarray:
    return (xor_error(cipher) ^ np.frombuffer(stream, dtype=np.uint8)).reshape(cipher.shape)


class Verification:
    """Collect independent checks and continue after failures in separate stages."""

    def __init__(self) -> None:
        self.checks: list[dict] = []

    def check(self, name: str, condition: bool, detail: str = "") -> None:
        self.checks.append({"name": name, "passed": bool(condition), "detail": detail})

    def stage(self, name: str, function, *arguments):
        try:
            return function(*arguments)
        except Exception as error:
            self.check(name, False, f"{type(error).__name__}: {error}")
            return None


def verify_metrics(audit: Verification, label: str, recorded: dict, measured: dict) -> None:
    """Check persisted values; formula correctness has separate independent unit tests."""
    for name, expected in measured.items():
        key = f"metric:{label}:{name}"
        if name not in recorded:
            audit.check(key, False, "Missing metric")
            continue
        actual = recorded.get(name)
        if isinstance(expected, dict):
            if not isinstance(actual, dict):
                audit.check(key, False, "Missing metric group")
            else:
                verify_metrics(audit, f"{label}:{name}", actual, expected)
        elif expected is None:
            audit.check(key, actual is None, "Undefined correlation must remain null")
        elif math.isinf(expected):
            try:
                valid = not isinstance(actual, bool) and float(actual) == expected
            except (TypeError, ValueError):
                valid = False
            audit.check(key, valid, "Exact recovery PSNR must remain infinite")
        else:
            valid = (
                isinstance(actual, int | float)
                and not isinstance(actual, bool)
                and math.isfinite(actual)
                and math.isclose(actual, expected, rel_tol=1e-11, abs_tol=1e-10)
            )
            audit.check(key, valid, f"Recomputed value: {expected}")


def verify_sources(audit: Verification, root: Path, run: Path, summary: dict) -> dict:
    metadata = summary["metadata"]
    config_path = contained_path(run, "config.json")
    manifest_path = contained_path(run, "source_manifest.json")
    audit.check("config_sha256", sha256(config_path.read_bytes()) == metadata["config_sha256"])
    audit.check(
        "source_manifest_sha256",
        sha256(manifest_path.read_bytes()) == metadata["source_manifest_sha256"],
    )
    config = read_json(config_path)
    audit.check("saved_configuration", config == metadata["configuration"])
    resolved = parse_config(config)
    cipher = resolved.cipher
    audit.check("resolved_cipher_configuration", asdict(cipher) == metadata["cipher"])
    legacy_path = run / "provenance/legacy_sources.json"
    archived = {}
    if legacy_path.exists() and summary.get("schema_version", 1) == 1:
        legacy = read_json(legacy_path)
        audit.check(
            "legacy_source_archive_kind", legacy["kind"] == "legacy_recorded_source_archive"
        )
        archived = {item["project_path"]: item for item in legacy["sources"]}
    for relative, expected in metadata["source_sha256"].items():
        path = contained_path(root, relative)
        if relative in archived:
            item = archived[relative]
            audit.check(f"legacy_source_record:{relative}", item["sha256"] == expected)
            path = contained_path(run, item["archive_path"])
        audit.check(f"source_sha256:{relative}", sha256(path.read_bytes()) == expected)

    originals = {}
    manifest = read_json(manifest_path)
    lock = read_json(root / "data/sources.lock.json")
    locked = {item["name"]: item for item in lock["images"]}
    for item in manifest["images"]:
        name = item["name"]
        path = contained_path(root, item["path"])
        original = read_image(path)
        audit.check(f"raw_file_sha256:{name}", sha256(path.read_bytes()) == item["file_sha256"])
        audit.check(
            f"raw_pixel_sha256:{name}",
            sha256(original.tobytes()) == item["decoded_pixel_sha256"],
        )
        audit.check(f"raw_dimensions:{name}", original.shape == (item["height"], item["width"]))
        audit.check(f"raw_mode:{name}", item["mode"] == "L")
        expected = locked.get(name)
        audit.check(
            f"source_lock:{name}",
            expected is not None
            and all(
                item[field] == expected[field]
                for field in (
                    "file_sha256",
                    "decoded_pixel_sha256",
                    "width",
                    "height",
                    "mode",
                    "source_url",
                )
            ),
        )
        originals[name] = original
    audit.check("required_main_sources", MAIN_IMAGES <= originals.keys())
    return {"originals": originals, "cipher": cipher, "config": resolved.to_dict()}


def verify_images(audit: Verification, run: Path, summary: dict, sources: dict) -> dict:
    key = load_key(contained_path(run, "key.npz"))
    audit.check("key_fingerprint", key.fingerprint() == summary["metadata"]["key_fingerprint"])
    streams, encrypted_images = {}, {}
    cipher = sources["cipher"]
    for name in sorted(MAIN_IMAGES):
        original = sources["originals"][name]
        item = summary["images"][name]
        folder = f"images/{name}"
        nonce = contained_path(run, f"{folder}/nonce.bin").read_bytes()
        blob = contained_path(run, f"{folder}/ciphertext.bin").read_bytes()
        encrypted = read_image(contained_path(run, f"{folder}/encrypted.png"))
        decrypted = read_image(contained_path(run, f"{folder}/decrypted.png"))
        saved_original = read_image(contained_path(run, f"{folder}/original.png"))
        audit.check(
            f"nonce:{name}", len(nonce) == cipher.nonce_bytes and nonce.hex() == item["nonce_hex"]
        )
        audit.check(f"blob_nonce:{name}", blob[: cipher.nonce_bytes] == nonce)
        audit.check(f"blob_sha256:{name}", sha256(blob) == item["ciphertext_blob_sha256"])
        audit.check(
            f"encrypted_png:{name}",
            encrypted.shape == original.shape and encrypted.tobytes() == blob[cipher.nonce_bytes :],
        )
        exact = np.array_equal(decrypted, original)
        audit.check(f"recovered_pixels:{name}", exact and np.array_equal(saved_original, original))
        audit.check(
            f"plaintext_sha256:{name}", sha256(original.tobytes()) == item["plaintext_sha256"]
        )
        audit.check(f"summary_dimensions:{name}", original.shape == (item["height"], item["width"]))
        measured = item["metrics"]
        verify_metrics(audit, name, measured, metrics.image_metrics(original, encrypted, decrypted))
        verify_metrics(
            audit,
            f"original_vs_cipher:{name}",
            summary["original_vs_cipher"][name],
            metrics.differential(original, encrypted),
        )
        audit.check(
            f"exact_recovery_metrics:{name}",
            exact
            and item["recovered_exact"] is True
            and measured["mse_decrypted"] == 0
            and measured["ssim_decrypted"] == 1
            and measured["ssim_global_decrypted"] == 1,
        )
        stream = recovered_stream(original, encrypted)
        audit.check(f"keystream_sha256:{name}", sha256(stream) == item["keystream_sha256"])
        regenerated = generate_keystream(key, nonce, cipher, min(64, original.size))
        audit.check(f"regenerated_stream_prefix:{name}", stream[:64] == regenerated)
        timing = item["timing"]
        repeats = sources["config"]["timing"]["repeats"]
        audit.check(
            f"timing_repeats:{name}",
            timing["repeats"] == repeats
            and timing["warmup_runs"] == sources["config"]["timing"]["warmup_runs"],
        )
        for operation in ("encryption", "decryption"):
            values = timing[f"{operation}_seconds"]
            valid = len(values) == repeats and all(
                math.isfinite(value) and value > 0 for value in values
            )
            audit.check(f"timing_values:{name}:{operation}", valid)
            audit.check(
                f"timing_mean:{name}:{operation}",
                valid
                and math.isclose(
                    math.fsum(values) / repeats, timing[f"{operation}_mean_seconds"], rel_tol=1e-12
                ),
            )
            if valid:
                expected = {
                    f"{operation}_min_seconds": min(values),
                    f"{operation}_max_seconds": max(values),
                    f"{operation}_std_seconds": statistics.stdev(values) if repeats > 1 else 0.0,
                }
                verify_metrics(audit, f"timing:{name}", timing, expected)
        streams[name], encrypted_images[name] = stream, encrypted
        fresh = read_image(contained_path(run, f"{folder}/differential_center_fresh_nonce.png"))
        verify_metrics(
            audit,
            f"fresh_differential:{name}",
            summary["fresh_nonce_differential"][name],
            metrics.differential(encrypted, fresh),
        )

    saved_stream = contained_path(run, "keystream.bin").read_bytes()
    record = summary["keystream"]
    audit.check(
        "saved_longest_keystream",
        record["source_image"] in streams
        and saved_stream == streams[record["source_image"]]
        and len(saved_stream) == max(map(len, streams.values())),
    )
    audit.check(
        "saved_keystream_metadata",
        len(saved_stream) == record["length_bytes"] and sha256(saved_stream) == record["sha256"],
    )
    return {"streams": streams, "encrypted": encrypted_images, "key": key}


def verify_differential(audit: Verification, run: Path, summary: dict, images: dict) -> None:
    for name in sorted(MAIN_IMAGES):
        original_cipher = images["encrypted"][name]
        size = original_cipher.size
        cases = summary["differential"][name]
        audit.check(
            f"differential_cases:{name}",
            len(cases) == 3 and {case["position"] for case in cases} == {"first", "center", "last"},
        )
        positions = {"first": 0, "center": size // 2, "last": size - 1}
        for case in cases:
            label = case["position"]
            index = positions[label]
            changed = read_image(contained_path(run, f"images/{name}/differential_{label}.png"))
            difference = original_cipher.ravel() ^ changed.ravel()
            expected_npcr = 100 * (size - index) / size
            expected_uaci = expected_npcr / 255
            measured_npcr = 100 * np.count_nonzero(difference) / size
            absolute = np.abs(original_cipher.astype(np.float64) - changed.astype(np.float64))
            measured_uaci = 100 * float(absolute.mean()) / 255
            valid = (
                case["index"] == index
                and case["pixel_count"] == size
                and changed.shape == original_cipher.shape
                and np.all(difference[:index] == 0)
                and np.all(difference[index:] == 1)
            )
            audit.check(f"differential_pixels:{name}:{label}", valid)
            audit.check(
                f"differential_npcr:{name}:{label}",
                math.isclose(case["npcr"], expected_npcr, abs_tol=1e-10)
                and math.isclose(measured_npcr, expected_npcr, abs_tol=1e-10),
            )
            audit.check(
                f"differential_uaci:{name}:{label}",
                math.isclose(case["uaci"], expected_uaci, abs_tol=1e-10)
                and math.isclose(measured_uaci, expected_uaci, abs_tol=1e-10),
            )


def verify_cpa(audit: Verification, run: Path, summary: dict, sources: dict, images: dict) -> None:
    cases = summary["cpa"]
    audit.check(
        "cpa_pairs",
        len(cases) == 3 and {(case["first"], case["second"]) for case in cases} == CPA_PAIRS,
    )
    for case in cases:
        first_name, second_name = case["first"], case["second"]
        first, second = sources["originals"][first_name], sources["originals"][second_name]
        first_cipher = images["encrypted"][first_name]
        delta = (first ^ second).ravel()
        expected_cipher_delta = np.bitwise_xor.accumulate(delta)
        expected_count = int(np.count_nonzero(delta != expected_cipher_delta))
        same = read_image(contained_path(run, f"cpa/{second_name}_same_nonce.png"))
        actual_delta = (first_cipher ^ same).ravel()
        recorded = case["same_nonce"]
        audit.check(
            f"cpa_same_nonce_recurrence:{second_name}",
            same.shape == second.shape and np.array_equal(actual_delta, expected_cipher_delta),
        )
        audit.check(
            f"cpa_key_independent_count:{second_name}",
            case["pixel_count"] == first.size
            and recorded["pixels_satisfying_paper_inequality"] == expected_count
            and math.isclose(
                recorded["percentage"], 100 * expected_count / first.size, abs_tol=1e-10
            ),
            f"Derived solely from original image pair: {expected_count} / {first.size}",
        )
        stream = images["streams"][first_name]
        known_stream_recovery = np.array_equal(recover_plaintext(same, stream), second)
        audit.check(
            f"cpa_same_nonce_known_plaintext:{second_name}",
            known_stream_recovery
            and recorded["second_plaintext_recovered_using_first_known_plaintext"] is True
            and recorded["nonce_hex"] == summary["images"][first_name]["nonce_hex"],
        )
        fresh = read_image(contained_path(run, f"cpa/{second_name}_fresh_nonce.png"))
        fresh_blob = contained_path(run, f"cpa/{second_name}_fresh_nonce.bin").read_bytes()
        recorded = case["fresh_nonce"]
        nonce = bytes.fromhex(recorded["nonce_hex"])
        count = int(np.count_nonzero(delta != (first_cipher ^ fresh).ravel()))
        known_stream_recovery = np.array_equal(recover_plaintext(fresh, stream), second)
        audit.check(
            f"cpa_fresh_nonce_artifacts:{second_name}",
            fresh.shape == second.shape
            and len(nonce) == sources["cipher"].nonce_bytes
            and nonce.hex() != summary["images"][first_name]["nonce_hex"]
            and fresh_blob == nonce + fresh.tobytes(),
        )
        audit.check(
            f"cpa_fresh_nonce_measurements:{second_name}",
            recorded["pixels_satisfying_paper_inequality"] == count
            and math.isclose(recorded["percentage"], 100 * count / first.size, abs_tol=1e-10)
            and recorded["second_plaintext_recovered_using_first_known_plaintext"]
            == known_stream_recovery,
        )


def verify_noise(
    audit: Verification, run: Path, summary: dict, sources: dict, images: dict
) -> None:
    cases = summary["noise"]
    audit.check(
        "noise_densities",
        len(cases) == 4 and {case["density"] for case in cases} == {0.01, 0.05, 0.10, 0.25},
    )
    original, base = sources["originals"]["peppers"], images["encrypted"]["peppers"]
    for case in cases:
        label = f"{case['density']:.0%}".replace("%", "percent")
        with np.load(contained_path(run, case["mask_path"]), allow_pickle=False) as archive:
            selected, changed = archive["selected"], archive["changed"]
        noisy = read_image(contained_path(run, f"noise/{label}_encrypted.png"))
        recovered = read_image(contained_path(run, f"noise/{label}_recovered.png"))
        audit.check(
            f"noise_masks:{label}",
            selected.dtype == changed.dtype == np.bool_
            and selected.shape == changed.shape == original.shape
            and np.count_nonzero(selected)
            == case["selected_pixels"]
            == round(original.size * case["density"])
            and np.array_equal(changed, noisy != base)
            and not np.any(changed & ~selected)
            and np.all((noisy[selected] == 0) | (noisy[selected] == 255)),
        )
        error = original.ravel() ^ recovered.ravel()
        expected = recover_plaintext(noisy, images["streams"]["peppers"])
        audit.check(
            f"noise_recovered_pixels:{label}",
            case["image"] == "peppers"
            and noisy.shape == recovered.shape == original.shape
            and np.array_equal(recovered, expected)
            and np.array_equal(error, xor_error(base ^ noisy))
            and case["feedback_error_recurrence_verified"] is True,
        )
        audit.check(
            f"noise_changed_counts:{label}",
            np.count_nonzero(changed) == case["changed_ciphertext_pixels"]
            and np.count_nonzero(error) == case["changed_plaintext_pixels"],
        )
        verify_metrics(audit, f"noise:{label}", case, metrics.recovery_metrics(original, recovered))


def verify_key_sensitivity(
    audit: Verification, run: Path, summary: dict, sources: dict, images: dict
) -> None:
    audit.check("key_sensitivity_cases", set(summary["key_sensitivity"]) == {"mountain", "peppers"})
    wrong_key = load_key(contained_path(run, "wrong_key.npz"))
    expected_marking = images["key"].initial_marking.copy()
    expected_marking[0] ^= 1
    audit.check(
        "wrong_key_one_bit",
        np.array_equal(wrong_key.initial_marking, expected_marking)
        and np.array_equal(wrong_key.input_matrix, images["key"].input_matrix)
        and np.array_equal(wrong_key.output_matrix, images["key"].output_matrix),
    )
    for name, case in summary["key_sensitivity"].items():
        original = sources["originals"][name]
        recovered = read_image(contained_path(run, f"images/{name}/wrong_key_decrypted.png"))
        audit.check(
            f"wrong_key_fingerprint:{name}",
            case["wrong_key_fingerprint"] == wrong_key.fingerprint(),
        )
        audit.check(
            f"wrong_key_exact_flag:{name}",
            case["recovered_exact"] == np.array_equal(original, recovered),
        )
        verify_metrics(
            audit, f"wrong_key:{name}", case, metrics.recovery_metrics(original, recovered)
        )


def verify_nist(audit: Verification, run: Path, summary: dict) -> None:
    folder = contained_path(run, "nist")
    result = read_json(contained_path(folder, "summary.json"))
    source = contained_path(run, "keystream.bin").read_bytes()
    tested = contained_path(folder, "input.bin").read_bytes()
    expected_config = summary["metadata"]["configuration"]["nist"]
    sequences, bits = result["sequence_count"], result["sequence_bits"]
    audit.check(
        "nist_configuration",
        bits == expected_config["sequence_bits"]
        and sequences == expected_config["sequence_count"]
        and result["alpha"] == expected_config["alpha"] == 0.01,
    )
    audit.check(
        "nist_source_path",
        Path(result["source_input"]).resolve() == contained_path(run, "keystream.bin"),
    )
    audit.check("nist_source_hash", sha256(source) == result["source_input_sha256"])
    audit.check(
        "nist_tested_input",
        tested == source[: bits * sequences // 8]
        and len(tested) == result["tested_bytes"] == bits * sequences // 8
        and sha256(tested) == result["tested_input_sha256"],
    )
    audit.check(
        "nist_trailing_bytes", result["ignored_trailing_bytes"] == len(source) - len(tested)
    )
    raw_hashes = result["raw_file_sha256"]
    experiment_folder = contained_path(folder, "experiments")
    actual_paths = {
        path.relative_to(folder).as_posix()
        for path in experiment_folder.rglob("*")
        if path.is_file()
    }
    audit.check("nist_raw_inventory", set(raw_hashes) == actual_paths)
    for relative, expected in raw_hashes.items():
        path = contained_path(folder, relative)
        audit.check(f"nist_raw_hash:{relative}", sha256(path.read_bytes()) == expected)
    tests = result["tests"]
    audit.check(
        "nist_test_families",
        len(tests) == 15 and {test["name"] for test in tests} == NIST_COUNTS.keys(),
    )
    outcomes = {status: 0 for status in ("pass", "fail", "not_applicable")}
    total = 0
    for test in tests:
        name = test["name"]
        count = NIST_COUNTS[name]
        raw_folder = f"experiments/AlgorithmTesting/{name}"
        raw = [
            float(value)
            for value in contained_path(folder, f"{raw_folder}/results.txt").read_text().split()
        ]
        samples = test["sequences"]
        valid = (
            len(raw) == count * sequences
            and len(samples) == sequences
            and test["subtests_per_sequence"] == count
        )
        cycles = []
        if name.startswith("RandomExcursions"):
            stats = contained_path(folder, f"{raw_folder}/stats.txt").read_text()
            cycles = [
                int(value) for value in re.findall(r"Number Of Cycles \(J\)\s*=\s*(\d+)", stats)
            ]
            valid = valid and len(cycles) == sequences
        for index, sample in enumerate(samples):
            threshold = max(500, 0.005 * math.sqrt(bits))
            if name == "RandomExcursionsVariant":
                threshold = int(threshold)
            applicable = not cycles or cycles[index] >= threshold
            valid = (
                valid
                and sample["sequence_index"] == index
                and sample["applicable"] == applicable
                and len(sample["p_values"]) == count
            )
            if cycles:
                valid = (
                    valid
                    and sample["cycles"] == cycles[index]
                    and sample["minimum_cycles"] == threshold
                )
            for offset, value in enumerate(sample["p_values"]):
                raw_value = raw[index * count + offset]
                expected_status = (
                    ("pass" if raw_value >= result["alpha"] else "fail")
                    if applicable
                    else "not_applicable"
                )
                valid = (
                    valid
                    and math.isfinite(raw_value)
                    and 0 <= raw_value <= 1
                    and value["raw_sts_value"] == raw_value
                    and value["status"] == expected_status
                    and value["p_value"] == (raw_value if applicable else None)
                )
                outcomes[expected_status] += 1
                total += 1
        audit.check(f"nist_raw_p_values:{name}", valid)
    audit.check("nist_outcome_count", total == 188 * sequences)
    audit.check(
        "nist_outcome_totals",
        outcomes["pass"] == result["passed_p_values"]
        and outcomes["fail"] == result["failed_p_values"]
        and outcomes["not_applicable"] == result["not_applicable_p_values"],
    )
    audit.check("nist_no_second_level_claim", result["second_level_claim"] is None)


def verify_cropping(
    audit: Verification, root: Path, run: Path, summary: dict, images: dict
) -> None:
    folder = contained_path(run, "cropping_reconstruction")
    result = read_json(contained_path(folder, "summary.json"))
    config_path = contained_path(folder, "config.json")
    config = read_json(config_path)
    original = read_image(contained_path(root, config["source"]["path"]))
    source_path = contained_path(root, config["source"]["path"])
    audit.check("cropping_status", result["status"] == "complete")
    if result.get("schema_version", 1) >= 2:
        audit.check("stage_manifest_exists:cropping", (run / "provenance/cropping.json").is_file())
        audit.check(
            "cropping_module_sha256",
            file_sha256(root / "src/petri_cipher/cropping.py") == result["module_sha256"],
        )
    audit.check(
        "cropping_classification",
        result["classification"] == "declared reconstruction, not exact Table 7 replication",
    )
    audit.check(
        "cropping_configuration",
        sha256(config_path.read_bytes()) == result["config_sha256"]
        and config == result["configuration"]
        and result["cipher_configuration"] == summary["metadata"]["cipher"],
    )
    audit.check(
        "cropping_source",
        sha256(source_path.read_bytes())
        == result["source_file_sha256"]
        == config["source"]["file_sha256"]
        and sha256(original.tobytes()) == result["source_pixel_sha256"]
        and original.shape == (result["height"], result["width"]),
    )
    audit.check("cropping_key", images["key"].fingerprint() == result["parent_key_fingerprint"])
    encrypted = read_image(contained_path(folder, "encrypted.png"))
    nonce = bytes.fromhex(result["nonce_hex"])
    base_blob = contained_path(folder, "ciphertext.bin").read_bytes()
    audit.check(
        "cropping_base_artifacts",
        np.array_equal(original, read_image(contained_path(folder, "original.png")))
        and encrypted.shape == original.shape
        and base_blob == nonce + encrypted.tobytes(),
    )
    stream = recovered_stream(original, encrypted)
    regenerated = generate_keystream(
        images["key"], nonce, CipherConfig(**result["cipher_configuration"]), 64
    )
    audit.check("cropping_stream_prefix", stream[:64] == regenerated)
    rectangles = read_json(contained_path(folder, "rectangles.json"))
    audit.check(
        "cropping_cases",
        len(result["cases"]) == 3
        and {case["name"] for case in result["cases"]} == {"corner", "center", "random"},
    )
    for case in result["cases"]:
        name = case["name"]
        with np.load(contained_path(folder, f"{name}_mask.npz"), allow_pickle=False) as archive:
            mask = archive["mask"]
        geometry = np.zeros(original.shape, dtype=bool)
        valid = (
            mask.dtype == np.bool_
            and mask.shape == original.shape
            and case["rectangles"] == rectangles[name]
            and case["rectangle_count"] == len(rectangles[name])
        )
        for rectangle in rectangles[name]:
            top, left = rectangle["top"], rectangle["left"]
            bottom, right = rectangle["bottom_exclusive"], rectangle["right_exclusive"]
            valid = (
                valid
                and 0 <= top < bottom <= original.shape[0]
                and 0 <= left < right <= original.shape[1]
                and bottom - top == right - left == case["square_side_pixels"]
            )
            geometry[top:bottom, left:right] = True
        audit.check(f"cropping_geometry:{name}", valid and np.array_equal(mask, geometry))
        area = int(np.count_nonzero(mask))
        audit.check(
            f"cropping_actual_area:{name}",
            area == case["occluded_pixels"]
            and math.isclose(
                100 * area / original.size, case["effective_area_percent"], abs_tol=1e-10
            ),
        )
        changed = read_image(contained_path(folder, f"{name}_occluded.png"))
        expected_cipher = encrypted.copy()
        expected_cipher[mask] = 0
        blob = contained_path(folder, f"{name}_ciphertext.bin").read_bytes()
        recovered = read_image(contained_path(folder, f"{name}_recovered.png"))
        audit.check(
            f"cropping_ciphertext:{name}",
            np.array_equal(changed, expected_cipher)
            and blob == nonce + changed.tobytes()
            and sha256(blob) == case["modified_blob_sha256"],
        )
        delta = encrypted ^ changed
        error = original.ravel() ^ recovered.ravel()
        audit.check(
            f"cropping_recovered:{name}",
            recovered.shape == original.shape
            and sha256(recovered.tobytes()) == case["recovered_pixel_sha256"]
            and np.array_equal(error, xor_error(delta))
            and case["feedback_error_recurrence_verified"] is True,
        )
        audit.check(
            f"cropping_changed_counts:{name}",
            np.count_nonzero(delta) == case["changed_ciphertext_pixels"]
            and np.count_nonzero(error) == case["changed_plaintext_pixels"],
        )
        verify_metrics(
            audit, f"cropping:{name}", case, metrics.recovery_metrics(original, recovered)
        )


def verify(root: Path, run: Path) -> dict:
    audit = Verification()
    summary = read_json(contained_path(run, "summary.json"))
    audit.check("main_status", summary["status"] == "complete")
    audit.check(
        "exactly_five_main_images",
        len(summary["images"]) == 5 and summary["images"].keys() == MAIN_IMAGES,
    )
    sources = audit.stage("source_artifacts", verify_sources, audit, root, run, summary)
    images = (
        audit.stage("image_artifacts", verify_images, audit, run, summary, sources)
        if sources
        else None
    )
    if images:
        audit.stage("differential_artifacts", verify_differential, audit, run, summary, images)
        audit.stage("cpa_artifacts", verify_cpa, audit, run, summary, sources, images)
        audit.stage("noise_artifacts", verify_noise, audit, run, summary, sources, images)
        audit.stage("key_sensitivity", verify_key_sensitivity, audit, run, summary, sources, images)
    nist_requested = summary["metadata"].get("nist_requested", True) or (run / "nist").exists()
    if nist_requested:
        audit.stage("nist_artifacts", verify_nist, audit, run, summary)
    if (run / "cropping_reconstruction").exists() and images:
        audit.stage("cropping_artifacts", verify_cropping, audit, root, run, summary, images)
    stage_paths = [run / "provenance" / f"{name}.json" for name in ("main", "nist", "cropping")]
    for path in stage_paths:
        if path.exists():
            audit.stage(
                f"provenance:{path.stem}",
                lambda p: audit.check(f"stage_manifest:{p.stem}", not stage_changes(root, run, p)),
                path,
            )
    if summary.get("schema_version", 1) >= 2:
        for name in ("main", "nist") if nist_requested else ("main",):
            audit.check(
                f"stage_manifest_exists:{name}", (run / f"provenance/{name}.json").is_file()
            )
    errors = [check for check in audit.checks if not check["passed"]]
    dependencies = scientific_files(run) + [
        Path(__file__),
        root / "src/petri_cipher/core.py",
        root / "src/petri_cipher/metrics.py",
        root / "src/petri_cipher/config.py",
        root / "src/petri_cipher/artifacts.py",
        root / "pyproject.toml",
        root / "requirements-py311.lock",
        root / "data/sources.lock.json",
    ]
    if sources:
        dependencies.extend(
            root / item["path"] for item in read_json(run / "source_manifest.json")["images"]
        )
    crop_config = run / "cropping_reconstruction/config.json"
    if crop_config.exists():
        dependencies.append(root / read_json(crop_config)["source"]["path"])
    return {
        "schema_version": 2,
        "status": "passed" if not errors else "failed",
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "run": str(run),
        "summary_sha256": sha256(contained_path(run, "summary.json").read_bytes()),
        "inputs": capture_inputs(root, run, dependencies),
        "scientific_inventory": sorted(
            path.relative_to(run).as_posix() for path in scientific_files(run)
        ),
        "verified_scope": ["image_experiments"]
        + (["nist"] if nist_requested else [])
        + (["cropping_reconstruction"] if (run / "cropping_reconstruction").exists() else []),
        "generation_provenance": "executed_stage_manifests"
        if summary.get("schema_version", 1) >= 2
        else (
            "legacy_partial; recorded main source hashes archived, "
            "missing historical stages not recreated"
        ),
        "metric_tolerance": {"relative": 1e-11, "absolute": 1e-10},
        "method": (
            "Artifact checks, independent XOR identities, "
            "64-byte generator prefix per image; no timing rerun"
        ),
        "check_count": len(audit.checks),
        "error_count": len(errors),
        "errors": errors,
        "checks": audit.checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", nargs="?", type=Path, default=Path("results/reproduction"))
    arguments = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    run = arguments.run.resolve(strict=True)
    if not run.is_relative_to(root):
        parser.error("Run directory must be inside this project")
    output = run / "verification.json"
    if output.is_symlink():
        parser.error("verification.json must not be a symlink")
    try:
        result = verify(root, run)
    except Exception as error:
        result = {
            "status": "failed",
            "errors": [{"detail": f"{type(error).__name__}: {error}"}],
            "error_count": 1,
        }
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "status": result["status"],
                "error_count": result["error_count"],
                "output": str(output),
            }
        )
    )
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
