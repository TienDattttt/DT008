"""Checksummed artifacts and small, explicit stage manifests."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path

RUNTIME_ROOT = Path(__file__).resolve().parents[2]


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def contained_path(base: Path, relative: str) -> Path:
    supplied = Path(relative)
    if supplied.is_absolute() or ".." in supplied.parts:
        raise ValueError(f"Expected a contained relative path: {relative}")
    path = (base / supplied).resolve(strict=True)
    if not path.is_relative_to(base.resolve()):
        raise ValueError(f"Path escapes artifact root: {relative}")
    return path


def capture_inputs(root: Path, run: Path, paths: Iterable[Path]) -> list[dict]:
    entries = []
    for path in sorted({path.resolve() for path in paths}):
        if path.is_relative_to(run.resolve()):
            base, anchor = "run", run
        elif path.is_relative_to(root.resolve()):
            base, anchor = "project", root
        elif path.is_relative_to(RUNTIME_ROOT):
            base, anchor = "runtime", RUNTIME_ROOT
        else:
            raise ValueError(f"Dependency is outside project/run: {path}")
        entries.append(
            {
                "base": base,
                "path": path.relative_to(anchor.resolve()).as_posix(),
                "sha256": file_sha256(path),
            }
        )
    return entries


def input_changes(root: Path, run: Path, entries: list[dict]) -> list[str]:
    changes = []
    for entry in entries:
        label = f"{entry.get('base')}:{entry.get('path')}"
        try:
            if entry["base"] not in {"project", "run", "runtime"}:
                raise ValueError("Unknown dependency base")
            anchor = {"project": root, "run": run, "runtime": RUNTIME_ROOT}[entry["base"]]
            path = contained_path(anchor, entry["path"])
            if file_sha256(path) != entry["sha256"]:
                changes.append(label)
        except (KeyError, OSError, ValueError, TypeError):
            changes.append(label)
    return changes


def record_stage(
    root: Path, run: Path, stage: str, *, inputs: Iterable[Path], outputs: Iterable[Path]
) -> Path:
    """Record dependencies at execution time; never retrofit historical metadata."""
    folder = run / "provenance"
    entries = capture_inputs(root, run, inputs)
    for entry in entries:
        if entry["base"] in {"project", "runtime"} and Path(entry["path"]).suffix in {
            ".py",
            ".toml",
            ".lock",
            ".json",
            ".html",
            ".md",
        }:
            anchor = root if entry["base"] == "project" else RUNTIME_ROOT
            source = contained_path(anchor, entry["path"])
            archived = folder / "sources" / entry["sha256"] / source.name
            archived.parent.mkdir(parents=True, exist_ok=True)
            if not archived.exists():
                archived.write_bytes(source.read_bytes())
            if file_sha256(archived) != entry["sha256"]:
                raise ValueError(f"Source archive mismatch: {archived}")
            entry["snapshot"] = archived.relative_to(run).as_posix()
    manifest = {
        "schema_version": 1,
        "kind": "executed_stage",
        "stage": stage,
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs": entries,
        "outputs": capture_inputs(root, run, outputs),
    }
    destination = folder / f"{stage}.json"
    write_json(destination, manifest)
    return destination


def stage_changes(root: Path, run: Path, path: Path) -> list[str]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("kind") != "executed_stage" or manifest.get("schema_version") != 1:
        return [f"invalid stage manifest: {path.name}"]
    changes = input_changes(root, run, manifest["inputs"] + manifest["outputs"])
    for entry in manifest["inputs"]:
        if "snapshot" in entry:
            try:
                archived = contained_path(run, entry["snapshot"])
                if file_sha256(archived) != entry["sha256"]:
                    changes.append(f"snapshot:{entry['snapshot']}")
            except (OSError, ValueError):
                changes.append(f"snapshot:{entry['snapshot']}")
    return changes


def verification_status(root: Path, run: Path) -> dict:
    path = run / "verification.json"
    if not path.exists():
        return {"status": "missing", "reason": "Verification has not run"}
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(result, dict):
            return {"status": "invalid", "reason": "Certificate must be an object"}
        if result.get("schema_version") != 2 or not result.get("inputs"):
            return {"status": "stale", "reason": "Legacy certificate does not bind all inputs"}
        if not isinstance(result["inputs"], list) or any(
            not isinstance(entry, dict) for entry in result["inputs"]
        ):
            return {"status": "invalid", "reason": "Malformed dependency list"}
        changed = input_changes(root, run, result["inputs"])
        inventory = sorted(path.relative_to(run).as_posix() for path in scientific_files(run))
        if result.get("scientific_inventory") != inventory:
            changed.append("scientific artifact inventory")
        for stage in ("main", "nist", "cropping"):
            manifest = run / "provenance" / f"{stage}.json"
            if manifest.exists():
                changed.extend(stage_changes(root, run, manifest))
        if file_sha256(run / "summary.json") != result["summary_sha256"]:
            changed.append("run:summary.json")
        if changed:
            return {"status": "stale", "reason": "Verified inputs changed", "changed": changed}
        return result
    except (KeyError, OSError, ValueError, TypeError, AttributeError):
        return {"status": "invalid", "reason": "Unreadable or malformed verification certificate"}


def scientific_files(run: Path) -> list[Path]:
    """Inputs consumed by verification; derived reports/certificates are excluded."""
    files = []
    for name in (
        "summary.json",
        "config.json",
        "source_manifest.json",
        "key.npz",
        "wrong_key.npz",
        "keystream.bin",
    ):
        path = run / name
        if path.is_file():
            files.append(path)
    for name in ("images", "cpa", "noise", "figures", "nist", "cropping_reconstruction"):
        folder = run / name
        if folder.exists():
            files.extend(
                path
                for path in folder.rglob("*")
                if path.is_file()
                and path.name not in {"report.md", "verification.json"}
                and path.suffix not in {".tmp"}
            )
    for stage in ("main", "nist", "cropping"):
        path = run / "provenance" / f"{stage}.json"
        if path.exists():
            files.append(path)
            manifest = json.loads(path.read_text(encoding="utf-8"))
            for entry in manifest["inputs"] + manifest["outputs"]:
                relative = entry.get("snapshot")
                if relative:
                    candidate = run / relative
                    if candidate.is_file():
                        files.append(candidate)
                if entry["base"] == "run":
                    candidate = run / entry["path"]
                    if candidate.is_file():
                        files.append(candidate)
    legacy = run / "provenance/legacy_sources.json"
    if legacy.exists():
        files.append(legacy)
        files.extend(
            path for path in (run / "provenance/legacy_sources").rglob("*") if path.is_file()
        )
    return sorted(set(files))
