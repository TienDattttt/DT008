"""Run fresh image experiments and print every requested compliance check.

Exit 0 means all checks passed; exit 1 means at least one check failed.
The same key and nonce are retained for differential and CPA comparisons.
"""

from __future__ import annotations

import hashlib
import json
import platform
import shutil
import sys
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image

from petri_cipher import core, metrics
from petri_cipher.config import parse_config

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class StepCounts:
    steps: int = 0
    sha256_calls: int = 0
    halt_events: int = 0
    injected_tokens: int = 0
    recovery_batches: int = 0
    one_hash_per_step: bool = True
    full_state_hashed: bool = True
    digest_byte_zero: bool = True


def trace_encryption(plain: bytes, key, config, nonce: bytes) -> tuple[bytes, dict]:
    """Observe the real cipher without editing its state or global hashlib."""
    counts = {phase: StepCounts() for phase in ("warmup", "pixels")}
    active = []
    real_sha256 = hashlib.sha256

    class ObservedGenerator(core.PetriGenerator):
        def __init__(self, *args):
            self.phase = "warmup"
            active.append(self)
            super().__init__(*args)
            self.phase = "pixels"

        def next_byte(self):
            phase = counts[self.phase]
            self.step_hashes, self.expected_byte = 0, None
            before = self.injections
            value = super().next_byte()
            injected = self.injections - before
            phase.steps += 1
            phase.halt_events += int(injected > 0)
            phase.injected_tokens += injected
            phase.recovery_batches += injected // 5
            phase.one_hash_per_step &= self.step_hashes == 1
            phase.digest_byte_zero &= value == self.expected_byte
            return value

    def counted_sha256(data):
        generator = active[-1]
        phase = counts[generator.phase]
        phase.sha256_calls += 1
        generator.step_hashes += 1
        expected = generator.marking.astype("<i8", copy=False).tobytes(order="C")
        phase.full_state_hashed &= data == expected
        digest = real_sha256(data)
        generator.expected_byte = digest.digest()[0]
        return digest

    proxy = SimpleNamespace(sha256=counted_sha256)
    with (
        patch.object(core, "PetriGenerator", ObservedGenerator),
        patch.object(core, "hashlib", proxy),
    ):
        blob = core.encrypt(plain, key, config, nonce)
    return blob, {name: asdict(value) for name, value in counts.items()}


def forced_halt_probe() -> dict:
    """Separate adversarial state: exercise recovery even if the image has no halt."""
    inputs = np.full((256, 256), 4, np.int64)
    key = core.SecretKey(inputs, inputs.T, np.full(256, 10, np.int64))
    generator = core.PetriGenerator(key, bytes(16), core.CipherConfig(16, 0, 0))
    generator.marking[:] = 0
    calls, real_sha256 = [], hashlib.sha256

    def counted_sha256(data):
        calls.append(len(data))
        return real_sha256(data)

    with patch.object(core, "hashlib", SimpleNamespace(sha256=counted_sha256)):
        generator.next_byte()
    return {
        "halt_events": int(generator.injections > 0),
        "injected_tokens": generator.injections,
        "recovery_batches": generator.injections // 5,
        "sha256_input_bytes": calls,
        "marking_min": int(generator.marking.min()),
        "marking_max": int(generator.marking.max()),
    }


def locked_image(name: str) -> tuple[np.ndarray, dict]:
    lock = json.loads((ROOT / "data/sources.lock.json").read_text(encoding="utf-8"))
    entry = next(item for item in lock["images"] if item["name"] == name)
    path = ROOT / f"data/raw/{name}.tif"
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry["file_sha256"]:
        raise ValueError(f"Source file checksum mismatch: {name}")
    with Image.open(path) as source:
        if source.mode != "L" or source.size != (512, 512):
            raise ValueError(f"Expected original 512x512 grayscale TIFF: {name}")
        image = np.asarray(source, dtype=np.uint8).copy()
    if hashlib.sha256(image.tobytes()).hexdigest() != entry["decoded_pixel_sha256"]:
        raise ValueError(f"Source pixel checksum mismatch: {name}")
    return image, entry


class Results:
    def __init__(self, folder: Path):
        self.folder, self.lines, self.checks = folder, [], []

    def log(self, message: str = "") -> None:
        print(message, flush=True)
        self.lines.append(message)
        (self.folder / "terminal.txt").write_text("\n".join(self.lines) + "\n", encoding="utf-8")

    def check(self, name: str, passed: bool, detail: str) -> None:
        self.checks.append({"name": name, "passed": bool(passed), "detail": detail})
        self.log(f"[{'PASS' if passed else 'FAIL'}] {name}: {detail}")


