"""Configuration contracts and early CLI rejection without running encryption."""

import hashlib
import json
import sys
from unittest.mock import Mock

import pytest

from petri_cipher import cli, core, experiments, nist, report
from petri_cipher.config import parse_config, preflight


@pytest.fixture
def raw_config():
    return {
        "profile": "unit-test-profile",
        "seed": 7,
        "cipher": {"nonce_bytes": 16, "mixing_steps": 0, "warmup_steps": 0},
        "timing": {"warmup_runs": 0, "repeats": 2},
        "nist": {"sequence_bits": 1_000_000, "sequence_count": 1, "alpha": 0.01},
        "note": "Configuration unit-test fixture; never used as study data",
    }


def set_field(config, path, value):
    target = config
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value


@pytest.mark.parametrize("section", [None, "cipher", "timing", "nist"])
def test_unknown_fields_are_rejected(raw_config, section):
    target = raw_config if section is None else raw_config[section]
    target["unsupported"] = 1
    with pytest.raises(ValueError, match="Unsupported"):
        parse_config(raw_config)


@pytest.mark.parametrize("value", [True, 1.0])
@pytest.mark.parametrize(
    "path",
    [
        ("seed",),
        ("cipher", "nonce_bytes"),
        ("cipher", "mixing_steps"),
        ("cipher", "warmup_steps"),
        ("timing", "warmup_runs"),
        ("timing", "repeats"),
        ("nist", "sequence_bits"),
        ("nist", "sequence_count"),
    ],
)
def test_integer_fields_reject_bool_and_float(raw_config, path, value):
    set_field(raw_config, path, value)
    with pytest.raises(ValueError, match="integer"):
        parse_config(raw_config)


@pytest.mark.parametrize("alpha", [0.005, 0.05, True, "0.01", None])
def test_only_the_papers_alpha_is_supported(raw_config, alpha):
    raw_config["nist"]["alpha"] = alpha
    with pytest.raises(ValueError, match="nist.alpha"):
        parse_config(raw_config)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("seed",), -1),
        (("cipher", "nonce_bytes"), 257),
        (("cipher", "warmup_steps"), -1),
        (("timing", "repeats"), 0),
        (("nist", "sequence_bits"), 999_999),
        (("nist", "sequence_bits"), 1_000_001),
        (("nist", "sequence_count"), 0),
    ],
)
def test_invalid_ranges_and_bit_alignment_are_rejected(raw_config, path, value):
    set_field(raw_config, path, value)
    with pytest.raises(ValueError):
        parse_config(raw_config)


@pytest.mark.parametrize("section", ["cipher", "timing", "nist"])
def test_sections_must_be_objects(raw_config, section):
    raw_config[section] = []
    with pytest.raises(ValueError, match="object"):
        parse_config(raw_config)


def test_resolved_config_round_trip_preserves_two_timing_repeats(raw_config):
    original = json.loads(json.dumps(raw_config))
    config = parse_config(raw_config)
    assert config.timing.repeats == 2
    assert config.nist.alpha == 0.01
    assert config.nist.required_bytes == 125_000
    assert parse_config(config.to_dict()) == config
    assert config.to_dict() == original
    assert raw_config == original


def test_defaults_round_trip_without_an_invented_note():
    config = parse_config({})
    assert "note" not in config.to_dict()
    assert parse_config(config.to_dict()) == config


@pytest.fixture
def project(tmp_path):
    """Only preflight metadata: this file is intentionally not a study image."""
    root = tmp_path / "project"
    source = root / "data/raw/preflight.fixture"
    source.parent.mkdir(parents=True)
    content = b"Small preflight-only source fixture"
    source.write_bytes(content)
    identity = {
        "name": "male",
        "repository": "unit-test fixture",
        "source_id": "preflight.fixture",
        "source_url": "https://example.test/preflight.fixture",
        "file_sha256": hashlib.sha256(content).hexdigest(),
        "decoded_pixel_sha256": hashlib.sha256(b"Preflight-only pixel identity").hexdigest(),
        "width": 512,
        "height": 512,
        "mode": "L",
    }
    manifest = {
        "images": [
            {
                **identity,
                "path": "data/raw/preflight.fixture",
            }
        ],
    }
    (root / "data/manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (root / "data/sources.lock.json").write_text(
        json.dumps({"schema_version": 1, "images": [identity]}), encoding="utf-8"
    )
    return root


