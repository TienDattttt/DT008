"""Regression tests for the review findings using synthetic local fixtures only."""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
from PIL import Image

from petri_cipher import cropping, experiments
from petri_cipher.artifacts import (
    file_sha256,
    record_stage,
    stage_changes,
    verification_status,
    write_json,
)
from petri_cipher.metrics import global_ssim, psnr
from petri_cipher.report import _comparison_rows, write_report
from scripts.verify_run import Verification, verify, verify_metrics

PROJECT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def fixture_run(tmp_path_factory):
    """One real small image workflow; it never enters the paper-results directory."""
    root = tmp_path_factory.mktemp("synthetic-project")
    for folder in ("src/petri_cipher", "scripts", "configs"):
        shutil.copytree(
            PROJECT / folder, root / folder, ignore=shutil.ignore_patterns("__pycache__")
        )
    for name in ("pyproject.toml", "requirements-py311.lock"):
        shutil.copyfile(PROJECT / name, root / name)
    (root / "references").mkdir()
    for name in ("article.html", "algorithm_1.jpeg", "algorithm_2.jpeg", "paper_results.json"):
        shutil.copyfile(PROJECT / "references" / name, root / "references" / name)
    (root / "data/raw").mkdir(parents=True)
    rng = np.random.default_rng(87)
    records = []
    for name in ("clock", "peppers", "mountain", "france", "male", "bridge", "mandrill", "airport"):
        pixels = rng.integers(0, 256, (8, 8), dtype=np.uint8)
        path = root / "data/raw" / f"{name}.tif"
        Image.fromarray(pixels).save(path)
        records.append(
            {
                "name": name,
                "path": path.relative_to(root).as_posix(),
                "source_url": f"https://example.invalid/synthetic/{name}",
                "width": 8,
                "height": 8,
                "mode": "L",
                "file_sha256": file_sha256(path),
                "decoded_pixel_sha256": hashlib.sha256(pixels.tobytes()).hexdigest(),
            }
        )
    write_json(
        root / "data/manifest.json", {"policy": "Synthetic test fixture only", "images": records}
    )
    write_json(root / "data/sources.lock.json", {"schema_version": 1, "images": records})
    config = json.loads((PROJECT / "configs/reproduction.json").read_text())
    config["profile"] = "synthetic-test-only"
    config["cipher"].update(mixing_steps=0, warmup_steps=0)
    config["timing"].update(warmup_runs=0, repeats=2)
    run = root / "results/fixture"
    with patch.object(experiments.figures, "create_figures", return_value=[]):
        experiments.run_experiments(root, run, config, include_nist=False)
    # Exercise crop measurement without permitting access to published tables.
    camera = root / "references/camera_candidate.tif"
    Image.fromarray(rng.integers(0, 256, (8, 8), dtype=np.uint8)).save(camera)
    crop_config = json.loads((root / "configs/cropping_reconstruction.json").read_text())
    crop_config["source"]["file_sha256"] = file_sha256(camera)
    write_json(root / "configs/cropping_reconstruction.json", crop_config)
    published = root / "references/paper_results.json"
    saved_reference = published.read_bytes()
    published.unlink()
    cropping.run_cropping(root, run)
    published.write_bytes(saved_reference)
    return root, run


def clone_run(fixture_run, tmp_path):
    root, original = fixture_run
    run = tmp_path / "run"
    shutil.copytree(original, run)
    return root, run


def test_full_small_workflow_and_repeats_two(fixture_run):
    root, run = fixture_run
    result = verify(root, run)
    assert result["status"] == "passed", result["errors"]
    assert result["verified_scope"] == ["image_experiments", "cropping_reconstruction"]
    assert not (run / "nist").exists()
    assert (
        json.loads((run / "summary.json").read_text())["images"]["clock"]["timing"]["repeats"] == 2
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("entropy", 1.0),
        ("mse_encrypted", 1.0),
        ("gvd", 0.0),
        ("ssim_encrypted", 0.5),
        ("ssim_global_encrypted", 0.5),
    ],
)
def test_verifier_rejects_modified_cipher_metric(fixture_run, tmp_path, field, value):
    root, run = clone_run(fixture_run, tmp_path)
    summary = json.loads((run / "summary.json").read_text())
    summary["images"]["clock"]["metrics"][field] = value
    write_json(run / "summary.json", summary)
    result = verify(root, run)
    assert result["status"] == "failed"
    assert any(check["name"] == f"metric:clock:{field}" for check in result["errors"])


def test_metric_comparison_preserves_infinite_and_undefined_values():
    audit = Verification()
    verify_metrics(
        audit, "edge", {"psnr": "inf", "correlation": None}, {"psnr": math.inf, "correlation": None}
    )
    assert all(check["passed"] for check in audit.checks)
    verify_metrics(
        audit, "wrong", {"psnr": 999, "correlation": 0}, {"psnr": math.inf, "correlation": None}
    )
    assert not audit.checks[-1]["passed"] and not audit.checks[-2]["passed"]
    image = np.zeros((8, 8), dtype=np.uint8)
    assert math.isinf(psnr(image, image))
    assert global_ssim(image, image) == 1