def main() -> int:
    started = perf_counter()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = ROOT / "results/paper_compliance" / stamp
    output.mkdir(parents=True, exist_ok=False)
    result = Results(output)
    settings = parse_config(json.loads((ROOT / "configs/reproduction.json").read_text()))
    config = settings.cipher
    original, source = locked_image("peppers")
    second, second_source = locked_image("mandrill")
    key = core.generate_key(settings.seed)
    core.save_key(key, output / "key.npz")
    plain = original.tobytes()

    result.log("PAPER COMPLIANCE - FRESH EXECUTION")
    result.log("Image: Peppers 512x512, 8-bit grayscale; CPA pair: Mandrill 512x512")
    result.log(f"Source file SHA-256: {source['file_sha256']}")
    result.log(f"Key seed: {settings.seed} (public educational fixture)")
    result.log(
        f"Configuration: nonce={config.nonce_bytes}, mixing={config.mixing_steps}, "
        f"warmup={config.warmup_steps}"
    )
    result.log("Primary nonce: generated once by encrypt(); no retries or parameter search")
    result.log("Differential/CPA: same key and same nonce; pixel bytes exclude nonce prefix")
    result.log("SSIM: local 7x7/sample covariance and global population; K1=.01,K2=.03,L=255")
    result.log("Timing: one full warm-up roundtrip, then one uninstrumented measured roundtrip")
    result.log(
        "Timing includes initialization and algorithm warm-up; encryption also generates nonce"
    )
    result.log("Timing excludes I/O, key generation, metrics and instrumentation")
    result.log("Running untimed full-image warm-up...")
    warm_blob = core.encrypt(plain, key, config)
    if core.decrypt(warm_blob, key, config) != plain:
        raise AssertionError("Warm-up failed lossless decryption")
    result.log("Warm-up completed. Running measured encryption/decryption...")

    tick = perf_counter()
    blob = core.encrypt(plain, key, config)
    encryption_seconds = perf_counter() - tick
    tick = perf_counter()
    recovered = core.decrypt(blob, key, config)
    decryption_seconds = perf_counter() - tick
    nonce = blob[: config.nonce_bytes]
    cipher = np.frombuffer(blob[config.nonce_bytes :], np.uint8).reshape(original.shape)
    decrypted = np.frombuffer(recovered, np.uint8).reshape(original.shape)
    result.log(f"Nonce hex: {nonce.hex()}")
    result.log(f"Encryption time: {encryption_seconds:.6f} seconds")
    result.log(f"Decryption time: {decryption_seconds:.6f} seconds")
    result.log("\n1. LOSSLESS DECRYPTION")
    result.check("Byte-exact recovery", recovered == plain, f"{len(plain)} bytes compared")
    for label, value, expected in (
        ("MSE(original,decrypted)", metrics.mse(original, decrypted), 0.0),
        ("SSIM local(original,decrypted)", metrics.ssim(original, decrypted), 1.0),
        ("SSIM global(original,decrypted)", metrics.global_ssim(original, decrypted), 1.0),
    ):
        result.check(label, value == expected, f"{value:.12f}; required == {expected}")

    result.log("\n2. HALT RECOVERY AND SHA-256 (separate instrumented encryption)")
    observed_blob, trace = trace_encryption(plain, key, config, nonce)
    result.check(
        "Instrumentation preserves ciphertext", observed_blob == blob, "full blob comparison"
    )
    for phase, expected in (
        ("warmup", config.mixing_steps + config.warmup_steps),
        ("pixels", original.size),
    ):
        counts = trace[phase]
        result.log(f"{phase}: {json.dumps(counts)}")
        result.check(
            f"{phase}: one SHA-256 per step",
            counts["steps"] == counts["sha256_calls"] == expected and counts["one_hash_per_step"],
            f"expected steps={expected}",
        )
        result.check(
            f"{phase}: full updated state and digest[0]",
            counts["full_state_hashed"] and counts["digest_byte_zero"],
            "2048 state bytes checked at every SHA-256 call",
        )
    result.log(
        f"Total SHA-256 calls: {sum(item['sha256_calls'] for item in trace.values())} "
        "(pixel steps + discarded warm-up steps)"
    )
    probe = forced_halt_probe()
    result.log(f"Separate forced-halt probe: {json.dumps(probe)}")
    result.check(
        "Forced halt: five-token batches",
        probe
        == {
            "halt_events": 1,
            "injected_tokens": 1025,
            "recovery_batches": 205,
            "sha256_input_bytes": [2048],
            "marking_min": 4,
            "marking_max": 5,
        },
        "one event, 1025 tokens, 205 batches, one SHA-256",
    )

    result.log("\n3. CIPHERTEXT STATISTICS AND REQUESTED THRESHOLDS")
    entropy = metrics.entropy(cipher)
    result.check("Entropy", entropy >= 7.997, f"{entropy:.12f}; required >= 7.997")
    for direction, value in metrics.correlations(cipher).items():
        displayed = f"{value:.12f}" if value is not None else "undefined"
        result.check(
            f"Correlation {direction}",
            value is not None and abs(value) < 0.01,
            f"{displayed}; required |r| < 0.01",
        )
    gvd = metrics.gvd(original, cipher)
    result.check("GVD", gvd >= 0.96, f"{gvd:.12f}; required >= 0.96")
    index = original.size // 2
    changed = bytearray(plain)
    changed[index] ^= 1
    result.log(
        f"Differential: XOR 1 at flat index={index}, "
        f"row={index // original.shape[1]}, column={index % original.shape[1]}"
    )
    changed_blob = core.encrypt(bytes(changed), key, config, nonce)
    changed_cipher = np.frombuffer(changed_blob[config.nonce_bytes :], np.uint8).reshape(
        original.shape
    )
    difference = metrics.differential(cipher, changed_cipher)
    result.check(
        "Differential NPCR",
        difference["npcr"] >= 99.5,
        f"{difference['npcr']:.12f}%; required >= 99.5%",
    )
    result.check(
        "Differential UACI",
        30 <= difference["uaci"] <= 36,
        f"{difference['uaci']:.12f}%; required 30%..36%",
    )
    result.log("Published XOR recurrence predicts NPCR=50%, UACI=50/255% for this bit-0 change")
    second_blob = core.encrypt(second.tobytes(), key, config, nonce)
    second_cipher = np.frombuffer(second_blob[config.nonce_bytes :], np.uint8).reshape(second.shape)
    cpa_count = int(np.count_nonzero((original ^ second) != (cipher ^ second_cipher)))
    cpa_percentage = 100 * cpa_count / original.size
    result.check(
        "CPA inequality percentage",
        cpa_percentage >= 99.5,
        f"{cpa_count}/{original.size} = {cpa_percentage:.12f}%; required >= 99.5%",
    )
    result.log("CPA inequality is the requested count; it does not prove CPA security")

    result.log("\n4. ONE-BIT KEY SENSITIVITY (full decryption API)")
    marking = key.initial_marking.copy()
    marking[0] ^= 1
    wrong_key = replace(key, initial_marking=marking)
    changed_bits = sum(int(value).bit_count() for value in (marking ^ key.initial_marking))
    result.check(
        "Exactly one secret-key bit changed",
        changed_bits == 1,
        f"changed bits={changed_bits}, component=M0[0]; I/O unchanged",
    )
    wrong_plain = core.decrypt(blob, wrong_key, config)
    wrong_image = np.frombuffer(wrong_plain, np.uint8).reshape(original.shape)
    wrong_mse = metrics.mse(original, wrong_image)
    wrong_local, wrong_global = (
        metrics.ssim(original, wrong_image),
        metrics.global_ssim(original, wrong_image),
    )
    result.log(
        "Declared wrong-key diagnostics: MSE >= 5000, |SSIM| < 0.05 "
        "(operational cutoffs for 'large'/'near zero')"
    )
    result.check("Wrong-key MSE", wrong_mse >= 5000, f"{wrong_mse:.12f}; required >= 5000")
    result.check(
        "Wrong-key SSIM local",
        abs(wrong_local) < 0.05,
        f"{wrong_local:.12f}; required |SSIM| < 0.05",
    )
    result.check(
        "Wrong-key SSIM global",
        abs(wrong_global) < 0.05,
        f"{wrong_global:.12f}; required |SSIM| < 0.05",
    )
    result.log("These metrics describe distortion; they do not prove complete randomness")

    core.save_key(wrong_key, output / "wrong_key.npz")
    for name, data in (
        ("ciphertext", blob),
        ("differential", changed_blob),
        ("cpa_second", second_blob),
    ):
        (output / f"{name}.bin").write_bytes(data)
    for name, image in (
        ("original", original),
        ("encrypted", cipher),
        ("decrypted", decrypted),
        ("wrong_key_decrypted", wrong_image),
    ):
        Image.fromarray(image).save(output / f"{name}.png")
    failed = [check["name"] for check in result.checks if not check["passed"]]
    result.log("\n5. FINAL RESULT")
    result.log(f"Checks passed: {len(result.checks) - len(failed)}/{len(result.checks)}")
    result.log(f"Failed checks: {', '.join(failed) if failed else 'none'}")
    result.log(
        f"Actual encryption/decryption: {encryption_seconds:.6f}s / {decryption_seconds:.6f}s"
    )
    result.log(f"Total elapsed: {perf_counter() - started:.6f} seconds")
    result.log(f"Artifacts: {output.relative_to(ROOT).as_posix()}")
    result.log(f"EXIT CODE: {int(bool(failed))}")
    evidence = {
        "checks": result.checks,
        "trace": trace,
        "forced_halt_probe": probe,
        "encryption_seconds": encryption_seconds,
        "decryption_seconds": decryption_seconds,
        "timing_repeats": 1,
        "timing_warmup_roundtrips": 1,
        "config": settings.to_dict(),
        "nonce_hex": nonce.hex(),
        "sources": [source, second_source],
        "python": sys.version,
        "platform": platform.platform(),
        "failed_checks": failed,
        "scope": "Fresh full cipher calls; no cached ciphertext or keystream",
    }
    evidence["source_sha256"] = {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (
            Path(__file__),
            ROOT / "src/petri_cipher/core.py",
            ROOT / "src/petri_cipher/metrics.py",
        )
    }
    (output / "result.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    shutil.copyfile(Path(__file__), output / "executed_script.py")
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
