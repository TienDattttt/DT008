"""Fetch benchmark TIFFs pinned by a source lock, without implicitly repinning."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LOCK = ROOT / "data/sources.lock.json"
PAPER_URL = "https://academic.oup.com/cybersecurity/article/12/1/tyag019/8728273"
IDENTITY_FIELDS = (
    "name",
    "repository",
    "source_id",
    "source_url",
    "width",
    "height",
    "mode",
    "file_sha256",
    "decoded_pixel_sha256",
)


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def load_sources_lock(path: Path) -> dict:
    """Read an explicit trust anchor; this function never creates or updates it."""
    lock = json.loads(path.read_text(encoding="utf-8"))
    sources = lock.get("images")
    if lock.get("schema_version") != 1 or not isinstance(sources, list) or not sources:
        raise ValueError("Source lock must use schema_version 1 and contain image entries")
    names = set()
    for source in sources:
        if not isinstance(source, dict):
            raise ValueError("Source lock image entries must be objects")
        name = source.get("name", "")
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9_-]+", name) or name in names:
            raise ValueError(f"Invalid or duplicate image name in source lock: {name}")
        names.add(name)
        if any(field not in source for field in IDENTITY_FIELDS):
            raise ValueError(f"Incomplete source identity in lock: {name}")
        if source["mode"] != "L" or any(
            type(source[field]) is not int or source[field] < 1 for field in ("width", "height")
        ):
            raise ValueError(f"Source lock requires positive dimensions and mode L: {name}")
        for field in ("file_sha256", "decoded_pixel_sha256"):
            if not isinstance(source[field], str) or not re.fullmatch(
                r"[0-9a-f]{64}", source[field]
            ):
                raise ValueError(f"Invalid {field} in source lock: {name}")
    return lock


def _image_metadata(content: bytes, source: dict, data_dir: Path) -> dict:
    """Check both locked hashes and decoded image identity before publishing bytes."""
    name = source["name"]
    if _sha256(content) != source["file_sha256"]:
        raise ValueError(f"{name}: file SHA-256 differs from the source lock")
    with Image.open(BytesIO(content)) as image:
        image.load()
        if image.format != "TIFF":
            raise ValueError(f"{name}: expected TIFF, received {image.format}")
        if image.mode != source["mode"] or image.size != (source["width"], source["height"]):
            raise ValueError(f"{name}: mode or dimensions differ from the source lock")
        bits = image.tag_v2.get(258)
        bits = list(bits) if isinstance(bits, tuple | list) else [bits]
        if bits != [8]:
            raise ValueError(f"{name}: expected 8 bits per sample, received {bits}")
        if _sha256(image.tobytes()) != source["decoded_pixel_sha256"]:
            raise ValueError(f"{name}: decoded pixel SHA-256 differs from the source lock")

    destination = data_dir / "raw" / f"{name}.tif"
    dimensions = [source["width"], source["height"]]
    paper_dimensions = source.get("paper_dimensions_as_printed", dimensions)
    return {
        **{field: source[field] for field in IDENTITY_FIELDS},
        "path": destination.relative_to(data_dir.parent).as_posix(),
        "file_bytes": len(content),
        "bits_per_sample": bits,
        "paper_dimensions_as_printed": paper_dimensions,
        "matches_paper_width_height": dimensions == paper_dimensions,
        "matches_paper_height_width": dimensions[::-1] == paper_dimensions,
        "paper_experiments": source.get("paper_experiments", ""),
        "pixel_transforms_applied": [],
        "mapping_status": "matching_official_candidate_not_author_confirmed",
    }


def _publish_new_file(path: Path, content: bytes) -> None:
    """Publish validated content atomically; existing files are never refreshed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite an existing file: {path}")
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(content)
    try:
        if path.exists():
            raise FileExistsError(f"Destination appeared during download: {path}")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def download_image(source: dict, data_dir: Path) -> dict:
    """Verify cached bytes or download bytes matching the supplied locked entry."""
    data_dir = data_dir.resolve()
    destination = data_dir / "raw" / f"{source['name']}.tif"
    if destination.exists():
        return _image_metadata(destination.read_bytes(), source, data_dir)
    request = Request(source["source_url"], headers={"User-Agent": "Academic-reproduction/1.0"})
    with urlopen(request, timeout=90) as response:
        content = response.read()
    metadata = _image_metadata(content, source, data_dir)
    _publish_new_file(destination, content)
    return metadata


def _validate_manifest(manifest: dict, sources: list[dict], data_dir: Path, lock_hash: str) -> None:
    entries = manifest.get("images", [])
    by_name = {entry["name"]: entry for entry in entries}
    if len(by_name) != len(entries) or set(by_name) != {source["name"] for source in sources}:
        raise ValueError("Existing manifest image identities differ from the source lock")
    for source in sources:
        entry = by_name[source["name"]]
        if any(entry.get(field) != source[field] for field in IDENTITY_FIELDS):
            raise ValueError(f"Existing manifest differs from the source lock: {source['name']}")
        expected_path = (data_dir / "raw" / f"{source['name']}.tif").relative_to(data_dir.parent)
        if entry.get("path") != expected_path.as_posix():
            raise ValueError(f"Existing manifest has an unexpected path: {source['name']}")
    if manifest.get("source_lock_sha256", lock_hash) != lock_hash:
        raise ValueError(
            "Existing manifest belongs to another source lock; use a new data directory"
        )


def download_dataset(data_dir: Path, lock_path: Path = DEFAULT_LOCK) -> dict:
    """Acquire a locked dataset or verify it without rewriting a compatible manifest."""
    data_dir, lock_path = data_dir.resolve(), lock_path.resolve()
    lock = load_sources_lock(lock_path)
    sources = lock["images"]
    lock_hash = _sha256(lock_path.read_bytes())
    manifest_path = data_dir / "manifest.json"
    existing = None
    if manifest_path.exists():
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        _validate_manifest(existing, sources, data_dir, lock_hash)

    # Validate every cached image before any network request or new publication.
    cached = {}
    for source in sources:
        path = data_dir / "raw" / f"{source['name']}.tif"
        if path.exists():
            cached[source["name"]] = _image_metadata(path.read_bytes(), source, data_dir)
    images = [
        cached[source["name"]] if source["name"] in cached else download_image(source, data_dir)
        for source in sources
    ]
    if existing is not None:
        return existing

    manifest = {
        "paper_url": PAPER_URL,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_lock_sha256": lock_hash,
        "policy": "Source-lock-verified original TIFF bytes; no pixel transforms.",
        "caveats": [
            "The lock pins the collected baseline files, not unpublished author-original bytes.",
            "Changed sources require an explicitly reviewed new lock and a new data directory.",
        ],
        "images": images,
    }
    content = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    _publish_new_file(manifest_path, content)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--lock", type=Path, default=DEFAULT_LOCK)
    args = parser.parse_args()
    manifest = download_dataset(args.data_dir, args.lock)
    for source in manifest["images"]:
        print(
            f"{source['name']}: {source['width']}x{source['height']} "
            f"{source['mode']} verified {source['file_sha256']}"
        )


if __name__ == "__main__":
    main()
