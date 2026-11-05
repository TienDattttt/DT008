"""Run the published experiments with explicit, auditable reconstruction choices."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import math
import os
import platform
import sys
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import Image

from . import core, figures, metrics
from .artifacts import record_stage
from .config import parse_config, preflight

MAIN_IMAGES = ("clock", "peppers", "mountain", "france", "male")
CPA_PAIRS = (("clock", "bridge"), ("peppers", "mandrill"), ("male", "airport"))


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_value(value):
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_json_value(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value


def _write_json(path: Path, value: dict) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(_json_value(value), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def _checkpoint(output: Path, summary: dict, stage: str) -> None:
    summary["stage"] = stage
    summary["updated_at_utc"] = _timestamp()
    _write_json(output / "summary.json", summary)
    with (output / "progress.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps({"at_utc": summary["updated_at_utc"], "stage": stage}) + "\n")
    print(f"[{summary['updated_at_utc']}] {stage}", flush=True)


def _load_images(root: Path) -> tuple[dict, dict]:
    manifest = json.loads((root / "data/manifest.json").read_text(encoding="utf-8"))
    images = {}
    required = set(MAIN_IMAGES) | {second for _, second in CPA_PAIRS}
    for item in manifest["images"]:
        name = item["name"]
        if name not in required:
            continue
        path = root / item["path"]
        if _sha256(path.read_bytes()) != item["file_sha256"]:
            raise ValueError(f"Source file checksum mismatch: {name}")
        with Image.open(path) as source:
            if source.mode != "L":
                raise ValueError(f"Expected original 8-bit grayscale data: {name}")
            pixels = np.asarray(source, dtype=np.uint8).copy()
        if pixels.shape != (item["height"], item["width"]):
            raise ValueError(f"Image dimensions disagree with manifest: {name}")
        if _sha256(pixels.tobytes()) != item["decoded_pixel_sha256"]:
            raise ValueError(f"Decoded pixel checksum mismatch: {name}")
        images[name] = pixels
    if missing := required - images.keys():
        raise ValueError(f"Missing required images: {sorted(missing)}")
    return images, manifest


def _nonce(seed: int, label: str, size: int) -> bytes:
    """Deterministic experiment nonces; every distinct label gets distinct input."""
    return hashlib.shake_256(f"petri-reproduction:{seed}:{label}".encode()).digest(size)


def _array(data: bytes, shape: tuple[int, int]) -> np.ndarray:
    return np.frombuffer(data, dtype=np.uint8).reshape(shape).copy()


def _save_image(path: Path, pixels: np.ndarray) -> None:
    Image.fromarray(pixels).save(path)


def _timed_roundtrip(
    plain: bytes,
    key: core.SecretKey,
    cipher: core.CipherConfig,
    nonce: bytes,
    repeats: int,
    warmups: int,
) -> tuple[bytes, bytes, dict]:
    for _ in range(warmups):
        warm_blob = core.encrypt(plain, key, cipher, nonce)
        if core.decrypt(warm_blob, key, cipher) != plain:
            raise AssertionError("Warm-up decryption failed")
    encryption_times, decryption_times = [], []
    baseline = None
    for _ in range(repeats):
        started = perf_counter()
        blob = core.encrypt(plain, key, cipher, nonce)
        encryption_times.append(perf_counter() - started)
        started = perf_counter()
        recovered = core.decrypt(blob, key, cipher)
        decryption_times.append(perf_counter() - started)
        if recovered != plain:
            raise AssertionError("Timed decryption did not recover all plaintext bytes")
        if baseline is not None and blob != baseline:
            raise AssertionError("Identical key, nonce and input produced different ciphertext")
        baseline = blob
    return (
        blob,
        recovered,
        {
            "scope": (
                "End-to-end cipher APIs, including state initialization; "
                "excludes image I/O and metrics"
            ),
            "warmup_runs": warmups,
            "repeats": repeats,
            "nonce_policy": "Fixed per image across repetitions",
            "encryption_seconds": encryption_times,
            "decryption_seconds": decryption_times,
            "encryption_mean_seconds": float(np.mean(encryption_times)),
            "decryption_mean_seconds": float(np.mean(decryption_times)),
            "encryption_min_seconds": min(encryption_times),
            "encryption_max_seconds": max(encryption_times),
            "decryption_min_seconds": min(decryption_times),
            "decryption_max_seconds": max(decryption_times),
            "encryption_std_seconds": float(np.std(encryption_times, ddof=1))
            if repeats > 1
            else 0.0,
            "decryption_std_seconds": float(np.std(decryption_times, ddof=1))
            if repeats > 1
            else 0.0,
            "std_convention": "Sample standard deviation (ddof=1), or zero for one repetition",
        },
    )


def _differential_cases(
    original: np.ndarray, encrypted: np.ndarray, stream: bytes, folder: Path
) -> list[dict]:
    plain = original.tobytes()
    cases = []
    for label, index in (("first", 0), ("center", len(plain) // 2), ("last", len(plain) - 1)):
        changed = bytearray(plain)
        changed[index] ^= 1
        changed_cipher = core.encrypt_with_keystream(bytes(changed), stream)
        changed_array = _array(changed_cipher, original.shape)
        measured = metrics.differential(encrypted, changed_array)
        expected_npcr = 100 * (len(plain) - index) / len(plain)
        expected_uaci = expected_npcr / 255
        if not math.isclose(measured["npcr"], expected_npcr, abs_tol=1e-10):
            raise AssertionError("Differential result disagrees with the published XOR recurrence")
        if not math.isclose(measured["uaci"], expected_uaci, abs_tol=1e-10):
            raise AssertionError("Bit-0 change does not match the expected UACI")
        _save_image(folder / f"differential_{label}.png", changed_array)
        cases.append(
            {
                "position": label,
                "index": index,
                "row": index // original.shape[1],
                "column": index % original.shape[1],
                "pixel_count": len(plain),
                "change": "XOR bit 0 with 1",
                "nonce_policy": "same nonce",
                "execution": "Untimed cached keystream recovered from the actual round trip",
                **measured,
                "recurrence_expected_npcr": expected_npcr,
                "recurrence_expected_uaci": expected_uaci,
            }
        )
    return cases


def _cpa_result(
    first: np.ndarray,
    second: np.ndarray,
    cipher_first: np.ndarray,
    cipher_second: np.ndarray,
    stream: bytes,
) -> dict:
    plain_xor = np.bitwise_xor(first, second)
    cipher_xor = np.bitwise_xor(cipher_first, cipher_second)
    count = int(np.count_nonzero(plain_xor != cipher_xor))
    recovered = core.decrypt_with_keystream(cipher_second.tobytes(), stream)
    return {
        "pixels_satisfying_paper_inequality": count,
        "percentage": 100 * count / first.size,
        "second_plaintext_recovered_using_first_known_plaintext": recovered == second.tobytes(),
    }


def run_experiments(root: Path, output: Path, config: dict, *, include_nist: bool = True) -> dict:
    """Execute the declared profile and save measurements after every main stage."""
    root, output = root.resolve(), output.resolve()
    settings = parse_config(config)
    preflight(root, output, settings, include_nist=include_nist)
    config = settings.to_dict()
    seed, cipher = settings.seed, settings.cipher
    repeats, warmups = settings.timing.repeats, settings.timing.warmup_runs
    source_images, manifest = _load_images(root)
    output.mkdir(parents=True, exist_ok=True)
    key = core.generate_key(seed)
    core.save_key(key, output / "key.npz")
    _write_json(output / "config.json", config)
    (output / "source_manifest.json").write_bytes((root / "data/manifest.json").read_bytes())
    generation_sources = [
        root / "src/petri_cipher" / name
        for name in (
            "__init__.py",
            "core.py",
            "metrics.py",
            "experiments.py",
            "figures.py",
            "config.py",
            "artifacts.py",
            "cli.py",
        )
    ]
    source_hashes = {
        path.relative_to(root).as_posix(): _sha256(path.read_bytes()) for path in generation_sources
    }
    summary = {
        "schema_version": 2,
        "scope": "image_experiments",
        "status": "running",
        "started_at_utc": _timestamp(),
        "metadata": {
            "seed": seed,
            "configuration": config,
            "cipher": asdict(cipher),
            "python": sys.version,
            "platform": platform.platform(),
            "processor": platform.processor(),
            "logical_cpus": os.cpu_count(),
            "thread_environment": {
                name: os.environ.get(name)
                for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
            },
            "numpy": np.__version__,
            "package_versions": {
                package: importlib.metadata.version(package)
                for package in ("numpy", "scipy", "Pillow", "scikit-image", "matplotlib")
            },
            "config_sha256": _sha256((output / "config.json").read_bytes()),
            "source_sha256": source_hashes,
            "key_fingerprint": key.fingerprint(),
            "nonce_generation": (
                "SHAKE-256 of experiment seed and unique case label; "
                "deterministic for reproducibility"
            ),
            "source_manifest_sha256": _sha256((root / "data/manifest.json").read_bytes()),
            "source_policy": manifest["policy"],
            "comparison_policy": "One declared profile; no tuning to the published result tables",
            "nist_requested": include_nist,
        },
        "artifacts": {
            "configuration": "config.json",
            "measurements": "summary.json",
            "progress": "progress.jsonl",
            "key": "key.npz",
            "source_manifest": "source_manifest.json",
        },
        "images": {},
        "differential": {},
        "fresh_nonce_differential": {},
        "original_vs_cipher": {},
        "cpa": [],
        "key_sensitivity": {},
        "noise": [],
        "cropping": {
            "status": "skipped",
            "reason": "Photographer source file and resolution unresolved; no substitute used",
        },
    }
    arrays, streams, blobs, nonces = {}, {}, {}, {}
    wrong_images, noise_images, cpa_images = {}, [], []
    _checkpoint(output, summary, "validated_sources")
    try:
        for name in MAIN_IMAGES:
            original = source_images[name]
            plain = original.tobytes()
            nonce = _nonce(seed, f"main:{name}", cipher.nonce_bytes)
            folder = output / "images" / name
            folder.mkdir(parents=True)
            _checkpoint(output, summary, f"timing:{name}")
            blob, recovered, timing = _timed_roundtrip(plain, key, cipher, nonce, repeats, warmups)
            encrypted = _array(blob[cipher.nonce_bytes :], original.shape)
            decrypted = _array(recovered, original.shape)
            stream = core.extract_keystream(plain, encrypted.tobytes())
            arrays[name] = {"original": original, "encrypted": encrypted, "decrypted": decrypted}
            streams[name], blobs[name], nonces[name] = stream, blob, nonce
            for field, image in arrays[name].items():
                _save_image(folder / f"{field}.png", image)
            (folder / "ciphertext.bin").write_bytes(blob)
            (folder / "nonce.bin").write_bytes(nonce)
            summary["images"][name] = {
                "width": original.shape[1],
                "height": original.shape[0],
                "nonce_hex": nonce.hex(),
                "plaintext_sha256": _sha256(plain),
                "ciphertext_blob_sha256": _sha256(blob),
                "keystream_sha256": _sha256(stream),
                "recovered_exact": recovered == plain,
                "metrics": metrics.image_metrics(original, encrypted, decrypted),
                "timing": timing,
            }
            summary["original_vs_cipher"][name] = metrics.differential(original, encrypted)
            summary["differential"][name] = _differential_cases(original, encrypted, stream, folder)
            _checkpoint(output, summary, f"completed_main:{name}")

        longest = max(streams, key=lambda name: len(streams[name]))
        (output / "keystream.bin").write_bytes(streams[longest])
        summary["keystream"] = {
            "path": "keystream.bin",
            "source_image": longest,
            "length_bytes": len(streams[longest]),
            "sha256": _sha256(streams[longest]),
            "extraction": (
                "K[i] = P[i] XOR C[i] XOR C[i-1], with C[-1]=0; actual measured round trip"
            ),
        }
        _checkpoint(output, summary, "saved_nist_keystream")

        for name in MAIN_IMAGES:
            original = source_images[name]
            changed = bytearray(original.tobytes())
            changed[len(changed) // 2] ^= 1
            nonce = _nonce(seed, f"differential:fresh:{name}", cipher.nonce_bytes)
            blob = core.encrypt(bytes(changed), key, cipher, nonce)
            encrypted = _array(blob[cipher.nonce_bytes :], original.shape)
            folder = output / "images" / name
            _save_image(folder / "differential_center_fresh_nonce.png", encrypted)
            summary["fresh_nonce_differential"][name] = {
                "position": "center",
                "nonce_hex": nonce.hex(),
                "nonce_policy": "fresh nonce; measures both nonce and plaintext change",
                "execution": "Full cipher API, untimed",
                **metrics.differential(arrays[name]["encrypted"], encrypted),
            }
            _checkpoint(output, summary, f"completed_fresh_nonce_differential:{name}")

        cpa_folder = output / "cpa"
        cpa_folder.mkdir()
        for first_name, second_name in CPA_PAIRS:
            first, second = source_images[first_name], source_images[second_name]
            if first.shape != second.shape:
                raise ValueError("CPA pair dimensions must match")
            stream = streams[first_name]
            cipher_first = arrays[first_name]["encrypted"]
            same = _array(core.encrypt_with_keystream(second.tobytes(), stream), second.shape)
            nonce = _nonce(seed, f"cpa:fresh:{second_name}", cipher.nonce_bytes)
            fresh_blob = core.encrypt(second.tobytes(), key, cipher, nonce)
            fresh = _array(fresh_blob[cipher.nonce_bytes :], second.shape)
            _save_image(cpa_folder / f"{second_name}_same_nonce.png", same)
            _save_image(cpa_folder / f"{second_name}_fresh_nonce.png", fresh)
            (cpa_folder / f"{second_name}_fresh_nonce.bin").write_bytes(fresh_blob)
            summary["cpa"].append(
                {
                    "first": first_name,
                    "second": second_name,
                    "pixel_count": first.size,
                    "same_nonce": {
                        "nonce_hex": nonces[first_name].hex(),
                        "execution": "Untimed cached keystream",
                        **_cpa_result(first, second, cipher_first, same, stream),
                    },
                    "fresh_nonce": {
                        "nonce_hex": nonce.hex(),
                        "execution": "Full cipher API, untimed",
                        **_cpa_result(first, second, cipher_first, fresh, stream),
                    },
                }
            )
            cpa_images.append(
                {
                    "first_name": first_name,
                    "second_name": second_name,
                    "first": first,
                    "second": second,
                    "plain_xor": np.bitwise_xor(first, second),
                    "cipher_xor": np.bitwise_xor(cipher_first, fresh),
                }
            )
            _checkpoint(output, summary, f"completed_cpa:{first_name}:{second_name}")

        changed_marking = key.initial_marking.copy()
        changed_marking[0] ^= 1
        wrong_key = replace(key, initial_marking=changed_marking)
        core.save_key(wrong_key, output / "wrong_key.npz")
        for name in ("mountain", "peppers"):
            recovered = core.decrypt(blobs[name], wrong_key, cipher)
            wrong = _array(recovered, source_images[name].shape)
            wrong_images[name] = wrong
            _save_image(output / "images" / name / "wrong_key_decrypted.png", wrong)
            summary["key_sensitivity"][name] = {
                "change": "initial_marking[0] XOR 1",
                "wrong_key_fingerprint": wrong_key.fingerprint(),
                "execution": "Full decrypt API with original nonce",
                "recovered_exact": recovered == source_images[name].tobytes(),
                **metrics.recovery_metrics(source_images[name], wrong),
            }
            _checkpoint(output, summary, f"completed_key_sensitivity:{name}")

        noise_folder = output / "noise"
        noise_folder.mkdir()
        original = source_images["peppers"]
        base_cipher = arrays["peppers"]["encrypted"]
        rng = np.random.default_rng(seed)
        for density in (0.01, 0.05, 0.10, 0.25):
            noisy = base_cipher.ravel().copy()
            count = round(noisy.size * density)
            indices = rng.choice(noisy.size, count, replace=False)
            noisy[indices] = rng.integers(0, 2, count, dtype=np.uint8) * 255
            selected = np.zeros(noisy.size, dtype=bool)
            selected[indices] = True
            changed = noisy != base_cipher.ravel()
            recovered = core.decrypt_with_keystream(noisy.tobytes(), streams["peppers"])
            recovered_array = _array(recovered, original.shape)
            cipher_delta = np.bitwise_xor(noisy, base_cipher.ravel())
            expected_error = cipher_delta.copy()
            expected_error[1:] ^= cipher_delta[:-1]
            actual_error = np.bitwise_xor(recovered_array.ravel(), original.ravel())
            if not np.array_equal(expected_error, actual_error):
                raise AssertionError("Noise errors disagree with one-byte ciphertext feedback")
            label = f"{density:.0%}".replace("%", "percent")
            np.savez_compressed(
                noise_folder / f"{label}_masks.npz",
                selected=selected.reshape(original.shape),
                changed=changed.reshape(original.shape),
            )
            noisy_array = noisy.reshape(original.shape)
            _save_image(noise_folder / f"{label}_encrypted.png", noisy_array)
            _save_image(noise_folder / f"{label}_recovered.png", recovered_array)
            summary["noise"].append(
                {
                    "image": "peppers",
                    "density": density,
                    "selected_pixels": count,
                    "changed_ciphertext_pixels": int(np.count_nonzero(changed)),
                    "changed_plaintext_pixels": int(np.count_nonzero(actual_error)),
                    "mask_path": f"noise/{label}_masks.npz",
                    "rng": "NumPy PCG64, shared fixed-seed sequence",
                    "execution": (
                        "Untimed cached keystream; identical to full deterministic decryption"
                    ),
                    "feedback_error_recurrence_verified": True,
                    **metrics.recovery_metrics(original, recovered_array),
                }
            )
            noise_images.append(
                {"density": density, "encrypted": noisy_array, "recovered": recovered_array}
            )
            _checkpoint(output, summary, f"completed_noise:{label}")

        summary["figures"] = figures.create_figures(
            output, arrays, summary, wrong_images, noise_images, cpa_images
        )
        summary["status"] = "complete"
        summary["finished_at_utc"] = _timestamp()
        _checkpoint(output, summary, "complete")
        record_stage(
            root,
            output,
            "main",
            inputs=[
                *generation_sources,
                root / "pyproject.toml",
                root / "requirements-py311.lock",
                root / "data/manifest.json",
                root / "data/sources.lock.json",
                root / "references/article.html",
                root / "references/algorithm_1.jpeg",
                root / "references/algorithm_2.jpeg",
                output / "config.json",
                *(root / item["path"] for item in manifest["images"]),
            ],
            outputs=[
                path
                for path in output.rglob("*")
                if path.is_file() and "provenance" not in path.relative_to(output).parts
            ],
        )
        return summary
    except Exception as error:
        summary["status"] = "failed"
        summary["error"] = f"{type(error).__name__}: {error}"
        _checkpoint(output, summary, "failed")
        raise