def configure_cli(monkeypatch, root, raw_config, *, skip_nist=False):
    config_path = root / "fixture-config.json"
    config_path.write_text(json.dumps(raw_config), encoding="utf-8")
    output = root / "results/new-run"
    argv = [
        "petri-reproduce",
        "--root",
        str(root),
        "run",
        "--config",
        str(config_path),
        "--output",
        str(output),
    ]
    if skip_nist:
        argv.append("--skip-nist")
    monkeypatch.setattr(sys, "argv", argv)
    return output, config_path


@pytest.mark.parametrize("failure", ["missing_binary", "insufficient_bits"])
def test_cli_preflight_rejects_before_any_encryption(project, raw_config, monkeypatch, failure):
    if failure == "insufficient_bits":
        raw_config["nist"]["sequence_count"] = 3
        monkeypatch.setattr(nist, "validate_installation", Mock(return_value=(None, {})))
        expected_error, message = ValueError, "NIST needs"
    else:
        expected_error, message = FileNotFoundError, "Build official STS"
    output, _ = configure_cli(monkeypatch, project, raw_config)
    runner = Mock(side_effect=AssertionError("Expensive image experiments must not start"))
    encrypt = Mock(side_effect=AssertionError("Encryption must not start"))
    monkeypatch.setattr(experiments, "run_experiments", runner)
    monkeypatch.setattr(core, "encrypt", encrypt)
    with pytest.raises(expected_error, match=message):
        cli.main()
    runner.assert_not_called()
    encrypt.assert_not_called()
    assert not output.exists()
    assert not output.parent.exists()


@pytest.mark.parametrize("invalid", ["invalid_json", "unsupported_alpha"])
def test_cli_rejects_bad_config_before_preflight_or_experiments(
    project, raw_config, monkeypatch, invalid
):
    if invalid == "unsupported_alpha":
        raw_config["nist"]["alpha"] = 0.005
    output, config_path = configure_cli(monkeypatch, project, raw_config)
    if invalid == "invalid_json":
        config_path.write_text("{", encoding="utf-8")
    runner = Mock(side_effect=AssertionError("Image experiments must not start"))
    validator = Mock(side_effect=AssertionError("Config must be checked before NIST setup"))
    monkeypatch.setattr(experiments, "run_experiments", runner)
    monkeypatch.setattr(nist, "validate_installation", validator)
    with pytest.raises(ValueError):
        cli.main()
    runner.assert_not_called()
    validator.assert_not_called()
    assert not output.exists()


def test_preflight_checks_bit_budget_without_creating_output(project, raw_config, monkeypatch):
    raw_config["nist"]["sequence_count"] = 3
    validator = Mock(return_value=(None, {}))
    monkeypatch.setattr(nist, "validate_installation", validator)
    output = project / "results/new-run"
    with pytest.raises(ValueError, match="375000"):
        preflight(project, output, parse_config(raw_config))
    validator.assert_called_once_with(project)
    assert not output.exists()


def test_explicit_skip_nist_omits_installation_and_bit_budget_checks(
    project, raw_config, monkeypatch
):
    raw_config["nist"]["sequence_count"] = 100
    output, _ = configure_cli(monkeypatch, project, raw_config, skip_nist=True)
    validator = Mock(side_effect=AssertionError("NIST installation check must be skipped"))
    nist_runner = Mock(side_effect=AssertionError("NIST execution must be skipped"))
    encrypt = Mock(side_effect=AssertionError("The unit test must not perform encryption"))

    def fake_experiments(root, destination, settings, *, include_nist):
        assert root == project
        assert destination == output
        assert settings["timing"]["repeats"] == 2
        assert include_nist is False
        destination.mkdir(parents=True)
        (destination / "summary.json").write_text("{}", encoding="utf-8")

    runner = Mock(side_effect=fake_experiments)
    renderer = Mock(return_value=output / "report.md")
    monkeypatch.setattr(nist, "validate_installation", validator)
    monkeypatch.setattr(nist, "run_nist", nist_runner)
    monkeypatch.setattr(core, "encrypt", encrypt)
    monkeypatch.setattr(experiments, "run_experiments", runner)
    monkeypatch.setattr(report, "write_report", renderer)
    cli.main()
    runner.assert_called_once()
    renderer.assert_called_once_with(project, output)
    validator.assert_not_called()
    nist_runner.assert_not_called()
    encrypt.assert_not_called()
    pipeline = json.loads((output / "pipeline.json").read_text(encoding="utf-8"))
    assert pipeline["stages"]["nist"] == "skipped"
    assert pipeline["stages"]["images"] == "complete"
    assert pipeline["status"] == "generated"