def test_old_certificate_cannot_attest_changed_summary(fixture_run, tmp_path):
    root, run = clone_run(fixture_run, tmp_path)
    write_json(run / "verification.json", verify(root, run))
    assert verification_status(root, run)["status"] == "passed"
    summary = json.loads((run / "summary.json").read_text())
    summary["images"]["clock"]["metrics"]["entropy"] = 1
    write_json(run / "summary.json", summary)
    assert verification_status(root, run)["status"] == "stale"
    report = write_report(root, run).read_text(encoding="utf-8")
    assert "**stale**" in report
    assert "Xác minh tệp kết quả: **passed**" not in report


@pytest.mark.parametrize(
    "relative",
    [
        "images/clock/nonce.bin",
        "cropping_reconstruction/summary.json",
        "source_manifest.json",
    ],
)
def test_certificate_binds_all_verified_inputs(fixture_run, tmp_path, relative):
    root, run = clone_run(fixture_run, tmp_path)
    write_json(run / "verification.json", verify(root, run))
    path = run / relative
    path.write_bytes(path.read_bytes() + b"changed")
    assert verification_status(root, run)["status"] == "stale"


def test_new_scientific_artifact_invalidates_old_certificate(fixture_run, tmp_path):
    root, run = clone_run(fixture_run, tmp_path)
    write_json(run / "verification.json", verify(root, run))
    assert verification_status(root, run)["status"] == "passed"
    (run / "noise/new_observation.bin").write_bytes(b"new scientific input")
    assert verification_status(root, run)["status"] == "stale"


def test_report_generation_keeps_data_certificate_current(fixture_run, tmp_path):
    root, run = clone_run(fixture_run, tmp_path)
    write_json(run / "verification.json", verify(root, run))
    write_report(root, run)
    assert verification_status(root, run)["status"] == "passed"
    assert not stage_changes(root, run, run / "provenance/report.json")
    assert not stage_changes(root, run, run / "provenance/cropping_report.json")


def test_verifier_checks_noise_and_crop_ssim(fixture_run, tmp_path):
    root, run = clone_run(fixture_run, tmp_path)
    summary = json.loads((run / "summary.json").read_text())
    summary["noise"][0]["ssim"] = -123
    write_json(run / "summary.json", summary)
    crop_path = run / "cropping_reconstruction/summary.json"
    crop = json.loads(crop_path.read_text())
    crop["cases"][0]["ssim_global"] = -123
    write_json(crop_path, crop)
    errors = verify(root, run)["errors"]
    names = {item["name"] for item in errors}
    assert "metric:noise:1percent:ssim" in names
    assert "metric:cropping:corner:ssim_global" in names


def test_stage_provenance_tracks_only_dependencies(tmp_path):
    root = tmp_path / "project"
    run = root / "run"
    run.mkdir(parents=True)
    code, reference, artifact = root / "generate.py", root / "reference.json", run / "values.json"
    code.write_text("print('fixture')")
    reference.write_text("{}")
    artifact.write_text("{}")
    manifest = record_stage(root, run, "fixture", inputs=[code, reference], outputs=[artifact])
    assert not stage_changes(root, run, manifest)
    (root / "unrelated.txt").write_text("notes")
    assert not stage_changes(root, run, manifest)
    reference.write_text('{"different":true}')
    assert stage_changes(root, run, manifest)


def test_report_uses_single_published_table_seven_source(fixture_run, tmp_path):
    root, run = clone_run(fixture_run, tmp_path)
    write_report(root, run)
    report = (run / "cropping_reconstruction/report.md").read_text(encoding="utf-8")
    published = json.loads((root / "references/paper_results.json").read_text())
    for case in published["cropping"]:
        assert str(case["mse"]) in report
    assert "PAPER_TABLE_7" not in (PROJECT / "src/petri_cipher/cropping.py").read_text()


def test_new_crop_requires_its_stage_manifest(fixture_run, tmp_path):
    root, run = clone_run(fixture_run, tmp_path)
    (run / "provenance/cropping.json").unlink()
    result = verify(root, run)
    assert result["status"] == "failed"
    assert any(item["name"] == "stage_manifest_exists:cropping" for item in result["errors"])


def test_comparison_does_not_turn_undefined_correlation_into_zero(fixture_run):
    root, run = fixture_run
    summary = json.loads((run / "summary.json").read_text())
    summary["images"]["clock"]["metrics"]["correlation"]["vertical"] = None
    published = json.loads((root / "references/paper_results.json").read_text())
    row = next(
        row
        for row in _comparison_rows(summary, published)
        if row["image"] == "clock" and row["metric"] == "correlation_vertical"
    )
    assert row["measured"] is None
    assert row["measured_minus_paper"] is None
