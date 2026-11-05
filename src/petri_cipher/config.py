"""Validate the supported study profile before expensive work starts."""

from __future__ import annotations

import json
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from .artifacts import contained_path, file_sha256
from .core import CipherConfig


def _keys(value: dict, allowed: set[str], name: str) -> None:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    if unknown := value.keys() - allowed:
        raise ValueError(f"Unsupported {name} fields: {sorted(unknown)}")


def _integer(value: object, name: str, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


@dataclass(frozen=True)
class TimingConfig:
    warmup_runs: int = 1
    repeats: int = 3


@dataclass(frozen=True)
class NistConfig:
    sequence_bits: int = 1_000_000
    sequence_count: int = 1
    alpha: float = 0.01

    @property
    def required_bytes(self) -> int:
        return self.sequence_bits * self.sequence_count // 8


@dataclass(frozen=True)
class StudyConfig:
    profile: str
    seed: int
    cipher: CipherConfig
    timing: TimingConfig
    nist: NistConfig
    note: str | None = None

    def to_dict(self) -> dict:
        result = asdict(self)
        if self.note is None:
            result.pop("note")
        return result


def parse_config(raw: dict) -> StudyConfig:
    _keys(raw, {"profile", "seed", "cipher", "timing", "nist", "note"}, "study")
    profile = raw.get("profile", "declared-v1")
    if not isinstance(profile, str) or not profile.strip():
        raise ValueError("profile must be a nonempty string")
    seed = _integer(raw.get("seed", 20261025), "seed")
    cipher = raw.get("cipher", {})
    _keys(cipher, {"nonce_bytes", "mixing_steps", "warmup_steps"}, "cipher")
    settings = {
        "nonce_bytes": _integer(cipher.get("nonce_bytes", 16), "nonce_bytes", 1),
        "mixing_steps": _integer(cipher.get("mixing_steps", 256), "mixing_steps"),
        "warmup_steps": _integer(cipher.get("warmup_steps", 1024), "warmup_steps"),
    }
    timing = raw.get("timing", {})
    _keys(timing, {"warmup_runs", "repeats"}, "timing")
    timing_config = TimingConfig(
        _integer(timing.get("warmup_runs", 1), "timing.warmup_runs"),
        _integer(timing.get("repeats", 3), "timing.repeats", 1),
    )
    nist = raw.get("nist", {})
    _keys(nist, {"sequence_bits", "sequence_count", "alpha"}, "nist")
    bits = _integer(nist.get("sequence_bits", 1_000_000), "nist.sequence_bits", 1_000_000)
    if bits % 32:
        raise ValueError("nist.sequence_bits must be divisible by 32")
    alpha = nist.get("alpha", 0.01)
    if type(alpha) not in {int, float} or alpha != 0.01:
        raise ValueError("This paper profile requires nist.alpha = 0.01")
    nist_config = NistConfig(
        bits, _integer(nist.get("sequence_count", 1), "nist.sequence_count", 1), 0.01
    )
    note = raw.get("note")
    if note is not None and not isinstance(note, str):
        raise ValueError("note must be a string")
    return StudyConfig(profile, seed, CipherConfig(**settings), timing_config, nist_config, note)


def preflight(root: Path, output: Path, config: StudyConfig, *, include_nist: bool = True) -> None:
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise FileExistsError(f"Output must be a fresh directory: {output}")
    manifest = json.loads((root / "data/manifest.json").read_text(encoding="utf-8"))
    lock = json.loads((root / "data/sources.lock.json").read_text(encoding="utf-8"))
    locked = {item["name"]: item for item in lock["images"]}
    largest = 0
    for item in manifest["images"]:
        expected = locked.get(item["name"])
        if expected is None or any(
            item[field] != expected[field]
            for field in (
                "file_sha256",
                "decoded_pixel_sha256",
                "width",
                "height",
                "mode",
                "source_url",
            )
        ):
            raise ValueError(f"Dataset manifest differs from source lock: {item['name']}")
        path = contained_path(root, item["path"])
        if file_sha256(path) != item["file_sha256"]:
            raise ValueError(f"Source file checksum mismatch: {item['name']}")
        if item["name"] in {"clock", "peppers", "mountain", "france", "male"}:
            largest = max(largest, item["width"] * item["height"])
    if include_nist:
        from .nist import validate_installation

        validate_installation(root)
        if config.nist.required_bytes > largest:
            raise ValueError(
                f"NIST needs {config.nist.required_bytes} bytes; image experiments provide "
                f"at most {largest}. Generate a separate stream before using this configuration."
            )
    parent = output.parent
    while not parent.exists():
        parent = parent.parent
    with tempfile.TemporaryFile(dir=parent):
        pass
