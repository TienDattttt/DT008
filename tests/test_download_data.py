"""Regression checks for the downloader's immutable source trust anchor."""

import hashlib
import importlib.util
import json
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/download_data.py"
SPEC = importlib.util.spec_from_file_location("download_data", SCRIPT)
downloader = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(downloader)


def image_bytes(*, mode="L", size=(8, 8), file_format="TIFF", pixel=37):
    image = Image.new(mode, size, pixel)
    stream = BytesIO()
    image.save(stream, format=file_format)
    return stream.getvalue(), image.tobytes()


@pytest.fixture
def dataset(tmp_path):
    content, pixels = image_bytes()
    source = {
        "name": "fixture",
        "repository": "unit-test fixture",
        "source_id": "fixture.tif",
        "source_url": "https://example.test/fixture.tif",
        "width": 8,
        "height": 8,
        "mode": "L",
        "file_sha256": hashlib.sha256(content).hexdigest(),
        "decoded_pixel_sha256": hashlib.sha256(pixels).hexdigest(),
    }
    lock_path = tmp_path / "sources.lock.json"
    lock_path.write_text(json.dumps({"schema_version": 1, "images": [source]}), encoding="utf-8")
    return tmp_path / "data", lock_path, source, content


def install_response(monkeypatch, content):
    monkeypatch.setattr(downloader, "urlopen", lambda *args, **kwargs: BytesIO(content))


def block_network(monkeypatch):
    def unexpected_request(*args, **kwargs):
        raise AssertionError("A cached dataset must be checked without a network request")

    monkeypatch.setattr(downloader, "urlopen", unexpected_request)


def test_valid_download_and_cached_verification_preserve_manifest(dataset, monkeypatch):
    data_dir, lock_path, source, content = dataset
    install_response(monkeypatch, content)
    first = downloader.download_dataset(data_dir, lock_path)
    manifest = data_dir / "manifest.json"
    before = manifest.read_bytes(), manifest.stat().st_mtime_ns
    block_network(monkeypatch)
    second = downloader.download_dataset(data_dir, lock_path)
    assert second == first
    assert (manifest.read_bytes(), manifest.stat().st_mtime_ns) == before
    assert (data_dir / "raw/fixture.tif").read_bytes() == content
    assert second["images"][0]["file_sha256"] == source["file_sha256"]


def test_cached_pixel_mutation_fails_without_repinning(dataset, monkeypatch):
    data_dir, lock_path, identity, content = dataset
    (data_dir / "raw").mkdir(parents=True)
    path = data_dir / "raw/fixture.tif"
    with Image.open(BytesIO(content)) as source:
        changed = source.copy()
    changed.putpixel((0, 0), changed.getpixel((0, 0)) ^ 1)
    replacement = BytesIO()
    changed.save(replacement, format="TIFF")
    path.write_bytes(replacement.getvalue())
    manifest = data_dir / "manifest.json"
    manifest.write_text(
        json.dumps({"images": [{**identity, "path": "data/raw/fixture.tif"}]}),
        encoding="utf-8",
    )
    before = manifest.read_bytes(), manifest.stat().st_mtime_ns, lock_path.read_bytes()
    changed_bytes = path.read_bytes()
    block_network(monkeypatch)
    with pytest.raises(ValueError, match="file SHA-256"):
        downloader.download_dataset(data_dir, lock_path)
    assert (manifest.read_bytes(), manifest.stat().st_mtime_ns, lock_path.read_bytes()) == before
    assert path.read_bytes() == changed_bytes


def test_wrong_download_is_not_published(dataset, monkeypatch):
    data_dir, lock_path, _, _ = dataset
    wrong, _ = image_bytes(pixel=38)
    install_response(monkeypatch, wrong)
    with pytest.raises(ValueError, match="file SHA-256"):
        downloader.download_dataset(data_dir, lock_path)
    assert not (data_dir / "raw/fixture.tif").exists()
    assert not (data_dir / "manifest.json").exists()
    assert not list(data_dir.rglob("*.part"))


def test_pixel_checksum_is_checked_before_publication(dataset, monkeypatch):
    data_dir, lock_path, _, content = dataset
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock["images"][0]["decoded_pixel_sha256"] = "0" * 64
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    install_response(monkeypatch, content)
    with pytest.raises(ValueError, match="decoded pixel SHA-256"):
        downloader.download_dataset(data_dir, lock_path)
    assert not (data_dir / "raw/fixture.tif").exists()
    assert not (data_dir / "manifest.json").exists()


@pytest.mark.parametrize("change", ["format", "mode", "dimensions"])
def test_locked_bytes_still_require_grayscale_tiff_identity(dataset, monkeypatch, change):
    data_dir, lock_path, _, _ = dataset
    options = {
        "format": {"file_format": "PNG"},
        "mode": {"mode": "RGB"},
        "dimensions": {"size": (9, 8)},
    }
    content, pixels = image_bytes(**options[change])
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock["images"][0]["file_sha256"] = hashlib.sha256(content).hexdigest()
    lock["images"][0]["decoded_pixel_sha256"] = hashlib.sha256(pixels).hexdigest()
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    install_response(monkeypatch, content)
    with pytest.raises(ValueError, match="expected TIFF|mode or dimensions"):
        downloader.download_dataset(data_dir, lock_path)
    assert not (data_dir / "raw/fixture.tif").exists()
    assert not (data_dir / "manifest.json").exists()


def test_manifest_conflict_fails_before_download(dataset, monkeypatch):
    data_dir, lock_path, source, _ = dataset
    data_dir.mkdir()
    manifest = data_dir / "manifest.json"
    conflict = {**source, "source_url": "https://example.test/changed.tif"}
    original = json.dumps({"images": [conflict]}).encode("utf-8")
    manifest.write_bytes(original)
    before_mtime = manifest.stat().st_mtime_ns
    block_network(monkeypatch)
    with pytest.raises(ValueError, match="manifest differs"):
        downloader.download_dataset(data_dir, lock_path)
    assert manifest.read_bytes() == original
    assert manifest.stat().st_mtime_ns == before_mtime


def test_lock_rejects_duplicate_source_names(dataset):
    _, lock_path, source, _ = dataset
    lock_path.write_text(
        json.dumps({"schema_version": 1, "images": [source, source]}), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="duplicate"):
        downloader.load_sources_lock(lock_path)
